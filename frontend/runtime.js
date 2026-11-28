import * as core from '@strudel/core';
import * as mini from '@strudel/mini';
import * as tonal from '@strudel/tonal';
import * as audio from '@strudel/webaudio';
import * as draw from '@strudel/draw';
import * as cm from '@strudel/codemirror';
import { transpiler } from '@strudel/transpiler';
import { EditorView, keymap } from '@codemirror/view';
import { StateEffect, Transaction } from '@codemirror/state';
import { undo, redo, isolateHistory } from '@codemirror/commands';
import { searchKeymap, search } from '@codemirror/search';
import starterSamples from './starter-samples.json';
import { inspectTempo, tempoChange } from './tempo.js';

let port, mirror, revision = 0, evaluatedRevision = null, unlocked = false;
let error = '', changing = false;
let analyser, master, recording, recorderReady, muted = new Set(), solo = '', levels = {}, currentVoices = [], peak = 0;
let baseSounds = {}, recordingInfo = null, tempoCode, tempoInfo, masterLevel=.7, evaluatingVoices=[];
function draftTempo(){if(tempoCode!==mirror?.code){tempoCode=mirror?.code;tempoInfo=inspectTempo(tempoCode||'');}return tempoInfo;}
let queuedScene = null, visualMode = 'scope', lastPaint = 0;
const capabilities = { audioWorklet: false, midi: false, midiReason: 'MIDI device access is unavailable in the isolated music frame.', hydra: false, hydraReason: 'Hydra requires an additional bundled visual engine; remote script loading is blocked.', kabelsalat:false, kabelsalatReason:'The optional KabelSalat engine is excluded pending upstream license clarification.', recording: false };
const send = (type, data = {}) => port?.postMessage({ type, ...data });
const state = () => ({ code: mirror?.code || '', revision, evaluatedRevision,
  selection: mirror ? { from: mirror.editor.state.selection.main.from, to: mirror.editor.state.selection.main.to } : null,
  playing: !!mirror?.repl.state.started, unlocked, error: error || mirror?.repl.state.error?.message || '', queuedScene:queuedScene?.at??null,
  sounds: Object.keys(audio.soundMap.get()).sort(), voices: currentVoices.map(name => ({name, muted:muted.has(name), solo:solo===name, level:levels[name]??1})),
  recording: !!recording, recordingInfo, masterGain:masterLevel, visualMode, draftTempo:draftTempo(), cps:mirror?.repl.scheduler.cps, capabilities });
