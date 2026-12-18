const q=(s,p=document)=>p.querySelector(s), qa=(s,p=document)=>Array.from(p.querySelectorAll(s))
const articles=qa('article'), single=articles.length>1, linklist=qa('nav a')
const headings=p=>qa('h2,h3',p)
const resultLink=(title,where,excerpt)=>({title,where,excerpt})
function sectionEntry(h){
 const text=[]
 for(let el=h.nextElementSibling;el&&!el.matches('h1,h2,h3,.pager');el=el.nextElementSibling){
  text.push(el.textContent.trim())
 }
 return resultLink(h.textContent,'#'+(h.id||h.closest('article').id),text.join(' ').replace(/\s+/g,' '))
}
const items=single?articles.flatMap(p=>qa('h1,h2,h3',p).map(sectionEntry)):window.manualIndex
const $drawer=q('#drawer')
function closeMenu(){document.body.classList.remove('open');$drawer.setAttribute('aria-expanded','false')}
$drawer.onclick=()=>{let open=document.body.classList.toggle('open');$drawer.setAttribute('aria-expanded',String(open))}
q('.shade').onclick=closeMenu;linklist.forEach(a=>a.onclick=closeMenu)
function color(){
 const dark=document.documentElement.dataset.mode==='dark'
 q('#theme use').setAttribute('href',dark?'#sun':'#moon')
}
color()
q('#theme').onclick=()=>{let el=document.documentElement;el.dataset.mode=el.dataset.mode==='dark'?'light':'dark';color();try{localStorage.setItem('fpvs-color',el.dataset.mode)}catch{}}
let hs
function follow(){
 let n=0;hs.forEach((h,i)=>{if(h.getBoundingClientRect().top<145)n=i})
 if(innerHeight+scrollY>=document.documentElement.scrollHeight-4)n=hs.length-1
 qa('#anchors a').forEach((a,i)=>a.classList.toggle('here',i===n))
}
function showArticle(){
 const target=document.getElementById(location.hash.slice(1)),p=target?.closest('article')||articles[0]
 if(single){
 articles.forEach(a=>a.hidden=p!==a)
 linklist.forEach(a=>{if(a.hash==='#'+p.id)a.setAttribute('aria-current','page');else a.removeAttribute('aria-current')})
 document.title=q('h1',p).textContent+' · Frangi PVS'
 if(!target||p===target)window.scrollTo(0,0);else target.scrollIntoView()
 }
 hs=headings(p);if (!hs.length) hs=[q('h1',p)];let anchors=q('#anchors');anchors.replaceChildren()
 hs.forEach(h=>{let a=document.createElement('a');a.textContent=h.firstChild.textContent;a.href='#'+h.id;anchors.append(a)})
 follow()
}
showArticle()
window.addEventListener('hashchange',showArticle);window.addEventListener('scroll',follow,{passive:true})
qa('article h2,article h3').forEach(h=>{let a=document.createElement('a');a.href='#'+h.id;a.textContent='#';a.setAttribute('aria-label','本节链接');h.append(a)})
const dlg=q('#finder'),key=q('.query input'),hits=q('#hits')
let selected=0
function focusHit(n){
 const links=qa('a',hits)
 if(!links.length)return
 selected=(n+links.length)%links.length
 links.forEach((a,i)=>a.classList.toggle('point',i===selected))
 links[selected].scrollIntoView({block:'nearest'})
}
function search(){
 const s=key.value.trim().toLowerCase()
 hits.replaceChildren()
 const list=items.filter(r=>s?(r.title+' '+r.excerpt).toLowerCase().includes(s):!r.where.includes('-h'))
 list.sort((a,b)=>Number(b.title.toLowerCase().includes(s))-Number(a.title.toLowerCase().includes(s)))
 for(const r of list.slice(0,28)){
 let a=document.createElement('a'),sub=document.createElement('small')
 a.textContent=r.title;a.href=r.where
 let pos=s?Math.max(0,r.excerpt.toLowerCase().indexOf(s)-16):0
 sub.textContent=(pos?'…':'')+r.excerpt.slice(pos,pos+90);a.append(sub)
 a.onclick=()=>{dlg.close();closeMenu()};hits.append(a)
 }
 if(!list.length)hits.innerHTML='<p>没有找到匹配项，请试试文件名或较短的关键词。</p>'
 selected=0;focusHit(0)
}
key.oninput=search
q('#find').onclick=()=>{dlg.showModal();key.value='';search();key.focus()}
key.onkeydown=e=>{if(['ArrowUp','ArrowDown'].includes(e.key)){e.preventDefault();focusHit(selected+(e.key==='ArrowDown'?1:-1))}
 if(e.key==='Enter'){e.preventDefault();qa('a',hits)[selected]?.click()}}
