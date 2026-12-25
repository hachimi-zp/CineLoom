/**
 * CineLoom V7.0 OP 电影级视觉冲击特效引擎（Cinema FX Engine）：
 *   1. `sunburst_rays`    : 动态旋转漫画/OP 放射光束底纹（节拍脉冲 + 柔和边缘衰减）
 *   2. `volumetric_beams` : 教堂/书房斜射丁达尔体积光束 + 光尘微粒漂浮
 *   3. `diagonal_split`   : 刀锋斜切双阵营角色对决分屏（支持两套动态骨骼 SVG 角色同步呼吸与发丝飘动 + 闪光刀锋 + 阵营徽章）
 *   4. `formula_write`    : 数学公式/金句逐字手写推导动画（伴随笔尖光晕与纸卷底衬）
 *
 * 严格遵循无逐帧全屏 ctx.filter 原则，在软件 Skia 渲染下保持极速（< 1ms/帧）。
 */
(function (global) {
  'use strict';

  const C = global.CineCore;
  const FONT_SERIF = '"Songti SC", "Noto Serif SC", "STSong", "SimSun", Georgia, serif';
  const FONT_SANS = '"PingFang SC", "Hiragino Sans GB", "Noto Sans SC", "Microsoft YaHei", sans-serif';
  const FONT_MATH = '"STIX Two Text", "Cambria Math", "Times New Roman", "Songti SC", Georgia, serif';

  function isVertical() { return C.aspect === '9:16'; }

  function mapX(x16) {
    if (!isVertical()) return x16;
    return C.lerp(64, C.W - 64, C.clamp(x16 / 1920, 0, 1));
  }

  function mapY(y16) {
    if (!isVertical()) return y16;
    return 240 + (y16 / 1080) * 1380;
  }

  function fontScale() { return isVertical() ? 0.84 : 1.0; }

  // -------------------------------------------------------------------
  // 1. 动态旋转放射光束底纹 (sunburst_rays)
  // -------------------------------------------------------------------
  function renderSunburstRays(ctx, cfg, t, p, cueState) {
    if (!cfg || cfg === false) return;
    const rays = Math.max(6, Math.min(36, Number(cfg.count || 16)));
    const cx = cfg.cx !== undefined ? mapX(cfg.cx) : C.W * 0.5;
    const cy = cfg.cy !== undefined ? mapY(cfg.cy) : C.H * 0.5;
    const speed = cfg.speed !== undefined ? Number(cfg.speed) : 0.14;
    const baseAlpha = cfg.alpha !== undefined ? Number(cfg.alpha) : 0.16;
    const pulse = 1.0 + .23 * global.CinePrint.pulse(t) + Math.sin(t * 2.6) * 0.12 + (cueState && cueState.glowBoost ? cueState.glowBoost * 0.45 : 0);
    const alpha = C.clamp(baseAlpha * pulse, 0.02, 0.65);
    const color = cfg.color || '#F5BE68';
    const maxR = Math.hypot(C.W, C.H) * 1.05;
    const step = (Math.PI * 2) / rays;
    const rot = t * speed;

    ctx.save();
    ctx.translate(cx, cy);
    ctx.rotate(rot);

    const grad = ctx.createRadialGradient(0, 0, 12, 0, 0, maxR * 0.88);
    grad.addColorStop(0, C.rgbaFromHex(color, alpha * 1.15));
    grad.addColorStop(0.55, C.rgbaFromHex(color, alpha * 0.72));
    grad.addColorStop(1, C.rgbaFromHex(color, 0));
    ctx.fillStyle = grad;

    for (let i = 0; i < rays; i += 2) {
      const a0 = i * step;
      const a1 = a0 + step * (cfg.duty !== undefined ? Number(cfg.duty) : 0.48);
      ctx.beginPath();
      ctx.moveTo(0, 0);
      ctx.arc(0, 0, maxR, a0, a1);
      ctx.closePath();
      ctx.fill();
    }

    // 中心呼吸柔光核
    if (cfg.core_glow !== false) {
      const coreR = Math.min(C.W, C.H) * 0.34;
      const cg = ctx.createRadialGradient(0, 0, 8, 0, 0, coreR);
      cg.addColorStop(0, C.rgbaFromHex(color, alpha * 1.1));
      cg.addColorStop(1, C.rgbaFromHex(color, 0));
      ctx.fillStyle = cg;
      ctx.beginPath();
      ctx.arc(0, 0, coreR, 0, Math.PI * 2);
      ctx.fill();
    }
    ctx.restore();
  }

  // -------------------------------------------------------------------
  // 2. 斜射丁达尔体积光束 + 光尘粒子 (volumetric_beams)
  // -------------------------------------------------------------------
  function renderVolumetricBeams(ctx, cfg, t, p, cueState) {
    if (!cfg || cfg === false) return;
    const W = C.W, H = C.H;
    const count = Math.max(1, Math.min(8, Number(cfg.count || 4)));
    const color = cfg.color || '#F7D28B';
    const baseAlpha = cfg.alpha !== undefined ? Number(cfg.alpha) : 0.14;
    const angleDeg = cfg.angle_deg !== undefined ? Number(cfg.angle_deg) : 28;
    const rad = (angleDeg * Math.PI) / 180;
    const glowBoost = (cueState && cueState.glowBoost) ? (1 + cueState.glowBoost * 0.4) : 1;

    ctx.save();
    ctx.globalCompositeOperation = 'screen';

    for (let i = 0; i < count; i++) {
      const frac = (i + 0.5) / count;
      const sway = Math.sin(t * (0.45 + i * 0.13) + i * 1.9) * 28;
      const topX = C.lerp(W * 0.08, W * 0.72, frac) + sway;
      const beamW = (cfg.width || (isVertical() ? 150 : 210)) * (0.72 + 0.45 * ((i * 37) % 10) / 10);
      const dx = Math.tan(rad) * (H + 260);
      const a = C.clamp(baseAlpha * (0.75 + 0.35 * Math.sin(t * 0.8 + i * 2.1)) * glowBoost, 0.02, 0.42);

      const g = ctx.createLinearGradient(topX, -80, topX + dx * 0.65, H * 0.92);
      g.addColorStop(0, C.rgbaFromHex(color, a * 1.25));
      g.addColorStop(0.55, C.rgbaFromHex(color, a * 0.58));
      g.addColorStop(1, C.rgbaFromHex(color, 0));

      ctx.fillStyle = g;
      ctx.beginPath();
      ctx.moveTo(topX - beamW * 0.35, -100);
      ctx.lineTo(topX + beamW * 0.45, -100);
      ctx.lineTo(topX + dx + beamW * 1.05, H + 120);
      ctx.lineTo(topX + dx - beamW * 0.55, H + 120);
      ctx.closePath();
      ctx.fill();
    }

    // 漂浮于体积光束中的金色光尘
    const dustCount = Math.max(0, Math.min(60, Number(cfg.dust_count !== undefined ? cfg.dust_count : 28)));
    for (let j = 0; j < dustCount; j++) {
      const s1 = Math.sin(j * 127.1 + 31.7) * 43758.5453;
      const u = s1 - Math.floor(s1);
      const s2 = Math.sin(j * 269.5 + 18.3) * 43758.5453;
      const v = s2 - Math.floor(s2);
      const px = ((u * W + t * (12 + (j % 5) * 4) + Math.sin(t * 0.9 + j) * 22) % W + W) % W;
      const py = ((v * H - t * (8 + (j % 4) * 3) + Math.cos(t * 0.7 + j) * 18) % H + H) % H;
      const r = 1.6 + (j % 4) * 0.95;
      const tw = 0.35 + 0.65 * Math.abs(Math.sin(t * 1.8 + j * 1.4));
      ctx.fillStyle = C.rgbaFromHex(color, C.clamp(baseAlpha * 3.8 * tw, 0.08, 0.78));
      ctx.beginPath();
      ctx.arc(px, py, r, 0, Math.PI * 2);
      ctx.fill();
    }
    ctx.restore();
  }

  // -------------------------------------------------------------------
  // 3. 数学公式 / 金句逐字手写推导 (formula_write)
  // -------------------------------------------------------------------
  function renderFormulaWrite(ctx, rawItems, t, p) {
    if (!rawItems) return;
    const list = Array.isArray(rawItems) ? rawItems : [rawItems];
    const fs = fontScale();

    list.forEach((item, idx) => {
      if (!item || typeof item !== 'object') return;
      const startP = item.start_p !== undefined ? Number(item.start_p) : 0.06;
      const endP = item.end_p !== undefined ? Number(item.end_p) : 0.72;
      if (p < startP) return;

      const u = endP > startP ? C.clamp((p - startP) / (endP - startP), 0, 1) : 1;
      const lines = Array.isArray(item.lines) ? item.lines.map(String) : [String(item.text || '')];
      if (!lines.length) return;

      const cx = mapX(item.x !== undefined ? item.x : 960);
      const cy = mapY(item.y !== undefined ? item.y : 420);
      const fontSize = Math.round((item.font_size || 58) * fs);
      const lineGap = Math.round(fontSize * 1.52);
      const color = item.color || '#F7E7C8';
      const glowColor = item.glow_color || '#F5BE68';
      const subText = item.caption ? String(item.caption) : '';
      const tilt = ((item.tilt_deg || 0) * Math.PI) / 180;

      ctx.save();
      ctx.translate(cx, cy);
      if (tilt) ctx.rotate(tilt);

      // 可选复古手稿/羊皮纸底衬
      if (item.parchment) {
        const cardW = Math.round((item.card_w || 860) * (isVertical() ? 0.92 : 1.0));
        const cardH = Math.round(Math.max(190, lines.length * lineGap + (subText ? 96 : 64)));
        const cardIn = C.easeOut(C.clamp((p - startP) / 0.14, 0, 1));
        ctx.save();
        ctx.globalAlpha = cardIn;
        ctx.scale(0.94 + 0.06 * cardIn, 0.94 + 0.06 * cardIn);
        ctx.fillStyle = item.card_bg || '#EFE2C6';
        ctx.beginPath();
        ctx.roundRect(-cardW * 0.5, -cardH * 0.5, cardW, cardH, 10);
        ctx.fill();
        ctx.strokeStyle = C.rgbaFromHex(item.card_border || '#6E4F32', 0.42);
        ctx.lineWidth = 2.4;
        ctx.strokeRect(-cardW * 0.5 + 12, -cardH * 0.5 + 12, cardW - 24, cardH - 24);
        ctx.restore();
      }

      ctx.font = `${item.italic ? 'italic ' : ''}600 ${fontSize}px ${FONT_MATH}`;
      ctx.textAlign = 'left';
      ctx.textBaseline = 'middle';

      const totalChars = Math.max(1, lines.reduce((acc, s) => acc + s.length, 0));
      let shownChars = Math.round(totalChars * C.easeInOut(u));
      const totalH = (lines.length - 1) * lineGap;
      let activeTipX = null;
      let activeTipY = null;

      lines.forEach((ln, li) => {
        const ly = -totalH * 0.5 + li * lineGap - (subText ? 14 : 0);
        const fullW = ctx.measureText(ln).width;
        const startX = -fullW * 0.5;
        if (shownChars <= 0) return;

        const take = Math.min(ln.length, shownChars);
        const partial = ln.slice(0, take);
        shownChars -= take;

        const partW = ctx.measureText(partial).width;
        if (take < ln.length && u < 0.995) {
          activeTipX = startX + partW;
          activeTipY = ly;
        }

        // 柔和底光（高对比度，不用高开销 blur）
        if (item.glow !== false && !item.parchment) {
          ctx.fillStyle = C.rgbaFromHex(glowColor, 0.24);
          ctx.fillText(partial, startX + 2, ly + 2);
        }
        ctx.fillStyle = item.parchment ? (item.ink_color || '#2A1D13') : color;
        ctx.fillText(partial, startX, ly);

        // 下划线装饰（写完该行后优雅滑出）
        if (item.underline_last && li === lines.length - 1 && take === ln.length) {
          const ulU = C.easeOut(C.clamp((u - 0.82) / 0.18, 0, 1));
          ctx.strokeStyle = glowColor;
          ctx.lineWidth = 3.2;
          ctx.lineCap = 'round';
          ctx.beginPath();
          ctx.moveTo(startX, ly + fontSize * 0.62);
          ctx.lineTo(startX + fullW * ulU, ly + fontSize * 0.62);
          ctx.stroke();
        }
      });

      // 书写笔尖发光火星（随当前书写进度实时移动）
      if (item.pen_spark !== false && activeTipX !== null && activeTipY !== null) {
        const sparkR = 26 + Math.sin(t * 28 + idx) * 6;
        const sg = ctx.createRadialGradient(activeTipX, activeTipY, 2, activeTipX, activeTipY, sparkR);
        sg.addColorStop(0, '#FFFFFF');
        sg.addColorStop(0.28, C.rgbaFromHex(glowColor, 0.88));
        sg.addColorStop(1, C.rgbaFromHex(glowColor, 0));
        ctx.fillStyle = sg;
        ctx.beginPath();
        ctx.arc(activeTipX, activeTipY, sparkR, 0, Math.PI * 2);
        ctx.fill();

        // 飞溅的 3 颗细小火星
        for (let k = 0; k < 3; k++) {
          const ang = -1.2 + k * 0.7 + Math.sin(t * 22 + k * 2) * 0.3;
          const dist = 10 + ((t * 48 + k * 11) % 18);
          ctx.fillStyle = C.rgbaFromHex(glowColor, 0.82);
          ctx.beginPath();
          ctx.arc(activeTipX + Math.cos(ang) * dist, activeTipY + Math.sin(ang) * dist, 2.2, 0, Math.PI * 2);
          ctx.fill();
        }
      }

      // 下方注解说明
      if (subText && u > 0.65) {
        const capA = C.easeOut((u - 0.65) / 0.35);
        ctx.globalAlpha = capA;
        ctx.font = `500 ${Math.round(24 * fs)}px ${FONT_SERIF}`;
        ctx.textAlign = 'center';
        ctx.fillStyle = item.parchment ? '#6A4E36' : C.rgbaFromHex(color, 0.78);
        ctx.fillText(subText, 0, totalH * 0.5 + fontSize * 0.92);
      }

      ctx.restore();
    });
  }

  // -------------------------------------------------------------------
  // 4. OP 级刀锋斜切双阵营对决分屏 (diagonal_split)
  // -------------------------------------------------------------------
  function renderDiagonalSplit(ctx, cfg, t, p, cueState, drawAssetFn) {
    if (!cfg || typeof cfg !== 'object') return false;
    const W = C.W, H = C.H;
    const vert = isVertical();
    const enterDur = Math.max(0.08, Number(cfg.enter_dur || 0.22));
    const u = C.easeOut(C.clamp(p / enterDur, 0, 1));
    const slashProgress = C.easeOut(C.clamp(p / Math.max(0.06, enterDur * 0.75), 0, 1));

    // 计算斜切分割线两端点（16:9 从右上切向左下；9:16 从中右切向中左）
    const p1 = vert
      ? { x: W + 40, y: H * 0.41 }
      : { x: W * 0.66, y: -40 };
    const p2 = vert
      ? { x: -40, y: H * 0.59 }
      : { x: W * 0.34, y: H + 40 };

    const leftCfg = cfg.left || {};
    const rightCfg = cfg.right || {};

    function drawHalfPanel(sideCfg, isFirstHalf) {
      ctx.save();
      ctx.beginPath();
      if (vert) {
        if (isFirstHalf) {
          ctx.moveTo(-40, -40);
          ctx.lineTo(W + 40, -40);
          ctx.lineTo(p1.x, p1.y);
          ctx.lineTo(p2.x, p2.y);
        } else {
          ctx.moveTo(p2.x, p2.y);
          ctx.lineTo(p1.x, p1.y);
          ctx.lineTo(W + 40, H + 40);
          ctx.lineTo(-40, H + 40);
        }
      } else if (isFirstHalf) {
        ctx.moveTo(-40, -40);
        ctx.lineTo(p1.x, p1.y);
        ctx.lineTo(p2.x, p2.y);
        ctx.lineTo(-40, H + 40);
      } else {
        ctx.moveTo(W + 40, -40);
        ctx.lineTo(p1.x, p1.y);
        ctx.lineTo(p2.x, p2.y);
        ctx.lineTo(W + 40, H + 40);
      }
      ctx.closePath();
      ctx.clip();

      // 阵营专属渐变底色（兼容 bg: [top, bottom] 或 bg_top / bg_bottom）
      const bgArr = Array.isArray(sideCfg.bg) ? sideCfg.bg : null;
      const bg1 = sideCfg.bg_top || (bgArr && bgArr[0]) || (isFirstHalf ? '#201B3B' : '#2E1712');
      const bg2 = sideCfg.bg_bottom || (bgArr && bgArr[1]) || (isFirstHalf ? '#4B4485' : '#853D20');
      const g = ctx.createLinearGradient(0, 0, W, H);
      g.addColorStop(0, bg1);
      g.addColorStop(1, bg2);
      ctx.fillStyle = g;
      ctx.fillRect(0, 0, W, H);

      // 阵营内部柔和放射光线
      const rayCol = sideCfg.accent || (isFirstHalf ? '#8D96FF' : '#F29A52');
      const rayCx = isFirstHalf ? (vert ? W * 0.5 : W * 0.27) : (vert ? W * 0.5 : W * 0.73);
      const rayCy = isFirstHalf ? (vert ? H * 0.26 : H * 0.48) : (vert ? H * 0.74 : H * 0.54);
      ctx.save();
      ctx.translate(rayCx, rayCy);
      ctx.rotate(t * (isFirstHalf ? 0.14 : -0.14));
      const rg = ctx.createRadialGradient(0, 0, 20, 0, 0, Math.max(W, H) * 0.65);
      rg.addColorStop(0, C.rgbaFromHex(rayCol, 0.24));
      rg.addColorStop(1, C.rgbaFromHex(rayCol, 0));
      ctx.fillStyle = rg;
      const rStep = (Math.PI * 2) / 14;
      for (let i = 0; i < 14; i += 2) {
        ctx.beginPath();
        ctx.moveTo(0, 0);
        ctx.arc(0, 0, Math.max(W, H) * 0.72, i * rStep, (i + 0.45) * rStep);
        ctx.closePath();
        ctx.fill();
      }
      ctx.restore();

      // 绘制本阵营演员（优先 Multi-Pose VTracer 骨骼角色包，次选内置纯矢量关节演员，兼容静态 asset）
      if (sideCfg.actor && sideCfg.actor._pack_asset && sideCfg.actor._pack_asset.src && typeof drawAssetFn === 'function') {
        const slideOffset = (1 - u) * (isFirstHalf ? -140 : 140);
        const defX = isFirstHalf ? (vert ? 540 : 480) : (vert ? 540 : 1440);
        const defY = isFirstHalf ? (vert ? 950 : 1030) : (vert ? 1740 : 1030);
        const sc = sideCfg.actor.scale !== undefined ? Number(sideCfg.actor.scale) : 1.0;
        const bodySpan = Math.max(0.5, Number(sideCfg.actor._pack_asset.body_span_ratio) || 0.90);
        const feetPad = Math.max(0, Number(sideCfg.actor._pack_asset.feet_pad_ratio) || 0.025);
        const scaleMode = sideCfg.actor.scale_mode || 'proportional';
        const statureMul = scaleMode === 'uniform'
          ? 1.0
          : Math.max(0.68, Math.min(1.32, Number(sideCfg.actor._pack_asset.stature_scale) || 1.0));
        const useHeightMode = sideCfg.actor.height !== undefined || sideCfg.actor.width === undefined;
        const baseBodyH = sideCfg.actor.height !== undefined ? Number(sideCfg.actor.height) : Math.round(740 * sc);
        const targetBodyH = Math.round(baseBodyH * statureMul);
        const normSvgH = Math.round(targetBodyH / bodySpan);
        const baseY = sideCfg.actor.y !== undefined ? Number(sideCfg.actor.y) : defY;
        const packAsset = {
          src: sideCfg.actor._pack_asset.src,
          tint: 'original',
          x: (sideCfg.actor.x !== undefined ? sideCfg.actor.x : defX) + slideOffset,
          y: useHeightMode ? Math.round(baseY + normSvgH * feetPad) : baseY,
          anchor: 'bottom-center',
          flip_x: sideCfg.actor.facing === 'left',
          rig: { amp: 1.15, speed: 1.05 },
          rim_light: { color: sideCfg.actor._pack_asset.rim_color || rayCol, dx: isFirstHalf ? 5 : -5, dy: -3, blur: 8, alpha: 0.48 },
          motion: { type: 'character_breathe', amp: 5, speed: 1.45 },
        };
        if (useHeightMode) {
          packAsset.height = normSvgH;
        } else {
          packAsset.width = Number(sideCfg.actor.width);
        }
        if (vert) {
          packAsset.vertical = useHeightMode
            ? { x: 540 + slideOffset * 0.55, y: isFirstHalf ? 950 : 1730, height: Math.round(normSvgH * 0.88) }
            : { x: 540 + slideOffset * 0.55, y: isFirstHalf ? 950 : 1730, width: Math.round(Math.min(580, packAsset.width * 0.9)) };
        }
        drawAssetFn(packAsset, isFirstHalf ? 0 : 1);
      } else if (sideCfg.actor && global.CineActorEngine) {
        const slideOffset = (1 - u) * (isFirstHalf ? -140 : 140);
        const defX = isFirstHalf ? (vert ? 540 : 480) : (vert ? 540 : 1440);
        const defY = isFirstHalf ? (vert ? 960 : 1030) : (vert ? 1740 : 1045);
        const aClone = Object.assign({ scale: vert ? 1.88 : 2.1, raw_coords: vert, bust: true }, sideCfg.actor);
        aClone.x = (vert ? 540 : (sideCfg.actor.x !== undefined ? sideCfg.actor.x : defX)) + slideOffset * (vert ? 0.5 : 1.0);
        aClone.y = vert ? defY : (sideCfg.actor.y !== undefined ? sideCfg.actor.y : defY);
        if (vert) aClone.scale = 1.92;
        global.CineActorEngine.renderActor(ctx, aClone, t, p);
      } else if (sideCfg.asset && typeof drawAssetFn === 'function') {
        const slideOffset = (1 - u) * (isFirstHalf ? -140 : 140);
        const defX = isFirstHalf ? (vert ? 540 : 480) : (vert ? 540 : 1430);
        const defY = isFirstHalf ? (vert ? 860 : 1030) : (vert ? 1680 : 1050);
        const cloned = Object.assign(
          {
            tint: 'original',
            width: vert ? 540 : 660,
            anchor: 'bottom-center',
            motion: { type: 'character_breathe', amp: 5, speed: 1.45 },
          },
          sideCfg.asset
        );
        cloned.x = (sideCfg.asset.x !== undefined ? sideCfg.asset.x : defX) + slideOffset;
        cloned.y = sideCfg.asset.y !== undefined ? sideCfg.asset.y : defY;
        if (vert && !sideCfg.asset.vertical) {
          cloned.vertical = {
            x: 540 + slideOffset * 0.65,
            y: isFirstHalf ? 930 : 1710,
            width: Math.round(Math.min(580, (cloned.width || 560) * 0.9)),
          };
        }
        drawAssetFn(cloned, isFirstHalf ? 0 : 1);
      }

      // 阵营角标名牌（如 GEMINI / CLAUDE，动态测宽避让顶栏与画幅边缘）
      if (sideCfg.label) {
        const badgeA = C.easeOut(C.clamp((p - 0.12) / 0.16, 0, 1));
        const labelStr = String(sideCfg.label);
        ctx.save();
        ctx.globalAlpha = badgeA;
        ctx.font = `800 30px ${FONT_SANS}`;
        const labelW = ctx.measureText(labelStr).width;
        const bw = Math.max(206, Math.round(labelW + 52));
        const bh = 60;
        const bx = isFirstHalf ? (vert ? 68 : 84) : (vert ? W - bw - 68 : W - bw - 84);
        const by = isFirstHalf ? (vert ? 220 : 138) : (vert ? H - 250 : H - 240);
        ctx.fillStyle = 'rgba(12, 14, 22, 0.78)';
        ctx.beginPath();
        ctx.roundRect(bx, by, bw, bh, 8);
        ctx.fill();
        ctx.fillStyle = rayCol;
        ctx.fillRect(bx, by, 7, bh);
        ctx.fillStyle = '#F7F3EC';
        ctx.textAlign = 'center';
        ctx.textBaseline = 'middle';
        ctx.fillText(labelStr, bx + bw * 0.5 + 3, by + bh * 0.5 + 1);
        ctx.restore();
      }

      // 阵营宣言短句（如 "有人爬梯子，" / "有人另辟蹊径。"，自动避让刀锋斜切线）
      if (sideCfg.caption) {
        const capDelay = sideCfg.caption_at !== undefined ? Number(sideCfg.caption_at) : (isFirstHalf ? 0.24 : 0.42);
        const capA = C.easeOut(C.clamp((p - capDelay) / 0.18, 0, 1));
        const capStr = String(sideCfg.caption);
        ctx.save();
        ctx.globalAlpha = capA;
        ctx.font = `700 ${Math.round((sideCfg.caption_size || 38) * fontScale())}px ${FONT_SERIF}`;
        const tw = ctx.measureText(capStr).width;
        const halfPill = tw * 0.5 + 26;
        const ty = sideCfg.caption_y !== undefined
          ? mapY(sideCfg.caption_y)
          : (isFirstHalf ? (vert ? H * 0.21 : H * 0.85) : (vert ? H * 0.56 : H * 0.15));
        let tx = sideCfg.caption_x !== undefined
          ? mapX(sideCfg.caption_x)
          : (isFirstHalf ? (vert ? W * 0.5 : W * 0.25) : (vert ? W * 0.5 : W * 0.76));
        if (!vert && sideCfg.caption_x === undefined) {
          // 按当前 y 处斜切线 x 坐标做安全避让（留 40px 呼吸距）
          const bladeX = p1.x + ((ty - p1.y) / Math.max(1, p2.y - p1.y)) * (p2.x - p1.x);
          if (isFirstHalf) {
            tx = Math.min(tx, bladeX - halfPill - 42);
            tx = Math.max(halfPill + 48, tx);
          } else {
            tx = Math.max(tx, bladeX + halfPill + 42);
            tx = Math.min(W - halfPill - 48, tx);
          }
        }
        ctx.fillStyle = 'rgba(10, 12, 20, 0.78)';
        ctx.beginPath();
        ctx.roundRect(tx - halfPill, ty - 31, halfPill * 2, 62, 9);
        ctx.fill();
        ctx.strokeStyle = C.rgbaFromHex(rayCol, 0.72);
        ctx.lineWidth = 2;
        ctx.stroke();
        ctx.fillStyle = '#FFF9F0';
        ctx.textAlign = 'center';
        ctx.textBaseline = 'middle';
        ctx.fillText(capStr, tx, ty + 1);
        ctx.restore();
      }

      ctx.restore();
    }

    drawHalfPanel(leftCfg, true);
    drawHalfPanel(rightCfg, false);

    // 刀锋闪光斜线（从 p1 瞬间劈斩到 p2）
    const curX = C.lerp(p1.x, p2.x, slashProgress);
    const curY = C.lerp(p1.y, p2.y, slashProgress);
    const slashCol = cfg.slash_color || '#FFFFFF';

    ctx.save();
    // 外层光晕刀芒
    ctx.strokeStyle = C.rgbaFromHex(slashCol, 0.32);
    ctx.lineWidth = 26;
    ctx.lineCap = 'round';
    ctx.beginPath();
    ctx.moveTo(p1.x, p1.y);
    ctx.lineTo(curX, curY);
    ctx.stroke();

    // 核心锐利白刃
    ctx.strokeStyle = slashCol;
    ctx.lineWidth = 8;
    ctx.beginPath();
    ctx.moveTo(p1.x, p1.y);
    ctx.lineTo(curX, curY);
    ctx.stroke();

    // 斩击瞬间的中心爆发耀斑
    if (p < enterDur * 1.4) {
      const flareA = Math.sin(C.clamp(p / (enterDur * 1.4), 0, 1) * Math.PI) * 0.85;
      const fx = (p1.x + p2.x) * 0.5;
      const fy = (p1.y + p2.y) * 0.5;
      const fg = ctx.createRadialGradient(fx, fy, 4, fx, fy, 220);
      fg.addColorStop(0, `rgba(255, 255, 255, ${flareA.toFixed(3)})`);
      fg.addColorStop(0.35, `rgba(255, 220, 150, ${(flareA * 0.45).toFixed(3)})`);
      fg.addColorStop(1, 'rgba(255, 220, 150, 0)');
      ctx.fillStyle = fg;
      ctx.beginPath();
      ctx.arc(fx, fy, 220, 0, Math.PI * 2);
      ctx.fill();
    }
    ctx.restore();
    return true;
  }

  // -------------------------------------------------------------------
  // 5. V8.0 书卷电影级底部渐变引语打字机字幕 (editorial_quote)
  // -------------------------------------------------------------------
  function renderEditorialQuote(ctx, cfg, t, p) {
    if (isVertical() && cfg?.vertical) cfg = {...cfg, ...cfg.vertical};
    if (!cfg || typeof cfg !== 'object') return;
    const W = C.W, H = C.H;
    const fs = fontScale();
    const lines = Array.isArray(cfg.lines) ? cfg.lines.map(String) : (cfg.text ? [String(cfg.text)] : []);
    if (!lines.length && !cfg.epigraph) return;

    const startP = cfg.start_p !== undefined ? Number(cfg.start_p) : 0.04;
    const endP = cfg.end_p !== undefined ? Number(cfg.end_p) : 0.72;
    const u = endP > startP ? C.clamp((p - startP) / (endP - startP), 0, 1) : 1;
    const fadeIn = C.easeOut(C.clamp((p - Math.max(0, startP - 0.04)) / 0.14, 0, 1));
    if (fadeIn <= 0.01) return;

    ctx.save();
    ctx.globalAlpha = fadeIn;

    // 底部柔和电影渐变暗衬（绝非生硬黑盒与粗黑描边）
    if (cfg.scrim !== false) {
      const scrimH = cfg.scrim_h || Math.round(H * 0.34);
      const sg = ctx.createLinearGradient(0, H - scrimH, 0, H);
      sg.addColorStop(0, 'rgba(8, 10, 18, 0)');
      sg.addColorStop(0.42, 'rgba(8, 10, 18, 0.62)');
      sg.addColorStop(1, 'rgba(6, 8, 14, 0.90)');
      ctx.fillStyle = sg;
      ctx.fillRect(0, H - scrimH, W, scrimH);
    }

    const baseY = cfg.y !== undefined ? mapY(cfg.y) : (isVertical() ? H * 0.78 : H * 0.825);
    const fontSize = Math.round((cfg.font_size || 46) * fs);
    const lineGap = Math.round(fontSize * 1.48);
    const baseColor = cfg.color || '#F7F2E8';
    const kwColor = cfg.accent || '#F2B84B';

    // 上方斜体金字引子（如 »sehr wahrscheinlich«）
    if (cfg.epigraph) {
      const epA = C.easeOut(C.clamp((p - Math.max(0, startP - 0.02)) / 0.16, 0, 1));
      ctx.save();
      ctx.globalAlpha = fadeIn * epA;
      ctx.font = `italic 600 ${Math.round((cfg.epigraph_size || 34) * fs)}px ${FONT_SERIF}`;
      ctx.textAlign = 'center';
      ctx.textBaseline = 'middle';
      ctx.fillStyle = 'rgba(6, 8, 14, 0.85)';
      ctx.fillText(String(cfg.epigraph), W * 0.5 + 2, baseY - lineGap * 0.96 + 3);
      ctx.fillStyle = kwColor;
      ctx.fillText(String(cfg.epigraph), W * 0.5, baseY - lineGap * 0.96);
      ctx.restore();
    }

    // 解析含【关键词】的逐字打字机显示
    const parsedLines = lines.map((raw) => {
      const tokens = [];
      String(raw).split(/(【[^】]+】)/).forEach((seg) => {
        if (!seg) return;
        const isKw = seg.startsWith('【') && seg.endsWith('】');
        const body = isKw ? seg.slice(1, -1) : seg;
        for (const ch of Array.from(body)) {
          tokens.push({ ch, isKw });
        }
      });
      return tokens;
    });
    const totalChars = Math.max(1, parsedLines.reduce((acc, a) => acc + a.length, 0));
    let showBudget = cfg.typewriter === false ? totalChars : Math.round(totalChars * C.easeInOut(u));

    ctx.font = `600 ${fontSize}px ${FONT_SERIF}`;
    ctx.textAlign = 'left';
    ctx.textBaseline = 'middle';
    const alignMode = cfg.align || 'center';

    parsedLines.forEach((toks, li) => {
      const ly = baseY + li * lineGap;
      const fullStr = toks.map((tk) => tk.ch).join('');
      const fullW = ctx.measureText(fullStr).width;
      let curX = alignMode === 'left' ? mapX(cfg.x || 140) : (W * 0.5 - fullW * 0.5);
      if (showBudget <= 0) return;

      const take = Math.min(toks.length, showBudget);
      showBudget -= take;
      for (let ci = 0; ci < take; ci++) {
        const tk = toks[ci];
        ctx.fillStyle = 'rgba(0, 0, 0, 0.55)';
        ctx.fillText(tk.ch, curX + 2, ly + 3);
        ctx.fillStyle = tk.isKw ? kwColor : baseColor;
        ctx.fillText(tk.ch, curX, ly);
        curX += ctx.measureText(tk.ch).width;
      }
    });

    // 右下角优雅署名（如 — 黎曼，1859）
    if (cfg.attribution) {
      const attrStart = Math.max(0.55, endP - 0.12);
      const attrA = C.easeOut(C.clamp((p - attrStart) / 0.18, 0, 1));
      if (attrA > 0.01) {
        ctx.save();
        ctx.globalAlpha = fadeIn * attrA;
        ctx.font = `500 ${Math.round(28 * fs)}px ${FONT_SERIF}`;
        ctx.textAlign = 'right';
        ctx.textBaseline = 'middle';
        ctx.fillStyle = 'rgba(232, 224, 210, 0.76)';
        const attrY = baseY + (lines.length - 1) * lineGap + lineGap * 0.86;
        ctx.fillText(String(cfg.attribution), W - (isVertical() ? 72 : 168), attrY);
        ctx.restore();
      }
    }

    ctx.restore();
  }

  // -------------------------------------------------------------------
  // 6. V8.0 踩点极简年份/金句闪切卡 (flash_card) — 复刻 00:11 / 00:12 / 00:14
  // -------------------------------------------------------------------
  function renderFlashTitleCard(ctx, cfg, t, p) {
    if (!cfg || typeof cfg !== 'object') return;
    const W = C.W, H = C.H;
    const fs = fontScale();
    const enterU = C.easeOut(C.clamp(p / 0.18, 0, 1));
    const popScale = 0.92 + 0.08 * enterU;
    const cx = W * 0.5;
    const cy = H * 0.5;

    ctx.save();
    ctx.translate(cx, cy);
    ctx.scale(popScale, popScale);
    ctx.globalAlpha = cfg.hard_cut ? 1 : enterU;
    ctx.textAlign = 'center';
    ctx.textBaseline = 'middle';

    const gold = cfg.color || '#F2B84B';
    const subCol = cfg.sub_color || '#F4EFE4';

    if (cfg.minimal_line) {
      // 极简静默金句（如 "167 年，无人登顶。"）
      ctx.font = `600 ${Math.round((cfg.font_size || 58) * fs)}px ${FONT_SERIF}`;
      ctx.fillStyle = subCol;
      ctx.fillText(String(cfg.minimal_line), 0, 0);
      ctx.restore();
      return;
    }

    const hasHero = !!cfg.hero;
    const hasSub = !!cfg.sub;
    const hasBottom = !!cfg.bottom_highlight;
    const yOffset = hasBottom ? -78 : (hasSub ? -36 : 0);

    if (hasHero) {
      ctx.font = `900 ${Math.round((cfg.hero_size || 136) * fs)}px "Georgia", ${FONT_SERIF}`;
      ctx.fillStyle = C.rgbaFromHex(gold, 0.22);
      ctx.fillText(String(cfg.hero), 0, yOffset + 4);
      ctx.fillStyle = gold;
      ctx.fillText(String(cfg.hero), 0, yOffset);
    }
    if (hasSub) {
      ctx.font = `600 ${Math.round((cfg.sub_size || 44) * fs)}px ${FONT_SERIF}`;
      ctx.fillStyle = subCol;
      ctx.fillText(String(cfg.sub), 0, yOffset + (hasHero ? Math.max(110, (cfg.hero_size || 136) * .79) : 0));
    }
    if (hasBottom) {
      const botU = C.easeOut(C.clamp((p - 0.14) / 0.20, 0, 1));
      ctx.globalAlpha = enterU * botU;
      ctx.font = `900 ${Math.round((cfg.bottom_size || 72) * fs)}px "Georgia", ${FONT_SERIF}`;
      ctx.fillStyle = gold;
      ctx.fillText(String(cfg.bottom_highlight), 0, yOffset + Math.max(198, (cfg.hero_size || 136) * 1.34));
    }

    ctx.restore();
  }

  global.CineCinemaFx = {
    renderSunburstRays,
    renderVolumetricBeams,
    renderFormulaWrite,
    renderDiagonalSplit,
    renderEditorialQuote,
    renderFlashTitleCard,
  };
})(window);
