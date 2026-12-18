(() => {
  const $ = id => document.getElementById(id)
  const {parseLink,platformFor,sizeLabel,timeLabel}=RemHelp
  const icons={
    generic:'<path d="m10 13 4-4m-5 7-1.4 1.4a3.5 3.5 0 0 1-5-5l4-4a3.5 3.5 0 0 1 5 0m1 7a3.5 3.5 0 0 0 5 0l4-4a3.5 3.5 0 0 0-5-5L15 9" fill="none" stroke="currentColor" stroke-width="1.7" stroke-linecap="round"/>',
    youtube:'<rect x="2" y="5" width="20" height="14" rx="4.5" fill="#ff536d"/><path d="m10 8.5 6 3.5-6 3.5z" fill="white"/>',
    bilibili:'<path d="m7.8 3 3.1 3.5h2.2L16.2 3M7 12l3-.8m4 0 3 .8" fill="none" stroke="#76dcff" stroke-width="1.8" stroke-linecap="round"/><rect x="2.8" y="6.5" width="18.4" height="13.6" rx="4" fill="none" stroke="#76dcff" stroke-width="1.8"/>',
    douyin:'<path d="M11.4 15.8V4h2.8c.6 2.4 2 3.7 4.8 4v3a7 7 0 0 1-4.7-1.4v6.1a5.2 5.2 0 1 1-5.2-5.2h1v3h-1a2.2 2.2 0 1 0 2.3 2.3Z" fill="#62ebec" transform="translate(-.8 .6)"/><path d="M11.4 15.8V4h2.8c.6 2.4 2 3.7 4.8 4v3a7 7 0 0 1-4.7-1.4v6.1a5.2 5.2 0 1 1-5.2-5.2h1v3h-1a2.2 2.2 0 1 0 2.3 2.3Z" fill="#ffa2ba" transform="translate(.8 -.45)"/><path d="M11.4 15.8V4h2.8c.6 2.4 2 3.7 4.8 4v3a7 7 0 0 1-4.7-1.4v6.1a5.2 5.2 0 1 1-5.2-5.2h1v3h-1a2.2 2.2 0 1 0 2.3 2.3Z" fill="white"/>',
    x:'<path d="M17.3 3h3.1l-6.8 7.8 8 10.2h-6.3l-4.9-6.2-5.5 6.2H1.8l7.2-8.2L1.4 3H7.9l4.4 5.7L17.3 3Zm-1.1 16.2h1.7L6.9 4.7H5.1l11.1 14.5Z" fill="#f7fbff"/>',
    instagram:'<rect x="3.2" y="3.2" width="17.6" height="17.6" rx="5" fill="none" stroke="#f6a7de" stroke-width="1.8"/><circle cx="12" cy="12" r="3.7" fill="none" stroke="#f6a7de" stroke-width="1.8"/><circle cx="17.2" cy="6.9" r="1.1" fill="#f8c59e"/>',
    vimeo:'<path d="M21.4 7.6c-.1 2-1.5 4.8-4.2 8.3-2.7 3.6-5 5.4-6.9 5.4-1.2 0-2.2-1.1-3-3.3L5.6 12c-.5-2-1-3-1.7-3L2.3 10 1 8.4l3-2.7C5.2 4.5 6.3 3.8 7.3 4c1.2.1 1.9 1.1 2.3 3l1.1 5.7c.4 1.7.8 2.6 1.4 2.6.4 0 1-.6 1.8-1.8.8-1.3 1.3-2.2 1.4-2.8.1-1-.3-1.5-1.3-1.5-.5 0-.9.1-1.5.4 1-3.5 3-5.2 5.8-5.1 2.1.1 3.2 1.1 3.1 3.1Z" fill="#63d3ff"/>',
    facebook:'<circle cx="12" cy="12" r="10" fill="#3e8aff"/><path d="M13.6 21v-8h2.5l.5-2.9h-3V8.4c0-.9.4-1.4 1.4-1.4h1.7V4.5a15 15 0 0 0-2.4-.2c-2.7 0-4.2 1.6-4.2 4v1.8H7.5V13h2.6v8Z" fill="white"/>',
    twitch:'<path d="M4 3h17v11l-4.2 4.2h-3l-3 2.8v-2.8H7V8H4V3Zm4 2v11h3.2v2.1l2.1-2.1h3.2l2.6-2.6V5H8Z" fill="#c2a7ff"/><path d="M12 8v4m4-4v4" stroke="#c2a7ff" stroke-width="1.5"/>',
    reddit:'<circle cx="12" cy="12" r="10" fill="#ff683f"/><path d="M6.2 10.2a2 2 0 1 0-1.1 3.5c.6 2.6 3.5 4.2 6.9 4.2s6.3-1.6 6.9-4.2a2 2 0 1 0-1.1-3.5c-1.4-.8-3.2-1.2-5.2-1.3l.7-3 3.1.7a1.5 1.5 0 1 0 .2-.9L13 5l-1 3.9c-2.1.1-4 .5-5.8 1.3Z" fill="white"/><circle cx="9" cy="13" r="1" fill="#ff683f"/><circle cx="15" cy="13" r="1" fill="#ff683f"/><path d="M9.4 15.1c1.5 1.1 3.7 1.1 5.2 0" fill="none" stroke="#ff683f" stroke-width="1" stroke-linecap="round"/>',
    xiaohongshu:'<rect x="2" y="3" width="20" height="18" rx="5" fill="#ff5e76"/><path d="M6.2 9h3.5M8 7v7L6 16m5-7h2m2 0h3m-2-2v7m-4-3v4m3-1h4" fill="none" stroke="white" stroke-width="1.2" stroke-linecap="round"/>',
    youku:'<circle cx="12" cy="12" r="9" fill="none" stroke="#62bbff" stroke-width="2"/><path d="m10 7.7 6 4.3-6 4.3z" fill="#fc85d7"/>',
    soundcloud:'<path d="M2 13v3m2-4v5m2-6v6m2-7v7m2-8v8m2-8a4.7 4.7 0 0 1 8 3 2.5 2.5 0 0 1 0 5h-8V9" fill="none" stroke="#ffab79" stroke-width="1.5" stroke-linecap="round" stroke-linejoin="round"/>'
  }
  icons.tiktok=icons.douyin
  const arrow='<svg viewBox="0 0 20 20" aria-hidden="true" fill="none"><path d="m5 7.5 5 5 5-5"/></svg>'
  const states={url:'', provider:'generic', media:null, probe:0, timer:0, displayedStatus:0, kind:'video', options:{height:'best',container:'original',audio_format:'original',bitrate:'320',format_id:'',part:'',subtitle_language:'all',font_size:36,opacity:85,danmaku_duration:8,browser_fallback:false},settings:null,jobs:new Map(),busy:false}
  function node(tag, cls, body) {
    const $n=document.createElement(tag)
    if(cls) $n.className=cls
    if(body!==undefined) $n.textContent=String(body)
    return $n
  }
  function call(name,...args) {
    const api=window.pywebview?.api
    if(!api || typeof api[name]!=='function') return Promise.resolve({error:'此功能需要在 Rem Downloader 桌面窗口中使用。'})
    return Promise.resolve().then(()=>api[name](...args)).catch(()=>({error:'本地服务暂时没有响应。'}))
  }
  function status(message='', state='', marker=states.probe) {
    if(marker!==states.probe) return
    const n=$('link-status')
    n.className='status'+(state?' '+state:'')
    n.textContent=message
    n.hidden=!message
  }
  function animate(n, name) {
    n.classList.remove(name)
    void n.offsetWidth
    n.classList.add(name)
  }
  const platform=$('platform')
  const reduce=()=>window.matchMedia('(prefers-reduced-motion: reduce)').matches
  let providerMark
  function showProvider(id,label) {
    const key=icons[id]?id:'generic'
    platform.title=label
    platform.setAttribute('aria-label',label)
    if(providerMark&&platform.dataset.provider===key)return
    const prev=providerMark
    const next=node('span','platform-mark')
    next.innerHTML='<svg viewBox="0 0 24 24" aria-hidden="true">'+icons[key]+'</svg>'
    providerMark=next
    platform.dataset.provider=key
    platform.append(next)
    for(const old of [...platform.children])if(old!==prev&&old!==next)old.remove()
    if(!prev||reduce()){prev?.remove();return}
    prev.getAnimations().forEach(a=>a.cancel())
    prev.animate([{opacity:1,transform:'scale(1)'},{opacity:0,transform:'scale(.86)'}],{duration:180,easing:'ease-out'}).finished.then(()=>{if(prev!==providerMark)prev.remove()}).catch(()=>{})
    next.animate([{opacity:0,transform:'scale(.87)'},{opacity:1,transform:'scale(1)'}],{duration:216,easing:'cubic-bezier(.22,.72,.28,1)'})
  }
  showProvider('generic','视频链接')
  const motionByPlate=new WeakMap()
  function stopMotion(plate){
    for(const a of motionByPlate.get(plate)||[])a.cancel()
    motionByPlate.delete(plate)
  }
  function moveContents(plate,frames,options,base=document.timeline.currentTime,select=null){
    stopMotion(plate)
    if(reduce())return
    const nodes=select?[...plate.querySelectorAll(select)]:[...plate.children]
    const motions=nodes.filter(n=>!n.hidden).map(n=>{
      const a=n.animate(frames,options)
      if(base!==null)a.startTime=base
      return a
    })
    motionByPlate.set(plate,motions)
  }
  function showPage(view) {
    const target=$(view)
    if(!target||!target.hidden) return
    document.querySelectorAll('[data-view]').forEach(n=>n.hidden=n!==target)
    document.querySelectorAll('[data-page]').forEach(n=>{
      const active=n.dataset.page===view
      n.classList.toggle('selected',active)
      if(active)n.setAttribute('aria-current','page')
      else n.removeAttribute('aria-current')
    })
    updateNav()
    window.scrollTo({top:0,behavior:'instant'})
    const x=view==='settings'?11:-11
    moveContents(target,[{opacity:.28,transform:'translateX('+x+'px) translateY(4px)'},{opacity:1,transform:'none'}],{duration:245,easing:'cubic-bezier(.22,.72,.28,1)'},document.timeline.currentTime,':scope > .glass > *, :scope > .hero, :scope > .page-head')
    if(view==='settings') loadSettings()
  }
  const nav=$('nav')
  function updateNav(){
    const b=nav.querySelector('.nav-item.selected')
    if(b){
      nav.style.setProperty('--nav-x',b.offsetLeft+'px')
      nav.style.setProperty('--nav-width',b.offsetWidth+'px')
      nav.classList.add('measured')
    }
  }
  new ResizeObserver(updateNav).observe(nav)
  document.fonts.ready.then(updateNav)
  updateNav()
  document.querySelectorAll('[data-page]').forEach(n=>n.addEventListener('click',()=>showPage(n.dataset.page)))
  let openChoice
  function closeChoice(restore=false) {
    if(!openChoice) return
    const {root,head,pop,body}=openChoice
    openChoice=null
    root.classList.remove('open')
    head.setAttribute('aria-expanded','false')
    if(restore)head.focus({preventScroll:true})
    if(reduce()){pop.getAnimations().forEach(a=>a.cancel());pop.classList.remove('closing');pop.hidden=true;return}
    body.getAnimations().forEach(a=>a.cancel())
    pop.classList.add('closing')
    const a=body.animate([{opacity:1,transform:'scale(1)'},{opacity:0,transform:'scale(.94,.87) translateY(-3px)'}],{duration:140,easing:'cubic-bezier(.4,0,.7,.2)'})
    a.finished.then(()=>{pop.hidden=true;pop.classList.remove('closing')}).catch(()=>{})
  }
  document.addEventListener('pointerdown',e=>{if(openChoice&&!openChoice.root.contains(e.target))closeChoice()})
  document.addEventListener('focusin',e=>{if(openChoice&&!openChoice.root.contains(e.target))closeChoice()})
  function choice(id,label,values,value,change) {
    const root=node('div','choice'),head=node('button'),pop=node('div','choice-pop'),body=node('div','choice-pop-body')
    head.type='button'
    head.id=id
    head.setAttribute('aria-label',label)
    head.setAttribute('aria-haspopup','listbox')
    head.setAttribute('aria-expanded','false')
    head.setAttribute('aria-controls',id+'-options')
    const current=node('span')
    head.append(current)
    head.insertAdjacentHTML('beforeend',arrow)
    pop.id=id+'-options'
    pop.role='listbox'
    pop.setAttribute('aria-label',label)
    pop.hidden=true
    let selected=Math.max(0,values.findIndex(v=>String(v[0])===String(value)))
    const items=values.map(([val,title],i)=>{
      const b=node('button','',title)
      b.type='button'
      b.role='option'
      b.tabIndex=-1
      b.addEventListener('click',()=>{
        selected=i
        refresh()
        closeChoice(true)
        change(val)
      })
      body.append(b)
      return b
    })
    function refresh() {
      current.textContent=values[selected]?.[1] || '—'
      head.setAttribute('aria-label',label+'：'+current.textContent)
      items.forEach((b,i)=>b.setAttribute('aria-selected',String(i===selected)))
    }
    function show() {
      closeChoice()
      body.getAnimations().forEach(a=>a.cancel())
      pop.classList.remove('closing')
      pop.hidden=false
      root.classList.add('open')
      head.setAttribute('aria-expanded','true')
      openChoice={root,head,pop,body}
      const box=head.getBoundingClientRect()
      pop.classList.toggle('up',window.innerHeight-box.bottom < Math.min(245,38*values.length) && box.top>window.innerHeight-box.bottom)
      items[selected]?.focus({preventScroll:true})
      const item=items[selected]
      if(item&&item.offsetTop+item.offsetHeight>body.clientHeight)body.scrollTop=Math.max(0,item.offsetTop-8)
      if(!reduce())body.animate([{opacity:0,transform:'scale(.91,.76) translateY(-4px)'},{opacity:1,transform:'scale(1.02,1.035)',offset:.69},{opacity:1,transform:'scale(1)'}],{duration:260,easing:'cubic-bezier(.22,.72,.28,1)'})
    }
    head.addEventListener('click',()=>openChoice?.root===root?closeChoice(true):show())
    head.addEventListener('keydown',e=>{if(['ArrowDown','ArrowUp'].includes(e.key)){e.preventDefault();show()}})
    pop.addEventListener('keydown',e=>{
      if(e.key==='Escape'){e.preventDefault();closeChoice(true);return}
      const i=items.indexOf(document.activeElement)
      let j
      if(e.key==='ArrowDown') j=(i+1)%items.length
      if(e.key==='ArrowUp') j=(i-1+items.length)%items.length
      if(e.key==='Home') j=0
      if(e.key==='End') j=items.length-1
      if(j!==undefined){e.preventDefault();const item=items[j];item?.focus({preventScroll:true});if(item){if(item.offsetTop<body.scrollTop)body.scrollTop=item.offsetTop;else if(item.offsetTop+item.offsetHeight>body.scrollTop+body.clientHeight)body.scrollTop=item.offsetTop+item.offsetHeight-body.clientHeight}}
    })
    refresh()
    pop.append(body)
    root.append(head,pop)
    return root
  }
  function fld(label,id,control) {
    const f=node('div','field'),l=node('label','',label)
    l.htmlFor=id
    f.append(l,control)
    $('fields').append(f)
  }
  const mediaKinds=[['video','视频'],['audio','音频'],['format','格式 ID'],['subtitles','字幕'],['danmaku','弹幕 ASS']]
  function renderOptions() {
    closeChoice()
    const bar=$('types'), fields=$('fields')
    fields.replaceChildren()
    const bId=states.provider==='bilibili'
    const formats=states.media?.formats||[]
    const available={video:!formats.length||formats.some(f=>f.vcodec!=='none'),audio:!formats.length||formats.some(f=>f.acodec!=='none'),subtitles:Boolean(states.media?.subtitle_languages?.length),format:Boolean(formats.length),danmaku:bId}
    if(!available[states.kind])states.kind=mediaKinds.find(([id])=>available[id])?.[0]||'video'
    if(!bar.children.length)for(const [id,label] of mediaKinds) {
      const button=node('button','type-row')
      button.type='button'
      button.dataset.kind=id
      button.append(node('span','type-mark'),node('span','type-title',label))
      button.addEventListener('click',()=>{if(states.kind!==id){states.kind=id;renderOptions();updateSize()}})
      bar.append(button)
    }
    for(const button of bar.children){
      const id=button.dataset.kind
      const selected=id===states.kind
      button.hidden=!available[id]
      button.classList.toggle('active',selected)
      button.setAttribute('aria-pressed',String(selected))
    }
    const s=states.options
    function pick(key,label,pairs,rebuild=false){
      const val=s[key]
      if(!pairs.some(x=>String(x[0])===String(val)))s[key]=pairs[0][0]
      fld(label,'option-'+key,choice('option-'+key,label,pairs,s[key],v=>{
        s[key]=v
        if(rebuild){renderOptions();$('option-'+key)?.focus()}
        updateSize()
      }))
    }
    function input(key,label,placeholder='',type='text', min,max) {
      const n=node('input')
      n.id='option-'+key
      n.type=type
      n.value=s[key]
      n.placeholder=placeholder
      if(min!==undefined)n.min=String(min)
      if(max!==undefined)n.max=String(max)
      n.addEventListener('input',()=>{s[key]=n.value;updateSize()})
      fld(label,n.id,n)
    }
    if(states.kind==='video') {
      const heights=Array.from(new Set((states.media?.heights||[]).map(Number).filter(x=>x>0))).sort((a,b)=>b-a)
      pick('height','清晰度',[['best','最高可用'],...heights.map(h=>[h,h+'p'])])
      pick('container','封装格式',[['original','自动'],['mp4','MP4'],['mkv','MKV'],['webm','WebM']])
      if(states.provider==='douyin') {
        const b=node('input','switch')
        b.type='checkbox'
        b.id='option-browser'
        b.checked=s.browser_fallback
        b.addEventListener('change',()=>s.browser_fallback=b.checked)
        fld('浏览器备用',b.id,b)
      }
    } else if(states.kind==='audio') {
      pick('audio_format','音频格式',[['original','原始音频'],['m4a','M4A / AAC'],['mp3','MP3']],true)
      if(s.audio_format!=='original')pick('bitrate','转码码率',[['128','128 kbps'],['192','192 kbps'],['256','256 kbps'],['320','320 kbps']])
    } else if(states.kind==='format') {
      input('format_id','格式 ID')
    } else if(states.kind==='danmaku') {
      const parts=states.media?.parts || []
      if(parts.length)pick('part','分 P',parts.map((p,i)=>[p.id,p.label||'P'+(i+1)]))
      else input('part','分 P','自动','number',1,10000)
      input('font_size','字号','36','number',12,100)
      input('opacity','不透明度 %','85','number',1,100)
      input('danmaku_duration','滚动秒数','8','number',1,30)
    } else {
      const langs=[...new Set(states.media?.subtitle_languages||[])]
      pick('subtitle_language','字幕语言',[['all','全部可用语言'],...langs.map(lang=>[lang,languageLabel(lang)])])
    }
    $('parameters').hidden=!fields.children.length
  }
  const langNames=new Intl.DisplayNames(['zh-CN'],{type:'language',fallback:'none'})
  function languageLabel(code){
    const automatic=code.endsWith('-orig')
    const base=automatic?code.slice(0,-5):code
    let name
    try{name=langNames.of(base)}catch{}
    if(automatic)return name?name+' · 原始 ('+code+')':code
    return name&&name!==code?name+' ('+code+')':code
  }
  let thumbLoad=0
  let probeRun=0
  function showMedia(data) {
    const img=$('thumbnail')
    const stamp=++thumbLoad
    img.hidden=true
    img.removeAttribute('src')
    const safeThumb=url=>typeof url==='string'&&(/^https:\/\//i.test(url)||/^data:image\/(?:jpeg|png|webp|gif|avif);base64,[a-z0-9+/=]+$/i.test(url))
    const thumbs=[...new Set([data.thumbnail,data.thumbnail_source].filter(safeThumb))]
    function tryThumb(i){
      const thumbnail=thumbs[i]
      if(!thumbnail||stamp!==thumbLoad||states.media!==data)return
      const candidate=new Image()
      candidate.referrerPolicy='no-referrer'
      candidate.onload=()=>{if(stamp===thumbLoad&&states.media===data){img.src=thumbnail;img.hidden=false;if(!reduce())img.animate([{opacity:0},{opacity:1}],{duration:180,easing:'ease-out'})}}
      candidate.onerror=()=>tryThumb(i+1)
      candidate.src=thumbnail
    }
    tryThumb(0)
    const provided=data.label||platformFor(states.url).label
    $('provider').textContent=provided
    $('media-title').textContent=data.title||'—'
    $('media-title').title=data.title||''
    $('author').textContent=data.author||'—'
    $('author').title=data.author||''
    $('duration').textContent=timeLabel(data.duration)
    updateSize()
    renderSources(data.formats)
    revealLink(true)
  }
  function updateSize() {
    const d=states.media
    if(!d)return
    const formats=d.formats||[]
    const s=states.options
    const fromSet=rows=>{
      if(!rows.length||rows.some(f=>!Number(f.filesize))) return '未知'
      return sizeLabel(rows.reduce((n,f)=>n+Number(f.filesize),0),rows.length>1||rows.some(f=>f.filesize_approx))
    }
    let result
    if(states.kind==='video'&&s.height==='best'&&s.container==='original')result=sizeLabel(d.filesize,d.filesize_approx)
    if(states.kind==='video'&&(s.height!=='best'||s.container!=='original')){
      let candidate=formats.filter(f=>f.vcodec!=='none'&&f.height&&(s.height==='best'||Number(f.height)===Number(s.height)))
      if(s.container==='webm')candidate=candidate.filter(f=>f.ext==='webm')
      const video=candidate.at(-1)
      if(video){
        const audio=video.acodec==='none'?formats.filter(f=>f.vcodec==='none'&&f.acodec!=='none'&&(s.container!=='webm'||f.ext==='webm')).at(-1):null
        result=fromSet(audio?[video,audio]:video.acodec==='none'?[]:[video])
      }
    }
    if(states.kind==='format'){
      const ids=String(s.format_id).split('+')
      result=fromSet(ids.map(id=>formats.find(f=>String(f.id)===id.trim())).filter(Boolean).slice(0,ids.length))
      if(ids.some(id=>!formats.some(f=>String(f.id)===id.trim())))result='未知'
    }
    if(states.kind==='audio'){
      const raw=formats.filter(f=>f.vcodec==='none'&&f.acodec!=='none').at(-1)
      result=s.audio_format==='original'?fromSet(raw?[raw]:[]):sizeLabel(Number(d.duration)*Number(s.bitrate)*1000/8,true)
    }
    if(states.kind==='subtitles'||states.kind==='danmaku')result='—'
    $('filesize').textContent=result||'未知'
  }
  function revealLink(withMedia){
    const panels=withMedia?[$('media'),$('options')]:[$('options')]
    for(const panel of panels){
      stopMotion(panel)
      panel.hidden=false
    }
    if(!reduce()){
      const base=document.timeline.currentTime
      panels.forEach((panel,i)=>{
        moveContents(panel,[{opacity:0,transform:'translateY(6px) scale(.967,.94)'},{opacity:1,transform:'translateY(-1px) scale(1.005,1.012)',offset:.57},{opacity:1,transform:'none'}],{duration:330,delay:i*38,easing:'cubic-bezier(.22,.72,.28,1)',fill:'backwards'},base)
      })
    }
  }
  async function probe(url,marker) {
    const run=++probeRun
    status('正在读取素材…','loading',marker)
    const data=await call('probe',url)
    if(marker!==states.probe||run!==probeRun)return
    if(!data||data.error) {
      $('media').hidden=true
      renderOptions()
      revealLink(false)
      status(data?.error||'未能读取素材。','error',marker)
      return
    }
    states.media=data
    if(data.platform&&data.platform!=='other'&&data.platform!=='generic')states.provider=data.platform
    if(data.part!==undefined&&data.part!==null)states.options.part=data.part
    showProvider(states.provider,data.label||platformFor(url).label)
    renderOptions()
    showMedia(data)
    status('','',marker)
  }
  const input=$('url')
  function changed() {
    clearTimeout(states.timer)
    const url=parseLink(input.value)
    if(url&&url===states.url){
      const marker=states.probe
      if(!states.media&&states.busy!==marker)states.timer=setTimeout(()=>probe(url,marker),260)
      return
    }
    const marker=++states.probe
    for(const panel of [$('media'),$('options')])stopMotion(panel)
    syncJobs()
    if(!$('home').hidden&&window.scrollY>0)window.scrollTo({top:0,behavior:'instant'})
    const p=platformFor(url)
    states.url=url
    states.provider=p.id
    states.media=null
    states.options.part=''
    states.options.subtitle_language='all'
    states.options.height='best'
    states.options.format_id=''
    states.kind='video'
    thumbLoad++
    $('media').hidden=true
    $('options').hidden=true
    renderSources([])
    showProvider(p.id,p.label)
    if(!url) { status(input.value.trim()?'请粘贴有效的 HTTP 或 HTTPS 视频链接。':'',input.value.trim()?'error':'');return }
    renderOptions()
    status('正在识别链接…','loading')
    states.timer=setTimeout(()=>probe(url,marker),300)
  }
  input.addEventListener('input',changed)
  input.addEventListener('paste',e=>{
    const text=e.clipboardData?.getData('text')
    const url=parseLink(text||'')
    if(url){e.preventDefault();input.value=url;changed()}
  })
  function renderSources(input){
    const rows=Array.isArray(input)?input:[]
    const list=$('format-list'),frag=document.createDocumentFragment()
    for(const f of [...rows].reverse()){
      const b=node('button')
      b.type='button'
      b.append(node('code','',f.id),node('span','',[f.ext?.toUpperCase(),f.height?f.height+'p':f.vcodec==='none'?'纯音频':'',f.note].filter(Boolean).join(' · ')),node('span','',sizeLabel(f.filesize,f.filesize_approx)))
      b.addEventListener('click',()=>{
        states.kind='format'
        states.options.format_id=String(f.id)
        renderOptions()
        updateSize()
        const field=$('option-format_id')
        field?.focus({preventScroll:true})
        field?.scrollIntoView({block:'center',behavior:reduce()?'instant':'smooth'})
      })
      frag.append(b)
    }
    list.replaceChildren(frag)
    $('format-count').textContent=rows.length+' 项'
    $('sources').hidden=!rows.length
  }
  $('link-form').addEventListener('submit',async e=>{
    e.preventDefault()
    const url=states.url
    const marker=states.probe
    if(states.busy===marker)return
    animate($('download'),'bounce')
    if(!url){status('请先粘贴视频链接。','error');input.focus();return}
    if(states.kind==='format'&&!states.options.format_id.trim()){status('请从源格式选择或填写格式 ID。','error');$('option-format_id')?.focus();return}
    const title=states.media?.title||url
    states.busy=marker
    const data=await call('start_download',url,{kind:states.kind,...states.options})
    if(states.busy===marker)states.busy=false
    if(!data?.id){status(data?.error||'无法开始下载。','error',marker);return}
    addJob(data.id,title,marker)
  })
  const jobLabels={running:'准备下载…',done:'已保存',error:'下载失败',cancelled:'已取消'}
  function syncJobs(){
    const matches=[...states.jobs.values()].filter(job=>job.marker===states.probe).reverse()
    $('jobs').replaceChildren(...matches.map(job=>job.wrap))
    $('queue').hidden=!matches.length
  }
  function addJob(id,title,marker){
    const wrap=node('article','job')
    const titleN=node('strong','job-title',title)
    titleN.title=title
    const action=node('button','button quiet small','取消')
    action.type='button'
    const message=node('div','job-message','准备下载…')
    message.setAttribute('role','status')
    const meter=node('progress','job-meter')
    meter.max=100
    meter.setAttribute('aria-label','下载进度')
    const diagnosis=node('code','job-diagnostic')
    diagnosis.hidden=true
    wrap.append(titleN,action,message,meter,diagnosis)
    const job={wrap,action,message,meter,diagnosis,marker}
    states.jobs.set(id,job)
    if(marker===states.probe)syncJobs()
    action.addEventListener('click',async()=>{
      if(wrap.dataset.status==='done'){await call('open_directory');return}
      if(wrap.dataset.status==='running'||!wrap.dataset.status){action.disabled=true; await call('cancel',id);return}
      states.jobs.delete(id)
      wrap.remove()
      syncJobs()
    })
    poll(id)
  }
  async function poll(id){
    const job=states.jobs.get(id)
    if(!job)return
    const data=await call('job',id)
    const s=data?.status||'error'
    job.wrap.dataset.status=s
    if(s==='running'&&Number(data.progress)>0)job.meter.value=Math.min(100,Number(data.progress))
    if(s==='done')job.meter.value=100
    if(!['running','done'].includes(s))job.meter.hidden=true
    const tail=[data?.speed,data?.eta&&data.eta!=='未知'?'剩余 '+data.eta:''].filter(Boolean)
    const words=[data?.error||data?.message||jobLabels[s],...tail].filter(Boolean).join(' · ')
    if(job.message.textContent!==words)job.message.textContent=words
    if(data?.path)job.message.title=data.path
    const diagnosis=typeof data?.diagnostic==='string'?data.diagnostic:''
    if(job.diagnosis.textContent!==diagnosis)job.diagnosis.textContent=diagnosis
    job.diagnosis.hidden=!diagnosis
    if(s==='running'){setTimeout(()=>poll(id),550);return}
    job.action.disabled=false
    job.action.textContent=s==='done'?'打开目录':'关闭'
  }
  let backend='installed',feedbackTimer
  let backdropChosen=false
  let backdropOn=false
  let backdropRun=0
  function configureBackdrop(on, switched=false){
    if(backdropChosen&&(!switched||backdropOn===on))return
    backdropChosen=true
    backdropOn=on
    const run=++backdropRun
    if(!on){delete document.documentElement.dataset.mist;return}
    const styles=['glacier','paper','pearl']
    call('next_background_variant',styles.length).then(value=>{
      if(run!==backdropRun)return
      const variant=Number(value?.variant??value)
      const valid=Number.isInteger(variant)&&variant>=0&&variant<styles.length
      document.documentElement.dataset.mist=styles[valid?variant:Math.floor(Math.random()*styles.length)]
    })
  }
  const paths=['output','ffmpeg']
  let cookieRead=0
  function renderCookies(list){
    const rows=(Array.isArray(list)?list:[]).filter(r=>r.has_cookie===true)
    const box=$('cookie-rows')
    box.replaceChildren()
    for(const entry of rows){
      const row=node('div','cookie-row')
      row.dataset.platform=entry.platform
      const p=node('span','provider-badge')
      p.innerHTML='<svg viewBox="0 0 24 24" aria-hidden="true">'+(icons[entry.platform]||icons.generic)+'</svg>'
      p.dataset.provider=entry.platform
      const badge=node('span','cookie-badge configured','已配置')
      badge.title=entry.validation==='session'?'已在线确认登录':entry.validation==='login_marker'?'已检测到站点登录标记，未做在线验证':'已通过本地文件检测，未做在线验证'
      row.append(p,node('span','cookie-title',entry.label||entry.platform),badge)
      box.append(row)
    }
    if(!rows.length)box.append(node('span','cookie-empty',list?.error?'暂时无法读取 Cookie 状态':'暂无已配置 Cookie'))
  }
  async function loadCookies(){
    const rev=++cookieRead
    const list=await call('cookie_status')
    if(rev===cookieRead)renderCookies(list)
  }
  const cookieDialog=$('cookie-dialog')
  let cookiePlatform='',cookieBusy=false
  function cookieFeedback(message='',isError=false){
    const target=$('cookie-feedback')
    target.hidden=!message
    target.textContent=message
    target.classList.toggle('error',isError)
  }
  $('add-cookie').addEventListener('click',async()=>{
    if(cookieBusy||cookieDialog.open)return
    animate($('add-cookie'),'bounce')
    cookieFeedback()
    const list=$('cookie-pick-list'), next=$('cookie-pick-file')
    cookiePlatform=''
    next.disabled=true
    list.replaceChildren(node('p','cookie-empty','正在读取平台…'))
    cookieDialog.showModal()
    const choices=await call('cookie_platforms')
    if(!cookieDialog.open)return
    list.replaceChildren()
    if(!Array.isArray(choices)){list.append(node('p','cookie-empty',choices?.error||'无法读取平台'));return}
    for(const {platform,label} of choices) {
      const b=node('button','cookie-choice',label)
      b.type='button'
      b.dataset.id=platform
      b.setAttribute('aria-pressed','false')
      b.addEventListener('click',()=>{
        cookiePlatform=platform
        for(const item of list.querySelectorAll('button'))item.setAttribute('aria-pressed',String(item===b))
        next.disabled=false
      })
      list.append(b)
    }
  })
  $('close-cookie').addEventListener('click',()=>cookieDialog.close())
  $('cookie-pick-file').addEventListener('click',async()=>{
    if(!cookiePlatform||cookieBusy)return
    cookieBusy=true
    cookieDialog.close()
    $('add-cookie').disabled=true
    const result=await call('pick_cookie',cookiePlatform)
    cookieBusy=false
    $('add-cookie').disabled=false
    if(result?.cancelled)return
    if(result?.error){cookieFeedback(result.error,true);return}
    if(!result?.ok){cookieFeedback('导入未完成',true);return}
    if(Array.isArray(result.status)){cookieRead++;renderCookies(result.status)}
    else await loadCookies()
    cookieFeedback('Cookie 已导入')
  })
  const toolNames=[['yt_dlp','yt-dlp'],['ffmpeg','FFmpeg'],['ffprobe','FFprobe'],['node','Node.js'],['playwright','Playwright'],['browser','浏览器'],['python','Python']]
  let toolRun=0
  function renderTools(data){
    const rows=$('tool-list')
    rows.replaceChildren()
    for(const [id,label] of toolNames){
      const d=data?.[id]
      const row=node('div','tool-row')
      row.dataset.tool=id
      const badge=node('span','tool-status',d?.found===true?'可用':d?.found===false?'未找到':data?.error?'无法检测':'检测中')
      if(typeof d?.found==='boolean'||data?.error)badge.dataset.ok=String(d?.found===true)
      row.append(node('strong','',label),badge)
      if(d?.found&&d.version)row.append(node('small','tool-version',d.version))
      rows.append(row)
    }
  }
  async function loadTools(){
    const run=++toolRun
    const refresh=$('refresh-tools')
    refresh.disabled=true
    renderTools()
    const data=await call('detect_tools')
    if(run!==toolRun)return
    renderTools(data)
    refresh.disabled=false
  }
  $('refresh-tools').addEventListener('click',loadTools)
  renderTools()
  function feedback(msg,err=false){
    const n=$('save-status')
    clearTimeout(feedbackTimer)
    n.hidden=!msg
    n.textContent=msg
    n.classList.toggle('error',err)
    feedbackTimer=setTimeout(()=>n.hidden=true,3600)
  }
  let settingsPending={},settingsTimer=0,writingSettings=null,settingsRev=0,settingsLoad=null
  let wallpaperSource='',wallpaperRevision=0,wallpaperBusy=false
  function backendPicker(){
    $('backend-picker').replaceChildren(choice('settings-backend','yt-dlp 来源',[['installed','当前安装版本'],['source','本地源码']],backend,v=>{
      backend=v
      updateSettings({backend:v})
    }))
    $('settings-backend').disabled=!states.settings
  }
  backendPicker()
  function setBrightness(value){
    const n=String(Math.round(Math.min(100,Math.max(0,Number(value)||0))))
    $('setting-brightness').value=n
    $('brightness-value').value=n+'%'
    $('wallpaper').style.setProperty('--wallpaper-brightness',String(Number(n)/100))
  }
  function appearance(s,switched=false){
    const night=s.theme==='dark'
    document.documentElement.dataset.theme=night?'dark':'light'
    $('setting-theme').checked=night
    const enabled=s.wallpaper_enabled==='on'
    $('setting-wallpaper').checked=enabled
    const visible=enabled&&Boolean(wallpaperSource)
    $('wallpaper').hidden=!visible
    document.body.classList.toggle('wallpaper-on',visible)
    $('setting-wallpaper').disabled=!wallpaperSource||wallpaperBusy
    $('setting-brightness').disabled=!visible
    $('clear-wallpaper').disabled=!wallpaperSource||wallpaperBusy
    setBrightness(s.wallpaper_brightness??100)
    configureBackdrop(s.random_background==='on',switched)
  }
  function setWallpaper(source,switched=false){
    const image=$('wallpaper')
    wallpaperSource=typeof source==='string'&&/^data:image\/(?:jpeg|png|webp|gif|avif|bmp);base64,[a-z0-9+/=]+$/i.test(source)?source:''
    if(wallpaperSource)image.src=wallpaperSource
    else image.removeAttribute('src')
    appearance(states.settings||{},switched)
  }
  async function loadWallpaper(){
    const rev=wallpaperRevision
    const data=await call('wallpaper')
    if(rev!==wallpaperRevision)return
    if(data?.configured===false||!data?.data_url)setWallpaper('')
    else setWallpaper(data.data_url)
  }
  function configure(s,switched=false){
    if(!s||s.error)return
    states.settings=s
    backend=s.backend==='source'?'source':'installed'
    for(const key of paths)$('setting-'+key).value=s[key]||''
    $('setting-command').checked=s.command==='on'||s.command===true
    $('setting-variation').checked=s.random_background==='on'
    appearance(s,switched)
    backendPicker()
    for(const id of ['setting-output','setting-ffmpeg','open-output','setting-theme','setting-variation','setting-command'])$(id).disabled=false
    for(const n of document.querySelectorAll('[data-pick]'))n.disabled=false
    if(!wallpaperBusy)$('choose-wallpaper').disabled=false
  }
  function primeSettings(){
    if(states.settings)return Promise.resolve(states.settings)
    if(settingsLoad)return settingsLoad
    const rev=settingsRev
    settingsLoad=call('settings').then(data=>{
      if(!data?.error&&settingsRev===rev)configure(data)
      if(data?.error)feedback(data.error,true)
      return data
    }).finally(()=>settingsLoad=null)
    return settingsLoad
  }
  async function loadSettings(){
    await primeSettings()
    loadCookies()
    loadTools()
  }
  function updateSettings(set,live=true){
    settingsRev++
    states.settings={...(states.settings||{}),...set}
    if(live)appearance(states.settings,true)
    Object.assign(settingsPending,set)
    clearTimeout(settingsTimer)
    settingsTimer=setTimeout(flushSettings,215)
  }
  async function flushSettings(){
    clearTimeout(settingsTimer)
    if(writingSettings)return writingSettings.then(()=>Object.keys(settingsPending).length?flushSettings():undefined)
    const set=settingsPending
    if(!Object.keys(set).length)return
    settingsPending={}
    const rev=settingsRev
    writingSettings=call('save_settings',set).then(async reply=>{
      if(reply?.error){
        feedback(reply.error,true)
        if(rev===settingsRev){
          const canonical=await call('settings')
          if(rev===settingsRev&&!canonical?.error)configure(canonical,true)
        }
        return
      }
      if(rev===settingsRev&&reply&&!reply.error)states.settings={...states.settings,...(reply.settings||reply)}
      if('ffmpeg' in set||'backend' in set)loadTools()
    }).finally(()=>writingSettings=null)
    const result=await writingSettings
    if(Object.keys(settingsPending).length)return flushSettings()
    return result
  }
  for(const key of paths){
    const input=$('setting-'+key)
    input.addEventListener('change',()=>updateSettings({[key]:input.value.trim()},false))
    input.addEventListener('keydown',e=>{if(e.key==='Enter'){e.preventDefault();input.blur()}})
  }
  function switchSetting(id,key,on,off){
    $(id).addEventListener('change',()=>{updateSettings({[key]:$(id).checked?on:off});flushSettings()})
  }
  switchSetting('setting-command','command','on','off')
  switchSetting('setting-variation','random_background','on','off')
  switchSetting('setting-theme','theme','dark','light')
  switchSetting('setting-wallpaper','wallpaper_enabled','on','off')
  $('setting-brightness').addEventListener('input',e=>{
    setBrightness(e.target.value)
    updateSettings({wallpaper_brightness:e.target.value},false)
  })
  $('setting-brightness').addEventListener('change',flushSettings)
  async function changeWallpaper(pick){
    if(wallpaperBusy)return
    wallpaperBusy=true
    wallpaperRevision++
    $('choose-wallpaper').disabled=true
    appearance(states.settings||{})
    await flushSettings()
    const rev=settingsRev
    const result=await call(pick?'pick_wallpaper':'clear_wallpaper')
    wallpaperBusy=false
    $('choose-wallpaper').disabled=false
    if(result?.ok){
      if(result.settings){
        if(rev===settingsRev)states.settings={...states.settings,...result.settings}
        else states.settings={...result.settings,...states.settings,wallpaper_enabled:result.settings.wallpaper_enabled}
      }else states.settings={...states.settings,wallpaper_enabled:pick?'on':'off'}
      $('setting-variation').checked=states.settings.random_background==='on'
      setWallpaper(pick?result.wallpaper?.data_url:'',true)
    }else {
      appearance(states.settings||{})
      if(result?.error)feedback(result.error,true)
      else if(!result?.cancelled)feedback('壁纸设置未更新',true)
    }
  }
  $('choose-wallpaper').addEventListener('click',()=>changeWallpaper(true))
  $('clear-wallpaper').addEventListener('click',()=>changeWallpaper(false))
  document.querySelectorAll('[data-pick]').forEach(button=>button.addEventListener('click',async()=>{
    const k=button.dataset.pick
    const rs=await (k==='output'?call('select_directory'):call('select_file',k))
    if(rs?.error)feedback(rs.error,true)
    else if(rs?.path||typeof rs==='string'){
      const value=rs.path||rs
      $('setting-'+k).value=value
      updateSettings({[k]:value},false)
    }
  }))
  $('open-output').addEventListener('click',async()=>{
    await flushSettings()
    const r=await call('open_directory')
    if(r?.error)feedback(r.error,true)
  })
  let readyStarted=false
  function ready(){
    const api=window.pywebview?.api
    if(!api||readyStarted)return
    readyStarted=true
    primeSettings().then(loadWallpaper)
    if(states.url)probe(states.url,states.probe)
  }
  window.addEventListener('pywebviewready',ready,{once:true})
  if(window.pywebview?.api)ready()
  let lastWidth=window.innerWidth, resizeFrame
  window.addEventListener('resize',()=>{
    cancelAnimationFrame(resizeFrame)
    const w=window.innerWidth
    const delta=w-lastWidth
    lastWidth=w
    if(Math.abs(delta)<90||reduce())return
    resizeFrame=requestAnimationFrame(()=>{
      const hero=document.getElementById('hero')
      hero.getAnimations().forEach(a=>a.cancel())
      hero.animate([{transform:'translateY(5px)',opacity:.91},{transform:'none',opacity:1}],{duration:245,easing:'cubic-bezier(.22,.72,.28,1)'})
    })
  })
})()