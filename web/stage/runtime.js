/**
 * CineLoom Stage Runtime: 统一驱动经典场景 + 半程序化混合引擎 + HUD + 3D 翻页时钟 + 字幕。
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
    const HUD_OPTS = config.hud || {};

    const cvs = document.getElementById('bgCanvas');
    const ctx = cvs.getContext('2d');

    // 可选关闭取景框或底部经纬/帧号
    if (HUD_OPTS.show_brackets === false) {
      document.querySelectorAll('.bracket').forEach((el) => { el.style.display = 'none'; });
    }
    if (HUD_OPTS.show_frame === false) {
      const fEl = document.getElementById('hudFrame');
      if (fEl) fEl.style.display = 'none';
    }

    // 初始化顶部章节进度小胶囊
    const chBarsEl = document.getElementById('chBars');
    chBarsEl.innerHTML = '';
    SCENES.forEach(() => {
      const d = document.createElement('div');
      d.className = 'ch-pill';
      chBarsEl.appendChild(d);
    });
    const pills = Array.from(chBarsEl.children);

    const updateFlipClock = C.createFlipClockController(SCENES);

    function drawSingleScene(sc, t, p) {
      const comp = sc.composition || (sc.params && sc.params.composition);
      if (comp && HYBRID) {
        HYBRID.renderHybridScene(ctx, comp, t, p);
        return;
      }
      const fn = CLASSIC[sc.scene_id] || CLASSIC.starlight_outro;
      if (fn) fn(ctx, t, p);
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
      const dur = Math.max(0.1, cur.end - cur.start);
      const p = C.clamp((t - cur.start) / dur, 0, 1);

      // 1) 主画面绘制 + 0.42s 跨幕平滑溶叠
      drawSingleScene(cur, t, p);
      const fadeInDur = 0.42;
      if (cur.index > 0 && (t - cur.start) < fadeInDur) {
        const prev = SCENES[cur.index - 1];
        const alphaPrev = 1 - C.easeOut((t - cur.start) / fadeInDur);
        ctx.save();
        ctx.globalAlpha = alphaPrev;
        drawSingleScene(prev, t, 1.0);
        ctx.restore();
      }

      // 2) 顶部章节 HUD & 进度胶囊 & 实时帧号
      document.getElementById('hudChIdx').textContent =
        `CHAPTER ${String(cur.index + 1).padStart(2, '0')} / ${String(SCENES.length).padStart(2, '0')}`;
      document.getElementById('hudChName').textContent = cur.chapter || '';
      pills.forEach((pl, pi) => {
        pl.className = pi < cur.index ? 'ch-pill done' : (pi === cur.index ? 'ch-pill active' : 'ch-pill');
      });
      document.getElementById('hudFrame').textContent = 'FRAME ' + String((frameIdx || 0) + 1).padStart(6, '0');

      // 3) 3D 机械翻页时钟
      updateFlipClock(t, cur);

      // 4) 夜空大字钩子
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

      // 5) 右侧竖排烫金书法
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

      // 6) 结尾落版卡（支持任意场景通过 params.outro 或 scene_id === 'starlight_outro' 激活）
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

      // 7) 底部厚黑描边关键词高亮字幕
      const subEl = document.getElementById('subLine');
      let hit = '';
      for (let si = 0; si < SUBS.length; si++) {
        if (t >= SUBS[si].start && t <= SUBS[si].end) {
          hit = SUBS[si].html;
          break;
        }
      }
      subEl.innerHTML = hit;
      subEl.style.opacity = hit ? '1' : '0';
    };

    // 预加载所有外部 SVG / PNG 剪影素材后重绘首帧
    global.__assetsReady = HYBRID
      ? HYBRID.preloadAssets(SCENES, INLINE_ASSETS).then(() => {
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
