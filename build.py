"""Build a portable static website from a fixed list of Markdown documents."""
from pathlib import Path
import base64,html,re,json,zipfile,shutil,hashlib,struct
from bs4 import BeautifulSoup as Soup
from markdown import markdown
import alps_public
base=Path(__file__).resolve().parent
theme=base/'theme'
out=base/'docs'
chapters=[
 ('index','使用指南','手册概览'),('setup','使用指南','安装与文件准备'),
 ('segmentation','影像预处理','BET、FAST 与 FIRST'),('registration','影像预处理','FLAIR 配准'),
 ('panel','Frangi 定量','定位与逐簇复核'),('tuning','Frangi 定量','阈值与体积筛选'),
 ('script','Frangi 定量','修改脚本与复算'),('outputs','结果与排错','核对导出结果'),('faq','结果与排错','常见问题'),
 ('appendix','附录','A　白质候选复核'),('trace','附录','B　五处候选追踪'),
 ('direction','附录','C　方向与切面')]
def read(f):return (theme/f).read_text(encoding='utf8')
def nav(chaps,index,local=False):
    output=prev=''
    for i,(slug,group,name) in enumerate(chaps):
        if group!=prev:output+=f'<b>{group}</b>';prev=group
        href='#'+slug if local else slug+'.html'
        aria=' aria-current="page"' if i==index else ''
        output+=f'<a href="{href}"{aria}>{name}</a>'
    return output
def pager(chaps,index,local=False):
    output='<div class="pager">'
    for i,label in [(index-1,'上一章'),(index+1,'下一章')]:
        if 0<=i<len(chaps):
            slug,_,name=chaps[i]
            href='#'+slug if local else slug+'.html'
            output+=f'<a href="{href}"><small>{label}</small>{name}</a>'
        else:output+='<span></span>'
    return output+'</div>'
def strip():
    a='<figure><div class="plate">'
    for i,(f,title) in enumerate([('signal','模拟输入'),('response','Frangi 响应'),('60-1','候选叠图')]):
        a+=f'<div><img src="assets/phantom/{f}.png" alt="{title}"><span><em>{chr(65+i)}</em>{title}</span></div>'
    return a+'</div><figcaption>图 1　同一合成体的轴位截面。亮色表示较高的管状响应，黄色标出通过筛选的部分。</figcaption></figure>'
def experiment():
    data=html.escape(read('phantom/data.json'))
    a=f'<div class="lab" data-values="{data}"><div class="choices">'
    for k,n,values in [('tau','响应下限',[40,60,80]),('min','体积下限',[1,2,5])]:
        a+='<div><b>'+n+'</b>'
        for v in values:
            label=f'{v/1000:.3f}' if k=='tau' else f'{v} mm³'
            a+=f'<button data-set="{k}" value="{v}">{label}</button>'
        a+='</div>'
    return a+'</div>'+strip()+'<div aria-live="polite" data-readout></div></div>'
def review_sheet():
    # Publish a blank form only. The build never reads case files or filled CSVs.
    header='病例,访视,自动时间戳,复核时间戳,区域,source_id,峰值x,峰值y,峰值z,层面与走向,FLAIR表现,疑点或排除理由,最终决定,复核人,日期\r\n'
    url=base64.b64encode(header.encode('utf-8-sig')).decode('ascii')
    return f'<p><a download="复核疑点记录.csv" href="data:text/csv;charset=utf-8;base64,{url}">下载空白复核疑点记录表（CSV）</a></p>'

