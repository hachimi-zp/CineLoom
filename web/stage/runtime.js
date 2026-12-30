/**
 * CineLoom Stage Runtime V5.0:
 * - 动态 16:9 / 9:16 视口初始化
 * - 统一驱动经典场景 + 半程序化 2.5D 混合引擎 + 关键词脉冲 + HUD + 3D 翻页时钟 + 字幕
 * - 暴露导演台实时拖拽交互接口：window.__getSceneAssetBoxes / window.__updateAssetTransform
 */
(function (global) {
  'use strict';

  const C = global.CineCore;
  const CLASSIC = global.CineClassicScenes || {};
  const HYBRID = global.CineHybridEngine;

  function momentumAt(delta, span = .22) {
    const before = delta < 0;
    const u = before ? C.applyEase(1 + delta/span, '100/0') : C.applyEase(delta/span, '0/100');
    return {
      before,
      progress: before ? u/2 : (1+u)/2,
      zoom: before ? 1 + .38*u : .78 + .22*u,
    };
  }

  function bootStage(config) {
    const SCENES = config.scenes || [];
    const SUBS = config.subtitles || [];
    const INLINE_ASSETS = config.inline_assets || {};
    const INLINE_RIGS = config.inline_rigs || {};
    const HUD_OPTS = config.hud || {};
    const GLOBAL_POST_FX = config.post_fx !== undefined ? config.post_fx : {};
    const DEFAULT_TRANSITION = config.default_transition || 'crossfade';
    const GLOBAL_SUB_STYLE = config.subtitle_style || 'cinema';
    const WIDTH = config.width || 1920;
    const HEIGHT = config.height || 1080;
    const ASPECT = config.aspect || (HEIGHT > WIDTH ? '9:16' : '16:9');

    C.setViewport(WIDTH, HEIGHT, ASPECT);
    document.documentElement.style.setProperty('--stage-w', WIDTH + 'px');
    document.documentElement.style.setProperty('--stage-h', HEIGHT + 'px');

    const stageEl = document.getElementById('stage');
    stageEl.classList.toggle('aspect-9x16', ASPECT === '9:16');
    stageEl.classList.toggle('aspect-16x9', ASPECT !== '9:16');

    const cvs = document.getElementById('bgCanvas');
    cvs.width = WIDTH;
    cvs.height = HEIGHT;
    const ctx = cvs.getContext('2d');

    if (HUD_OPTS.minimal === true) {
      document.querySelectorAll('.bracket, .hud-tl, .hud-tr, .hud-bl, .hud-br').forEach((el) => {
        el.style.display = 'none';
      });
    } else {
      if (HUD_OPTS.show_brackets === false) {
        document.querySelectorAll('.bracket').forEach((el) => { el.style.display = 'none'; });
      }
      if (HUD_OPTS.show_frame === false) {
        const fEl = document.getElementById('hudFrame');
        if (fEl) fEl.style.display = 'none';
      }
    }
    const wmEl = document.getElementById('seriesWatermark');
    if (wmEl && HUD_OPTS.watermark) {
      wmEl.textContent = String(HUD_OPTS.watermark);
      wmEl.style.display = 'block';
    }
    const vigEl = document.querySelector('.vignette');
    if (vigEl && GLOBAL_POST_FX && (GLOBAL_POST_FX.vignette === false || GLOBAL_POST_FX.vignette === 0)) {
      vigEl.style.display = 'none';
    }
    const sealEl = document.getElementById('sealStamp');
    if (sealEl && HUD_OPTS.seal_text) {
      sealEl.textContent = String(HUD_OPTS.seal_text).slice(0, 1);
    }

    const chBarsEl = document.getElementById('chBars');
    chBarsEl.innerHTML = '';
    SCENES.forEach(() => {
      const d = document.createElement('div');
      d.className = 'ch-pill';
      chBarsEl.appendChild(d);
    });
    const pills = Array.from(chBarsEl.children);
    const updateFlipClock = C.createFlipClockController(SCENES);

    const portraits = new Map();
    for (const node of config.space?.nodes || []) {
      if (node.kind !== 'portraits') continue;
      for (const src of node.images) {
        if (portraits.has(src)) continue;
        const image = new Image();
        image.src = INLINE_ASSETS[src];
        portraits.set(src, image);
      }
    }
    let model;
    const ready3D = config.space?.model
      ? global.CineSpace.load(INLINE_ASSETS[config.space.model]).then(result=>{model=result;})
      : Promise.resolve();
    let dissolveBuffer;
    let lastAssetBoxes = [];
    let lastSceneIndex = 0;

    function drawSingleScene(sc, t, p, collectBoxes, frameIdx) {
      const comp = sc.composition || (sc.params && sc.params.composition);
      if (comp?.space_stage && config.space) {
        global.CineSpace.render(ctx,config.space,comp.space_stage,t,Math.max(0,t-sc.start),model,portraits);
        return;
      }
      if (comp && HYBRID) {
        const board = comp.chat_stage || comp.temperature_stage || comp.temperature_v3_stage || comp.dialogue_stage ? {...comp, sceneSeconds: sc.end - sc.start} : comp;
        HYBRID.renderHybridScene(ctx, board, t, p, sc.cues || [], collectBoxes, frameIdx, GLOBAL_POST_FX);
        return;
      }
      const fn = CLASSIC[sc.scene_id] || CLASSIC.starlight_outro;
      if (fn) fn(ctx, t, p);
    }

    function escapeHtml(s) {
      return String(s || '')
        .replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;');
    }

    function renderKaraokeHtml(sb, t) {
      const words = Array.isArray(sb.words) && sb.words.length ? sb.words : null;
      if (!words) return sb.html;
      return words.map((w) => {
        const cls = t >= w.end ? 'kword spoken' : (t >= w.start ? 'kword active' : 'kword');
        const txt = escapeHtml(w.text);
        return w.kw ? `<span class="${cls} kw">${txt}</span>` : `<span class="${cls}">${txt}</span>`;
      }).join('');
    }

    let lastRenderArgs = [0.5, Math.round(.5 * config.fps || 15)];

    const fps = config.fps || 30;
    const matches = new Set(['whip_pan_left', 'whip_pan_right', 'slide_match_up', 'zoom_match']);
    const transition = sc => sc.transition || sc.params?.transition || DEFAULT_TRANSITION;
    const fadeTime = kind => kind === 'dip_black' ? .54 : kind === 'light_leak' ? .58 : .42;
    const sceneAt = t => SCENES.find(s => t < s.end) || SCENES[SCENES.length - 1];
    let accumulation, source, adaptive = false, density = 1;
    const boardOf = sc => sc.composition || sc.params?.composition;
    const atlasOnly = SCENES.length > 0 && SCENES.every(sc => boardOf(sc)?.atlas_stage);
    // Only offline workers call this, once assets have loaded. Editor and snapshots
    // keep the full-resolution canvas and explicit shutter sample count.
    global.__configureExport = (w,h,adaptiveBlur) => {
      if (!atlasOnly) return;
      adaptive = adaptiveBlur;
      ctx.offlineAtlas = true;
      stageEl.classList.add('full-canvas');
      if (Math.min(w,h) !== 540 || w*HEIGHT !== h*WIDTH || w >= WIDTH) return;
      density = w/WIDTH;
      cvs.width = w;
      cvs.height = h;
      ctx.designWidth = WIDTH;
      ctx.designHeight = HEIGHT;
      ctx.scale(density,density);
      accumulation = source = dissolveBuffer = null;
    };

    function buffer() {
      const canvas = document.createElement('canvas');
      canvas.width = cvs.width;
      canvas.height = cvs.height;
      return canvas.getContext('2d');
    }

    // Both halves share a seam. Short scenes reserve at most half their duration per cut.
    function matchAt(sc, t) {
      const before = t >= (sc.start + sc.end) / 2;
      const incoming = before ? SCENES[sc.index + 1] : sc;
      if (!incoming?.index || !matches.has(transition(incoming))) return null;
      const outgoing = SCENES[incoming.index - 1];
      const span = Math.min(.22, (incoming.end - incoming.start)/2, (outgoing.end - outgoing.start)/2);
      const delta = t - incoming.start;
      if (Math.abs(delta) > span || span <= 0) return null;
      return { kind: transition(incoming), ...momentumAt(delta, span), outgoing, incoming };
    }

    function drawMatch({kind, before, progress, zoom, outgoing, incoming}, frameIdx) {
      source ||= buffer();
      source.drawImage(cvs, 0, 0);
      if (kind === 'zoom_match') {
        const z = zoom;
        const w = WIDTH*z, h = HEIGHT*z;
        ctx.save();
        ctx.translate((WIDTH-w)/2, (HEIGHT-h)/2);
        // Reflect only the outer 4.7% at max overscan so objects inside the
        // phone safe area cannot reappear as duplicates along the border.
        const pad = z < 1 ? 1 : 0;
        for (let y = -pad; y <= pad; y++) {
          for (let x = -pad; x <= pad; x++) {
            ctx.save();
            ctx.translate(x > 0 ? 4*w : 0, y > 0 ? 4*h : 0);
            ctx.scale(x ? -3 : 1, y ? -3 : 1);
            ctx.drawImage(source.canvas, 0, 0, w, h);
            ctx.restore();
          }
        }
        ctx.restore();
        return;
      }
      const dx = kind === 'slide_match_up' ? 0 : kind === 'whip_pan_left' ? -WIDTH : WIDTH;
      const dy = kind === 'slide_match_up' ? -HEIGHT : 0;
      const pos = before ? progress : progress-1;
      const x = Math.round(dx*pos), y = Math.round(dy*pos);
      drawSingleScene(before ? incoming : outgoing, incoming.start, before ? 0 : 1, null, frameIdx);
      ctx.drawImage(cvs, x + (before ? -dx : dx), y + (before ? -dy : dy), WIDTH, HEIGHT);
      ctx.drawImage(source.canvas, x, y, WIDTH, HEIGHT);
    }

    global.__renderShutterAt = function (t, frameIdx, shutterAngle, samples) {
      if (!SCENES.length) return;
      lastRenderArgs = [t, frameIdx];
      const sc = sceneAt(t);
      const match = matchAt(sc, t);
      const angle = C.clamp(shutterAngle ?? config.shutter_angle ?? (match ? 180 : 0), 0, 360);
      const kind = transition(sc);
      const fade = sc.index && kind !== 'none' && !matches.has(kind) && t-sc.start < fadeTime(kind);
      const comp = sc.composition || sc.params?.composition;
      const dur = Math.max(.1, sc.end - sc.start);
      const blur = angle > 0 && (match || fade || config.force_blur || sc.params?.force_blur ||
        comp?.force_blur || (comp && HYBRID?.isMoving(comp, t, (t-sc.start)/dur, dur, fps)));
      let n = blur ? C.clamp(Math.round(samples ?? config.shutter_samples) || 5, 3, 8) : 1;
      // A full-width panel traverses hundreds of pixels on a short ease.
      // Its normalized curve velocity alone understates the actual displacement.
      const panelCut = comp?.atlas_stage?.panels?.some(panel =>
        t >= panel.start && t < panel.end && (t-panel.start < .32 || panel.end-t < .24));
      // Preserve the full shutter interval, both endpoints and fast transitions.
      if (adaptive && samples == null && n > 2 && !panelCut && !match && !fade && !config.force_blur &&
          !sc.params?.force_blur && !comp?.force_blur && comp?.atlas_stage) {
        const [curve,u] = global.CineSpatialAtlas.probe(comp.atlas_stage,t);
        const atlas = comp.atlas_stage;
        let speed = curve ? Math.abs(C.sampleCurveVelocity(curve,u)) : Infinity;
        // A long dolly can cover many pixels even near the tail of its ease.
        if (atlas.track?.some(k => t >= k.start && t < k.end)) {
          const dt = angle/(720*fps);
          const pose = at => global.CineSpatialAtlas.cameraAt(atlas,at,WIDTH,HEIGHT);
          const a = pose(t-dt), b = pose(t+dt);
          const drift = Math.hypot(a.x-b.x,a.y-b.y)*Math.max(a.z,b.z) +
            Math.max(WIDTH,HEIGHT)*(Math.abs(a.yaw-b.yaw)+Math.abs(a.tilt-b.tilt)+Math.abs(Math.log(b.z/a.z)));
          if (drift*density > 8) speed = Infinity;
        }
        if (speed < .35) n = 2;
        else if (speed < 1.1) n = Math.min(n,3);
      }
      global.__lastShutterAngle = angle;
      global.__lastShutterSamples = n;
      lastSceneIndex = sc.index;
      if (!ctx.offlineAtlas) updateOverlay(sc, t, C.clamp((t-sc.start)/dur, 0, 1), frameIdx);
      if (n === 1) return paint(t, frameIdx, true);
      accumulation ||= buffer();
      const exposure = angle / (360 * fps);
      // Never bleed across an unrelated hard cut. HUD and captions use the center clock only.
      const stitched = match && match.kind !== 'zoom_match';
      const lo = stitched ? match.outgoing.start : sc.start;
      const hi = (stitched ? match.incoming.end : sc.end) - 1e-9;
      for (let i = 0; i < n; i++) {
        const time = C.clamp(t + exposure*(i/(n-1) - .5), lo, hi);
        paint(time, frameIdx, i === Math.floor(n/2));
        // Running mean of opaque frames. The first sample replaces the previous exposure.
        accumulation.globalAlpha = 1/(i+1);
        accumulation.drawImage(cvs, 0, 0);
      }
      ctx.drawImage(accumulation.canvas, 0, 0, WIDTH, HEIGHT);
    };
    function motionProbe(t) {
      const sc=sceneAt(t), comp=sc.composition || sc.params?.composition || {};
      const match=matchAt(sc,t);
      if (match) {
        const dt=t-match.incoming.start;
        const span=Math.min(.22,(match.incoming.end-match.incoming.start)/2,
          (match.outgoing.end-match.outgoing.start)/2);
        return [dt<0?'100/0':'0/100',dt/span+(dt<0?1:0)];
      }
      const age=t-sc.start, p=age/Math.max(.1,sc.end-sc.start);
      const kind=transition(sc);
      if(sc.index && kind!=='none' && !matches.has(kind) && age<fadeTime(kind)){
        const u=age/fadeTime(kind);
        const base=['horizontal_wipe','diagonal_slash'].includes(kind)?'ease_in_out':'ease_out';
        return [sc.params?.transition_ease || comp.transition_ease || base,kind==='dip_black'?(2*u)%1:u];
      }
      if(comp.space_stage && config.space){
        const keys=config.space.keys, i=keys.findIndex(k=>k.t>t);
        if(i<1)return [null,1];
        const a=keys[i-1],b=keys[i];
        return [b.ease || 'cubic-bezier(0.333333,0,0.666667,1)', (t-a.t)/(b.t-a.t)];
      }
      if(comp.dialogue_stage) {
        const s=comp.dialogue_stage;
        if(s.layout==='comic')return age<.23?[s.ease||'ease_out',age/.23]:[null,1];
        return [s.ease||'ease_out',p];
      }
      if(comp.temperature_v3_stage) return global.CineTemperatureV3.probe(comp.temperature_v3_stage, age, sc.end-sc.start);
      if(comp.temperature_stage) return global.CineTemperature.probe(comp.temperature_stage, age, sc.end-sc.start);
      if(comp.atlas_stage) return global.CineSpatialAtlas.probe(comp.atlas_stage, t);
      const board=comp.spatial_board;
      if(board) {
        const key=board.track.find(k=>k.start<=t && t<k.end);
        if(key)return [key.ease || '80/80',(t-key.start)/(key.end-key.start)];
        const node=board.nodes.find(n=>t>=n.enter && t<n.enter+.48);
        if(node)return ['0/100',(t-node.enter)/.48];
        const active=board.nodes.filter(n=>[].concat(board.focus_node||[]).includes(n.id));
        const curve=active.find(n=>n.kind==='curve_plot');
        if(curve)return [curve.ease || '80/80',((t-curve.enter)%3)/3];
        const slider=active.find(n=>n.motion_ease && n.motion_ease!=='linear');
        if(slider)return [slider.motion_ease,1-Math.abs(t%2-1)];
        return [null,1];
      }
      for(const a of comp.assets || []) {
        const v=HEIGHT>WIDTH?a.vertical:null;
        const path=v?.path || a.path;
        for(const side of ['enter','exit']){
          const start=a[side+'_at'], len=Math.max(.02,a[side==='enter'?'fade_in':'fade_out']??.12);
          if(p>=start && p<start+len)return [a[side+'_ease']||a.ease||'ease_out',(p-start)/len];
        }
        const keys=v?.keyframes || a.keyframes || [];
        for(let i=1;i<keys.length;i++){
          const start=keys[i-1].at??(i-1)/(keys.length-1),end=keys[i].at??i/(keys.length-1);
          if(p>=start && p<end)return [keys[i].ease||a.path_ease||a.ease||'ease_in_out',(p-start)/(end-start)];
        }
        if(path){
          const start=path.start??0,end=path.end??1;
          if(p>=start && p<end)return [path.ease || a.path_ease || a.ease || 'ease_in_out',(p-start)/(end-start)];
        }
        if(a.motion?.ease)return [a.motion.ease,p];
      }
      if(comp.camera===false || comp.camera?.preset==='static' || !sc.composition)return [null,1];
      return [comp.camera?.ease || 'ease_in_out',p];
    }

    function drawProbe(t) {
      const [spec,phase]=motionProbe(t);
      ctx.save();
      ctx.translate(WIDTH-432,20);
      ctx.fillStyle='rgba(14,25,32,.95)';
      ctx.beginPath();ctx.roundRect(0,0,410,162,16);ctx.fill();
      ctx.translate(20,47);
      const value=C.velocityGraph(ctx,spec,phase,370,69,1/fps);
      ctx.textAlign='left';ctx.textBaseline='middle';ctx.font='bold 23px monospace';
      ctx.fillStyle='#83e4c9';
      ctx.fillText(spec || 'HOLD',0,-22,206);
      ctx.fillStyle='#ffcb70';
      ctx.fillText('v(t) '+value.toFixed(2)+'x',218,-22,155);
      ctx.fillStyle='#ffffff';
      ctx.fillText(global.__lastShutterAngle+'°   /   '+global.__lastShutterSamples+' samples   /   '+fps+' fps',0,92,370);
      ctx.restore();
    }

    global.__renderAt = (t, fi) => {
      global.__renderShutterAt(t, fi);
      if (config.debug_motion && SCENES.length) drawProbe(t);
    };

    // Only full-canvas atlas shots own every visible pixel (including captions).
    // Other stages may composite DOM text and must use a browser screenshot.
    let delivery, previousKey, previousJpeg;
    const stats = global.__exportStats = { reused:0, samples:0, painted:0 };
    function frameKey(sc,t) {
      const comp = boardOf(sc);
      if (!atlasOnly || config.debug_motion || config.force_blur || sc.params?.force_blur ||
          comp.force_blur || (GLOBAL_POST_FX !== false && comp.post_fx !== false) ||
          comp.particles || comp.editorial_quote || comp.overlays || comp.compare ||
          comp.crowd_sim || comp.stroke_paths || matchAt(sc,t) ||
          (sc.index && transition(sc)!=='none' && t-sc.start < fadeTime(transition(sc)))) return null;
      const key = global.CineSpatialAtlas.holdKey(comp.atlas_stage,t,WIDTH,HEIGHT);
      if (key === null) return null;
      const caption = SUBS.findIndex(s => t >= s.start && t < s.end);
      return sc.index + '/' + caption + '/' + key;
    }

    function exportFrame(t,fi) {
      const sc = sceneAt(t);
      const key = frameKey(sc,t);
      if (key !== null && key === previousKey) {
        stats.reused++;
        return delivery || cvs;
      }
      previousKey = previousJpeg = null;
      global.__renderAt(t,fi);
      stats.painted++;
      stats.samples += global.__lastShutterSamples;
      if (!boardOf(sc)?.atlas_stage || !stageEl.classList.contains('full-canvas')) return null;
      const w = Math.round(WIDTH * devicePixelRatio), h = Math.round(HEIGHT * devicePixelRatio);
      if (w !== cvs.width || h !== cvs.height) {
        if (!delivery || delivery.width !== w || delivery.height !== h) {
          delivery = document.createElement('canvas');
          delivery.width = w; delivery.height = h;
        }
        delivery.getContext('2d').drawImage(cvs,0,0,w,h);
      }
      previousKey = key;
      return delivery || cvs;
    }

    global.__atlasJPEG = (t,fi,quality) => {
      const target = exportFrame(t,fi);
      if (!target) return null;
      if (previousJpeg?.quality === quality) return previousJpeg.data;
      try {
        const encoded = target.toDataURL('image/jpeg',quality/100);
        if (!encoded.startsWith('data:image/jpeg;base64,')) return null;
        const data = encoded.slice(23);
        if (previousKey !== null) previousJpeg = {quality,data};
        return data;
      } catch { return null; }
    };

    // Annex B carries SPS/PPS with the first IDR of every independent scene.
    // Only accept presentation-order output: the remuxer assigns a CFR clock.
    let codec, failure, lastTimestamp, chunks;
    global.__encodeAtlas = async (start,end,first,last) => {
      if (!atlasOnly || !global.VideoEncoder) throw Error('WebCodecs requires an all-atlas stage and VideoEncoder');
      if (first) {
        failure = null;
        lastTimestamp = -1;
        const width = Math.round(WIDTH * devicePixelRatio);
        const height = Math.round(HEIGHT * devicePixelRatio);
        const options = {
          codec:'avc1.42002a', avc:{format:'annexb'}, width, height, framerate:fps,
          bitrate:Math.round(Math.max(2100000,width*height*fps*.105)),
          latencyMode:'realtime',
        };
        if (!(await VideoEncoder.isConfigSupported(options)).supported) throw Error('Unsupported AVC config');
        codec = new VideoEncoder({
          output(chunk) {
            if (chunk.timestamp <= lastTimestamp) failure = Error('Reordered video frames');
            lastTimestamp = chunk.timestamp;
            const data = new Uint8Array(chunk.byteLength);
            chunk.copyTo(data);
            chunks.push(data);
          },
          error(err) { failure = err; }
        });
        codec.configure(options);
      }
      chunks = [];
      for (let fi=start; fi<end; fi++) {
        const canvas = exportFrame(fi/fps,fi);
        const frame = new VideoFrame(canvas,{timestamp:Math.round(fi*1e6/fps)});
        try { codec.encode(frame,{keyFrame:(first && fi===start) || fi%fps===0}); }
        finally { frame.close(); }
      }
      await codec.flush();
      if (last) codec.close();
      if (failure) throw failure;
      if (chunks.length !== end-start) throw Error('Encoder dropped frames');
      let raw = '';
      for (const bytes of chunks) {
        for (let i=0;i<bytes.length;i+=16384) raw += String.fromCharCode(...bytes.subarray(i,i+16384));
      }
      return btoa(raw);
    };

    function paint(t, frameIdx, collect) {
      const cur = sceneAt(t);
      const dur = Math.max(0.1, cur.end - cur.start);
      const p = C.clamp((t - cur.start) / dur, 0, 1);

      const boxes = collect ? [] : null;
      drawSingleScene(cur, t, p, boxes, frameIdx);
      if (collect) lastAssetBoxes = boxes;

      const transType = transition(cur);
      const fadeInDur = fadeTime(transType);
      const spec = cur.params?.transition_ease || cur.composition?.transition_ease;
      const easeOut = u => C.applyEase(u, spec || 'ease_out');
      const match = matchAt(cur, t);
      if (match) {
        drawMatch(match, frameIdx);
      } else if (cur.index > 0 && !matches.has(transType) && transType !== 'none' && t-cur.start < fadeInDur) {
        const prev = SCENES[cur.index - 1];
        const u = C.clamp((t - cur.start) / fadeInDur, 0, 1);
        if (transType === 'dip_black') {
          if (u < 0.5) {
            drawSingleScene(prev, t, 1.0, null, frameIdx);
            ctx.save();
            ctx.fillStyle = `rgba(5, 8, 14, ${(easeOut(u / 0.5)).toFixed(3)})`;
            ctx.fillRect(0, 0, WIDTH, HEIGHT);
            ctx.restore();
          } else {
            ctx.save();
            ctx.fillStyle = `rgba(5, 8, 14, ${(1 - easeOut((u - 0.5) / 0.5)).toFixed(3)})`;
            ctx.fillRect(0, 0, WIDTH, HEIGHT);
            ctx.restore();
          }
        } else if (transType === 'diagonal_slash') {
          // V7.0 OP 刀锋斜切转场：闪光斜线横扫切开上一幕
          const eu = C.applyEase(u, spec);
          const slant = WIDTH * 0.28;
          const xTop = C.lerp(-slant, WIDTH + slant, eu);
          const xBot = xTop - slant;
          ctx.save();
          ctx.beginPath();
          ctx.moveTo(xTop, 0);
          ctx.lineTo(WIDTH + slant, 0);
          ctx.lineTo(WIDTH + slant, HEIGHT);
          ctx.lineTo(xBot, HEIGHT);
          ctx.closePath();
          ctx.clip();
          drawSingleScene(prev, t, 1.0, null, frameIdx);
          ctx.restore();

          // 锐利发光刀锋线
          const edgeA = Math.sin(u * Math.PI);
          ctx.save();
          ctx.strokeStyle = `rgba(255, 232, 178, ${(edgeA * 0.55).toFixed(3)})`;
          ctx.lineWidth = 22;
          ctx.beginPath(); ctx.moveTo(xTop, -20); ctx.lineTo(xBot, HEIGHT + 20); ctx.stroke();
          ctx.strokeStyle = `rgba(255, 255, 255, ${(edgeA * 0.95).toFixed(3)})`;
          ctx.lineWidth = 6;
          ctx.beginPath(); ctx.moveTo(xTop, -20); ctx.lineTo(xBot, HEIGHT + 20); ctx.stroke();
          ctx.restore();
        } else if (transType === 'horizontal_wipe') {
          const splitX = WIDTH * C.applyEase(u, spec);
          ctx.save();
          ctx.beginPath();
          ctx.rect(splitX, 0, WIDTH - splitX, HEIGHT);
          ctx.clip();
          drawSingleScene(prev, t, 1.0, null, frameIdx);
          ctx.restore();
        } else {
          const alphaPrev = 1 - easeOut(u);
          // Composite the complete scenes, even if a layer sets globalAlpha itself.
          if (!dissolveBuffer) {
            dissolveBuffer = document.createElement('canvas');
            dissolveBuffer.width = cvs.width;
            dissolveBuffer.height = cvs.height;
          }
          dissolveBuffer.getContext('2d').drawImage(ctx.canvas, 0, 0);
          ctx.save();
          drawSingleScene(prev, t, 1.0, null, frameIdx);
          ctx.restore();
          ctx.save();
          ctx.globalAlpha = 1 - alphaPrev;
          ctx.drawImage(dissolveBuffer, 0, 0, WIDTH, HEIGHT);
          ctx.restore();
          if (transType === 'light_leak') {
            const leakA = Math.sin(u * Math.PI) * 0.52;
            const lx = WIDTH * (0.2 + 0.6 * u);
            ctx.save();
            ctx.globalCompositeOperation = 'screen';
            const lg = ctx.createRadialGradient(lx, HEIGHT * 0.42, 20, lx, HEIGHT * 0.42, Math.max(WIDTH, HEIGHT) * 0.65);
            lg.addColorStop(0, `rgba(255, 226, 158, ${leakA.toFixed(3)})`);
            lg.addColorStop(0.45, `rgba(244, 152, 68, ${(leakA * 0.55).toFixed(3)})`);
            lg.addColorStop(1, 'rgba(244, 152, 68, 0)');
            ctx.fillStyle = lg;
            ctx.fillRect(0, 0, WIDTH, HEIGHT);
            ctx.restore();
          }
        }
      }
    }

    function updateOverlay(cur, t, p, frameIdx) {
      const shatter = !!(cur.composition || cur.params?.composition)?.shatter_stage;
      stageEl.classList.toggle('shatter', shatter);
      stageEl.classList.toggle('arena', !!(cur.composition || cur.params?.composition)?.arena_stage);
      const board = cur.composition || cur.params?.composition;
      stageEl.classList.toggle('full-canvas', !!(board?.atlas_stage || board?.temperature_stage || board?.temperature_v3_stage || board?.spatial_board || board?.space_stage || board?.agi_stage || board?.debate_stage || board?.prism_stage || board?.dialogue_stage));
      stageEl.classList.toggle('room', !!(cur.composition || cur.params?.composition)?.room_stage);
      const lab = !!(cur.composition || cur.params?.composition)?.hallucination_stage;
      stageEl.classList.toggle('lab', lab || !!board?.chat_stage);
      document.getElementById('hudChIdx').textContent =
        `CHAPTER ${String(cur.index + 1).padStart(2, '0')} / ${String(SCENES.length).padStart(2, '0')}`;
      document.getElementById('hudChName').textContent = cur.chapter || '';
      pills.forEach((pl, pi) => {
        pl.className = pi < cur.index ? 'ch-pill done' : (pi === cur.index ? 'ch-pill active' : 'ch-pill');
      });
      document.getElementById('hudFrame').textContent = 'FRAME ' + String((frameIdx || 0) + 1).padStart(6, '0');

      updateFlipClock(t, cur);

      const shEl = document.getElementById('skyHook');
      const hook = cur.params && cur.params.sky_hook;
      if (hook && hook.length >= 2) {
        shEl.style.opacity = C.clamp(C.easeOut(p / 0.18) * (p > 0.90 ? (1 - (p - 0.90) / 0.10) : 1), 0, 1).toFixed(3);
        document.getElementById('shL1').textContent = hook[0] || '';
        document.getElementById('shL2').textContent = hook[1] || '';
        document.getElementById('shL3').textContent = hook[2] || '';
        document.getElementById('shL1').style.opacity = C.easeOut(p / 0.16).toFixed(3);
        document.getElementById('shL2').style.opacity = C.easeOut((p - 0.14) / 0.20).toFixed(3);
        document.getElementById('shL3').style.opacity = C.easeOut((p - 0.34) / 0.22).toFixed(3);
      } else {
        shEl.style.opacity = '0';
      }

      const vcEl = document.getElementById('vCalli');
      const calli = cur.params && cur.params.calligraphy;
      if (calli && calli.length) {
        const vcIn = C.easeOut((p - 0.22) / 0.28);
        vcEl.style.opacity = vcIn.toFixed(3);
        vcEl.style.transform = `translateY(${((1 - vcIn) * 26).toFixed(1)}px)`;
        document.getElementById('vcMain').textContent = calli[0] || '';
        document.getElementById('vcSub').textContent = calli[1] || '';
      } else {
        vcEl.style.opacity = '0';
      }

      const ocEl = document.getElementById('outroCard');
      const outroCfg = (cur.params && cur.params.outro) || (cur.scene_id === 'starlight_outro' ? cur.params : null);
      if (outroCfg && (outroCfg.title || outroCfg.cta || cur.scene_id === 'starlight_outro')) {
        const oIn = C.easeOut(p / 0.24);
        ocEl.style.opacity = oIn.toFixed(3);
        ocEl.style.transform = `translateY(${((1 - oIn) * 20).toFixed(1)}px)`;
        document.getElementById('ocEye').textContent = outroCfg.eye || '';
        document.getElementById('ocTitle').textContent = outroCfg.title || '';
        document.getElementById('ocEn').textContent = outroCfg.en || '';
        const ctaEl = document.getElementById('ocCta');
        ctaEl.textContent = outroCfg.cta || '';
        ctaEl.style.display = outroCfg.cta ? 'inline-block' : 'none';
      } else {
        ocEl.style.opacity = '0';
      }

      const subWrap = document.getElementById('subWrap');
      const subEl = document.getElementById('subLine');
      const activeSubStyle = cur.subtitle_style || (cur.params && cur.params.subtitle_style) || GLOBAL_SUB_STYLE || 'cinema';
      if (subWrap) {
        subWrap.className = activeSubStyle && activeSubStyle !== 'cinema' ? ('style-' + activeSubStyle) : '';
      }
      let hitSub = null;
      for (let si = 0; si < SUBS.length; si++) {
        if (t >= SUBS[si].start && t <= SUBS[si].end) {
          hitSub = SUBS[si];
          break;
        }
      }
      if (hitSub && !board?.dialogue_stage && !board?.space_stage) {
        subEl.innerHTML = activeSubStyle === 'karaoke' ? renderKaraokeHtml(hitSub, t) : hitSub.html;
        subEl.classList.toggle('is-quote', !!hitSub.is_quote);
        if (activeSubStyle === 'kinetic_card') {
          const dtSub = Math.max(0, t - hitSub.start);
          const pop = C.easeOutBack(dtSub / 0.24);
          subEl.style.transform = `scale(${(0.92 + 0.08 * pop).toFixed(4)})`;
          subEl.style.opacity = C.clamp(C.easeOut(dtSub / 0.16), 0, 1).toFixed(3);
        } else {
          subEl.style.transform = '';
          subEl.style.opacity = '1';
        }
        if (subWrap) {
          subWrap.style.opacity = '1';
          subWrap.style.transform = lab || board?.chat_stage ?
            'scale(' + Math.min(1, WIDTH * .82 / Math.max(1, subEl.scrollWidth), HEIGHT * .052 / subWrap.offsetHeight) + ')' : shatter ?
            'scale(' + Math.min(1, WIDTH * .85 / Math.max(1, subEl.scrollWidth), HEIGHT * .1 / subWrap.offsetHeight) + ')' : '';
        }
      } else {
        subEl.innerHTML = '';
        subEl.style.opacity = '0';
        subEl.style.transform = '';
        if (subWrap) subWrap.style.opacity = '0';
      }
    };

    // 导演台画布直接拖拽交互 API（免刷新 iframe 60fps 实时重绘）
    global.__getSceneAssetBoxes = function () {
      return { sceneIndex: lastSceneIndex, width: WIDTH, height: HEIGHT, aspect: ASPECT, boxes: lastAssetBoxes };
    };

    global.__updateAssetTransform = function (sceneIdx, assetIdx, patch) {
      const sc = SCENES[sceneIdx];
      if (!sc || !sc.composition || !Array.isArray(sc.composition.assets)) return false;
      const a = sc.composition.assets[assetIdx];
      if (!a) return false;
      if (ASPECT === '9:16') {
        a.vertical = Object.assign({}, a.vertical || {}, patch);
      } else {
        Object.assign(a, patch);
      }
      global.__renderAt(lastRenderArgs[0], lastRenderArgs[1]);
      return true;
    };

    global.__assetsReady = HYBRID
      ? Promise.all([ready3D, ...Array.from(portraits.values(), img=>img.decode()), HYBRID.preloadAssets(SCENES, INLINE_ASSETS, INLINE_RIGS)]).then(() => {
          global.__renderAt(lastRenderArgs[0], lastRenderArgs[1]);
        })
      : Promise.resolve();

    global.__renderAt(...lastRenderArgs);
  }

  global.CineStageRuntime = { bootStage, momentumAt };
  if (global.__CINELOOM_CONFIG) {
    bootStage(global.__CINELOOM_CONFIG);
  }
})(window);
