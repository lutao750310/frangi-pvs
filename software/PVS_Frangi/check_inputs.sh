#!/usr/bin/env bash
# Read-only check. No call to prepare(), no cache or mask writing.
set -eo pipefail
here=$(cd -- "$(dirname -- "$0")" && pwd)
work=${1:-"$here/../subjects/Sub01/work_pvs"}
if [[ -z "${FSLDIR:-}" ]]; then
  for prefix in "$HOME/fsl" /usr/local/fsl /opt/fsl; do
    if [[ -f "$prefix/etc/fslconf/fsl.sh" ]]; then export FSLDIR="$prefix"; break; fi
  done
fi
if [[ ! -f "${FSLDIR:-}/etc/fslconf/fsl.sh" || ! -x "${FSLDIR:-}/bin/python" ]]; then
    echo "未找到 FSL 或自带 Python，请先配置 FSLDIR。" >&2
    exit 2
fi
. "$FSLDIR/etc/fslconf/fsl.sh"
"$FSLDIR/bin/python" -B - "$here" "$work" <<'PY'
from pathlib import Path
import importlib.util, os, runpy, sys
home, work=map(lambda a:Path(a).resolve(),sys.argv[1:])
sys.path.insert(0,str(home))
try:
    import engine as eng, controls, nibabel as nib, numpy as np
except ImportError as e:
    sys.exit('请检查 FSL 自带 Python 环境，并保留完整 PVS_Frangi 文件夹。'+str(e))
if not work.is_dir():sys.exit('找不到工作目录，请指定已完成预处理的 work_pvs 路径。')
print('当前工作目录',work)
def fail(s):
    errors.append(s)
    print('需检查  '+s)
errors=[]
fsl=Path(os.environ['FSLDIR'])
for p in [home/'domains.sh', fsl/'data/atlases/HarvardOxford/HarvardOxford-sub-prob-1mm.nii.gz',fsl/'etc/fslversion']:
    if not p.is_file():fail('缺少 '+p.name)
for p in ['convert_xfm','fslmaths','flirt','fslroi']:
    if not os.access(fsl/'bin'/p,os.X_OK):fail('缺少 '+p)
if not any(os.access(fsl/'bin'/k,os.X_OK) for k in ('fsl-cluster','cluster')):fail('缺少 fsl-cluster')
if not os.access(work,os.W_OK):fail('工作目录不可写，请使用自己的练习副本。')
try:
    opts=controls.read_settings(runpy.run_path(str(home/'run_frangi.py')))
    print('Frangi',eng.VERSION,'  白质范围', '保留白质边界' if opts['keep_boundary'] else '旧版内缩 1 mm')
    print('脚本设置  响应 ≥ %.3f，体积 %g–%g mm³，FLAIR %s，尺度 %s'%(opts['threshold'],opts['minimum'],opts['maximum'],'开' if opts['gate'] else '关','多尺度' if opts['scale']==-1 else str(eng.SCALES[opts['scale']])))
except Exception as e:fail('请检查 run_frangi.py 的参数。'+str(e))
ref=None
for name in eng.INPUTS:
    source='FIRST' if name.endswith('.mat') or 'firstseg' in name else ('FLIRT' if name==eng.FL else 'FAST')
    path=work/name
    try:
        if not path.is_file():raise ValueError('缺少文件')
        if name.endswith('.mat'):
            m=np.loadtxt(path)
            if m.shape!=(4,4) or not np.isfinite(m).all() or np.linalg.matrix_rank(m)<4:
                raise ValueError('矩阵格式异常或不可逆')
        else:
            im=nib.load(path)
            if name==eng.T1:
                ref=im
                edges=np.linalg.norm(ref.affine[:3,:3],axis=0)
                print('T1 网格  '+' × '.join(f'{edge:.7g}' for edge in edges),
                      ref.header.get_xyzt_units()[0], '  每轴须 ≥ 0.24 且 < 1.001 mm，三维无剪切')
                spacing=eng.spacing_of(ref)
                print('T1 体素体积  %.4f mm³'%np.prod(spacing))
            if ref is not None:eng.verify(ref,im,name)
        print('已读取  '+name)
    except Exception as e:fail(f'{source}  {name}  {e}')
if errors:sys.exit('检查未通过，请先修复以上项目。')
print('输入检查通过。请在 FSLeyes 人工核对病例、脑掩膜和配准。')
if not os.access(fsl/'bin/fsleyes',os.X_OK) or not os.environ.get('DISPLAY'):
    print('尚未检测到 FSLeyes 或图形显示。可在桌面环境打开面板，也可使用 --run。')
PY
