"""Layers managed by the teaching panel in its own FSLeyes window."""
import numpy as np
import nibabel as nib
from fsl.data.image import Image

class Layers:
    def __init__(self,ols,ctx,work):
        self.ols,self.ctx=ols,ctx
        self.base=Image(str(work/'T1w_brain_restore.nii.gz'),name='T1 · FAST')
        self.fl=Image(str(work/'FLAIR_in_T1.nii.gz'),name='FLAIR · T1 grid')
        ols.append(self.base)
        ols.append(self.fl)
        ctx.getDisplay(self.fl).enabled=False
        ctx.selectOverlay(self.base)
        self.managed=[]

    def background(self,flair):
        self.ctx.getDisplay(self.fl).enabled=flair

    def move(self,voxel):
        opts=self.ctx.getOpts(self.base)
        self.ctx.location=opts.transformCoords([voxel],'voxel','display')[0]

    def show(self,session,result,mode):
        pos=list(self.ctx.location)
        for layer in self.managed:
            if layer in self.ols:self.ols.remove(layer)
        self.managed=[]
        def add(a,name,colour=None):
            if not np.any(a):return
            hdr=session.ref.header.copy()
            hdr.set_data_dtype(a.dtype)
            hdr.set_intent('none')
            im=Image(nib.Nifti1Image(session.dense(a),session.ref.affine,hdr),name=name)
            self.managed.append(im)
            if colour:
                self.ols.append(im,overlayType='mask')
                disp=self.ctx.getDisplay(im)
                disp.overlayType='mask'
                opt=self.ctx.getOpts(im)
                opt.colour=colour
                opt.threshold.x=(.5,1.01)
                disp.alpha=85
            else:
                self.ols.append(im,overlayType='volume')
                opt=self.ctx.getOpts(im)
                opt.cmap='red-yellow'
                opt.displayRange.x=(0,.20)
                opt.clippingRange.xlo=.002
                self.ctx.getDisplay(im).alpha=85
        if mode in (0,2):
            mask=result['mask'] if mode==0 else session.reg
            for j,(reg,colour) in enumerate([('BG',(1,.16,.13,1)),('WM',(1,.85,0,1))],1):
                add((mask==j).astype('uint8'),reg+(' · candidate' if mode==0 else ' · domain'),colour)
                if mode==2:self.ctx.getDisplay(self.managed[-1]).alpha=34
        elif mode==1:
            add(result['score'],'Frangi · before FLAIR')
        elif mode==3:
            add((~session.ok).astype('uint8'),'FLAIR · excluded',(.12,.6,1,1))
        elif mode==6:
            add(result['strong'].astype('uint8'),'Threshold pass',(1,.55,.1,1))
        elif mode==7:
            add(result['allowed'].astype('uint8'),'Before volume',(0,.93,.90,1))
        elif mode==4:
            z=result['cfg']['first_z']
            if z is not None:
                add(((result['mask']==2)&(session.xyz[2]>=z)).astype('uint8'),'WM · above',(0,.95,.83,1))
        self.ctx.selectOverlay(self.base)
        self.ctx.location=pos
