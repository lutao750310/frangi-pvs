// The switch only changes the real captured view. Do not reveal indices before the student asks.
const disclosure=q('#shiftSummary')
if(disclosure){
 const group=disclosure.previousElementSibling
 const mark=()=>qa('[data-x]',disclosure).forEach(row=>row.classList.toggle('highlight',q('.step-controls button[aria-pressed=true]',group)?.textContent===('X = '+row.dataset.x)))
 group.addEventListener('click',mark)
 mark()
}
const tryBox=q('#try')
if(tryBox)qa('button',tryBox).forEach(b=>b.onclick=()=>{
 qa('button',tryBox).forEach(a=>a.setAttribute('aria-pressed',a===b?'true':'false'))
 q('output',tryBox).textContent=b.value==='Demo-B'?'选对了。右投射预期以 Z 为主。Demo-B 的第 3 行却是 Y 分量最大，要先回看片子。':'再切到 Demo-B，比较青色方块下的方向与旁边的联合区。两例的体素数相同，方向证据不同。'
})
function parseTable(raw) {
 let lines=[],row=[],v='',inside=false
 const input=raw.replace(/^\uFEFF/,'').replace(/\r\n?/g,'\n')+'\n'
 for(let i=0;i<input.length;i++){
  const c=input[i]
  if(c==='"'){
   if(inside && input[i+1]==='"'){v+='"';i++}else inside=!inside
  }else if(!inside&&(c===','||c==='\n')){
   row.push(v.trim());v=''
   if(c==='\n'){if(row.some(x=>x!==''))lines.push(row);row=[]}
  }else v+=c
 }
 if(inside||lines.length!==2||lines[0].length!==lines[1].length||new Set(lines[0]).size!==lines[0].length)throw Error('请使用对应面板直接导出的单病例 CSV，保留一行表头和一行数据。')
 return Object.fromEntries(lines[0].map((k,i)=>[k,lines[1][i]]))
}
const reader=q('#reader')
if(reader){
const four=reader.dataset.masks==='four'
const sampleText=q('#rawCSV').textContent
const view=q('.resultTable',reader),info=q('output',reader),uploader=q('input[type=file]',reader)
function displayResult(text,source){
 view.replaceChildren()
 try{
  const r=parseTable(text)
  function number(key){
   const t=r[key]
   if(!t||!/^[+-]?(?:\d+\.?\d*|\.\d+)(?:[eE][+-]?\d+)?$/.test(t)||!Number.isFinite(Number(t)))throw Error('找不到有效数值 '+key+'。请核对 CSV 版本。')
   return Number(t)
  }
  if(r.diffusivity_unit!=='mm^2/s'||!Object.hasOwn(r,'qc_notes'))throw Error('请检查单位和表头。请使用面板导出的原始 CSV。')
  const roles=['L_proj','L_assoc','R_proj','R_assoc']
  const names=['左投射','左联合','右投射','右联合']
  let check=[]
  if(!r.subject_id)check.push('未填脱敏编号')
  const layers=roles.map(k=>r['layer_'+k]||'')
  if(four){
   if(layers.some(x=>!x))throw Error('缺少 ROI 图层名，请核对导出表。')
   if(layers.every((x,i)=>x.endsWith('#'+(i+1))) && new Set(layers.map(x=>x.slice(0,-2))).size===1)
    throw Error('这是单掩膜表，请到第 07 节复算。')
   if(new Set(layers).size!==4)check.push('图层名有重复，回到面板核对四张文件')
   if(!r.layer_FA||!r.layer_V1)check.push('未同时载入 FA 和 V1，需核对方向')
  }else if(!layers[0] || new Set(layers.map(x=>x.replace(/#[1-4]$/, ''))).size!==1)
   throw Error('四个标签应来自同一张掩膜。四掩膜表请到附录 B 复算。')
  const bands=roles.map((k,i)=>{
   const n=number('vox_'+k),a=['x','y','z'].map(ax=>number(k+'_'+ax))
   if(!four && !layers[i].endsWith('#'+(i+1)))throw Error('缺少单掩膜标签 #'+(i+1)+'，请核对选择的表格。')
   if(n!==9)check.push(names[i]+'不是 9 体素')
   return [names[i]+(four?' '+layers[i]:' #'+(i+1)),String(n),a.join(', ')]
  })
  if(new Set(roles.map(k=>number(k+'_z'))).size!==1)check.push('四区中心不在同一个 Z 层')
  const sums=['L','R'].map(side=>{
   let coeff=['Dxx_proj','Dxx_assoc','Dyy_proj','Dzz_assoc'].map(k=>number(side+'_'+k))
   if(coeff.some(v=>v<=0))throw Error('扩散系数应大于 0，请核对原表。')
   const [xp,xa,yp,za]=coeff
   return (xp+xa)/(yp+za)
  })
  sums.push((sums[0]+sums[1])/2)
  let original=['L','R','bilateral'].map(key=>number('ALPS_'+key))
  if(sums.some((v,i)=>!Number.isFinite(v)||Math.abs(v-original[i])>1e-6))check.push('指数和八个系数复算值不一致，请回查原始导出')
  if(r.qc_notes)check.push('面板提示　'+r.qc_notes)
  function table(head,rows){
   const el=document.createElement('table')
   for(const [i,row] of [head,...rows].entries()){
    const tr=el.insertRow()
    for(const t of row){
      const c=document.createElement(i===0?'th':'td')
      c.textContent=t;tr.append(c)
    }
   }
   view.append(el)
  }
  const id=document.createElement('b')
  id.textContent=source+'　'+(r.subject_id||'未填编号')
  view.append(id)
  table(['指数','左侧','右侧','双侧'],[['CSV',...original.map(n=>n.toFixed(4))],['系数复算',...sums.map(n=>n.toFixed(4))]])
  table([four?'区域与图层':'标签','体素数','中心 (X, Y, Z)'],bands)
  info.classList.toggle('alert',check.length>0)
  info.textContent=check.join('。')||'指数复算相符，四区各 9 体素，表中无面板警告。定位仍需在原图上确认。'
 }catch(err){
  info.classList.add('alert')
  info.textContent=err.message
 }
}
let revision=0
uploader.onchange=async()=>{
 const ticket=++revision, file=uploader.files[0];if(!file)return
 try{
  if(file.size>1024*1024)throw Error('请选择单病例 CSV，文件过大。')
  let s=await file.text()
  if(ticket===revision)displayResult(s,'本机表格')
 }catch(e){
  if(ticket!==revision)return
  view.replaceChildren();info.classList.add('alert'); info.textContent=e.message
 }
}
q('#reset',reader).onclick=()=>{revision++;uploader.value='';displayResult(sampleText,'模拟练习')}
q('#reset',reader).click()
window.addEventListener('pagehide',()=>q('#reset',reader).click())
}
if(disclosure){
let wasOpen=false
addEventListener('beforeprint',()=>{wasOpen=disclosure.open;disclosure.open=true})
addEventListener('afterprint',()=>disclosure.open=wasOpen)

}
