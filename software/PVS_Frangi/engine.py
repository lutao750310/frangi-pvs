"""3-D multiscale Frangi for dark T1 tubes. Teaching / research only."""
import csv, hashlib, json, os, subprocess, tempfile
from pathlib import Path
from datetime import datetime
import nibabel as nib
import numpy as np
from scipy import ndimage as ndi

ROOT=Path(__file__).resolve().parent
VERSION='2.2.0'
SCALES=(0.6,1.0,1.4)
ALPHA=BETA=0.5
GAMMA=0.10
T1='T1w_brain_restore.nii.gz'
FL='FLAIR_in_T1.nii.gz'
INPUTS=[T1,FL,'T1w_brain_pve_0.nii.gz','T1w_brain_pve_2.nii.gz','T1_first_all_fast_firstseg.nii.gz','T1w_brain_to_std_sub.mat']
DIMS=['domain_BG','domain_WM','ref_WM']
CONN=ndi.generate_binary_structure(3,2)

def require(ok,what):
    if not ok: raise ValueError(what)

def kernels(scale, step):
    # Discrete Gaussian derivatives on the physical grid. Match moments of orders 0,1,2.
    radius=int(np.ceil(4*scale/step))
    x=np.arange(-radius,radius+1)*step
    g=np.exp(-.5*(x/scale)**2);g/=g.sum()
    m2=g@(x*x)
    a=g*x/m2
    b=g*(x*x-m2);b*=2/(b@(x*x))
    return g,a,b

def response(im,xyz,spacing,sigma):
    # Hessian of the original T1 (no zero padding at ROI boundaries).
    # Only evaluate eigenvalues inside the domains.
    ks=[kernels(sigma,d) for d in spacing]
    h=np.empty((len(xyz[0]),3,3),np.float32)
    for i in range(3):
        for j in range(i,3):
            v=im
            for axis,k in enumerate(ks):
                v=ndi.correlate1d(v,k[int(i==axis)+int(j==axis)],axis=axis,mode='reflect')
            h[:,i,j]=h[:,j,i]=v[xyz]*(sigma*sigma)
            del v
    ev=np.linalg.eigvalsh(h)
    a,b,c=np.take_along_axis(ev,np.argsort(np.abs(ev),axis=1),axis=1).T
    dark=(b>0)&(c>0)
    ra=b[dark]/c[dark]
    rb=np.abs(a[dark])/np.sqrt(np.maximum(b[dark]*c[dark],1e-30))
    s2=(ev[dark]**2).sum(axis=1)
    ans=np.zeros(len(a),np.float32)
    ans[dark]=(-np.expm1(-ra**2/(2*ALPHA**2))*np.exp(-rb**2/(2*BETA**2))
               *-np.expm1(-s2/(2*GAMMA**2)))
    return ans

def save_img(ref,out,arr):
    # FSL 6.0.7.19 fsl-cluster can truncate threshold 0.5 on uint8 input.
    arr=arr.astype(np.float32,copy=False)
    hdr=ref.header.copy()
    hdr.set_data_dtype(arr.dtype);hdr.set_intent('none')
    hdr.extensions.clear()
    for k in ('descrip','aux_file','intent_name'):hdr[k]=b''
    hdr['cal_min']=0;hdr['cal_max']=arr.max()
    nib.save(nib.Nifti1Image(arr,ref.affine,hdr),str(out))

def verify(ref,im,path):
    require(im.shape==ref.shape and np.allclose(ref.affine,im.affine,rtol=0,atol=.001),'空间网格不一致：'+str(path))
    require(im.header.get_xyzt_units()[0]=='mm','请先核实长度单位：'+str(path))

def read(ref,path,binary=False):
    im=nib.load(str(path));verify(ref,im,path)
    a=np.asarray(im.dataobj,dtype=np.float32)
    require(np.isfinite(a).all(),'存在非有限数值：'+str(path))
    if binary:
        require(((a==0)|(a==1)).all() and a.any(),'掩膜不符合要求：'+str(path))
        return a>0
    return a

def spacing_of(ref):
    mat=ref.affine[:3,:3]
    spacing=np.linalg.norm(mat,axis=0)
    require(len(ref.shape)==3 and np.allclose(mat.T@mat,np.diag(spacing**2),atol=1e-4),'需要无剪切的三维网格。')
    require(np.min(spacing)>=.24 and np.max(spacing)<1.001,'本版尺度仅用于约 0.25–1 mm 的结构像。')
    return spacing

