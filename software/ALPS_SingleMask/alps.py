"""DTI-ALPS from FSL DTIFIT overlays. No resampling or disk writes during calculation."""
import csv
import itertools
import numpy as np
from nibabel.orientations import aff2axcodes

ROLES = ('左投射', '左联合', '右投射', '右联合')
KEYS = ('L_proj', 'L_assoc', 'R_proj', 'R_assoc')
COMPONENTS = ('Dxx_proj', 'Dxx_assoc', 'Dyy_proj', 'Dzz_assoc')
NAMES = ('扩散张量', 'FA', 'V1') + ROLES
DEFAULT = ('dti_tensor', 'dti_FA', 'dti_V1') + tuple('roi_'+s for s in KEYS)


def require(valid, message):
    if not valid:
        raise ValueError(message)


def mask_positions(image, label):
    require(image is not None, '请选择'+label+' ROI。')
    require(len(image.shape) == 3, label+'需要单独的三维 ROI。')
    data = np.asarray(image[:])
    require(data.dtype.kind in 'buif', label+'需要实数掩膜。')
    pos = np.argwhere(data != 0)
    require(len(pos) > 0, label+'为空，请检查掩膜。')
    require(len(pos) < data.size, label+'覆盖整幅图，请检查是否选错图层。')
    values = data[tuple(pos.T)]
    require(np.isfinite(values).all() and (values > 0).all() and (values == values[0]).all(),
            label+'应只含背景 0 和一个正的前景值，请勿选择灰度图或多标签图。')
    return pos


def at_roi(image, pos):
    lo = pos.min(0)
    roi = tuple(slice(int(l), int(h)+1) for l, h in zip(lo, pos.max(0)))
    patch = np.asarray(image[roi])
    require(patch.dtype.kind in 'buif', '输入含非实数数据。')
    return np.asarray(patch[tuple((pos-lo).T)], dtype=np.float64)


def inspect_inputs(images):
    tensor, fa, v1, *masks = images
    require(tensor is not None, '请选择 FSL DTIFIT 的六卷张量。')
    require(len(tensor.shape) == 4 and tensor.shape[3] == 6,
            '扩散张量应为 DTIFIT 保存的六卷图像。')
    mat = tensor.voxToWorldMat
    codes = aff2axcodes(mat)
    require(codes[0] in ('R','L') and codes[1] in ('A','P') and codes[2] in ('S','I'),
            '张量轴序与本公式要求的左右、前后、上下不一致，请先核实拟合方向。')
    for idx, img in enumerate(images[1:], 1):
        if img is None and idx in (1,2):
            continue
        require(img is not None, '请选择'+NAMES[idx]+' ROI。')
        expected = tuple(tensor.shape[:3]) + ((3,) if idx == 2 else ())
        require(tuple(img.shape) == expected and tensor.sameSpace(img),
                NAMES[idx]+'与张量的维度、体素大小或空间变换不一致。')
    require(len(set(map(id, masks))) == 4, '四个 ROI 需要分别选择不同的图层。')
    pos = [mask_positions(img, label) for img, label in zip(masks, ROLES)]
    sets = [set(map(tuple, p)) for p in pos]
    for i, j in itertools.combinations(range(4), 2):
        n = len(sets[i] & sets[j])
        require(n == 0, f'{ROLES[i]}与{ROLES[j]}重叠 {n} 个体素，请检查。')
    # Relative left-right order, never assume that x=0 is the anatomical midline.
    x = [(mat @ np.r_[p.mean(0), 1])[0] for p in pos]
    require(max(x[:2]) < min(x[2:]), '左右 ROI 的相对次序异常，请根据画面 R / L 标记核对。')
    warnings = []
    if len(set(map(len, pos))) > 1:
        warnings.append('四个 ROI 的体素数不同')
    if len(set(np.concatenate(pos)[:,2])) > 1:
        warnings.append('ROI 跨越多个 Z 层')
    if x[0] < x[1] or x[2] > x[3]:
        warnings.append('请核实投射束是否位于联合束内侧')
    info = []
    for i, p in enumerate(pos):
        item = dict(n=len(p), center=p.mean(0).tolist(), fa=None, direction=None)
        if fa is not None:
            f = at_roi(fa, p)
            require(np.isfinite(f).all(), ROLES[i]+'内 FA 存在非有限值。')
            item['fa'] = float(f.mean())
            if (f < 0).any() or (f > 1).any():
                warnings.append(ROLES[i]+'的 FA 超出 0–1')
        if v1 is not None:
            v = at_roi(v1, p)
            require(np.isfinite(v).all(), ROLES[i]+'内 V1 存在非有限值。')
            direction = np.abs(v).mean(axis=0)
            item['direction'] = direction.tolist()
            if not np.allclose(np.linalg.norm(v,axis=1),1,atol=.02):
                warnings.append(ROLES[i]+'的 V1 长度偏离 1')
            expected_axis = (2,1)[i % 2]
            if direction[expected_axis] <= np.delete(direction,expected_axis).max():
                warnings.append(ROLES[i]+'的主方向请复核')
        info.append(item)
    return pos, info, warnings


