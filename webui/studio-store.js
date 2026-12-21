import { createStore } from '/js/AlpineStore.js';
import { callJsonApi } from '/js/api.js';
import { getNamespacedClient } from '/js/websocket.js';
import { toastFrontendError, toastFrontendSuccess, toastFrontendInfo } from '/components/notifications/notification-store.js';
import { createStudioFrame } from './frame.js?v=3';
import { createAstraShare } from './astra-share.js?v=4';
import { renderSafeMarkdown } from '/js/safe-markdown.js';
import { store as messageQueue } from '/components/chat/message-queue/message-queue-store.js';
import { store as chats } from '/components/sidebar/chats/chats-store.js';
import { starters, snippets, asAsset, importManifest } from './library.js?v=2';

let runtime, panel, timer, syncing, syncAgain = false, dirty = false, bootController, lifecycle=0;
let receipts = [], requestSequence = 0, processed = new Map(), pending = new Map();
let mounting, tearingDown, disposed = false, canvasWatcher, lastRecovery=0, lastRecording;
const preferences=(()=>{try{return JSON.parse(localStorage.getItem('strudel-studio-preferences')||'{}')}catch{return {}}})();
const socket = getNamespacedClient('/ws');
socket.addHandlers(['ws_webui']);
const PLUGIN = '/plugins/strudel_studio/studio';
const errorText = e => e?.message || String(e);
const notify = e => toastFrontendError(errorText(e), 'Strudel Studio');

