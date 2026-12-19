"""Run through FSLeyes > File > Run script. Select loaded layers or browse for NIfTI files."""
import importlib.util
import sys
from pathlib import Path
import numpy as np
import wx
from wx.lib.scrolledpanel import ScrolledPanel
from fsl.data.image import Image


def start(parent, overlays, ctx, folder):
    old = getattr(parent, 'alpsCalculator', None)
    if old:
        old.Raise()
        old.refresh()
        return
    # The download includes the same calculation module as the single-mask panel.
    engine = folder/'alps.py'
    if not engine.is_file():
        engine = folder.parent/'ALPS_SingleMask'/'alps.py'
    spec = importlib.util.spec_from_file_location('training_alps', engine)
    calc = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(calc)

    class Calculator(wx.Frame):
        def __init__(self):
            super().__init__(parent, title='DTI-ALPS  |  四掩膜',
                             style=wx.DEFAULT_FRAME_STYLE | wx.FRAME_FLOAT_ON_PARENT)
            self.key = 'alps_'+str(id(self))
            self.result = None
            self.selected = [None]*7
            self.manual = [False]*7
            self.options = [[] for _ in range(7)]
            self.watch = {}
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
            cell(title,text('DTI-ALPS  四掩膜',True,'#006b68',14),1)
            cell(title,button(' 刷新图层 ',self.refresh))
            add(text('选择同一受试者的 DTIFIT 张量和四张掩膜。FA、V1 可选。',color='#486374'))
            fields = wx.FlexGridSizer(cols=4,vgap=4,hgap=6)
            fields.AddGrowableCol(1)
            self.choices = []
            for i,label in enumerate(calc.NAMES):
                fields.Add(text(label+(' · 可选' if i in (1,2) else ''),True),0,wx.ALIGN_CENTER_VERTICAL)
                w = wx.Choice(p,size=(190,-1))
                w.Bind(wx.EVT_CHOICE,lambda e,j=i:self.change(j))
                self.choices.append(w)
                fields.Add(w,1,wx.EXPAND)
                fields.Add(button(' 浏览 ',lambda e,j=i:self.browse(j),59))
                if i>=3:
                    fields.Add(button(' 定位 ',lambda e,j=i:self.locate(j),59))
                else:
                    fields.AddSpacer(1)
            add(fields)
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

        def label(self,img):
            return ctx.getDisplay(img).name or img.name

        def layer_names(self):
            return [self.label(x) if x is not None else '' for x in self.selected]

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
            self.message('请先核实 ROI 位置，再点击“确认并计算”。')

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
                    found=[x for x in allowed if calc.DEFAULT[j].casefold() in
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

        def change(self,j):
            im=self.options[j][self.choices[j].GetSelection()]
            self.selected[j]=im
            self.manual[j]=True
            self.choices[j].SetToolTip(str(im.dataSource or im.name) if im is not None else '未选择')
            self.observe()
            self.invalidate()

        def browse(self,j):
            with wx.FileDialog(self,'选择'+calc.NAMES[j],defaultDir=self.lastdir,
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
                raise ValueError(calc.NAMES[j]+'需要'+(f'{n} 卷图像。' if n else '一张三维图像。'))
            if not matches:
                previous=ctx.getSelectedOverlay()
                overlays.append(img)
                if previous is not None:
                    ctx.getDisplay(img).enabled=False
                    ctx.selectOverlay(previous)
            self.manual[j]=True
            self.selected[j]=img
            self.refresh()

        def locate(self,j):
            try:
                img=self.selected[j]
                pos=calc.mask_positions(img,calc.NAMES[j])
                anchor=pos[np.argmin(np.linalg.norm((pos-pos.mean(0))*img.pixdim[:3],axis=1))]
                ctx.worldLocation=(img.voxToWorldMat@np.r_[anchor,1])[:3]
                self.message(calc.NAMES[j]+'  ·  体素坐标 '+str(tuple(map(int,anchor)))+'，请核实解剖位置。')
            except Exception as e:self.message(str(e),True)

        def display_qc(self,info,warnings):
            for widgets, row in zip(self.qc,info):
                vals=[str(row['n']), '—' if row['fa'] is None else f"{row['fa']:.3f}"]
                vals+=['—']*3 if row['direction'] is None else [f'{v:.3f}' for v in row['direction']]
                for w,v in zip(widgets,vals):w.SetLabel(v)
            self.message('；'.join(warnings) if warnings else
                         '网格一致，四个掩膜非空、互不重叠，左右相对次序通过。',bool(warnings))

        def check(self,event=None):
            self.invalidate()
            try:
                with wx.BusyCursor():
                    _,info,warnings=calc.inspect_inputs(self.selected)
                self.display_qc(info,warnings)
            except Exception as e:self.message(str(e),True)

        def compute(self,event=None):
            self.invalidate()
            try:
                with wx.BusyCursor():
                    result=calc.calculate(self.selected)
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
            current=calc.calculate(self.selected)
            if current!=self.result:
                self.invalidate()
                raise ValueError('数据已变化，请重新计算后再导出。')
            calc.export(path,current,self.layer_names(),self.subject.GetValue())

        def export(self,event):
            with wx.FileDialog(self,'导出 ALPS 结果',defaultFile='ALPS_four.csv',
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
            if getattr(parent,'alpsCalculator',None) is self:parent.alpsCalculator=None

        def destroyed(self,event):
            if event.GetEventObject() is self:self.cleanup()
            event.Skip()

        def close(self,event):
            self.cleanup()
            self.Destroy()

    parent.alpsCalculator=Calculator()


start(frame,overlayList,displayCtx,Path(sys._getframe().f_code.co_filename).resolve().parent)
