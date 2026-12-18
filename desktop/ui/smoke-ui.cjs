const assert=require('node:assert/strict')
const {spawn}=require('node:child_process')
const {mkdtemp,readFile,writeFile,rm}=require('node:fs/promises')
const os=require('node:os')
const path=require('node:path')
const http=require('node:http')
const type={'.html':'text/html;charset=utf-8','.js':'text/javascript;charset=utf-8','.css':'text/css;charset=utf-8','.svg':'image/svg+xml','.png':'image/png'}
const delay=ms=>new Promise(ok=>setTimeout(ok,ms))
const mocked=()=>{
  window.captured=[]
  window.makeRemWallpaper=(pattern=false)=>{
    const c=document.createElement('canvas')
    c.width=1280;c.height=900
    const g=c.getContext('2d')
    if(pattern){
      for(let x=0;x<c.width;x+=6){
        g.fillStyle=(x/6)%2?'#e4f1fc':'#2d5872'
        g.fillRect(x,0,6,c.height)
      }
      return c.toDataURL('image/png')
    }
    let grad=g.createLinearGradient(0,0,0,900)
    grad.addColorStop(0,'#356783');grad.addColorStop(.54,'#a8c0bc');grad.addColorStop(1,'#577b88')
    g.fillStyle=grad;g.fillRect(0,0,c.width,c.height)
    g.beginPath();g.arc(950,195,86,0,Math.PI*2);g.fillStyle='#f8e7ba';g.fill()
    const hills=[['#8fa9ad',520,15],['#739094',592,22],['#58777d',665,26],['#425f69',740,33],['#334e5a',815,38]]
    for(let j=0;j<hills.length;j++){
      const [color,y,amp]=hills[j]
      g.beginPath();g.moveTo(0,900)
      for(let x=0;x<=1280;x+=4)g.lineTo(x,y+Math.sin(x/(51+j*8)+j*3.1)*amp+Math.sin(x/(16+j*4))*amp*.32)
      g.lineTo(1280,900);g.closePath();g.fillStyle=color;g.fill()
    }
    for(let j=0;j<46;j++){
      const x=(j*137.5)%1250+13,y=770+Math.sin(j*1.73)*67,h=j%5*8+23
      g.fillStyle=j%2?'#2c4650':'#375961'
      for(let k=0;k<3;k++){const w=(k+2)*4;g.beginPath();g.moveTo(x,y-h+k*h*.2);g.lineTo(x+w,y-h+k*h*.2+h*.42);g.lineTo(x-w,y-h+k*h*.2+h*.42);g.fill()}
      g.fillRect(x-1,y-h*.22,2,h*.27)
    }
    return c.toDataURL('image/png')
  }
  window.settingsFixture={output:'D:\\Downloads',backend:'installed',command:'off',random_background:'off',theme:'light',wallpaper_brightness:'100',wallpaper_enabled:'off'}
  window.pywebview={api:{
    settings:async()=>{const snapshot={...window.settingsFixture};await new Promise(ok=>setTimeout(ok,290));return snapshot},
    wallpaper:async()=>({configured:Boolean(window.wallpaperFixture),data_url:window.wallpaperFixture||''}),
    pick_wallpaper:async()=>{window.wallpaperFixture=window.makeRemWallpaper();window.settingsFixture.wallpaper_enabled='on';return {ok:true,wallpaper:{data_url:window.wallpaperFixture},settings:{...window.settingsFixture}}},
    clear_wallpaper:async()=>{window.wallpaperFixture='';window.settingsFixture.wallpaper_enabled='off';return {ok:true,settings:{...window.settingsFixture}}},
    cookie_platforms:async()=>[{platform:'youtube',label:'YouTube'},{platform:'bilibili',label:'哔哩哔哩'}],
    cookie_status:async()=>[{platform:'youtube',label:'YouTube',configured:true,has_cookie:true},...(window.addedCookie?[{platform:'bilibili',label:'哔哩哔哩',configured:true,has_cookie:true}]:[])],
    pick_cookie:async platform=>{window.addedCookie=platform==='bilibili';return {ok:true,sites:['哔哩哔哩']}},
    detect_tools:async()=>({yt_dlp:{found:true,version:'2026.12'},ffmpeg:{found:false},node:{found:true},ffprobe:{found:false},playwright:{found:false},browser:{found:true,version:'Chromium'},python:{found:true,version:'3.12'}}),
    next_background_variant:async count=>{window.backdropCalls=(window.backdropCalls||0)+1;return count-2},
    select_directory:async()=>({path:'D:\\GUI test'}),
    save_settings:async data=>{window.captured.push(data);Object.assign(window.settingsFixture,data);return {...window.settingsFixture,ok:true}},
    open_directory:async()=>({ok:true}),
    history:async()=>[{title:'Job fixture',status:'成功',path:'D:\\Downloads\\fixture.mp4'}],
    probe:async u=>{if(u.includes('/late'))await new Promise(ok=>setTimeout(ok,710));return u.includes('douyin')?{error:'需要登录'}:u.includes('youtu')?{title:'YouTube fixture',platform:'youtube',label:'YouTube',formats:[{id:'18',ext:'mp4',height:360,vcodec:'h264',acodec:'aac'}],heights:[360],subtitle_languages:[]}:{
      title:'<em>精确保留原标题</em>',author:'Demo',duration:122,thumbnail:'data:image/png;base64,iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAQAAAC1HAwCAAAAC0lEQVR42mP8/x8AAwMCAO+nmT0AAAAASUVORK5CYII=',filesize:8192,label:'哔哩哔哩',platform:'bilibili',
      heights:[1080,720],parts:[{id:1,label:'P1'},{id:2,label:'P2'}],subtitle_languages:['zh','en'],formats:[
        {id:'140',ext:'m4a',vcodec:'none',acodec:'aac',filesize:512},
        ...Array.from({length:20},(_,i)=>({id:'source'+i,ext:'webm',vcodec:'vp9',height:720,acodec:'none',filesize:5000})),
        {id:'137',ext:'mp4',vcodec:'avc1',height:1080,acodec:'none',filesize:7680}]}},
    start_download:async (url,opts)=>{window.captured.push({url,opts});const id=window.captured.length;if(url.includes('/delayed-job'))await new Promise(ok=>setTimeout(ok,680));return {id}},
    job:async()=>({status:'done',message:'完成',path:'D:\\Downloads\\fixture.mp4'}),
    open_history:async()=>({ok:true})
  }}
}
async function main() {
  const tmp=await mkdtemp(path.join(os.tmpdir(),'rem-gui-test-'))
  const chrome=process.argv[2]||'C:\\Program Files\\Google\\Chrome\\Application\\chrome.exe'
  const server=http.createServer(async(req,res)=>{
    const base=new URL(req.url,'http://localhost').pathname
    const file=base==='/'?'index.html':base.slice(1)
    const ct=type[path.extname(file)]
    if(!ct||path.basename(file)!==file){res.writeHead(404);return res.end()}
    try{const data=await readFile(path.join(__dirname,file));res.writeHead(200,{'Content-Type':ct});res.end(data)}catch{res.writeHead(404);res.end()}
  })
  let child,ws
  try{
    await new Promise(ok=>server.listen(0,'127.0.0.1',ok))
    child=spawn(chrome,['--headless=new','--no-first-run','--disable-sync','--disable-background-networking','--disable-features=MediaRouter','--remote-debugging-port=0','--user-data-dir='+tmp,'about:blank'],{windowsHide:true,stdio:'ignore'})
    child.on('error',()=>{})
    let port
    for(let i=0;i<70;i++){
      try{port=Number((await readFile(path.join(tmp,'DevToolsActivePort'),'utf8')).split('\n')[0]);if(port)break}catch{}
      await delay(100)
    }
    assert(port,'Chrome test startup')
    const targets=await(await fetch('http://127.0.0.1:'+port+'/json/list')).json()
    ws=new WebSocket(targets.find(x=>x.type==='page').webSocketDebuggerUrl)
    await new Promise((ok,no)=>{ws.addEventListener('open',ok,{once:true});ws.addEventListener('error',no,{once:true})})
    let counter=0
    const queue=new Map()
    ws.addEventListener('message',e=>{const msg=JSON.parse(e.data);if(queue.has(msg.id)){queue.get(msg.id)(msg);queue.delete(msg.id)}})
    const cdp=(method,params={})=>new Promise((ok,no)=>{
      const id=++counter
      queue.set(id,msg=>msg.error?no(Error(msg.error.message)):ok(msg.result))
      ws.send(JSON.stringify({id,method,params}))
    })
    const evaluate=async expression=>{const r=await cdp('Runtime.evaluate',{expression,returnByValue:true,awaitPromise:true});if(r.exceptionDetails)throw Error(r.exceptionDetails.exception?.description||'JS exception');return r.result.value}
    await cdp('Page.enable')
    await cdp('Emulation.setDeviceMetricsOverride',{width:1280,height:900,deviceScaleFactor:1,mobile:false})
    await cdp('Page.addScriptToEvaluateOnNewDocument',{source:'('+mocked.toString()+')()'})
    await cdp('Page.navigate',{url:'http://127.0.0.1:'+server.address().port})
    async function until(expr){
      for(let i=0;i<45;i++){try{if(await evaluate(expr))return}catch{}await delay(80)}
      throw Error('Timed out: '+expr)
    }
    await until("document.querySelector('#platform svg')")
    assert(await evaluate("document.getElementById('setting-theme').disabled"))
    await until("!document.getElementById('setting-theme').disabled")
    await evaluate('document.fonts.ready.then(()=>true)')
    await cdp('DOM.enable')
    await cdp('CSS.enable')
    const dom=(await cdp('DOM.getDocument')).root
    const i=(await cdp('DOM.querySelector',{nodeId:dom.nodeId,selector:'#nav-home'})).nodeId
    console.log('Chinese nav fonts:',(await cdp('CSS.getPlatformFontsForNode',{nodeId:i})).fonts.map(f=>f.familyName).join(', '))
    assert(await evaluate("document.querySelector('#media').hidden"))
    assert(await evaluate("['.top','.capture','.settings-group','.media','.options','.queue','.sources','.cookie-dialog'].every(sel=>getComputedStyle(document.querySelector(sel),'::before').backdropFilter.includes('blur'))"))
    assert(await evaluate("document.querySelector('#hero .mascot').getBoundingClientRect().width>0"))
    await until("document.querySelector('#hero img').naturalWidth===1254&&document.querySelector('.brand img').naturalWidth===1254")
    assert(await evaluate("!document.documentElement.dataset.mist"))
    const snap=async name=>{if(process.env.REM_GUI_SHOTS){const data=(await cdp('Page.captureScreenshot',{format:'png'})).data;await writeFile(path.join(os.tmpdir(),name+'.png'),Buffer.from(data,'base64'))}}
    await snap('rem-mist-home')
    await evaluate("const testWall=document.getElementById('wallpaper');testWall.src=makeRemWallpaper(true);testWall.hidden=false;document.body.classList.add('wallpaper-on');testWall.decode()")
    const contrast=async base64=>evaluate("(async()=>{const img=new Image();img.src='data:image/png;base64,"+base64+"';await img.decode();const canvas=document.createElement('canvas');canvas.width=img.naturalWidth;canvas.height=img.naturalHeight;const ctx=canvas.getContext('2d');ctx.drawImage(img,0,0);const box=document.querySelector('.capture').getBoundingClientRect();const test=(y)=>{const pixels=ctx.getImageData(Math.round(box.left+190),Math.round(y),310,1).data;let min=255,max=0;for(let x=0;x<pixels.length;x+=4){const l=(pixels[x]+pixels[x+1]+pixels[x+2])/3;min=Math.min(min,l);max=Math.max(max,l)}return max-min};return [test((box.top+box.bottom)/2),test(box.bottom+45)]})()")
    const measure=async()=>contrast((await cdp('Page.captureScreenshot',{format:'png'})).data)
    for(const theme of ['light','dark']){
      await evaluate("document.documentElement.dataset.theme='"+theme+"'")
      const withBlur=await measure()
      await evaluate("document.querySelector('.capture').style.setProperty('--plate-filter','none')")
      const withoutBlur=await measure()
      await evaluate("document.querySelector('.capture').style.removeProperty('--plate-filter')")
      assert(withoutBlur[0]>10&&withBlur[0]<withoutBlur[0]*.36,'actual Gaussian '+theme+': '+[withBlur,withoutBlur].join(' versus '))
      assert(withBlur[1]>25&&Math.abs(withBlur[1]-withoutBlur[1])<2,'wallpaper outside glass stays sharp')
      console.log('Gaussian '+theme+' contrast inside '+withBlur[0].toFixed(2)+' vs '+withoutBlur[0].toFixed(2)+' without blur; outside '+withBlur[1].toFixed(2))
    }
    await evaluate("document.documentElement.dataset.theme='light';testWall.hidden=true;testWall.removeAttribute('src');document.body.classList.remove('wallpaper-on')")
    await evaluate("let q=document.getElementById('url');q.value='https://b23.tv/fixture';q.dispatchEvent(new Event('input'))")
    assert.equal(await evaluate("document.querySelector('#platform').dataset.provider"),'bilibili')
    await until("!document.querySelector('#media').hidden")
    assert(await evaluate("document.getElementById('media').getAnimations({subtree:true}).length>0&&document.getElementById('options').getAnimations({subtree:true}).length>0"))
    assert.equal(await evaluate("document.querySelector('#media-title').textContent"),'<em>精确保留原标题</em>')
    assert.equal(await evaluate("document.querySelector('#media-title em')"),null)
    assert.equal(await evaluate("document.querySelector('#duration').textContent"),'2:02')
    assert.equal(await evaluate("document.querySelector('#filesize').textContent"),'8.0 KB')
    assert(await evaluate("Array.from(document.querySelectorAll('.type-row')).every((x,_,a)=>x.offsetWidth===a[0].offsetWidth)"))
    assert(await evaluate("getComputedStyle(document.querySelector('.options')).backdropFilter==='none'&&getComputedStyle(document.querySelector('.options'),'::before').backdropFilter.includes('blur')"))
    assert(await evaluate("getComputedStyle(document.querySelector('#home')).opacity==='1'&&getComputedStyle(document.querySelector('#media')).opacity==='1'"))
    await delay(400)
    await snap('rem-mist-options')
    await evaluate("document.querySelector('[data-kind=subtitles]').click();document.querySelector('#option-subtitle_language').click()")
    assert(await evaluate("Array.from(document.querySelectorAll('#option-subtitle_language-options [role=option]')).some(n=>n.textContent==='中文 (zh)')"))
    await evaluate("Array.from(document.querySelectorAll('#option-subtitle_language-options [role=option]')).find(n=>n.textContent==='中文 (zh)').click();document.querySelector('#link-form').dispatchEvent(new Event('submit',{cancelable:true}))")
    await until("captured.some(x=>x.opts?.subtitle_language==='zh'&&x.opts.kind==='subtitles')")
    await evaluate("document.querySelector('[data-kind=audio]').click()")
    await snap('rem-mist-options-audio')
    await evaluate("document.querySelector('[data-kind=video]').click()")
    await evaluate("document.querySelector('#option-height').click()")
    assert(await evaluate("document.querySelector('#option-height').getAttribute('aria-expanded')==='true'"))
    assert(await evaluate("document.getElementById('option-height-options').getAnimations({subtree:true}).length>0"))
    await evaluate("document.querySelector('#option-height').click()")
    assert(await evaluate("document.getElementById('option-height-options').classList.contains('closing')"))
    await until("document.getElementById('option-height-options').hidden")
    await evaluate("document.querySelector('#option-height').click()")
    await evaluate("Array.from(document.querySelectorAll('#option-height-options button')).find(x=>x.textContent==='1080p').click()")
    assert(await evaluate("document.querySelector('#option-height').textContent.includes('1080p')"))
    assert(await evaluate("!document.getElementById('sources').hidden"))
    assert.equal(await evaluate("document.getElementById('format-list').children.length"),22)
    assert.equal(await evaluate("getComputedStyle(document.getElementById('format-list')).overflowY"),'visible')
    await evaluate("window.scrollTo(0,document.body.scrollHeight)")
    await until("document.getElementById('format-list').lastElementChild.getBoundingClientRect().bottom<innerHeight")
    await snap('rem-mist-formats')
    await evaluate("window.scrollTo(0,0)")
    await until("!document.getElementById('thumbnail').hidden")
    await evaluate("document.querySelector('#format-list button').click()")
    assert.equal(await evaluate("document.querySelector('#option-format_id').value"),'137')
    await evaluate("document.querySelector('#link-form').dispatchEvent(new Event('submit',{cancelable:true}))")
    await until("document.querySelector('.job[data-status=done]')")
    assert.equal((await evaluate('captured.at(-1).opts')).format_id,'137')
    assert(!await evaluate("document.getElementById('queue').hidden"))
    await evaluate("q.value='https://www.douyin.com/video/777';q.dispatchEvent(new Event('input'))")
    assert(await evaluate("document.getElementById('queue').hidden"))
    await until("document.querySelector('#link-status.error')?.textContent==='需要登录'")
    await evaluate("document.getElementById('option-browser').click();document.querySelector('#link-form').dispatchEvent(new Event('submit',{cancelable:true}))")
    await until('captured.at(-1).opts.browser_fallback')
    assert(await evaluate("(()=>{q.value='https://youtu.be/fixture';q.dispatchEvent(new Event('input'));return document.getElementById('platform').children.length===2})()"))
    await until("document.getElementById('media-title').textContent==='YouTube fixture'")
    assert(await evaluate("document.querySelector('[data-kind=danmaku]').hidden&&document.querySelector('[data-kind=subtitles]').hidden"))
    assert(await evaluate("!document.querySelector('[data-kind=video]').hidden"))
    await evaluate("window.scrollTo(0,document.body.scrollHeight);q.value='https://b23.tv/late';q.dispatchEvent(new Event('input'))")
    assert(await evaluate("window.scrollY===0&&document.getElementById('queue').hidden"))
    await delay(390)
    assert(await evaluate("document.getElementById('media').hidden"))
    await until("!document.getElementById('media').hidden")
    assert(await evaluate("document.getElementById('media').getAnimations({subtree:true}).length>0&&document.getElementById('options').getAnimations({subtree:true}).length>0"))
    await evaluate("q.value='https://youtu.be/delayed-job';q.dispatchEvent(new Event('input'));document.querySelector('#link-form').dispatchEvent(new Event('submit',{cancelable:true}))")
    await delay(45)
    await evaluate("q.value='https://youtu.be/replacement';q.dispatchEvent(new Event('input'))")
    await delay(750)
    assert(await evaluate("document.getElementById('queue').hidden"))
    await evaluate("document.getElementById('nav-settings').click()")
    assert(await evaluate("document.getElementById('settings').getAnimations({subtree:true}).length>0&&parseFloat(document.getElementById('nav').style.getPropertyValue('--nav-x'))>0"))
    await until("document.querySelector('[data-platform=youtube] .cookie-badge').textContent==='已配置'")
    assert(!await evaluate("document.querySelector('[data-platform=bilibili]')"))
    assert(!await evaluate("document.querySelector('[data-platform=vimeo]')"))
    await until("document.querySelector('[data-tool=ffmpeg] .tool-status').dataset.ok==='false'")
    assert(await evaluate("document.querySelector('[data-tool=yt_dlp] .tool-status').dataset.ok==='true'"))
    await evaluate("document.getElementById('add-cookie').click()")
    await until("document.querySelector('#cookie-pick-list [data-id=bilibili]')")
    await evaluate("document.querySelector('#cookie-pick-list [data-id=bilibili]').click();document.getElementById('cookie-pick-file').click()")
    await until("document.querySelector('#cookie-rows [data-platform=bilibili]')")
    assert.equal(await evaluate("document.getElementById('cookie-feedback').textContent"),'Cookie 已导入')
    await evaluate("document.getElementById('add-cookie').click()")
    await until("document.querySelector('#cookie-pick-list [data-id=bilibili]')")
    await delay(340)
    await snap('rem-mist-cookie-dialog')
    await evaluate("document.getElementById('close-cookie').click()")
    assert(await evaluate("!document.querySelector('#setting-character')&&!document.querySelector('#history')"))
    await snap('rem-mist-settings')
    assert(!await evaluate("document.getElementById('save')"))
    await evaluate("document.getElementById('setting-variation').click()")
    await evaluate("document.querySelector('[data-pick=output]').click()")
    await until("document.getElementById('setting-output').value.includes('GUI test')")
    await until("captured.some(x=>x.output?.endsWith('GUI test'))")
    assert(await evaluate("captured.some(x=>x.random_background==='on')"))
    await evaluate("document.getElementById('setting-theme').click()")
    await until("document.documentElement.dataset.theme==='dark'")
    await delay(300)
    await snap('rem-mist-night-settings')
    await evaluate("document.getElementById('nav-home').click()")
    assert(await evaluate("document.getElementById('home').getAnimations({subtree:true}).length>0&&document.getElementById('nav').style.getPropertyValue('--nav-x')==='0px'"))
    await delay(260)
    await snap('rem-mist-night-home')
    await evaluate("document.getElementById('nav-settings').click();document.getElementById('choose-wallpaper').click()")
    await until("!document.getElementById('wallpaper').hidden")
    await evaluate("const b=document.getElementById('setting-brightness');b.value=62;b.dispatchEvent(new Event('input'));b.dispatchEvent(new Event('change'))")
    await until("captured.some(x=>x.wallpaper_brightness==='62')")
    await snap('rem-mist-wallpaper')
    await evaluate("document.getElementById('nav-home').click()")
    await delay(340)
    await snap('rem-mist-wallpaper-home')
    await evaluate("document.getElementById('nav-settings').click();document.getElementById('setting-theme').click()")
    await until("document.documentElement.dataset.theme==='light'")
    await evaluate("document.getElementById('nav-home').click()")
    await delay(320)
    await snap('rem-mist-wallpaper-light')
    await evaluate("document.getElementById('nav-settings').click();document.getElementById('clear-wallpaper').click()")
    await until("document.getElementById('wallpaper').hidden")
    await until("document.documentElement.dataset.mist==='paper'")
    await evaluate("document.getElementById('nav-home').click();document.getElementById('nav-settings').click()")
    await delay(200)
    assert.equal(await evaluate('window.backdropCalls'),1)
    await cdp('Emulation.setDeviceMetricsOverride',{width:392,height:740,deviceScaleFactor:1,mobile:false})
    await delay(255)
    assert(await evaluate('document.documentElement.scrollWidth <= innerWidth'),'no horizontal overflow')
    await cdp('Emulation.setEmulatedMedia',{features:[{name:'prefers-reduced-motion',value:'reduce'}]})
    await until("matchMedia('(prefers-reduced-motion: reduce)').matches")
    await evaluate("document.getElementById('nav-home').click();document.getElementById('option-height').click()")
    assert.deepEqual(await evaluate("Array.from(document.getElementById('option-height-options').getAnimations(), a=>({type:a.constructor.name,name:a.animationName,prop:a.transitionProperty,frames:a.effect.getKeyframes(),duration:a.effect.getTiming().duration,reduced:matchMedia('(prefers-reduced-motion: reduce)').matches,expanded:document.getElementById('option-height').getAttribute('aria-expanded')}))"),[])
    await evaluate("document.getElementById('option-height').click()")
    assert(await evaluate("document.getElementById('option-height-options').hidden"))
    console.log('Chrome UI flow passed: exact PNG loaded, wallpaper + brightness, neutral night, autosave, both nav transitions, Bili slow/cached reveal, old task and pending task isolation, real header blur, subtitle language propagation, Cookies, tools, 392px resize, reduced motion')
  }finally{
    ws?.close()
    if(child?.pid){child.kill();await delay(700)}
    await new Promise(ok=>server.close(ok))
    await rm(tmp,{recursive:true,force:true,maxRetries:4,retryDelay:250}).catch(()=>{})
  }
}
main().catch(e=>{console.error(e);process.exitCode=1})