async function api(action, data = {}) {
  const response = await callJsonApi(PLUGIN, { action, context: store.context, token: store.session?.token, ...data });
  if (response?.ok === false || response?.error) throw Error(response.error || 'Studio request failed');
  return response;
}
async function startFrame(host) {
  const controller=new AbortController();bootController?.abort();bootController=controller;
  try {runtime=await createStudioFrame(host,receive,{signal:controller.signal});}
  finally {if(bootController===controller)bootController=null;}
}
function owner() { return {context:store.context,token:store.session?.token,piece:store.piece}; }
function sameOwner(value) { return value.context===store.context&&value.token===store.session?.token&&value.piece===store.piece&&!disposed; }
function requireOwner(value) { if(!sameOwner(value))throw Error('The studio or piece changed during import. Choose the sample again in the intended piece.'); }
function request(action, data = {}) {
  if (!runtime) return Promise.reject(Error('Studio is not open'));
  const id = `ui-${++requestSequence}`;
  return new Promise((resolve, reject) => {
    const timeout = setTimeout(() => { pending.delete(id); reject(Error('Studio did not respond. Use Panic to restore the editor.')); }, 8000);
    pending.set(id, { resolve, reject, timeout });
    try { runtime.send(JSON.parse(JSON.stringify({ ...data, id, action }))); } catch(e) { clearTimeout(timeout);pending.delete(id);reject(e); }
  });
}
function receive(message) {
  if (!message || typeof message !== 'object') return;
  if (message.type === 'error') { store.diagnostic = message.message; notify(Error(message.message)); return; }
  if (message.type === 'ask') { store.askSelection(); return; }
  if (message.type === 'recording') { lastRecording={buffer:message.buffer,piece:store.piece};store.hasRecording=true;download(message.buffer, 'audio/wav', `${store.title || 'Strudel'}-${Date.now()}.wav`); store.recording = false; store.recordingInfo = message.info; return; }
  if (message.type === 'telemetry') { store.cycle = message.cycle; store.peak = message.peak; store.recording = message.recording; return; }
  if (message.type === 'state' && store.loaded) {
    const previous = store.code;
    for (const k of ['code', 'revision', 'evaluatedRevision', 'selection', 'playing', 'unlocked', 'sounds', 'voices', 'recording', 'recordingInfo', 'draftTempo', 'cps', 'capabilities', 'queuedScene']) {
      if (k in message) store[k] = message[k];
    }
    if (!store.playing && store.astra.format?.audio) store.astra.cancelRecording();
    store.diagnostic = message.error || '';
    if(message.masterGain!=null)store.volume=message.masterGain;
    if(message.visualMode)store.visualMode=message.visualMode;
    if (previous !== store.code) { dirty = true; store.saveState = 'Saving draft';
      try{localStorage.setItem('strudel-studio-draft:'+store.context+':'+store.piece,JSON.stringify({code:store.code,revision:store.revision}));}catch{}
    }
    const cpm=message.draftTempo?.cpm??(message.cps>0?message.cps*60:null);if(cpm)store.bpm=Math.round(cpm*store.beatsPerCycle*100)/100;
  }
  if (message.type === 'result') {
    const waiting = pending.get(message.id);
    if (!waiting) return;
    clearTimeout(waiting.timeout); pending.delete(message.id);
    message.ok ? waiting.resolve(message.result) : waiting.reject(Error(message.error));
  }
}
function download(data, type, filename) {
  const blob = new Blob([data], { type });
  const url = URL.createObjectURL(blob);
  const a = document.createElement('a'); a.href = url; a.download = filename.replace(/[/\\]/g, '-'); a.click();
  setTimeout(() => URL.revokeObjectURL(url), 10000);
}
function statePayload() {
  return {...Object.fromEntries(['code', 'revision', 'evaluatedRevision', 'selection', 'playing', 'unlocked', 'diagnostic', 'sounds', 'voices', 'recording', 'recordingInfo', 'draftTempo', 'cps', 'capabilities', 'queuedScene'].map(k => [k === 'diagnostic' ? 'error' : k, store[k]])),masterGain:store.volume,visualMode:store.visualMode,preferences:{theme:store.theme,fontSize:store.fontSize,wrap:store.wrap},workspace:{library:store.showLibrary?store.libraryTab:null,chat:store.showChat,settings:store.showSettings}};
}
async function applyQueued(commands) {
  for (const cmd of commands || []) {
    if (cmd.epoch !== store.session?.epoch || cmd.piece !== store.piece) continue;
    if (processed.has(cmd.id)) { receipts.push(processed.get(cmd.id)); continue; }
    let receipt;
    try {
      if (!Number.isFinite(cmd.expires_at) || Date.now() / 1000 > cmd.expires_at) throw Error('Studio command expired; read the current state before retrying.');
      let result, playbackError='';
      if(cmd.action==='open') {
        store.astra.discard();
        await request('stop');
        const opened=await api('activate',{piece:cmd.target,command_id:cmd.id});
        store.session=opened.session;store.pieces=opened.pieces;
        await store.installDocument(opened.document);store.liveAssist=false;
        result=await request('read');
      } else if(cmd.action==='refresh_assets') {
        store.assets=(await api('read')).assets;await store.loadAssets();result=await request('read');
      } else if(cmd.action==='keep_recording') {
        await store.keepRecording(cmd.name);result=await request('read');
      } else if(cmd.action==='import_samples') {
        const target=owner();
        const keepalive=setInterval(()=>void api('tick',{...target,state:statePayload()}).catch(()=>{}),4000);
        store.importing=true;
        try {const assets=await importManifest(cmd.url);await store.installImported(assets,target);result=await request('read');}
        finally {clearInterval(keepalive);store.importing=false;}
      } else if(cmd.action==='preferences') {
        if(['light','dark'].includes(cmd.theme))store.theme=cmd.theme;
        if(cmd.fontSize!=null)store.fontSize=Math.max(12,Math.min(24,Number(cmd.fontSize)||15));
        if(typeof cmd.wrap==='boolean')store.wrap=cmd.wrap;
        await store.setPreferences();result=await request('read');
      } else if(cmd.action==='workspace') {
        if(['pieces','sounds','scenes','help','koala'].includes(cmd.panel)){store.showLibrary=true;store.libraryTab=cmd.panel;if(panel?.clientWidth<1050)store.showChat=false;}
        else if(cmd.panel==='chat'){store.showChat=true;if(panel?.clientWidth<1050)store.showLibrary=false;}
        else if(cmd.panel==='editor'){store.showChat=false;store.showLibrary=false;store.showSettings=false;}
        else if(cmd.panel==='settings')store.showSettings=true;
        else throw Error('Choose pieces, sounds, scenes, help, koala, chat, editor or settings');
        if(typeof cmd.query==='string'){store.query=cmd.query;store.helpQuery=cmd.query;}
        result=await request('read');
      } else if(cmd.action==='panic') {
        await store.panic(true);result=await request('read');
      } else if(cmd.action==='download') {
        if(cmd.format==='code')download(store.code,'text/plain',`${store.title}.strudel`);
        else {const exported=await api('export');download(JSON.stringify({format:'strudel-studio',version:1,document:exported.document}),'application/json',`${store.title}.strudel.json`);}
        result=await request('read');
      } else if(cmd.action==='live_assist') {
        await store.changeLiveAssist(cmd.enabled===true);result=await request('read');
      } else {result = await request(cmd.action, cmd);if(cmd.action==='tempo'){store.beatsPerCycle=cmd.beatsPerCycle;store.bpm=cmd.bpm;}}
      if (cmd.action === 'apply_patch') {
        store.changeSummary = 'Agent Zero updated your code';
        if (cmd.live_assist && store.liveAssist) {
          try {result=await request('evaluate',{revision:result.revision});store.changeSummary='Agent Zero updated and played your code';}
          catch(e){playbackError=errorText(e);notify(Error('The edit was applied, but auto-play failed: '+playbackError));}
        }
      }
      receipt = { id: cmd.id, ok: true, result: { piece:store.piece, revision: result.revision, evaluatedRevision: result.evaluatedRevision, playing: result.playing, unlocked: result.unlocked, recording: result.recording, recordingInfo:result.recordingInfo, voices:result.voices, assets:store.assets, masterGain:result.masterGain,visualMode:result.visualMode,preferences:{theme:store.theme,fontSize:store.fontSize,wrap:store.wrap},workspace:statePayload().workspace,live_assist:store.liveAssist,playback_error:playbackError,error: result.error } };
    } catch(e) { receipt = { id: cmd.id, ok: false, error: errorText(e) }; notify(e); }
    processed.set(cmd.id, receipt);
    if (processed.size > 100) processed.delete(processed.keys().next().value);
    receipts.push(receipt); dirty = true;
  }
}
export async function sync() {
  if (!store.loaded || !store.session || disposed) return;
  if (syncing) { syncAgain = true; return syncing; }
  syncing = (async () => {
    do {
      syncAgain = false;
      const sentReceipts = receipts.splice(0);
      const snapshot = statePayload(), target = owner();
      try {
        const response = await api('tick', { state: snapshot, receipts: sentReceipts, chat: store.showChat });
        store.connected = !!runtime && store.loaded;
        if (sameOwner(target)) store.astra.update(store.connected && globalThis.getContext?.() === target.context ? response.astra : null);
        if (snapshot.code === store.code) { dirty = false; store.saveState = 'Draft saved'; }
        if (response.logs) {
          const list = panel?.querySelector('.studio-conversation');
          const pinned = !list || list.scrollHeight-list.scrollTop-list.clientHeight < 60;
          store.messages = response.logs.filter(x=>['user','response','error'].includes(x.type)).slice(-40).map(x=>{
            const content=String(x.content||'').slice(0,18000);
            const old=store.messages.find(m=>m.id===x.id&&m.content===content);
            return old || {...x,content,html:renderSafeMarkdown(content)};
          });
          if(pinned) requestAnimationFrame(()=>{if(list)list.scrollTop=list.scrollHeight;});
        }
        store.progress = response.progress || '';
        const meta=response.document_meta;
        if(meta?.piece===store.piece&&JSON.stringify(meta)!==store.documentMeta){
          const document=await api('read');
          if(store.title===store.savedTitle)store.title=document.title;
          store.savedTitle=document.title;store.savedCode=document.saved_code;store.snapshots=document.snapshots;store.assets=document.assets;
          store.documentMeta=JSON.stringify(meta);
        }
        await applyQueued(response.commands);
        if (receipts.length) syncAgain = true;
      } catch(e) {
        if (sameOwner(target)) store.astra.update(null);
        receipts.unshift(...sentReceipts); store.connected = false; store.saveState = 'Draft on this device';
        if (/disabled|no longer controls|controller|STUDIO_UNAVAILABLE/.test(errorText(e))) { await request('stop').catch(()=>{}); store.loaded = false; notify(e); }
        else if (!store.connectionError) { store.connectionError = errorText(e); notify(e); }
        break;
      }
    } while (syncAgain && !disposed);
  })();
  try { await syncing; } finally { syncing = null; }
}

