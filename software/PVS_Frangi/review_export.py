"""Review whole 18-connected components from a specific PVS_Frangi export."""
from pathlib import Path
import csv, json, hashlib, tempfile
from datetime import datetime
import numpy as np
import nibabel as nib
from scipy import ndimage as ndi

def read_csv(path):
    with path.open(encoding='utf-8-sig') as f:
        return list(csv.DictReader(f))

def write_csv(path, fields, rows):
    with path.open('w',encoding='utf-8-sig',newline='') as f:
        writer=csv.DictWriter(f,fieldnames=fields)
        writer.writeheader()
        writer.writerows(rows)

def check(cond, msg):
    if not cond: raise ValueError(msg)

class Review:
    def __init__(self, folder):
        self.source=Path(folder).resolve()
        self.work=self.source.parent.parent
        self.meta=json.loads((self.source/'parameters.json').read_text())
        self.rows=read_csv(self.source/'clusters.csv')
        self.original=read_csv(self.source/'summary.csv')
        self.vox=float(self.meta['voxel_mm3'])
        self.z=self.meta['first_z']
        check(self.meta['connectivity']==18 and self.vox>0 and 'review' not in self.meta,'请选择未经复核的 18 邻域导出目录。')
        self.ref=nib.load(self.source/'BG_candidate.nii.gz')
        self.shape=self.ref.shape
        check(len(self.shape)==3 and np.isclose(abs(np.linalg.det(self.ref.affine[:3,:3])),self.vox,rtol=.0001),'体素体积不一致。')
        self.coords={}
        self.counts={}
        for region in ['BG','WM']:
            domain=self.binary(region+'_domain')
            self.counts[region]=int(domain.sum())
            edge=None
            if region=='WM' and self.meta.get('keep_wm_boundary'):
                edge=self.binary('WM_boundary')
                check(not (edge & ~domain).any() and int(edge.sum())==self.meta['wm_boundary_voxels'],'白质边界带与导出参数不符。')
            if region=='WM' and self.z is not None:
                self.counts['WM_above']=int(domain[:,:,self.z:].sum())
            mask=self.binary(region+'_candidate')
            check(not (mask & ~domain).any(),'候选超出原搜索区。')
            del domain
            labels,count=ndi.label(mask,structure=ndi.generate_binary_structure(3,2))
            boxes=ndi.find_objects(labels)
            used=set()
            for i,c in enumerate(self.rows,1):
                if c['region']!=region: continue
                p=tuple(int(c[k]) for k in 'xyz')
                check(all(0<=x<y for x,y in zip(p,self.shape)),'峰值越界。')
                k=int(labels[p])
                check(k and k not in used,'坐标与原候选掩膜不一致或重复。')
                used.add(k)
                box=boxes[k-1]
                xyz=np.argwhere(labels[box]==k)+[b.start for b in box]
                check(len(xyz)==int(c['voxels']) and abs(len(xyz)*self.vox-float(c['mm3']))<1e-4 and
                      xyz[:,2].min()==int(c['z_min']) and xyz[:,2].max()==int(c['z_max']),'原始簇大小或层面不一致。')
                nedge=int(edge[tuple(xyz.T)].sum()) if edge is not None else 0
                check(int(c.get('wm_boundary_voxels',0))==nedge,'贴边体素数与掩膜不一致。')
                self.coords[i]=xyz
            check(len(used)==count,'候选掩膜含未记录的簇。')
            del labels,mask
        check(len(self.coords)==len(self.rows),'未知区域。')
        check([{k:str(v) for k,v in r.items()} for r in self.summary(set())]==self.original,'原始统计不一致，请检查选择的目录。')
    def binary(self,key):
        im=nib.load(self.source/(key+'.nii.gz'))
        check(im.shape==self.shape and np.allclose(im.affine,self.ref.affine),'图像空间不一致。')
        a=np.asarray(im.dataobj)
        m=a!=0
        check(np.all(a[m]==1),'需要二值掩膜。')
        return m
    def summary(self,excluded):
        check(set(excluded)<=self.coords.keys(),'存在无效编号。')
        out=[]
        for region,d in self.counts.items():
            high=region=='WM_above'
            n=cnt=cross=0
            for i,c in enumerate(self.rows,1):
                if i in excluded or c['region']!=('WM' if high else region):continue
                xyz=self.coords[i]
                size=len(xyz) if not high else int((xyz[:,2]>=self.z).sum())
                n+=size
                cnt+=int(size==len(xyz))
                cross+=int(0<size<len(xyz))
            out.append(dict(region=region,search_voxels=d,clusters=cnt,voxels=n,
                            mm3=round(n*self.vox,5),pct=round(100*n/d,6),crossing=cross if high else ''))
        return out
    def mask(self,region,excluded):
        a=np.zeros(self.shape,np.float32)
        for i,c in enumerate(self.rows,1):
            if c['region']==region and i not in excluded:
                a[tuple(self.coords[i].T)]=1
        return a
    def export(self,excluded,example=False,dest=None,states=None):
        excluded=set(excluded)
        summary=self.summary(excluded)
        root=Path(dest) if dest else self.work/'frangi_review'/self.source.name
        root.mkdir(exist_ok=True,parents=True)
        name=('example_' if example else 'review_')+datetime.now().strftime('%Y%m%d_%H%M%S_%f')
        final=root/name
        with tempfile.TemporaryDirectory(dir=root) as temp:
            t=Path(temp)/'ready';t.mkdir()
            for reg in ['BG','WM']:
                arr=self.mask(reg,excluded)
                for part in ([reg,'WM_above'] if reg=='WM' and self.z is not None else [reg]):
                    if part=='WM_above':arr[:,:,:self.z]=0
                    img=nib.Nifti1Image(arr,self.ref.affine,self.ref.header.copy())
                    img.header['cal_max']=arr.max()
                    nib.save(img,t/(part+'_candidate.nii.gz'))
                del img,arr
            decisions=[dict(source_id=i,**c,decision='excluded' if i in excluded else 'included')
                       for i,c in enumerate(self.rows,1)]
            fields=['source_id','region','x','y','z','z_min','z_max','voxels','mm3','peak','sigma_mm','band','decision']
            if 'keep_wm_boundary' in self.meta:fields.insert(-1,'wm_boundary_voxels')
            if states is not None:
                fields.append('review_status')
                for c in decisions:c['review_status']=states[c['source_id']]
            write_csv(t/'summary.csv',list(summary[0]),summary)
            write_csv(t/'review.csv',fields,decisions)
            write_csv(t/'clusters.csv',fields,[c for c in decisions if c['decision']=='included'])
            review=dict(source_export=self.source.name,subject=self.work.parent.name,example=example,
                        excluded_ids=sorted(excluded),id_basis='clusters.csv 1-based data row',
                        inclusion='Not excluded; no implication of diagnostic confirmation',
                        source_clusters_sha256=hashlib.sha256((self.source/'clusters.csv').read_bytes()).hexdigest())
            if states is not None:
                review['review_status']='auto, kept, excluded, or recheck. All except excluded are counted.'
                review['recheck_ids']=[i for i,status in states.items() if status=='recheck']
            (t/'parameters.json').write_text(json.dumps(dict(self.meta,review=review),indent=2,ensure_ascii=False))
            t.rename(final)
        return final

