"""Run through FSLeyes > File > Run script. Select loaded layers or browse for NIfTI files."""
import importlib.util
import sys
from pathlib import Path
import numpy as np
import wx
from wx.lib.scrolledpanel import ScrolledPanel
from fsl.data.image import Image


def start(parent, overlays, ctx, folder):
    from fsleyes import colourmaps
    old = getattr(parent, 'alpsSingleMask', None)
    if old:
        old.Raise()
        old.refresh()
        return
    spec = importlib.util.spec_from_file_location('training_alps', folder/'alps.py')
    calc = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(calc)

    class Calculator(wx.Frame):
        def __init__(self):
            super().__init__(parent, title='DTI-ALPS  |  单掩膜试用',
                             style=wx.DEFAULT_FRAME_STYLE | wx.FRAME_FLOAT_ON_PARENT)
            self.key = 'alps_'+str(id(self))
            self.result = None
            self.selected = [None]*4
            self.manual = [False]*4
            self.options = [[] for _ in range(4)]
            self.watch = {}
            self.history = None
            self.maskSeen = None
            self.alive = True
            self.lastdir = ''
            self.pane = p = ScrolledPanel(self)
            self.pane.SetBackgroundColour('#f4f7fa')
            box = wx.BoxSizer(wx.VERTICAL)
            p.SetSizer(box)
            def add(widget):
                box.Add(widget, 0, wx.EXPAND|wx.LEFT|wx.RIGHT|wx.TOP, 10)
            def text(label, bold=False, color='#23394a', size=10):
                w = wx.StaticText(p,label=label,style=wx.ST_NO_AUTORESIZE)
                font = w.GetFont()
                font.SetPointSize(size)
                if bold: font.SetWeight(wx.FONTWEIGHT_BOLD)
                w.SetFont(font)
                w.SetForegroundColour(color)
                return w
            def button(label, fn, width=-1):
                w = wx.Button(p,label=label, size=(width,-1),style=wx.BU_EXACTFIT)
                w.Bind(wx.EVT_BUTTON,fn)
                return w
            def row():
                r = wx.BoxSizer(wx.HORIZONTAL)
                add(r)
                return r
            def cell(r,w,grow=0):
                r.Add(w,grow,wx.ALIGN_CENTER_VERTICAL|wx.RIGHT,6)
            title = row()
            cell(title,text('DTI-ALPS  单掩膜',True,'#006b68',14),1)
            cell(title,button(' 刷新图层 ',self.refresh))
            add(text('同一例的张量、FA、V1 和一张标签图。初次使用请新建掩膜。',color='#486374'))
            fields = wx.FlexGridSizer(cols=3,vgap=4,hgap=6)
            fields.AddGrowableCol(1)
            self.choices = []
            for i,label in enumerate(calc.SINGLE_NAMES):
                fields.Add(text(label+(' · 可选' if i in (1,2) else ''),True),0,wx.ALIGN_CENTER_VERTICAL)
                w = wx.Choice(p,size=(190,-1))
                w.Bind(wx.EVT_CHOICE,lambda e,j=i:self.change(j))
                self.choices.append(w)
                fields.Add(w,1,wx.EXPAND)
                fields.Add(button(' 浏览 ',lambda e,j=i:self.browse(j),59))
            add(fields)
            line=row()
            cell(line,button(' 新建空白掩膜 ',self.create_mask),1)
            cell(line,button(' 保存掩膜 ',self.save_mask),1)
            self.undoBtn=button(' 撤销移动 ',self.undo)
            cell(line,self.undoBtn,1)
            self.toggleBtn=button(' 隐藏掩膜 ',self.toggle)
            cell(line,self.toggleBtn,1)
            add(text('普通浏览模式下，点轴位图选中心，再点对应行。重复放置只移动该区。',size=9))
            gridROI=wx.FlexGridSizer(cols=4,vgap=3,hgap=8)
            gridROI.AddGrowableCol(1)
            self.points=[]
            self.movers=[]
            self.locators=[]
            for k,role in enumerate(calc.ROLES,1):
                mark=text('  '+str(k)+'  '+role+'  ',True,color='#102537')
                mark.SetBackgroundColour(calc.COLOURS[k-1])
                gridROI.Add(mark,0,wx.ALIGN_CENTER_VERTICAL)
                point=text('未放置',color='#475661',size=9)
                point.SetMinSize((155,-1))
                self.points.append(point)
                gridROI.Add(point,1,wx.ALIGN_CENTER_VERTICAL)
                put=button(' 放在十字线 ',lambda e,i=k:self.place(i))
                go=button(' 定位 ',lambda e,i=k:self.locate(i))
                self.movers.append(put)
                self.locators.append(go)
                gridROI.Add(put,0,wx.EXPAND)
                gridROI.Add(go,0,wx.EXPAND)
            add(gridROI)
            self.strict=wx.CheckBox(p,label='按本课检查每区为单层 3×3（放置按钮固定画 3×3）')
            self.strict.SetValue(True)
            self.strict.Bind(wx.EVT_CHECKBOX,self.invalidate)
            add(self.strict)
            line = row()
            cell(line,text('ROI 核对',True,'#006b68',11))
            cell(line,text('投射看 Z，联合看 Y。请核实图上 R / L。',color='#486374',size=9),1)
            cell(line,button(' 检查输入 ',self.check))
            def grid(rows, columns):
                g=wx.FlexGridSizer(cols=len(columns),vgap=3,hgap=8)
                for j,c in enumerate(columns):
                    g.AddGrowableCol(j)
                    g.Add(text(c,color='#586e81',size=9),0,wx.ALIGN_CENTER_VERTICAL)
                labels=[]
                for name in rows:
                    g.Add(text(name),0,wx.ALIGN_CENTER_VERTICAL)
                    values=[]
                    for _ in columns[1:]:
                        w=text('—',True)
                        w.SetMinSize((52,-1))
                        g.Add(w,1,wx.EXPAND)
                        values.append(w)
                    labels.append(values)
                add(g)
                return labels
            self.qc = grid(calc.ROLES, ['区域','体素','FA 均值','均值 |Vx|','均值 |Vy|','均值 |Vz|'])
            self.status = text(' ',color='#25605c')
            self.status.SetMinSize((-1,38))
            add(self.status)
            add(text('扩散系数   × 10⁻³ mm²/s',True,'#006b68',11))
            self.coeffs = grid(['左侧','右侧'],['半球','Dxx 投射','Dxx 联合','Dyy 投射','Dzz 联合'])
            self.scores = grid(['ALPS'],['指数','左侧 L','右侧 R','双侧平均'])
            for w in self.scores[0]:
                w.SetForegroundColour('#00635e')
                w.SetFont(w.GetFont().Larger())
                w.SetMinSize((78,26))
            buttons = row()
            cell(buttons,button(' 查看公式 ',self.formula))
            self.runbtn = button(' 确认并计算 ',self.compute)
            self.runbtn.SetFont(self.runbtn.GetFont().Bold())
            cell(buttons,self.runbtn,1)
            self.savebtn=button(' 导出 CSV ',self.export)
            cell(buttons,self.savebtn,1)
            sr = row()
            cell(sr,text('导出编号 · 可选',color='#486374',size=9))
            self.subject = wx.TextCtrl(p)
            self.subject.SetHint('建议使用脱敏编号')
            cell(sr,self.subject,1)
            box.AddSpacer(12)
            rect=wx.GetClientDisplayRect()
            self.SetMinSize((475,390))
            self.SetClientSize((max(512,box.GetMinSize().width+25), min(rect.height-85,box.GetMinSize().height+8)))
            p.SetupScrolling(scroll_x=False)
            self.Bind(wx.EVT_CLOSE,self.close)
            self.Bind(wx.EVT_WINDOW_DESTROY,self.destroyed)
            overlays.addListener('overlays',self.key,self.queue_refresh)
            self.refresh()
            self.Show()
            wx.CallAfter(self.configure_initial)

        def label(self,img):
            return ctx.getDisplay(img).name or img.name

        def layer_names(self):
            return [self.label(x) if x is not None else '' for x in self.selected[:3]]+[
                f'{self.label(self.selected[3])}#{i}' for i in range(1,5)]

        def message(self,s,bad=False):
            self.status.SetForegroundColour('#a53824' if bad else '#00635e')
            self.status.SetLabel(s)
            self.status.Wrap(max(410,self.pane.GetClientSize().width-38))
            self.status.SetToolTip(s)
            self.status.SetMinSize((-1,max(38, (self.status.GetLabel().count('\n')+1)*23)))
            self.pane.Layout()
            self.pane.FitInside()

        def invalidate(self,*args):
            if not self.alive:return
            self.result=None
            self.savebtn.Disable()
            for row in self.qc+self.coeffs+self.scores:
                for w in row:w.SetLabel('—')
            self.message('投射区看蓝色，联合区看绿色。四区放好后，先检查再计算。')

        def observe(self):
            for im in self.watch.values():
                for topic in ('data','transform','header'):
                    im.deregister(self.key,topic=topic)
            self.watch = {id(im):im for im in self.selected if im is not None} if self.alive else {}
            for im in self.watch.values():
                for topic in ('data','transform','header'):
                    im.register(self.key,self.edited,topic=topic)

        def edited(self,source,topic,value):
            if not self.alive:return
            if not wx.IsMainThread():
                wx.CallAfter(self.edited,source,topic,value)
                return
            if source is self.selected[3]:
                self.history=None
                self.update_points()
            if self.result is not None or self.qc[0][0].GetLabel()!='—':
                self.invalidate()
                self.message('图层已修改，请重新检查并计算。',True)

        def queue_refresh(self,*args):
            if self.alive:
                self.invalidate()
                wx.CallAfter(self.refresh)

        def refresh(self,event=None):
            if not self.alive:return
            pool = [im for im in overlays if isinstance(im,Image)]
            for j,w in enumerate(self.choices):
                volumes = {0:6,2:3}.get(j)
                allowed=[im for im in pool if (len(im.shape)==3 if volumes is None else
                         len(im.shape)==4 and im.shape[3]==volumes)]
                im=self.selected[j]
                if im is not None and not any(x is im for x in allowed):
                    im=None
                    self.manual[j]=True
                if not self.manual[j]:
                    found=[x for x in allowed if calc.SINGLE_DEFAULT[j].casefold() in
                           (self.label(x).casefold(),x.name.casefold())]
                    im=found[0] if len(found)==1 else None
                self.selected[j]=im
                self.options[j]=[None]+allowed
                w.SetItems(['不使用' if j in (1,2) else '请选择…']+
                           [f'{pool.index(x)+1}  {self.label(x)}' for x in allowed])
                w.SetSelection(next(k for k,x in enumerate(self.options[j]) if x is im))
                w.SetToolTip(str(im.dataSource or im.name) if im is not None else '可从已加载图层中选择，也可浏览文件')
            self.observe()
            self.invalidate()
            self.update_points()

        def change(self,j):
            im=self.options[j][self.choices[j].GetSelection()]
            self.selected[j]=im
            self.manual[j]=True
            self.choices[j].SetToolTip(str(im.dataSource or im.name) if im is not None else '未选择')
            self.observe()
            self.invalidate()
            self.update_points()

        def browse(self,j):
            with wx.FileDialog(self,'选择'+calc.SINGLE_NAMES[j],defaultDir=self.lastdir,
                               wildcard='NIfTI (*.nii, *.nii.gz)|*.nii;*.nii.gz',
                               style=wx.FD_OPEN|wx.FD_FILE_MUST_EXIST) as dlg:
                if dlg.ShowModal()!=wx.ID_OK:return
                path=Path(dlg.GetPath())
            self.lastdir=str(path.parent)
            try:self.load_path(j,path)
            except Exception as e:self.message(str(e),True)

        def load_path(self,j,path):
            matches=[x for x in overlays if isinstance(x,Image) and x.dataSource and
                     Path(x.dataSource).resolve()==Path(path).resolve()]
            if len(matches)>1:raise ValueError('该文件已加载多次，请从下拉菜单选择具体图层。')
            img=matches[0] if matches else Image(str(path))
            n={0:6,2:3}.get(j)
            if not (len(img.shape)==3 if n is None else len(img.shape)==4 and img.shape[3]==n):
                raise ValueError(calc.SINGLE_NAMES[j]+'需要'+(f'{n} 卷图像。' if n else '一张三维图像。'))
            if not matches:
                previous=ctx.getSelectedOverlay()
                overlays.append(img)
                if j==2:
                    ctx.getDisplay(img).overlayType='rgbvector'
                if previous is not None:
                    ctx.getDisplay(img).enabled=(j!=0)
                    ctx.selectOverlay(previous)
            self.manual[j]=True
            self.selected[j]=img
            self.refresh()

        def configure_initial(self):
            if not self.alive:return
            try:
                if self.selected[3] is not None and self.selected[3].name=='roi_ALPS':
                    self.configure(self.selected[3])
                    self.update_points()
            except Exception as e:self.message(str(e),True)

        def configure(self,im):
            key='alps4areas'
            if not colourmaps.isLookupTableRegistered(key=key):
                lut=colourmaps.LookupTable(key,'ALPS (1-4)')
                lut.insert(0,'Background',(0.,0.,0.),False)
                for k,colour in enumerate(calc.COLOURS,1):
                    rgb=tuple(int(colour[i:i+2],16)/255 for i in (1,3,5))
                    lut.insert(k,calc.KEYS[k-1],rgb,True)
                colourmaps.registerLookupTable(lut,overlays,ctx)
            display=ctx.getDisplay(im)
            display.overlayType='label'
            ctx.getOpts(im).lut=key
            display.alpha=85
            display.enabled=True

        def update_points(self):
            if not self.alive:return
            im=self.selected[3]
            if im is not self.maskSeen:
                self.history=None
                self.maskSeen=im
            for point,move,go in zip(self.points,self.movers,self.locators):
                point.SetLabel('未放置')
                move.SetLabel('放在十字线')
                move.Disable()
                go.Disable()
            self.undoBtn.Enable(self.history is not None)
            self.toggleBtn.Enable(im is not None)
            if im is None:return
            try:
                calc.validate_grid(self.selected)
                data=calc.labels(im)
                for j,(point,move,go) in enumerate(zip(self.points,self.movers,self.locators)):
                    pos=calc.region(data,j+1)
                    move.Enable()
                    if len(pos):
                        go.Enable()
                        move.SetLabel('移至十字线')
                        xyz=', '.join(str(int(round(n))) for n in pos.mean(0))
                        point.SetLabel(f'{len(pos)} 体素   ({xyz})')
                self.toggleBtn.SetLabel('隐藏掩膜' if ctx.getDisplay(im).enabled else '显示掩膜')
                self.pane.Layout()
            except Exception as e:self.message(str(e),True)

        def navigation(self):
            for view in parent.viewPanels:
                if getattr(getattr(view,'toggleEditMode',None),'toggled',False):
                    raise ValueError('请先退出 Tools → Edit mode，再用十字线放置。')

        def create_mask(self,event=None):
            try:
                self.navigation()
                ref=self.selected[1] if self.selected[1] is not None else self.selected[0]
                if ref is None:raise ValueError('请先载入本例 dti_FA 或张量。')
                if self.selected[3] is not None and wx.MessageBox(
                        '新建独立的空白掩膜？当前掩膜会保留在图层列表里。','新建掩膜',
                        wx.YES_NO|wx.NO_DEFAULT|wx.ICON_QUESTION,self)!=wx.YES:return
                im=Image(np.zeros(ref.shape[:3],dtype=np.uint8),
                         xform=ref.voxToWorldMat,name='roi_ALPS')
                calc.validate_grid(self.selected[:3]+[im])
                before=self.selected[3]
                overlays.append(im)
                self.manual[3]=True
                self.selected[3]=im
                self.configure(im)
                if before is not None and before is not self.selected[1]:
                    ctx.getDisplay(before).enabled=False
                ctx.selectOverlay(im)
                self.refresh()
                self.message('已新建空白掩膜。点轴位图选定中心，再点「放在十字线」。')
            except Exception as e:self.message(str(e),True)

        def toggle(self,event=None):
            try:
                calc.validate_grid(self.selected)
                im=self.selected[3]
                calc.labels(im)
                dis=ctx.getDisplay(im)
                if dis.enabled:dis.enabled=False
                else:self.configure(im)
                self.update_points()
            except Exception as e:self.message(str(e),True)

        def place(self,k):
            try:
                self.navigation()
                calc.validate_grid(self.selected)
                im=self.selected[3]
                data=calc.labels(im)
                old=data.copy()
                world=np.asarray(ctx.worldLocation)
                point=(np.linalg.inv(im.voxToWorldMat)@np.r_[world,1.])[:3]
                changed=calc.put_area(data,k,point)
                if np.array_equal(old,changed):
                    self.message('中心没有改变。')
                    return
                self.configure(im)
                im[:]=changed
                self.history=(im,old,changed.copy())
                self.invalidate()
                self.update_points()
                self.message(f'{k} {calc.ROLES[k-1]} 已放置。点「定位」复核，画偏可直接移动。')
            except Exception as e:self.message(str(e),True)

        def undo(self,event=None):
            try:
                self.navigation()
                if self.history is None:return
                im,old,after=self.history
                if im is not self.selected[3] or not np.array_equal(calc.labels(im),after):
                    raise ValueError('掩膜已改变，不能撤销旧操作。')
                self.history=None
                im[:]=old
                self.invalidate()
                self.update_points()
                self.message('已撤销上一次面板放置或移动。')
            except Exception as e:self.message(str(e),True)

        def locate(self,k):
            try:
                im=self.selected[3]
                pos=calc.region(calc.labels(im),k)
                if not len(pos):raise ValueError('这个区域还没有放置。')
                anchor=pos[np.argmin(np.linalg.norm((pos-pos.mean(0))*im.pixdim[:3],axis=1))]
                ctx.worldLocation=(im.voxToWorldMat@np.r_[anchor,1])[:3]
                self.message(f'{k} {calc.ROLES[k-1]}  ·  体素坐标 '+str(tuple(map(int,anchor)))+'。')
            except Exception as e:self.message(str(e),True)

        def save_mask(self,event=None):
            try:
                calc.validate_grid(self.selected)
                im=self.selected[3]
                a=calc.labels(im)
                if not a.any():raise ValueError('掩膜还是空的，请先放置 ROI。')
                absent=[role for k,role in enumerate(calc.ROLES,1) if not (a==k).any()]
                if absent and wx.MessageBox('还缺 '+ '、'.join(absent)+'，要先保存草稿吗？',
                        '保存草稿',wx.YES_NO|wx.NO_DEFAULT|wx.ICON_QUESTION,self)!=wx.YES:return
                ref=self.selected[1] if self.selected[1] is not None else self.selected[0]
                base=str(Path(ref.dataSource).parent) if ref is not None and ref.dataSource else self.lastdir
                with wx.FileDialog(self,'保存一张四区掩膜',defaultDir=base,defaultFile='roi_ALPS.nii.gz',
                                   wildcard='NIfTI (*.nii.gz)|*.nii.gz',
                                   style=wx.FD_SAVE|wx.FD_OVERWRITE_PROMPT) as dlg:
                    if dlg.ShowModal()!=wx.ID_OK:return
                    path=Path(dlg.GetPath())
                if not path.name.endswith('.nii.gz'):raise ValueError('文件名请以 .nii.gz 结尾。')
                if any(getattr(other,'dataSource',None) and other is not im and
                       Path(other.dataSource).resolve()==path.resolve() for other in overlays):
                    raise ValueError('不能覆盖其他已加载的图像，请换名。')
                if path.exists() and (not im.dataSource or path.resolve()!=Path(im.dataSource).resolve()):
                    raise ValueError('请勿覆盖其他文件，请使用新名称。')
                im.save(str(path))
                self.lastdir=str(path.parent)
                self.message('掩膜已保存为 '+path.name+'。')
            except Exception as e:self.message(str(e),True)


        def display_qc(self,info,warnings):
            for widgets, row in zip(self.qc,info):
                vals=[str(row['n']), '—' if row['fa'] is None else f"{row['fa']:.3f}"]
                vals+=['—']*3 if row['direction'] is None else [f'{v:.3f}' for v in row['direction']]
                for w,v in zip(widgets,vals):w.SetLabel(v)
            self.message('；'.join(warnings) if warnings else
                         '网格一致，四区标签齐全，左右相对次序通过。',bool(warnings))

        def check(self,event=None):
            self.invalidate()
            try:
                with wx.BusyCursor():
                    _,info,warnings=calc.inspect_inputs(calc.separate(self.selected,self.strict.GetValue()))
                if self.selected[1] is None:warnings.append('未载入 FA')
                if self.selected[2] is None:warnings.append('未载入 V1，未检查主方向')
                if not self.strict.GetValue():warnings.append('未限制单层 3×3')
                self.display_qc(info,warnings)
            except Exception as e:self.message(str(e),True)

        def compute(self,event=None):
            self.invalidate()
            try:
                with wx.BusyCursor():
                    result=calc.single_result(self.selected,self.strict.GetValue())
                self.display_qc(result['qc'], result['warnings'])
                for row,values in zip(self.coeffs,result['coefficients']):
                    for w,v in zip(row,values):w.SetLabel(f'{v*1000:.6f}')
                for w,v in zip(self.scores[0],result['alps']):w.SetLabel(f'{v:.4f}')
                self.result=result
                self.savebtn.Enable()
            except Exception as e:self.message(str(e),True)

        def formula(self,event):
            wx.MessageBox('单侧 ALPS = (Dxx 投射 + Dxx 联合) / (Dyy 投射 + Dzz 联合)\n'
                          '双侧 ALPS = (左侧 ALPS + 右侧 ALPS) / 2\n\n'
                          '取 DTIFIT 张量第 0、3、5 卷的 ROI 均值。先计算，再舍入显示。\n'
                          '屏幕扩散系数的单位为 10⁻³ mm²/s，CSV 中为 mm²/s。\n'
                          'FA、V1 仅帮助核对。左右检查比较相对位置，仍需人工核实解剖与头位。',
                          'DTI-ALPS 计算公式',parent=self)

        def write_csv(self,path):
            if self.result is None: raise ValueError('请先确认并计算。')
            current=calc.single_result(self.selected,self.strict.GetValue())
            if current!=self.result:
                self.invalidate()
                raise ValueError('数据已变化，请重新计算后再导出。')
            calc.export(path,current,self.layer_names(),self.subject.GetValue())

        def export(self,event):
            with wx.FileDialog(self,'导出 ALPS 结果',defaultFile='ALPS_result.csv',
                               wildcard='CSV (*.csv)|*.csv',
                               style=wx.FD_SAVE|wx.FD_OVERWRITE_PROMPT) as dlg:
                if dlg.ShowModal()!=wx.ID_OK:return
                path=Path(dlg.GetPath())
            try:
                requested=path
                if not path.suffix:path=path.with_suffix('.csv')
                if path.suffix.lower()!='.csv':raise ValueError('请使用 .csv 扩展名。')
                if path.exists() and path!=requested:raise ValueError('文件已存在，请选择其他文件名。')
                self.write_csv(path)
                self.message('已导出 '+path.name+'，扩散系数使用 mm²/s。')
            except Exception as e:self.message(str(e),True)

        def cleanup(self):
            if not self.alive:return
            self.alive=False
            self.observe()
            overlays.removeListener('overlays',self.key)
            if getattr(parent,'alpsSingleMask',None) is self:parent.alpsSingleMask=None

        def destroyed(self,event):
            if event.GetEventObject() is self:self.cleanup()
            event.Skip()

        def close(self,event):
            self.cleanup()
            self.Destroy()

    parent.alpsSingleMask=Calculator()


start(frame,overlayList,displayCtx,Path(sys._getframe().f_code.co_filename).resolve().parent)
