// Extract only from the same local recording the user previewed. Agent Zero's
// Codex proxy supports inline audio and images, but has no Files endpoint.
async function soundtrack(blob, signal) {
  const context = new OfflineAudioContext(2,1,48000);
  const decoded = await context.decodeAudioData(await blob.arrayBuffer());
  signal.throwIfAborted();
  if (!decoded.length || decoded.duration > 10 || decoded.numberOfChannels > 2) throw Error('Invalid soundtrack.');
  const left = decoded.getChannelData(0), right = decoded.numberOfChannels === 1 ? left : decoded.getChannelData(1);
  const pcm = new DataView(new ArrayBuffer(decoded.length*4));
  const sample = value => Math.round(Math.max(-1,Math.min(1,value))*32767);
  for (let i=0;i<decoded.length;i++) {
    pcm.setInt16(i*4,sample(left[i]),true);
    pcm.setInt16(i*4+2,sample(right[i]),true);
  }
  return new Blob([pcm]);
}

async function pictures(take, signal) {
  const video = document.createElement('video');
  video.muted = true;
  video.preload = 'auto';
  const canvas = document.createElement('canvas');
  canvas.width = 768; canvas.height = 432;
  const ctx = canvas.getContext('2d',{alpha:false});
  const frames = [];
  const wait = name => new Promise((resolve,reject) => {
    signal.throwIfAborted();
    function done(event) {
      video.removeEventListener(name,done);
      video.removeEventListener('error',done);
      signal.removeEventListener('abort',done);
      if (event.type === name) resolve(); else reject(Error('Frame unavailable.'));
    }
    video.addEventListener(name,done);
    video.addEventListener('error',done);
    signal.addEventListener('abort',done);
  });
  try {
    const loaded = wait('loadeddata');
    video.src = take.preview;
    await loaded;
    const count = Math.max(1,Math.round(take.durationMs/500));
    for (let i=0;i<count;i++) {
      if (i) {
        const seeked = wait('seeked');
        video.currentTime = i/2;
        await seeked;
      }
      ctx.drawImage(video,0,0,canvas.width,canvas.height);
      frames.push(canvas.toDataURL('image/jpeg',.9).split(',')[1]);
    }
    return frames;
  } finally {
    video.removeAttribute('src');
    video.load();
  }
}

export async function codexMedia(take, encode) {
  const signal = AbortSignal.any([take.controller.signal,AbortSignal.timeout(15000)]);
  try {
    const pcm = take.format.audio ? await encode(await soundtrack(take.blob,signal)) : '';
    const frames = take.format.video ? await pictures(take,signal) : [];
    signal.throwIfAborted();
    return {pcm_base64:pcm,frames_base64:frames};
  } catch {
    throw Error('Could not prepare this recording for Codex. Try a new clip or a different browser.');
  }
}