def install_screens(directory, src=theme/"steps"):
    """Only copy individually reviewed screenshots. No subject directories are read."""
    approved={}
    for line in (src/'checked.sha256').read_text().splitlines():
        digest,name=line.split()
        if not re.fullmatch(r'[a-z0-9-]+[.]png',name) or name in approved:
            raise ValueError(f'Invalid screenshot name: {name}')
        path=src/name
        data=path.read_bytes()
        if path.is_symlink() or hashlib.sha256(data).hexdigest()!=digest:
            raise ValueError(f'Unreviewed screenshot: {name}')
        if data[:8]!=bytes.fromhex('89 50 4e 47 0d 0a 1a 0a'):
            raise ValueError(f'Invalid PNG: {name}')
        i=8
        kind=None
        while i<len(data):
            length,kind=struct.unpack_from('>I4s',data,i)
            if kind not in (b'IHDR',b'IDAT',b'IEND'):
                raise ValueError(f'Unexpected metadata in {name}')
            i+=length+12
            if kind==b'IEND':break
        if i!=len(data) or kind!=b'IEND':
            raise ValueError(f'Invalid PNG end: {name}')
        approved[name]=struct.unpack_from('>II',data,16)
    directory.mkdir(exist_ok=True)
    for folder in (src,directory):
        extra={f.name for f in folder.iterdir()}-approved.keys()
        if folder==src:extra.discard('checked.sha256')
        if extra:raise ValueError(f'Unreviewed files in {folder.name}: {sorted(extra)}')
    for name in approved:
        if (directory/name).is_symlink():raise ValueError(name)
        shutil.copyfile(src/name,directory/name)
    return approved

def step_figures(s,screens, source='../theme/steps/'):
    # Adjacent Markdown images form a comparison. Without JS every frame is visible.
    for group in s.select('p:has(> img)'):
        images=group.find_all('img',recursive=False)
        if group.get_text(strip=True) or not images:continue
        group.name='div'
        group['class']='steps'
        for im in images:
            name=Path(im['src']).name
            if im['src']!=source+name or name not in screens:
                raise ValueError(f'Unknown screenshot: {name}')
            width,height=screens[name]
            im['src']='assets/steps/'+name
            im['width']=str(width)
            im['height']=str(height)
            label=im.attrs.pop('title','')
            if len(images)>1 and not label:raise ValueError(f'Missing button label on {name}')
            figure=s.new_tag('figure',attrs={'class':'step','data-label':label})
            im.wrap(figure)
            cap=s.new_tag('figcaption')
            cap.string=im['alt']
            figure.append(cap)

def enrich(s,slug,screens,alps=False):
    source='../../theme/alps/steps/' if alps else '../theme/steps/'
    step_figures(s,screens,source)
    for tab in s.select('table'):tab.wrap(s.new_tag('div',attrs={'class':'scroll'}))
    for i,hh in enumerate(s.select('h2,h3')): hh.attrs.setdefault('id',slug+'-h'+str(i+1))
    for el in s.select('a[href]'):
        if el['href']=='../docs/PVS_Frangi.zip':el['href']='PVS_Frangi.zip'
        if el['href'] in ('../../docs/alps/ALPS_SingleMask.zip', '../../docs/alps/ALPS_Calculator.zip'):
            el['href']=el['download']=Path(el['href']).name
        el['href']=re.sub(r'^([a-z-]+)[.]md(?=#|$)',r'\1.html',el['href'])
        if el['href'].startswith('https://'):el['rel']='noopener';el['target']='_blank'
    return s
def shell(**kw):
    page=read('template.html')
    kw.setdefault('brand','Frangi PVS')
    kw.setdefault('edition','v2.2')
    kw.setdefault('description','Frangi PVS 中文操作手册，使用 FSL 和 FSLeyes 完成影像预处理、三维管状增强、候选复核与结果导出。')
    kw.setdefault('other','')
    kw.setdefault('privacy','')
    for k,v in kw.items():page=page.replace('%%'+k+'%%',v)
    return page