def calculate(images):
    pos, info, warnings = inspect_inputs(images)
    values = []
    for i, p in enumerate(pos):
        data = at_roi(images[0], p)[:, [0, 3 if i%2 == 0 else 5]]
        require(np.isfinite(data).all(), ROLES[i]+'内扩散系数存在 NaN 或无穷值。')
        require((data > 0).all(), ROLES[i]+'内参与计算的扩散系数含零或负值，请核对脑掩膜与张量。')
        values.append(data.mean(0))
    # Each side is assigned equal weight, regardless of ROI size.
    coeffs = np.asarray(values).reshape(2,2,2).transpose(0,2,1).reshape(2,4)
    ratios = coeffs[:,:2].sum(1) / coeffs[:,2:].sum(1)
    return dict(qc=info, warnings=warnings, coefficients=coeffs.tolist(),
                alps=[float(ratios[0]),float(ratios[1]),float(ratios.mean())])


def safe_text(value):
    value = str(value).strip()
    return "'"+value if value.startswith(('=', '+', '-', '@')) else value


def export(path, result, names, subject=''):
    """Export raw mm²/s coefficients with no presentation rounding or absolute paths."""
    row = {'subject_id':safe_text(subject)}
    for k, name in zip(('tensor','FA','V1')+KEYS, names):
        row['layer_'+k] = safe_text(name)
    for key, qc in zip(KEYS, result['qc']):
        row['vox_'+key] = qc['n']
        for axis, v in zip('xyz', qc['center']):
            row[f'{key}_{axis}'] = v
        row['FA_'+key] = qc['fa']
        for axis, v in zip('xyz', qc['direction'] or [None]*3):
            row[f'mean_abs_V{axis}_{key}'] = v
    row['diffusivity_unit'] = 'mm^2/s'
    for side, values in zip('LR', result['coefficients']):
        for key, v in zip(COMPONENTS, values):
            row[side+'_'+key] = v
    row.update(zip(('ALPS_L','ALPS_R','ALPS_bilateral'),result['alps']))
    row['qc_notes'] = '；'.join(result['warnings'])
    with open(path,'w',newline='',encoding='utf-8-sig') as f:
        writer = csv.DictWriter(f,fieldnames=list(row))
        writer.writeheader()
        writer.writerow(row)

# One integer label volume. Only separated in memory to reuse the original checks.
SINGLE_NAMES = NAMES[:3] + ('四区掩膜',)
SINGLE_DEFAULT = DEFAULT[:3] + ('roi_ALPS',)
COLOURS = ('#FFB735', '#FB6082', '#34D7F0', '#AE8CFF')

def labels(mask):
    require(mask is not None, '请新建空白掩膜，或载入已有的四区掩膜。')
    require(len(mask.shape)==3, '需要一张三维标签图。')
    a=np.asarray(mask[:])
    require(a.dtype.kind in 'buif' and a.dtype.kind!='b' and np.isfinite(a).all()
            and a.min()>=0 and a.max()<=4 and
            (a.dtype.kind!='f' or np.equal(a,np.floor(a)).all()),
            '四区掩膜只允许背景 0 和整数 1、2、3、4。请勿选 FA 或灰度图。')
    require((a==0).any(), '未找到背景 0，请检查掩膜。')
    return a

def region(a,k):
    return np.argwhere(a==k)

def area_ok(pos):
    return len(pos)==9 and tuple(np.ptp(pos,axis=0))==(2,2,0)

def put_area(a,k,centre):
    require(k in range(1,5),'无效分区。')
    p=np.asarray(centre,float)
    require(p.shape==(3,) and np.isfinite(p).all(),'请先在轴位图上选中目标。')
    x,y,z=np.floor(p+.5).astype(int)
    require(0<x<a.shape[0]-1 and 0<y<a.shape[1]-1 and 0<=z<a.shape[2],
            '十字线太靠近图像边缘，无法放下完整的 3×3 区域。')
    box=np.s_[x-1:x+2,y-1:y+2,z]
    require(np.all((a[box]==0)|(a[box]==k)), '这里与其他区重叠，未移动。请重新定位。')
    modified=a.copy()
    modified[modified==k]=0
    modified[box]=k
    return modified

def validate_grid(selected):
    t,fa,v,mask=selected
    require(mask is not None,'请先新建或选择四区掩膜。')
    for other in (t,fa,v):
        if other is not None:
            require(other is not mask and tuple(other.shape[:3])==tuple(mask.shape)
                    and mask.sameSpace(other),'掩膜与其他图层不在同一网格或重复选择。')
    axes=aff2axcodes(mask.voxToWorldMat)
    require(axes[0] in ('L','R') and axes[1] in ('A','P') and axes[2] in ('I','S'),
            '此工具只适合本课的左右、前后、上下轴顺序。')

def separate(selected,strict=True):
    from fsl.data.image import Image
    validate_grid(selected)
    mask=selected[-1]
    a=labels(mask)
    out=list(selected[:3])
    for k,role in enumerate(ROLES,1):
        pos=region(a,k)
        require(len(pos)>0, f'缺少 {k} {role}。四区需要分别标 1、2、3、4。')
        if strict:require(area_ok(pos),f'{k} {role} 不是完整的单层 3×3，请重新放置。')
        out.append(Image((a==k).astype(np.uint8),xform=mask.voxToWorldMat,name=role))
    return out

def single_result(selected,strict=True):
    res=calculate(separate(selected,strict))
    if selected[1] is None:res['warnings'].append('未载入 FA')
    if selected[2] is None:res['warnings'].append('未载入 V1，未检查主方向')
    if not strict:res['warnings'].append('未限制单层 3×3')
    return res
