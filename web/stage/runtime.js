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
        const board = comp.chat_stage || comp.dialogue_stage ? {...comp, sceneSeconds: sc.end - sc.start} : comp;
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

    let lastRenderArgs = [0.5, 15];

    global.__renderAt = function (t, frameIdx) {
      lastRenderArgs = [t, frameIdx];
      if (!SCENES.length) return;

      let cur = SCENES[SCENES.length - 1];
      for (let i = 0; i < SCENES.length; i++) {
        if (t >= SCENES[i].start && t < SCENES[i].end) {
          cur = SCENES[i];
          break;
        }
      }
      lastSceneIndex = cur.index;
      const dur = Math.max(0.1, cur.end - cur.start);
      const p = C.clamp((t - cur.start) / dur, 0, 1);

      const boxes = [];
      drawSingleScene(cur, t, p, boxes, frameIdx);
      lastAssetBoxes = boxes;

      const transType = cur.transition || (cur.params && cur.params.transition) || DEFAULT_TRANSITION;
      const fadeInDur = transType === 'dip_black' ? 0.54 : (transType === 'light_leak' ? 0.58 : 0.42);
      if (cur.index > 0 && transType !== 'none' && (t - cur.start) < fadeInDur) {
        const prev = SCENES[cur.index - 1];
        const u = C.clamp((t - cur.start) / fadeInDur, 0, 1);
        if (transType === 'dip_black') {
          if (u < 0.5) {
            drawSingleScene(prev, t, 1.0, null, frameIdx);
            ctx.save();
            ctx.fillStyle = `rgba(5, 8, 14, ${(C.easeOut(u / 0.5)).toFixed(3)})`;
            ctx.fillRect(0, 0, WIDTH, HEIGHT);
            ctx.restore();
          } else {
            ctx.save();
            ctx.fillStyle = `rgba(5, 8, 14, ${(1 - C.easeOut((u - 0.5) / 0.5)).toFixed(3)})`;
            ctx.fillRect(0, 0, WIDTH, HEIGHT);
            ctx.restore();
          }
        } else if (transType === 'diagonal_slash') {
          // V7.0 OP 刀锋斜切转场：闪光斜线横扫切开上一幕
          const eu = C.easeInOut(u);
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
          const splitX = WIDTH * C.easeInOut(u);
          ctx.save();
          ctx.beginPath();
          ctx.rect(splitX, 0, WIDTH - splitX, HEIGHT);
          ctx.clip();
          drawSingleScene(prev, t, 1.0, null, frameIdx);
          ctx.restore();
        } else {
          const alphaPrev = 1 - C.easeOut(u);
          // Composite the complete scenes, even if a layer sets globalAlpha itself.
          if (!dissolveBuffer) {
            dissolveBuffer = document.createElement('canvas');
            dissolveBuffer.width = WIDTH;
            dissolveBuffer.height = HEIGHT;
          }
          dissolveBuffer.getContext('2d').drawImage(ctx.canvas, 0, 0);
          ctx.save();
          drawSingleScene(prev, t, 1.0, null, frameIdx);
          ctx.restore();
          ctx.save();
          ctx.globalAlpha = 1 - alphaPrev;
          ctx.drawImage(dissolveBuffer, 0, 0);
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

      const shatter = !!(cur.composition || cur.params?.composition)?.shatter_stage;
      stageEl.classList.toggle('shatter', shatter);
      stageEl.classList.toggle('arena', !!(cur.composition || cur.params?.composition)?.arena_stage);
      const board = cur.composition || cur.params?.composition;
      stageEl.classList.toggle('full-canvas', !!(board?.space_stage || board?.agi_stage || board?.debate_stage || board?.prism_stage || board?.dialogue_stage));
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

    global.__renderAt(0.5, 15);
  }

  global.CineStageRuntime = { bootStage };
  if (global.__CINELOOM_CONFIG) {
    bootStage(global.__CINELOOM_CONFIG);
  }
})(window);
