"""Run from FSLeyes (File > Run script) or launch.sh. No plugin installation."""
import runpy, os, sys, importlib.util, threading, traceback
from pathlib import Path
import wx
import wx.lib.scrolledpanel as scrolled

def setup(parent, overlays, ortho_type, directory):
    def module(name):
        spec=importlib.util.spec_from_file_location('fg_pvs_'+name,directory/(name+'.py'))
        result=importlib.util.module_from_spec(spec)
        spec.loader.exec_module(result)
        return result
    eng=module('engine')
    layers=module('layers')
    controls=module('controls')
    try:
        initial=controls.read_settings(runpy.run_path(str(directory/'run_frangi.py')))
    except Exception as error:
        wx.MessageBox('请检查 run_frangi.py 顶部的参数。\n'+str(error),'Frangi',parent=parent)
        return
    ortho=next((p for p in parent.viewPanels if isinstance(p,ortho_type)),None)
    if ortho is None:
        wx.MessageBox('请切换至 Ortho view 三视图后再运行脚本。','Frangi',parent=parent)
        return
    if len(overlays):
        wx.MessageBox('请在没有图层的新 FSLeyes 三视图中启动，以免与其他病例混淆。','Frangi',parent=parent)
        return
    work=os.environ.get('PVS_FRANGI_WORK')
    if not work:
        dlg=wx.DirDialog(parent,'选择已经完成 FAST、FIRST、FLIRT 的 work_pvs 文件夹')
        try:
            if dlg.ShowModal()!=wx.ID_OK:return
            work=dlg.GetPath()
        finally:dlg.Destroy()
    work=Path(work)
    class Panel(wx.Frame):
        def __init__(self):
            super().__init__(parent,title='PVS 定量   ·   Frangi 3D',style=wx.DEFAULT_FRAME_STYLE|wx.FRAME_FLOAT_ON_PARENT)
            self.alive=True
            self.session=None;self.result=None;self.timer=None
            self.Bind(wx.EVT_CLOSE,self.close)
            pane=scrolled.ScrolledPanel(self)
            layout=wx.BoxSizer(wx.VERTICAL)
            pane.SetSizer(layout)
            def add(w):
                layout.Add(w,0,wx.EXPAND|wx.LEFT|wx.RIGHT|wx.TOP,9)
                return w
            def label(t,bold=False):
                w=wx.StaticText(pane,label=t)
                if bold:w.SetFont(w.GetFont().Bold())
                return add(w)
            def choice(items,callback):
                w=add(wx.Choice(pane,choices=items));w.SetSelection(0)
                w.Bind(wx.EVT_CHOICE,callback)
                return w
            def check(t,value,callback):
                w=add(wx.CheckBox(pane,label=t));w.SetValue(value)
                w.Bind(wx.EVT_CHECKBOX,callback)
                return w
            def section(text):
                w=label(text,True)
                w.SetForegroundColour(wx.Colour(24,107,122))
                return w
            def slider(title,initial,upper,unit,factor,digits):
                row=wx.BoxSizer(wx.HORIZONTAL)
                caption=wx.StaticText(pane,label=title)
                bar=wx.Slider(pane,value=initial,minValue=1,maxValue=upper)
                bar.SetMinSize((110,-1))
                field=wx.TextCtrl(pane,size=(72,-1),style=wx.TE_RIGHT)
                row.Add(caption,0,wx.ALIGN_CENTER_VERTICAL|wx.RIGHT,6)
                row.Add(bar,1,wx.ALIGN_CENTER_VERTICAL)
                row.Add(field,0,wx.ALIGN_CENTER_VERTICAL|wx.LEFT,6)
                row.Add(wx.StaticText(pane,label=unit,size=(36,-1)),0,wx.ALIGN_CENTER_VERTICAL|wx.LEFT,4)
                add(row)
                def slide(evt):
                    field.ChangeValue(f'{bar.GetValue()/factor:.{digits}f}')
                    self.queue()
                bar.Bind(wx.EVT_SLIDER,slide)
                field.Bind(wx.EVT_TEXT,self.queue)
                return bar,field
            self.updating=False
            section('01    筛选参数    /    '+work.parent.name)
            self.slider,self.tau=slider('响应阈值',60,450,'',1000,3)
            self.volume,self.minvol=slider('最小体积',100,1000,'mm³',100,2)
            row=wx.BoxSizer(wx.HORIZONTAL)
            for value in (1,2,5):
                button=wx.Button(pane,label='%d mm³'%value,style=wx.BU_EXACTFIT)
                button.Bind(wx.EVT_BUTTON,lambda e,v=value:self.minvol.SetValue('%.2f'%v))
                row.Add(button,1,wx.RIGHT,5)
            self.reset=wx.Button(pane,label='恢复脚本参数')
            self.reset.Bind(wx.EVT_BUTTON,self.defaults)
            row.Add(self.reset,2)
            add(row)
            self.tau.SetToolTip('0.001–0.450，最多三位小数。看橙色叠图核对阈值。')
            self.minvol.SetToolTip('0.01–10.00 mm³，最多两位小数。体积范围包括上下限。')
            self.gate=check('FLAIR 排除高信号和无信号体素',True,self.queue)
            self.voxinfo=label('正在读取体素大小…')
            self.more=wx.ToggleButton(pane,label='展开高级设置   ·   尺度、体积上限、白质分区')
            self.more.Bind(wx.EVT_TOGGLEBUTTON,self.expand)
            add(self.more)
            self.advanced=wx.BoxSizer(wx.VERTICAL)
            def advanced(w):
                self.advanced.Add(w,0,wx.EXPAND|wx.BOTTOM,5)
                return w
            self.scale=advanced(wx.Choice(pane,choices=['多尺度最大值   0.6 / 1.0 / 1.4 mm','单尺度   0.6 mm','单尺度   1.0 mm','单尺度   1.4 mm']))
            self.scale.Bind(wx.EVT_CHOICE,self.queue)
            row=wx.BoxSizer(wx.HORIZONTAL)
            row.Add(wx.StaticText(pane,label='最大体积  mm³'),0,wx.ALIGN_CENTER_VERTICAL|wx.RIGHT,6)
            self.maxvol=wx.TextCtrl(pane,size=(78,-1))
            self.maxvol.Bind(wx.EVT_TEXT,self.queue)
            row.Add(self.maxvol,1)
            advanced(row)
            self.div=advanced(wx.CheckBox(pane,label='另计上方白质，起始层 Z 从 0 起算'))
            self.div.Bind(wx.EVT_CHECKBOX,self.queue)
            self.z=advanced(wx.SpinCtrl(pane,min=1,max=999,value='1',initial=1))
            self.z.Enable(False)
            self.z.Bind(wx.EVT_TEXT,self.queue)
            layout.Add(self.advanced,0,wx.EXPAND|wx.LEFT|wx.RIGHT,9)
            layout.Hide(self.advanced,recursive=True)
            section('02    逐步查看    /    T1 与 FLAIR')
            self.view=choice(['最终候选   ·   红色 BG，黄色 WM','管状响应   ·   连续热图','搜索范围   ·   红色 BG，黄色 WM','FLAIR 排除范围   ·   蓝色参考图','上方白质候选   ·   青色','隐藏叠图，查看底图','响应达标   ·   FLAIR 筛选前，橙色','体积筛选前   ·   青色'],self.redraw)
            self.back=check('切换到 FLAIR 底图（仅改变显示）',False,self.background)
            self.progress=label('正在准备搜索区…\n')
            self.drop=label('等待体积筛选…')
            section('03    分区结果    /    候选簇、体积、占比')
            self.stats=label('等待计算…\n',True)
            self.pick=add(wx.Choice(pane))
            self.pick.Bind(wx.EVT_CHOICE,self.locate)
            self.msg=label('准备中…')
            self.save=add(wx.Button(pane,label='导出 NIfTI、CSV 和参数'))
            self.save.Bind(wx.EVT_BUTTON,self.export)
            label('BG 为基底节核团，WM 为幕上白质。候选需复核。')
            layout.AddSpacer(15)
            self.pane=pane
            self.defaults()
            pane.SetupScrolling(scroll_x=False)
            self.SetSize((478,min(813,wx.GetClientDisplayRect().height-60)))
            self.SetMinSize((385,425))
            pane.Disable()
            self.Show()
            threading.Thread(target=self.load,daemon=True).start()
        def expand(self,event):
            show=self.more.GetValue()
            self.more.SetLabel('收起高级设置' if show else '展开高级设置   ·   尺度、体积上限、白质分区')
            self.pane.GetSizer().Show(self.advanced,show,recursive=True)
            self.pane.Layout()
            self.pane.SetupScrolling(scroll_x=False,scrollToTop=False)
        def close(self,event):
            self.alive=False
            if self.timer:self.timer.Stop()
            event.Skip()
        def status(self,t):
            if self.alive and self:
                self.msg.SetLabel(t);self.msg.Wrap(408);self.pane.Layout();self.pane.FitInside()
        def error(self,msg):
            if self.alive and self:
                self.status('操作未完成，请核对输入或查看终端。')
                wx.MessageBox(msg,'Frangi',wx.OK|wx.ICON_ERROR,parent=self)
        def load(self):
            try:
                cache=eng.prepare(work,lambda t:wx.CallAfter(self.status,t))
                s=eng.Session(work,cache)
                wx.CallAfter(self.ready,s)
            except Exception as e:
                traceback.print_exc();wx.CallAfter(self.error,str(e))
        def ready(self,s):
            if not self.alive or not self:return
            try:
                self.img=layers.Layers(overlays,ortho.displayCtx,work)
                self.z.SetRange(1,s.shape[2]-1)
                self.z.SetValue(s.shape[2]//2)
                self.div.Enable(s.axial)
                self.pane.Enable()
                self.session=s
                self.recompute()
                if self.result and self.result['clusters']:
                    self.pick.SetSelection(1);self.locate()
            except Exception as e:
                traceback.print_exc();self.error(str(e))
        def defaults(self,event=None):
            self.updating=True
            self.tau.ChangeValue('%.3f'%initial['threshold'])
            self.minvol.ChangeValue('%.2f'%initial['minimum'])
            self.maxvol.ChangeValue(str(initial['maximum']))
            self.slider.SetValue(round(initial['threshold']*1000))
            self.volume.SetValue(round(initial['minimum']*100))
            self.scale.SetSelection(initial['scale']+1)
            self.gate.SetValue(initial['gate']);self.div.SetValue(False)
            self.view.SetSelection(0);self.back.SetValue(False)
            self.updating=False
            self.background();self.queue()
        def queue(self,event=None):
            if self.session is None or self.updating:return
            self.z.Enable(self.div.GetValue())
            self.result=None
            self.save.Disable();self.pick.Disable()
            self.stats.SetLabel('正在更新…');self.progress.SetLabel('');self.drop.SetLabel('')
            if self.timer:self.timer.Stop()
            self.timer=wx.CallLater(270,self.recompute)
        def options(self):
            def number(field,name):
                try:return float(field.GetValue())
                except ValueError:raise ValueError(name+'请输入数字。')
            opts=controls.read_settings(dict(THRESHOLD=number(self.tau,'响应阈值'),
                MIN_MM3=number(self.minvol,'最小体积'),MAX_MM3=number(self.maxvol,'最大体积'),
                SCALE_MM=['max',*eng.SCALES][self.scale.GetSelection()],USE_FLAIR=self.gate.GetValue()))
            self.slider.SetValue(round(opts['threshold']*1000))
            self.volume.SetValue(round(opts['minimum']*100))
            if self.div.GetValue():opts['first_z']=self.z.GetValue()
            return opts
        def recompute(self):
            if not self.alive or not self:return
            self.result=None;self.save.Disable()
            try:
                import math
                opts=self.options()
                r=self.session.calc(**opts)
                self.result=r
                n=math.ceil((opts['minimum']-1e-6)/self.session.vox)
                sc='多尺度' if opts['scale']==-1 else 'σ = %.1f mm'%eng.SCALES[opts['scale']]
                self.voxinfo.SetLabel('%s   ·   每簇至少 %d 体素   ·   上限 %g mm³'%(sc,n,opts['maximum']))
                self.progress.SetLabel('\n'.join(
                  '%s   响应达标 %d → %s %d 体素 → %d 簇'%(t['region'],t['threshold_voxels'],
                  'FLAIR 后' if opts['gate'] else '未筛 FLAIR',t['after_flair_voxels'],t['before_volume_clusters'])
                  for t in r['steps']))
                self.drop.SetLabel('体积筛除   ' + '    '.join('%s 过小 %d / 过大 %d'%(
                    t['region'],t['too_small'],t['too_large']) for t in r['steps']))
                desc=[]
                for row in r['summary']:
                    name={'BG':'BG 核团','WM':'WM 白质','WM_above':'其中上方'}[row['region']]
                    desc.append('%s    %d 簇    %.2f mm³    %.4f%%' % (name,row['clusters'],row['mm3'],row['pct']))
                self.stats.SetLabel('\n'.join(desc))
                self.redraw()
                self.save.Enable()
            except Exception as e:
                self.stats.SetLabel('当前参数无效，旧叠图已隐藏。')
                self.drop.SetLabel('');self.progress.SetLabel('请核对参数。');self.voxinfo.SetLabel('等待有效输入')
                self.pick.Clear();self.pick.Disable();self.status(str(e))
                if not isinstance(e,ValueError):traceback.print_exc()
                self.result=None
                self.img.show(self.session,None,5)
        def background(self,event=None):
            if self.session:self.img.background(self.back.GetValue())
        def redraw(self,event=None):
            if not self.result:return
            mode=self.view.GetSelection()
            r=self.result
            self.img.show(self.session,r,mode)
            self.items=[c for c in r['clusters'] if mode!=4 or c['band'] in ('above','cross')]
            self.pick.SetItems(['%s  (%d, %d, %d)   %.2f mm³'%(c['region'],c['x'],c['y'],c['z'],c['mm3']) for c in self.items])
            self.pick.Enable(bool(self.items))
            if self.items:
                self.pick.Insert('选择候选定位    ·    共 %d 簇'%len(self.items),0)
                self.pick.SetSelection(0)
            if mode==4 and r['cfg']['first_z'] is None:self.status('请先勾选另计上方白质，并核对 Z。')
            elif len(r['summary'])==3:self.status('跨界 %d 簇，体积仅计入区内部分。下拉定位整簇峰值。'%r['summary'][2]['crossing'])
            elif not self.items:self.status('当前无候选，可查看体积筛选前的叠图。')
            elif mode==1:self.status('热图随尺度变化。调阈值或体积后请看最终候选。')
            elif mode==3 and not r['cfg']['flair_gate']:self.status('FLAIR 筛选已关闭，蓝色仅为参考。')
            else:self.status('从列表选择候选定位。每区占比以本区搜索体积为分母。')
        def locate(self,event=None):
            i=self.pick.GetSelection()-1
            if i<0 or i>=len(self.items):return
            c=self.items[i]
            self.img.move([c['x'],c['y'],c['z']])
            self.status('整簇峰值 %.3f，尺度 %.1f mm，Z %d–%d。'%(c['peak'],c['sigma_mm'],c['z_min'],c['z_max']))
        def export(self,event):
            if self.result is None:return
            try:
                with wx.BusyCursor():
                    output=self.session.export(self.result)
                wx.MessageBox('已保存当前参数的计算结果。手动修改图层不会计入。\n'+str(output),'Frangi',parent=self)
            except Exception as e:
                traceback.print_exc();self.error(str(e))
    parent.frangiTeachingPanel=Panel()

setup(frame,overlayList,OrthoPanel,Path(sys._getframe().f_code.co_filename).resolve().parent)
