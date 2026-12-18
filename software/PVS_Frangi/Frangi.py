"""Run from FSLeyes (File > Run script) or launch.sh. No plugin installation."""
import runpy, os, sys, importlib.util, threading, traceback
from pathlib import Path
import wx
import wx.lib.scrolledpanel as scrolled

def setup(parent, overlays, ortho_type, directory, resume=None):
    def module(name):
        spec=importlib.util.spec_from_file_location('fg_pvs_'+name,directory/(name+'.py'))
        result=importlib.util.module_from_spec(spec)
        spec.loader.exec_module(result)
        return result
    eng=module('engine')
    layers=module('layers')
    controls=module('controls')
    ui=module('panel_text')
    review=module('review_export')
    try:
        initial=controls.read_settings(runpy.run_path(str(directory/'run_frangi.py')))
    except Exception as error:
        wx.MessageBox('请检查 run_frangi.py 顶部的参数。\n'+str(error),'Frangi',parent=parent)
        return
    ortho=next((p for p in parent.viewPanels if isinstance(p,ortho_type)),None)
    if ortho is None:
        wx.MessageBox('请切换至 Ortho view 三视图后再运行脚本。','Frangi',parent=parent)
        return
    if len(overlays) and resume is None:
        wx.MessageBox('请在没有图层的新 FSLeyes 三视图中启动，以免与其他病例混淆。','Frangi',parent=parent)
        return
    work=resume[0].work if resume else os.environ.get('PVS_FRANGI_WORK')
    if not work:
        dlg=wx.DirDialog(parent,'选择已经完成 FAST、FIRST、FLIRT 的 work_pvs 文件夹')
        try:
            if dlg.ShowModal()!=wx.ID_OK:return
            work=dlg.GetPath()
        finally:dlg.Destroy()
    work=Path(work)
    class Panel(wx.Frame):
        def __init__(self):
            super().__init__(parent,title='Frangi 3D  ·  调参与逐簇复核  ·  '+work.parent.name,style=wx.DEFAULT_FRAME_STYLE|wx.FRAME_FLOAT_ON_PARENT)
            self.alive=True
            self.live=review.LiveReview()
            self.syncing=False
            self.pending=resume
            self.session=None;self.result=None;self.timer=None
            self.Bind(wx.EVT_CLOSE,self.close)
            pane=scrolled.ScrolledPanel(self)
            ui.style(pane)
            layout=wx.BoxSizer(wx.VERTICAL)
            pane.SetSizer(layout)
            def add(w):
                layout.Add(w,0,wx.EXPAND|wx.LEFT|wx.RIGHT|wx.TOP,7)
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
            def section(title,detail=''):
                return add(ui.heading(pane,title,detail))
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
            section('01   筛选参数',work.parent.name)
            self.slider,self.tau=slider('响应阈值',60,450,'',1000,3)
            self.volume,self.minvol=slider('最小体积',100,1000,'mm³',100,2)
            row=wx.BoxSizer(wx.HORIZONTAL)
            for value in (1,2,5):
                button=wx.Button(pane,label='%d mm³'%value,style=wx.BU_EXACTFIT)
                button.Bind(wx.EVT_BUTTON,lambda e,v=value:self.minvol.SetValue('%.2f'%v))
                row.Add(button,1,wx.RIGHT|wx.EXPAND,5)
            self.reset=wx.Button(pane,label='恢复脚本参数')
            self.reset.Bind(wx.EVT_BUTTON,self.defaults)
            row.Add(self.reset,2,wx.EXPAND)
            add(row)
            self.tau.SetToolTip('0.001–0.450，最多三位小数。看橙色叠图核对阈值。')
            self.minvol.SetToolTip('0.01–10.00 mm³，最多两位小数。体积范围包括上下限。')
            self.gate=check('排除 FLAIR 高信号和无信号体素',True,self.queue)
            self.boundary=check('保留白质边界（取消后按旧版内缩 1 mm）',True,self.queue)
            self.boundary.SetToolTip('仅恢复 FAST 白质内缩时移除的部分。贴边簇默认计入，请逐簇复核。')
            self.voxinfo=label('正在读取体素大小…')
            self.more=wx.ToggleButton(pane,label='展开高级设置　尺度、体积上限、白质分区、筛选统计')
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
            section('02   逐步查看','T1 与 FLAIR')
            self.zoomrow=add(layers.zoom_controls(pane,lambda:getattr(self,'img',None)))
            self.view=choice(['最终候选   ·   红色 BG，黄色 WM','管状响应   ·   连续热图','搜索范围   ·   红色 BG，黄色 WM','FLAIR 排除范围   ·   蓝色参考图','上方白质候选   ·   青色','隐藏叠图，查看底图','响应达标   ·   FLAIR 筛选前，橙色','体积筛选前   ·   青色','白质贴边候选   ·   紫色整簇'],self.redraw)
            row=wx.BoxSizer(wx.HORIZONTAL)
            self.back=wx.CheckBox(pane,label='显示 FLAIR 底图')
            self.back.Bind(wx.EVT_CHECKBOX,self.background)
            self.hide=wx.CheckBox(pane,label='隐藏叠图')
            self.hide.Bind(wx.EVT_CHECKBOX,self.draw)
            row.Add(self.back,1,wx.ALIGN_CENTER_VERTICAL)
            row.Add(self.hide,0,wx.ALIGN_CENTER_VERTICAL)
            self.backtrack=wx.Button(pane,label='回到上次复核参数',style=wx.BU_EXACTFIT)
            self.backtrack.Bind(wx.EVT_BUTTON,lambda e:self.apply_cfg(self.live.last_edit))
            self.backtrack.Disable()
            row.Add(self.backtrack,0,wx.LEFT,9)
            add(row)
            self.progress=advanced(ui.Numbers(pane,['区域','达标体素','FLAIR 后体素','连通簇','过小簇','过大簇']))
            self.progress.SetToolTip('自动筛选过程，不扣除人工排除簇。')
            layout.Hide(self.advanced,recursive=True)
            self.review_head=section('03   逐簇复核',' ')
            self.pick=add(ui.LiveList(pane))
            self.pick.Bind(wx.EVT_LIST_ITEM_SELECTED,self.locate)
            row=wx.BoxSizer(wx.HORIZONTAL)
            def button(title,handler,proportion=1):
                w=wx.Button(pane,label=title,style=wx.BU_EXACTFIT)
                row.Add(w,proportion,wx.EXPAND|wx.RIGHT,4)
                w.Bind(wx.EVT_BUTTON,handler)
                return w
            self.prev=button('上一簇',lambda e:self.step(-1))
            self.next=button('下一簇',lambda e:self.step(1))
            self.keep=button('确认保留',lambda e:self.change(keep=True))
            self.toggle=button('排除选中簇',self.change,2)
            add(row)
            self.msg=label('准备中…')
            self.notice=label('')
            self.notice.SetForegroundColour(ui.ink(pane))
            self.notice.Hide()
            self.head=section('04   计入结果',' ')
            self.stats=add(ui.results(pane))
            row=wx.BoxSizer(wx.HORIZONTAL)
            self.rawsave=button('仅导出自动候选',lambda e:self.export(False))
            self.save=button('保存自动候选和复核结果',lambda e:self.export(True),2)
            add(row)
            self.save.SetToolTip('另存原始候选和当前复核版，包含 NIfTI、CSV 和参数。')
            layout.AddSpacer(15)
            self.pane=pane
            self.defaults()
            pane.SetupScrolling(scroll_x=False)
            width=max(540,sum(self.pick.widths)+58,pane.GetTextExtent('白')[0]*36)
            self.SetMinSize((width,425))
            self.SetSize((width+20,min(908,wx.GetClientDisplayRect().height-65)))
            pane.Disable()
            self.Show()
            threading.Thread(target=self.load,daemon=True).start()
        def expand(self,event):
            show=self.more.GetValue()
            self.more.SetLabel('收起高级设置' if show else '展开高级设置　尺度、体积上限、白质分区、筛选统计')
            self.pane.GetSizer().Show(self.advanced,show,recursive=True)
            self.pane.Layout()
            self.pane.SetupScrolling(scroll_x=False,scrollToTop=False)
        def cancel_resume(self):
            if self.pending:
                self.pending[1].Enable()
                self.pending=None
        def close(self,event):
            if self.live.dirty and not self.pending and event.CanVeto():
                if wx.MessageBox('还有复核操作未保存。关闭会丢失这些记录，确定关闭？','逐簇复核',wx.YES_NO|wx.NO_DEFAULT,parent=self)!=wx.YES:
                    event.Veto();return
            if self.pending:
                self.cancel_resume()
            elif hasattr(self,"img"):self.img.detach()

            self.alive=False
            if self.timer:self.timer.Stop()
            event.Skip()
        def status(self,t):
            if self.alive and self:
                self.msg.SetLabel(t);self.msg.Wrap(max(200,self.pane.GetClientSize().width-28));self.pane.Layout();self.pane.FitInside()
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
                traceback.print_exc();wx.CallAfter(self.failed_load,str(e))
        def failed_load(self,msg):
            self.error(msg)
            if self.pending and self.alive:self.Close(True)
        def ready(self,s):
            if not self.alive or not self:return
            try:
                if self.pending:
                    old,window,existing=self.pending
                    if any(old.meta['hashes'].get(k)!=s.meta['hashes'].get(k) for k in eng.INPUTS):
                        raise ValueError('预处理文件已经变化，请先核对原导出。')
                    self.img=existing
                else:self.img=layers.Layers(overlays,ortho,work)
                self.z.SetRange(1,s.shape[2]-1)
                self.z.SetValue(s.shape[2]//2)
                self.div.Enable(s.axial)
                self.pane.Enable()
                self.full=s
                self.core=None
                self.session=s
                if self.pending:
                    self.live.restore(old,window.excluded,window.pick.GetSelection()+1,window.dirty,window.states)
                    self.apply_cfg(old.meta,compute=False)
                    self.back.SetValue(window.flair.IsChecked())
                    self.hide.SetValue(window.hide.IsChecked())
                    self.live.last_edit=old.meta.copy()
                    self.backtrack.Enable()
                self.recompute()
                if self.pending:
                    if not self.result:raise ValueError('原参数暂时无法在此面板复算。')
                    self.pending=None
                    window.dirty=False
                    window.Destroy()
                if self.result and self.pick.ids and not self.live.focus:
                    self.pick.choose(0);self.locate()
            except Exception as e:
                traceback.print_exc();self.error(str(e))
                if self.pending:self.Close(True)
        def apply_cfg(self,cfg,compute=True):
            if cfg is None:return
            self.updating=True
            try:
                self.tau.ChangeValue(str(cfg['threshold']))
                self.minvol.ChangeValue(str(cfg['min_mm3']))
                self.maxvol.ChangeValue(str(cfg['max_mm3']))
                self.gate.SetValue(cfg['flair_gate'])
                self.boundary.SetValue(cfg.get('keep_wm_boundary',False))
                self.scale.SetSelection(['max',*eng.SCALES].index(cfg['scale_mm']))
                z=cfg.get('first_z')
                self.div.SetValue(z is not None)
                self.z.Enable(z is not None)
                if z is not None:self.z.SetValue(int(z))
            finally:self.updating=False
            if compute:self.queue()
        def defaults(self,event=None):
            self.updating=True
            self.tau.ChangeValue('%.3f'%initial['threshold'])
            self.minvol.ChangeValue('%.2f'%initial['minimum'])
            self.maxvol.ChangeValue(str(initial['maximum']))
            self.slider.SetValue(round(initial['threshold']*1000))
            self.volume.SetValue(round(initial['minimum']*100))
            self.scale.SetSelection(initial['scale']+1)
            self.boundary.SetValue(initial['keep_boundary'])
            self.gate.SetValue(initial['gate']);self.div.SetValue(False)
            self.view.SetSelection(0);self.back.SetValue(False);self.hide.SetValue(False)
            self.updating=False
            self.background();self.queue()
        def queue(self,event=None):
            if self.session is None or self.updating:return
            self.z.Enable(self.div.GetValue())
            self.result=None
            self.set_valid(False)
            self.stats.SetLabel('正在更新…');self.progress.SetLabel('')
            if self.timer:self.timer.Stop()
            self.timer=wx.CallLater(270,self.recompute)
        def set_valid(self,valid):
            for control in (self.rawsave,self.save,self.pick,self.prev,self.next,self.keep,self.toggle):
                control.Enable(valid)
            if not valid:
                self.notice.Hide()
                self.head.GetItem(2).GetWindow().SetLabel('')
                self.review_head.GetItem(2).GetWindow().SetLabel('')
        def options(self):
            def number(field,name):
                try:return float(field.GetValue())
                except ValueError:raise ValueError(name+'请输入数字。')
            opts=controls.read_settings(dict(THRESHOLD=number(self.tau,'响应阈值'),
                MIN_MM3=number(self.minvol,'最小体积'),MAX_MM3=number(self.maxvol,'最大体积'),
                SCALE_MM=['max',*eng.SCALES][self.scale.GetSelection()],USE_FLAIR=self.gate.GetValue(),
                KEEP_WM_BOUNDARY=self.boundary.GetValue()))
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
                if opts.pop('keep_boundary'):
                    self.session=self.full
                else:
                    if self.core is None:self.core=self.full.core_only()
                    self.session=self.core
                r=self.session.calc(**opts)
                self.result=r
                n=math.ceil((opts['minimum']-1e-6)/self.session.vox)
                sc='多尺度' if opts['scale']==-1 else 'σ = %.1f mm'%eng.SCALES[opts['scale']]
                self.voxinfo.SetLabel('%s　每簇至少 %d 个体素　上限 %g mm³'%(sc,n,opts['maximum']))
                self.progress.lines[0][2].SetLabel('FLAIR 后体素' if opts['gate'] else '未筛体素')
                self.progress.fill([[t[k] for k in ('region','threshold_voxels','after_flair_voxels',
                                        'before_volume_clusters','too_small','too_large')]
                                    for t in r['steps']])
                self.live.update(self.session,r)
                self.set_valid(True)
                self.redraw(recomputed=True)
            except Exception as e:
                self.stats.SetLabel('当前参数无效，旧叠图已隐藏。')
                self.progress.SetLabel('请核对参数。');self.voxinfo.SetLabel('等待有效输入')
                self.set_valid(False)
                self.pick.replace(self.live,[],None);self.status(str(e))
                if not isinstance(e,ValueError):traceback.print_exc()
                self.result=None
                self.img.show(self.session,None,5)
        def background(self,event=None):
            if self.session:self.img.background(self.back.GetValue())
        def draw(self,event=None):
            if self.result is None:return
            mode=5 if self.hide.IsChecked() else self.view.GetSelection()
            self.img.show(self.session,self.live.display(),mode)
        def redraw(self,event=None,recomputed=False):
            if self.result is None:return
            mode=self.view.GetSelection()
            if event is not None:self.hide.SetValue(False)
            v=self.live
            ids=[i for i,c in enumerate(v.rows,1)
                 if (mode!=4 or c['band'] in ('above','cross'))
                 and (mode!=8 or c['wm_boundary_voxels'])]
            self.syncing=True
            try:
                self.pick.replace(v,ids,v.selection)
            finally:self.syncing=False
            self.refresh_review()
            if mode==8 and not self.session.keep_boundary:self.status('请先勾选「保留白质边界」。')
            elif mode==4 and v.z is None:self.status('请在高级设置中勾选另计上方白质。')
            elif not ids:self.status('当前范围内没有候选，试试其他参数或视图。')
            elif not self.pick.current():
                self.status('原位置不在当前列表中，已保留视野。' if v.focus else '点选一行定位。')
            else:
                self.describe(self.pick.current())
                if recomputed and v.focus!=v.keys[self.pick.current()]:
                    self.status('原簇有变化，已选中重叠最多的候选，请重新核对。')
        def refresh_review(self,redraw=True):
            v=self.live
            self.pick.Refresh()
            if redraw:self.draw()
            self.stats.summary(v.summary())
            self.review_head.GetItem(2).GetWindow().SetLabel(
                '列表 %d 簇　自动 %d 簇　贴边 %d 簇'%(len(self.pick.ids),len(v.rows),
                                                  sum(c['wm_boundary_voxels']>0 for c in v.rows)))
            self.head.GetItem(2).GetWindow().SetLabel('已保留 %d　排除 %d　计入 %d 簇'%(len(v.kept),len(v.excluded),len(v.rows)-len(v.excluded)))
            notes=[]
            if v.inactive:
                notes.append('有 %d 条旧决定未沿用。'%v.inactive)
            if v.changed:notes.append('待复核 %d 簇暂计入。'%len(v.changed))
            if self.view.GetSelection() in (1,2,3,6,7):notes.append('过程图显示自动筛选，排除只更新候选图和统计。')
            self.notice.SetLabel(''.join(notes))
            self.notice.Wrap(max(250,self.pane.ClientSize.width-28))
            self.notice.Show(bool(notes))
            self.actions()
            self.pane.Layout();self.pane.FitInside()
        def actions(self):
            idx=self.pick.GetFirstSelected()
            i=self.pick.current()
            self.prev.Enable(idx>0)
            self.next.Enable(idx+1<len(self.pick.ids))
            self.toggle.Enable(i is not None)
            self.keep.Enable(i is not None and i not in self.live.excluded)
            self.keep.SetLabel('取消保留' if i in self.live.kept else '确认保留')
            self.toggle.SetLabel(('恢复' if i in self.live.excluded else '排除')+'第 %02d 簇'%i if i else '排除选中簇')
        def describe(self,i):
            c=self.live.rows[i-1]
            msg='峰值 %.3f　尺度 %.1f mm　Z 层 %d–%d'%(c['peak'],c['sigma_mm'],c['z_min'],c['z_max'])
            if c['wm_boundary_voxels']:msg+='　贴边 %d/%d 体素'%(c['wm_boundary_voxels'],c['voxels'])
            self.status(msg)
        def locate(self,event=None):
            if self.syncing or self.result is None:return
            i=self.pick.current()
            if i is None:return
            self.live.selection=i
            self.live.focus=self.live.keys[i]
            c=self.live.rows[i-1]
            self.img.move([c[k] for k in 'xyz'])
            self.describe(i);self.actions()
        def step(self,direction):
            if self.result is None:return
            self.pick.choose(self.pick.GetFirstSelected()+direction)
        def change(self,event=None,keep=False):
            if self.result is None:return
            i=self.pick.current()
            if i is None:return
            if keep:self.live.keep(i)
            else:self.live.toggle(i)
            self.backtrack.Enable()
            self.refresh_review(redraw=not keep)
            self.describe(i)
        def export(self,reviewed):
            if self.result is None:return
            try:
                if reviewed:
                    with wx.BusyCursor():source,output=self.live.save(self.session)
                    msg='复核结果（按当前计入状态）\n'+str(output)+'\n\n自动候选\n'+str(source)
                    if self.live.inactive:msg+='\n\n未匹配的旧决定未写入本次结果。'
                else:
                    with wx.BusyCursor():output=self.session.export(self.result)
                    msg='已导出自动候选，未应用人工排除。\n'+str(output)
                wx.MessageBox(msg,'Frangi',parent=self)
            except Exception as e:
                traceback.print_exc();self.error(str(e))
    parent.frangiTeachingPanel=Panel()
    return parent.frangiTeachingPanel

if 'frame' in globals():
    setup(frame,overlayList,OrthoPanel,Path(sys._getframe().f_code.co_filename).resolve().parent)
