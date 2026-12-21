import { installStudioCapture } from './astra-capture.js';

export async function createStudioFrame(host, receive, {signal} = {}) {
  if(!host?.isConnected)throw new DOMException('Studio closed','AbortError');
  const controller=new AbortController();
  const abort=()=>controller.abort(signal.reason);
  if(signal?.aborted)abort();else signal?.addEventListener('abort',abort,{once:true});
  const timeout=setTimeout(()=>controller.abort(Error('The Strudel runtime did not load. Use Reconnect to retry.')),20000);
  let frame,channel,clips;
  try {
  const bundle = await fetch('/plugins/strudel_studio/webui/dist/runtime.js?v=2',{signal:controller.signal}).then(r => {
    if (!r.ok) throw Error('Could not load the studio runtime'); return r.text();
  });
  controller.signal.throwIfAborted();
  if(!host.isConnected)throw new DOMException('Studio closed','AbortError');
  frame = document.createElement('iframe');
  frame.title = 'Strudel editor and audio';
  frame.setAttribute('sandbox', 'allow-scripts');
  frame.setAttribute('allow', 'autoplay');
  frame.style.cssText = 'border:0;width:100%;height:100%;min-height:0;display:block';
  channel = new MessageChannel();
  clips = new MessageChannel();
  let ready=false,failed;
  const booted=new Promise((resolve,reject)=>{
    failed=()=>reject(controller.signal.reason||new DOMException('Studio closed','AbortError'));
    controller.signal.addEventListener('abort',failed,{once:true});
    channel.port1.onmessage=e=>{
      if(!ready&&e.data?.type==='error'){reject(Error(e.data.message||'The Strudel runtime failed to start.'));return;}
      if(e.data?.type==='ready'){ready=true;resolve();return;}
      receive(e.data);
    };
  });
  frame.onload = () => frame.contentWindow.postMessage({ type: 'studio-connect' }, '*', [channel.port2, clips.port2]);
  frame.srcdoc = `<!doctype html><meta charset="utf-8"><meta http-equiv="Content-Security-Policy" content="default-src 'none'; script-src 'unsafe-inline' 'unsafe-eval' blob: data:; style-src 'unsafe-inline'; img-src data: blob:; media-src data: blob:; connect-src data: blob:; worker-src blob: data:;"><style>html,body{margin:0;height:100%;background:#181b20;color:#edf0f4;font:13px system-ui}body{display:flex;flex-direction:column}#editor{flex:1;min-height:0;overflow:hidden}*{box-sizing:border-box;scrollbar-width:thin;scrollbar-color:#515965 transparent}.cm-editor{height:100%;font-family:ui-monospace,monospace}.cm-scroller{overflow:auto}.cm-gutters{background:transparent!important}button{margin:10px;padding:9px 16px;border:1px solid #93c7bb;background:#93c7bb;color:#142c27;border-radius:6px;cursor:pointer;align-self:flex-start}button[hidden]{display:none}button:focus-visible,select:focus-visible{outline:2px solid #93c7bb;outline-offset:3px}.visual{height:104px;flex-shrink:0;border-top:1px solid #3e4651;position:relative}#scope{width:100%;height:100%}#visual-mode{position:absolute;right:8px;top:7px;background:#22262d;color:#dce2ed;border:1px solid #3e4651;border-radius:4px;font:12px system-ui;padding:3px}html[data-theme=light],html[data-theme=light] body{background:#f5f6f8;color:#202832}html[data-theme=light] .cm-editor{background:#f5f6f8!important}html[data-theme=light] .cm-content{color:#202832}</style><button id="unlock">Enable audio</button><div id="editor"></div><div class="visual"><canvas id="scope" aria-label="Live audio visualization"></canvas><select id="visual-mode" aria-label="Audio visualization"><option value="scope">Scope</option><option value="spectrum">Spectrum</option><option value="piano">Piano roll</option></select></div><script>(${installStudioCapture})();<\/script><script>${bundle.replace(/<\/script/gi, '<\\/script')}<\/script>`;
  host.append(frame);
  try {await booted;}finally{controller.signal.removeEventListener('abort',failed);}
  controller.signal.throwIfAborted();
  return { frame, clipPort:clips.port1, send: message => channel.port1.postMessage(message), close() { clips.port1.close(); channel.port1.close(); frame.remove(); } };
  } catch(error) {clips?.port1.close();channel?.port1.close();frame?.remove();throw error;}
  finally {clearTimeout(timeout);signal?.removeEventListener('abort',abort);}
}