def trace_cells():
    """Only the reviewed local grid and rounded example scores may be embedded."""
    source=theme/'trace-cells.json'
    if source.is_symlink() or hashlib.sha256(source.read_bytes()).hexdigest()!='0c103f5d21ae5b0d58fe21802ef3060a859c0c6fb1c07da77da5989135e7fda8':
        raise ValueError('Unreviewed trace grid')
    data=json.loads(source.read_text(encoding='utf8'))
    if set(data)!={'marks','samples','legend','frames'}:
        raise ValueError('Unexpected trace fields')
    marks,samples,legend,frames=(data[key] for key in ('marks','samples','legend','frames'))
    if (len(marks)!=5 or len(samples)!=5 or len(frames)!=9 or not 1<=len(legend)<=26
        or any(not re.fullmatch(r'[CDX]--|[BW][LSK]{2}',code) for code in legend)
        or any(not (1<=x<=28 and 1<=y<=52 and 1<=z<=9) for x,y,z in marks)
        or any(len(row)!=9 or not all(0<=n<=1 for n in row) for row in samples)
        or any(len(f)!=52 or any(len(r)!=28 or not all(0<=ord(k)-65<len(legend) for k in r) for r in f) for f in frames)):
        raise ValueError('Invalid trace data')
    return json.dumps(data,separators=(',',':'))

def direction_cells():
    """Allow only reviewed shape offsets relative to the centre of each example."""
    path=theme/'direction-cells.json'
    if path.is_symlink() or hashlib.sha256(path.read_bytes()).hexdigest()!='ca2cae5656f7cb7c4ca80ad420f103e79a53639a95b28ac7ab41c3a1d6045510':
        raise ValueError('Unreviewed direction examples')
    cells=json.loads(path.read_text())
    if (len(cells)!=3 or [len(row) for row in cells]!=[12,17,44] or
        any(len(p)!=3 or any(type(n)!=int or abs(n)>7 for n in p) for row in cells for p in row) or
        any([0,0,0] not in row or len(set(map(tuple,row)))!=len(row) for row in cells)):
        raise ValueError('Invalid relative coordinates')
    return json.dumps(cells,separators=(',',':'))

def direction_demo():
    return ('<div class="dir-demo"><noscript>启用 JavaScript 后可翻层和旋转圆管。下方表格可直接查阅。</noscript></div>'
            '<script id="dir-cells" type="application/json">'+direction_cells()+'</script>')

def build():
    assets=out/'assets'
    assets.mkdir(parents=True,exist_ok=True)
    (out/'.nojekyll').touch()
    screens=install_screens(assets/'steps')
    if screens['trace-tiles.png']!=(336,156):raise ValueError('Invalid trace image')
    for f in ['main.js','main.css','brand.svg','trace.js','trace.css','direction.js','direction.css']:shutil.copyfile(theme/f,assets/f)
    (assets/'phantom').mkdir(exist_ok=True)
    for f in ['response','signal']+[f'{a}-{b}' for a in (40,60,80) for b in (1,2,5)]:
        shutil.copyfile(theme/'phantom'/(f+'.png'),assets/'phantom'/(f+'.png'))
    with zipfile.ZipFile(out/'PVS_Frangi.zip','w',compression=zipfile.ZIP_DEFLATED) as z:
        for name in 'Frangi.py Review.py T1_grid_check.py review_export.py panel_text.py batch.py check.py check_inputs.sh controls.py domains.sh engine.py launch.sh layers.py run_frangi.py'.split():
            z.write(base/'software/PVS_Frangi'/name,'PVS_Frangi/'+name)
    build_pages(chapters, out, screens)
    alps_dir=out/'alps'
    alps_assets=alps_dir/'assets'
    alps_assets.mkdir(parents=True,exist_ok=True)
    reviewed=install_screens(alps_assets/'steps', theme/'alps'/'steps')
    for f in ['brand.svg','lesson.js','lesson.css','bet.js','bet.css']:
        shutil.copyfile(theme/'alps'/f, alps_assets/f)
    # Both panels use the same tensor checks, calculation and CSV writer.
    for folder, names in [('ALPS_SingleMask', ('ALPS_SingleMask.py','alps.py','launch.sh','README.md')),
                          ('ALPS_Calculator', ('ALPS_Calculator.py','alps.py','README.md'))]:
        with zipfile.ZipFile(alps_dir/(folder+'.zip'),'w',compression=zipfile.ZIP_DEFLATED) as z:
            for name in names:
                src=base/'software'/('ALPS_SingleMask' if name=='alps.py' else folder)/name
                if src.is_symlink():raise ValueError(name)
                info=zipfile.ZipInfo(folder+'/'+name)
                info.external_attr=(0o100755 if name=='launch.sh' else 0o100644)<<16
                z.writestr(info, src.read_bytes(), compress_type=zipfile.ZIP_DEFLATED)
    build_pages(alps_public.CHAPTERS, alps_dir, reviewed, alps=True)
    build_home(screens,reviewed)