export const store = createStore('strudelStudio', {
  loading: true, loaded: false, connected: false, context: '', session: null, piece: '', title: '', code: '', savedCode: '',
  revision: 0, evaluatedRevision: null, selection: { from: 0, to: 0 }, playing: false, unlocked: false,
  sounds: [], voices: [], assets: [], capabilities: {}, messages: [], pieces: [], snapshots: [], starters, snippets, reference:[], referenceStatus:'idle', helpQuery:'', helpEntry:null, scenePreview:null, queuedScene:null,
  favorites:preferences.favorites||[], theme:preferences.theme||'dark',fontSize:preferences.fontSize||15,wrap:preferences.wrap??true,showSettings:false, sampleName:'',manifestUrl:'', importing:false,
  diagnostic: '', connectionError: '', saveState: '', changeSummary: '', progress: '',
  showLibrary: false, libraryTab: 'pieces', showChat: true, query: '', question: '', liveAssist: false,
  draftTempo:{editable:true,cpm:28}, bpm: 112, beatsPerCycle: 4, volume: .7, cycle: 0, peak: 0, recording: false, recordingCycles: 8, recordingInfo: null, hasRecording:false,
  sceneName: '', busy: false,
  astra: createAstraShare({endpoint:PLUGIN,owner,sameOwner,getPort:()=>runtime?.clipPort,
    getPreview:()=>panel?.querySelector('.studio-clip :is(video,audio)')}),
  get queuedMessages() { return globalThis.getContext?.()===this.context ? messageQueue.allItems : []; },
  get sendLabel() { return globalThis.getContext?.()===this.context && (chats.selectedContext?.running || messageQueue.hasQueue) ? 'Queue' : 'Send'; },
  get selected() { return this.selection && this.selection.to > this.selection.from; },
  get filteredSounds() { return this.sounds.filter(s => s.includes(this.query.toLowerCase())).slice(0,120); },
  get helpResults() { const q=this.helpQuery.toLowerCase();return this.reference.filter(x=>x.name.toLowerCase().includes(q)||x.description.toLowerCase().includes(q)).slice(0,40); },
  get dirty() { return this.code !== this.savedCode; },
  init() {},
  async mount(element) {
    if(tearingDown)await tearingDown;
    if(!element.isConnected)return;
    if (runtime && panel === element && this.loaded) return;
    if(runtime)await this.cleanup();
    if (mounting) {await mounting.catch(()=>{});return this.mount(element);}
    panel = element; disposed = false;
    mounting = this.start(element);
    try { await mounting; } catch(e) { this.loading = false;if(e.name!=='AbortError')notify(e); } finally { mounting = null; }
  },
  async start(element, takeover = false) {
    const generation=++lifecycle;disposed=false;this.loading = true; this.loaded = false;
    this.context = globalThis.getContext?.() || '';
    if (!this.context) {
      const chat = await callJsonApi('/chat_create', { project_name: '' });
      this.context = chat.ctxid; globalThis.setContext?.(this.context);
    }
    const client = this.client || (performance.getEntriesByType('navigation')[0]?.type==='reload' && sessionStorage.getItem('strudel-studio-client')) || crypto.randomUUID();
    this.client=client;
    sessionStorage.setItem('strudel-studio-client',client);
    const context=this.context;
    const opened = await api('connect', { client, takeover });
    if(generation!==lifecycle||!element.isConnected){await callJsonApi(PLUGIN,{action:'close',context,token:opened.session.token}).catch(()=>{});return;}
    this.session = opened.session; this.pieces = opened.pieces;
    this.liveAssist=false;await api('live_assist',{enabled:false});
    if(generation!==lifecycle||!element.isConnected)return;
    await startFrame(element.querySelector('.studio-frame-host'));
    await this.installDocument(opened.document);
    if (generation === lifecycle && globalThis.getContext?.() === context) this.astra.update(opened.astra);
    if(!this.reference.length)void this.loadReference();
    if(!canvasWatcher)canvasWatcher=setInterval(()=>{
      if (globalThis.getContext?.() !== this.context) this.astra.update(null);
      const canvas=globalThis.Alpine?.store('rightCanvas');
      if(this.loaded&&canvas&&!canvas.isOpen&&!canvas.isDetached&&!canvas._modalOpening)void this.cleanup(null,true);
    },500);
    this.loading = false;
    await socket.request('strudel_studio_subscribe', { context: this.context, token: this.session.token }, { timeoutMs: 3000 }).catch(()=>{});
    await sync(); clearInterval(timer);
    timer = setInterval(() => { void sync(); }, 1200);
  },
  async installDocument(doc) {
    this.astra.update(null);
    this.loaded = false;
    lastRecording=null;this.hasRecording=false;
    this.piece = doc.id; this.title = doc.title; this.code = doc.code; this.revision = doc.revision;
    this.savedTitle=doc.title;this.documentMeta='';
    this.savedCode = doc.saved_code; this.snapshots = doc.snapshots || [];this.assets=doc.assets||[];
    try{const draft=JSON.parse(localStorage.getItem('strudel-studio-draft:'+this.context+':'+this.piece)||'null');if(draft&&draft.revision>this.revision){this.code=draft.code;this.revision=draft.revision;}}catch{}
    await request('load', { code: this.code, revision: this.revision });
    await this.loadAssets();await this.setPreferences();
    this.loaded = true;
    const state = await request('read'); receive({ type: 'state', ...state });
    this.saveState = 'Draft saved'; this.connectionError = '';this.scenePreview=null;
  },
  async action(action, data = {}) {
    try { const result = await request(action, { revision: this.revision, ...data }); await sync(); return result; }
    catch(e) { notify(e); return null; }
  },
  async play() { await this.action('evaluate'); },
  async stop() { this.astra.cancelRecording(); await this.action('stop'); },
  async panic(fromAgent=false) {
    this.astra.update(null);
    try {
    this.liveAssist=false;await api('live_assist',{enabled:false}).catch(()=>{});
    runtime?.close(); runtime = null; clearInterval(timer);
    for (const item of pending.values()) { clearTimeout(item.timeout); item.reject(Error('Studio was reset')); }
    pending.clear(); this.playing = false; this.unlocked = false;
    const draft = { id: this.piece, title: this.title, code: this.code, revision: this.revision, saved_code: this.savedCode, snapshots: this.snapshots, assets: this.assets };
    this.loaded=false;
    await startFrame(panel?.querySelector('.studio-frame-host'));
    await this.installDocument(draft); timer = setInterval(()=>void sync(),1200);
    toastFrontendInfo('Audio stopped. Your draft is preserved.', 'Strudel Studio');
    }catch(e){this.loaded=false;this.connected=false;this.loading=false;if(fromAgent)throw e;notify(e);}
  },
  async save() {
    try { await sync(); const r = await api('save', { revision: this.revision, title: this.title }); this.savedCode = r.document.saved_code; toastFrontendSuccess('Piece saved', 'Strudel Studio'); await this.refreshPieces(); }
    catch(e) { notify(e); }
  },
  async refreshPieces() { this.pieces = (await api('list')).pieces; },
  async newPiece(code, title = 'Untitled piece') {
    try { await sync(); const r = await api('create', { title, ...(code != null ? {code} : {}) }); await this.openPiece(r.document.id); }
    catch(e) { notify(e); }
  },
  async openPiece(id) {
    this.astra.discard();
    try {
      await sync(); await request('stop');
      const r = await api('activate', { piece: id });
      this.session = r.session; this.pieces = r.pieces; processed.clear(); receipts=[];
      await this.installDocument(r.document); this.liveAssist = false;
      await socket.request('strudel_studio_subscribe', { context:this.context,token:this.session.token },{timeoutMs:3000}).catch(()=>{});
    } catch(e) { notify(e); }
  },
  async duplicate() { try { await sync(); const r = await api('duplicate'); await this.openPiece(r.document.id); } catch(e) { notify(e); } },
  async deletePiece() {
    if(!confirm(`Delete “${this.title}” and its snapshots and samples? Export first to keep a copy.`))return;
    try {
      await sync();const original=await api('read');
      let next=this.pieces.find(p=>p.id!==this.piece)?.id;
      if(!next)next=(await api('create',{title:'Untitled piece',code:''})).document.id;
      await this.openPiece(next);
      const result=await api('delete',{piece:original.id,revision:original.revision,confirm_title:original.title});this.pieces=result.pieces;
      localStorage.removeItem('strudel-studio-draft:'+this.context+':'+original.id);
      toastFrontendSuccess('Piece deleted','Strudel Studio');
    }catch(e){notify(e);}
  },
  async snapshot() { try { await sync(); const r = await api('snapshot', {title:this.sceneName || `Scene ${this.snapshots.length+1}`}); this.snapshots=r.document.snapshots; this.sceneName=''; } catch(e) {notify(e);} },
  async restore(scene) {
    await this.action('apply_patch', {changes:[{from:0,to:this.code.length,insert:scene.code}]});this.scenePreview=null;
    this.changeSummary = `Restored ${scene.title}`;
  },
  async exportCode() { download(this.code, 'text/plain', `${this.title || 'Untitled'}.strudel`); },
  async exportProject() { try { await sync(); const r=await api('export'); download(JSON.stringify({format:'strudel-studio',version:1,document:r.document},null,2),'application/json',`${this.title}.strudel.json`); } catch(e){notify(e);} },
  async importPiece(event) {
    const file=event.target.files?.[0]; if(!file)return;
    try {
      if(file.size>48*1024*1024)throw Error('Project imports must be smaller than 48 MB');
      const data=await file.text();
      if(file.name.endsWith('.json')) {const obj=JSON.parse(data);if(obj.format!=='strudel-studio'||typeof obj.document?.code!=='string')throw Error('This is not a Strudel Studio project');const r=await api('import',{document:obj.document});await this.openPiece(r.document.id);}
      else await this.newPiece(data,file.name.replace(/\.strudel$/,''));
    } catch(e){notify(e);} finally {event.target.value='';}
  },
  toggleLibrary() { this.showLibrary=!this.showLibrary;if(this.showLibrary&&panel?.clientWidth<1050)this.showChat=false; },
  toggleChat() { this.showChat=!this.showChat;if(this.showChat&&panel?.clientWidth<1050)this.showLibrary=false; },
  askSelection() { this.showChat=true;if(panel?.clientWidth<1050)this.showLibrary=false; queueMicrotask(()=>panel?.querySelector('.studio-question')?.focus()); },
  async ask(event) {
    // A clip needs a deliberate Send clip activation, not a textarea Enter or a synthetic submit.
    if (this.astra.attached && !event?.isTrusted) return;
    if (!this.question.trim() || this.busy || this.astra.blocksSend) return;
    const attachment = this.astra.attached ? this.astra.id : null, question = this.question.trim();
    this.busy = true;
    try {
      if (globalThis.getContext?.() !== this.context) throw Error('Return to the studio’s chat before sending, or reopen the studio in the selected chat.');
      const latest=await request('read'); receive({type:'state',...latest}); await sync();
      if (attachment !== null) {
        if (await this.astra.send(this,attachment,question) && question === this.question.trim()) this.question = '';
        return;
      }
      const queued=this.sendLabel==='Queue';
      const {sendMessage}=await import('/index.js');
      const sent=await sendMessage({ message:this.question.trim(), context:this.context, attachments:[], preserveInput:true });
      if(sent!==false){this.question='';if(queued)toastFrontendInfo('Message queued. Use Send now to deliver it during the current task.','Strudel Studio');}
    }catch(e){notify(e);}finally{this.busy=false;}
  },
  async sendQueued() {
    if(globalThis.getContext?.()!==this.context)return;
    await messageQueue.sendAll();
  },
  async removeQueued(id) {
    if(globalThis.getContext?.()!==this.context)return;
    await messageQueue.removeItem(id);
  },
  async changeLiveAssist(enabled) {
    if(enabled&&!this.unlocked)throw Error('Enable audio in the editor before turning on Auto-play edits.');
    const result=await api('live_assist',{enabled});this.liveAssist=result.enabled;
  },
  async setLiveAssist(enabled) {try{await this.changeLiveAssist(enabled);}catch(e){notify(e);}},
  async setTempo() { await this.action('tempo',{bpm:Number(this.bpm),beatsPerCycle:Number(this.beatsPerCycle)}); },
  async setLevel() { await this.action('level',{value:Number(this.volume)}); },
  async record() { await this.action('record',{operation:this.recording?'stop':'start',cycles:Number(this.recordingCycles)}); },
  async setPreferences() {
    localStorage.setItem('strudel-studio-preferences',JSON.stringify({theme:this.theme,fontSize:this.fontSize,wrap:this.wrap,favorites:this.favorites}));
    if(panel)panel.dataset.theme=this.theme;
    if(runtime)await request('preferences',{theme:this.theme,fontSize:this.fontSize,wrap:this.wrap});
  },
  favorite(item) {const i=this.favorites.indexOf(item.title);if(i<0)this.favorites.push(item.title);else this.favorites.splice(i,1);void this.setPreferences();},
  async insertCode(code) {
    const latest=await request('read');receive({type:'state',...latest});
    await this.action('apply_patch',{changes:[{from:this.selection.from,to:this.selection.to,insert:code}]});
  },
  async loadReference() {
    if(this.referenceStatus==='loading')return;
    this.referenceStatus='loading';
    try {
      const response=await fetch('/plugins/strudel_studio/webui/reference.json');
      if(!response.ok)throw Error('Function help could not load. Use Retry function help in the Help tab.');
      const data=await response.json();
      if(!Array.isArray(data)||!data.every(x=>x&&typeof x.name==='string'&&typeof x.description==='string'))throw Error('Function help has an invalid format. Retry or reinstall the plugin.');
      this.reference=data;this.referenceStatus='ready';
    }catch(e){this.referenceStatus='error';notify(e);}
  },
  async installImported(assets,target) {
    requireOwner(target);
    const result=await api('assets',{...target,assets});
    if(!sameOwner(target))throw Error('Samples were saved to the original piece. Reopen it to use them.');
    this.assets=result.document.assets;await this.loadAssets();
  },
  async loadAssets() {
    if(!this.assets.length)return;
    const target=owner();
    const r=await api('export',target);requireOwner(target);
    const samples=Object.fromEntries((r.document.assets||[]).map(a=>[a.name,`data:${a.mime};base64,${a.data}`]));
    await request('samples',{samples});
  },
  async uploadSamples(event) {
    const files=Array.from(event.target.files||[]);if(!files.length||this.importing)return;this.importing=true;const target=owner();
    try {
      const assets=await Promise.all(files.map(f=>asAsset(f,(files.length===1&&this.sampleName?this.sampleName:f.name.replace(/\.[^.]+$/,'')).toLowerCase().replace(/[^a-z0-9_]/g,'_').replace(/^[^a-z]+/,'sample_').slice(0,64))));
      await this.installImported(assets,target);this.sampleName='';toastFrontendSuccess('Samples loaded','Strudel Studio');
    }catch(e){notify(e);}finally{this.importing=false;event.target.value='';}
  },
  async loadManifest() {
    if(!this.manifestUrl||this.importing)return;this.importing=true;const target=owner();
    try{const assets=await importManifest(this.manifestUrl);await this.installImported(assets,target);this.manifestUrl='';toastFrontendSuccess('Sample bank loaded','Strudel Studio');}catch(e){notify(e);}finally{this.importing=false;}
  },
  async keepRecording(name) {
    const take=lastRecording,target=owner();
    if(!take||take.piece!==this.piece)throw Error('Record a take in this piece first.');
    const asset=await asAsset(new Blob([take.buffer],{type:'audio/wav'}),name||`take_${Date.now()}`,'Strudel Studio master recording');
    if(take.piece!==this.piece)throw Error('The piece changed before the recording was saved.');
    await this.installImported([asset],target);
    return asset.name;
  },
  async keepTake() {try{await this.keepRecording();toastFrontendSuccess('Recording added to Sounds','Strudel Studio');}catch(e){notify(e);}},
  askKoala(asset) {
    this.showChat=true;if(panel?.clientWidth<1050)this.showLibrary=false;
    this.question=asset?`Load the koala-sampler skill. Send the studio sample ${JSON.stringify(asset.name)} (asset ${asset.id}) to Koala, inspect the app, and import it into a confirmed empty pad. Preserve existing music.`:'Load the koala-sampler skill and help me work with Koala on my connected computer. Inspect its current state first and preserve existing music.';
    this.askSelection();
  },
  async queueScene(scene) { await this.action('scene',{code:scene.code}); },
  diffScene(scene) {
    const a=this.code.split('\n'),b=scene.code.split('\n');let start=0,end=0;while(start<a.length&&start<b.length&&a[start]===b[start])start++;while(end<a.length-start&&end<b.length-start&&a[a.length-1-end]===b[b.length-1-end])end++;
    return a.slice(start,a.length-end).map(x=>'− '+x).concat(b.slice(start,b.length-end).map(x=>'+ '+x)).join('\n')||'Identical to the current code';
  },
  async reconnect(takeover=false) { try {this.astra.update(null);runtime?.close();runtime=null;clearInterval(timer);await this.start(panel,takeover);}catch(e){this.loading=false;notify(e);} },
  async insertSound(sound) {
    const latest=await request('read');receive({type:'state',...latest});
    await this.action('apply_patch',{changes:[{from:this.selection.from,to:this.selection.to,insert:`s(${JSON.stringify(sound)})`}]});
  },
  async cleanup(element, unmount=false) {
    if(element && element!==panel)return;
    if(tearingDown)return tearingDown;
    if(disposed && !runtime && !panel)return;
    this.astra.update(null);
    lifecycle++;bootController?.abort();disposed=true;clearInterval(timer);clearInterval(canvasWatcher);canvasWatcher=null;
    this.loaded=false;this.playing=false;this.connected=false;this.loading=false;
    const stopping=request('stop').catch(()=>{}),closingRuntime=runtime;
    runtime=null;panel=null;
    if(unmount)globalThis.Alpine?.store('rightCanvas')?.markSurfaceUnmounted('strudel_studio');
    tearingDown=(async()=>{
      try {await Promise.race([stopping,new Promise(resolve=>setTimeout(resolve,300))]);await api('close').catch(()=>{});}
      finally {closingRuntime?.close();for(const item of pending.values()){clearTimeout(item.timeout);item.reject(Error('Studio closed'));}pending.clear();}
    })();
    try{await tearingDown;}finally{tearingDown=null;}
  }
});
