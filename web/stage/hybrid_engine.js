/**
 * CineLoom Semi-Procedural Hybrid Engine (半程序化电影合成引擎).
 *
 * 将每一幕拆解为正交的声明式配置（composition）：
 *   1. sky       : 8 套预设天光或自定义起止渐变 + 昼夜过渡
 *   2. celestial : 月亮 / 落日 / 旋转神圣光束 (God Rays) / 渐现群星与银河
 *   3. backdrop  : 流云 / 多层视差远山 / 波浪或碎金海面 / 地面 / 室内拱窗
 *   4. assets    : 可插拔外部 SVG / 透明 PNG 资产槽位（自动统一剪影着色 + 逆光金边 + 物理微动效）
 *   5. lights    : 门缝/台灯体积光锥 + 径向暖晕
 *   6. particles : 雨 / 雪 / 花瓣 / 飘落竹叶 / 余烬火星 / 尘埃 / 振翅飞鸟 / 烟雾
 */
(function (global) {
  'use strict';

  const C = global.CineCore;
  const W = C.W, H = C.H;
  const { STARS, RAIN, SNOW, PETALS, BAMBOO_LEAVES, EMBERS } = C.POOLS;

  const SKY_PRESETS = {
    moonlit_night: {
      colors: ['#070C17', '#132036', '#1B2535'],
      horizon: 720,
    },
    rainy_dusk: {
      colors: ['#3C4952', '#52616B', '#677680'],
      horizon: 560,
    },
    bamboo_mist: {
      colors: ['#162629', '#253C40', '#3C595A'],
      horizon: 640,
    },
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
    starlight_deep: {
      colors: ['#060A14', '#101A30', '#070B14'],
      horizon: 840,
    },
    indoor_dark: {
      colors: ['#0B0F17', '#0D121B', '#080B12'],
      horizon: 1080,
    },
  };

  // -------------------------------------------------------------------
  // 资产预加载与离屏剪影着色缓存（保证 100% 画风统一 + 零帧卡顿）
  // -------------------------------------------------------------------
  const rawImageMap = new Map();     // src -> HTMLImageElement
  const tintedCache = new Map();     // cacheKey -> HTMLCanvasElement

  function loadImageFromUri(uri) {
    return new Promise((resolve) => {
      const img = new Image();
      img.crossOrigin = 'anonymous';
      img.onload = () => resolve(img);
      img.onerror = () => resolve(null);
      img.src = uri;
    });
  }

  async function preloadAssets(scenes, inlineAssetMap) {
    const needed = new Set();
    (scenes || []).forEach((sc) => {
      const comp = sc.composition || (sc.params && sc.params.composition);
      if (comp && Array.isArray(comp.assets)) {
        comp.assets.forEach((a) => {
          if (a && a.src) needed.add(String(a.src));
        });
      }
    });

    const jobs = Array.from(needed).map(async (src) => {
      if (rawImageMap.has(src)) return;
      const uri = (inlineAssetMap && inlineAssetMap[src]) || src;
      const img = await loadImageFromUri(uri);
      if (img) rawImageMap.set(src, img);
    });
    await Promise.all(jobs);
  }

  function getTintedAssetCanvas(src, tint, rimLight) {
    const img = rawImageMap.get(src);
    if (!img) return null;

    const rimKey = rimLight ? `${rimLight.color || '#F5BE68'}_${rimLight.dx || 4}_${rimLight.dy || -2}_${rimLight.blur || 10}_${rimLight.alpha || 0.55}` : 'none';
    const key = `${src}|${tint || 'original'}|${rimKey}`;
    if (tintedCache.has(key)) return tintedCache.get(key);

    const pad = rimLight ? Math.ceil((rimLight.blur || 10) * 2 + Math.max(Math.abs(rimLight.dx || 4), Math.abs(rimLight.dy || -2)) + 6) : 2;
    const iw = Math.max(16, img.naturalWidth || img.width || 400);
    const ih = Math.max(16, img.naturalHeight || img.height || 400);

    // 限制离屏缓冲分辨率上限以兼顾锐度与性能
    const scale = Math.min(1, 1024 / Math.max(iw, ih));
    const dw = Math.round(iw * scale);
    const dh = Math.round(ih * scale);

    const out = document.createElement('canvas');
    out.width = dw + pad * 2;
    out.height = dh + pad * 2;
    const octx = out.getContext('2d');

    // 先生成纯色剪影层（若 tint === 'original' 则保留原图色）
    let bodyCanvas = img;
    if (tint && tint !== 'original') {
      const tmp = document.createElement('canvas');
      tmp.width = dw;
      tmp.height = dh;
      const tctx = tmp.getContext('2d');
      tctx.drawImage(img, 0, 0, dw, dh);
      tctx.globalCompositeOperation = 'source-in';
      tctx.fillStyle = tint;
      tctx.fillRect(0, 0, dw, dh);
      bodyCanvas = tmp;
    }

    // 叠加方向性逆光边缘轮廓光（Rim Light）：克制柔和贴边，避免过重的全向光环感
    if (rimLight) {
      const glowTmp = document.createElement('canvas');
      glowTmp.width = dw;
      glowTmp.height = dh;
      const gctx = glowTmp.getContext('2d');
      gctx.drawImage(img, 0, 0, dw, dh);
      gctx.globalCompositeOperation = 'source-in';
      gctx.fillStyle = rimLight.color || '#F5BE68';
      gctx.fillRect(0, 0, dw, dh);

      const baseA = C.clamp(rimLight.alpha !== undefined ? rimLight.alpha : 0.42, 0, 1);
      const blurPx = Math.min(8, rimLight.blur !== undefined ? rimLight.blur : 5);
      octx.save();
      octx.globalAlpha = baseA * 0.55;
      octx.filter = `blur(${blurPx}px)`;
      octx.drawImage(glowTmp, pad + (rimLight.dx || 4), pad + (rimLight.dy || -2), dw, dh);
      octx.restore();

      // 纤细贴边逆光高光线
      octx.save();
      octx.globalAlpha = baseA * 0.85;
      octx.drawImage(glowTmp, pad + Math.sign(rimLight.dx || 3) * 2.2, pad + Math.sign(rimLight.dy || -1) * 1.4, dw, dh);
      octx.restore();
    }

    octx.drawImage(bodyCanvas, pad, pad, dw, dh);
    out._pad = pad;
    out._dw = dw;
    out._dh = dh;
    tintedCache.set(key, out);
    return out;
  }

  // -------------------------------------------------------------------
  // 各程序化图层绘制器
  // -------------------------------------------------------------------
  function renderSky(ctx, comp, p) {
    const skyCfg = comp.sky || {};
    const preset = SKY_PRESETS[skyCfg.preset] || SKY_PRESETS.moonlit_night;
    const horizon = skyCfg.horizon !== undefined ? skyCfg.horizon : preset.horizon;
    const baseCols = skyCfg.colors || preset.colors;
    const targetCols = skyCfg.transition_to || preset.transition_to || null;
    const mixStart = skyCfg.transition_start !== undefined ? skyCfg.transition_start : 0.14;
    const mixSpan = skyCfg.transition_span !== undefined ? skyCfg.transition_span : 0.72;
    const transMix = targetCols ? C.easeInOut((p - mixStart) / Math.max(0.05, mixSpan)) : 0;

    const grad = ctx.createLinearGradient(0, 0, 0, horizon);
    const n = baseCols.length;
    for (let i = 0; i < n; i++) {
      const stop = n === 1 ? 0 : i / (n - 1);
      const col = targetCols ? C.mixRGB(baseCols[i], targetCols[Math.min(i, targetCols.length - 1)], transMix) : baseCols[i];
      grad.addColorStop(stop, col);
    }
    ctx.fillStyle = grad;
    ctx.fillRect(0, 0, W, Math.max(horizon, H));

    return { horizon, transMix };
  }

  function renderCelestial(ctx, comp, t, p, skyState) {
    const cel = comp.celestial || {};
    const { horizon, transMix } = skyState;

    // 1) 太阳 + 旋转神光
    if (cel.type === 'sun') {
      const sunX = cel.x !== undefined ? cel.x : 1040;
      const startY = cel.y !== undefined ? cel.y : 520;
      const endY = cel.end_y !== undefined ? cel.end_y : startY;
      const sunY = C.lerp(startY, endY, C.easeInOut(p / 0.85));
      const radius = cel.radius || 96;
      const fadeOutAt = cel.fade_out_at !== undefined ? cel.fade_out_at : (endY > horizon ? 0.56 : 1.5);
      const sunVis = fadeOutAt < 1.0 ? C.clamp(1 - (p - fadeOutAt) / 0.30, 0, 1) : 1.0;

      if (sunVis > 0.01) {
        const rays = cel.god_rays;
        if (rays) {
          ctx.save();
          ctx.beginPath(); ctx.rect(0, 0, W, horizon); ctx.clip();
          ctx.translate(sunX, sunY);
          ctx.rotate(t * (rays.speed !== undefined ? rays.speed : 0.045));
          const nRays = rays.count || 16;
          const rAlpha = (rays.alpha !== undefined ? rays.alpha : 0.25) * sunVis;
          const rayCol = rays.color || '#FFE296';
          for (let ri = 0; ri < nRays; ri++) {
            const a0 = (ri / nRays) * Math.PI * 2;
            const a1 = a0 + (Math.PI / nRays) * 0.60;
            const rg = ctx.createRadialGradient(0, 0, radius * 0.6, 0, 0, 1320);
            rg.addColorStop(0, C.rgbaFromHex(rayCol, rAlpha));
            rg.addColorStop(0.55, C.rgbaFromHex(rayCol, rAlpha * 0.35));
            rg.addColorStop(1, C.rgbaFromHex(rayCol, 0));
            ctx.fillStyle = rg;
            ctx.beginPath(); ctx.moveTo(0, 0); ctx.arc(0, 0, 1320, a0, a1); ctx.closePath(); ctx.fill();
          }
          ctx.restore();
        }

        ctx.save();
        ctx.beginPath(); ctx.rect(0, 0, W, horizon); ctx.clip();
        const haloR = radius * 3.5;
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

    // 2) 圆月与月晕
    if (cel.type === 'moon') {
      const mx = cel.x !== undefined ? cel.x : 1560;
      const my = cel.y !== undefined ? cel.y : 168;
      const r = cel.radius || 62;
      const haloR = r * 6.4;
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

    // 3) 群星与银河斜带
    const starsCfg = cel.stars;
    if (starsCfg) {
      const mode = starsCfg.mode || 'always';
      const count = C.clamp(starsCfg.count || 160, 10, STARS.length);
      const reveal = mode === 'reveal_with_night' ? transMix : 1.0;

      if (reveal > 0.06) {
        if (starsCfg.milky_way) {
          ctx.save();
          ctx.translate(1060, 285); ctx.rotate(-0.30);
          const mw = ctx.createRadialGradient(0, 0, 30, 0, 0, 760);
          mw.addColorStop(0, `rgba(170,205,255,${(0.12 * reveal).toFixed(3)})`);
          mw.addColorStop(1, 'rgba(170,205,255,0)');
          ctx.fillStyle = mw; ctx.scale(1.8, 0.42);
          ctx.beginPath(); ctx.arc(0, 0, 620, 0, Math.PI * 2); ctx.fill();
          ctx.restore();
        }
        const maxAlpha = starsCfg.alpha !== undefined ? starsCfg.alpha : 0.92;
        STARS.slice(0, count).forEach((st) => {
          const vis = mode === 'reveal_with_night' ? C.easeOut((reveal - st.appear * 0.72) / 0.35) : 1.0;
          if (vis <= 0.01) return;
          const tw = 0.55 + 0.45 * Math.sin(t * 3.8 + st.ph);
          const sx = starsCfg.drift ? ((st.x + t * 5) % W) : st.x;
          ctx.fillStyle = st.col;
          ctx.globalAlpha = vis * tw * maxAlpha;
          ctx.beginPath(); ctx.arc(sx, st.y, st.r, 0, Math.PI * 2); ctx.fill();
          if (st.r > 2.75 && vis > 0.6) {
            ctx.strokeStyle = st.col; ctx.lineWidth = 1.1; ctx.globalAlpha = vis * tw * 0.5;
            ctx.beginPath();
            ctx.moveTo(sx - 9, st.y); ctx.lineTo(sx + 9, st.y);
            ctx.moveTo(sx, st.y - 9); ctx.lineTo(sx, st.y + 9);
            ctx.stroke();
          }
        });
        ctx.globalAlpha = 1;
      }
    }
  }

  function renderBackdrop(ctx, comp, t, skyState) {
    const bd = comp.backdrop || {};
    const { horizon, transMix } = skyState;

    // 1) 流云
    if (bd.clouds) {
      const cCfg = bd.clouds;
      const count = cCfg.count || 3;
      const spd = cCfg.speed !== undefined ? cCfg.speed : 16;
      const alpha = cCfg.alpha !== undefined ? cCfg.alpha : 0.38;
      const baseCol = cCfg.color || '#1D2D44';
      const col = cCfg.transition_to ? C.mixRGB(baseCol, cCfg.transition_to, transMix) : baseCol;
      for (let i = 0; i < count; i++) {
        const cx = (((380 + i * 560 + t * spd * (0.8 + (i % 3) * 0.25)) % (W + 460)) + (W + 460)) % (W + 460) - 230;
        const cy = 145 + (i % 3) * 68;
        const sc = 1.25 + (i % 3) * 0.32;
        C.drawCloud(ctx, cx, cy, sc, col, alpha);
      }
    }

    // 2) 多层视差远山
    if (Array.isArray(bd.hills)) {
      bd.hills.forEach((hl) => {
        const col = hl.transition_to ? C.mixRGB(hl.color || '#152030', hl.transition_to, transMix) : (hl.color || '#152030');
        C.drawHills(ctx, hl.base_y !== undefined ? hl.base_y : horizon + 12, hl.amp || 58, hl.freq || 0.0025, hl.phase || 0.8, col);
      });
    }

    // 3) 水面（波浪弧线 或 碎金波光倒影）
    if (bd.water) {
      const wt = bd.water;
      const wy0 = wt.y !== undefined ? wt.y : horizon;
      const topC = wt.transition_top ? C.mixRGB(wt.color_top || '#243C48', wt.transition_top, transMix) : (wt.color_top || '#243C48');
      const botC = wt.color_bot || '#09111A';
      const seaG = ctx.createLinearGradient(0, wy0, 0, H);
      seaG.addColorStop(0, topC);
      seaG.addColorStop(1, botC);
      ctx.fillStyle = seaG;
      ctx.fillRect(0, wy0, W, H - wy0);

      if (wt.style === 'waves') {
        ctx.strokeStyle = 'rgba(182, 206, 214, 0.24)';
        ctx.lineWidth = 2.6; ctx.lineCap = 'round';
        for (let row = 0; row < 7; row++) {
          const wy = wy0 + 42 + row * 74;
          const spd = (row % 2 === 0 ? -1 : 1) * (18 + row * 5);
          for (let col = -1; col < 14; col++) {
            const wx = ((col * 168 + row * 72 + t * spd) % (W + 220) + (W + 220)) % (W + 220) - 110;
            const bob = Math.sin(t * 2.2 + col + row) * 3.5;
            ctx.beginPath(); ctx.arc(wx, wy + bob, 16 + row * 1.4, Math.PI * 1.12, Math.PI * 1.88); ctx.stroke();
          }
        }
      } else if (wt.style === 'shimmer') {
        const refX = wt.reflection_x !== undefined ? wt.reflection_x : (skyState.sunX || W * 0.54);
        const sunVis = skyState.sunVis !== undefined ? skyState.sunVis : 0.8;
        for (let wi = 0; wi < 16; wi++) {
          const wy = wy0 + 18 + wi * 22;
          const spread = 160 - wi * 6;
          const wx = refX + Math.sin(t * 2.8 + wi * 1.1) * 26;
          ctx.fillStyle = C.mixRGB(wt.shimmer_color || '#FFC66C', wt.shimmer_night || '#A0C8F5', transMix);
          ctx.globalAlpha = (0.38 - wi * 0.018) * (0.42 + 0.55 * sunVis + 0.22 * transMix);
          ctx.beginPath();
          ctx.ellipse(wx, wy, Math.max(24, spread * (0.65 + 0.35 * Math.sin(t * 3.4 + wi))), 3.5, 0, 0, Math.PI * 2);
          ctx.fill();
        }
        ctx.globalAlpha = 1;
      }
    }

    // 4) 地面或坡地剪影
    if (bd.ground) {
      const gr = bd.ground;
      const gy = gr.y !== undefined ? gr.y : 770;
      const gGrad = ctx.createLinearGradient(0, gy, 0, H);
      gGrad.addColorStop(0, gr.color_top || '#131922');
      gGrad.addColorStop(1, gr.color_bot || '#070A10');
      ctx.fillStyle = gGrad;
      if (gr.slope) {
        ctx.beginPath();
        ctx.moveTo(0, H);
        ctx.lineTo(0, gy);
        ctx.quadraticCurveTo(W * 0.35, gy - (gr.slope_h || 42), W * 0.68, gy + 16);
        ctx.quadraticCurveTo(W * 0.86, gy + 36, W, gy - 12);
        ctx.lineTo(W, H);
        ctx.closePath();
        ctx.fill();
      } else {
        ctx.fillRect(0, gy, W, H - gy);
      }
    }

    // 5) 室内殖民/中式拱窗（自动带窗外微雨与克制闪电）
    if (bd.window_arch) {
      const wa = bd.window_arch;
      const wx = wa.x !== undefined ? wa.x : 390;
      const wy = wa.y !== undefined ? wa.y : 190;
      const ww = wa.w || 356;
      const wh = wa.h || 540;

      ctx.save();
      ctx.beginPath();
      ctx.moveTo(wx, wy + wh); ctx.lineTo(wx, wy + ww / 2);
      ctx.arc(wx + ww / 2, wy + ww / 2, ww / 2, Math.PI, 0);
      ctx.lineTo(wx + ww, wy + wh); ctx.closePath(); ctx.clip();

      const flash = (wa.lightning && Math.sin(t * 1.9) > 0.96) ? 0.28 : 0;
      const wSky = ctx.createLinearGradient(wx, wy, wx, wy + wh);
      wSky.addColorStop(0, C.mixRGB('#162234', '#6E82A0', flash));
      wSky.addColorStop(1, C.mixRGB('#223246', '#7891AF', flash));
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

  function renderLights(ctx, comp, t) {
    if (!Array.isArray(comp.lights)) return;
    comp.lights.forEach((lt, idx) => {
      const flk = lt.flicker ? (0.93 + 0.07 * Math.sin(t * 6.8 + idx) + 0.03 * Math.cos(t * 13.0)) : 1.0;
      const baseAlpha = (lt.alpha !== undefined ? lt.alpha : 0.55) * flk;
      const color = lt.color || '#FFDC8C';

      if (lt.type === 'beam_cone') {
        const x = lt.x || 960;
        const y = lt.y || 420;
        const wt = (lt.w_top || 90) * 0.5;
        const wb = (lt.w_bot || 460) * 0.5;
        const h = lt.h || 560;
        const skew = lt.skew || 0;
        const grad = ctx.createLinearGradient(x, y, x + skew, y + h);
        grad.addColorStop(0, C.rgbaFromHex(color, baseAlpha));
        grad.addColorStop(0.55, C.rgbaFromHex(color, baseAlpha * 0.36));
        grad.addColorStop(1, C.rgbaFromHex(color, 0.01));
        ctx.fillStyle = grad;
        ctx.beginPath();
        ctx.moveTo(x - wt, y);
        ctx.lineTo(x + wt, y);
        ctx.lineTo(x + skew + wb, y + h);
        ctx.lineTo(x + skew - wb, y + h);
        ctx.closePath();
        ctx.fill();
      } else {
        const x = lt.x || 960;
        const y = lt.y || 540;
        const r = (lt.radius || 220) * (lt.flicker ? (0.96 + 0.04 * Math.sin(t * 7.2 + idx)) : 1.0);
        const grad = ctx.createRadialGradient(x, y, r * 0.06, x, y, r);
        grad.addColorStop(0, C.rgbaFromHex(color, baseAlpha));
        grad.addColorStop(0.36, C.rgbaFromHex(color, baseAlpha * 0.38));
        grad.addColorStop(1, C.rgbaFromHex(color, 0));
        ctx.fillStyle = grad;
        ctx.beginPath(); ctx.arc(x, y, r, 0, Math.PI * 2); ctx.fill();
      }
    });
  }

  function renderAssetsByLayer(ctx, comp, t, p, targetLayer) {
    if (!Array.isArray(comp.assets)) return;
    comp.assets.forEach((asset, idx) => {
      const layer = asset.layer || 'mid';
      if (layer !== targetLayer) return;

      const canvasImg = getTintedAssetCanvas(asset.src, asset.tint || '#070A10', asset.rim_light);
      if (!canvasImg) return;

      const w = asset.width || 360;
      const h = asset.height || Math.round(w * (canvasImg._dh / Math.max(1, canvasImg._dw)));
      let x = asset.x !== undefined ? asset.x : W * 0.5;
      let y = asset.y !== undefined ? asset.y : H * 0.82;
      let rot = (asset.rotate || 0) * (Math.PI / 180);
      let scaleX = asset.flip_x ? -1 : 1;
      let scaleY = 1;
      let opacity = asset.opacity !== undefined ? asset.opacity : 1.0;

      // 声明式物理微动效
      const mot = asset.motion || {};
      const mType = mot.type || 'static';
      const amp = mot.amp !== undefined ? mot.amp : 8;
      const spd = mot.speed !== undefined ? mot.speed : 1.8;
      const phase = mot.phase !== undefined ? mot.phase : idx * 1.1;

      if (mType === 'sway') {
        rot += Math.sin(t * spd + phase) * (amp * 0.005);
      } else if (mType === 'bob') {
        y += Math.sin(t * spd + phase) * amp;
        rot += Math.sin(t * spd * 0.85 + phase + 0.5) * 0.032;
        if (mot.dx) x += C.lerp(0, mot.dx, C.easeInOut(p));
      } else if (mType === 'drift') {
        x += C.lerp(0, mot.dx !== undefined ? mot.dx : 120, C.easeInOut(p));
        y += C.lerp(0, mot.dy || 0, C.easeInOut(p));
      } else if (mType === 'walk_bob') {
        x += C.lerp(0, mot.dx !== undefined ? mot.dx : 220, C.easeInOut(p));
        y += Math.abs(Math.sin(t * (spd * 2.1) + phase)) * (-amp * 0.75);
        rot += Math.sin(t * (spd * 2.1) + phase) * 0.018;
      } else if (mType === 'float') {
        y += Math.sin(t * spd + phase) * amp;
        x += Math.cos(t * spd * 0.6 + phase) * (amp * 0.4);
      } else if (mType === 'pan_zoom') {
        const z = C.lerp(1.0, mot.scale_to || 1.08, C.easeInOut(p));
        scaleX *= z;
        scaleY *= z;
      }

      // 可选：按节点熄灭/点亮 + 升烟（把“四盏灯熄灭”泛化为任意物件）
      const seq = asset.sequence_extinguish;
      let isAlive = true;
      if (seq && seq.at !== undefined) {
        isAlive = p < seq.at;
        if (isAlive) {
          const dying = p >= seq.at - 0.07;
          const flk = dying ? (0.45 + 0.55 * Math.abs(Math.sin(t * 34))) : (0.9 + 0.1 * Math.sin(t * 8 + idx));
          const rad = (seq.glow_radius || 140) * flk;
          const gx = x;
          const gy = y - h * 0.55;
          const g = ctx.createRadialGradient(gx, gy, 6, gx, gy, rad);
          g.addColorStop(0, C.rgbaFromHex(seq.glow_color || '#FFE396', 0.9));
          g.addColorStop(0.35, C.rgbaFromHex(seq.glow_color || '#EB8434', 0.35));
          g.addColorStop(1, C.rgbaFromHex(seq.glow_color || '#EB8434', 0));
          ctx.fillStyle = g;
          ctx.beginPath(); ctx.arc(gx, gy, rad, 0, Math.PI * 2); ctx.fill();
        } else if (seq.smoke !== false) {
          C.drawSmoke(ctx, x, y - h * 0.65, t + idx * 0.7, 6, 36, 170, 15, '#8E8B94');
          opacity *= 0.65;
        }
      }

      // 按锚点绘制离屏缓存（自动扣除 padding）
      const anchor = asset.anchor || 'bottom-center';
      const padRatioX = (canvasImg._pad / Math.max(1, canvasImg._dw)) * w;
      const padRatioY = (canvasImg._pad / Math.max(1, canvasImg._dh)) * h;
      const drawW = w + padRatioX * 2;
      const drawH = h + padRatioY * 2;

      let offX = -drawW * 0.5;
      let offY = -drawH + padRatioY;
      if (anchor === 'center') {
        offX = -drawW * 0.5;
        offY = -drawH * 0.5;
      } else if (anchor === 'top-left') {
        offX = -padRatioX;
        offY = -padRatioY;
      } else if (anchor === 'bottom-left') {
        offX = -padRatioX;
        offY = -drawH + padRatioY;
      } else if (anchor === 'bottom-right') {
        offX = -drawW + padRatioX;
        offY = -drawH + padRatioY;
      }

      ctx.save();
      ctx.translate(x, y);
      ctx.rotate(rot);
      ctx.scale(scaleX, scaleY);
      ctx.globalAlpha = C.clamp(opacity, 0, 1);
      ctx.drawImage(canvasImg, offX, offY, drawW, drawH);
      ctx.restore();
    });
  }

  function renderParticles(ctx, comp, t, p, skyState) {
    if (!Array.isArray(comp.particles)) return;
    comp.particles.forEach((pt) => {
      const type = pt.type;
      const intensity = pt.intensity !== undefined ? pt.intensity : 1.0;

      if (type === 'rain') {
        const count = C.clamp(pt.count || 120, 10, RAIN.length);
        const slant = pt.slant !== undefined ? pt.slant : 0.24;
        ctx.strokeStyle = pt.color || 'rgba(218, 232, 240, 0.34)';
        ctx.lineWidth = pt.width || 1.8;
        RAIN.slice(0, count).forEach((rd) => {
          const rx = ((rd.x - t * rd.spd * slant) % (W + 320) + (W + 320)) % (W + 320) - 80;
          const ry = (rd.y + t * rd.spd) % (H + 80) - 40;
          ctx.globalAlpha = C.clamp(rd.op * intensity, 0, 1);
          ctx.beginPath(); ctx.moveTo(rx, ry); ctx.lineTo(rx - rd.len * slant, ry + rd.len); ctx.stroke();
        });
        ctx.globalAlpha = 1;
      } else if (type === 'snow') {
        const count = C.clamp(pt.count || 80, 10, SNOW.length);
        ctx.fillStyle = pt.color || '#F4F8FF';
        SNOW.slice(0, count).forEach((sn) => {
          const sx = ((sn.x + t * sn.vx + Math.sin(t * 1.4 + sn.ph) * 26) % W + W) % W;
          const sy = (sn.y + t * sn.vy) % (H + 20) - 10;
          ctx.globalAlpha = C.clamp(sn.op * intensity, 0, 1);
          ctx.beginPath(); ctx.arc(sx, sy, sn.r, 0, Math.PI * 2); ctx.fill();
        });
        ctx.globalAlpha = 1;
      } else if (type === 'petals') {
        const count = C.clamp(pt.count || 42, 6, PETALS.length);
        PETALS.slice(0, count).forEach((pe) => {
          const px = (pe.x + t * pe.vx + Math.sin(t * 1.8 + pe.ph) * 24) % (W + 60) - 30;
          const py = (pe.y + t * pe.vy) % (H + 60) - 30;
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
          const lx = ((lf.x + t * lf.vx) % (W + 240) + (W + 240)) % (W + 240) - 120;
          const ly = (lf.y + t * lf.vy + Math.sin(t * 2.4 + lf.ph) * 22) % (H + 80) - 40;
          ctx.save();
          ctx.translate(lx, ly);
          ctx.rotate(-0.45 + Math.sin(t * 3.1 + lf.ph) * 0.45);
          ctx.fillStyle = pt.color || '#182C26';
          ctx.globalAlpha = C.clamp(lf.op * intensity, 0, 1);
          ctx.beginPath();
          ctx.moveTo(-lf.len, 0);
          ctx.quadraticCurveTo(0, -lf.len * 0.28, lf.len, 0);
          ctx.quadraticCurveTo(0, lf.len * 0.28, -lf.len, 0);
          ctx.closePath();
          ctx.fill();
          ctx.restore();
        });
      } else if (type === 'embers' || type === 'dust') {
        const count = C.clamp(pt.count || 45, 8, EMBERS.length);
        const isDust = type === 'dust';
        EMBERS.slice(0, count).forEach((em) => {
          const ey = isDust
            ? (em.y + Math.sin(t * 0.9 + em.ph) * 26) % H
            : (H - ((em.y + t * em.vy) % (H + 40)));
          const ex = isDust
            ? (em.x + t * 14) % W
            : (em.x + Math.sin(t * 1.8 + em.ph) * 28);
          ctx.fillStyle = pt.color || (isDust ? '#FFE4A8' : '#F29D4B');
          ctx.globalAlpha = C.clamp(em.op * intensity * (isDust ? 0.55 : 0.85), 0, 1);
          ctx.beginPath(); ctx.arc(ex, ey, isDust ? em.r * 0.72 : em.r, 0, Math.PI * 2); ctx.fill();
        });
        ctx.globalAlpha = 1;
      } else if (type === 'birds') {
        const col = pt.color || C.mixRGB('#201512', '#DCE4F4', (skyState.transMix || 0) * 0.75);
        C.drawBirds(ctx, t, p, {
          count: pt.count || 7,
          start_x: pt.start_x,
          travel_x: pt.travel_x,
          y: pt.y,
          color: col,
          alpha: intensity,
        });
      } else if (type === 'smoke') {
        C.drawSmoke(ctx, pt.x || W * 0.5, pt.y || H * 0.6, t, pt.count || 8, pt.drift_x || 60, pt.rise_h || 190, pt.radius || 22, pt.color || '#7D828A');
      }
    });
  }

  function renderHybridScene(ctx, comp, t, p) {
    const skyState = renderSky(ctx, comp, p);
    renderCelestial(ctx, comp, t, p, skyState);
    renderBackdrop(ctx, comp, t, skyState);
    renderAssetsByLayer(ctx, comp, t, p, 'mid');
    renderLights(ctx, comp, t);
    renderAssetsByLayer(ctx, comp, t, p, 'fore');
    renderParticles(ctx, comp, t, p, skyState);
  }

  global.CineHybridEngine = {
    SKY_PRESETS,
    preloadAssets,
    renderHybridScene,
  };
})(window);
