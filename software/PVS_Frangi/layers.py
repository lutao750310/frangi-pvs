"""Layers managed by the teaching panel in its own FSLeyes window."""
import numpy as np
import nibabel as nib
from fsl.data.image import Image

def zoom_controls(parent, get_layers):
    """Shared controls for the two teaching windows."""
    import wx
    row=wx.BoxSizer(wx.HORIZONTAL)
    modes=[('全脑复位','full','恢复三个视图的完整范围，保留选中的候选（Alt + R 也可重置显示）'),
           ('回到候选','target','在当前倍率下回到选中的峰值。未选中时使用当前十字线'),
           ('看周围','context','放大到约三倍，以候选为中心看周围结构'),
           ('看细节','detail','放大到约八倍，以候选为中心看局部及相邻层')]
    for i,(title,mode,tip) in enumerate(modes):
        btn=wx.Button(parent,label=title,style=wx.BU_EXACTFIT)
        btn.SetToolTip(tip)
        def press(event,mode=mode):
            img=get_layers()
            if img is not None:img.view(mode)
        btn.Bind(wx.EVT_BUTTON,press)
        row.Add(btn,1,wx.LEFT if i else 0,5 if i else 0)
    return row

class Layers:
    def __init__(self,ols,ortho,work):
        ctx=ortho.displayCtx
        self.ortho=ortho
        self.target=None
        self.ols,self.ctx=ols,ctx
        self.base=Image(str(work/'T1w_brain_restore.nii.gz'),name='T1 · FAST')
        self.fl=Image(str(work/'FLAIR_in_T1.nii.gz'),name='FLAIR · T1 grid')
        ols.append(self.base)
        ols.append(self.fl)
        ctx.getDisplay(self.fl).enabled=False
        ctx.selectOverlay(self.base)
        self.managed=[]
        self.listener='PVSZoom_%s'%id(self)
        self.pending=False
        for c in ortho.getGLCanvases():
            c.opts.addListener('zoom',self.listener,self._zoom_changed)

    def detach(self):
        if self.listener and self.ortho:
            for c in self.ortho.getGLCanvases():
                if c and c.opts:c.opts.removeListener('zoom',self.listener)
        self.listener=None

    def _zoom_changed(self,*args):
        # Wait until the three zoom bindings have updated their bounds.
        import wx
        if not self.pending:
            self.pending=True
            wx.CallAfter(self._keep_visible)

    def _keep_visible(self):
        self.pending=False
        if not self.listener or not self.ortho or self.base not in self.ols:return
        pos=self.ctx.location
        for c in self.ortho.getGLCanvases():
            if not c or not c.opts:continue
            o=c.opts
            x,y=pos[o.xax],pos[o.yax]
            b=o.displayBounds
            if not (b.xlo<=x<=b.xhi and b.ylo<=y<=b.yhi):
                if o.zoom<=100:c.resetDisplay()
                else:c.centreDisplayAt(x,y)

    def background(self,flair):
        self.ctx.getDisplay(self.fl).enabled=flair

    def move(self,voxel):
        self.target=tuple(voxel)
        self.view('target')

    def view(self,mode):
        """Changing display location alone leaves the zoomed canvases behind."""
        if self.base not in self.ols:return
        if self.target is not None:
            opts=self.ctx.getOpts(self.base)
            self.ctx.location=opts.transformCoords([self.target],'voxel','display')[0]
        if mode=='full':
            self.ortho.resetDisplay()
            return
        canvases=self.ortho.getGLCanvases()
        if mode in ('context','detail'):
            # FSLeyes zoom values have a cubic response. Use view fractions.
            scale=1/3 if mode=='context' else 1/8
            zoom=float(canvases[0].scaleToZoom(scale))
            scene=self.ortho.sceneOpts
            scene.zoom=zoom
            # A Ctrl-wheel adjustment may have changed just one canvas.
            scene.xzoom=scene.yzoom=scene.zzoom=zoom
        xyz=self.ctx.location
        for canvas in canvases:
            op=canvas.opts
            if op.zoom<=100:
                canvas.resetDisplay()
            else:
                canvas.centreDisplayAt(xyz[op.xax],xyz[op.yax])
                canvas.Refresh()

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
        elif mode==8:
            # Use the same 18-connectivity as the engine, only when requested.
            from scipy import ndimage as ndi
            src=session.dense(result['mask']==2)
            hit=ndi.binary_propagation(src & session.dense(session.boundary),
                                       structure=ndi.generate_binary_structure(3,2),mask=src)
            add(hit[tuple(session.xyz)].astype('uint8'),'WM · boundary clusters',(.8,.35,1,1))
        elif mode==4:
            z=result['cfg']['first_z']
            if z is not None:
                add(((result['mask']==2)&(session.xyz[2]>=z)).astype('uint8'),'WM · above',(0,.95,.83,1))
        self.ctx.selectOverlay(self.base)
        self.ctx.location=pos
