"""Build a portable static website from a fixed list of Markdown documents."""
from pathlib import Path
import base64,html,re,json,zipfile,shutil,hashlib,struct
from bs4 import BeautifulSoup as Soup
from markdown import markdown
base=Path(__file__).resolve().parent
theme=base/'theme'
out=base/'docs'
chapters=[
 ('index','使用指南','手册概览'),('setup','使用指南','安装与文件准备'),
 ('segmentation','影像预处理','BET、FAST 与 FIRST'),('registration','影像预处理','FLAIR 配准'),
 ('panel','Frangi 定量','定位与逐簇复核'),('tuning','Frangi 定量','阈值与体积筛选'),
 ('script','Frangi 定量','修改脚本与复算'),('outputs','结果与排错','核对导出结果'),('faq','结果与排错','常见问题'),
 ('appendix','附录','A　白质候选复核')]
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

def install_screens(directory):
    """Only copy individually reviewed screenshots. No subject directories are read."""
    src=theme/'steps'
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

def step_figures(s,screens):
    # Adjacent Markdown images form a comparison. Without JS every frame is visible.
    for group in s.select('p:has(> img)'):
        images=group.find_all('img',recursive=False)
        if group.get_text(strip=True) or not images:continue
        group.name='div'
        group['class']='steps'
        for im in images:
            name=Path(im['src']).name
            if im['src']!='../theme/steps/'+name or name not in screens:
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

def enrich(s,slug,screens):
    step_figures(s,screens)
    for tab in s.select('table'):tab.wrap(s.new_tag('div',attrs={'class':'scroll'}))
    for i,hh in enumerate(s.select('h2,h3')): hh['id']=slug+'-h'+str(i+1)
    for el in s.select('a[href]'):
        if el['href']=='../docs/PVS_Frangi.zip':el['href']='PVS_Frangi.zip'
        if el['href'].endswith('.md'):el['href']=el['href'][:-3]+'.html'
        if el['href'].startswith('https://'):el['rel']='noopener';el['target']='_blank'
    return s
def shell(**kw):
    page=read('template.html')
    for k,v in kw.items():page=page.replace('%%'+k+'%%',v)
    return page
def build():
    assets=out/'assets'
    assets.mkdir(parents=True,exist_ok=True)
    (out/'.nojekyll').touch()
    screens=install_screens(assets/'steps')
    for f in ['main.js','main.css','brand.svg']:shutil.copyfile(theme/f,assets/f)
    (assets/'phantom').mkdir(exist_ok=True)
    for f in ['response','signal']+[f'{a}-{b}' for a in (40,60,80) for b in (1,2,5)]:
        shutil.copyfile(theme/'phantom'/(f+'.png'),assets/'phantom'/(f+'.png'))
    with zipfile.ZipFile(out/'PVS_Frangi.zip','w',compression=zipfile.ZIP_DEFLATED) as z:
        for name in 'Frangi.py Review.py T1_grid_check.py review_export.py panel_text.py batch.py check.py check_inputs.sh controls.py domains.sh engine.py launch.sh layers.py run_frangi.py'.split():
            z.write(base/'software/PVS_Frangi'/name,'PVS_Frangi/'+name)
    search=[]
    for i,(slug,group,title) in enumerate(chapters):
        md=(base/'chapters'/(slug+'.md')).read_text(encoding='utf8')
        h=markdown(md,extensions=['tables','fenced_code','sane_lists'])
        h=h.replace('<!-- review-sheet -->',review_sheet())
        s=enrich(Soup(h.replace('<!-- strip -->',strip()).replace('<!-- experiment -->',experiment()),'html.parser'),slug,screens)
        for head in s.select('h1,h2,h3'):
            txt=[]
            for tag in head.next_siblings:
                if tag.name in ('h1','h2','h3'):break
                if tag.name:txt.append(tag.get_text(' ',strip=True))
            url=slug+'.html'+('#'+head['id'] if head.has_attr('id') else '')
            search.append(dict(title=head.get_text(),where=url,excerpt=' '.join(txt)))
        article=f'<article id="{slug}"><div class="crumb"><a href="index.html">操作手册</a><i>/</i>{group}</div>{s}{pager(chapters,i)}</article>'
        page=shell(nav=nav(chapters,i),title=s.h1.get_text(),home='index.html',content=article,
            icon='assets/brand.svg',css='<link rel="stylesheet" href="assets/main.css">',
            script='<script src="assets/search.js"></script><script src="assets/main.js"></script>',
            download='<a href="PVS_Frangi.zip" download aria-label="下载脚本包"><svg><use href="#download"/></svg><span>下载脚本</span></a>')
        (out/(slug+'.html')).write_text(page,encoding='utf8')
    (assets/'search.js').write_text('window.manualIndex='+json.dumps(search,ensure_ascii=False)+';',encoding='utf8')
if __name__=='__main__':build()
