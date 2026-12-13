async () => {
  const videos = Array.from(document.querySelectorAll('video')).filter(v =>
    !v.paused && v.videoWidth && v.getBoundingClientRect().width > 200);
  const video = videos.sort((a,b) => b.clientWidth - a.clientWidth)[0];
  if (!video?.captureStream) return [];
  const old = window.__voiceMonitor;
  if (old?.video === video && old.stream.getAudioTracks().some(t=>t.readyState==='live')) {
    return old.queue.splice(0);
  }
  if (old) {
    old.node.disconnect();
    old.stream.getTracks().forEach(t => t.stop());
    await old.context.close();
    delete window.__voiceMonitor;
  }
  const stream = video.captureStream();
  if (!stream.getAudioTracks().length) {
    stream.getTracks().forEach(t => t.stop());
    return [];
  }
  const context = new AudioContext({sampleRate:16000});
  await context.resume();
  const source = context.createMediaStreamSource(stream);
  const node = context.createScriptProcessor(4096,1,1);
  const queue = [];
  node.onaudioprocess = e => {
    const samples = e.inputBuffer.getChannelData(0);
    const pcm = Int16Array.from(samples,x=>Math.max(-32768,Math.min(32767,x*32767)));
    queue.push(btoa(String.fromCharCode(...new Uint8Array(pcm.buffer))));
    if (queue.length > 32) queue.shift();
  };
  source.connect(node);
  node.connect(context.destination);
  window.__voiceMonitor = {video,stream,context,source,node,queue};
  return [];
}
