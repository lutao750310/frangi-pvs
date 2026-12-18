// Each local sample combines six-bit grey levels with seven independent BET masks.
(() => {
  const data = JSON.parse(document.getElementById('bet-samples').textContent)
  const host = document.getElementById('bet-lab')
  const width = 80, height = 72, scale = 6, ref = data.levels.indexOf(50)
  const sites = ['额部', '画区层面', '颞部', '后缘', '近颅顶']
  const hints = [
    '看上方偏右的凹陷。对照底图，黄线是否进入脑组织？',
    '看右侧边缘。两档在这一层很接近，换到额部再比较。',
    '沿着上方弧线看颞部边缘。翻到相邻层，边界的变化是否持续？',
    '看下方后缘。把右图调到 0.15，观察黄线有没有延伸到脑外低信号区。',
    '沿左侧弧线逐层看。靠近颅顶时，应同时检查轮廓和底图。'
  ]
  const legend = [
    '黄线为掩膜边界。',
    '黄色覆盖的是保留区域。',
    '仅在各自掩膜内的部分着色。蓝色仅默认档保留，橙色仅右图保留。',
    '已隐藏掩膜，先沿着 b0 观察边缘。'
  ]
  const level = k => (data.levels[k]/100).toFixed(2)
  const volume = k => data.ml[k].toFixed(1)+' mL'
  const lab = document.createElement('div')
  const screen = document.createElement('dialog')
  screen.className = 'bet-projection'
  screen.setAttribute('aria-label','放大投屏 · BET 阈值对照')
  document.body.append(screen)
  lab.className = 'bet-board'
  lab.innerHTML = `
    <div class="bet-top">
      <b>同一 b0，比较脑掩膜</b>
      <div><button data-action="reset">复位</button><button data-action="screen">放大投屏</button></div>
    </div>
    <div class="bet-controls">
      <div class="bet-group" data-control="site" role="group" aria-label="局部位置"></div>
      <div class="bet-group" data-control="threshold" role="group" aria-label="右图阈值"></div>
      <div class="bet-tools">
        <div class="bet-group" data-control="mode" role="group" aria-label="叠图显示"></div>
        <div class="bet-layer"><button data-action="prev" aria-label="上一层">−</button>
          <span></span><button data-action="next" aria-label="下一层">＋</button></div>
      </div>
    </div>
    <div class="bet-panels"></div>
    <output class="bet-caption" aria-live="polite"></output>
    <div class="bet-hint"></div>`
  const find = selector => lab.querySelector(selector)
  const action = name => find('[data-action="'+name+'"]')
  const initial = {site:0, threshold:data.levels.indexOf(25), slice:1, mode:0}
  const state = {...initial}
  const controls = {}
  for (const [key,labels] of Object.entries({
    site:sites, threshold:data.levels.map((_,i)=>level(i)), mode:['轮廓','填充','差异','只看底图']
  })) {
    const group = find('[data-control="'+key+'"]')
    controls[key] = labels.map((text,i)=>{
      const btn = document.createElement('button')
      btn.textContent = text
      btn.onclick = () => {
        if (key==='site' && i!==state.site) state.slice=1
        state[key]=i
        render()
      }
      group.append(btn)
      return btn
    })
  }
  const panels = ['b0 局部','默认阈值','对照阈值'].map(name=>{
    const panel = document.createElement('div')
    panel.innerHTML = '<div><b></b><small></small></div><canvas role="img"></canvas>'
    const canvas = panel.querySelector('canvas')
    canvas.width = width*scale
    canvas.height = height*scale
    canvas.setAttribute('aria-label',name)
    find('.bet-panels').append(panel)
    return {ctx:canvas.getContext('2d'),label:panel.querySelector('b'),detail:panel.querySelector('small')}
  })
  const plane = document.createElement('canvas')
  plane.width=width
  plane.height=height
  const ctx=plane.getContext('2d')
  function draw({ctx:out},grey,masks,k) {
    const bit=1<<k, other=1<<(k===ref?state.threshold:ref)
    const inside=j=>masks.charCodeAt(j)&bit
    const rgba=ctx.createImageData(width,height)
    for (let j=0;j<grey.length;j++) {
      const value=grey.charCodeAt(j)*255/63
      const diff=state.mode===2 && !(masks.charCodeAt(j)&other)
      const alpha=k<0 || !inside(j) ? 0 : diff ? .82 : state.mode===1 ? .38 : 0
      const rgb=diff && k===ref ? [34,166,255] : [255,158,21]
      for(let c=0;c<3;c++) rgba.data[4*j+c]=value*(1-alpha)+alpha*rgb[c]
      rgba.data[4*j+3]=255
    }
    ctx.putImageData(rgba,0,0)
    out.drawImage(plane,0,0,width*scale,height*scale)
    if(k<0 || state.mode>1) return
    out.strokeStyle='#ffdb56'
    out.lineWidth=3.4
    out.beginPath()
    // Trace transitions only. The crop border is not a brain boundary.
    for(let j=0;j<masks.length;j++) {
      const x=(j%width)*scale, y=Math.floor(j/width)*scale
      if(x && inside(j)!==inside(j-1)){out.moveTo(x,y);out.lineTo(x,y+scale)}
      if(y && inside(j)!==inside(j-width)){out.moveTo(x,y);out.lineTo(x+scale,y)}
    }
    out.stroke()
  }
  function render() {
    const {site,slice,threshold,mode}=state
    const [grey,bits]=data.views[site][slice].map(v=>atob(v))
    for(const [key,items] of Object.entries(controls)) {
      items.forEach((el,n)=>el.setAttribute('aria-pressed',String(state[key]===n)))
    }
    find('.bet-layer span').textContent='局部 '+(slice+1)+' / 3'
    action('prev').disabled=slice===0
    action('next').disabled=slice===2
    ;[-1,ref,threshold].forEach((k,i)=>{
      const p=panels[i]
      p.label.textContent=i===0?'b0 底图':(i===1?'默认 ':'对照 ')+level(k)
      p.detail.textContent=i===0?sites[site]:volume(k)
      p.ctx.canvas.setAttribute('aria-label',sites[site]+'，第 '+(slice+1)+' 层，'+p.label.textContent)
      draw(p,grey,bits,k)
    })
    const text = threshold===ref && mode===2 ? '两图阈值相同，无差异。' : legend[mode]
    find('.bet-caption').textContent=text+' 体积按三维掩膜计算。'
    find('.bet-hint').textContent=hints[site]
  }
  function step(change) {
    state.slice=Math.max(0,Math.min(2,state.slice+change))
    render()
  }
  action('prev').onclick=()=>step(-1)
  action('next').onclick=()=>step(1)
  action('reset').onclick=()=>{Object.assign(state,initial);render()}
  lab.addEventListener('keydown',e=>{
    if(e.altKey||e.metaKey||e.ctrlKey||!['ArrowLeft','ArrowRight'].includes(e.key))return
    e.preventDefault()
    step(e.key==='ArrowLeft'?-1:1)
  })
  const toggle=action('screen')
  if(!screen.showModal)toggle.hidden=true
  toggle.onclick=()=>{
    if(screen.open){screen.close();return}
    screen.append(lab)
    toggle.textContent='退出投屏'
    screen.showModal()
    toggle.focus()
  }
  screen.addEventListener('close',()=>{
    host.append(lab)
    toggle.textContent='放大投屏'
    toggle.focus({preventScroll:true})
    host.scrollIntoView({block:'nearest'})
  })
  host.replaceChildren(lab)
  render()
})()