async function unlock() {
  await audio.initAudio();
  await audio.loadWorklets();
  await audio.getAudioContext().resume();
  unlocked = audio.getAudioContext().state === 'running';
  if (!unlocked) throw Error('Click Enable audio inside the editor first.');
  document.getElementById('unlock').hidden = true;
  capabilities.audioWorklet = true;
  master = audio.getSuperdoughAudioController().output.destinationGain;
  master.gain.value = masterLevel;
  if (!analyser) { analyser = audio.getAudioContext().createAnalyser(); analyser.fftSize=1024; master.connect(analyser); }
  capabilities.recording = true;
}
async function evaluate() {
  if (!unlocked) throw Error('Click Enable audio inside the editor first.');
  error = '';
  await mirror.evaluate();
  if (mirror.repl.state.evalError) throw mirror.repl.state.evalError;
  evaluatedRevision = revision;
  send('state', state());
}
function wav(chunks, sampleRate) {
  const frames = chunks.reduce((n,c)=>n+c[0].length,0);
  const buffer=new ArrayBuffer(44+frames*4), v=new DataView(buffer);
  const label=(offset,str)=>[...str].forEach((c,i)=>v.setUint8(offset+i,c.charCodeAt(0)));
  label(0,'RIFF');v.setUint32(4,36+frames*4,true);label(8,'WAVE');label(12,'fmt ');v.setUint32(16,16,true);v.setUint16(20,1,true);v.setUint16(22,2,true);v.setUint32(24,sampleRate,true);v.setUint32(28,sampleRate*4,true);v.setUint16(32,4,true);v.setUint16(34,16,true);label(36,'data');v.setUint32(40,frames*4,true);
  let offset=44,max=0,clipped=0;
  for(const c of chunks)for(let i=0;i<c[0].length;i++)for(let channel=0;channel<2;channel++){
    const s=(c[channel]||c[0])[i];max=Math.max(max,Math.abs(s));if(Math.abs(s)>1)clipped++;
    v.setInt16(offset,Math.max(-1,Math.min(1,s))*(s<0?32768:32767),true);offset+=2;
  }
  return {buffer,info:{seconds:frames/sampleRate,sampleRate,peak:max,clippedSamples:clipped}};
}
async function startRecording(cycles=0) {
  if(!unlocked||!master)throw Error('Enable audio before recording');
  if(recording)throw Error('A recording is already running');
  cycles=Number(cycles)||0;if(!Number.isInteger(cycles)||cycles<0||cycles>256)throw Error('Use 0–256 whole cycles for a recording');
  recordingInfo=null;
  if(!recorderReady){
    const code=`class Capture extends AudioWorkletProcessor { constructor(options){super();this.frames=0;this.limit=options.processorOptions.maxFrames;this.active=true;this.port.onmessage=e=>{if(e.data==='stop'){this.active=false;this.port.postMessage({stopped:true});}}} process(inputs){if(this.active&&inputs[0]?.[0]){const count=this.limit?Math.min(inputs[0][0].length,this.limit-this.frames):inputs[0][0].length;const a=inputs[0].map(x=>x.slice(0,count));this.frames+=count;this.port.postMessage({channels:a},a.map(x=>x.buffer));if(this.limit&&this.frames>=this.limit){this.active=false;this.port.postMessage({stopped:true});}}return true;} } registerProcessor('studio-capture',Capture);`;
    const url=URL.createObjectURL(new Blob([code],{type:'text/javascript'}));
    try{await audio.getAudioContext().audioWorklet.addModule(url);recorderReady=true;}finally{URL.revokeObjectURL(url);}
  }
  const ctx=audio.getAudioContext(), seconds=cycles?Math.min(600,cycles/Math.max(.01,mirror.repl.scheduler.cps)):600;
  const node=new AudioWorkletNode(ctx,'studio-capture',{numberOfInputs:1,numberOfOutputs:1,outputChannelCount:[2],processorOptions:{maxFrames:Math.round(seconds*ctx.sampleRate)}});
  const silent=ctx.createGain();silent.gain.value=0;master.connect(node);node.connect(silent);silent.connect(ctx.destination);
  const startCycle=Number(mirror.repl.scheduler.now());
  let resolveFinished;const finished=new Promise(resolve=>{resolveFinished=resolve;});
  recording={node,silent,finished,resolveFinished,chunks:[],started:ctx.currentTime,startCycle,cycles:Math.max(0,Math.min(256,Number(cycles)||0)),stopping:false};
  node.port.onmessage=({data})=>{if(!recording)return;if(data.channels)recording.chunks.push(data.channels);if(data.stopped)finishRecording();};
  send('state',state());
}
function stopRecording(){const r=recording;if(!r)return Promise.resolve();if(!r.stopping){r.stopping=true;r.node.port.postMessage('stop');}return r.finished;}
function finishRecording(){
  const r=recording;if(!r)return;recording=null;master.disconnect(r.node);r.node.disconnect();r.silent.disconnect();r.node.port.close();
  const output=wav(r.chunks,audio.getAudioContext().sampleRate);recordingInfo=output.info;r.resolveFinished(output.info);port?.postMessage({type:'recording',...output},[output.buffer]);send('state',state());
}
function paint(time){
  requestAnimationFrame(paint);if(time-lastPaint<80)return;lastPaint=time;
  const canvas=document.getElementById('scope');if(!canvas)return;
  const width=canvas.clientWidth,height=canvas.clientHeight;if(canvas.width!==width||canvas.height!==height){canvas.width=width;canvas.height=height;}
  const ctx=canvas.getContext('2d');ctx.clearRect(0,0,width,height);ctx.strokeStyle='#93c7bb';ctx.fillStyle='#93c7bb';ctx.lineWidth=1.3;
  const cycle=Number(mirror?.repl.scheduler.now()||0);
  if(analyser){
    const values=new Float32Array(analyser.fftSize);analyser.getFloatTimeDomainData(values);peak=Math.max(...values.map(Math.abs));
    if(visualMode==='spectrum'){const bins=new Uint8Array(analyser.frequencyBinCount);analyser.getByteFrequencyData(bins);for(let i=0;i<60;i++){const value=bins[Math.floor(i*i/3600*bins.length)]/255;ctx.fillRect(i*width/60,height*(1-value),Math.max(1,width/60-2),height*value);}}
    else if(visualMode==='piano'&&mirror.repl.state.pattern){
      // A visualization query must not interrupt transport or recording telemetry.
      let events=[];try{events=mirror.repl.state.pattern.queryArc(Math.floor(cycle),Math.floor(cycle)+4).slice(0,400);}catch{}
      for(const h of events){const value=h.value?.note;let n;if(typeof value==='number')n=value;else if(typeof value==='string'){try{n=core.noteToMidi(value);}catch{continue;}}if(!Number.isFinite(n))continue;const x=(Number(h.part.begin)-Math.floor(cycle))/4*width,w=Math.max(2,Number(h.part.end.sub(h.part.begin))/4*width);ctx.globalAlpha=.7;ctx.fillRect(x,height-((n%48)/48*height)-4,w,3);}ctx.globalAlpha=1;ctx.fillRect((cycle%1)/4*width,0,1,height);
    }else{ctx.beginPath();values.forEach((v,i)=>{const x=i/values.length*width,y=height/2+v*height*.45;i?ctx.lineTo(x,y):ctx.moveTo(x,y);});ctx.stroke();}
  }
  if(recording){if(audio.getAudioContext().currentTime-recording.started>=600)stopRecording();}
  if(queuedScene&&cycle>=queuedScene.at){const scene=queuedScene;queuedScene=null;if(scene.revision!==revision){send('error',{message:'Scene cancelled because the editor changed.'});send('state',state());return;}command({action:'apply_patch',revision:scene.revision,changes:[{from:0,to:mirror.code.length,insert:scene.code}]}).then(evaluate).catch(e=>send('error',{message:e.message}));}
  send('telemetry',{cycle,peak,recording:!!recording});
}
async function command(m) {
  switch (m.action) {
    case 'read': return state();
    case 'load':
      queuedScene=null;await stopRecording();audio.soundMap.set({...baseSounds});recordingInfo=null;muted.clear();solo='';levels={};currentVoices=[];evaluatedRevision=null;error='';
      changing = true;
      try { await mirror.stop();mirror.clear();mirror.editor.destroy();document.getElementById('editor').replaceChildren();createEditor(String(m.code||''));revision=m.revision||0; } 
      finally { changing = false; }
      send('state', state()); return state();
    case 'apply_patch':
      if (m.revision !== revision) throw Error('REVISION_CONFLICT: read the current editor before editing.');
      mirror.editor.dispatch({ changes: m.changes, annotations: [Transaction.userEvent.of('input.agent'), isolateHistory.of('full')] });
      return state();
    case 'evaluate':
      if (m.revision != null && m.revision !== revision) throw Error('REVISION_CONFLICT');
      await evaluate(); return state();
    case 'stop': queuedScene=null;await stopRecording();await mirror.stop();send('state',state());return state();
    case 'undo': undo(mirror.editor); return state();
    case 'redo': redo(mirror.editor); return state();
    case 'tempo': {
      if(m.revision!==revision)throw Error('REVISION_CONFLICT');
      mirror.editor.dispatch({changes:tempoChange(mirror.code,Number(m.bpm),Number(m.beatsPerCycle)),annotations:isolateHistory.of('full')});
      if(mirror.repl.state.started)await evaluate();return state();
    }
    case 'level': masterLevel=Math.max(0,Math.min(1,Number(m.value)||0));if(master)master.gain.setTargetAtTime(masterLevel,audio.getAudioContext().currentTime,.02);send('state',state());return state();
    case 'voices':
      if(m.operation==='mute')muted.has(m.voice)?muted.delete(m.voice):muted.add(m.voice);
      if(m.operation==='solo')solo=solo===m.voice?'':String(m.voice);
      if(m.operation==='level')levels[m.voice]=Math.max(0,Math.min(1,Number(m.value)||0));
      send('state',state());return state();
    case 'audition':
      if(!unlocked)throw Error('Enable audio before auditioning a sound');
      if(!audio.soundMap.get()[m.sound])throw Error('Sound is not loaded');
      await audio.superdough({s:m.sound,note:60,gain:.25},audio.getAudioContext().currentTime+.05,.35,.5);return state();
    case 'record': if(m.operation==='stop')await stopRecording();else await startRecording(m.cycles);return state();
    case 'samples': await audio.samples(m.samples);send('state',state());return state();
    case 'scene':
      if(m.revision!==revision)throw Error('REVISION_CONFLICT');
      if(!mirror.repl.state.started)throw Error('Play the piece before queuing a scene');
      queuedScene={at:Math.floor(Number(mirror.repl.scheduler.now()))+1,code:String(m.code),revision};send('state',state());return state();
    case 'select':
      if(m.revision!==revision)throw Error('REVISION_CONFLICT');
      mirror.editor.dispatch({selection:{anchor:m.from,head:m.to},scrollIntoView:true});return state();
    case 'preferences':
      mirror.setTheme(m.theme==='light'?'githubLight':'githubDark');
      mirror.setFontSize(Math.max(12,Math.min(24,Number(m.fontSize)||15)));
      mirror.setLineWrappingEnabled(!!m.wrap);document.documentElement.dataset.theme=m.theme;mirror.editor.requestMeasure();return state();
    case 'theme': document.documentElement.dataset.theme=m.theme;return state();
    case 'visual': if(!['scope','spectrum','piano'].includes(m.mode))throw Error('Choose scope, spectrum or piano');visualMode=m.mode;document.getElementById('visual-mode').value=m.mode;send('state',state());return state();
    default: throw Error('Unknown studio command');
  }
}
function createEditor(initialCode) {
  mirror = new cm.StrudelMirror({ root: document.getElementById('editor'),
    initialCode,
    defaultOutput: (hap,...args) => {
      const voice=String(hap.context?.studioVoice||'');if(muted.has(voice)||(solo&&voice!==solo))return;
      return audio.webaudioOutput(hap.withValue(value=>({...value,gain:(value?.gain??1)*(levels[voice]??1)})),...args);
    }, getTime: () => audio.getAudioContext().currentTime,
    transpiler, bgFill:false, prebake: async () => {}, solo: true, sync: false,
    beforeEval: () => {
      if(!unlocked)throw Error('Click Enable audio inside the editor first.');
      evaluatingVoices=[];
      // The REPL installs p() before this supported hook. Tag its registered pattern
      // with context so mute/solo respects actual named voices without rewriting code.
      const register = core.Pattern.prototype.p;
      core.Pattern.prototype.p = function(name) {
        evaluatingVoices.push(String(name));
        return register.call(this.withContext(context=>({...context,studioVoice:String(name)})),name);
      };
    },
    afterEval: () => {
      evaluatedRevision=revision;error='';
      currentVoices=[...new Set(evaluatingVoices)];
      send('state',state());
    },
    onToggle: started => {if(!started){queuedScene=null;stopRecording();}},
    onUpdateState: () => send('state', state()),
    onEvalError: e => { error = e.message; send('error', { message: error }); }
  });
  mirror.setTheme('githubDark');
  mirror.reconfigureExtension('isAutoCompletionEnabled',true);
  mirror.reconfigureExtension('isBracketMatchingEnabled',true);
  mirror.setFontSize(15);
  mirror.editor.dispatch({ effects: StateEffect.appendConfig.of([
    search(), keymap.of([...searchKeymap,{key:'Mod-Shift-a',run:()=>{send('ask');return true;}}]), EditorView.theme({'.cm-content':{fontFamily:'ui-monospace, SFMono-Regular, monospace',lineHeight:'1.65'},'.cm-gutters':{backgroundColor:'transparent'},'&':{backgroundColor:'transparent',height:'100%'},'.cm-scroller':{overflow:'auto'}}), EditorView.updateListener.of(v => {
      if (v.docChanged && !changing) revision++;
      if (!changing && (v.docChanged || v.selectionSet)) send('state', state());
    })
  ]) });
}
async function boot() {
  await core.evalScope(core, mini, tonal, audio, draw, cm);
  await audio.registerSynthSounds();
  await audio.registerZZFXSounds();
  await audio.samples(starterSamples);
  baseSounds={...audio.soundMap.get()};
  createEditor('');
  document.getElementById('unlock').onclick = () => unlock().then(() => send('state', state())).catch(e => send('error', { message: e.message }));
  document.getElementById('visual-mode').onchange=e=>{visualMode=e.target.value;};
  requestAnimationFrame(paint);
  send('ready', state());
}
addEventListener('message', e => {
  if (port || e.source !== parent || e.data?.type !== 'studio-connect' || !e.ports[0]) return;
  port = e.ports[0];
  port.onmessage = async ({ data: m }) => {
    try { if (!mirror) throw Error('Studio is loading'); send('result', { id: m.id, ok: true, result: await command(m) }); }
    catch(e) { send('result', { id: m.id, ok: false, error: String(e.message) }); }
  };
  boot().catch(e => send('error', { message: String(e.stack || e) }));
});
addEventListener('error', e => send('error', { message: e.message }));
addEventListener('unhandledrejection', e => send('error', { message: String(e.reason?.message || e.reason) }));