def open_review(folder):
    """Reopen a raw export or its linked review, checking the source before using IDs."""
    folder=Path(folder).resolve()
    meta=json.loads((folder/'parameters.json').read_text())
    if 'review' not in meta:
        return Review(folder),{}
    info=meta['review']
    name=info['source_export']
    check(name==folder.parent.name and folder.parent.parent.name=='frangi_review',
          '请保留原 frangi_review 目录结构，选择其中的 review_ 时间戳文件夹。')
    path=folder.parents[2]/'frangi_results'/name
    check((path/'clusters.csv').is_file(),'未找到配套的 frangi_results 原始导出。')
    check(hashlib.sha256((path/'clusters.csv').read_bytes()).hexdigest()==info['source_clusters_sha256'],
          '自动候选已变更，不能沿用复核编号。')
    raw=Review(path)
    check(raw.meta=={k:v for k,v in meta.items() if k!='review'},'复核参数与原导出不一致。')
    rows=read_csv(folder/'review.csv')
    check(len(rows)==len(raw.rows),'复核候选记录不完整。')
    status={}
    for i,(old,row) in enumerate(zip(raw.rows,rows),1):
        check(int(row['source_id'])==i and all(old[k]==row.get(k) for k in old),'复核记录与原候选不一致。')
        state=row.get('review_status','excluded' if row['decision']=='excluded' else 'auto')
        check(state in ('kept','excluded','recheck','auto') and
              row['decision']==('excluded' if state=='excluded' else 'included'),'复核状态不一致。')
        status[i]=state
    check(sorted(i for i,s in status.items() if s=='excluded')==info['excluded_ids'],'排除清单不一致。')
    return raw,status


def cluster_key(row, coords):
    # Independent of peak voxel, CSV order, compact search grid and parameter set.
    xyz=np.asarray(coords,dtype='<i4')
    return row['region'],xyz[np.lexsort(xyz.T[::-1])].tobytes()


