/**
 * CineLoom V7.0 程序化叙事场景原语库（Storytelling Cinema Primitives）
 *
 * 完整覆盖并超越高端矢量科普/OP 视频的四大高难视觉段落（100% 纯程序化矢量，双画幅自适应）：
 *   1. `fractal_tree`     : 金色分形知识之树 / 数学之树（支持生长动画、树顶明珠光环、透视金光大道、梯子果实标签与 `climb_zoom` 冲顶透视）
 *   2. `quill_manuscript` : 倾斜古羊皮纸 + 跳动烛台 + 真实跟随笔迹移动的矢量羽毛笔逐字书写公式
 *   3. `wave_zeros`       : 发光零点波形可视化（金色正弦波动态延伸 + 临界线零点逐个爆闪脉冲 + 指数大数）
 *   4. `portrait_parade`  : 历史人物无眼三色群像快切（欧几里得 → 欧拉 → 高斯 → 黎曼 → 希尔伯特 → 哈代 → 图灵，自带进度点与斜切色带）
 */
(function (global) {
  'use strict';

  const C = global.CineCore;
  const FONT_SERIF = '"Songti SC", "Noto Serif SC", "STSong", "SimSun", Georgia, serif';
  const FONT_SANS = '"PingFang SC", "Hiragino Sans GB", "Noto Sans SC", "Microsoft YaHei", sans-serif';
  const FONT_MATH = '"STIX Two Text", "Cambria Math", "Times New Roman", "Songti SC", Georgia, serif';

  function isVertical() { return C.aspect === '9:16'; }
  function mapX(x16) { return isVertical() ? C.lerp(72, C.W - 72, C.clamp(x16 / 1920, -0.1, 1.1)) : x16; }
  function mapY(y16) { return isVertical() ? (240 + (y16 / 1080) * 1380) : y16; }
  function fScale() { return isVertical() ? 0.82 : 1.0; }

  // -------------------------------------------------------------------
  // 1. 程序化金色知识之树 / 数学之树 (fractal_tree)
  // -------------------------------------------------------------------
  function drawGoldenTreeStructure(ctx, rootX, rootY, trunkLen, trunkW, growP, t, color, fruitColor, seedBase) {
    const rng = C.mkRng(seedBase || 185907);

    function branch(x, y, len, angle, width, depth, maxDepth, delay) {
      const localU = C.clamp((growP - delay) / Math.max(0.08, 0.24), 0, 1);
      // Always traverse every fork so the random stream is independent of growth.
      const visible = localU > 0.005;
      const curLen = len * C.easeOut(localU);
      const sway = Math.sin(t * 1.15 + depth * 0.9 + x * 0.01) * (0.012 * (maxDepth - depth + 1));
      const ang = angle + sway;
      const ex = x + Math.cos(ang) * curLen;
      const ey = y + Math.sin(ang) * curLen;
      const mx = (x + ex) * 0.5 + Math.cos(ang + Math.PI * 0.5) * curLen * 0.08 * (rng() - 0.5);
      const my = (y + ey) * 0.5 + Math.sin(ang + Math.PI * 0.5) * curLen * 0.08 * (rng() - 0.5);

      ctx.strokeStyle = color;
      ctx.lineWidth = Math.max(1.4, width);
      ctx.lineCap = 'round';
      ctx.beginPath();
      ctx.moveTo(x, y);
      ctx.quadraticCurveTo(mx, my, ex, ey);
      if (visible) ctx.stroke();

      if (depth <= 1) {
        const size = 6.2 + rng() * 6.4;
        if (localU > 0.72) {
          const fr = size * C.easeOut((localU - 0.72) / 0.28);
          const tw = 0.78 + 0.22 * Math.sin(t * 2.8 + x * 0.03 + y * 0.02);
          ctx.fillStyle = fruitColor;
          ctx.globalAlpha = tw;
          ctx.beginPath();
          ctx.arc(ex, ey, fr, 0, Math.PI * 2);
          ctx.fill();
          ctx.globalAlpha = 1;
        }
        return;
      }

      const spread = depth === maxDepth ? 0.54 : (0.42 + rng() * 0.16);
      const nextDelay = delay + 0.08;
      branch(ex, ey, len * (0.71 + rng() * 0.08), ang - spread * (0.78 + rng() * 0.35), width * 0.66, depth - 1, maxDepth, nextDelay);
      branch(ex, ey, len * (0.71 + rng() * 0.08), ang + spread * (0.78 + rng() * 0.35), width * 0.66, depth - 1, maxDepth, nextDelay + 0.02);
      if (depth >= 3 && rng() > 0.32) {
        branch(ex, ey, len * 0.64, ang + (rng() - 0.5) * 0.25, width * 0.56, depth - 1, maxDepth, nextDelay + 0.04);
      }
    }

    ctx.save();
    // 树根向两侧苍劲盘曲舒展
    ctx.strokeStyle = color;
    ctx.lineCap = 'round';
    [-1, 1].forEach((dir) => {
      ctx.lineWidth = trunkW * 0.56;
      ctx.beginPath();
      ctx.moveTo(rootX, rootY - 26);
      ctx.bezierCurveTo(rootX + dir * trunkW * 1.4, rootY - 6, rootX + dir * trunkW * 3.0, rootY - 12, rootX + dir * trunkW * 5.2, rootY + 8);
      ctx.stroke();
      ctx.lineWidth = trunkW * 0.34;
      ctx.beginPath();
      ctx.moveTo(rootX + dir * trunkW * 1.2, rootY - 10);
      ctx.quadraticCurveTo(rootX + dir * trunkW * 2.4, rootY + 4, rootX + dir * trunkW * 3.8, rootY + 18);
      ctx.stroke();
    });
    // 6 层繁茂苍劲金色分形树冠（超过 160 个发光定理节点！）
    branch(rootX, rootY, trunkLen, -Math.PI * 0.5, trunkW, 6, 6, 0.0);
    ctx.restore();
  }

  function renderFractalTree(ctx, cfg, t, p) {
    if (!cfg || cfg === false) return;
    const W = C.W, H = C.H;
    const mode = cfg.mode || 'hero'; // hero | climb_zoom | backdrop
    const gold = cfg.color || '#F2C15A';
    const fruitCol = cfg.fruit_color || '#FFE394';

    ctx.save();
    if (mode === 'climb_zoom') {
      // 复刻 00:26-00:27：极强纵深透视金光树干直冲树顶明珠，顶部紫色云带 + 渺小斜梯
      const cx = W * 0.5;
      const topY = isVertical() ? H * 0.18 : H * 0.10;
      const zoomShift = C.easeInOut(p) * 44;
      const rush = 1 + (cfg.rush || 0) * p * p;
      ctx.translate(cx, topY);
      ctx.scale(rush, rush);
      ctx.translate(-cx, -topY);

      // 两侧透视色带
      const bands = [
        ['#18283A', 0.18],
        ['#223B36', 0.42],
        ['#4F2A22', 0.66],
      ];
      bands.forEach(([bcol, frac]) => {
        ctx.fillStyle = bcol;
        ctx.globalAlpha = 0.58;
        ctx.beginPath();
        ctx.moveTo(cx, topY);
        ctx.lineTo(0, H * (0.30 + frac * 0.68));
        ctx.lineTo(0, H * (0.52 + frac * 0.68));
        ctx.closePath();
        ctx.fill();
        ctx.beginPath();
        ctx.moveTo(cx, topY);
        ctx.lineTo(W, H * (0.30 + frac * 0.68));
        ctx.lineTo(W, H * (0.52 + frac * 0.68));
        ctx.closePath();
        ctx.fill();
      });
      ctx.globalAlpha = 1;

      // 顶部两侧柔和暗紫云层剪影（营造云端之上的苍穹感）
      const cloudCol = '#2C264A';
      ctx.fillStyle = cloudCol;
      ctx.globalAlpha = 0.72;
      [
        [W * 0.12, topY + 26, 210, 42],
        [W * 0.28, topY + 12, 165, 34],
        [W * 0.72, topY + 16, 175, 36],
        [W * 0.88, topY + 30, 220, 44],
      ].forEach(([clx, cly, rx, ry]) => {
        ctx.beginPath(); ctx.ellipse(clx, cly, rx, ry, 0, 0, Math.PI * 2); ctx.fill();
      });
      ctx.globalAlpha = 1;

      // 透视金色树干大道
      const trunkG = ctx.createLinearGradient(cx, H, cx, topY);
      trunkG.addColorStop(0, '#D99E3D');
      trunkG.addColorStop(0.55, gold);
      trunkG.addColorStop(1, '#FFF3C4');
      ctx.fillStyle = trunkG;
      ctx.beginPath();
      ctx.moveTo(cx - W * 0.16, H + 40);
      ctx.lineTo(cx - 10, topY + 24);
      ctx.lineTo(cx + 10, topY + 24);
      ctx.lineTo(cx + W * 0.16, H + 40);
      ctx.closePath();
      ctx.fill();

      // 沿透视树干向两侧舒展的繁茂有机曲枝与金色果实群（苍劲弧线 + 多级分叉 + 丰盈金果！）
      const rng = C.mkRng(202607);
      for (let i = 0; i < 11; i++) {
        const u = i / 10;
        const by = C.lerp(H * 0.90, topY + 58, Math.pow(u, 0.80)) + zoomShift * (1 - u);
        const span = C.lerp(W * 0.47, 94, u);
        const bw = C.lerp(13.5, 2.4, u);
        [-1, 1].forEach((dir) => {
          const sx = cx + dir * C.lerp(62, 6, u);
          // 弯曲向上盘曲的主枝（大幅弧度而非直棍）
          const c1x = sx + dir * span * 0.36;
          const c1y = by + span * (0.06 - rng() * 0.05);
          const c2x = sx + dir * span * 0.70;
          const c2y = by - span * (0.14 + rng() * 0.08);
          const ex = sx + dir * span;
          const ey = by - span * (0.18 + rng() * 0.12);
          ctx.strokeStyle = gold;
          ctx.lineWidth = bw;
          ctx.lineCap = 'round';
          ctx.beginPath();
          ctx.moveTo(sx, by);
          ctx.bezierCurveTo(c1x, c1y, c2x, c2y, ex, ey);
          ctx.stroke();

          // 衍生上下交错二次与三次曲叉 + 密集金果圆珠群
          for (let k = 1; k <= 5; k++) {
            const ku = k / 5;
            const bx = C.lerp(sx, ex, 0.18 + ku * 0.78);
            const by2 = C.lerp(by, ey, 0.18 + ku * 0.78) + Math.sin(ku * Math.PI) * 14;
            const subLen = span * (0.14 + rng() * 0.12) * (1 - ku * 0.32);
            const upOrDown = (k % 2 === 0 ? -1 : 1);
            const subAng = dir > 0
              ? (-0.55 + upOrDown * (0.35 + rng() * 0.35))
              : (-2.59 - upOrDown * (0.35 + rng() * 0.35));
            const fx = bx + Math.cos(subAng) * subLen;
            const fy = by2 + Math.sin(subAng) * subLen;
            ctx.strokeStyle = gold;
            ctx.lineWidth = Math.max(1.3, bw * 0.42);
            ctx.beginPath();
            ctx.moveTo(bx, by2);
            ctx.quadraticCurveTo((bx + fx) * 0.5, (by2 + fy) * 0.5 - 10 * upOrDown, fx, fy);
            ctx.stroke();
            ctx.fillStyle = fruitCol;
            const fr = C.lerp(10.5, 3.0, u);
            ctx.beginPath(); ctx.arc(fx, fy, fr, 0, Math.PI * 2); ctx.fill();
            ctx.beginPath(); ctx.arc(fx + dir * fr * 1.4, fy - fr * 0.9, fr * 0.68, 0, Math.PI * 2); ctx.fill();
            ctx.beginPath(); ctx.arc((bx + fx) * 0.5, (by2 + fy) * 0.5 - fr, fr * 0.58, 0, Math.PI * 2); ctx.fill();
          }
        });
      }

      // 渺小的斜放梯子（视觉隐喻："梯子永远够不到"）
      ctx.save();
      ctx.strokeStyle = '#6B3420';
      ctx.lineWidth = 7;
      ctx.beginPath();
      ctx.moveTo(cx + 52, H + 10); ctx.lineTo(cx + 96, H * 0.66);
      ctx.moveTo(cx + 116, H + 10); ctx.lineTo(cx + 150, H * 0.66);
      ctx.stroke();
      ctx.lineWidth = 5;
      for (let r = 0; r < 9; r++) {
        const ru = r / 8;
        ctx.beginPath();
        ctx.moveTo(C.lerp(cx + 56, cx + 94, ru), C.lerp(H - 12, H * 0.68, ru));
        ctx.lineTo(C.lerp(cx + 114, cx + 148, ru), C.lerp(H - 12, H * 0.68, ru));
        ctx.stroke();
      }
      ctx.restore();

      // 树顶遥不可及的发光同心圆明珠
      const pulse = 1 + 0.12 * Math.sin(t * 3.2) + .18 * global.CinePrint.pulse(t);
      const pg = ctx.createRadialGradient(cx, topY, 4, cx, topY, 128 * pulse);
      pg.addColorStop(0, '#FFFFFF');
      pg.addColorStop(0.25, 'rgba(255, 232, 162, 0.72)');
      pg.addColorStop(1, 'rgba(255, 220, 120, 0)');
      ctx.fillStyle = pg;
      ctx.beginPath(); ctx.arc(cx, topY, 128 * pulse, 0, Math.PI * 2); ctx.fill();
      ctx.strokeStyle = 'rgba(255, 240, 198, 0.75)';
      ctx.lineWidth = 2.2;
      [26, 52, 82].forEach((rr) => {
        ctx.beginPath(); ctx.arc(cx, topY, rr * (0.96 + 0.04 * pulse), 0, Math.PI * 2); ctx.stroke();
      });
      ctx.fillStyle = '#FFFDF5';
      ctx.beginPath(); ctx.arc(cx, topY, 10, 0, Math.PI * 2); ctx.fill();
    } else {
      const rootX = mapX(cfg.x !== undefined ? cfg.x : 960);
      const rootY = mapY(cfg.y !== undefined ? cfg.y : 880);
      const scale = (cfg.scale !== undefined ? Number(cfg.scale) : 1.0) * (isVertical() ? 0.82 : 1.0);
      const growP = cfg.grow === false ? 1.0 : C.clamp(p / Math.max(0.15, Number(cfg.grow_dur || 0.55)), 0.15, 1.0);

      // 可选透视金光大道（脚下通往树干）
      if (cfg.road !== false) {
        const rg = ctx.createLinearGradient(rootX, rootY, rootX, H);
        rg.addColorStop(0, C.rgbaFromHex(gold, 0.92));
        rg.addColorStop(1, C.rgbaFromHex('#C7882C', 0.35));
        ctx.fillStyle = rg;
        ctx.beginPath();
        ctx.moveTo(rootX - 18 * scale, rootY - 6);
        ctx.lineTo(rootX + 18 * scale, rootY - 6);
        ctx.lineTo(rootX + 260 * scale, H + 20);
        ctx.lineTo(rootX - 260 * scale, H + 20);
        ctx.closePath();
        ctx.fill();
      }

      // 树冠背后的微弱暖光晕
      const halo = ctx.createRadialGradient(rootX, rootY - 290 * scale, 20, rootX, rootY - 290 * scale, 420 * scale);
      halo.addColorStop(0, C.rgbaFromHex(gold, 0.24));
      halo.addColorStop(1, C.rgbaFromHex(gold, 0));
      ctx.fillStyle = halo;
      ctx.beginPath(); ctx.arc(rootX, rootY - 290 * scale, 420 * scale, 0, Math.PI * 2); ctx.fill();

      drawGoldenTreeStructure(ctx, rootX, rootY, 195 * scale, 26 * scale, growP, t, gold, fruitCol, cfg.seed || 185907);

      // 树顶明珠
      if (cfg.pearl !== false) {
        const py = rootY - 652 * scale;
        const pulse = 1 + 0.1 * Math.sin(t * 3.0) + .18 * global.CinePrint.pulse(t);
        const pg = ctx.createRadialGradient(rootX, py, 3, rootX, py, 74 * scale * pulse);
        pg.addColorStop(0, '#FFFFFF');
        pg.addColorStop(0.32, C.rgbaFromHex('#FFE498', 0.65));
        pg.addColorStop(1, C.rgbaFromHex('#FFE498', 0));
        ctx.fillStyle = pg;
        ctx.beginPath(); ctx.arc(rootX, py, 74 * scale * pulse, 0, Math.PI * 2); ctx.fill();
        ctx.strokeStyle = 'rgba(255, 240, 196, 0.72)';
        ctx.lineWidth = 2;
        ctx.beginPath(); ctx.arc(rootX, py, 24 * scale, 0, Math.PI * 2); ctx.stroke();
        ctx.beginPath(); ctx.arc(rootX, py, 44 * scale, 0, Math.PI * 2); ctx.stroke();
        ctx.fillStyle = '#FFFFFF';
        ctx.beginPath(); ctx.arc(rootX, py, 8 * scale, 0, Math.PI * 2); ctx.fill();
      }

      // 可选风格化蓝紫斜云带（复刻 00:15 数学之树背景层次）
      if (cfg.stylized_clouds) {
        ctx.save();
        ctx.fillStyle = '#332C58';
        ctx.globalAlpha = 0.56;
        [
          [W * 0.08, H * 0.22, 340, 38, -0.14],
          [W * 0.86, H * 0.28, 360, 40, -0.12],
          [W * 0.18, H * 0.52, 380, 44, -0.10],
          [W * 0.82, H * 0.58, 340, 42, -0.12],
        ].forEach(([cx0, cy0, rx, ry, rot]) => {
          ctx.save();
          ctx.translate(cx0 + Math.sin(t * 0.35 + cy0) * 14, cy0);
          ctx.rotate(rot);
          ctx.beginPath(); ctx.ellipse(0, 0, rx, ry, 0, 0, Math.PI * 2); ctx.fill();
          ctx.restore();
        });
        ctx.restore();
      }

      // 可选居中标题排印（柔和暗光底衬确保与金色树干交叠处 100% 清晰锐利）
      if (cfg.title) {
        const tA = C.easeOut(C.clamp((p - 0.10) / 0.24, 0, 1));
        const ty = mapY(cfg.title_y !== undefined ? cfg.title_y : 725);
        ctx.save();
        ctx.globalAlpha = tA;
        const backShade = ctx.createRadialGradient(rootX, ty + 46, 20, rootX, ty + 46, 460);
        backShade.addColorStop(0, 'rgba(12, 15, 30, 0.72)');
        backShade.addColorStop(0.55, 'rgba(12, 15, 30, 0.34)');
        backShade.addColorStop(1, 'rgba(12, 15, 30, 0)');
        ctx.fillStyle = backShade;
        ctx.beginPath();
        ctx.ellipse(rootX, ty + 46, 460, 155, 0, 0, Math.PI * 2);
        ctx.fill();

        ctx.textAlign = 'center';
        ctx.textBaseline = 'middle';
        ctx.fillStyle = 'rgba(8, 10, 20, 0.85)';
        ctx.font = `900 ${Math.round(80 * fScale())}px ${FONT_SERIF}`;
        ctx.fillText(String(cfg.title), rootX + 3, ty + 4);
        ctx.fillStyle = '#FAF4E8';
        ctx.fillText(String(cfg.title), rootX, ty);
        if (cfg.title_en) {
          ctx.font = `600 ${Math.round(24 * fScale())}px "Georgia", serif`;
          ctx.fillStyle = 'rgba(8, 10, 20, 0.82)';
          ctx.fillText(String(cfg.title_en), rootX + 2, ty + 64);
          ctx.fillStyle = '#EAB854';
          ctx.fillText(String(cfg.title_en), rootX, ty + 62);
        }
        if (cfg.sub) {
          ctx.font = `500 ${Math.round(28 * fScale())}px ${FONT_SERIF}`;
          ctx.fillStyle = 'rgba(8, 10, 20, 0.82)';
          ctx.fillText(String(cfg.sub), rootX + 2, ty + 116);
          ctx.fillStyle = 'rgba(240, 234, 222, 0.92)';
          ctx.fillText(String(cfg.sub), rootX, ty + 114);
        }
        ctx.restore();
      }

      // 可选低垂果实标签气泡（如 IMO 金牌 / 竞赛题）
      if (Array.isArray(cfg.fruit_tags)) {
        cfg.fruit_tags.forEach((tag, ti) => {
          const tx = mapX(tag.x || 520);
          const ty = mapY(tag.y || 340);
          const a = C.easeOut(C.clamp((p - 0.18 - ti * 0.14) / 0.16, 0, 1));
          if (a <= 0.01) return;
          ctx.save();
          ctx.globalAlpha = a;
          ctx.font = `700 ${Math.round(28 * fScale())}px ${FONT_SERIF}`;
          const tw = ctx.measureText(String(tag.label || '')).width;
          ctx.fillStyle = '#EFE1C2';
          ctx.strokeStyle = '#7C5A34';
          ctx.lineWidth = 2.2;
          ctx.beginPath();
          ctx.roundRect(tx - tw * 0.5 - 20, ty - 24, tw + 40, 48, 24);
          ctx.fill(); ctx.stroke();
          ctx.fillStyle = '#2B1B12';
          ctx.textAlign = 'center';
          ctx.textBaseline = 'middle';
          ctx.fillText(String(tag.label || ''), tx, ty + 1);
          ctx.restore();
        });
      }
    }
    ctx.restore();
  }

  // -------------------------------------------------------------------
  // 2. 真·羽毛笔手稿逐字书写 (quill_manuscript) — 复刻并超越 00:01-00:03
  // -------------------------------------------------------------------
  function drawFeatheredQuill(ctx, tipX, tipY, t, isWriting) {
    const jitter = isWriting ? Math.sin(t * 28) * 2.5 : 0;
    const tilt = -0.78 + (isWriting ? Math.sin(t * 16) * 0.05 : Math.sin(t * 2.0) * 0.02);
    ctx.save();
    ctx.translate(tipX + jitter, tipY);
    ctx.rotate(tilt);

    // 金属笔尖
    ctx.fillStyle = '#2B1D14';
    ctx.beginPath();
    ctx.moveTo(0, 0); ctx.lineTo(28, -9); ctx.lineTo(36, 0); ctx.lineTo(28, 9);
    ctx.closePath(); ctx.fill();
    ctx.fillStyle = '#E6B25E';
    ctx.fillRect(28, -7, 14, 14);

    // 优雅羽管与蓬松羽毛
    ctx.fillStyle = '#F3E5C8';
    ctx.strokeStyle = '#4A311F';
    ctx.lineWidth = 2.6;
    ctx.beginPath();
    ctx.moveTo(42, -4);
    ctx.bezierCurveTo(108, -62, 232, -88, 336, -54);
    ctx.bezierCurveTo(298, -14, 244, 18, 178, 32);
    ctx.bezierCurveTo(118, 44, 72, 24, 42, 6);
    ctx.closePath();
    ctx.fill();
    ctx.stroke();

    // 羽毛缺口与中轴线
    ctx.strokeStyle = '#6B482C';
    ctx.lineWidth = 3.2;
    ctx.beginPath();
    ctx.moveTo(36, 0);
    ctx.quadraticCurveTo(180, -34, 324, -52);
    ctx.stroke();
    ctx.restore();
  }

  function renderQuillManuscript(ctx, cfg, t, p, getAssetImgFn) {
    if (!cfg || cfg === false) return;
    const W = C.W, H = C.H;
    const cx = mapX(cfg.x !== undefined ? cfg.x : 1020);
    const cy = mapY(cfg.y !== undefined ? cfg.y : 490);
    const cw = isVertical() ? W * 0.86 : (cfg.w || 1040);
    const ch = isVertical() ? 660 : (cfg.h || 640);
    const tilt = ((cfg.tilt_deg !== undefined ? cfg.tilt_deg : -5.5) * Math.PI) / 180;

    // 1) 左侧跳动烛台与暖光晕
    if (cfg.candle !== false) {
      const canX = isVertical() ? 140 : 210;
      const canY = isVertical() ? 420 : 380;
      const flk = 0.92 + 0.08 * Math.sin(t * 14) + 0.05 * Math.cos(t * 23);
      const glow = ctx.createRadialGradient(canX, canY - 82, 12, canX, canY - 82, 340 * flk);
      glow.addColorStop(0, 'rgba(255, 228, 150, 0.72)');
      glow.addColorStop(0.35, 'rgba(242, 162, 68, 0.25)');
      glow.addColorStop(1, 'rgba(242, 162, 68, 0)');
      ctx.fillStyle = glow;
      ctx.beginPath(); ctx.arc(canX, canY - 82, 340 * flk, 0, Math.PI * 2); ctx.fill();

      // 蜡烛身 + 铜托盘
      ctx.fillStyle = '#F2E5C8';
      ctx.strokeStyle = '#3B2518';
      ctx.lineWidth = 3;
      ctx.beginPath(); ctx.roundRect(canX - 36, canY - 40, 72, 165, 10); ctx.fill(); ctx.stroke();
      ctx.fillStyle = '#8F6034';
      ctx.beginPath(); ctx.ellipse(canX, canY + 128, 86, 24, 0, 0, Math.PI * 2); ctx.fill(); ctx.stroke();
      // 跳动烛火
      ctx.fillStyle = '#FFB648';
      ctx.beginPath();
      ctx.moveTo(canX, canY - 120 * flk);
      ctx.quadraticCurveTo(canX + 26, canY - 72, canX, canY - 46);
      ctx.quadraticCurveTo(canX - 26, canY - 72, canX, canY - 120 * flk);
      ctx.fill();
      ctx.fillStyle = '#FFF7D6';
      ctx.beginPath(); ctx.ellipse(canX, canY - 68, 9, 20 * flk, 0, 0, Math.PI * 2); ctx.fill();
    }

    // 2) 倾斜泛黄古羊皮纸手稿
    ctx.save();
    ctx.translate(cx, cy);
    ctx.rotate(tilt);

    // 纸页阴影
    ctx.fillStyle = 'rgba(18, 10, 6, 0.55)';
    ctx.beginPath(); ctx.roundRect(-cw * 0.5 + 18, -ch * 0.5 + 22, cw, ch, 12); ctx.fill();

    // 羊皮纸底色
    const pg = ctx.createLinearGradient(-cw * 0.5, -ch * 0.5, cw * 0.5, ch * 0.5);
    pg.addColorStop(0, '#F5E3BD');
    pg.addColorStop(0.55, '#E9D09D');
    pg.addColorStop(1, '#D8B67D');
    ctx.fillStyle = pg;
    ctx.strokeStyle = '#52341D';
    ctx.lineWidth = 4;
    ctx.beginPath(); ctx.roundRect(-cw * 0.5, -ch * 0.5, cw, ch, 10); ctx.fill(); ctx.stroke();

    // 手稿装饰横纹（上方与下方淡墨笔迹感）
    ctx.strokeStyle = 'rgba(92, 62, 34, 0.28)';
    ctx.lineWidth = 3;
    ctx.lineCap = 'round';
    [-ch * 0.34, -ch * 0.25, ch * 0.27, ch * 0.35].forEach((ly, li) => {
      ctx.beginPath();
      for (let x = -cw * 0.36; x <= cw * 0.36; x += 26) {
        const y = ly + Math.sin(x * 0.04 + li * 2.1) * 4.5;
        if (x === -cw * 0.36) ctx.moveTo(x, y); else ctx.lineTo(x, y);
      }
      ctx.stroke();
    });

    // 3) 逐字墨水公式书写 + 真实羽毛笔追踪！
    const lines = Array.isArray(cfg.lines) ? cfg.lines.map(String) : ['ζ(s) = Σ 1/nˢ', '= Πₚ (1 − p⁻ˢ)⁻¹'];
    const startP = cfg.start_p !== undefined ? Number(cfg.start_p) : 0.05;
    const endP = cfg.end_p !== undefined ? Number(cfg.end_p) : 0.78;
    const u = endP > startP ? C.clamp((p - startP) / (endP - startP), 0, 1) : 1;
    const fontSize = Math.round((cfg.font_size || 64) * fScale());
    const lineGap = Math.round(fontSize * 1.56);
    ctx.font = `italic 700 ${fontSize}px ${FONT_MATH}`;
    ctx.textAlign = 'left';
    ctx.textBaseline = 'middle';
    ctx.fillStyle = '#2B1B10';

    const totalChars = Math.max(1, lines.reduce((a, s) => a + s.length, 0));
    let rem = Math.round(totalChars * C.easeInOut(u));
    const totalH = (lines.length - 1) * lineGap;
    let tipX = 0, tipY = 0, writingNow = false;

    lines.forEach((ln, li) => {
      const ly = -totalH * 0.5 + li * lineGap;
      const fullW = ctx.measureText(ln).width;
      const sx = -fullW * 0.5;
      if (rem <= 0) return;
      const take = Math.min(ln.length, rem);
      const part = ln.slice(0, take);
      rem -= take;
      ctx.fillText(part, sx, ly);
      const pw = ctx.measureText(part).width;
      tipX = sx + pw;
      tipY = ly + fontSize * 0.12;
      if (take < ln.length || u < 0.98) writingNow = true;
    });

    // 羽毛笔真实跟随笔尖书写（优先使用高清扁平矢量羽毛笔插画 asset，回退内置矢量羽毛笔！）
    const quillImg = (cfg.quill_src && typeof getAssetImgFn === 'function') ? getAssetImgFn(cfg.quill_src) : null;
    if (quillImg) {
      const jitter = writingNow ? Math.sin(t * 28) * 3.0 : 0;
      const sway = writingNow ? Math.sin(t * 15) * 0.045 : Math.sin(t * 2.1) * 0.018;
      const qSize = Math.round((cfg.quill_size || 460) * fScale());
      const aspect = (quillImg.naturalWidth || quillImg.width || 1) / Math.max(1, quillImg.naturalHeight || quillImg.height || 1);
      const qw = qSize * aspect;
      const qh = qSize;
      // 生成的羽毛笔笔尖位于左下 (0.16, 0.88)，精准对齐当前正在书写的墨迹笔尖 (tipX, tipY)！
      const anchorX = cfg.quill_nib_x !== undefined ? Number(cfg.quill_nib_x) : 0.165;
      const anchorY = cfg.quill_nib_y !== undefined ? Number(cfg.quill_nib_y) : 0.875;
      ctx.save();
      ctx.translate(tipX + jitter, tipY);
      ctx.rotate(sway);
      ctx.drawImage(quillImg, -qw * anchorX, -qh * anchorY, qw, qh);
      ctx.restore();
    } else {
      drawFeatheredQuill(ctx, tipX, tipY, t, writingNow);
    }
    ctx.restore();

    // 下方年代水印（如 1859 · Göttingen）
    if (cfg.year_label) {
      ctx.save();
      ctx.textAlign = 'center';
      const shade = ctx.createLinearGradient(0, H*.56, 0, H);
      shade.addColorStop(0, '#1a0e0a00');
      shade.addColorStop(.72, '#1a0e0ae6');
      shade.addColorStop(1, '#150d09');
      ctx.fillStyle = shade;
      ctx.fillRect(-140, H*.56, W+280, H*.6);
      ctx.font = `900 ${Math.round(114 * fScale())}px ${FONT_SERIF}`;
      ctx.fillStyle = 'rgba(255, 231, 187, 0.93)';
      ctx.fillText(String(cfg.year_label), W * 0.5, isVertical() ? H * 0.78 : H * 0.86);
      if (cfg.sub_label) {
        ctx.font = `italic 600 ${Math.round(30 * fScale())}px ${FONT_SERIF}`;
        ctx.fillStyle = 'rgba(255, 231, 187, 0.82)';
        ctx.fillText(String(cfg.sub_label), W * 0.5, isVertical() ? H * 0.82 : H * 0.92);
      }
      ctx.restore();
    }
  }

  // -------------------------------------------------------------------
  // 3. 黎曼零点发光波形可视化 (wave_zeros) — 复刻 00:13
  // -------------------------------------------------------------------
  function renderWaveZeros(ctx, cfg, t, p) {
    if (!cfg || cfg === false) return;
    const W = C.W, H = C.H;
    const cy = mapY(cfg.y !== undefined ? cfg.y : 340);
    const x0 = isVertical() ? 70 : 120;
    const x1 = W - x0;
    const spanW = x1 - x0;
    const drawU = C.easeOut(C.clamp(p / 0.58, 0, 1));
    const curX1 = x0 + spanW * drawU;
    const amp = (cfg.amp || 110) * (isVertical() ? 0.72 : 1.0);
    const color = cfg.color || '#F5C95F';

    ctx.save();
    // 临界线虚线基准轴
    ctx.strokeStyle = 'rgba(255, 240, 200, 0.25)';
    ctx.lineWidth = 2;
    ctx.setLineDash([8, 8]);
    ctx.beginPath(); ctx.moveTo(x0, cy); ctx.lineTo(x1, cy); ctx.stroke();
    ctx.setLineDash([]);

    // 柔和外层发光波线 + 核心亮金波线
    const waveY = (u) => {
      const ph = u * Math.PI * 10;
      const env = 0.65 + 0.35 * Math.sin(u * Math.PI * 2.5 + t * 0.8);
      return cy - Math.sin(ph) * amp * env;
    };

    const steps = 220;
    [
      [14, C.rgbaFromHex(color, 0.18)],
      [6, C.rgbaFromHex(color, 0.48)],
      [3, '#FFF4C8'],
    ].forEach(([lw, col]) => {
      ctx.strokeStyle = col;
      ctx.lineWidth = lw;
      ctx.lineCap = 'round';
      ctx.beginPath();
      for (let i = 0; i <= steps; i++) {
        const u = (i / steps) * drawU;
        const px = x0 + u * spanW;
        const py = waveY(u);
        if (i === 0) ctx.moveTo(px, py); else ctx.lineTo(px, py);
      }
      ctx.stroke();
    });

    // 零点交点逐个点亮发光明珠
    for (let k = 1; k <= 9; k++) {
      const zu = k / 10;
      if (zu > drawU) break;
      const zx = x0 + zu * spanW;
      const pop = C.easeOut(C.clamp((drawU - zu) / 0.08, 0, 1));
      const pulse = 1 + 0.16 * Math.sin(t * 4.2 + k);
      const rg = ctx.createRadialGradient(zx, cy, 2, zx, cy, 26 * pop * pulse);
      rg.addColorStop(0, '#FFFFFF');
      rg.addColorStop(0.35, C.rgbaFromHex(color, 0.78));
      rg.addColorStop(1, C.rgbaFromHex(color, 0));
      ctx.fillStyle = rg;
      ctx.beginPath(); ctx.arc(zx, cy, 26 * pop * pulse, 0, Math.PI * 2); ctx.fill();
      ctx.fillStyle = '#FFFFFF';
      ctx.beginPath(); ctx.arc(zx, cy, 5.5 * pop, 0, Math.PI * 2); ctx.fill();
    }

    // 底部大数爆发（支持 `10^13` 自动渲染真实上标，规避中文字体缺少 Unicode 上标字形问题！）
    if (cfg.stat_text) {
      const statA = C.easeOut(C.clamp((p - 0.14) / 0.22, 0, 1));
      ctx.globalAlpha = statA;
      ctx.textBaseline = 'middle';
      const rawStat = String(cfg.stat_text).replace(/¹/g, '^1').replace(/³/g, '3');
      const mainSize = Math.round(132 * fScale());
      const supSize = Math.round(66 * fScale());
      const statY = cy + (isVertical() ? 220 : 230);
      ctx.fillStyle = '#FFF6DF';

      if (rawStat.includes('^')) {
        const [baseStr, expStr] = rawStat.split('^', 2);
        ctx.font = `900 ${mainSize}px ${FONT_SERIF}`;
        const bw = ctx.measureText(baseStr).width;
        ctx.font = `800 ${supSize}px ${FONT_SERIF}`;
        const ew = ctx.measureText(expStr).width;
        const totalW = bw + ew + 4;
        ctx.textAlign = 'left';
        ctx.font = `900 ${mainSize}px ${FONT_SERIF}`;
        ctx.fillText(baseStr, W * 0.5 - totalW * 0.5, statY);
        ctx.font = `800 ${supSize}px ${FONT_SERIF}`;
        ctx.fillStyle = color;
        ctx.fillText(expStr, W * 0.5 - totalW * 0.5 + bw + 4, statY - mainSize * 0.34);
      } else {
        ctx.textAlign = 'center';
        ctx.font = `900 ${mainSize}px ${FONT_SERIF}`;
        ctx.fillText(rawStat, W * 0.5, statY);
      }
      if (cfg.stat_sub) {
        ctx.textAlign = 'center';
        ctx.font = `600 ${Math.round(42 * fScale())}px ${FONT_SERIF}`;
        ctx.fillStyle = 'rgba(244, 224, 184, 0.84)';
        ctx.fillText(String(cfg.stat_sub), W * 0.5, cy + (isVertical() ? 315 : 326));
      }
    }
    ctx.restore();
  }

  // -------------------------------------------------------------------
  // 4. 历史人物群像快切 (portrait_parade) — 复刻 00:16-00:22（支持定制扁平插画资产 + 鼓点脉冲）
  // -------------------------------------------------------------------
  function renderPortraitParade(ctx, cfg, t, p, getAssetImgFn) {
    if (!cfg || !Array.isArray(cfg.items) || !cfg.items.length) return;
    const A = global.CineActorEngine;
    const W = C.W, H = C.H;
    const items = cfg.items;
    const total = items.length;
    const cuts = cfg.cut_fractions;
    const timed = Array.isArray(cuts) && cuts.length === total + 1;
    const rawIdx = timed ? C.clamp(cuts.filter(c => c <= p).length - 1, 0, total - 1)
                         : Math.min(total - 1, Math.floor(p * total));
    const localP = timed ? C.clamp((p - cuts[rawIdx]) / Math.max(.001, cuts[rawIdx+1] - cuts[rawIdx]), 0, 1)
                         : C.clamp(p * total - rawIdx, 0, 1);
    const it = items[rawIdx];
    const variantKey = typeof it === 'string' ? it : (it.variant || 'riemann');
    const baseSpec = (A && A.SCHOLAR_VARIANTS && A.SCHOLAR_VARIANTS[variantKey]) || {};
    const v = Object.assign({}, baseSpec, typeof it === 'object' ? it : {});

    const enterU = C.easeOut(C.clamp(localP / 0.22, 0, 1));
    const beatScale = 1.0 + 0.034 * localP + global.CinePrint.pulse(t) * 0.018;
    const sideRight = v.side ? (v.side === 'right') : (rawIdx % 2 === 1);

    ctx.save();
    // 1) 人物专属复古斜切双色带背景（复刻 00:16-00:22 每位数学家不同莫兰迪配色）
    ctx.fillStyle = v.bg || '#1C2B42';
    ctx.fillRect(0, 0, W, H);
    ctx.fillStyle = v.band_color || C.rgbaFromHex(v.coat || '#B57446', 0.45);
    ctx.beginPath();
    ctx.moveTo(0, H * 0.42);
    ctx.lineTo(W, H * 0.62);
    ctx.lineTo(W, H);
    ctx.lineTo(0, H);
    ctx.closePath();
    ctx.fill();

    ctx.save();
    if (sideRight) { ctx.translate(W,0); ctx.scale(-1,1); }
    ctx.fillStyle = v.band_color || '#264259';
    ctx.beginPath(); ctx.moveTo(0,0); ctx.lineTo(W*.74,H*.59);
    ctx.lineTo(0,H*.73); ctx.closePath(); ctx.fill();
    ctx.fillStyle = '#ffdf9166';
    ctx.beginPath(); ctx.moveTo(0,H*.21); ctx.lineTo(W*.74,H*.59);
    ctx.lineTo(0,H*.49); ctx.closePath(); ctx.fill();
    ctx.restore();

    // 2) 背景金色数学之树（自动错位到人物另一侧，形成经典电影构图！）
    const treeX = isVertical() ? W * (sideRight ? .25 : .75) : (sideRight ? W * 0.26 : W * 0.74);
    const treeY = isVertical() ? H * 0.373 : H * 0.608;
    ctx.save(); ctx.translate(treeX, treeY); ctx.scale(isVertical() ? 1.12 : 1.35, 1);
    drawGoldenTreeStructure(ctx, 0, 0, isVertical() ? 182 : 202, isVertical() ? 36 : 45, 1.0, t, '#F2C15A', '#FFE394', 185907);
    ctx.restore();
    // 树下金光大道
    ctx.fillStyle = 'rgba(242, 193, 90, 0.88)';
    ctx.beginPath();
    ctx.moveTo(treeX - 13, treeY - 4);
    ctx.lineTo(treeX + 13, treeY - 4);
    const roadCenter = isVertical() ? W * .5 : treeX;
    ctx.lineTo(roadCenter + 710, H);
    ctx.lineTo(roadCenter - 710, H);
    ctx.closePath();
    ctx.fill();

    // 3) 历史人物无眼三色扁平肖像（优先渲染高质量定制扁平插画资产，无资产时无缝回退矢量学者！）
    const slideX = (1 - enterU) * (sideRight ? 55 : -55);
    const portraitImg = (v.src && typeof getAssetImgFn === 'function') ? getAssetImgFn(v.src) : null;
    if (portraitImg) {
      const targetH = Math.round((isVertical() ? (v.vertical_height || 1120) : (v.height || 860)) * beatScale);
      const asp = (portraitImg.naturalWidth || portraitImg.width || 1) / Math.max(1, portraitImg.naturalHeight || portraitImg.height || 1);
      const targetW = Math.round(targetH * asp);
      const px = isVertical() ? W * (v.vertical_x ?? (sideRight ? .605 : .395)) + slideX * 0.5 : (sideRight ? W * 0.70 : W * 0.30) + slideX;
      const py = isVertical() ? H * 1.005 : H * 1.04;
      ctx.save();
      ctx.globalAlpha = 1;
      ctx.drawImage(portraitImg, px - targetW * 0.5, py - targetH, targetW, targetH);
      ctx.restore();
    } else if (A) {
      const px = isVertical() ? W * 0.5 + slideX * 0.5 : (sideRight ? W * 0.68 : W * 0.34) + slideX;
      const py = isVertical() ? H * 0.66 : H * 0.62;
      ctx.save();
      ctx.globalAlpha = C.clamp(enterU * 1.2, 0, 1);
      ctx.translate(px, py);
      ctx.scale(beatScale, beatScale);
      A.drawScholarHeadAndShoulders(ctx, v, t, isVertical() ? 2.15 : 2.35, true);
      ctx.restore();
    }

    // 4) 底部极简信息栏（无旁白 OP 模式贴底优雅排版；有旁白模式自动避让字幕区）
    const compactBottom = cfg.bottom_bar === 'flush';
    const barY = isVertical() ? H - 370 : (compactBottom ? H - 160 : H - 266);
    const gradBar = ctx.createLinearGradient(0, barY - 170, 0, H);
    gradBar.addColorStop(0, 'rgba(8, 10, 18, 0)');
    gradBar.addColorStop(0.35, 'rgba(8, 10, 18, 0.70)');
    gradBar.addColorStop(1, isVertical() ? '#070911' : 'rgba(6, 8, 14, 0.88)');
    ctx.fillStyle = gradBar;
    ctx.fillRect(0, barY - 170, W, H - (barY - 170));

    ctx.textBaseline = 'middle';
    ctx.font = `700 ${Math.round(52 * fScale())}px ${FONT_SERIF}`;
    ctx.fillStyle = '#F5C95F';
    ctx.textAlign = 'left';
    ctx.fillText(String(v.year || ''), isVertical() ? 56 : 110, barY - 22);

    ctx.textAlign = 'right';
    ctx.fillStyle = '#F7EFE0';
    ctx.fillText(String(v.name || ''), W - (isVertical() ? 56 : 110), barY - 22);

    ctx.textAlign = 'center';
    ctx.font = `600 ${Math.round(42 * fScale())}px ${FONT_MATH}`;
    ctx.fillStyle = '#F5E7CE';
    ctx.fillText(String(v.formula || ''), W * 0.5, barY + 48);

    // 进度圆点指示器
    const dotY = barY + 100;
    const dotGap = 24;
    const startX = W * 0.5 - ((total - 1) * dotGap) * 0.5;
    for (let i = 0; i < total; i++) {
      ctx.fillStyle = i === rawIdx ? '#F5C95F' : (i < rawIdx ? 'rgba(245,201,95,0.5)' : 'rgba(255,255,255,0.26)');
      ctx.beginPath();
      ctx.arc(startX + i * dotGap, dotY, i === rawIdx ? 6.5 : 4.2, 0, Math.PI * 2);
      ctx.fill();
    }

    ctx.restore();
  }

  global.CineStoryPrimitives = {
    renderFractalTree,
    renderQuillManuscript,
    renderWaveZeros,
    renderPortraitParade,
  };
})(window);
