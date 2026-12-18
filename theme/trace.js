// All coordinates refer to the displayed crop. Only the two precomputed
// thresholds are available. Switching the background never alters the result.
;(async()=>{
const host=document.querySelector('.tr-host')
const {marks,samples,frames,legend}=JSON.parse(document.getElementById('trace-cells').textContent)
const tiles=new Image()
tiles.src='assets/steps/trace-tiles.png'
await tiles.decode()
const prompts=[
 ['① 上方暗线','这一小段暗线有没有进入搜索范围？','①② 两处都没有白质覆盖。保留边界只取消内缩，不会扩张白质。'],
 ['② 同处邻层','和①比，换一层后白圈有没有进入搜索区？','①② 在同一列、同一行。它们的响应都很强，但没有进入 BG 或 WM。'],
 ['③ 黄标前方','从第 2 层翻到第 4 层。搜索范围和响应，哪一个变了？','第 2 至 4 层都在 WM 内。第 2 层响应为零，后两层才有黄标。'],
 ['④ 左上暗点','看第 7、8 层。只取消外扩，哪一层仍被排除？','第 7 层在深蓝区，第 8 层只在外扩带。停在第 8 层，选中图像向左移一格，再看红标。'],
 ['⑤ 右下暗段','对照第 8、9 层。调低阈值能让第 8 层着色吗？','两层响应都约为 0.232。只有第 9 层进入 BG。降到 0.040 也不会把第 8 层划进搜索区。']
]
let site=2, [x,y,z]=marks[site], base='t1',thr=6,show=true,guess=false
const mk=(tag,cls='',text='')=>{
 const el=document.createElement(tag)
 el.className=cls
 el.textContent=text
 return el
}
// Legend entries give search area and outcomes at 0.040 and 0.060.
const codeAt=(col,row,s)=>legend[frames[s-1][row-1].charCodeAt(col-1)-65]
const domains={W:'白质 WM',B:'基底节 BG',X:'区外',C:'CSF 掩膜',D:'CSF 外扩带'}
function info(s){
 const code=codeAt(x,y,s),r=code[0],state=code[thr===4?1:2]
 const index=marks.findIndex(([c,row])=>x===c&&y===row)
 const bucket=state==='-'?'—':code[1]==='L'?'<0.040':code[2]==='L'?'0.040 至 <0.060':'≥0.060'
 const score=index<0?bucket:samples[index][s-1].toFixed(4)+(state==='-'?'＊':'')
 let title,reason,short
 if(r==='C'){
  title='大块 CSF 掩膜内'
  reason='原掩膜已经覆盖白圈。即使取消外扩，这里仍会被排除。'
  short='CSF 内'
 }else if(r==='D'){
  title='位于 CSF 外扩带'
  reason='原掩膜未覆盖此点。向外扩展 1 mm 后，这里进入排除区。'
  short='外扩带'
 }else if(r==='X'){
  title='未进入搜索范围'
  reason='这里既不在 BG，也不在 WM。降低响应阈值无法扩大搜索范围。'
  short='区外'
 }else if(state==='L'){
  title='管状响应未达标'
  reason=index===2&&s===2?'三个尺度都没有产生正的暗管响应。邻层有黄标也不会自动补齐这一点。':'这里在搜索区内，但响应低于当前下限。相邻层达标不会自动补齐这一层。'
  short='低响应'
 }else if(state==='S'){
  title='连通簇体积过小'
  reason='响应与 FLAIR 筛选均已通过。整簇体积小于 1 mm³，未能入选。'
  short='过小'
 }else{
  title=r==='W'?'白质候选':'基底节候选'
  reason='响应与 FLAIR 筛选均已通过，整簇体积在 1–50 mm³ 内。'+(show?'':'打开「候选」可见叠图。')
  short=r==='W'?'WM 入选':'BG 入选'
 }
 return {title,reason,short,score,domain:domains[r],hit:state==='K',index}
}
const tile=mk('canvas')
tile.width=56
tile.height=52
function draw(c,s,layer,type='t1',threshold=6){
 const ctx=c.getContext('2d')
 const left=((s-1)%3+(type==='fl'?3:0))*56,top=Math.floor((s-1)/3)*52
 tile.getContext('2d').drawImage(tiles,left,top,56,52,0,0,56,52)
 ctx.drawImage(tile,0,0,c.width,c.height)
 if(!layer)return
 for(let row=1;row<=52;row++)for(let col=1;col<=28;col++){
  const code=codeAt(col,row,s),r=code[0]
  if(layer==='candidate'){
   if(code[threshold===4?1:2]!=='K')continue
   ctx.fillStyle=r==='B'?'#f73a2bd4':'#ffd526e0'
  }else if(r==='C'||r==='D')ctx.fillStyle=r==='C'?'#1955cbb8':'#60c7f5aa'
  else if(r==='B'||r==='W')ctx.fillStyle=r==='B'?'#f73a2b7a':'#ffd5266a'
  else continue
  ctx.fillRect((col-1)*24,(row-1)*12,24,12)
 }
}
function plate(el,X,Y,Z,points,caption,layer){
 const slot=mk('div','tr-cell'),canvas=mk('canvas','')
 canvas.width=672;canvas.height=624
 draw(canvas,Z,layer)
 const ctx=canvas.getContext('2d')
 for(const [i,dx,dy] of points){
  const [cx,cy]=i===-1?[X,Y]:marks[i]
  const u=24*(cx-.5),v=12*(cy-.5),len=Math.hypot(dx,dy),r=i===-1?22:21
  ctx.beginPath();ctx.arc(u,v,r,0,2*Math.PI)
  if(i!==-1){ctx.moveTo(u+r*dx/len,v+r*dy/len);ctx.lineTo(u+dx,v+dy)}
  for(const [tone,width] of [['#122231',10],['white',4]]){ctx.strokeStyle=tone;ctx.lineWidth=width;ctx.stroke()}
  if(i!==-1){
   ctx.beginPath();ctx.arc(u+dx,v+dy,35,0,2*Math.PI);ctx.fillStyle='#074b54';ctx.fill()
   ctx.lineWidth=4;ctx.strokeStyle='white';ctx.stroke()
   ctx.textAlign='center';ctx.textBaseline='middle';ctx.fillStyle='white';ctx.font='bold 46px sans-serif';ctx.fillText(String(i+1),u+dx,v+dy+2)
  }
 }
 canvas.setAttribute('aria-label',caption);slot.append(canvas,mk('span','',caption));el.append(slot)
}

const overview=document.querySelector('[data-strip=overview]')
plate(overview,0,0,3,[[0,145,-65]],'第 3 层　①','candidate')
plate(overview,0,0,2,[[1,145,-60],[2,149,89]],'第 2 层　②③','candidate')
plate(overview,0,0,7,[[3,-140,-62],[4,155,65]],'第 7 层　④⑤','candidate')
const pairs=document.querySelector('[data-strip=pairs]')
plate(pairs,16,32,2,[[-1,0,0]],'③ 第 2 层 · 无黄标','candidate')
plate(pairs,16,32,3,[[-1,0,0]],'③ 第 3 层 · 有黄标','candidate')
plate(pairs,17,19,8,[[-1,0,0]],'⑤ 第 8 层 · 区外','roi')
plate(pairs,17,19,9,[[-1,0,0]],'⑤ 第 9 层 · BG 内','roi')
const root=mk('section','tr-app'),dialog=mk('dialog','tr-cinema')
dialog.setAttribute('aria-label','五处候选追踪');document.body.append(dialog)
root.innerHTML=`
<div class="tr-bar"><b>五处候选追踪　·　局部九层</b><div><button data-el="quiz">隐藏判读</button><button data-el="screen">放大投屏</button></div></div>
<div class="tr-tabs" data-el="tabs" role="group" aria-label="五个观察点"></div>
<div class="tr-control">
 <div><button data-el="back" aria-label="上一层">−</button><b data-el="Z"></b><button data-el="next" aria-label="下一层">＋</button><button data-el="reset">回到原点</button></div>
 <div><button data-el="t1">T1</button><button data-el="fl">FLAIR</button><label><input data-el="show" type="checkbox" checked>候选</label></div>
 <div>响应 <button data-el="t6">0.060</button><button data-el="t4">0.040</button></div>
</div>
<div class="tr-body">
 <div class="tr-map"><b data-el="mapTitle">最终候选</b><div><canvas data-el="cand" width="672" height="624" tabindex="0" aria-label="最终候选，点击或按方向键换点"></canvas><i></i></div><small>红色 BG　黄色 WM</small></div>
 <div class="tr-map"><b>搜索范围与 CSF 排除区</b><div><canvas data-el="roi" width="672" height="624" tabindex="0" aria-label="搜索图，点击或按方向键换点"></canvas><i></i></div><small>深蓝 CSF 掩膜　浅蓝外扩带</small></div>
 <div class="tr-answer" aria-live="polite"><small data-el="xyz"></small><strong data-el="why"></strong><span data-el="note"></span><dl data-el="stats"></dl></div>
</div>
<div class="tr-row"><b data-el="fixed"></b><span>点层号翻层　＊ 区外补算</span></div>
<div class="tr-track" data-el="track"></div>
<div class="tr-hint"><span data-el="hint"></span><button data-el="example">定位阈值对照点</button></div>
<small>白圈中心为当前点。点图换位置，Tab 选图后可用方向键微调。T1 / FLAIR 只切换底图。固定 1–50 mm³，开启 FLAIR 筛选并保留白质边界。</small>`
const $=k=>root.querySelector('[data-el="'+k+'"]')
const on=(el,value)=>el.setAttribute('aria-pressed',String(value))
const button=(where,text,fn)=>{const b=mk('button','',text);b.type='button';b.onclick=fn;$(where).append(b);return b}
function select(n){site=n;[x,y,z]=marks[n];update()}
const tabs=prompts.map(([label],i)=>button('tabs',label,()=>select(i)))
const track=Array.from({length:9},(_,i)=>button('track','',()=>{z=i+1;update()}))
function update(){
 const v=info(z),[cx,cy]=marks[site],same=x===cx&&y===cy
 $('Z').textContent='第 '+z+' 层'
 $('xyz').textContent='第 '+x+' 列 · 第 '+y+' 行 · 第 '+z+' 层'
 $('back').disabled=z===1
 $('next').disabled=z===9
 $('show').checked=show
 $('mapTitle').textContent=show?'最终候选':(base==='t1'?'T1':'FLAIR')+' 底图'
 $('quiz').textContent=guess?'显示判读':'隐藏判读'
 $('reset').textContent='回到'+'①②③④⑤'[site]
 for(const id of ['t1','fl'])on($(id),base===id)
 for(const n of [4,6])on($('t'+n),thr===n)
 tabs.forEach((el,i)=>on(el,x===marks[i][0]&&y===marks[i][1]&&z===marks[i][2]))
 draw($('cand'),z,show?'candidate':null,base,thr)
 draw($('roi'),z,'roi',base,thr)
 for(const marker of root.querySelectorAll('.tr-map i')){
  marker.style.left=(x-.5)*100/28+'%'
  marker.style.top=(y-.5)*100/52+'%'
 }
 $('why').textContent=guess?'先猜一猜':v.title
 $('note').textContent=guess?(same?prompts[site][1]:'白圈里有颜色吗？先辨认搜索范围，再看最终候选。'):v.reason
 $('stats').replaceChildren()
 if(!guess){
  for(const [k,m] of [['搜索范围',v.domain],[v.index<0?'响应范围':'Frangi 响应',v.score],['当前下限',(thr/100).toFixed(3)]]){
   const row=mk('div')
   row.append(mk('dt','',k),mk('dd','',m))
   $('stats').append(row)
  }
 }
 $('fixed').textContent='固定第 '+x+' 列、第 '+y+' 行'
 track.forEach((el,j)=>{
  const item=info(j+1)
  el.replaceChildren(mk('span','','第 '+(j+1)+' 层'))
  if(!guess){
   if(v.index>=0)el.append(mk('b','',item.score))
   el.append(mk('span','',item.short))
  }
  el.dataset.hit=String(!guess&&item.hit)
  on(el,j+1===z)
 })
 const isExample=x===15&&y===33&&z===3
 $('example').hidden=guess||isExample
 $('hint').textContent=guess?'先对照两幅图，再点「显示判读」核对。':isExample?'在同一位置切换 0.060 和 0.040。这里始终位于 WM 内，只有下限降到 0.040 才会出现黄标。':(same?prompts[site][2]:'已切换到自由选点。点「回到'+'①②③④⑤'[site]+'」可恢复原来的观察点。')
}
$('example').onclick=()=>{
 site=2
 z=3
 thr=6
 show=true
 move(15,33)
 $('t4').focus({preventScroll:true})
}
$('quiz').onclick=()=>{guess=!guess;update()}
$('screen').onclick=()=>{
 if(dialog.open){dialog.close();return}
 dialog.append(root)
 $('screen').textContent='退出投屏'
 dialog.showModal()
 document.body.classList.add('tr-lock')
 dialog.scrollTop=0
}
dialog.onclose=()=>{
 document.body.classList.remove('tr-lock')
 host.append(root)
 $('screen').textContent='放大投屏'
 $('screen').focus({preventScroll:true})
}
$('back').onclick=()=>{z=Math.max(1,z-1);update()}
$('next').onclick=()=>{z=Math.min(9,z+1);update()}
$('reset').onclick=()=>select(site)
$('show').onchange=e=>{show=e.target.checked;update()}
for(const id of ['t1','fl'])$(id).onclick=()=>{base=id;update()}
for(const n of [4,6])$('t'+n).onclick=()=>{thr=n;update()}
function move(col,row){
 x=Math.min(28,Math.max(1,col))
 y=Math.min(52,Math.max(1,row))
 update()
}
for(const c of [$('cand'),$('roi')]){
 c.onclick=e=>{
  const box=c.getBoundingClientRect()
  move(1+Math.floor((e.clientX-box.left)*28/box.width),1+Math.floor((e.clientY-box.top)*52/box.height))
 }
 c.onkeydown=e=>{
  const step={ArrowLeft:[-1,0],ArrowRight:[1,0],ArrowUp:[0,-1],ArrowDown:[0,1]}[e.key]
  if(!step)return
  e.preventDefault()
  move(x+step[0],y+step[1])
 }
}
update()
host.replaceChildren(root)
})().catch(error=>{
 document.querySelector('.tr-host').textContent='交互图未能加载。可先查阅下方的五处对照表。离线使用时请保留完整的 assets 文件夹。'
 console.error(error)
})