class LiveReview:
    """One case only. Keep whole-cluster decisions in memory across parameter changes."""
    def __init__(self):
        self.rejected=set()
        self.confirmed=set()
        self.outstanding=set()
        self.keys={}
        self.focus=None
        self.changed=set()
        self.last_edit=None
        self.dirty=False

    def restore(self, source, excluded, selected, dirty, states=None):
        states=states or {}
        self.confirmed={cluster_key(source.rows[i-1],source.coords[i]) for i,v in states.items() if v=='kept'}
        self.outstanding={cluster_key(source.rows[i-1],source.coords[i]) for i,v in states.items() if v=='recheck'}
        self.rejected={cluster_key(source.rows[i-1],source.coords[i]) for i in excluded}
        if selected in source.coords:
            self.focus=cluster_key(source.rows[selected-1],source.coords[selected])
        self.dirty=dirty

    def update(self, session, result):
        self.rows=result['clusters']
        self.members=result['members']
        self.raw=result
        self.vox=session.vox
        self.z=result['cfg']['first_z']
        self.counts={r['region']:r['search_voxels'] for r in result['summary']}
        self.coords={i:session.xyz[:,ids].T for i,ids in enumerate(self.members,1)}
        self.keys={i:cluster_key(c,self.coords[i]) for i,c in enumerate(self.rows,1)}
        self.excluded={i for i,key in self.keys.items() if key in self.rejected}
        self.kept={i for i,key in self.keys.items() if key in self.confirmed}
        self.changed=set()
        self.selection=None
        # A shape change can suggest where to look, never which decision to make.
        if self.focus:
            hits=set(self.keys.values())
            if self.focus in hits:
                self.selection=next(i for i,k in self.keys.items() if k==self.focus)
            else:
                region,points=self.focus
                old=set(map(tuple,np.frombuffer(points,dtype='<i4').reshape(-1,3)))
                overlap=[(sum(tuple(p) in old for p in self.coords[i]),i)
                         for i,k in self.keys.items() if k[0]==region]
                best=max(overlap,default=(0,None))
                if best[0]:self.selection=best[1]
        self._mark_changed()

    def _mark_changed(self):
        inactive=(self.rejected | self.confirmed)-set(self.keys.values())
        self.inactive=len(inactive)
        self.changed={i for i,key in self.keys.items() if key in self.outstanding}
        if not inactive:return
        points=set()
        for region,xyz in inactive:
            points.update((region,tuple(p)) for p in np.frombuffer(xyz,dtype='<i4').reshape(-1,3))
        for i,(region,_) in self.keys.items():
            if i not in self.excluded and i not in self.kept and any((region,tuple(p)) in points for p in self.coords[i]):
                self.changed.add(i)

    def keep(self,i):
        key=self.keys[i]
        self.focus=key
        self.outstanding.discard(key)
        self.rejected.discard(key)
        self.excluded.discard(i)
        self.confirmed.symmetric_difference_update({key})
        self.kept.symmetric_difference_update({i})
        self._mark_changed()
        self.last_edit=self.raw['cfg'].copy()
        self.dirty=True

    def toggle(self,i):
        key=self.keys[i]
        self.focus=key
        self.outstanding.discard(key)
        self.confirmed.discard(key)
        self.kept.discard(i)
        self.rejected.symmetric_difference_update({key})
        self.excluded.symmetric_difference_update({i})
        self._mark_changed()
        self.last_edit=self.raw['cfg'].copy()
        self.dirty=True

    def summary(self):
        return Review.summary(self,self.excluded)

    def display(self):
        if not self.excluded:return self.raw
        mask=self.raw['mask'].copy()
        for i in self.excluded:mask[self.members[i-1]]=0
        return dict(self.raw,mask=mask)

    def save(self,session):
        source=session.export(self.raw)
        disk=Review(source)
        check(len(disk.rows)==len(self.rows) and all(
            cluster_key(row,disk.coords[i])==self.keys[i] for i,row in enumerate(disk.rows,1)),
            '导出候选与当前预览不一致，已停止复核导出。')
        check(disk.summary(self.excluded)==self.summary(),'分区统计不一致，请重新计算。')
        states={i:'excluded' if i in self.excluded else 'kept' if i in self.kept
                else 'recheck' if i in self.changed else 'auto' for i in self.keys}
        target=disk.export(self.excluded,states=states)
        self.dirty=bool(self.inactive)
        return source,target


if __name__=='__main__':
    import argparse
    parser=argparse.ArgumentParser(description='按原始 clusters.csv 数据行号排除整簇，另存统计与掩膜。')
    parser.add_argument('folder',type=Path)
    parser.add_argument('--exclude',nargs='+',type=int,required=True)
    parser.add_argument('--example',action='store_true')
    args=parser.parse_args()
    session=Review(args.folder)
    print(session.export(args.exclude,example=args.example))