def compute(work,domains,out,progress=print):
    ref=nib.load(str(work/T1));spacing=spacing_of(ref)
    bg,wm,refwm=[read(ref,domains/(key+'.nii.gz'),True) for key in DIMS]
    require(not np.any(bg&wm) and refwm.sum()>100,'搜索区重叠或白质参考区过小。')
    bounds=ndi.find_objects((bg|wm).astype('uint8'))[0]
    pad=np.ceil(4*max(SCALES)/spacing).astype(int)+2
    box=tuple(slice(max(0,b.start-p),min(b.stop+p,n)) for b,p,n in zip(bounds,pad,ref.shape))
    inds=np.where((bg|wm)[box])
    loc=tuple(a+s.start for a,s in zip(inds,box))
    reg=np.where(bg[loc],1,2).astype('uint8')
    boundary=read(ref,domains/'wm_boundary.nii.gz')[loc]>0
    require(not np.any(boundary & (reg!=2)), '边界带超出白质搜索区。')
    fl=read(ref,work/FL)
    valid=fl[refwm & (fl>0)]
    require(len(valid)>100,'没有足够正值 FLAIR 白质参考体素。')
    p25,p50,p75=np.percentile(valid,[25,50,75])
    spread=(p75-p25)/1.349
    require(spread>0,'FLAIR 参考强度无有效四分位差。')
    ok=(fl[loc]>0)&(fl[loc]<p50+spread)
    del fl,valid,bg,wm
    t=read(ref,work/T1)
    med=float(np.median(t[refwm]))
    require(med>0,'T1 参考异常。')
    del refwm
    im=t[box]/med
    del t
    values=[]
    for s in SCALES:
        progress('Frangi 3D  ·  σ = %.1f mm'%s)
        values.append(response(im,inds,spacing,s))
    xyz=np.stack(loc).astype(np.int32)
    meta=dict(scales_mm=SCALES,alpha=ALPHA,beta=BETA,gamma=GAMMA,spacing_mm=spacing.tolist(),
        voxel_mm3=round(float(np.prod(spacing)),6),t1_wm_median=med,flair_median=float(p50),
        flair_iqr_sigma=float(spread),flair_upper=float(p50+spread),flair_excluded_voxels=int((~ok).sum()),
        method='3D dark-tube Frangi; T1/WM median; scale-normalized physical Hessian; 18 neighbours')
    np.savez_compressed(out/'scores.npz',xyz=xyz,reg=reg,ok=ok,boundary=boundary,v=np.stack(values))
    return meta

def digest(p):
    h=hashlib.sha256()
    with p.open('rb') as f:
        for block in iter(lambda:f.read(2**20),b''): h.update(block)
    return h.hexdigest()

def prepare(work,progress=print):
    work=Path(work).resolve()
    require(work.is_dir(),'找不到 work_pvs。')
    fsl=Path(os.environ['FSLDIR'])
    atlas=fsl/'data/atlases/HarvardOxford/HarvardOxford-sub-prob-1mm.nii.gz'
    files=[work/x for x in INPUTS]+[ROOT/'domains.sh',ROOT/'engine.py',atlas,fsl/'etc/fslversion']
    for path in files:require(path.is_file(),'找不到 '+path.name)
    ref=nib.load(str(work/T1));voxel_mm3=round(float(np.prod(spacing_of(ref))),6)
    for f in INPUTS[:-1]: verify(ref,nib.load(str(work/f)),f)
    progress('正在核对影像及计算版本')
    hashes={path.name:digest(path) for path in files}
    key=hashlib.sha256(json.dumps(hashes,sort_keys=True).encode()).hexdigest()[:16]
    dest=work/'frangi_cache'/key
    if (dest/'meta.json').exists() and (dest/'scores.npz').exists():
        progress('正在载入已核对的 Frangi 响应')
        return dest
    dest.parent.mkdir(exist_ok=True)
    with tempfile.TemporaryDirectory(dir=dest.parent) as tmp:
        tmp=Path(tmp)
        progress('FSL · 正在提取基底节、幕上白质与脑脊液排除区')
        csf_min=int(np.ceil(50/voxel_mm3-1e-6))
        subprocess.run(['bash',str(ROOT/'domains.sh'),str(work),str(csf_min-.5)],cwd=str(tmp),check=True)
        stage=tmp/'finished';stage.mkdir()
        meta=compute(work,tmp,stage,progress)
        meta.update(hashes=hashes,key=key,csf_min_vox=csf_min,fsl_version=(fsl/'etc/fslversion').read_text().strip())
        (stage/'meta.json').write_text(json.dumps(meta,indent=2))
        if not dest.exists():stage.rename(dest)
        else:require((dest/'meta.json').exists() and (dest/'scores.npz').exists(),'检测到不完整缓存，请更换工作副本。')
    return dest

