/**
 * CineLoom Semi-Procedural Hybrid Engine V5.0:
 *   - 2.5D 视差虚拟摄像机（按纵深图层差异化缩放与位移：Sky 0.22x / Hills 0.55x / Mid 1.0x / Fore 1.36x）
 *   - 关键词/台词驱动视觉脉冲（lightning_flash / rain_surge / star_burst / camera_shake / glow_pulse）
 *   - 16:9 横屏 (1920x1080) 与 9:16 竖屏 (1080x1920) 响应式双画幅自适应
 *   - 可插拔 SVG/PNG 剪影资产槽位（离屏统一着色 + 方向性逆光边缘光 + 6 种声明式微动效）
 */
(function (global) {
  'use strict';

  const C = global.CineCore;
  const { STARS, RAIN, SNOW, PETALS, BAMBOO_LEAVES, EMBERS } = C.POOLS;

  const SKY_PRESETS = {
    moonlit_night: { colors: ['#070C17', '#132036', '#1B2535'], horizon: 720 },
    rainy_dusk: { colors: ['#3C4952', '#52616B', '#677680'], horizon: 560 },
    bamboo_mist: { colors: ['#162629', '#253C40', '#3C595A'], horizon: 640 },
    crimson_gloom: {
      colors: ['#4C1E1A', '#703022', '#2A191F'],
      transition_to: ['#10121C', '#1C1822', '#13131A'],
      horizon: 630,
    },
    sunset_to_stars: {
      colors: ['#602416', '#B05226', '#EC9244'],
      transition_to: ['#070B18', '#111A30', '#202A44'],
      horizon: 695,
    },
    golden_dawn: {
      colors: ['#1A263D', '#5D4C52', '#E59F52'],
      transition_to: ['#26405E', '#8E6D58', '#F6C77E'],
      horizon: 685,
    },
    starlight_deep: { colors: ['#060A14', '#101A30', '#070B14'], horizon: 840 },
    indoor_dark: { colors: ['#0B0F17', '#0D121B', '#080B12'], horizon: 1080 },
    cyber_twilight: { colors: ['#060A1C', '#122246', '#1D4A62'], horizon: 660 },
    warm_study: { colors: ['#18120F', '#2F2018', '#4E3424'], horizon: 720 },
  };

  // -------------------------------------------------------------------
  // 响应式画幅坐标映射：让同一份 16:9 剧本在 9:16 竖屏上同样饱满协调
  // -------------------------------------------------------------------
  function isVertical() { return C.aspect === '9:16'; }

  function mapX(x16) {
    if (!isVertical()) return x16;
    // 将 1920 横向坐标柔性地压缩映射到 1080 竖屏中心视觉区，避免主体出界
    return C.lerp(72, C.W - 72, C.clamp(x16 / 1920, -0.1, 1.1));
  }

  function mapY(y16) {
    if (!isVertical()) return y16;
    // 16:9 的 [0..1080] 映射到 9:16 的竖屏视觉主舞台 [240..1620]（给顶部 HUD 和底部安全区留呼吸感）
    return 240 + (y16 / 1080) * 1380;
  }

  function mapHorizon(h16) {
    if (!isVertical()) return h16;
    return Math.round(280 + (h16 / 1080) * 1260);
  }

  function mapAssetBox(asset) {
    const hasExplicitH = asset.height !== undefined && Number(asset.height) > 0;
    const hasExplicitW = asset.width !== undefined && Number(asset.width) > 0;
    if (!isVertical()) {
      return {
        x: asset.x !== undefined ? asset.x : C.W * 0.5,
        y: asset.y !== undefined ? asset.y : C.H * 0.82,
        w: hasExplicitW ? Number(asset.width) : (hasExplicitH ? 0 : 360),
        h: hasExplicitH ? Number(asset.height) : 0,
      };
    }
    if (asset.vertical && typeof asset.vertical === 'object') {
      const v = asset.vertical;
      const vHasH = v.height !== undefined && Number(v.height) > 0;
      const vHasW = v.width !== undefined && Number(v.width) > 0;
      return {
        x: v.x !== undefined ? v.x : mapX(asset.x || 960),
        y: v.y !== undefined ? v.y : mapY(asset.y || 860),
        w: vHasW ? Number(v.width) : (vHasH ? 0 : (hasExplicitW ? Math.round(Number(asset.width) * 0.9) : (hasExplicitH ? 0 : 324))),
        h: vHasH ? Number(v.height) : (hasExplicitH ? Math.round(Number(asset.height) * 0.9) : 0),
      };
    }
    const scale = asset.layer === 'fore' ? 0.88 : 0.82;
    return {
      x: mapX(asset.x !== undefined ? asset.x : 960),
      y: mapY(asset.y !== undefined ? asset.y : 860),
      w: hasExplicitW ? Math.round(Number(asset.width) * scale) : (hasExplicitH ? 0 : Math.round(360 * scale)),
      h: hasExplicitH ? Math.round(Number(asset.height) * scale) : 0,
    };
  }

  // -------------------------------------------------------------------
  // 2.5D 视差虚拟摄像机 & 关键词视觉脉冲计算
  // -------------------------------------------------------------------
  function computeCueState(cues, t) {
    const state = { flash: 0, rainBoost: 0, starBurst: 0, shakeX: 0, shakeY: 0, glowBoost: 0 };
    if (!Array.isArray(cues) || !cues.length) return state;

    cues.forEach((cue, idx) => {
      const dt = t - cue.t;
      const dur = Math.max(0.2, cue.duration || 1.2);
      if (dt < 0 || dt > dur) return;
      const u = dt / dur;
      const power = cue.intensity !== undefined ? cue.intensity : 1.0;

      if (cue.action === 'lightning_flash') {
        // 电影感双闪闪电包络（主峰 + 二次回闪）
        const p1 = Math.exp(-Math.pow((u - 0.08) / 0.07, 2));
        const p2 = 0.65 * Math.exp(-Math.pow((u - 0.28) / 0.09, 2));
        state.flash = Math.max(state.flash, C.clamp((p1 + p2) * 0.72 * power, 0, 0.92));
      } else if (cue.action === 'rain_surge') {
        state.rainBoost = Math.max(state.rainBoost, Math.sin(u * Math.PI) * 0.95 * power);
      } else if (cue.action === 'star_burst') {
        state.starBurst = Math.max(state.starBurst, Math.sin(u * Math.PI) * 0.9 * power);
      } else if (cue.action === 'camera_shake') {
        const decay = (1 - u) * (1 - u) * 14 * power;
        state.shakeX += Math.sin(t * 48 + idx * 3.1) * decay;
        state.shakeY += Math.cos(t * 53 + idx * 2.3) * decay * 0.75;
      } else if (cue.action === 'glow_pulse') {
        state.glowBoost = Math.max(state.glowBoost, Math.sin(u * Math.PI) * 0.55 * power);
      }
    });
    return state;
  }

  function computeCamera(comp, t, p, cueState) {
    const camCfg = comp.camera;
    const preset = (camCfg && camCfg.preset) || (camCfg === false ? 'static' : 'dolly_in');
    const ep = C.applyEase(p, camCfg?.ease);

    let zoomFrom = 1.0, zoomTo = 1.038, panX = 0, panY = 0, handheld = 0.25;

    if (preset === 'static') {
      zoomFrom = 1.0; zoomTo = 1.0; panX = 0; panY = 0; handheld = 0;
    } else if (preset === 'dolly_in') {
      zoomFrom = 1.0; zoomTo = 1.075; panX = 0; panY = -12; handheld = 0.22;
    } else if (preset === 'dolly_out') {
      zoomFrom = 1.08; zoomTo = 1.0; panX = 0; panY = 10; handheld = 0.22;
    } else if (preset === 'pan_right') {
      zoomFrom = 1.04; zoomTo = 1.06; panX = -56; panY = 0; handheld = 0.2;
    } else if (preset === 'pan_left') {
      zoomFrom = 1.04; zoomTo = 1.06; panX = 56; panY = 0; handheld = 0.2;
    } else if (preset === 'crane_up') {
      zoomFrom = 1.04; zoomTo = 1.08; panX = 0; panY = 44; handheld = 0.2;
    } else if (preset === 'drift_handheld') {
      zoomFrom = 1.02; zoomTo = 1.055; panX = -22; panY = -10; handheld = 0.65;
    }

    if (camCfg && typeof camCfg === 'object') {
      if (camCfg.zoom_from !== undefined) zoomFrom = Number(camCfg.zoom_from);
      if (camCfg.zoom_to !== undefined) zoomTo = Number(camCfg.zoom_to);
      if (camCfg.pan_x !== undefined) panX = Number(camCfg.pan_x);
      if (camCfg.pan_y !== undefined) panY = Number(camCfg.pan_y);
      if (camCfg.handheld !== undefined) handheld = Number(camCfg.handheld);
    }

    const zoom = C.lerp(zoomFrom, zoomTo, ep);
    const tx = C.lerp(0, panX, ep) + Math.sin(t * 0.65) * 4.5 * handheld + (cueState.shakeX || 0);
    const ty = C.lerp(0, panY, ep) + Math.cos(t * 0.52) * 3.5 * handheld + (cueState.shakeY || 0);
    return { zoom, tx, ty };
  }

  function withParallax(ctx, cam, depthFactor, drawFn) {
    const z = 1 + (cam.zoom - 1) * depthFactor;
    const tx = cam.tx * depthFactor;
    const ty = cam.ty * depthFactor;
    ctx.save();
    ctx.translate(C.W * 0.5 + tx, C.H * 0.5 + ty);
    ctx.scale(z, z);
    ctx.translate(-C.W * 0.5, -C.H * 0.5);
    drawFn();
    ctx.restore();
  }

  // -------------------------------------------------------------------
  // 资产预加载与离屏剪影着色缓存（支持 P2-1 局部部件分层 SVG Rig）
  // -------------------------------------------------------------------
  const rawImageMap = new Map();
  const rawRigMap = new Map();
  const tintedCache = new Map();

  function loadImageFromUri(uri) {
    return new Promise((resolve) => {
      const img = new Image();
      img.crossOrigin = 'anonymous';
      img.onload = () => resolve(img);
      img.onerror = () => resolve(null);
      img.src = uri;
    });
  }

  async function preloadAssets(scenes, inlineAssetMap, inlineRigMap) {
    const needed = new Set();
    (scenes || []).forEach((sc) => {
      const comp = sc.composition || (sc.params && sc.params.composition);
      if (comp && Array.isArray(comp.assets)) {
        comp.assets.forEach((a) => {
          if (a && a.src) needed.add(String(a.src));
        });
      }
      if (comp && Array.isArray(comp.actors)) {
        comp.actors.forEach((ac) => {
          if (ac && ac._pack_asset && ac._pack_asset.src) needed.add(String(ac._pack_asset.src));
        });
      }
      if (comp && comp.background_image && comp.background_image.src) {
        needed.add(String(comp.background_image.src));
      }
      if (comp && comp.quill_manuscript && comp.quill_manuscript.quill_src) {
        needed.add(String(comp.quill_manuscript.quill_src));
      }
      if (comp && comp.portrait_parade && Array.isArray(comp.portrait_parade.items)) {
        comp.portrait_parade.items.forEach((it) => {
          if (it && typeof it === 'object' && it.src) needed.add(String(it.src));
        });
      }
      if (comp && comp.diagonal_split && typeof comp.diagonal_split === 'object') {
        ['left', 'right'].forEach((side) => {
          const sObj = comp.diagonal_split[side];
          const sa = sObj && sObj.asset;
          if (sa && sa.src) needed.add(String(sa.src));
          const sac = sObj && sObj.actor;
          if (sac && sac._pack_asset && sac._pack_asset.src) needed.add(String(sac._pack_asset.src));
        });
      }
      if (comp && comp.shatter_stage) {
        const { src, guide_src, character, cast } = comp.shatter_stage;
        [src, guide_src, character?.src].forEach(key => { if (key) needed.add(String(key)); });
        if (Array.isArray(cast)) cast.forEach(member => {
          if (member?.src) needed.add(String(member.src));
        });
      }
      for (const node of comp?.spatial_board?.nodes || []) if (node.src) needed.add(node.src);
      for (const m of comp?.atlas_stage?.take?.cast || []) needed.add(m.src);
      for (const panel of comp?.atlas_stage?.panels || []) if (panel.src) needed.add(panel.src);
      for (const node of comp?.atlas_stage?.nodes || []) {
        if (node.src) needed.add(node.src);
        if (node.thumb) needed.add(node.thumb);
        for (const gSrc of node.gallery || []) if (typeof gSrc === 'string' && gSrc) needed.add(gSrc);
      }
      // Performance actions may change the standee sprite after the first frame.
      // Preload the compiled choices so seeking directly to a reaction works.
      for (const cue of comp?.atlas_stage?.motion || []) {
        if (cue.resolved_src) needed.add(cue.resolved_src);
      }
      for (const turn of comp?.atlas_stage?.dialogue?.turns || []) {
        if (turn.resolved_src) needed.add(turn.resolved_src);
        if (turn.listener_src) needed.add(turn.listener_src);
      }
      for (const stage of [comp?.micro_stage, comp?.hallucination_stage, comp?.arena_stage, comp?.room_stage, comp?.agi_stage, comp?.debate_stage, comp?.chat_stage, comp?.prism_stage, comp?.dialogue_stage, comp?.temperature_stage, comp?.temperature_v3_stage]) {
        if (!stage) continue;
        const { guide_src, src, cast, rows } = stage;
        if (stage === comp.dialogue_stage && stage.layout === "comic") {
          for (const panel of stage.page || [])
            for (const member of panel.cast) needed.add(member.src);
        }
        if (stage === comp.room_stage) {
          for (const key of ["bg_src", "outside_src", "inside_src"]) {
            if (stage[key]) needed.add(String(stage[key]));
          }
        }
        if (Array.isArray(rows)) rows.forEach(row => {
          if (row?.src) needed.add(String(row.src));
        });
        if (guide_src) needed.add(String(guide_src));
        if (src) needed.add(String(src));
        if (Array.isArray(cast)) cast.forEach(member => {
          if (member && member.src) needed.add(String(member.src));
        });
      }
      if (comp && comp.cyber_stage && typeof comp.cyber_stage === 'object') {
        const cs = comp.cyber_stage;
        ['think_src', 'point_src', 'src'].forEach((k) => {
          if (cs[k]) needed.add(String(cs[k]));
        });
        ['panels', 'items', 'cast'].forEach((lk) => {
          if (Array.isArray(cs[lk])) {
            cs[lk].forEach((it) => {
              if (it && typeof it === 'object' && it.src) needed.add(String(it.src));
            });
          }
        });
      }
    });
    const jobs = Array.from(needed).map(async (src) => {
      if (!rawImageMap.has(src)) {
        const uri = (inlineAssetMap && inlineAssetMap[src]) || src;
        const img = await loadImageFromUri(uri);
        if (img) rawImageMap.set(src, src.startsWith('character_packs/antigravity/') ? C.keyPaper(img) : img);
      }
      if (inlineRigMap && inlineRigMap[src] && !rawRigMap.has(src)) {
        const rigSpec = inlineRigMap[src];
        const baseImg = rigSpec.base ? await loadImageFromUri(rigSpec.base) : null;
        const partEntries = [];
        for (const pt of (rigSpec.parts || [])) {
          const pImg = pt.uri ? await loadImageFromUri(pt.uri) : null;
          if (pImg) {
            partEntries.push({
              id: pt.id,
              role: pt.role || pt.id,
              z: pt.z || (pt.role === 'hair_flow' || pt.role === 'hair_back' ? 'back' : 'front'),
              img: pImg,
              pivot_x: pt.pivot_x !== undefined ? pt.pivot_x : 0.5,
              pivot_y: pt.pivot_y !== undefined ? pt.pivot_y : 0.5,
            });
          }
        }
        if (baseImg && partEntries.length) {
          rawRigMap.set(src, { baseImg, parts: partEntries });
        }
      }
    });
    await Promise.all(jobs);
  }

  function renderImageToTintedCanvas(img, cacheKey, tint, rimLight, blurPx) {
    if (!img) return null;
    const effBlur = Math.max(0, Math.min(6, Number(blurPx) || 0));
    const fullKey = effBlur > 0.15 ? `${cacheKey}|b:${effBlur.toFixed(1)}` : cacheKey;
    if (tintedCache.has(fullKey)) return tintedCache.get(fullKey);

    const rimPad = rimLight
      ? Math.ceil((rimLight.blur || 6) * 2 + Math.max(Math.abs(rimLight.dx || 4), Math.abs(rimLight.dy || -2)) + 6)
      : 2;
    const pad = rimPad + (effBlur > 0.15 ? Math.ceil(effBlur * 3) : 0);
    const iw = Math.max(16, img.naturalWidth || img.width || 400);
    const ih = Math.max(16, img.naturalHeight || img.height || 400);
    const scale = Math.min(1, 1536 / Math.max(iw, ih));
    const dw = Math.round(iw * scale);
    const dh = Math.round(ih * scale);

    const out = document.createElement('canvas');
    out.width = dw + pad * 2;
    out.height = dh + pad * 2;
    const octx = out.getContext('2d');

    let bodyCanvas = img;
    if (tint && tint !== 'original') {
      const tmp = document.createElement('canvas');
      tmp.width = dw; tmp.height = dh;
      const tctx = tmp.getContext('2d');
      tctx.drawImage(img, 0, 0, dw, dh);
      tctx.globalCompositeOperation = 'source-in';
      tctx.fillStyle = tint;
      tctx.fillRect(0, 0, dw, dh);
      bodyCanvas = tmp;
    }

    if (rimLight) {
      const glowTmp = document.createElement('canvas');
      glowTmp.width = dw; glowTmp.height = dh;
      const gctx = glowTmp.getContext('2d');
      gctx.drawImage(img, 0, 0, dw, dh);
      gctx.globalCompositeOperation = 'source-in';
      gctx.fillStyle = rimLight.color || '#F5BE68';
      gctx.fillRect(0, 0, dw, dh);

      const baseA = C.clamp(rimLight.alpha !== undefined ? rimLight.alpha : 0.42, 0, 1);
      const rBlur = Math.min(8, rimLight.blur !== undefined ? rimLight.blur : 5);
      octx.save();
      octx.globalAlpha = baseA * 0.55;
      octx.filter = `blur(${(rBlur + effBlur).toFixed(1)}px)`;
      octx.drawImage(glowTmp, pad + (rimLight.dx || 4), pad + (rimLight.dy || -2), dw, dh);
      octx.restore();

      octx.save();
      octx.globalAlpha = baseA * 0.85;
      if (effBlur > 0.15) octx.filter = `blur(${effBlur.toFixed(1)}px)`;
      octx.drawImage(glowTmp, pad + Math.sign(rimLight.dx || 3) * 2.2, pad + Math.sign(rimLight.dy || -1) * 1.4, dw, dh);
      octx.restore();
    }

    // 前景景深虚化直接预烘焙到离屏缓存（全片仅计算一次，逐帧零 CPU 模糊开销）
    octx.save();
    if (effBlur > 0.15) octx.filter = `blur(${effBlur.toFixed(1)}px)`;
    octx.drawImage(bodyCanvas, pad, pad, dw, dh);
    octx.restore();

    out._pad = pad; out._dw = dw; out._dh = dh;
    tintedCache.set(fullKey, out);
    return out;
  }

  function getTintedAssetCanvas(src, tint, rimLight, blurPx) {
    const img = rawImageMap.get(src);
    if (!img) return null;

    const rimKey = rimLight
      ? `${rimLight.color || '#F5BE68'}_${rimLight.dx || 4}_${rimLight.dy || -2}_${rimLight.blur || 5}_${rimLight.alpha || 0.42}`
      : 'none';
    const key = `${src}|${tint || 'original'}|${rimKey}`;
    return renderImageToTintedCanvas(img, key, tint, rimLight, blurPx);
  }

  function getTintedRigCanvases(src, tint, rimLight, blurPx, accentColor) {
    const rig = rawRigMap.get(src);
    if (!rig) return null;
    const rimKey = rimLight
      ? `${rimLight.color || '#F5BE68'}_${rimLight.dx || 4}_${rimLight.dy || -2}_${rimLight.blur || 5}_${rimLight.alpha || 0.42}`
      : 'none';
    const baseCanvas = renderImageToTintedCanvas(rig.baseImg, `${src}::base|${tint || 'original'}|${rimKey}`, tint, rimLight, blurPx);
    if (!baseCanvas) return null;
    const parts = rig.parts.map((pt) => {
      let partTint = tint;
      let partRim = rimLight;
      if (pt.role === 'flame' || pt.role === 'exhaust') {
        partTint = tint === 'original' ? 'original' : '#FFB85C';
        partRim = { color: '#FFE49E', dx: 0, dy: 0, blur: 6, alpha: 0.7 };
      } else if (accentColor && (pt.role === 'cloak' || pt.role === 'flag' || pt.role === 'sail' || pt.role === 'accent' || pt.role === 'scarf')) {
        partTint = accentColor;
        partRim = { color: accentColor, dx: 0, dy: 0, blur: 4, alpha: 0.48 };
      }
      const pCanvas = renderImageToTintedCanvas(
        pt.img,
        `${src}::part:${pt.id}|${partTint || 'original'}|${rimKey}|acc:${accentColor || ''}`,
        partTint,
        partRim,
        blurPx
      );
      return {
        id: pt.id,
        role: pt.role,
        z: pt.z || 'front',
        pivot_x: pt.pivot_x,
        pivot_y: pt.pivot_y,
        canvas: pCanvas,
      };
    }).filter((p) => !!p.canvas);
    return { baseCanvas, parts };
  }

  // -------------------------------------------------------------------
  // 各图层绘制器
  // -------------------------------------------------------------------
  function renderSky(ctx, comp, p, cueState) {
    const skyCfg = comp.sky || {};
    const preset = SKY_PRESETS[skyCfg.preset] || SKY_PRESETS.moonlit_night;
    const rawHorizon = skyCfg.horizon !== undefined ? skyCfg.horizon : preset.horizon;
    const horizon = mapHorizon(rawHorizon);
    const baseCols = skyCfg.colors || preset.colors;
    const targetCols = skyCfg.transition_to || preset.transition_to || null;
    const mixStart = skyCfg.transition_start !== undefined ? skyCfg.transition_start : 0.14;
    const mixSpan = skyCfg.transition_span !== undefined ? skyCfg.transition_span : 0.72;
    const transMix = targetCols ? C.easeInOut((p - mixStart) / Math.max(0.05, mixSpan)) : 0;

    const grad = ctx.createLinearGradient(0, 0, 0, horizon);
    const n = baseCols.length;
    for (let i = 0; i < n; i++) {
      const stop = n === 1 ? 0 : i / (n - 1);
      let col = targetCols ? C.mixRGB(baseCols[i], targetCols[Math.min(i, targetCols.length - 1)], transMix) : baseCols[i];
      if (cueState.flash > 0.01) {
        col = C.mixRGB(col, '#DCE9FF', cueState.flash * 0.65);
      }
      grad.addColorStop(stop, col);
    }
    ctx.fillStyle = grad;
    ctx.fillRect(-160, -160, C.W + 320, Math.max(horizon, C.H) + 320);

    return { horizon, transMix };
  }

  function renderCelestial(ctx, comp, t, p, skyState, cueState) {
    const cel = comp.celestial || {};
    const { horizon, transMix } = skyState;

    if (cel.type === 'sun') {
      const sunX = mapX(cel.x !== undefined ? cel.x : 1040);
      const startY = mapY(cel.y !== undefined ? cel.y : 520);
      const endY = mapY(cel.end_y !== undefined ? cel.end_y : (cel.y !== undefined ? cel.y : 520));
      const sunY = C.lerp(startY, endY, C.easeInOut(p / 0.85));
      const radius = (cel.radius || 96) * (isVertical() ? 0.92 : 1.0);
      const fadeOutAt = cel.fade_out_at !== undefined ? cel.fade_out_at : (endY > horizon ? 0.56 : 1.5);
      const sunVis = fadeOutAt < 1.0 ? C.clamp(1 - (p - fadeOutAt) / 0.30, 0, 1) : 1.0;

      if (sunVis > 0.01) {
        const rays = cel.god_rays;
        if (rays) {
          ctx.save();
          ctx.beginPath(); ctx.rect(-180, -180, C.W + 360, horizon + 180); ctx.clip();
          ctx.translate(sunX, sunY);
          ctx.rotate(t * (rays.speed !== undefined ? rays.speed : 0.045));
          const nRays = rays.count || 16;
          const rAlpha = ((rays.alpha !== undefined ? rays.alpha : 0.25) + cueState.glowBoost * 0.16) * sunVis;
          const rayCol = rays.color || '#FFE296';
          const rayR = Math.max(C.W, C.H) * 0.9;
          for (let ri = 0; ri < nRays; ri++) {
            const a0 = (ri / nRays) * Math.PI * 2;
            const a1 = a0 + (Math.PI / nRays) * 0.60;
            const rg = ctx.createRadialGradient(0, 0, radius * 0.6, 0, 0, rayR);
            rg.addColorStop(0, C.rgbaFromHex(rayCol, rAlpha));
            rg.addColorStop(0.55, C.rgbaFromHex(rayCol, rAlpha * 0.35));
            rg.addColorStop(1, C.rgbaFromHex(rayCol, 0));
            ctx.fillStyle = rg;
            ctx.beginPath(); ctx.moveTo(0, 0); ctx.arc(0, 0, rayR, a0, a1); ctx.closePath(); ctx.fill();
          }
          ctx.restore();
        }

        ctx.save();
        ctx.beginPath(); ctx.rect(-180, -180, C.W + 360, horizon + 180); ctx.clip();
        const haloR = radius * (3.5 + cueState.glowBoost * 0.8);
        const sHalo = ctx.createRadialGradient(sunX, sunY, radius * 0.45, sunX, sunY, haloR);
        sHalo.addColorStop(0, C.rgbaFromHex(cel.color || '#FFF4CC', 0.95 * sunVis));
        sHalo.addColorStop(0.38, C.rgbaFromHex(cel.halo_color || '#F6A248', 0.46 * sunVis));
        sHalo.addColorStop(1, C.rgbaFromHex(cel.halo_color || '#F6A248', 0));
        ctx.fillStyle = sHalo;
        ctx.beginPath(); ctx.arc(sunX, sunY, haloR, 0, Math.PI * 2); ctx.fill();

        ctx.fillStyle = cel.color || '#FFF4CC';
        ctx.globalAlpha = sunVis;
        ctx.beginPath(); ctx.arc(sunX, sunY, radius, 0, Math.PI * 2); ctx.fill();
        ctx.restore();
      }
      skyState.sunX = sunX;
      skyState.sunVis = sunVis;
    }

    if (cel.type === 'moon') {
      const mx = mapX(cel.x !== undefined ? cel.x : 1560);
      const my = isVertical() ? 400 : (cel.y !== undefined ? cel.y : 168);
      const r = (cel.radius || 62) * (isVertical() ? 0.88 : 1.0);
      const haloR = r * (6.4 + cueState.glowBoost * 1.2);
      const halo = ctx.createRadialGradient(mx, my, r * 0.6, mx, my, haloR);
      halo.addColorStop(0, 'rgba(255,244,208,0.40)');
      halo.addColorStop(0.32, 'rgba(218,225,245,0.14)');
      halo.addColorStop(1, 'rgba(20,30,52,0)');
      ctx.fillStyle = halo;
      ctx.beginPath(); ctx.arc(mx, my, haloR, 0, Math.PI * 2); ctx.fill();
      ctx.fillStyle = cel.color || '#FFF5D6';
      ctx.beginPath(); ctx.arc(mx, my, r, 0, Math.PI * 2); ctx.fill();
      skyState.sunX = mx;
      skyState.sunVis = 0.65;
    }

    const starsCfg = cel.stars;
    if (starsCfg) {
      const mode = starsCfg.mode || 'always';
      const count = C.clamp(starsCfg.count || 160, 10, STARS.length);
      const reveal = mode === 'reveal_with_night' ? C.clamp(transMix + cueState.starBurst * 0.5, 0, 1) : 1.0;

      if (reveal > 0.06) {
        if (starsCfg.milky_way) {
          ctx.save();
          ctx.translate(C.W * 0.55, horizon * 0.42); ctx.rotate(-0.30);
          const mw = ctx.createRadialGradient(0, 0, 30, 0, 0, Math.max(C.W, C.H) * 0.45);
          mw.addColorStop(0, `rgba(170,205,255,${((0.12 + cueState.starBurst * 0.14) * reveal).toFixed(3)})`);
          mw.addColorStop(1, 'rgba(170,205,255,0)');
          ctx.fillStyle = mw; ctx.scale(1.8, 0.42);
          ctx.beginPath(); ctx.arc(0, 0, 620, 0, Math.PI * 2); ctx.fill();
          ctx.restore();
        }
        const maxAlpha = C.clamp((starsCfg.alpha !== undefined ? starsCfg.alpha : 0.92) + cueState.starBurst * 0.35, 0, 1);
        STARS.slice(0, count).forEach((st) => {
          const vis = mode === 'reveal_with_night' ? C.easeOut((reveal - st.appear * 0.72) / 0.35) : 1.0;
          if (vis <= 0.01) return;
          const tw = 0.55 + 0.45 * Math.sin(t * 3.8 + st.ph);
          const sx = starsCfg.drift ? (((st.u * C.W + t * 5) % C.W + C.W) % C.W) : (st.u * C.W);
          const sy = st.v * horizon * 0.95;
          const sr = st.r * (1 + cueState.starBurst * 0.45);
          ctx.fillStyle = st.col;
          ctx.globalAlpha = vis * tw * maxAlpha;
          ctx.beginPath(); ctx.arc(sx, sy, sr, 0, Math.PI * 2); ctx.fill();
          if ((st.r > 2.75 || cueState.starBurst > 0.35 && st.r > 2.1) && vis > 0.5) {
            ctx.strokeStyle = st.col; ctx.lineWidth = 1.1; ctx.globalAlpha = vis * tw * 0.55;
            const arm = 9 + cueState.starBurst * 6;
            ctx.beginPath();
            ctx.moveTo(sx - arm, sy); ctx.lineTo(sx + arm, sy);
            ctx.moveTo(sx, sy - arm); ctx.lineTo(sx, sy + arm);
            ctx.stroke();
          }
        });
        ctx.globalAlpha = 1;
      }
    }
  }

  function renderCloudsAndHills(ctx, comp, t, skyState) {
    const bd = comp.backdrop || {};
    const { horizon, transMix } = skyState;

    if (bd.clouds) {
      const cCfg = bd.clouds;
      const count = cCfg.count || 3;
      const spd = cCfg.speed !== undefined ? cCfg.speed : 16;
      const alpha = cCfg.alpha !== undefined ? cCfg.alpha : 0.38;
      const baseCol = cCfg.color || '#1D2D44';
      const col = cCfg.transition_to ? C.mixRGB(baseCol, cCfg.transition_to, transMix) : baseCol;
      for (let i = 0; i < count; i++) {
        const cx = (((260 + i * (C.W * 0.36) + t * spd * (0.8 + (i % 3) * 0.25)) % (C.W + 460)) + (C.W + 460)) % (C.W + 460) - 230;
        const cy = (isVertical() ? 380 : 145) + (i % 3) * 76;
        const sc = (isVertical() ? 1.05 : 1.25) + (i % 3) * 0.28;
        C.drawCloud(ctx, cx, cy, sc, col, alpha);
      }
    }

    if (Array.isArray(bd.hills)) {
      bd.hills.forEach((hl) => {
        const col = hl.transition_to ? C.mixRGB(hl.color || '#152030', hl.transition_to, transMix) : (hl.color || '#152030');
        const by = hl.base_y !== undefined ? mapHorizon(hl.base_y) : horizon + 12;
        C.drawHills(ctx, by, hl.amp || 58, hl.freq || 0.0025, hl.phase || 0.8, col, C.W, C.H);
      });
    }
  }

  function renderTerrainAndWindow(ctx, comp, t, skyState, cueState) {
    const bd = comp.backdrop || {};
    const { horizon, transMix } = skyState;

    if (bd.water) {
      const wt = bd.water;
      const wy0 = wt.y !== undefined ? mapHorizon(wt.y) : horizon;
      const topC = wt.transition_top ? C.mixRGB(wt.color_top || '#243C48', wt.transition_top, transMix) : (wt.color_top || '#243C48');
      const botC = wt.color_bot || '#09111A';
      const seaG = ctx.createLinearGradient(0, wy0, 0, C.H + 160);
      seaG.addColorStop(0, topC);
      seaG.addColorStop(1, botC);
      ctx.fillStyle = seaG;
      ctx.fillRect(-160, wy0, C.W + 320, C.H - wy0 + 220);

      if (wt.style === 'waves') {
        ctx.strokeStyle = 'rgba(182, 206, 214, 0.24)';
        ctx.lineWidth = 2.6; ctx.lineCap = 'round';
        const rows = isVertical() ? 10 : 7;
        for (let row = 0; row < rows; row++) {
          const wy = wy0 + 42 + row * 78;
          const spd = (row % 2 === 0 ? -1 : 1) * (18 + row * 5);
          for (let col = -1; col < 14; col++) {
            const wx = ((col * 168 + row * 72 + t * spd) % (C.W + 220) + (C.W + 220)) % (C.W + 220) - 110;
            const bob = Math.sin(t * 2.2 + col + row) * 3.5;
            ctx.beginPath(); ctx.arc(wx, wy + bob, 16 + row * 1.2, Math.PI * 1.12, Math.PI * 1.88); ctx.stroke();
          }
        }
      } else if (wt.style === 'shimmer') {
        const refX = wt.reflection_x !== undefined ? mapX(wt.reflection_x) : (skyState.sunX || C.W * 0.54);
        const sunVis = skyState.sunVis !== undefined ? skyState.sunVis : 0.8;
        const bands = isVertical() ? 22 : 16;
        for (let wi = 0; wi < bands; wi++) {
          const wy = wy0 + 18 + wi * 24;
          const spread = (isVertical() ? 135 : 160) - wi * 4.5;
          const wx = refX + Math.sin(t * 2.8 + wi * 1.1) * 24;
          ctx.fillStyle = C.mixRGB(wt.shimmer_color || '#FFC66C', wt.shimmer_night || '#A0C8F5', transMix);
          ctx.globalAlpha = Math.max(0.04, (0.38 - wi * 0.015) * (0.42 + 0.55 * sunVis + 0.22 * transMix));
          ctx.beginPath();
          ctx.ellipse(wx, wy, Math.max(22, spread * (0.65 + 0.35 * Math.sin(t * 3.4 + wi))), 3.5, 0, 0, Math.PI * 2);
          ctx.fill();
        }
        ctx.globalAlpha = 1;
      }
    }

    if (bd.ground) {
      const gr = bd.ground;
      const gy = mapHorizon(gr.y !== undefined ? gr.y : 770);
      const gGrad = ctx.createLinearGradient(0, gy, 0, C.H + 160);
      gGrad.addColorStop(0, gr.color_top || '#131922');
      gGrad.addColorStop(1, gr.color_bot || '#070A10');
      ctx.fillStyle = gGrad;
      if (gr.slope) {
        ctx.beginPath();
        ctx.moveTo(-160, C.H + 160);
        ctx.lineTo(-160, gy);
        ctx.quadraticCurveTo(C.W * 0.35, gy - (gr.slope_h || 42), C.W * 0.68, gy + 16);
        ctx.quadraticCurveTo(C.W * 0.86, gy + 36, C.W + 160, gy - 12);
        ctx.lineTo(C.W + 160, C.H + 160);
        ctx.closePath();
        ctx.fill();
      } else {
        ctx.fillRect(-160, gy, C.W + 320, C.H - gy + 220);
      }
    }

    if (bd.window_arch) {
      const wa = bd.window_arch;
      const wx = mapX(wa.x !== undefined ? wa.x : 390);
      const wy = mapY(wa.y !== undefined ? wa.y : 190);
      const ww = (wa.w || 356) * (isVertical() ? 0.9 : 1.0);
      const wh = (wa.h || 540) * (isVertical() ? 0.9 : 1.0);

      ctx.save();
      ctx.beginPath();
      ctx.moveTo(wx, wy + wh); ctx.lineTo(wx, wy + ww / 2);
      ctx.arc(wx + ww / 2, wy + ww / 2, ww / 2, Math.PI, 0);
      ctx.lineTo(wx + ww, wy + wh); ctx.closePath(); ctx.clip();

      const flash = Math.max(cueState.flash, (wa.lightning && Math.sin(t * 1.9) > 0.96) ? 0.28 : 0);
      const wSky = ctx.createLinearGradient(wx, wy, wx, wy + wh);
      wSky.addColorStop(0, C.mixRGB('#162234', '#86A4C8', flash));
      wSky.addColorStop(1, C.mixRGB('#223246', '#98B5D8', flash));
      ctx.fillStyle = wSky;
      ctx.fillRect(wx, wy, ww, wh);

      if (wa.rain !== false) {
        ctx.strokeStyle = 'rgba(210,228,244,0.42)'; ctx.lineWidth = 2;
        RAIN.slice(0, 48).forEach((rd) => {
          const rx = wx + ((rd.x - t * rd.spd * 0.25) % (ww + 80) + (ww + 80)) % (ww + 80) - 20;
          const ry = wy + ((rd.y + t * rd.spd) % wh);
          ctx.beginPath(); ctx.moveTo(rx, ry); ctx.lineTo(rx - 9, ry + 34); ctx.stroke();
        });
      }
      ctx.restore();

      ctx.strokeStyle = '#181E28'; ctx.lineWidth = 14;
      ctx.beginPath();
      ctx.moveTo(wx, wy + wh); ctx.lineTo(wx, wy + ww / 2);
      ctx.arc(wx + ww / 2, wy + ww / 2, ww / 2, Math.PI, 0);
      ctx.lineTo(wx + ww, wy + wh); ctx.closePath(); ctx.stroke();
      ctx.lineWidth = 7;
      ctx.beginPath();
      ctx.moveTo(wx + ww / 2, wy); ctx.lineTo(wx + ww / 2, wy + wh);
      ctx.moveTo(wx, wy + wh * 0.52); ctx.lineTo(wx + ww, wy + wh * 0.52);
      ctx.moveTo(wx, wy + wh * 0.78); ctx.lineTo(wx + ww, wy + wh * 0.78);
      ctx.stroke();
    }
  }

  function renderLights(ctx, comp, t, cueState) {
    if (!Array.isArray(comp.lights)) return;
    comp.lights.forEach((lt, idx) => {
      const flk = lt.flicker ? (0.93 + 0.07 * Math.sin(t * 6.8 + idx) + 0.03 * Math.cos(t * 13.0)) : 1.0;
      const baseAlpha = C.clamp(((lt.alpha !== undefined ? lt.alpha : 0.55) + cueState.glowBoost * 0.25) * flk, 0, 1);
      const color = lt.color || '#FFDC8C';

      if (lt.type === 'beam_cone') {
        const x = mapX(lt.x || 960);
        const y = mapY(lt.y || 420);
        const wt = (lt.w_top || 90) * 0.5;
        const wb = (lt.w_bot || 460) * 0.5 * (isVertical() ? 0.8 : 1.0);
        const h = (lt.h || 560) * (isVertical() ? 1.15 : 1.0);
        const skew = lt.skew || 0;
        const grad = ctx.createLinearGradient(x, y, x + skew, y + h);
        grad.addColorStop(0, C.rgbaFromHex(color, baseAlpha));
        grad.addColorStop(0.55, C.rgbaFromHex(color, baseAlpha * 0.36));
        grad.addColorStop(1, C.rgbaFromHex(color, 0.01));
        ctx.fillStyle = grad;
        ctx.beginPath();
        ctx.moveTo(x - wt, y); ctx.lineTo(x + wt, y);
        ctx.lineTo(x + skew + wb, y + h); ctx.lineTo(x + skew - wb, y + h);
        ctx.closePath(); ctx.fill();
      } else {
        const x = mapX(lt.x || 960);
        const y = mapY(lt.y || 540);
        const r = (lt.radius || 220) * (1 + cueState.glowBoost * 0.25) * (lt.flicker ? (0.96 + 0.04 * Math.sin(t * 7.2 + idx)) : 1.0);
        const grad = ctx.createRadialGradient(x, y, r * 0.06, x, y, r);
        grad.addColorStop(0, C.rgbaFromHex(color, baseAlpha));
        grad.addColorStop(0.36, C.rgbaFromHex(color, baseAlpha * 0.38));
        grad.addColorStop(1, C.rgbaFromHex(color, 0));
        ctx.fillStyle = grad;
        ctx.beginPath(); ctx.arc(x, y, r, 0, Math.PI * 2); ctx.fill();
      }
    });
  }

  // -------------------------------------------------------------------
  // P0-1 轨迹关键帧插值器（支持 asset.path 与 asset.keyframes 多点路径）
  // -------------------------------------------------------------------
  function evaluateAssetPath(asset, p, baseBox) {
    const res = {
      x: baseBox.x,
      y: baseBox.y,
      scale: 1.0,
      rotDeg: asset.rotate || 0,
      opacityMul: 1.0,
    };

    const vertSpec = (isVertical() && asset.vertical && typeof asset.vertical === 'object') ? asset.vertical : null;
    const rawKfs = (vertSpec && Array.isArray(vertSpec.keyframes)) ? vertSpec.keyframes : asset.keyframes;
    const rawPath = (vertSpec && vertSpec.path) ? vertSpec.path : asset.path;
    const mapCoordX = (v) => (vertSpec ? v : mapX(v));
    const mapCoordY = (v) => (vertSpec ? v : mapY(v));

    if (Array.isArray(rawKfs) && rawKfs.length >= 2) {
      const sorted = rawKfs.slice().sort((a, b) => (a.at || 0) - (b.at || 0));
      let k0 = sorted[0], k1 = sorted[sorted.length - 1];
      for (let i = 0; i < sorted.length - 1; i++) {
        const aAt = sorted[i].at !== undefined ? Number(sorted[i].at) : (i / (sorted.length - 1));
        const bAt = sorted[i + 1].at !== undefined ? Number(sorted[i + 1].at) : ((i + 1) / (sorted.length - 1));
        if (p <= aAt && i === 0) { k0 = k1 = sorted[0]; break; }
        if (p >= aAt && p <= bAt) { k0 = sorted[i]; k1 = sorted[i + 1]; break; }
        if (i === sorted.length - 2 && p >= bAt) { k0 = k1 = sorted[sorted.length - 1]; }
      }
      const t0 = k0.at !== undefined ? Number(k0.at) : 0;
      const t1 = k1.at !== undefined ? Number(k1.at) : 1;
      const rawU = t1 > t0 ? C.clamp((p - t0) / (t1 - t0), 0, 1) : 1;
      const u = C.applyEase(rawU, k1.ease || asset.path_ease || asset.ease || 'ease_in_out');

      if (k0.x !== undefined || k1.x !== undefined) {
        const x0 = k0.x !== undefined ? mapCoordX(k0.x) : baseBox.x;
        const x1 = k1.x !== undefined ? mapCoordX(k1.x) : x0;
        res.x = C.lerp(x0, x1, u);
      }
      if (k0.y !== undefined || k1.y !== undefined) {
        const y0 = k0.y !== undefined ? mapCoordY(k0.y) : baseBox.y;
        const y1 = k1.y !== undefined ? mapCoordY(k1.y) : y0;
        res.y = C.lerp(y0, y1, u);
      }
      if (k0.scale !== undefined || k1.scale !== undefined) {
        res.scale = C.lerp(k0.scale !== undefined ? Number(k0.scale) : 1, k1.scale !== undefined ? Number(k1.scale) : 1, u);
      }
      if (k0.rotate !== undefined || k1.rotate !== undefined) {
        res.rotDeg = C.lerp(k0.rotate !== undefined ? Number(k0.rotate) : res.rotDeg, k1.rotate !== undefined ? Number(k1.rotate) : res.rotDeg, u);
      }
      if (k0.opacity !== undefined || k1.opacity !== undefined) {
        res.opacityMul *= C.lerp(k0.opacity !== undefined ? Number(k0.opacity) : 1, k1.opacity !== undefined ? Number(k1.opacity) : 1, u);
      }
    } else if (rawPath && typeof rawPath === 'object') {
      const from = rawPath.from || {};
      const to = rawPath.to || {};
      const st = rawPath.start !== undefined ? Number(rawPath.start) : 0;
      const ed = rawPath.end !== undefined ? Number(rawPath.end) : 1;
      const rawU = ed > st ? C.clamp((p - st) / (ed - st), 0, 1) : 1;
      const u = C.applyEase(rawU, rawPath.ease || asset.path_ease || asset.ease || 'ease_in_out');

      if (from.x !== undefined || to.x !== undefined) {
        const x0 = from.x !== undefined ? mapCoordX(from.x) : baseBox.x;
        const x1 = to.x !== undefined ? mapCoordX(to.x) : baseBox.x;
        res.x = C.lerp(x0, x1, u);
      }
      if (from.y !== undefined || to.y !== undefined) {
        const y0 = from.y !== undefined ? mapCoordY(from.y) : baseBox.y;
        const y1 = to.y !== undefined ? mapCoordY(to.y) : baseBox.y;
        res.y = C.lerp(y0, y1, u);
      }
      if (from.scale !== undefined || to.scale !== undefined) {
        res.scale = C.lerp(from.scale !== undefined ? Number(from.scale) : 1, to.scale !== undefined ? Number(to.scale) : 1, u);
      }
      if (from.rotate !== undefined || to.rotate !== undefined) {
        res.rotDeg = C.lerp(from.rotate !== undefined ? Number(from.rotate) : res.rotDeg, to.rotate !== undefined ? Number(to.rotate) : res.rotDeg, u);
      }
      if (from.opacity !== undefined || to.opacity !== undefined) {
        res.opacityMul *= C.lerp(from.opacity !== undefined ? Number(from.opacity) : 1, to.opacity !== undefined ? Number(to.opacity) : 1, u);
      }
    }

    // 快捷入场/退场淡入淡出控制
    if (asset.enter_at !== undefined) {
      const fd = Math.max(0.02, Number(asset.fade_in !== undefined ? asset.fade_in : 0.12));
      res.opacityMul *= C.applyEase((p - Number(asset.enter_at)) / fd, asset.enter_ease || asset.ease || 'ease_out');
    }
    if (asset.exit_at !== undefined) {
      const fd = Math.max(0.02, Number(asset.fade_out !== undefined ? asset.fade_out : 0.12));
      res.opacityMul *= (1 - C.applyEase((p - Number(asset.exit_at)) / fd, asset.exit_ease || asset.ease || 'ease_out'));
    }
    return res;
  }

  function drawSeamlessWavePart(ctx, part, t, ph, amp, spd, offX, offY, drawW, drawH) {
    // V7.0 无缝发丝/披风微风波浪：pivot_y 以上零位移（头皮/脸部 100% 无撕裂），pivot_y 以下 14 条平滑横向波浪
    const cvs = part.canvas;
    const sw = cvs.width;
    const sh = cvs.height;
    const pivotRatio = C.clamp(part.pivot_y !== undefined ? part.pivot_y : 0.44, 0.12, 0.78);
    const splitSrcY = Math.round(sh * pivotRatio);
    const splitDstY = drawH * pivotRatio;

    if (splitSrcY > 0) {
      ctx.drawImage(cvs, 0, 0, sw, splitSrcY, offX, offY, drawW, splitDstY + 0.8);
    }

    const bands = 14;
    const remSrcH = Math.max(1, sh - splitSrcY);
    const remDstH = Math.max(1, drawH - splitDstY);
    const maxShift = Math.max(4, drawW * 0.022) * amp;

    for (let b = 0; b < bands; b++) {
      const u0 = b / bands;
      const u1 = (b + 1) / bands;
      const uMid = (u0 + u1) * 0.5;
      // 平滑二次幂包络，保证与上方静止区衔接完全无缝
      const env = Math.pow(uMid, 1.65);
      const wave =
        Math.sin(t * 2.35 * spd - uMid * 3.1 + ph) +
        0.42 * Math.sin(t * 4.15 * spd - uMid * 5.2 + ph * 1.4);
      const dx = env * maxShift * wave;

      const sy = splitSrcY + u0 * remSrcH;
      const sbh = (u1 - u0) * remSrcH;
      const dy = offY + splitDstY + u0 * remDstH;
      const dbh = (u1 - u0) * remDstH + 0.9;
      ctx.drawImage(cvs, 0, sy, sw, sbh, offX + dx, dy, drawW, dbh);
    }
  }

  function drawRigPart(ctx, part, t, idx, rigCfg, offX, offY, padRatioX, padRatioY, w, h, drawW, drawH) {
    const role = part.role || part.id;
    const amp = (rigCfg && rigCfg.amp !== undefined) ? Number(rigCfg.amp) : 1.0;
    const spd = (rigCfg && rigCfg.speed !== undefined) ? Number(rigCfg.speed) : 1.0;
    const ph = idx * 1.37;

    if (role === 'hair_flow' || role === 'hair_back') {
      ctx.save();
      drawSeamlessWavePart(ctx, part, t, ph, amp, spd, offX, offY, drawW, drawH);
      ctx.restore();
      return;
    }

    const px = offX + padRatioX + part.pivot_x * w;
    const py = offY + padRatioY + part.pivot_y * h;

    ctx.save();
    ctx.translate(px, py);

    if (role === 'cloak' || role === 'flag' || role === 'sail') {
      const wave = Math.sin(t * 2.8 * spd + ph) * 0.065 * amp + Math.sin(t * 5.1 * spd + ph) * 0.022 * amp;
      ctx.transform(1, 0, wave * 1.4, 1, 0, 0);
      ctx.rotate(wave * 0.65);
    } else if (role === 'ribbon') {
      const flutter = Math.sin(t * 2.6 * spd + ph - 0.7) * 0.045 * amp + Math.sin(t * 4.8 * spd + ph) * 0.015 * amp;
      ctx.transform(1, 0, flutter * 1.15, 1, 0, 0);
      ctx.rotate(flutter * 0.55);
    } else if (role === 'accessory') {
      // 发饰/星芒/蝴蝶结：轻柔次级滞后微摆 + 偶发星芒闪光
      const tilt = Math.sin(t * 2.1 * spd + ph - 0.9) * 0.024 * amp;
      ctx.rotate(tilt);
    } else if (role === 'prop') {
      const lift = Math.sin(t * 1.9 * spd + ph) * 3.5 * amp;
      ctx.translate(0, lift);
      ctx.rotate(Math.sin(t * 1.5 * spd + ph) * 0.022 * amp);
    } else if (role === 'head') {
      ctx.rotate(Math.sin(t * 1.45 * spd + ph) * 0.032 * amp);
    } else if (role === 'hair_front') {
      const swayF = Math.sin(t * 2.4 * spd + ph) * 0.028 * amp;
      ctx.transform(1, 0, swayF * 0.9, 1, 0, 0);
      ctx.rotate(swayF * 0.45);
    } else if (role === 'arm_left') {
      ctx.rotate(Math.sin(t * 1.9 * spd + ph) * 0.065 * amp);
    } else if (role === 'arm_right') {
      ctx.rotate(-Math.sin(t * 1.9 * spd + ph + 0.5) * 0.065 * amp);
    } else if (role === 'tail') {
      const tw = Math.sin(t * 2.1 * spd + ph) * 0.08 * amp;
      ctx.transform(1, 0, tw * 1.1, 1, 0, 0);
      ctx.rotate(tw * 0.5);
    } else if (role === 'foliage') {
      const sway = Math.sin(t * 1.9 * spd + ph) * 0.05 * amp;
      ctx.rotate(sway);
    } else if (role === 'flame' || role === 'exhaust') {
      const flickY = 0.90 + 0.16 * Math.sin(t * 11.5 * spd + ph) + 0.08 * Math.cos(t * 19.3 * spd);
      const flickX = 0.94 + 0.08 * Math.cos(t * 13.7 * spd + ph);
      ctx.scale(flickX, flickY);
      const glowR = Math.max(24, Math.min(w, h) * 0.22) * flickY;
      const g = ctx.createRadialGradient(0, 0, 2, 0, 0, glowR);
      g.addColorStop(0, 'rgba(255, 224, 146, 0.52)');
      g.addColorStop(0.45, 'rgba(242, 148, 62, 0.22)');
      g.addColorStop(1, 'rgba(242, 148, 62, 0)');
      ctx.fillStyle = g;
      ctx.beginPath(); ctx.arc(0, 0, glowR, 0, Math.PI * 2); ctx.fill();
    } else if (role === 'wheel') {
      ctx.rotate((t * 1.25 * spd) % (Math.PI * 2));
    } else if (role === 'wing') {
      const flap = 0.84 + 0.22 * Math.sin(t * 5.6 * spd + ph);
      ctx.scale(1, flap);
      ctx.rotate(Math.sin(t * 5.6 * spd + ph) * 0.07 * amp);
    } else if (role === 'pendulum') {
      ctx.rotate(Math.sin(t * 2.2 * spd + ph) * 0.14 * amp);
    }

    ctx.drawImage(part.canvas, offX - px, offY - py, drawW, drawH);

    // 发饰星芒呼吸闪光（每 ~3.5 秒轻闪一次）
    if (role === 'accessory') {
      const glint = Math.pow(Math.max(0, Math.sin(t * 1.8 + ph)), 14);
      if (glint > 0.08) {
        const gr = Math.max(16, Math.min(w, h) * 0.09) * glint;
        ctx.save();
        ctx.globalCompositeOperation = 'screen';
        const gg = ctx.createRadialGradient(0, 0, 1, 0, 0, gr);
        gg.addColorStop(0, `rgba(255, 250, 232, ${(0.85 * glint).toFixed(3)})`);
        gg.addColorStop(1, 'rgba(255, 240, 190, 0)');
        ctx.fillStyle = gg;
        ctx.beginPath(); ctx.arc(0, 0, gr, 0, Math.PI * 2); ctx.fill();
        ctx.restore();
      }
    }
    ctx.restore();
  }

  function renderSingleAsset(ctx, asset, idx, t, p, outBoxes, layerBlurPx) {
    if (!asset || !asset.src) return;
    const useRig = asset.rig !== false && rawRigMap.has(asset.src);
    const rigBundle = useRig ? getTintedRigCanvases(asset.src, asset.tint || '#070A10', asset.rim_light, layerBlurPx, asset.accent_color || '') : null;
    const canvasImg = rigBundle ? rigBundle.baseCanvas : getTintedAssetCanvas(asset.src, asset.tint || '#070A10', asset.rim_light, layerBlurPx);
    if (!canvasImg) return;

    const box = mapAssetBox(asset);
    const pathTf = evaluateAssetPath(asset, p, box);
    const aspect = canvasImg._dw / Math.max(1, canvasImg._dh);
    let w = box.w;
    let h = box.h;
    if (h > 0 && !w) {
      w = Math.round(h * aspect);
    } else if (w > 0 && !h) {
      h = Math.round(w / Math.max(0.05, aspect));
    } else if (!w && !h) {
      w = 360;
      h = Math.round(w / Math.max(0.05, aspect));
    }
    let x = pathTf.x;
    let y = pathTf.y;
    let rot = pathTf.rotDeg * (Math.PI / 180);
    let scaleX = (asset.flip_x ? -1 : 1) * pathTf.scale;
    let scaleY = pathTf.scale;
    let opacity = (asset.opacity !== undefined ? asset.opacity : 1.0) * pathTf.opacityMul;
    if (opacity <= 0.005) return;

    const mot = asset.motion || {};
    const mType = mot.type || 'static';
    const amp = mot.amp !== undefined ? mot.amp : 8;
    const spd = mot.speed !== undefined ? mot.speed : 1.8;
    const phase = mot.phase !== undefined ? mot.phase : idx * 1.1;
    const dxScale = isVertical() ? 0.56 : 1.0;

    if (mType === 'sway') {
      rot += Math.sin(t * spd + phase) * (amp * 0.005);
    } else if (mType === 'character_breathe') {
      // V7.0 无眼扁平角色自然呼吸（胸腔舒缓起伏 + 极轻重心摆动，零僵硬贴纸感）
      const breath = Math.sin(t * spd + phase);
      y += breath * (amp * 0.55);
      scaleY *= (1.0 + breath * 0.011);
      scaleX *= (1.0 - breath * 0.004);
      rot += Math.sin(t * (spd * 0.55) + phase + 0.6) * 0.011;
    } else if (mType === 'bob') {
      y += Math.sin(t * spd + phase) * amp;
      rot += Math.sin(t * spd * 0.85 + phase + 0.5) * 0.032;
      if (mot.dx) x += C.lerp(0, mot.dx * dxScale, C.applyEase(p, mot.ease || asset.ease));
    } else if (mType === 'drift') {
      x += C.lerp(0, (mot.dx !== undefined ? mot.dx : 120) * dxScale, C.applyEase(p, mot.ease || asset.ease));
      y += C.lerp(0, mot.dy || 0, C.applyEase(p, mot.ease || asset.ease));
    } else if (mType === 'walk_bob') {
      x += C.lerp(0, (mot.dx !== undefined ? mot.dx : 220) * dxScale, C.applyEase(p, mot.ease || asset.ease));
      y += Math.abs(Math.sin(t * (spd * 2.1) + phase)) * (-amp * 0.75);
      rot += Math.sin(t * (spd * 2.1) + phase) * 0.018;
    } else if (mType === 'float') {
      y += Math.sin(t * spd + phase) * amp;
      x += Math.cos(t * spd * 0.6 + phase) * (amp * 0.4);
    } else if (mType === 'pan_zoom') {
      const z = C.lerp(1.0, mot.scale_to || 1.08, C.applyEase(p, mot.ease || asset.ease));
      scaleX *= z; scaleY *= z;
    }

    const seq = asset.sequence_extinguish;
    if (seq && seq.at !== undefined) {
      const isAlive = p < seq.at;
      if (isAlive) {
        const dying = p >= seq.at - 0.07;
        const flk = dying ? (0.45 + 0.55 * Math.abs(Math.sin(t * 34))) : (0.9 + 0.1 * Math.sin(t * 8 + idx));
        const rad = (seq.glow_radius || 140) * flk;
        const g = ctx.createRadialGradient(x, y - h * 0.55, 6, x, y - h * 0.55, rad);
        g.addColorStop(0, C.rgbaFromHex(seq.glow_color || '#FFE396', 0.9));
        g.addColorStop(0.35, C.rgbaFromHex(seq.glow_color || '#EB8434', 0.35));
        g.addColorStop(1, C.rgbaFromHex(seq.glow_color || '#EB8434', 0));
        ctx.fillStyle = g;
        ctx.beginPath(); ctx.arc(x, y - h * 0.55, rad, 0, Math.PI * 2); ctx.fill();
      } else if (seq.smoke !== false) {
        C.drawSmoke(ctx, x, y - h * 0.65, t + idx * 0.7, 6, 36, 170, 15, '#8E8B94');
        opacity *= 0.65;
      }
    }

    const anchor = asset.anchor || 'bottom-center';
    const padRatioX = (canvasImg._pad / Math.max(1, canvasImg._dw)) * w;
    const padRatioY = (canvasImg._pad / Math.max(1, canvasImg._dh)) * h;
    const drawW = w + padRatioX * 2;
    const drawH = h + padRatioY * 2;

    let offX = -drawW * 0.5, offY = -drawH + padRatioY;
    let boxLeft = x - w * 0.5, boxTop = y - h;
    if (anchor === 'center') {
      offX = -drawW * 0.5; offY = -drawH * 0.5;
      boxLeft = x - w * 0.5; boxTop = y - h * 0.5;
    } else if (anchor === 'top-left') {
      offX = -padRatioX; offY = -padRatioY;
      boxLeft = x; boxTop = y;
    } else if (anchor === 'bottom-left') {
      offX = -padRatioX; offY = -drawH + padRatioY;
      boxLeft = x; boxTop = y - h;
    } else if (anchor === 'bottom-right') {
      offX = -drawW + padRatioX; offY = -drawH + padRatioY;
      boxLeft = x - w; boxTop = y - h;
    }

    if (outBoxes) {
      outBoxes.push({ idx, src: asset.src, x: boxLeft, y: boxTop, w: w * Math.abs(scaleX), h: h * Math.abs(scaleY), anchor });
    }

    ctx.save();
    ctx.translate(x, y);
    ctx.rotate(rot);
    ctx.scale(scaleX, scaleY);
    ctx.globalAlpha = C.clamp(opacity, 0, 1);

    const rigCfg = typeof asset.rig === 'object' ? asset.rig : {};
    if (rigBundle && rigBundle.parts.length) {
      rigBundle.parts.forEach((part, pi) => {
        if (part.z === 'back') {
          drawRigPart(ctx, part, t, idx * 7 + pi, rigCfg, offX, offY, padRatioX, padRatioY, w, h, drawW, drawH);
        }
      });
    }

    ctx.drawImage(canvasImg, offX, offY, drawW, drawH);

    if (rigBundle && rigBundle.parts.length) {
      rigBundle.parts.forEach((part, pi) => {
        if (part.z !== 'back') {
          drawRigPart(ctx, part, t, idx * 7 + pi, rigCfg, offX, offY, padRatioX, padRatioY, w, h, drawW, drawH);
        }
      });
    }
    ctx.restore();
  }

  function renderAssetsByLayer(ctx, comp, t, p, targetLayer, outBoxes, layerBlurPx) {
    if (!Array.isArray(comp.assets)) return;
    comp.assets.forEach((asset, idx) => {
      const layer = asset.layer || 'mid';
      if (layer !== targetLayer) return;
      renderSingleAsset(ctx, asset, idx, t, p, outBoxes, layerBlurPx);
    });
  }

  function renderParticles(ctx, comp, t, p, skyState, cueState) {
    if (!Array.isArray(comp.particles)) return;
    const W = C.W, H = C.H;
    comp.particles.forEach((pt) => {
      const type = pt.type;
      const intensity = pt.intensity !== undefined ? pt.intensity : 1.0;

      if (type === 'rain') {
        const boost = cueState.rainBoost || 0;
        const count = C.clamp(Math.round((pt.count || 120) * (1 + boost * 0.65)), 10, RAIN.length);
        const slant = (pt.slant !== undefined ? pt.slant : 0.24) + boost * 0.08;
        ctx.strokeStyle = pt.color || 'rgba(218, 232, 240, 0.34)';
        ctx.lineWidth = (pt.width || 1.8) + boost * 0.7;
        RAIN.slice(0, count).forEach((rd) => {
          const spd = rd.spd * (1 + boost * 0.45);
          const len = rd.len * (1 + boost * 0.4);
          const rx = ((rd.u * (W + 320) - t * spd * slant) % (W + 320) + (W + 320)) % (W + 320) - 80;
          const ry = (rd.v * H + t * spd) % (H + 80) - 40;
          ctx.globalAlpha = C.clamp(rd.op * (intensity + boost * 0.6), 0, 0.85);
          ctx.beginPath(); ctx.moveTo(rx, ry); ctx.lineTo(rx - len * slant, ry + len); ctx.stroke();
        });
        ctx.globalAlpha = 1;
      } else if (type === 'snow') {
        const count = C.clamp(pt.count || 80, 10, SNOW.length);
        ctx.fillStyle = pt.color || '#F4F8FF';
        SNOW.slice(0, count).forEach((sn) => {
          const sx = ((sn.u * W + t * sn.vx + Math.sin(t * 1.4 + sn.ph) * 26) % W + W) % W;
          const sy = (sn.v * H + t * sn.vy) % (H + 20) - 10;
          ctx.globalAlpha = C.clamp(sn.op * intensity, 0, 1);
          ctx.beginPath(); ctx.arc(sx, sy, sn.r, 0, Math.PI * 2); ctx.fill();
        });
        ctx.globalAlpha = 1;
      } else if (type === 'petals') {
        const count = C.clamp(pt.count || 42, 6, PETALS.length);
        PETALS.slice(0, count).forEach((pe) => {
          const px = (pe.u * W + t * pe.vx + Math.sin(t * 1.8 + pe.ph) * 24) % (W + 60) - 30;
          const py = (pe.v * H + t * pe.vy) % (H + 60) - 30;
          ctx.save();
          ctx.translate(px, py); ctx.rotate(t * 1.2 + pe.ph);
          ctx.fillStyle = pt.color || pe.col;
          ctx.globalAlpha = C.clamp(intensity, 0, 1);
          ctx.beginPath(); ctx.ellipse(0, 0, pe.r, pe.r * 0.56, 0, 0, Math.PI * 2); ctx.fill();
          ctx.restore();
        });
      } else if (type === 'bamboo_leaves') {
        const count = C.clamp(pt.count || 36, 6, BAMBOO_LEAVES.length);
        BAMBOO_LEAVES.slice(0, count).forEach((lf) => {
          const lx = ((lf.u * (W + 240) + t * lf.vx) % (W + 240) + (W + 240)) % (W + 240) - 120;
          const ly = (lf.v * H + t * lf.vy + Math.sin(t * 2.4 + lf.ph) * 22) % (H + 80) - 40;
          ctx.save();
          ctx.translate(lx, ly);
          ctx.rotate(-0.45 + Math.sin(t * 3.1 + lf.ph) * 0.45);
          ctx.fillStyle = pt.color || '#182C26';
          ctx.globalAlpha = C.clamp(lf.op * intensity, 0, 1);
          ctx.beginPath();
          ctx.moveTo(-lf.len, 0);
          ctx.quadraticCurveTo(0, -lf.len * 0.28, lf.len, 0);
          ctx.quadraticCurveTo(0, lf.len * 0.28, -lf.len, 0);
          ctx.closePath(); ctx.fill();
          ctx.restore();
        });
      } else if (type === 'embers' || type === 'dust') {
        const count = C.clamp(pt.count || 45, 8, EMBERS.length);
        const isDust = type === 'dust';
        EMBERS.slice(0, count).forEach((em) => {
          const ey = isDust
            ? (em.v * H + Math.sin(t * 0.9 + em.ph) * 26) % H
            : (H - ((em.v * H + t * em.vy) % (H + 40)));
          const ex = isDust
            ? (em.u * W + t * 14) % W
            : (em.u * W + Math.sin(t * 1.8 + em.ph) * 28);
          ctx.fillStyle = pt.color || (isDust ? '#FFE4A8' : '#F29D4B');
          ctx.globalAlpha = C.clamp(em.op * intensity * (isDust ? 0.55 : 0.85), 0, 1);
          ctx.beginPath(); ctx.arc(ex, ey, isDust ? em.r * 0.72 : em.r, 0, Math.PI * 2); ctx.fill();
        });
        ctx.globalAlpha = 1;
      } else if (type === 'birds') {
        const col = pt.color || C.mixRGB('#201512', '#DCE4F4', (skyState.transMix || 0) * 0.75);
        C.drawBirds(ctx, t, p, {
          count: pt.count || 7,
          start_x: pt.start_x !== undefined ? mapX(pt.start_x) : undefined,
          travel_x: pt.travel_x,
          y: pt.y !== undefined ? mapY(pt.y) : undefined,
          color: col,
          alpha: intensity,
        });
      } else if (type === 'smoke') {
        C.drawSmoke(ctx, mapX(pt.x || 960), mapY(pt.y || 650), t, pt.count || 8, pt.drift_x || 60, pt.rise_h || 190, pt.radius || 22, pt.color || '#7D828A');
      }
    });
  }

  // 复用的低分辨率背景景深离屏画布（避免在 1080p 软件画布上逐元素调用 ctx.filter blur，提速 30x）
  let bgDofCanvas = null;
  function getBgDofBuffer(blurPx) {
    const scale = C.clamp(0.45 - blurPx * 0.06, 0.22, 0.42);
    const bw = Math.max(160, Math.round(C.W * scale));
    const bh = Math.max(160, Math.round(C.H * scale));
    if (!bgDofCanvas || bgDofCanvas.width !== bw || bgDofCanvas.height !== bh) {
      bgDofCanvas = document.createElement('canvas');
      bgDofCanvas.width = bw;
      bgDofCanvas.height = bh;
    }
    return { canvas: bgDofCanvas, ctx: bgDofCanvas.getContext('2d'), scale };
  }

  function renderHybridScene(ctx, comp, t, p, cues, outBoxes, frameIdx, globalPostFx) {
    const cueState = computeCueState(cues, t);
    const cam = computeCamera(comp, t, p, cueState);
    let skyState = { horizon: mapHorizon(680), transMix: 0 };

    const postFx = Object.assign(
      { bg_blur: 0, fore_blur: 0, grain: 0.028, warm_haze: 0 },
      (globalPostFx && typeof globalPostFx === 'object') ? globalPostFx : {},
      (comp.post_fx && typeof comp.post_fx === 'object') ? comp.post_fx : {}
    );
    const dofCfg = postFx.dof || comp.dof || {};
    const bgBlur = Math.max(0, Number(dofCfg.bg_blur !== undefined ? dofCfg.bg_blur : postFx.bg_blur) || 0);
    const foreBlur = Math.max(0, Number(dofCfg.fore_blur !== undefined ? dofCfg.fore_blur : postFx.fore_blur) || 0);

    const getAssetImg = (src) => rawImageMap.get(src) || null;

    const dedicated = (comp.atlas_stage && global.CineSpatialAtlas) ||
                      (comp.temperature_v3_stage && global.CineTemperatureV3) ||
                      (comp.temperature_stage && global.CineTemperature) ||
                      (comp.spatial_board && global.CineSpatialBoard) ||
                      (comp.dialogue_stage?.layout === 'comic' && global.CineComic) ||
                      (comp.dialogue_stage && global.CineDialogue) ||
                      (comp.agi_stage && global.CineAgiLadder) ||
                      (comp.chat_stage && global.CineMidnightChat) ||
                      (comp.prism_stage && global.CineSensoryPrism) ||
                      (comp.debate_stage && global.CineDebateRing) ||
                      (comp.room_stage && global.CineChineseRoom) ||
                      (comp.arena_stage && global.CineArenaCards) ||
                      (comp.hallucination_stage && global.CineHallucinationLab) ||
                      (comp.shatter_stage && global.CineMythShatter) ||
                      (comp.micro_stage && global.CineLlmMicro) ||
                      (comp.cyber_stage && global.CineCyber);
    if (dedicated) {
      ctx.save();
      const board = comp.arena_stage || comp.room_stage || comp.agi_stage || comp.debate_stage || comp.prism_stage ? { bpm: global.__CINELOOM_CONFIG?.bpm, ...comp } : comp;
      dedicated.render(ctx, board, t, p, getAssetImg);
      ctx.restore();
      if (comp.particles) renderParticles(ctx, comp, t, p, skyState, cueState);
      if (comp.editorial_quote && global.CineCinemaFx) {
        global.CineCinemaFx.renderEditorialQuote(ctx, comp.editorial_quote, t, p);
      }
      if (comp.post_fx !== false && globalPostFx !== false && postFx.grain > 0.002 && C.drawFilmGrain) {
        C.drawFilmGrain(ctx, frameIdx !== undefined ? frameIdx : Math.round(t * 30), postFx.grain);
      }
      return;
    }

    if (comp.print_stage) {
      ctx.save();
      global.CinePrint.render(ctx, comp, t, p, getAssetImg);
      ctx.restore();
      if (comp.editorial_quote) global.CineCinemaFx.renderEditorialQuote(ctx, comp.editorial_quote, t, p);
      return;
    }

    // V7.0 / V8.0 历史群像快切模式（欧几里得 → 欧拉 → 高斯 → 黎曼 → 希尔伯特 → 哈代 → 图灵）
    if (comp.portrait_parade && global.CineStoryPrimitives) {
      global.CineStoryPrimitives.renderPortraitParade(ctx, comp.portrait_parade, t, p, getAssetImg);
      if (comp.particles) renderParticles(ctx, comp, t, p, skyState, cueState);
      if (global.CineInfographicEngine) global.CineInfographicEngine.renderInfographics(ctx, comp, t, p);
      if (comp.editorial_quote && global.CineCinemaFx) {
        global.CineCinemaFx.renderEditorialQuote(ctx, comp.editorial_quote, t, p);
      }
      if (comp.post_fx !== false && globalPostFx !== false && postFx.grain > 0.002 && C.drawFilmGrain) {
        C.drawFilmGrain(ctx, frameIdx !== undefined ? frameIdx : Math.round(t * 30), postFx.grain);
      }
      return;
    }

    // V7.0 刀锋斜切双阵营对决分屏模式（专属 OP 高潮布局，支持纯矢量关节 AI 娘 actor）
    if (comp.diagonal_split && global.CineCinemaFx) {
      global.CineCinemaFx.renderDiagonalSplit(ctx, comp.diagonal_split, t, p, cueState, (aObj, sIdx) => {
        renderSingleAsset(ctx, aObj, sIdx, t, p, outBoxes, 0);
      });
      if (comp.particles) renderParticles(ctx, comp, t, p, skyState, cueState);
      if (comp.formula_write) global.CineCinemaFx.renderFormulaWrite(ctx, comp.formula_write, t, p);
      if (global.CineInfographicEngine) global.CineInfographicEngine.renderInfographics(ctx, comp, t, p);
      if (comp.editorial_quote && global.CineCinemaFx) {
        global.CineCinemaFx.renderEditorialQuote(ctx, comp.editorial_quote, t, p);
      }
      if (comp.post_fx !== false && globalPostFx !== false && postFx.grain > 0.002 && C.drawFilmGrain) {
        C.drawFilmGrain(ctx, frameIdx !== undefined ? frameIdx : Math.round(t * 30), postFx.grain);
      }
      return;
    }

    // V8.0 全幅版画插画背景（支持 Ken Burns 缓推、烛火暖光脉冲与 2.5D 视差！）
    if (comp.background_image && comp.background_image.src && rawImageMap.has(comp.background_image.src)) {
      const bgImg = rawImageMap.get(comp.background_image.src);
      const bi = {...comp.background_image, ...(isVertical() ? comp.background_image.vertical : {})};
      withParallax(ctx, cam, 0.92, () => {
        const iw = Math.max(16, bgImg.naturalWidth || bgImg.width);
        const ih = Math.max(16, bgImg.naturalHeight || bgImg.height);
        const coverSc = Math.max(C.W / iw, C.H / ih) * (bi.scale || 1.0);
        const dw = iw * coverSc;
        const dh = ih * coverSc;
        const focus = C.clamp(Number(bi.focus_x ?? 0.5), 0, 1);
        const dx = C.clamp(C.W / 2 - dw * focus, C.W - dw, 0) + (bi.offset_x || 0);
        const dy = (C.H - dh) * 0.5 + (bi.offset_y || 0);
        ctx.drawImage(bgImg, dx, dy, dw, dh);
        if (bi.darken) {
          ctx.fillStyle = `rgba(6, 9, 16, ${C.clamp(Number(bi.darken), 0, 0.85).toFixed(3)})`;
          ctx.fillRect(-160, -160, C.W + 320, C.H + 320);
        }
      });
    } else if (bgBlur > 0.15) {
      const buf = getBgDofBuffer(bgBlur);
      const bctx = buf.ctx;
      bctx.save();
      bctx.setTransform(buf.scale, 0, 0, buf.scale, 0, 0);
      withParallax(bctx, cam, 0.22, () => {
        skyState = renderSky(bctx, comp, p, cueState);
        renderCelestial(bctx, comp, t, p, skyState, cueState);
      });
      withParallax(bctx, cam, 0.55, () => {
        renderCloudsAndHills(bctx, comp, t, skyState);
      });
      bctx.restore();
      ctx.save();
      ctx.imageSmoothingEnabled = true;
      ctx.imageSmoothingQuality = 'high';
      ctx.drawImage(buf.canvas, 0, 0, C.W, C.H);
      ctx.restore();
    } else {
      withParallax(ctx, cam, 0.22, () => {
        skyState = renderSky(ctx, comp, p, cueState);
        renderCelestial(ctx, comp, t, p, skyState, cueState);
      });

      withParallax(ctx, cam, 0.55, () => {
        renderCloudsAndHills(ctx, comp, t, skyState);
      });
    }

    // V7.0 背景放射光束底纹 & 程序化知识之树（位于中景演员后方，带 2.5D 视差）
    if (comp.sunburst_rays && global.CineCinemaFx) {
      withParallax(ctx, cam, 0.68, () => {
        global.CineCinemaFx.renderSunburstRays(ctx, comp.sunburst_rays, t, p, cueState);
      });
    }
    if (comp.fractal_tree && global.CineStoryPrimitives) {
      withParallax(ctx, cam, 0.86, () => {
        global.CineStoryPrimitives.renderFractalTree(ctx, comp.fractal_tree, t, p);
      });
    }

    withParallax(ctx, cam, 1.0, () => {
      renderTerrainAndWindow(ctx, comp, t, skyState, cueState);
      renderAssetsByLayer(ctx, comp, t, p, 'mid', outBoxes, 0);
      if (comp.quill_manuscript && global.CineStoryPrimitives) {
        global.CineStoryPrimitives.renderQuillManuscript(ctx, comp.quill_manuscript, t, p, getAssetImg);
      }
      if (comp.wave_zeros && global.CineStoryPrimitives) {
        global.CineStoryPrimitives.renderWaveZeros(ctx, comp.wave_zeros, t, p);
      }
      if (comp.actors) {
        comp.actors.forEach((ac, ai) => {
          if (ac && ac._pack_asset && ac._pack_asset.src && rawImageMap.has(ac._pack_asset.src)) {
            const scale = ac.scale !== undefined ? Number(ac.scale) : 1.0;
            const bodySpan = Math.max(0.5, Number(ac._pack_asset.body_span_ratio) || 0.90);
            const feetPad = Math.max(0, Number(ac._pack_asset.feet_pad_ratio) || 0.025);
            const scaleMode = ac.scale_mode || 'proportional';
            const statureMul = scaleMode === 'uniform'
              ? 1.0
              : Math.max(0.68, Math.min(1.32, Number(ac._pack_asset.stature_scale) || 1.0));
            // 默认 proportional 模式按头身比自动还原体格：成女自然高挑、少女自然娇小、同台脸宽/肩宽完全一致；
            // 如需强行拉平身高，可设 actor.scale_mode = "uniform"
            const useHeightMode = ac.height !== undefined || ac.width === undefined;
            const baseBodyH = ac.height !== undefined ? Number(ac.height) : Math.round(740 * scale);
            const targetBodyH = Math.round(baseBodyH * statureMul);
            const normSvgH = Math.round(targetBodyH / bodySpan);
            const baseFloorY = ac.y !== undefined ? Number(ac.y) : 1020;
            const packAsset = {
              src: ac._pack_asset.src,
              tint: 'original',
              x: ac.x !== undefined ? ac.x : 960,
              y: useHeightMode ? Math.round(baseFloorY + normSvgH * feetPad) : baseFloorY,
              anchor: 'bottom-center',
              flip_x: ac.facing === 'left',
              rig: { amp: (ac.anim && ac.anim.wind) || 1.0, speed: 1.0 },
              rim_light: ac.rim_glow === false ? null : { color: ac._pack_asset.rim_color || '#F5BE68', dx: 4, dy: -3, blur: 7, alpha: 0.44 },
              motion: { type: 'character_breathe', amp: 4.5, speed: 1.45, phase: ac.phase || ai },
            };
            if (useHeightMode) {
              packAsset.height = normSvgH;
            } else {
              packAsset.width = Number(ac.width);
            }
            renderSingleAsset(ctx, packAsset, 100 + ai, t, p, outBoxes, 0);
          } else if (global.CineActorEngine) {
            global.CineActorEngine.renderActor(ctx, ac, t, p);
          }
        });
      }
      renderLights(ctx, comp, t, cueState);
    });

    withParallax(ctx, cam, 1.36, () => {
      renderAssetsByLayer(ctx, comp, t, p, 'fore', outBoxes, foreBlur);
    });

    withParallax(ctx, cam, 1.12, () => {
      renderParticles(ctx, comp, t, p, skyState, cueState);
    });

    // V7.0 斜射丁达尔体积光束 + 手写数学公式推导 + V8.0 书卷引语 & 极简闪切年份卡
    if (comp.volumetric_beams && global.CineCinemaFx) {
      global.CineCinemaFx.renderVolumetricBeams(ctx, comp.volumetric_beams, t, p, cueState);
    }
    if (comp.formula_write && global.CineCinemaFx) {
      global.CineCinemaFx.renderFormulaWrite(ctx, comp.formula_write, t, p);
    }
    if (comp.flash_card && global.CineCinemaFx) {
      global.CineCinemaFx.renderFlashTitleCard(ctx, comp.flash_card, t, p);
    }
    if (comp.editorial_quote && global.CineCinemaFx) {
      global.CineCinemaFx.renderEditorialQuote(ctx, comp.editorial_quote, t, p);
    }

    // 可选电影暖色大气辉光
    if (postFx.warm_haze > 0.01) {
      ctx.save();
      const hg = ctx.createRadialGradient(C.W * 0.5, C.H * 0.42, 40, C.W * 0.5, C.H * 0.42, Math.max(C.W, C.H) * 0.72);
      hg.addColorStop(0, `rgba(255, 212, 138, ${(C.clamp(postFx.warm_haze, 0, 0.35)).toFixed(3)})`);
      hg.addColorStop(1, 'rgba(255, 190, 110, 0)');
      ctx.fillStyle = hg;
      ctx.fillRect(0, 0, C.W, C.H);
      ctx.restore();
    }

    // 闪电全局瞬时高光覆盖（克制自然）
    if (cueState.flash > 0.02) {
      ctx.save();
      ctx.fillStyle = `rgba(220, 236, 255, ${(cueState.flash * 0.24).toFixed(3)})`;
      ctx.fillRect(0, 0, C.W, C.H);
      ctx.restore();
    }

    // V6.5 高信息密度图解层（路径绘制 / 群体阵营 / 量化对比 / 画内大字与卷轴）
    if (global.CineInfographicEngine) {
      global.CineInfographicEngine.renderInfographics(ctx, comp, t, p);
    }

    // 35mm 电影胶片颗粒后处理
    if (comp.post_fx !== false && globalPostFx !== false && postFx.grain > 0.002 && C.drawFilmGrain) {
      C.drawFilmGrain(ctx, frameIdx !== undefined ? frameIdx : Math.round(t * 30), postFx.grain);
    }
  }

  // Sample the same transforms as the painter, including vertical overrides.
  // Ignore subpixel movement below one pixel per output frame.
  function isMoving(comp, t, p, dur, fps) {
    if (comp.space_stage && global.__CINELOOM_CONFIG?.space)
      return global.CineSpace.moving(global.__CINELOOM_CONFIG.space,t,fps);
    if (comp.dialogue_stage) {
      const s=comp.dialogue_stage, elapsed=p*dur;
      if (s.layout==='comic') return elapsed<.23 || (s.recap && elapsed>=dur-s.recap && elapsed<dur-s.recap+.36);
      return elapsed<.25 || Math.abs(C.sampleCurveVelocity(s.ease||'ease_out',p)*(s.zoom??.042)*900)>dur*fps;
    }
    if (comp.temperature_v3_stage) return global.CineTemperatureV3.moving(comp.temperature_v3_stage, p*dur, dur);
    if (comp.temperature_stage) return global.CineTemperature.moving(comp.temperature_stage, p*dur, dur);
    if (comp.atlas_stage) return global.CineSpatialAtlas.moving(comp.atlas_stage, t);
    if (comp.spatial_board) return global.CineSpatialBoard.moving(comp.spatial_board, t);
    const dt = .5/fps, dp = dt/dur;
    const lo = C.clamp(p-dp, 0, 1), hi = C.clamp(p+dp, 0, 1);
    const a = computeCamera(comp, t-dt, lo, {});
    const b = computeCamera(comp, t+dt, hi, {});
    if (Math.hypot(b.tx-a.tx, b.ty-a.ty) + Math.abs(b.zoom-a.zoom)*Math.max(C.W,C.H)/2 > 1) return true;
    return (comp.assets || []).some(asset => {
      const box = mapAssetBox(asset);
      const start = evaluateAssetPath(asset, lo, box);
      const end = evaluateAssetPath(asset, hi, box);
      const radius = Math.max(box.w, box.h)/2;
      if (Math.hypot(end.x-start.x, end.y-start.y) > 1 ||
          Math.abs(end.opacityMul-start.opacityMul) > 1/255 ||
          radius*(Math.abs(end.scale-start.scale) + Math.abs(end.rotDeg-start.rotDeg)*Math.PI/180) > 1) return true;
      const m = asset.motion;
      if (!m || !m.type || m.type === 'static') return false;
      const distance = Math.hypot(m.dx ?? ({drift:120, walk_bob:220}[m.type] || 0), m.dy || 0,
        m.type === "pan_zoom" ? radius*Math.abs((m.scale_to ?? 1.08)-1) : 0);
      return distance*Math.abs(C.sampleCurveVelocity(m.ease || asset.ease, p, dp))*2*dp > 1 ||
        Math.abs((m.amp ?? 8)*(m.speed ?? 1.8)) > fps;
    });
  }

  global.CineHybridEngine = {
    isMoving,
    SKY_PRESETS,
    preloadAssets,
    renderHybridScene,
  };
})(window);