def build_home(pvs,alps):
    """Use only the two existing public figures and local manual links."""
    page=read('home.html')
    doc=Soup(page,'html.parser')
    images={'assets/steps/registration.png':(pvs,(1741,688)),
            'alps/assets/steps/v1.png':(alps,(1010,918))}
    if {el.get('src') for el in doc.select('img')}!=images.keys():
        raise ValueError('Unexpected home page images')
    for path,(checked,size) in images.items():
        if checked.get(Path(path).name)!=size:
            raise ValueError(f'Check the home page figure layout: {path}')
    if re.search(r'(?i)class[.]sh|glymph_|sub0[0-9]|base64,|file:///|/home/',page):
        raise ValueError('Do not publish classroom data or local links')
    for a in doc.select('a[href]'):
        href=a['href']
        if href=='https://github.com/lutao750310/frangi-pvs':continue
        path,_,anchor=href.partition('#')
        dest=out/path
        if not dest.resolve().is_relative_to(out.resolve()) or not dest.is_file():
            raise ValueError(f'Missing home page link: {path}')
        if anchor and not Soup(dest.read_text(encoding='utf8'),'html.parser').find(id=anchor):
            raise ValueError(f'Invalid home page link: {href}')
    (out/'index.html').write_text(page,encoding='utf8')


