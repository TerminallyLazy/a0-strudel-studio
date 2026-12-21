// The real packaged Strudel engine and Alpine UI run in Chromium. Agent Zero's
// transport, queue and API are local doubles: no network, hardware or model calls.
const assert = require('node:assert/strict');
const path = require('node:path');
const fs = require('node:fs');
const os = require('node:os');
// Opt-in synthetic fixtures for exercising the backend validator. No chat or session data.
const exportDir = process.env.ASTRA_EXPORT_CLIPS === '1' ? fs.mkdtempSync(path.join(os.tmpdir(),'strudel-clips-')) : null;
const { spawnSync } = require('node:child_process');
const { chromium } = require('playwright');
const plugin = path.resolve(__dirname, '../..');
const webui = process.env.A0_WEBUI || path.resolve(plugin, '../../../webui');
const studio = '/plugins/strudel_studio/webui/';
const source = name => fs.readFileSync(path.join(plugin,'webui',name),'utf8');
const scripts = {
  '/js/api.js': 'export const callJsonApi = (path, data) => window.api(path, data), fetchApi = (path,request) => window.upload(path,request);',
  '/js/websocket.js': 'export const getNamespacedClient = () => ({addHandlers(){},async request(){}});',
  '/js/safe-markdown.js': 'export const renderSafeMarkdown = s => s;',
  '/components/notifications/notification-store.js': 'export const toastFrontendError = m => window.errors.push(m), toastFrontendInfo = () => {}, toastFrontendSuccess = () => {};',
  '/components/chat/message-queue/message-queue-store.js': 'export const store = {allItems:[],hasQueue:false};',
  '/components/sidebar/chats/chats-store.js': 'export const store = { get selectedContext() { return window.chats.selectedContext; } };',
  '/index.js': 'export async function sendMessage(data) { window.sent.push(data); return true; }',
};

function setup() {
  window.deviceRequests = 0;
  for (const method of ['getUserMedia','getDisplayMedia']) {
    if (navigator.mediaDevices) navigator.mediaDevices[method] = () => { window.deviceRequests++; throw Error('Unexpected device request'); };
  }
  if (window !== top) {
    // Instrument, but do not replace, native Web Audio, stream and encoder behavior.
    window.tracks = [];
    window.taps = new Set();
    const tap = AudioContext.prototype.createMediaStreamDestination;
    AudioContext.prototype.createMediaStreamDestination = function() {
      const node = tap.call(this);
      taps.add(node);
      tracks.push(...node.stream.getTracks());
      return node;
    };
    const disconnect = AudioNode.prototype.disconnect;
    AudioNode.prototype.disconnect = function(...args) {
      const result = disconnect.apply(this,args);
      taps.delete(args[0]);
      return result;
    };
    const capture = HTMLCanvasElement.prototype.captureStream;
    HTMLCanvasElement.prototype.captureStream = function(...args) {
      if (window.denyCanvas) throw new DOMException('Blocked','NotAllowedError');
      const stream = capture.apply(this,args);
      tracks.push(...stream.getTracks());
      return stream;
    };
    return;
  }
  window.astra = null;
  window.uploads = [];
  window.upload = async (path, request) => {
    if (path !== '/plugins/strudel_studio/studio' || request.method !== 'POST' || request.credentials !== 'same-origin') throw Error('Unexpected upload route');
    uploads.push(JSON.parse(request.body));
    if (window.holdUpload) return new Promise((_,reject) => request.signal.addEventListener('abort',()=>{window.uploadAborted = true; reject(request.signal.reason);}));
    if (window.rejectUpload) return Response.json({ok:false,error:'Studio rejected this clip.'},{status:409});
    return Response.json({ok:true});
  };
  window.errors = [];
  window.sent = [];
  window.chats = {selectedContext:{running:false}};
  window.currentContext = 'chat-1';
  window.getContext = () => window.currentContext;
  const documentState = {
    id:'tune-1', revision:1, title:'Oscillations',
    code:'setcpm(60)\n$lead: note("a4*4").s("sine").gain(.7)\n',
  };
  window.api = async (endpoint, data) => {
    if (endpoint !== '/plugins/strudel_studio/studio') throw Error('Unexpected endpoint');
    switch (data.action) {
      case 'connect': return {session:{epoch:1,token:'test-only'},document:documentState,pieces:[documentState]};
      case 'tick':
        if (JSON.stringify(data).includes('data_base64') || data.media) errors.push('Unexpected attachment on tick');
        return {commands:[],logs:[],astra:window.astra};
      case 'live_assist': return {enabled:data.enabled};
      case 'close': return {ok:true};
      default: throw Error('Unexpected request: '+data.action);
    }
  };
  document.addEventListener('alpine:init', () => {
    window.chats = Alpine.reactive(window.chats);
    Alpine.store('rightCanvas', {isOpen:true,isSurfaceMounted:()=>true});
  });
}