document.addEventListener('keydown',e=>{
 if(e.key==='Escape')closeMenu()
 if((e.ctrlKey||e.metaKey)&&e.key.toLowerCase()==='k'){e.preventDefault();if(!dlg.open)q('#find').click()}
})
qa('dialog').forEach(d=>{q('.dismiss',d).onclick=()=>d.close();d.onclick=e=>{if(e.target===d)d.close()}})
qa('pre:has(.language-bash),pre:has(.language-python)').forEach(pre=>{
 let btn=document.createElement('button')
 const ico='<svg><use href="#copy"/></svg>'
 btn.innerHTML=ico;btn.className='copy';btn.title='复制';btn.setAttribute('aria-label','复制代码');pre.append(btn)
 btn.onclick=async()=>{
 let s=q('code',pre).textContent.trimEnd(),ok=false
 try{await navigator.clipboard.writeText(s);ok=true}catch{
 let el=document.createElement('textarea');el.value=s;el.style.position='fixed';el.style.top='0';document.body.append(el);el.select();try{ok=document.execCommand('copy')}catch{}el.remove()}
 btn.textContent=ok?'已复制':'手动复制';btn.classList.add('done')
 setTimeout(()=>{btn.innerHTML=ico;btn.classList.remove('done')},1500)
 }
})
// A group may have two independent choices, e.g. location and base image.
qa('.steps').forEach(group=>{
 const frames=qa('figure',group)
 if(frames.length<2)return
 const keys=frames.map(f=>f.dataset.label.split('|'))
 const choices=keys[0].map((_,i)=>[...new Set(keys.map(k=>k[i]))])
 const selected=keys[0].slice()
 const controls=document.createElement('div')
 controls.className='step-controls'
 const buttons=[]
 function select(){
  frames.forEach((f,i)=>{f.hidden=!keys[i].every((v,k)=>v===selected[k])})
  buttons.forEach(([btn,k])=>btn.setAttribute('aria-pressed',String(btn.textContent===selected[k])))
 }
 choices.forEach((labels,k)=>{
  const row=document.createElement('div')
  row.setAttribute('role','group')
  row.setAttribute('aria-label',choices.length===1?'对照操作截图':k?'切换视图':group.closest('#qc')?'切换示例':'选择候选')
  for(const v of labels){
   const btn=document.createElement('button')
   btn.type='button'
   btn.textContent=v
   btn.onclick=()=>{selected[k]=v;select()}
   buttons.push([btn,k])
   row.append(btn)
  }
  controls.append(row)
 })
 group.prepend(controls)
 group.setAttribute('aria-live','polite')
 select()
})
const zoom=q('#zoom'),photo=q('img',zoom)
function fitPhoto(){
 zoom.classList.remove('actual')
 photo.title='按原始大小查看'
}
photo.onclick=()=>{
 const actual=zoom.classList.toggle('actual')
 photo.title=actual?'适应窗口':'按原始大小查看'
}
qa('figure img').forEach(im=>{
 im.tabIndex=0
 im.title='点击放大'
 im.setAttribute('role','button')
 im.onclick=()=>{
  fitPhoto()
  photo.alt=im.alt
  photo.src=im.src
  zoom.showModal()
  zoom.scrollTo(0,0)
 }
 im.onkeydown=e=>{if(e.key==='Enter'||e.key===' '){e.preventDefault();im.click()}}
})
const lab=q('.lab')
if(lab){
 let state={min:'1',tau:'60'}
 const values=JSON.parse(lab.dataset.values)
 function change(){
  let k=state.tau+'-'+state.min,v=values[k]
  q('.plate div:last-child img',lab).src='assets/phantom/'+k+'.png'
  qa('button',lab).forEach(b=>b.setAttribute('aria-pressed',String(b.value===state[b.dataset.set])))
  q('[data-readout]').textContent='响应达标 '+v[0]+' 个体素，连成 '+v[1]+' 簇。体积筛选后保留 '+v[2]+' 簇，共 '+v[3].toFixed(2)+' mm³。'
 }
 qa('button',lab).forEach(b=>b.onclick=()=>{state[b.dataset.set]=b.value;change()})
 change()
}

// Printed exercises include the discussion even if the reader has not opened it.
const answers=qa('#appendix details')
if(answers.length){
 let closed=[]
 window.addEventListener('beforeprint',()=>{
  closed=answers.filter(item=>!item.open)
  closed.forEach(item=>item.open=true)
 })
 window.addEventListener('afterprint',()=>closed.forEach(item=>item.open=false))
}

const trial=q('#review-trial')
if(trial){
 const keep=q('[data-keep]',trial),drop=q('[data-drop]',trial)
 let kept=false,excluded=false
 function tally(){
  keep.textContent=kept?'取消保留 A':'确认保留 A'
  drop.textContent=excluded?'恢复 B':'排除 B'
  keep.setAttribute('aria-pressed',String(kept))
  drop.setAttribute('aria-pressed',String(excluded))
  const count=49-Number(excluded),voxels=418-(excluded?17:0)
  const pct=(voxels/1322399*100).toFixed(6)
  q('output',trial).textContent='WM　'+count+' 簇　'+(voxels*.25).toFixed(2)+' mm³　'+pct+'%\nBG 仍为 31 簇。合计计入 '+(31+count)+' 簇，其中已保留 '+Number(kept)+' 簇，默认计入 '+(31+count-Number(kept))+' 簇。'
 }
 keep.onclick=()=>{kept=!kept;tally()}
 drop.onclick=()=>{excluded=!excluded;tally()}
 q('[data-reset]',trial).onclick=()=>{kept=excluded=false;tally()}
 tally()
 trial.hidden=false
}
