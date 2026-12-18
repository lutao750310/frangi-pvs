// One shared renderer. Coordinates in the public examples are relative offsets only.
;(() => {
  const host = document.querySelector('.dir-demo')
  if (!host) return
  const cells = JSON.parse(document.getElementById('dir-cells').textContent)
  const local = host.dataset.origins ? JSON.parse(host.dataset.origins) : null
  const samples = cells.map((v,i) => {
    const zs = v.map(p => p[2])
    const start = Math.min(...zs)
    const count = Math.max(...zs)-start+1
    return {v, start, count, zero:local ? local[i][2] : 1-start}
  })
  const views = [
    // Horizontal and vertical dimensions, normal, horizontal sign, orientation labels.
    ['轴位',0,1,2,-1,'右左前后'],
    ['冠状位',0,2,1,-1,'右左上下'],
    ['矢状位',1,2,0,1,'后前上下']
  ]
  const spacing = [1,0.5,0.5]
  const labels = ['基底节','白质 B','白质 A','圆管模型']
  const notes = [
    '轴位每层只占 1～2 个体素。看矢状位，同一簇跨 9 层上下延伸。',
    '白质 B 的 17 个体素落在同一张矢状切片上。沿斜线看，翻轴位时小截面的位置也在移动。',
    '白质 A 在起始显示的轴位沿斜向延伸。翻到两端，观察同一簇的截面如何变小。'
  ]
  const panels = () => views.map(([name]) =>
    '<figure><figcaption>'+name+'<span></span></figcaption><canvas width="990" height="720" role="img"></canvas></figure>').join('')
  host.innerHTML = `
    <div class="dir-live">
      <div class="dir-tabs" role="group" aria-label="选择观察对象">
        ` + labels.map((name,i) => '<button data-example="'+i+'">'+name+'</button>').join('') + `
      </div>
      <div class="dir-meta"></div>
      <div class="dir-views">`+panels()+`</div>
      <div class="dir-slider">
        <label for="dir-position"></label>
        <button class="dir-minus" aria-label="减小数值">−</button>
        <input id="dir-position" type="range" step="1">
        <button class="dir-plus" aria-label="增大数值">＋</button>
        <button class="dir-reset">复位</button>
      </div>
      <div class="dir-tools">
        <button class="dir-quiz" aria-pressed="false">只看轴位</button>
        <button class="dir-expand">投屏</button>
      </div>
      <div class="dir-note" aria-live="polite"></div>
    </div>
    <div class="dir-paper"></div>`
  const live = host.querySelector('.dir-live')
  const $ = s => live.querySelector(s)
  const slider = $('#dir-position')
  let index=0, quiz=false
  // The solid is a finite cylinder of radius 0.5 mm and length 8 mm.
  // At inclination phi, its axis lies in the coronal plane.
  function tube(ctx, unit, a, b, n, sign, u) {
    const c=Math.abs(unit[n]), psi=Math.atan2(-unit[b],sign*unit[a])
    const extent=Math.min(0.5/Math.max(c,1e-8),4/Math.max(Math.sqrt(1-c*c),1e-8))
    ctx.save()
    ctx.rotate(psi)
    ctx.beginPath()
    for (const side of [-1,1]) {
      for(let k=0;k<=240;k++){
        const h=side*extent*(1-2*k/240)
        ctx.lineTo(h*u,side*Math.sqrt(Math.max(0,0.25-c*c*h*h))*u)
      }
    }
    ctx.closePath()
    ctx.fill()
    ctx.restore()
    return c>1-1e-8 ? '横断 · 圆形' : c<1e-8 ? '纵切 · 长条' : extent>=3.99 ? '斜切 · 长截面' : '斜切 · 椭圆'
  }

  function paint(container, choice, t) {
    const sample=samples[choice], z=sample?t-sample.zero:0
    const phi=t*Math.PI/180, axis=[Math.cos(phi),0,Math.sin(phi)]
    const counts=[]
    container.querySelectorAll('canvas').forEach((el,i)=>{
      const [name,a,b,n,sign,marks]=views[i], ctx=el.getContext('2d'), u=18
      ctx.setTransform(3,0,0,3,0,0)
      ctx.fillStyle='#102439'
      ctx.fillRect(0,0,330,240)
      ctx.translate(165,118)
      ctx.strokeStyle='#203b53'
      ctx.lineWidth=0.6
      ctx.beginPath()
      for(let k=-7;k<=7;k++){ctx.moveTo(k*u,-5*u);ctx.lineTo(k*u,5*u)}
      for(let k=-5;k<=5;k++){ctx.moveTo(-7*u,k*u);ctx.lineTo(7*u,k*u)}
      ctx.stroke()
      ctx.fillStyle=choice===0?'#ff846b':sample?'#f6d052':'#61e1d8'
      let caption
      if(sample){
        const loc=[0,0,z], vox=sample.v.filter(p=>p[n]===loc[n])
        counts.push(vox.length)
        for(const p of vox)ctx.fillRect((sign*p[a]-.5)*spacing[a]*u+.3,(-p[b]-.5)*spacing[b]*u+.3,spacing[a]*u-.6,spacing[b]*u-.6)
        caption=vox.length+' 体素'
        if(i){
          ctx.strokeStyle='#a1e4ec'
          ctx.lineWidth=1.3
          ctx.setLineDash([3,3])
          ctx.beginPath()
          ctx.moveTo(-7*u,-z*spacing[2]*u)
          ctx.lineTo(7*u,-z*spacing[2]*u)
          ctx.stroke()
          ctx.setLineDash([])
        }
      }else caption=tube(ctx,axis,a,b,n,sign,u)
      el.parentNode.querySelector('span').textContent=caption
      el.setAttribute('aria-label',labels[choice]+' · '+name+' · '+caption)
      ctx.font='18px system-ui'
      ctx.textAlign='center'
      ctx.textBaseline='middle'
      ctx.fillStyle='#c4d4e5'
      ;[[-148,0],[148,0],[0,-103],[0,105]].forEach(([x,y],k)=>ctx.fillText(marks[k],x,y))
      ctx.fillRect(-128,94,u*2,1.5)
      ctx.font='15px system-ui'
      ctx.fillText('2 mm',-110,109)
    })
    return counts
  }

  function draw(){
    const s=samples[index], t=Number(slider.value)
    const counts=paint($('.dir-views'),index,t)
    $('.dir-meta').textContent=s?
      (local?'峰值 ('+local[index].join(', ')+')　·　':'')+'全簇 '+s.v.length+' 体素　·　'+s.v.length/4+' mm³　·　虚线标出当前轴位层面':
      '几何示意　·　直径 1 mm，长 8 mm　·　三个切面均通过中心'
    const label=s?(local?'轴位 Z = '+t:'轴位 第 '+t+' / '+s.count+' 层'):'与左右轴夹角 '+t+'°'
    $('label').textContent=label
    slider.setAttribute('aria-valuetext',label)
    $('.dir-minus').disabled=t<=Number(slider.min)
    $('.dir-plus').disabled=t>=Number(slider.max)
    const answer=s?'本层有 '+counts[0]+' 个体素。'+notes[index]:
      t===90?'管子沿上下轴，轴位切出圆点。拖到 0°，看看圆点换到了哪个切面。':
      t===0?'管子沿左右轴，圆点出现在矢状位。ALPS 在侧脑室体部旁近似采用这一方向。':
      '管子在冠状面内倾斜。比较轴位和矢状位截面的长短，再分别试 0° 和 90°。'
    $('.dir-note').textContent=quiz?'先猜一猜，换到冠状位和矢状位，会看见什么？':answer
    live.classList.toggle('dir-ask',quiz)
    for(const fig of live.querySelectorAll('figure:not(:first-child)'))fig.setAttribute('aria-hidden',String(quiz))
    $('.dir-quiz').textContent=quiz?'揭晓三切面':'只看轴位'
    $('.dir-quiz').setAttribute('aria-pressed',String(quiz))
  }
  function choose(i){
    index=i
    const s=samples[i]
    live.querySelectorAll('[data-example]').forEach(b=>b.setAttribute('aria-pressed',String(+b.dataset.example===i)))
    slider.min=s?s.zero+s.start:0
    slider.max=s?Number(slider.min)+s.count-1:90
    slider.value=s?s.zero:90
    draw()
  }
  live.querySelectorAll('[data-example]').forEach(b=>b.onclick=()=>choose(+b.dataset.example))
  slider.oninput=draw
  $('.dir-minus').onclick=()=>{slider.stepDown();draw()}
  $('.dir-plus').onclick=()=>{slider.stepUp();draw()}
  $('.dir-reset').onclick=()=>{quiz=false;choose(index)}
  $('.dir-quiz').onclick=()=>{quiz=!quiz;draw()}
  // Keep the same state when projecting. An actual dialog contains keyboard focus.
  const dialog=document.createElement('dialog')
  dialog.className='dir-screen'
  dialog.setAttribute('aria-label','方向与切面投屏')
  document.body.append(dialog)
  const expand=$('.dir-expand')
  expand.onclick=()=>{
    if(dialog.open){dialog.close();return}
    dialog.append(live)
    expand.textContent='退出投屏'
    dialog.showModal()
    expand.focus()
  }
  dialog.onclose=()=>{
    host.prepend(live)
    expand.textContent='投屏'
    expand.focus({preventScroll:true})
  }
  const print=document.getElementById('print-c')
  if(print)print.onclick=()=>{
    document.documentElement.classList.add('dir-print')
    window.print()
  }
  window.addEventListener('afterprint',()=>document.documentElement.classList.remove('dir-print'))
  choose(0)
  function pair(paper, examples) {
    for(const [i,t,title] of examples){
      const strip=document.createElement('div')
      strip.className='dir-views'
      strip.innerHTML=panels()
      paint(strip,i,t)
      const caption=document.createElement('p')
      caption.textContent=title
      paper.append(strip,caption)
    }
  }
  pair(host.querySelector('.dir-paper'),[
    [0,samples[0].zero,'基底节　轴位只见 2 个体素，矢状位可见 12 个。'],
    [1,samples[1].zero,'白质 B　这一层只见 3 个体素，矢状位可见 17 个。']
  ])
  pair(document.querySelector('.dir-model-print'),[
    [3,90,'90°　上下走行，轴位呈圆形。'],
    [3,0,'0°　左右走行，矢状位呈圆形。']
  ])
  window.addEventListener('hashchange',()=>{if(dialog.open)dialog.close()})
})()