class Session:
    def __init__(self,work,cache):
        self.work=Path(work)
        self.meta=json.loads((cache/'meta.json').read_text())
        self.ref=nib.load(str(self.work/T1))
        self.shape=self.ref.shape
        self.vox=self.meta['voxel_mm3']
        with np.load(cache/'scores.npz',allow_pickle=False) as z:
            self.xyz,self.reg,self.ok,self.v=[z[k] for k in ['xyz','reg','ok','v']]
            self.keep_boundary='boundary' in z
            self.boundary=z['boundary'] if self.keep_boundary else np.zeros_like(self.ok)
        self._update_stats()

    def _update_stats(self):
        self.maximum=self.v.max(axis=0)
        self.axial=(nib.aff2axcodes(self.ref.affine)[2]=='S' and self.ref.affine[2,2]/self.meta['spacing_mm'][2]>.98)
        self.num=[0]+[int(np.sum(self.reg==i)) for i in (1,2)]

    def core_only(self):
        """Subset before thresholding and labelling, including all denominators and layers."""
        if not self.keep_boundary:return self
        import copy
        core=copy.copy(self)
        take=~self.boundary
        core.xyz,core.v=self.xyz[:,take],self.v[:,take]
        core.reg,core.ok=self.reg[take],self.ok[take]
        core.boundary=np.zeros_like(core.ok)
        core.keep_boundary=False
        core._update_stats()
        require(core.num[2]>0,'内缩后白质搜索区为空。')
        return core

    def calc(self,threshold=.06,scale=-1,gate=True,minimum=1.,maximum=50.,first_z=None):
        require(0<threshold<=1 and 0<minimum<=maximum and np.isfinite(maximum),'阈值或体积范围错误。')
        require(scale in [-1,0,1,2],'尺度编号错误。')
        require(first_z is None or (self.axial and 0<first_z<self.shape[2]),'当前图像方向或分界层无效。')
        score=self.maximum if scale==-1 else self.v[scale]
        strong=(score>=threshold)
        allowed=strong & self.ok if gate else strong
        steps=[]
        out=np.zeros_like(self.reg)
        summary=[]; clusters=[]; members=[]
        for i,name in enumerate(('BG','WM'),1):
            region=(self.reg==i)
            ids=np.flatnonzero(allowed & region)
            sizes=np.empty(0,dtype=np.int64)
            if len(ids):
                # Only label a tight bounding box; regions are always handled separately.
                coord=self.xyz[:,ids]
                origin=coord.min(axis=1)
                local=coord-origin[:,None]
                a=np.zeros(local.max(axis=1)+1,bool)
                a[tuple(local)]=True
                labels,count=ndi.label(a,structure=CONN)
                group=labels[tuple(local)]
                del labels,a
                sizes=np.bincount(group,minlength=count+1)[1:]
                volumes=sizes*self.vox
                keep=(volumes>=minimum-1e-6)&(volumes<=maximum+1e-6)
                order=group.argsort(kind='stable')
                ends=np.cumsum(sizes)
                for k in np.flatnonzero(keep):
                    inds=ids[order[ends[k]-sizes[k]:ends[k]]]
                    volume=len(inds)*self.vox
                    peak=inds[np.argmax(score[inds])]
                    members.append(inds)
                    out[inds]=i
                    x,y,z=map(int,self.xyz[:,peak])
                    sl=self.xyz[2,inds]
                    band=''
                    if i==2 and first_z is not None:
                        band='above' if sl.min()>=first_z else 'below' if sl.max()<first_z else 'cross'
                    clusters.append(dict(region=name,x=x,y=y,z=z,z_min=int(sl.min()),z_max=int(sl.max()),
                                         voxels=len(inds),mm3=round(volume,5),peak=round(float(score[peak]),6),
                                         sigma_mm=SCALES[scale if scale>=0 else int(np.argmax(self.v[:,peak]))],band=band,
                                         wm_boundary_voxels=int(self.boundary[inds].sum())))
            n=int(np.sum(out==i))
            steps.append(dict(region=name,threshold_voxels=int((strong & region).sum()),
                after_flair_voxels=len(ids),before_volume_clusters=len(sizes),
                too_small=int((sizes*self.vox<minimum-1e-6).sum()),
                too_large=int((sizes*self.vox>maximum+1e-6).sum()),
                kept_clusters=sum(c['region']==name for c in clusters)))
            summary.append(dict(region=name,search_voxels=self.num[i],clusters=sum(c['region']==name for c in clusters),
                           voxels=n,mm3=round(n*self.vox,5),pct=round(100*n/self.num[i],6),crossing=''))
        if first_z is not None:
            high=self.xyz[2]>=first_z
            n=int(np.sum(high&(out==2)));d=int(np.sum(high&(self.reg==2)))
            require(d>0,'分界层上方没有白质搜索区。')
            summary.append(dict(region='WM_above',search_voxels=d,clusters=sum(c['band']=='above' for c in clusters),
                                voxels=n,mm3=round(n*self.vox,5),pct=round(100*n/d,6),
                                crossing=sum(c['band']=='cross' for c in clusters)))
        order=sorted(range(len(clusters)),key=lambda j:(clusters[j]['region'],-clusters[j]['peak']))
        clusters=[clusters[j] for j in order]
        members=[members[j] for j in order]
        cfg=dict(threshold=threshold,scale_mm='max' if scale<0 else SCALES[scale],flair_gate=gate,
                 min_mm3=minimum,max_mm3=maximum,first_z=first_z,keep_wm_boundary=self.keep_boundary)
        return dict(cfg=cfg,summary=summary,clusters=clusters,members=members,mask=out,score=score,steps=steps,strong=strong,allowed=allowed)

    def dense(self,values):
        a=np.zeros(self.shape,dtype=values.dtype)
        a[tuple(self.xyz)]=values
        return a

    def export(self,result):
        require(result['cfg']['keep_wm_boundary']==self.keep_boundary,'请使用计算时的白质范围导出。')
        target=self.work/'frangi_results'/datetime.now().strftime('%Y%m%d_%H%M%S_%f')
        target.mkdir(parents=True)
        for i,r in enumerate(('BG','WM'),1):
            save_img(self.ref,target/(r+'_candidate.nii.gz'),self.dense((result['mask']==i).astype('uint8')))
            save_img(self.ref,target/(r+'_domain.nii.gz'),self.dense((self.reg==i).astype('uint8')))
        if self.keep_boundary:
            save_img(self.ref,target/'WM_boundary.nii.gz',self.dense(self.boundary))
        z=result['cfg']['first_z']
        if z is not None:
            for key,values in [('candidate',result['mask']),('domain',self.reg)]:
                save_img(self.ref,target/('WM_above_'+key+'.nii.gz'),self.dense(((self.xyz[2]>=z)&(values==2)).astype('uint8')))
        save_img(self.ref,target/'frangi_score.nii.gz',self.dense(result['score']))
        for key,name in [('strong','threshold_pass'),('allowed','before_volume')]:
            save_img(self.ref,target/(name+'.nii.gz'),self.dense(result[key].astype('uint8')))
        save_img(self.ref,target/'flair_pass.nii.gz',self.dense(self.ok.astype('uint8')))
        for name,fields in [('summary','region search_voxels clusters voxels mm3 pct crossing'),
                           ('steps','region threshold_voxels after_flair_voxels before_volume_clusters too_small too_large kept_clusters'),
                           ('clusters','region x y z z_min z_max voxels mm3 peak sigma_mm band wm_boundary_voxels')]:
            with (target/(name+'.csv')).open('w',encoding='utf-8-sig',newline='') as f:
                w=csv.DictWriter(f,fieldnames=fields.split());w.writeheader();w.writerows(result[name])
        (target/'parameters.json').write_text(json.dumps(dict(self.meta,**result['cfg'],software='PVS_Frangi',version=VERSION,connectivity=18,
            wm_erosion_mm=0 if self.keep_boundary else 1,
            wm_boundary_definition='Retained WM minus legacy 1 mm spherical erosion of filled FAST WM',
            wm_boundary_voxels=int(self.boundary.sum()),flair_excluded_voxels=int((~self.ok).sum()),
            min_voxels=int(np.ceil((result['cfg']['min_mm3']-1e-6)/self.vox)),
            max_voxels=int(np.floor((result['cfg']['max_mm3']+1e-6)/self.vox))),indent=2))
        return target
