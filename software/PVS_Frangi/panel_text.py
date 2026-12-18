"""Text layout shared by the Frangi and review windows. No analysis state."""
import wx


def style(pane):
    # Keep the user's DPI scaling, including on desktops without Noto.
    font = pane.GetFont()
    font.SetPointSize(max(11, font.GetPointSize()))
    if wx.FontEnumerator.IsValidFacename('Noto Sans CJK SC'):
        font.SetFaceName('Noto Sans CJK SC')
    pane.SetFont(font)


def ink(pane):
    return '#6DD5C7' if pane.GetBackgroundColour().GetLuminance() < .40 else '#05685F'


def heading(pane, title, detail=''):
    row = wx.BoxSizer(wx.HORIZONTAL)
    label = wx.StaticText(pane, label=title, style=wx.ST_ELLIPSIZE_END)
    label.SetFont(pane.GetFont().Bold())
    label.SetForegroundColour(ink(pane))
    limit = label.GetTextExtent('白')[0] * 12
    label.SetMinSize((min(limit, label.GetTextExtent(title)[0]+5), -1))
    label.SetToolTip(title)
    row.Add(label, 0, wx.ALIGN_CENTER_VERTICAL)
    row.AddSpacer(10)
    if detail:
        small = wx.StaticText(pane, label=detail, style=wx.ALIGN_RIGHT | wx.ST_ELLIPSIZE_END)
        small.SetToolTip(detail)
        row.Add(small, 1, wx.ALIGN_CENTER_VERTICAL)
    return row


class Numbers(wx.Panel):
    """Non-editable, aligned numeric columns with a single set of units."""
    def __init__(self, parent, titles, emphasis=False):
        super().__init__(parent)
        self.SetFont(parent.GetFont())
        box = wx.BoxSizer(wx.VERTICAL)
        self.notice = wx.StaticText(self)
        self.table = wx.FlexGridSizer(cols=len(titles), vgap=1, hgap=9)
        for j in range(len(titles)):
            self.table.AddGrowableCol(j, 1)
        self.lines = []
        for i in range(4):
            line = []
            for j, title in enumerate(titles):
                cell = wx.StaticText(self, label=title if i == 0 else '',
                                     style=wx.ALIGN_RIGHT if j else wx.ALIGN_LEFT)
                if not i:
                    cell.SetFont(self.GetFont().Smaller())
                    cell.SetForegroundColour(ink(parent))
                elif emphasis and i != 3:
                    cell.SetFont(self.GetFont().Bold())
                self.table.Add(cell, 0, wx.EXPAND)
                line.append(cell)
            self.lines.append(line)
        box.Add(self.notice, 0, wx.EXPAND)
        box.Add(self.table, 0, wx.EXPAND)
        self.SetSizer(box)
        self.SetLabel('等待计算…')

    def SetLabel(self, title):
        self.notice.SetLabel(title)
        self.notice.Show(bool(title))
        self.table.ShowItems(False)
        self.InvalidateBestSize()
        self.Layout()

    def fill(self, rows, title=''):
        self.notice.SetLabel(title)
        self.notice.Show(bool(title))
        for i,line in enumerate(self.lines):
            for j,cell in enumerate(line):
                cell.Show(i <= len(rows))
                if 0 < i <= len(rows):
                    cell.SetLabel(str(rows[i-1][j]))
        self.InvalidateBestSize()
        self.Layout()

    def summary(self, rows, title=''):
        names = {'BG':'BG 基底节', 'WM':'WM 白质', 'WM_above':'其中上方白质'}
        self.fill([(names[r['region']], r['clusters'], '%.2f' % r['mm3'],
                    '%.6f%%' % r['pct']) for r in rows],title)


def results(parent):
    return Numbers(parent, ['区域','候选簇数','体积 (mm³)','体积分数'], True)