def build_pages(book, directory, screens, alps=False):
    source=base/'chapters'
    # Keep the original PVS chapter IDs for bookmarks and the offline guide.
    routes=[('pvs' if not alps and name=='index' else name,group,title)
            for name,group,title in book]
    overview=routes[0][0]+'.html'
    landing='../index.html' if alps else 'index.html'
    assets='assets/' if not alps else '../assets/'
    css=f'<link rel="stylesheet" href="{assets}main.css">'
    js=f'<script src="assets/search.js"></script><script src="{assets}main.js"></script>'
    options=dict(other='<a class="course" href="alps/index.html">DTI-ALPS</a>')
    package='PVS_Frangi.zip'
    label='下载脚本'
    if alps:
        source=source/'alps'
        css+='<link rel="stylesheet" href="assets/lesson.css">'
        js+='<script src="assets/lesson.js"></script>'
        package='ALPS_SingleMask.zip'
        label='下载面板'
        options=dict(brand='DTI-ALPS',edition='单掩膜实操',
            description='在 FSLeyes 中用一张掩膜放置四个 ROI，复核纤维方向、计算双侧 ALPS 并核对 CSV。',
            other='<a class="course" href="../pvs.html">Frangi PVS</a>',
            privacy="""<meta http-equiv="Content-Security-Policy" content="connect-src 'none'; object-src 'none'; form-action 'none'; base-uri 'none'"><meta name="referrer" content="no-referrer">""")
    download_name='下载单掩膜面板' if alps else '下载脚本包'
    search=[]
    used=set()
    for i,(slug,group,title) in enumerate(book):
        filename=routes[i][0]+'.html'
        md=(source/(slug+'.md')).read_text(encoding='utf8')
        extensions=['tables','fenced_code','sane_lists']
        if alps:extensions.append('attr_list')
        h=markdown(md,extensions=extensions)
        page_css,page_js,page_options=css,js,options.copy()
        page_package,page_download,page_label=package,download_name,label
        if alps and slug=='four-masks':
            page_options.update(edition='四掩膜实操',
                description='在 FSLeyes 中新建四张独立的三维 ROI 掩膜，逐张保存、检查、计算双侧 ALPS 并复算 CSV。')
            page_package,page_download,page_label='ALPS_Calculator.zip','下载四掩膜计算面板','下载四掩膜面板'
        if alps and slug=='bet':
            h,samples=alps_public.bet_exercise(h,theme/'alps'/'bet-samples.json')
            page_css+='<link rel="stylesheet" href="assets/bet.css">'
            page_js+=f'<script type="application/json" id="bet-samples">{samples}</script><script src="assets/bet.js"></script>'
            page_options['description']='对照同一张 b0 的七档 BET 脑掩膜，切换相邻层，练习判断边缘覆盖和脑外残留。'
        if not alps and slug=='direction':
            if h.count('<!-- direction-view -->')!=1:raise ValueError('Missing direction exercise')
            h=h.replace('<!-- direction-view -->',direction_demo())
            page_css+='<link rel="stylesheet" href="assets/direction.css">'
            page_js+='<script src="assets/direction.js"></script>'
            page_options['description']='翻层观察同一处候选的轴位、冠状位和矢状位，转动圆管，理解 ALPS 的左右轴。'
        if not alps and slug in ('direction','trace'):
            page_options['privacy']="""<meta http-equiv="Content-Security-Policy" content="connect-src 'none'; object-src 'none'; form-action 'none'; base-uri 'none'"><meta name="referrer" content="no-referrer">"""
        if not alps and slug=='trace':
            h=h.replace('<!-- trace-view -->','<div class="tr-host" id="trace-start"><noscript>启用 JavaScript 后可操作九层图像，或直接阅读下方对照表。</noscript></div>')
            for view in ('overview','pairs'):
                h=h.replace(f'<!-- trace-{view} -->', f'<div class="tr-strip" data-strip="{view}"></div>')
            page_css+='<link rel="stylesheet" href="assets/trace.css">'
            page_js+=f'<script type="application/json" id="trace-cells">{trace_cells()}</script><script src="assets/trace.js"></script>'
            page_options['description']='五处候选逐层追踪。对照局部 T1、FLAIR 和搜索范围，辨别相邻层断色的原因。'
        if alps:
            h=alps_public.insert_exercises(h)
        else:
            h=h.replace('<!-- review-sheet -->',review_sheet())
            h=h.replace('<!-- strip -->',strip()).replace('<!-- experiment -->',experiment())
        s=enrich(Soup(h,'html.parser'),slug,screens,alps)
        if not alps:
            for link in s.select('a[href]'):
                link['href']=re.sub(r'^index[.]html(?=#|$)',overview,link['href'])
        if alps and slug=='place':alps_public.colour_labels(s)
        used.update(Path(im['src']).name for im in s.select('figure.step img'))
        for head in s.select('h1,h2,h3'):
            txt=[]
            for tag in head.next_siblings:
                if tag.name in ('h1','h2','h3'):break
                if tag.name and tag.name!='script':txt.append(tag.get_text(' ',strip=True))
            url=filename+('#'+head['id'] if head.has_attr('id') else '')
            search.append(dict(title=head.get_text(),where=url,excerpt=' '.join(txt)))
        article_id='overview' if alps and slug=='index' else slug
        article=f'<article id="{article_id}"><div class="crumb"><a href="{landing}">实操首页</a><i>/</i><a href="{overview}">操作手册</a><i>/</i>{group}</div>{s}{pager(routes,i)}</article>'
        page=shell(nav=nav(routes,i),title=s.h1.get_text(),home=overview,content=article,
            icon='assets/brand.svg',css=page_css,script=page_js,**page_options,
            download=f'<a href="{page_package}" download aria-label="{page_download}"><svg><use href="#download"/></svg><span>{page_label}</span></a>')
        if '%%' in page:raise ValueError('Unresolved template tokens in '+slug)
        (directory/filename).write_text(page,encoding='utf8')
    if alps and used!=set(screens):raise ValueError('Unused images: '+str(set(screens)-used))
    (directory/'assets'/'search.js').write_text('window.manualIndex='+json.dumps(search,ensure_ascii=False)+';',encoding='utf8')
if __name__=='__main__':build()