// Analyze the bytes received by the submission API, not the meters or source text.
function verifyMedia(media,audio,video) {
  assert.equal(media.audio,audio);
  assert.equal(media.video,video);
  assert.equal(media.mime_type,video ? 'video/mp4' : 'audio/webm');
  assert(Math.abs(Date.now()-media.started_at_ms) < 60000);
  assert(media.duration_ms >= 900 && media.duration_ms <= 4000);
  const input = Buffer.from(media.data_base64,'base64');
  if (exportDir) {
    const filename = video ? (audio ? 'combined.mp4' : 'visual.mp4') : 'music.webm';
    fs.writeFileSync(path.join(exportDir,filename),input);
    const {data_base64,...timestamps} = media;
    fs.writeFileSync(path.join(exportDir,filename+'.json'),JSON.stringify(timestamps));
  }
  const decode = (program,args) => {
    const r = spawnSync(program,['-v','error',...args],{input});
    assert.equal(r.status,0,r.error?.message || r.stderr.toString());
    return r.stdout;
  };
  const streams = JSON.parse(decode('ffprobe',['-show_streams','-of','json','pipe:0'])).streams;
  const sound = streams.find(s=>s.codec_type==='audio'), picture = streams.find(s=>s.codec_type==='video');
  assert.equal(!!sound,audio);
  assert.equal(!!picture,video);
  if (audio && video) assert(Math.abs(+sound.start_time - +picture.start_time) < 0.2,'A/V start mismatch');
  if (audio) {
    assert.equal(sound.channels,2);
    assert(+sound.sample_rate >= 44100);
    const pcm = decode('ffmpeg',['-i','pipe:0','-ac','1','-ar','8000','-f','s16le','-']);
    const samples = new Int16Array(pcm.buffer,pcm.byteOffset,pcm.byteLength/2);
    const rms = Math.sqrt(samples.reduce((t,n)=>t+n*n,0)/samples.length);
    assert(rms > 80,'Silent master');
    if (video) {
      // The playing note was raised one octave partway through the take.
      const magnitude = (a,f) => Math.hypot(...[Math.cos, Math.sin].map(fn => a.reduce((t,v,i)=>t+v*fn(i*f*Math.PI/4000),0)));
      const first = samples.slice(0,6400), last = samples.slice(-4800);
      assert(magnitude(first,440) > magnitude(first,880),'A4 not present at start');
      assert(magnitude(last,880) > magnitude(last,440),'A5 not present at end');
    }
    console.log('PASS audio',sound.codec_name,sound.sample_rate,'Hz stereo RMS',Math.round(rms));
  }
  if (video) {
    assert.equal(picture.codec_name,'h264');
    assert.deepEqual([picture.width,picture.height],[768,432]);
    const frames = decode('ffmpeg',['-i','pipe:0','-vf','crop=736:128:16:288,scale=64:16','-pix_fmt','gray','-f','rawvideo','-']);
    const distinct = new Set();
    for (let i=0;i<frames.length;i+=1024) distinct.add(frames.subarray(i,i+1024).toString('base64'));
    assert(distinct.size >= 2,'No movement in the recorded visualizer');
    console.log('PASS video',picture.codec_name,picture.width+'×'+picture.height,distinct.size,'distinct visualizer frames');
  }
}