class CandidateList(wx.ListCtrl):
    """Rows stay in original CSV order, even after exclusions."""
    def __init__(self, parent, rows):
        super().__init__(parent, style=wx.LC_REPORT | wx.LC_SINGLE_SEL | wx.LC_HRULES)
        self.SetFont(parent.GetFont())
        self.widths=[]
        for j,(title,sample) in enumerate([('序号',str(len(rows))), ('区域','WM 贴边'),
                  ('峰值坐标 (X, Y, Z)','888, 888, 888'), ('体积 (mm³)','100.00'),('状态','已排除')]):
            w = max(self.GetTextExtent(t)[0] for t in (sample,title))+26
            self.widths.append(w)
            align = {3: wx.LIST_FORMAT_RIGHT, 4: wx.LIST_FORMAT_CENTRE}
            self.InsertColumn(j,title,align.get(j,wx.LIST_FORMAT_LEFT),w)
        for i,c in enumerate(rows):
            self.InsertItem(i,'%02d'%(i+1))
            self.SetItem(i,1,'WM 贴边' if int(c.get('wm_boundary_voxels',0)) else c['region'])
            self.SetItem(i,2,', '.join(c[k] for k in 'xyz'))
            self.SetItem(i,3,'%.2f'%float(c['mm3']))
        row_height = self.GetTextExtent('候选')[1]+6
        available = (wx.GetClientDisplayRect().height-540)//row_height
        visible = max(5, min(11, len(rows), available))
        self.SetMinSize((-1, row_height*visible+30))
        self.Bind(wx.EVT_SIZE,self.resize_columns)

    def resize_columns(self, event):
        spare=max(0,self.GetClientSize().width-sum(self.widths)-20)
        for j in (2,3,4):
            width=self.widths[j]+(spare//2 if j==2 else spare//4)
            if width!=self.GetColumnWidth(j):self.SetColumnWidth(j,width)
        event.Skip()

    def display_status(self, excluded,states=None):
        for i in range(self.GetItemCount()):
            off=i+1 in excluded
            label='已排除' if off else {'kept':'已保留','recheck':'待复核'}.get((states or {}).get(i+1),'计入')
            if self.GetItemText(i,4)!=label:
                self.SetItem(i,4,label)
                warning='#FFBE8A' if self.GetBackgroundColour().GetLuminance()<.40 else '#9A4213'
                self.SetItemTextColour(i,wx.Colour(warning) if off else self.GetForegroundColour())

    def GetSelection(self):return self.GetFirstSelected()
    def GetCount(self):return self.GetItemCount()
    def SetSelection(self,idx):
        if idx!=self.GetFirstSelected():
            self.Select(idx)
            self.Focus(idx)
        self.EnsureVisible(idx)


class LiveList(wx.ListCtrl):
    """Virtual rows keep parameter changes responsive on scans with many clusters."""
    def __init__(self,parent):
        self.ids=[]
        self.live=None
        self.rows=[]
        super().__init__(parent,style=wx.LC_REPORT|wx.LC_VIRTUAL|wx.LC_SINGLE_SEL|wx.LC_HRULES)
        self.SetFont(parent.GetFont())
        self.widths=[]
        for i,(title,sample) in enumerate([('序号','0000'),('区域','WM 贴边'),('峰值坐标','888, 888, 888'),
                                           ('体积 mm³','100.00'),('状态','待复核')]):
            w=max(self.GetTextExtent(s)[0] for s in (title,sample))+22
            self.widths.append(w)
            self.InsertColumn(i,title,wx.LIST_FORMAT_RIGHT if i==3 else wx.LIST_FORMAT_LEFT,w)
        self.SetMinSize((-1,self.GetTextExtent('复核')[1]*6+47))
        self.Bind(wx.EVT_SIZE,self.fit_columns)
        self.warning=wx.ListItemAttr()
        self.warning.SetTextColour(wx.Colour('#FFBE8A' if self.GetBackgroundColour().GetLuminance()<.4 else '#994216'))

    def fit_columns(self,event):
        w=self.widths[2]+max(0,self.ClientSize.width-sum(self.widths)-22)
        if self.GetColumnWidth(2)!=w:self.SetColumnWidth(2,w)
        event.Skip()

    def OnGetItemText(self,index,col):
        if not 0<=index<len(self.ids):return ''
        i=self.ids[index]
        c=self.rows[i-1]
        return ('%02d'%i,c['region']+(' 贴边' if c['wm_boundary_voxels'] else ''),
                ', '.join(str(c[k]) for k in 'xyz'),'%.2f'%c['mm3'],
                '已排除' if i in self.live.excluded else '待复核' if i in self.live.changed else '已保留' if i in self.live.kept else '计入')[col]

    def OnGetItemAttr(self,index):
        if 0<=index<len(self.ids):
            i=self.ids[index]
            if i in self.live.excluded or i in self.live.changed:return self.warning
        return None

    def replace(self,live,ids,selected):
        self.Freeze()
        try:
            old=self.GetFirstSelected()
            if old>=0:self.Select(old,False)
            self.SetItemCount(0)
            self.ids=ids
            self.rows=live.rows
            self.live=live
            self.SetItemCount(len(ids))
            if selected in ids:self.choose(ids.index(selected))
            self.Refresh()
        finally:self.Thaw()

    def choose(self,idx):
        if 0<=idx<len(self.ids):
            self.Select(idx)
            self.Focus(idx)
            self.EnsureVisible(idx)

    def current(self):
        idx=self.GetFirstSelected()
        return self.ids[idx] if 0<=idx<len(self.ids) else None
