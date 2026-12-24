/* Atidorem v0.1 real-time video audio graph. Runs inside the page so audio
   stays locked to the video element. No audio is sent back to Python. */
(() => {
  if (window.AtidoremAudio) return;
  const A = window.AtidoremAudio = {
    ctx: null, video: null, source: null, config: null, nodes: null,
    enabled: true, status: "等待视频", lastPickerScan: 0, failures: 0,
  };

  const audioBuffer = (ctx, channels) => {
    const sr = ctx.sampleRate;
    const length = Math.max(1, channels[0].length);
    const buffer = ctx.createBuffer(channels.length, length, sr);
    for (let c = 0; c < channels.length; c++) buffer.copyToChannel(new Float32Array(channels[c]), c);
    return buffer;
  };

  const ensureContext = () => {
    if (A.ctx) return A.ctx;
    const requested = A.config && A.config.sampleRate ? A.config.sampleRate : 48000;
    const Ctor = window.AudioContext || window.webkitAudioContext;
    try { A.ctx = new Ctor({ sampleRate: requested, latencyHint: "interactive" }); }
    catch (e) { A.ctx = new Ctor({ latencyHint: "interactive" }); }
    return A.ctx;
  };

  const disconnectGraph = () => {
    if (A.source) { try { A.source.disconnect(); } catch (e) {} }
    if (A.nodes) {
      for (const n of Object.values(A.nodes)) {
        if (n && n.disconnect) { try { n.disconnect(); } catch (e) {} }
      }
    }
    A.nodes = null;
  };

  const attachVideo = (video) => {
    if (!A.config || !video) return;
    const ctx = ensureContext();
    if (A.video === video && A.source) return;
    disconnectGraph();
    try {
      A.lastError = "";
      A.source = ctx.createMediaElementSource(video);
      A.video = video;
      A.status = "已接管视频音频，等待播放";
      for (const ev of ["play", "playing", "click"]) {
        video.addEventListener(ev, resume, { passive: true });
      }
      rebuild();
    } catch (e) {
      A.lastError = String(e && e.message ? e.message : e);
      A.status = "无法接管此视频音频: " + (e && e.message ? e.message : e);
      A.failures += 1;
    }
  };

  const rebuild = () => {
    const ctx = A.ctx, cfg = A.config, source = A.source;
    if (!ctx || !cfg || !source) return;
    disconnectGraph();
    // Reconnect source to bypass and effect paths.
    try { source.disconnect(); } catch (e) {}
    const bypass = ctx.createGain();
    bypass.gain.value = A.enabled ? 0.0 : 1.0;
    source.connect(bypass); bypass.connect(ctx.destination);
    const input = ctx.createGain();
    input.gain.value = A.enabled ? 1.0 : 0.0;
    source.connect(input);
    let tail = input;

    if (cfg.target && cfg.target.fir && cfg.target.fir.length) {
      const conv = ctx.createConvolver(); conv.normalize = false;
      conv.buffer = audioBuffer(ctx, [cfg.target.fir]);
      const pre = ctx.createGain(); pre.gain.value = Number(cfg.target.preamp || 1.0);
      tail.connect(pre); pre.connect(conv); tail = conv;
    }

    if (cfg.crossfeed) {
      const cf = cfg.crossfeed;
      const split = ctx.createChannelSplitter(2);
      const sumL = ctx.createGain(), sumR = ctx.createGain();
      const directL = ctx.createGain(), directR = ctx.createGain();
      tail.connect(split);
      split.connect(directL, 0); split.connect(directR, 1);
      directL.connect(sumL); directR.connect(sumR);
      const lpR = ctx.createBiquadFilter(); lpR.type = "lowpass"; lpR.frequency.value = cf.cutoff_hz; lpR.Q.value = 0.7071;
      const lpL = ctx.createBiquadFilter(); lpL.type = "lowpass"; lpL.frequency.value = cf.cutoff_hz; lpL.Q.value = 0.7071;
      const delayR = ctx.createDelay(1.0); delayR.delayTime.value = cf.delay_ms / 1000.0;
      const delayL = ctx.createDelay(1.0); delayL.delayTime.value = cf.delay_ms / 1000.0;
      const gainR = ctx.createGain(); gainR.gain.value = cf.gain;
      const gainL = ctx.createGain(); gainL.gain.value = cf.gain;
      split.connect(lpR, 1); lpR.connect(delayR); delayR.connect(gainR); gainR.connect(sumL);
      split.connect(lpL, 0); lpL.connect(delayL); delayL.connect(gainL); gainL.connect(sumR);
      const merger = ctx.createChannelMerger(2);
      sumL.connect(merger, 0, 0); sumR.connect(merger, 0, 1); tail = merger;
    }

    if (cfg.reverb) {
      const rv = cfg.reverb;
      const dry = ctx.createGain(); dry.gain.value = 1.0 - rv.mix;
      const wet = ctx.createGain(); wet.gain.value = rv.mix;
      const conv = ctx.createConvolver(); conv.normalize = false;
      conv.buffer = audioBuffer(ctx, [rv.left, rv.right]);
      const sum = ctx.createGain();
      tail.connect(dry); dry.connect(sum);
      tail.connect(conv); conv.connect(wet); wet.connect(sum); tail = sum;
    }

    if (cfg.leftGain !== 1.0 || cfg.rightGain !== 1.0) {
      const split = ctx.createChannelSplitter(2);
      const gl = ctx.createGain(); gl.gain.value = cfg.leftGain;
      const gr = ctx.createGain(); gr.gain.value = cfg.rightGain;
      const merger = ctx.createChannelMerger(2);
      tail.connect(split); split.connect(gl, 0); split.connect(gr, 1);
      gl.connect(merger, 0, 0); gr.connect(merger, 0, 1); tail = merger;
    }
    const output = ctx.createGain(); output.gain.value = 1.0;
    tail.connect(output); output.connect(ctx.destination);
    A.nodes = { bypass, input, output };
  };

  const resume = () => {
    if (!A.ctx) return;
    if (A.lastError) return;
    if (A.video && !A.video.paused) A.status = "正在处理视频音频";
    if (A.ctx.state === "suspended") A.ctx.resume().catch(() => {});
  };

  const collectVideos = (root, found) => {
    if (!root || !root.querySelectorAll) return;
    for (const v of root.querySelectorAll("video")) found.push(v);
    for (const el of root.querySelectorAll("*")) {
      if (el.shadowRoot) collectVideos(el.shadowRoot, found);
    }
  };

  const pickVideo = () => {
    const videos = [];
    collectVideos(document, videos);
    let best = null, bestScore = 0;
    for (const v of videos) {
      const r = v.getBoundingClientRect();
      const area = Math.max(0, r.width) * Math.max(0, r.height);
      if (area < 6400) continue;
      const score = area + (v.paused ? 0 : 1e9);
      if (score > bestScore) { best = v; bestScore = score; }
    }
    return best;
  };

  const scan = () => {
    if (!A.config) return;
    const best = pickVideo();
    if (best && best !== A.video) attachVideo(best);
    if (A.video && !A.video.paused) resume();
  };

  A.configure = (config) => {
    A.config = config;
    if (!A.ctx) ensureContext();
    if (A.video) rebuild();
    scan();
  };
  A.setEnabled = (on) => {
    A.enabled = !!on;
    if (!A.nodes) return;
    A.nodes.bypass.gain.value = A.enabled ? 0.0 : 1.0;
    A.nodes.input.gain.value = A.enabled ? 1.0 : 0.0;
  };
  A.describe = () => {
    let title = "";
    try { title = document.title || ""; } catch (e) {}
    return {
      status: A.status, attached: !!A.video, enabled: A.enabled,
      context: A.ctx ? A.ctx.state : "未创建", title,
      hasTarget: !!(A.config && A.config.target),
      hasReverb: !!(A.config && A.config.reverb),
      hasCrossfeed: !!(A.config && A.config.crossfeed),
      error: A.lastError || "",
    };
  };
  document.addEventListener("click", resume, true);
  try {
    if (window.chrome && window.chrome.webview) {
      document.addEventListener("keydown", (e) => {
        if (e.key === "F11") {
          e.preventDefault();
          window.chrome.webview.postMessage("atidorem-fullscreen-toggle");
        } else if (e.key === "Escape") {
          window.chrome.webview.postMessage("atidorem-fullscreen-exit");
        }
      }, true);
    }
  } catch (e) {}
  setInterval(scan, 700);
  scan();
})();
