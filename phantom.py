"""Numerical illustration. No MRI, subject files or atlas required."""
from pathlib import Path
import json,sys
import numpy as np
from scipy import ndimage as nd
from PIL import Image
root=Path(__file__).resolve().parent
sys.path.insert(0,str(root/'software/PVS_Frangi'))
import engine
out=root/'theme/phantom'
out.mkdir(parents=True,exist_ok=True)
rng=np.random.default_rng(104)
shape=(120,128,40)
h,w,z=np.ogrid[:120,:128,-20:20]
step=np.full(3,.25)
noise=rng.normal(size=shape).astype('f')
im=1 + noise*.008 + nd.gaussian_filter(noise,.85)*.026 + nd.gaussian_filter(noise,4)*.9
im+=.02*np.cos((w+np.sin(h*.035)*16)*.12)
def line(x,y,rad,contrast):
    global im
    d2=np.full(shape[:2],np.inf)
    for i,j in zip(x,y):
        np.minimum(d2,(h[:,:,0]-j)**2+(w[:,:,0]-i)**2,out=d2)
    im-=contrast*np.exp(-.5*(d2[:,:,None]+z**2)/rad**2)
u=np.linspace(0,1,151)
line(17+83*u,84-57*u+7*np.sin(2*np.pi*u),1.88,.30)
line(51+13*u,69-46*u+4*np.sin(np.pi*u),1.38,.22)
line(75+33*u,95-28*u-4*np.sin(1.4*np.pi*u),1.58,.205)
line(19+11*u,39-8*u,1.55,.255)
line(94+11*u,57-7*u,1.46,.245)
line(43+6*u,98-2*u,1.40,.24)
im=im.astype('f')
roi=np.zeros(shape,bool);roi[5:-5,5:-5,10:31]=True
idx=np.where(roi)
v=np.stack([engine.response(im,idx,step,s) for s in engine.SCALES])
session=engine.Session.__new__(engine.Session)
session.xyz=np.array(idx);session.reg=np.full(len(idx[0]),2,dtype='uint8')
session.ok=np.ones_like(session.reg,bool);session.shape=shape
session.vox=.25**3;session.num=[0,1,len(session.reg)]
session.boundary=np.zeros_like(session.ok);session.keep_boundary=True
session.v=v;session.maximum=v.max(axis=0)
base=np.clip((im[:,:,20]-.54)/.65,0,1)
grey=np.stack([base]*3,axis=-1)
def save(name,a):
    Image.fromarray(np.rint(a*255).astype('uint8')).save(out/(name+'.png'))
save('signal',grey)
score=session.dense(session.maximum)[:,:,20]
palette=np.array([[12,21,33],[23,52,78],[40,125,165],[89,204,208],[255,212,90],[255,244,194]])/255
heat=np.stack([np.interp(score,[0,.008,.038,.079,.15,.28],k) for k in palette.T],axis=-1)
save('response',heat)
data={}
for th in [40,60,80]:
    for minimum in [1,2,5]:
        r=session.calc(threshold=th/1000,minimum=minimum)
        a=grey*.72
        a[session.dense(r['mask'])[:,:,20]==2]=[1,.81,.12]
        key=f'{th}-{minimum}'
        save(key,a)
        data[key]=[r['steps'][1]['threshold_voxels'],r['steps'][1]['before_volume_clusters'],r['summary'][1]['clusters'],r['summary'][1]['mm3']]
        print(key,data[key],[round(c['mm3'],2) for c in r['clusters']])
(out/'data.json').write_text(json.dumps(data,indent=2))