async function main() {
  const browser = await chromium.launch({channel:process.env.CHROME_CHANNEL || undefined});
  try {
    const page = await browser.newPage({viewport:{width:1120,height:800}});
    const pageErrors = [];
    page.on('pageerror', error => pageErrors.push(error.message));
    page.setDefaultTimeout(10000);
    await page.addInitScript(setup);
    const panel = source('panel.html').replace('</head>', `<style>body{margin:0} .studio-root{height:100vh}</style><script defer src="/vendor/alpine/alpine.min.js"></script></head>`);
    await page.route('**/*', route => {
      const url = new URL(route.request().url());
      if (url.origin !== 'http://localhost') return route.abort();
      const name = url.pathname;
      if (name === '/') return route.fulfill({contentType:'text/html',body:panel});
      if (scripts[name]) return route.fulfill({contentType:'text/javascript',body:scripts[name]});
      if (name.startsWith(studio)) return route.fulfill({path:path.join(plugin,'webui',name.slice(studio.length))});
      if (['/js/AlpineStore.js','/vendor/alpine/alpine.min.js'].includes(name)) return route.fulfill({path:path.join(webui,name)});
      return route.abort();
    });
    try {
      await page.goto('http://localhost/');
      await page.waitForFunction(() => window.Alpine?.store('strudelStudio')?.connected);
      const frame = page.frameLocator('iframe[title="Strudel editor and audio"]');
      const state = key => page.evaluate(k=>Alpine.store('strudelStudio')[k],key);
      const wait = fn => page.waitForFunction(fn);
      const question = page.locator('.studio-question');
      const send = page.locator('.studio-send');
      const play = page.locator('.studio-play');
      await question.fill('Use the normal chat path');
      await send.click();
      await wait(() => window.sent.length === 1);
      assert.deepEqual(await page.evaluate(()=>sent[0]),{message:'Use the normal chat path',context:'chat-1',attachments:[],preserveInput:true});
      const caps = {model:'gpt-6.3-astra',provider:'openai',enabled:true,audio:true,video:true,max_bytes:4194304,max_duration_ms:3500};
      const configure = cap => page.evaluate(async cap=>{
        window.astra = cap;
        await (await import('/plugins/strudel_studio/webui/studio-store.js?v=4')).sync();
      },cap);
      const phase = value => page.waitForFunction(v=>Alpine.store('strudelStudio').astra.phase === v,value);
      const toggle = page.locator('.studio-clip-toggle');
      const record = page.locator('.studio-clip-record');
      const choose = page.getByLabel('Clip contents');
      const music = page.frames().find(f=>f.url()==='about:srcdoc');
      const release = async () => {
        await music.waitForFunction(()=>tracks.length && tracks.every(t=>t.readyState==='ended') && !taps.size);
        assert.equal(await music.evaluate(()=>deviceRequests),0);
        assert.equal(await page.evaluate(()=>deviceRequests),0);
        assert.equal(await state('playing'),true);
      };
      const begin = async mode => {
        await toggle.click();
        await choose.selectOption(mode);
        await record.click();
        await phase('recording');
      };
      const picture = async name => {
        if (process.env.UI_SCREENSHOTS) await page.screenshot({path:path.join(process.env.UI_SCREENSHOTS,name+'.png')});
      };
      assert.equal(await toggle.count(),0);
      await configure({...caps,enabled:false,audio:false,video:false,error:'Choose Codex/ChatGPT Account or OpenAI for Astra clips.'});
      await toggle.click();
      assert.equal(await record.count(),0);
      await page.getByText('Choose Codex/ChatGPT Account or OpenAI for Astra clips.').waitFor();
      await configure(caps);
      await toggle.click();
      await record.click();
      await page.getByText('Enable audio and press Play first.').waitFor();
      assert.equal(await music.evaluate(()=>tracks.length),0);
      await toggle.click();
      await frame.locator('#unlock').click();
      await wait(() => Alpine.store('strudelStudio').unlocked);
      await play.click();
      await wait(() => Alpine.store('strudelStudio').playing && Alpine.store('strudelStudio').peak > 0.01);
      assert.equal(await state('evaluatedRevision'),1);
      console.log('PASS non-Astra text chat, gated controls and real Strudel playback in',browser.version());
      await toggle.click();
      await choose.selectOption('both');
      await page.getByText(/Video shows visible editor lines and the live visualizer.*comments and URLs may be sensitive/).waitFor();
      await page.getByText('Only Send clip shares this recording with Astra.').waitFor();
      await picture('setup');
      await music.evaluate(()=>window.denyCanvas=true);
      await record.click();
      await page.locator('.studio-clip-error').getByText(/Capture blocked/).waitFor();
      await release();
      await music.evaluate(()=>window.denyCanvas=false);
      await record.click();
      await phase('recording');
      await music.waitForFunction(()=>tracks.filter(t=>t.readyState==='live').length===2);
      await toggle.click();
      await release();
      assert.equal(await page.evaluate(()=>uploads.length),0);
      console.log('PASS capture denial, retry and immediate cancellation');

      await question.fill('What changed?');
      await begin('both');
      await page.locator('.studio-clip-active').waitFor();
      await picture('recording');
      assert(await send.isDisabled());
      await wait(()=>Alpine.store('strudelStudio').astra.remaining<=2);
      await frame.locator('#visual-mode').selectOption('spectrum');
      const editor = frame.locator('.cm-content');
      await editor.press('ControlOrMeta+a');
      await page.keyboard.insertText('setcpm(60)\n$lead: note("a5*4").s("sine").gain(.7)\n');
      await wait(()=>Alpine.store('strudelStudio').code.includes('a5*4'));
      await play.click();
      await wait(()=>Alpine.store('strudelStudio').evaluatedRevision>1);
      await phase('ready');
      await release();
      assert.equal(await page.evaluate(()=>uploads.length),0,'Uploaded before explicit Send');
      assert(await page.locator('.studio-clip video').isVisible());
      await page.getByText(/Review visible editor lines for sensitive code, comments and URLs/).waitFor();
      await question.press('Enter');
      await send.evaluate(button=>button.click()); // synthetic activation is not permission
      assert.equal(await page.evaluate(()=>uploads.length),0);
      assert.equal(await state('busy'),false);
      await question.fill('What changed?');
      await picture('attached');
      await page.setViewportSize({width:390,height:844});
      await picture('narrow');
      assert(await page.locator('.studio-clip-toggle').evaluate(el=>{
        const bounds = el.closest('.studio-chat').getBoundingClientRect();
        return el.getBoundingClientRect().left >= bounds.left && el.getBoundingClientRect().bottom <= bounds.bottom;
      }),'Clip controls outside narrow chat');
      await page.setViewportSize({width:1120,height:800});
      console.log('PASS disclosure before recording and in preview; no Enter or synthetic media send');
      await page.evaluate(()=>window.chats.selectedContext.running=true);
      await page.getByText('Wait for Agent Zero, or remove the clip to queue text.').waitFor();
      assert(await send.isDisabled());
      await page.evaluate(()=>window.chats.selectedContext.running=false);
      await page.evaluate(()=>window.rejectUpload=true);
      await send.click();
      await page.getByText('Studio rejected this clip.').waitFor();
      assert.equal(await question.inputValue(),'What changed?');
      await page.evaluate(()=>window.rejectUpload=false);
      await send.click();
      await phase('idle');
      assert.equal(await question.inputValue(),'');
      const request = await page.evaluate(()=>uploads.at(-1));
      const {media,...metadata} = request;
      assert.deepEqual(metadata,{action:'astra_ask',provider:'openai',context:'chat-1',piece:'tune-1',token:'test-only',question:'What changed?'});
      verifyMedia(media,true,true);
      console.log('PASS synchronized A4→A5 edit, retry, one-shot authenticated submission to the API double');

      await configure({...caps,max_duration_ms:1500});
      for (const mode of ['audio','video']) {
        await begin(mode);
        await phase('ready');
        await release();
        await question.fill('Give feedback.');
        await send.click();
        await phase('idle');
        verifyMedia(await page.evaluate(()=>uploads.at(-1).media),mode==='audio',mode==='video');
      }
      await begin('audio');
      await phase('ready');
      await page.evaluate(async()=>{
        window.removed = document.querySelector('.studio-clip audio');
        window.removedUrl = removed.src;
        await removed.play();
      });
      await toggle.click();
      await phase('idle');
      assert(await page.evaluate(async()=>removed.paused && !await fetch(removedUrl).then(()=>true,()=>false)),'Preview not released');
      await begin('audio');
      await phase('ready');
      await page.evaluate(()=>window.holdUpload=true);
      await question.fill('Cancel this pending transfer');
      await send.click();
      await wait(()=>uploads.length===5);
      await configure(null);
      await wait(()=>window.uploadAborted && !Alpine.store('strudelStudio').busy);
      assert.equal(await question.inputValue(),'Cancel this pending transfer');
      await page.evaluate(()=>window.holdUpload=false);
      const account = {...caps,provider:'codex_oauth',max_duration_ms:1500};
      await configure(account);
      await toggle.click();
      await choose.selectOption('both');
      await page.getByText(/your ChatGPT account .*two frames per second/).waitFor();
      await toggle.click();
      await begin('audio');
      await phase('ready');
      await configure({...account,provider:'openai'});
      await phase('idle');
      assert.equal(await page.evaluate(()=>uploads.length),5,'Provider switch sent a clip');
      for (const mode of ['audio','video','both']) {
        await configure({...account,max_duration_ms:mode==='both'?10000:1500});
        await begin(mode);
        await phase('ready');
        await release();
        await question.fill('Check my Studio clip with Codex.');
        await send.click();
        await page.waitForFunction(()=>!Alpine.store('strudelStudio').busy);
        assert.equal(await page.evaluate(()=>Alpine.store('strudelStudio').astra.error),'');
        await phase('idle');
        const {media,provider} = await page.evaluate(()=>uploads.at(-1));
        assert.equal(provider,'codex_oauth');
        assert(!media.data_base64 && !media.mime_type);
        assert.equal(!!media.pcm_base64,mode!=='video');
        if (media.audio) {
          const pcm = Buffer.from(media.pcm_base64,'base64');
          assert(Math.abs(pcm.length/192-media.duration_ms)<450);
          assert(pcm.some(byte=>byte!==0),'Blank Codex audio');
        }
        assert.equal(media.frames_base64.length,media.video?Math.round(media.duration_ms/500):0);
        if (media.video) {
          assert(media.frames_base64.every(item=>item.startsWith('/9j/')));
          assert(new Set(media.frames_base64).size>1,'No movement in sampled frames');
        }
        if (exportDir) fs.writeFileSync(path.join(exportDir,`codex-${mode}.json`),JSON.stringify(media));
      }
      console.log('PASS ChatGPT via Codex: audio, silent frames and eight-second combined clip; provider switch discards preview');
      await configure(caps);
      await begin('both');
      await music.waitForFunction(()=>tracks.some(t=>t.readyState==='live'));
      await configure({...caps,model:'another-model'});
      await phase('hidden');
      await release();
      assert.equal(await toggle.count(),0);
      await configure(caps);
      await begin('audio');
      await music.waitForFunction(()=>tracks.some(t=>t.readyState==='live'));
      await page.evaluate(()=>window.currentContext='chat-2');
      await phase('hidden');
      await release();
      await page.evaluate(()=>window.currentContext='chat-1');
      await configure(caps);
      await begin('both');
      await music.waitForFunction(()=>tracks.some(t=>t.readyState==='live'));
      await page.evaluate(()=>Alpine.store('strudelStudio').cleanup());
      assert.equal(await page.locator('iframe').count(),0);
      assert.equal(await page.evaluate(()=>uploads.length),8);
      assert.equal(await page.evaluate(()=>sent.length),1);
      console.log('PASS model change, context change and close; no unsolicited uploads, mic, display or camera');
      assert.deepEqual(pageErrors,[]);
      assert.deepEqual(await page.evaluate(()=>errors),[]);
      if (exportDir) console.log('Synthetic fixtures:',exportDir);
    } catch(error) {
      console.error('Browser diagnostics:',pageErrors.slice(0,3),await page.evaluate(()=>errors.slice(0,3)));
      throw error;
    }
  } finally { await browser.close(); }
}
main().catch(error=>{ console.error(error); process.exitCode=1; });
