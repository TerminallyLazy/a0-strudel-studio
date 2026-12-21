import { fetchApi } from '/js/api.js';
import { codexMedia } from './astra-codex.js';
import { captureStudioClip } from './astra-capture.js';

const formats = [
  {id:'audio', label:'Music', audio:true, video:false, mimeType:'audio/webm;codecs=opus'},
  {id:'both', label:'Music + video', audio:true, video:true, mimeType:'video/mp4;codecs=avc1.42001E,mp4a.40.2'},
  {id:'video', label:'Video only', audio:false, video:true, mimeType:'video/mp4;codecs=avc1.42001E'},
];

function encode(blob) {
  return new Promise((resolve,reject) => {
    const reader = new FileReader();
    reader.onload = () => resolve(reader.result.split(',')[1]);
    reader.onerror = () => reject(Error('Could not read this clip. Record another one.'));
    reader.readAsDataURL(blob);
  });
}

// This is a single consented media turn. Never put bytes in the normal message
// queue, the recurring draft/tick payload, a download, or persistent storage.
async function submit(endpoint, take, question, payload) {
  const {started,durationMs,format,controller,provider} = take;
  const media = {audio:format.audio, video:format.video, started_at_ms:started, duration_ms:durationMs, ...payload};
  const response = await fetchApi(endpoint, {
    method:'POST', credentials:'same-origin', signal:controller.signal,
    headers:{'Content-Type':'application/json'},
    body:JSON.stringify({action:'astra_ask',...take.owner,provider,question,media}),
  });
  const result = await response?.json().catch(() => null);
  if (!response?.ok || result?.ok !== true) throw Error(result?.error || 'Astra did not confirm delivery. Check the chat before retrying.');
}

export function createAstraShare({ endpoint, owner, sameOwner, getPort, getPreview }) {
  // The actual attachment and controller stay outside Alpine's reactive state.
  let active, profile = '', maxBytes, maxDuration;
  const current = (studio,take) => take === active && sameOwner(take.owner) &&
    studio.connected && studio.loaded && globalThis.getContext?.() === studio.context;
  return {
    phase:'hidden', provider:'', choices:[], mode:'audio', seconds:0, remaining:0, preview:'', error:'', reason:'', id:0,
    get recording() { return this.phase === 'recording'; },
    get blocksSend() { return this.recording || (this.phase === 'setup' && !!this.format); },
    get attached() { return this.phase === 'ready' || this.phase === 'sending'; },
    get format() { return this.choices.find(item => item.id === this.mode); },
    get button() {
      if (this.recording) return 'Cancel clip';
      if (this.attached) return this.phase === 'sending' ? 'Sending…' : 'Remove clip';
      return this.phase === 'setup' ? 'Close' : 'Astra clip';
    },
    update(cap) {
      const next = cap?.model === 'gpt-6.3-astra' ? JSON.stringify([cap.provider,cap.enabled,cap.audio,cap.video,cap.max_bytes,cap.max_duration_ms,cap.error]) : '';
      if (profile === next) return;
      this.discard();
      profile = next;
      this.provider = cap?.provider;
      this.phase = next ? 'idle' : 'hidden';
      this.choices = [];
      if (!next) return;
      maxBytes = cap.max_bytes;
      maxDuration = cap.max_duration_ms;
      this.seconds = Number.isSafeInteger(maxDuration) ? Math.min(8,Math.floor((maxDuration-250)/1000)) : 0;
      if (cap.enabled === true && Number.isSafeInteger(maxBytes) && maxBytes > 0 && this.seconds > 0) {
        this.choices = formats.filter(f => (!f.audio || cap.audio === true && globalThis.AudioContext?.prototype.createMediaStreamDestination) &&
          (!f.video || cap.video === true && HTMLCanvasElement.prototype.captureStream) && globalThis.MediaRecorder?.isTypeSupported?.(f.mimeType));
      }
      this.mode = this.choices[0]?.id || '';
      this.reason = !cap.enabled ? cap.error || 'Astra media is unavailable for this chat.' :
        !this.choices.length ? 'Recording unavailable. Try a browser with WebM audio or MP4 video recording.' :
        cap.video && !this.choices.some(f=>f.video) ? 'Video needs a browser with MP4 recording.' : '';
    },
    discard() {
      active?.controller.abort();
      clearInterval(active?.timer);
      active = null;
      if (this.preview) {
        const preview = getPreview();
        if (preview) { preview.pause(); preview.removeAttribute('src'); preview.load(); }
        URL.revokeObjectURL(this.preview);
      }
      this.preview = '';
      this.error = '';
      this.phase = profile ? 'idle' : 'hidden';
    },
    cancelRecording() { if (this.recording) this.discard(); },
    toggle() {
      if (this.phase === 'idle') this.phase = 'setup';
      else this.discard();
    },
    async record(studio,event) {
      if (!event.isTrusted || this.phase !== 'setup' || !this.format || !getPort()) return;
      if (this.format.audio && !(studio.unlocked && studio.playing)) {
        this.error = 'Enable audio and press Play first.'; return;
      }
      const take = {owner:owner(),provider:this.provider,format:this.format,controller:new AbortController()};
      active = take;
      if (!current(studio,take)) { this.discard(); return; }
      this.id++;
      this.error = '';
      this.phase = 'recording';
      this.remaining = this.seconds;
      take.timer = setInterval(() => { if (this.remaining > 0) this.remaining--; },1000);
      try {
        const {audio,video,mimeType} = take.format;
        const clip = await captureStudioClip(getPort(),{audio,video,mimeType,durationMs:this.seconds*1000},take.controller.signal);
        if (active !== take) return;
        if (!current(studio,take)) { this.discard(); return; }
        if (!clip.blob?.size || clip.blob.type !== mimeType.split(';')[0] || clip.blob.size > maxBytes || clip.durationMs > maxDuration) {
          throw Error('The clip is empty or exceeds the recording limits. Retry or use audio only.');
        }
        take.blob = clip.blob; take.started = clip.started; take.durationMs = clip.durationMs;
        this.preview = take.preview = URL.createObjectURL(clip.blob);
        this.phase = 'ready';
      } catch (e) {
        if (active !== take) return;
        this.discard();
        this.phase = 'setup';
        this.error = e.message;
      } finally { clearInterval(take.timer); }
    },
    async send(studio,id,question) {
      const take = active;
      if (!take || id !== this.id || !this.attached || !current(studio,take)) throw Error('Studio changed. No clip was sent.');
      if (studio.sendLabel === 'Queue') throw Error('Wait for Agent Zero to finish or remove the clip to queue text.');
      this.phase = 'sending';
      this.error = '';
      try {
        const encoded = take.provider === 'codex_oauth' ? await codexMedia(take,encode) :
          {mime_type:take.blob.type,data_base64:await encode(take.blob)};
        if (!current(studio,take)) { if (active === take) this.discard(); return false; }
        await submit(endpoint,take,question,encoded);
        if (active !== take) return false;
        this.discard();
        return true;
      } catch (e) {
        if (active === take) { this.phase = 'ready'; this.error = e.message; }
        return false;
      }
    },
  };
}
