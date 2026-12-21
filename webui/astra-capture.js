// Runs inside the existing opaque music frame, not in the Agent Zero page.
// Keep this function self-contained: frame.js embeds it next to the bundled REPL.
export function installStudioCapture() {
  addEventListener('message', function connect(event) {
    if (event.source !== parent || event.data?.type !== 'studio-connect' || !event.ports[1]) return;
    removeEventListener('message',connect);
    event.ports[1].onmessage = record;
  });
  function record(event) {
    const port = event.ports[0];
    const { audio, video, durationMs, mimeType } = event.data;
    let master, tap, recorder, painter, deadline, started, finished, released;
    const tracks = [], chunks = [];

    function release() {
      if (released) return;
      released = true;
      clearInterval(painter);
      clearTimeout(deadline);
      if (recorder?.state === 'recording') recorder.stop();
      for (const track of tracks) track.stop();
      if (tap) { try { master.disconnect(tap); } catch { /* graph already detached */ } }
    }
    function finish(result) {
      if (finished) return;
      finished = true;
      release();
      if (result) port.postMessage(result);
      port.close();
    }
    function fail(error) {
      const denied = ['NotAllowedError','SecurityError'].includes(error?.name);
      finish({error:denied ? 'Capture blocked. Allow recording in this browser and retry.' : 'Could not record this clip. Try audio only or a different browser.'});
    }
    port.onmessage = () => finish(); // cancelled by the parent
    try {
      if (audio) {
        // The same post-mixer, post-level node used by Studio's WAV recorder.
        // Tee it; never reroute, mute or disconnect normal playback.
        master = window.getSuperdoughAudioController().output.destinationGain;
        if (master.context.state !== 'running') return finish({error:'Enable audio and press Play first.'});
        tap = master.context.createMediaStreamDestination();
        tracks.push(...tap.stream.getAudioTracks());
        master.connect(tap);
      }
      if (video) {
        // Only the REPL editor lines and its actual scope / spectrum / piano roll.
        // No tab, display, camera or mic permission is requested.
        const scope = document.getElementById('scope');
        const editor = document.getElementById('editor');
        const mode = document.getElementById('visual-mode');
        const canvas = document.createElement('canvas');
        canvas.width = 768; canvas.height = 432;
        const ctx = canvas.getContext('2d',{alpha:false});
        const paint = () => {
          if (!scope.width || !scope.height) throw Error('Visualizer hidden');
          ctx.fillStyle = '#181b20'; ctx.fillRect(0,0,768,432);
          const bounds = editor.getBoundingClientRect();
          ctx.font = '16px monospace';
          let y = 28;
          for (const line of editor.querySelectorAll('.cm-content .cm-line')) {
            const box = line.getBoundingClientRect();
            if (box.bottom <= bounds.top) continue;
            if (box.top >= bounds.bottom || y > 244) break;
            ctx.fillStyle = line.classList.contains('cm-activeLine') ? '#93c7bb' : '#edf0f4';
            ctx.fillText(line.textContent.slice(0,76),16,y,736);
            y += 24;
          }
          ctx.fillStyle = '#93c7bb'; ctx.fillText(mode.selectedOptions[0].text,16,276);
          ctx.drawImage(scope,16,288,736,128);
        };
        paint();
        tracks.push(...canvas.captureStream(8).getVideoTracks());
        painter = setInterval(() => { try { paint(); } catch (e) { fail(e); } },125);
      }
      for (const track of tracks) track.onended = () => finish({error:'Recording interrupted. Check Studio playback and retry.'});
      recorder = new MediaRecorder(new MediaStream(tracks), {mimeType, audioBitsPerSecond:192000, videoBitsPerSecond:1200000});
      recorder.ondataavailable = e => { if (!finished && e.data.size) chunks.push(e.data); };
      recorder.onerror = e => fail(e.error);
      recorder.onstop = () => {
        if (finished) return;
        if (!chunks.length) return finish({error:'The recording was empty. Check playback and retry.'});
        finish({blob:new Blob(chunks,{type:mimeType.split(';')[0]}), started, durationMs:Date.now()-started});
      };
      started = Date.now();
      recorder.start();
      deadline = setTimeout(release,durationMs);
    } catch (error) { fail(error); }
  }
}

// A one-use port, separate from Studio's agent command channel. No session
// credentials or conversation identifiers ever enter the music frame.
export function captureStudioClip(bridge, options, signal) {
  return new Promise((resolve,reject) => {
    signal.throwIfAborted();
    const {port1,port2} = new MessageChannel();
    const cancel = () => {
      port1.postMessage('cancel');
      close();
      reject(signal.reason || Error('Recording timed out. Retry with Studio visible.'));
    };
    const timeout = setTimeout(cancel,options.durationMs + 4000);
    function close() {
      clearTimeout(timeout);
      signal.removeEventListener('abort',cancel);
      port1.close();
    }
    signal.addEventListener('abort',cancel,{once:true});
    port1.onmessage = ({data}) => {
      close();
      if (data.error) reject(Error(data.error)); else resolve(data);
    };
    try { bridge.postMessage(options,[port2]); }
    catch (e) { close(); reject(e); }
  });
}
