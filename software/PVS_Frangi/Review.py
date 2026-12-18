"""FSLeyes > File > Run script. Select one original result folder."""
import os, sys, wx, importlib.util, hashlib, traceback
from pathlib import Path

def start(parent, overlays, ortho_type, root):
    def module(key):
        spec=importlib.util.spec_from_file_location('fg_review_'+key,root/(key+'.py'))
        mod=importlib.util.module_from_spec(spec)
        spec.loader.exec_module(mod)
        return mod
    ortho=next((v for v in parent.viewPanels if isinstance(v,ortho_type)),None)
    if ortho is None or len(overlays):
        wx.MessageBox('请在没有图层的新 FSLeyes 三视图中运行 Review.py。','PVS 复核',parent=parent)
        return
    folder=os.environ.get('PVS_REVIEW_EXPORT')
    if not folder:
        with wx.DirDialog(parent,'选择原始导出或复核结果的时间戳文件夹') as dlg:
            if dlg.ShowModal()!=wx.ID_OK:return
            folder=dlg.GetPath()
    try:
        with wx.BusyCursor():
            core=module('review_export')
            session,states=core.open_review(folder)
            if not session.rows:raise ValueError('本次没有可复核的候选。')
            for name in ('T1w_brain_restore.nii.gz','FLAIR_in_T1.nii.gz'):
                path=session.work/name
                if hashlib.sha256(path.read_bytes()).hexdigest()!=session.meta['hashes'][name]:
                    raise ValueError('底图已变化，请使用原导出对应的 work_pvs。')
            layer_module=module('layers')
            layers=layer_module.Layers(overlays,ortho,session.work)
            # layers.show accepts compact arrays or full grids via this adapter.
            class Grid:
                ref=session.ref
                dense=staticmethod(lambda a:a)
    except Exception as e:
        traceback.print_exc();wx.MessageBox(str(e),'PVS 复核',wx.OK|wx.ICON_ERROR,parent=parent)
        return

    ui=module('panel_text')
    class ReviewPanel(wx.Frame):
        def __init__(self):
            super().__init__(parent,title='PVS 逐簇复核 · '+session.work.parent.name,
                             style=wx.DEFAULT_FRAME_STYLE|wx.FRAME_FLOAT_ON_PARENT)
            self.states=states or {i:'auto' for i in session.coords}
            self.excluded={i for i,s in self.states.items() if s=='excluded'}
            import wx.lib.scrolledpanel as scrolled
            panel=scrolled.ScrolledPanel(self)
            ui.style(panel)
            self.pane=panel
            box=wx.BoxSizer(wx.VERTICAL)
            def add(widget):
                box.Add(widget,0,wx.EXPAND|wx.LEFT|wx.RIGHT|wx.TOP,9)
                return widget
            def text(s):return add(wx.StaticText(panel,label=s))
            add(ui.heading(panel,session.work.parent.name,'原始导出  '+session.source.name))
            m=session.meta
            text('响应阈值 %.3f    体积 %g–%g mm³    FLAIR 排除%s'%(m['threshold'],m['min_mm3'],m['max_mm3'],'开启' if m['flair_gate'] else '关闭'))
            tune=add(wx.Button(panel,label='继续调参并复核'))
            tune.Bind(wx.EVT_BUTTON,self.retune)
            self.zoomrow=add(layer_module.zoom_controls(panel,lambda:layers))
            hint='贴边簇已计入，请在相邻层核对' if m.get('keep_wm_boundary') else '旧版范围 · 白质内缩 1 mm'
            add(ui.heading(panel,'候选列表',hint))
            self.pick=add(ui.CandidateList(panel,session.rows))
            self.pick.Bind(wx.EVT_LIST_ITEM_SELECTED,self.locate)
            self.toggle=add(wx.Button(panel,label='排除选中簇'))
            self.toggle.Bind(wx.EVT_BUTTON,self.change)
            self.flair=add(wx.CheckBox(panel,label='显示 FLAIR 底图'))
            self.flair.Bind(wx.EVT_CHECKBOX,lambda e:layers.background(self.flair.IsChecked()))
            self.hide=add(wx.CheckBox(panel,label='隐藏候选叠图'))
            self.hide.Bind(wx.EVT_CHECKBOX,self.draw)
            self.review_count=add(ui.heading(panel,'复核结果',' '))
            self.stats=add(ui.results(panel))
            self.save=add(wx.Button(panel,label='另存复核结果 · NIfTI 和 CSV'))
            self.save.Bind(wx.EVT_BUTTON,self.export)
            text('“计入”表示尚未排除。仅整簇排除会更新统计。')
            box.AddSpacer(12);panel.SetSizer(box)
            self.refresh(0)
            outer=wx.BoxSizer(wx.VERTICAL);outer.Add(panel,1,wx.EXPAND)
            self.SetSizer(outer)
            width=max(485,sum(self.pick.widths)+60,panel.GetTextExtent('白')[0]*33)
            self.SetMinSize((width,425))
            self.SetSize((width+20,min(wx.GetClientDisplayRect().height-65,box.GetMinSize().height+22)))
            panel.SetupScrolling(scroll_x=False)
            self.Show()
            self.dirty=False
            self.Bind(wx.EVT_CLOSE,self.closing)
        def retune(self,event):
            try:
                self.Disable()
                module('Frangi').setup(parent,overlays,ortho_type,root,(session,self,layers))
            except Exception as exc:
                self.Enable()
                traceback.print_exc()
                wx.MessageBox(str(exc),'调参未启动',wx.OK|wx.ICON_ERROR,parent=self)
        def refresh(self,idx):
            self.pick.display_status(self.excluded,self.states)
            self.pick.SetSelection(idx)
            self.review_count.GetItem(2).GetWindow().SetLabel('排除 %d 簇　计入 %d 簇'%(len(self.excluded),len(session.rows)-len(self.excluded)))
            self.stats.summary(session.summary(self.excluded))
            self.pane.Layout()
            self.pane.FitInside()
            self.draw();self.locate()
        def locate(self,event=None):
            i=self.pick.GetSelection()
            if i<0:return
            c=session.rows[i]
            layers.move([int(c[k]) for k in 'xyz'])
            self.toggle.SetLabel(('恢复' if i+1 in self.excluded else '排除')+'第 %02d 簇'%(i+1))
        def draw(self,event=None):
            if self.hide.IsChecked():layers.show(Grid,None,5);return
            mask=core.np.zeros(session.shape,dtype='uint8')
            for j,c in enumerate(session.rows,1):
                if j not in self.excluded:mask[tuple(session.coords[j].T)]=1 if c['region']=='BG' else 2
            layers.show(Grid,dict(mask=mask),0)
        def change(self,event=None):
            idx=self.pick.GetSelection()
            if idx<0:return
            self.excluded.symmetric_difference_update({idx+1})
            self.states[idx+1]="excluded" if idx+1 in self.excluded else "auto"
            self.dirty=True
            self.refresh(idx)
        def export(self,event=None):
            try:
                with wx.BusyCursor():path=session.export(self.excluded,states=self.states)
                self.dirty=False
                wx.MessageBox('原始导出保持不变。复核结果已另存至\n'+str(path),'PVS 复核',parent=self)
            except Exception as e:
                traceback.print_exc();wx.MessageBox(str(e),'导出失败',wx.OK|wx.ICON_ERROR,parent=self)
        def closing(self,event):
            if self.dirty and event.CanVeto():
                if wx.MessageBox('尚未另存，放弃本次复核？','PVS 复核',wx.YES_NO|wx.NO_DEFAULT,parent=self)!=wx.YES:
                    event.Veto();return
            layers.detach()
            event.Skip()
    parent.pvsReviewPanel=ReviewPanel()

start(frame,overlayList,OrthoPanel,Path(sys._getframe().f_code.co_filename).resolve().parent)
