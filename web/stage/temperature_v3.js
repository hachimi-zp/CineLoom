// CineLoom V3 Director's Cut: Temperature Sampling 3D Editorial Stage.
// Deterministic, seekable (supports out-of-order multi-worker + 180° shutter subframes),
// 70/20/10 paper studio aesthetic with dynamic cool/warm/alert lighting, 3D extruded bars,
// frosted acrylic AI-girl standees, and editorial glass captions.
window.CineTemperatureV3 = (() => {
  'use strict';
  const C = window.CineCore;
  const TAU = Math.PI * 2;
  const INK = '#161920';
  const INK_SOFT = '#4E5663';
  const PAPER = '#FFFEFA';
  const TEAL = '#0E8168';
  const TEAL_LIGHT = '#DDF4EC';
  const CORAL = '#D94B38';
  const CORAL_LIGHT = '#FDE7E2';
  const VIOLET = '#6B52B8';
  const VIOLET_LIGHT = '#ECE6FA';
  const CYAN = '#0D7899';
  const GOLD = '#D9822B';

  const TOKENS = [
    { ch: '猫', code: 'CAT · 01', color: TEAL, side: '#0A5E4B', top: '#24A88B', tint: TEAL_LIGHT },
    { ch: '狗', code: 'DOG · 02', color: CORAL, side: '#A63324', top: '#EF6D5A', tint: CORAL_LIGHT },
    { ch: '鸟', code: 'BIRD · 03', color: VIOLET, side: '#4E3891', top: '#8B72D6', tint: VIOLET_LIGHT },
  ];

  const CHAPTERS = {
    fork: [1, '同一句提示词，两种结局'],
    window: [2, '预测下一个词元'],
    guess: [2, '预测下一个词元'],
    odds: [3, '概率分布与随机抽样'],
    machine: [3, '概率分布与随机抽样'],
    dial: [4, '温度如何重塑分布'],
    cool: [4, '低温 · 收敛与集中'],
    hot: [4, '高温 · 发散与惊喜'],
    append: [5, '自回归与故事分岔'],
    stories: [5, '自回归与故事分岔'],
    mistake: [6, '稳定性 ≠ 准确性'],
    end: [6, '稳定性 ≠ 准确性'],
  };

  const ease = (u, spec = '100/100') => C.applyEase(C.clamp(u, 0, 1), spec);
  const lerp = (a, b, u) => a + (b - a) * u;

  function softmaxFromBase(base, T) {
    const inv = 1 / Math.max(0.05, T);
    const w = base.map((p) => Math.pow(p, inv));
    const s = w.reduce((acc, v) => acc + v, 0);
    return w.map((v) => v / s);
  }

  // Shared 3D camera handoffs across adjacent seamless cuts (odds->machine->dial->cool->hot).
  const SEAMS = [
    { out: 'odds', into: 'machine', before: 0.45, after: 0.95 },
    { out: 'machine', into: 'dial', before: 0.38, after: 0.88 },
  ];

  function seamLeg(layout, a, dur) {
    for (const s of SEAMS) {
      const off = layout === s.out ? a - dur : layout === s.into ? a : Infinity;
      if (off >= -s.before && off <= s.after) {
        return { into: s.into, phase: (off + s.before) / (s.before + s.after) };
      }
    }
    return null;
  }

  // True 3D perspective camera (world coords: x right, z depth into desk, h vertical height up).
  function makeCamera(cfg) {
    const { cx = 0, cz = 0, tilt = 0.22, yaw = 0.04, scale = 1.0, dy = 0, fov = 3200 } = cfg;
    const ct = Math.cos(tilt), st = Math.sin(tilt);
    const cy = Math.cos(yaw), sy = Math.sin(yaw);
    return {
      ...cfg,
      project(x, z, h = 0) {
        const dx = x - cx, dz = z - cz;
        const rx = dx * cy - dz * sy;
        const rz = dz * cy + dx * sy;
        const denom = Math.max(850, fov - rz * st - h * ct);
        const k = (scale * fov) / denom;
        return [k * rx, k * (rz * ct - h * st) + dy, k];
      },
    };
  }

  function labCamera(layout, a, dur, V) {
    const leg = seamLeg(layout, a, dur);
    const ch = leg ? ease(leg.phase, '80/80') : 0;
    let cx = 0, cz = 0, tilt = V ? 0.16 : 0.20, yaw = V ? -0.02 : 0.045, scale = V ? 0.96 : 1.06, dy = 0;

    // Shared exact seam evaluator so both sides of a seamless cut match to machine precision.
    if (leg?.into === 'machine') {
      const orb = Math.sin(ch * Math.PI);
      cx = lerp(0, V ? 0 : -110, ch);
      cz = lerp(0, V ? -120 : 0, ch);
      tilt = lerp(V ? 0.14 : 0.18, V ? 0.20 : 0.25, ch) + orb * 0.20;
      yaw = lerp(V ? -0.02 : 0.03, V ? -0.03 : 0.05, ch) + orb * (V ? -0.04 : 0.10);
      scale = lerp(V ? 0.96 : 1.06, V ? 0.92 : 0.96, ch) - orb * 0.08;
      return makeCamera({ cx, cz, tilt, yaw, scale, dy });
    }
    if (leg?.into === 'dial') {
      const orb = Math.sin(ch * Math.PI);
      cx = lerp(V ? 0 : -110, V ? 0 : -90, ch);
      cz = lerp(V ? -120 : 0, V ? -115 : 0, ch);
      tilt = lerp(V ? 0.20 : 0.25, V ? 0.17 : 0.21, ch) + orb * 0.18;
      yaw = lerp(V ? -0.03 : 0.05, V ? 0.015 : -0.03, ch) - orb * 0.09;
      scale = lerp(V ? 0.92 : 0.96, V ? 0.94 : 0.98, ch) - orb * 0.07;
      return makeCamera({ cx, cz, tilt, yaw, scale, dy });
    }

    if (layout === 'odds') {
      cx = 0; cz = 0; tilt = V ? 0.14 : 0.18; yaw = V ? -0.02 : 0.03; scale = V ? 0.96 : 1.06;
    } else if (layout === 'machine') {
      cx = V ? 0 : -110; cz = V ? -120 : 0; tilt = V ? 0.20 : 0.25; yaw = V ? -0.03 : 0.05; scale = V ? 0.92 : 0.96;
    } else if (layout === 'dial') {
      const breathe = ease(Math.max(0, a - 0.88) / Math.max(0.1, dur - 0.88), '33/100');
      cx = V ? 0 : -90; cz = V ? -115 : 0;
      tilt = (V ? 0.17 : 0.21) + 0.02 * breathe;
      yaw = V ? 0.015 : -0.03;
      scale = (V ? 0.94 : 0.98) + 0.02 * breathe;
    } else if (layout === 'cool') {
      // Dramatic 100/100 push-in & tilt shift as temperature drops to 0.50 (keeps Dial + Deck + Claude cleanly framed!)
      const push = ease((a - 0.15) / 1.15, '100/100');
      const settle = ease((a - 2.1) / 1.4, '33/100');
      cx = lerp(V ? 0 : -90, V ? 0 : -15, push);
      cz = lerp(V ? -115 : 0, V ? -110 : -18, push);
      tilt = lerp(V ? 0.19 : 0.23, V ? 0.23 : 0.28, push) + 0.015 * settle;
      yaw = lerp(V ? 0.015 : -0.03, V ? -0.03 : -0.065, push);
      scale = lerp(V ? 0.96 : 1.00, V ? 0.98 : 0.95, push) + 0.015 * settle;
    } else if (layout === 'hot') {
      // Opposite 100/100 yaw swing & breathing space as temperature surges to 2.00!
      const swing = ease((a - 0.10) / 1.10, '100/100');
      const focusBird = ease((a - 1.65) / 1.0, '80/80');
      cx = lerp(V ? 0 : -15, V ? 0 : -20, swing);
      cz = lerp(V ? -110 : -18, V ? -115 : 10, swing);
      tilt = lerp(V ? 0.245 : 0.295, V ? 0.16 : 0.20, swing);
      yaw = lerp(V ? -0.03 : -0.065, V ? 0.035 : 0.065, swing);
      scale = lerp(V ? 0.995 : 0.965, V ? 0.97 : 0.94, swing) + 0.015 * focusBird;
    }
    return makeCamera({ cx, cz, tilt, yaw, scale, dy });
  }

  function probe(S, a, dur = Infinity) {
    const layout = S.layout, b = S.beat;
    const leg = seamLeg(layout, a, dur);
    if (leg) return ['80/80', leg.phase];
    const wins = {
      fork: [[0, 0.85, '100/100'], [0.95, 0.52, '0/100'], [b - 0.15, 0.56, '100/100']],
      window: [[0, 0.72, '0/100'], [b, 1.45, '33/100']],
      guess: [[0, 0.60, '0/100'], [b, 0.62, '100/100']],
      odds: [[0, 0.90, '0/100'], [b - 0.1, 0.55, '0/100'], [b + 0.9, 0.55, '0/100'], [b + 1.85, 0.55, '0/100']],
      machine: [[0.55, 1.35, '0/100'], [b - 0.15, 1.25, '100/33'], [b + 1.1, 0.65, '0/100']],
      dial: [[0.9, 0.75, '0/100'], [b - 0.1, 0.85, '80/80']],
      cool: [[0.15, 1.15, '100/100'], [b - 0.1, 0.85, '0/100']],
      hot: [[0.10, 1.10, '100/100'], [b - 0.1, 0.85, '0/100']],
      append: [[0, 0.85, '0/100'], [b - 0.25, 1.15, '100/100']],
      stories: [[0, 0.85, '0/100'], [b - 0.15, 0.90, '100/100']],
      mistake: [[0, 0.85, '0/100'], [b - 0.1, 0.95, '100/100']],
      end: [[0, 0.85, '100/100']],
    };
    for (const [s, len, curve] of wins[layout] || []) {
      if (a >= s && a < s + len) return [curve, (a - s) / len];
    }
    return [null, 1];
  }

  function moving(S, a, dur = Infinity) {
    return probe(S, a, dur)[0] !== null;
  }

  // Offscreen blur buffer for true DOF focus on the ejected sampler sphere.
  let dofCanvas = null;

  function render(ctx, comp, t, p, image) {
    const S = comp.temperature_v3_stage;
    const shot = S.layout;
    const b = S.beat;
    const dur = comp.sceneSeconds || 4.0;
    const a = p * dur;
    const W = ctx.canvas.width, H = ctx.canvas.height, V = H > W;
    const E = (start, span = 0.52, spec = '0/100') => ease((a - start) / Math.max(0.01, span), spec);

    // Compute dynamic temperature mood blend: coolAmt (0..1), hotAmt (0..1), alertAmt (0..1)
    let coolAmt = 0, hotAmt = 0, alertAmt = 0;
    if (shot === 'cool') {
      coolAmt = E(0.2, 1.25, '80/80');
    } else if (shot === 'hot') {
      const sw = E(0.12, 1.15, '80/80');
      coolAmt = 1 - sw;
      hotAmt = sw;
    } else if (shot === 'mistake') {
      alertAmt = E(b - 0.1, 0.9, '100/100');
    } else if (shot === 'end') {
      alertAmt = 1;
    }

    // 1. Studio atmospheric background (temperature-graded 70% calm paper canvas)
    const mixHex = (c1, c2, u) => C.mixRGB(c1, c2, C.clamp(u, 0, 1));
    let bgCenter = '#FAF8F2', bgEdge = '#E6E2D6';
    if (coolAmt > 0.001) {
      bgCenter = mixHex(bgCenter, '#F1F7FB', coolAmt);
      bgEdge = mixHex(bgEdge, '#D5E5F0', coolAmt);
    }
    if (hotAmt > 0.001) {
      bgCenter = mixHex(bgCenter, '#FDF6EE', hotAmt);
      bgEdge = mixHex(bgEdge, '#EEDAC8', hotAmt);
    }
    if (alertAmt > 0.001) {
      bgCenter = mixHex(bgCenter, '#FBF4F2', alertAmt * 0.85);
      bgEdge = mixHex(bgEdge, '#EBD5D0', alertAmt * 0.85);
    }

    const bgGrad = ctx.createRadialGradient(W * 0.5, H * 0.42, W * 0.04, W * 0.5, H * 0.46, Math.max(W, H) * 0.72);
    bgGrad.addColorStop(0, bgCenter);
    bgGrad.addColorStop(1, bgEdge);
    ctx.fillStyle = bgGrad;
    ctx.fillRect(0, 0, W, H);

    // Subtle colored ambient edge glow for cool / hot / alert scenes
    if (coolAmt > 0.02 || hotAmt > 0.02 || alertAmt > 0.02) {
      const auraCol = alertAmt > 0.02 ? '217,75,56' : hotAmt > coolAmt ? '224,116,64' : '14,132,168';
      const auraAlpha = Math.max(coolAmt * 0.10, hotAmt * 0.11, alertAmt * 0.13);
      const aura = ctx.createRadialGradient(W * 0.5, H * 0.46, Math.min(W, H) * 0.25, W * 0.5, H * 0.46, Math.max(W, H) * 0.72);
      aura.addColorStop(0, `rgba(${auraCol}, 0)`);
      aura.addColorStop(1, `rgba(${auraCol}, ${auraAlpha.toFixed(3)})`);
      ctx.fillStyle = aura;
      ctx.fillRect(0, 0, W, H);
    }

    // Helpers
    const font = (size, weight = 700, mono = false) =>
      `${weight} ${size}px ${mono ? 'Menlo,Consolas,' : '"SF Pro Display","PingFang SC","Helvetica Neue","Microsoft YaHei",'}sans-serif`;

    function drawTxt(s, x, y, size, color = INK, align = 'center', maxW = 1500, weight = 700, mono = false) {
      ctx.font = font(size, weight, mono);
      ctx.fillStyle = color;
      ctx.textAlign = align;
      ctx.textBaseline = 'middle';
      ctx.fillText(s, x, y, maxW);
    }

    function rr(x, y, w, h, r = 16, fill = PAPER, stroke = null, lw = 2) {
      ctx.beginPath();
      ctx.roundRect(x, y, w, h, r);
      if (fill) { ctx.fillStyle = fill; ctx.fill(); }
      if (stroke) { ctx.strokeStyle = stroke; ctx.lineWidth = lw; ctx.stroke(); }
    }

    // Architectural 3D Paper Card with extruded thickness & grounded soft shadow
    function card3D(x, y, w, h, opts = {}) {
      const { r = 20, fill = PAPER, border = '#16192026', accent = null, depth = 7, shadow = true } = opts;
      if (shadow) {
        ctx.save();
        ctx.shadowColor = 'rgba(18, 22, 28, 0.10)';
        ctx.shadowBlur = 28;
        ctx.shadowOffsetX = 0;
        ctx.shadowOffsetY = 14;
        rr(x, y + depth, w, h, r, '#D7D2C5', null);
        ctx.restore();
      }
      // Extruded bevel base
      rr(x, y + depth, w, h, r, '#DDD8CC', '#16192020', 1.5);
      // Top pristine face
      rr(x, y, w, h, r, fill, border, 2);
      if (accent) {
        ctx.save();
        ctx.beginPath();
        ctx.roundRect(x, y, w, h, r);
        ctx.clip();
        ctx.fillStyle = accent;
        ctx.fillRect(x, y, w, 6);
        ctx.restore();
      }
    }

    function pill(label, x, y, fill = INK, color = PAPER, size = 20, padX = 18, h = 36) {
      ctx.font = font(size, 800, true);
      const tw = Math.ceil(ctx.measureText(label).width);
      const w = tw + padX * 2;
      rr(x - w / 2, y - h / 2, w, h, h / 2, fill, null);
      drawTxt(label, x, y + 1, size, color, 'center', w - 12, 800, true);
      return w;
    }

    // Refined minimal geometric token crest (ZERO kiddie doodles!)
    function tokenEmblem(idx, x, y, r = 22) {
      const tk = TOKENS[idx];
      ctx.save();
      ctx.translate(x, y);
      rr(-r, -r, r * 2, r * 2, r * 0.48, tk.tint, tk.color + '44', 1.5);
      ctx.strokeStyle = tk.color;
      ctx.fillStyle = tk.color;
      ctx.lineWidth = 2.6;
      ctx.lineCap = 'round';
      ctx.lineJoin = 'round';
      if (idx === 0) {
        // Minimal geometric origami cat ears + diamond nose
        ctx.beginPath();
        ctx.moveTo(-r * 0.48, r * 0.25);
        ctx.lineTo(-r * 0.42, -r * 0.42);
        ctx.lineTo(-r * 0.08, -r * 0.12);
        ctx.lineTo(r * 0.08, -r * 0.12);
        ctx.lineTo(r * 0.42, -r * 0.42);
        ctx.lineTo(r * 0.48, r * 0.25);
        ctx.quadraticCurveTo(0, r * 0.56, -r * 0.48, r * 0.25);
        ctx.stroke();
        ctx.beginPath();
        ctx.arc(0, r * 0.14, 2.5, 0, TAU);
        ctx.fill();
      } else if (idx === 1) {
        // Minimal geometric hound ears + rounded shield
        ctx.beginPath();
        ctx.roundRect(-r * 0.34, -r * 0.34, r * 0.68, r * 0.72, r * 0.22);
        ctx.stroke();
        ctx.beginPath();
        ctx.moveTo(-r * 0.36, -r * 0.16);
        ctx.lineTo(-r * 0.52, r * 0.22);
        ctx.moveTo(r * 0.36, -r * 0.16);
        ctx.lineTo(r * 0.52, r * 0.22);
        ctx.stroke();
        ctx.beginPath();
        ctx.arc(0, r * 0.08, 3.2, 0, TAU);
        ctx.fill();
      } else {
        // Minimal geometric swallow wing arc
        ctx.beginPath();
        ctx.moveTo(-r * 0.48, r * 0.24);
        ctx.quadraticCurveTo(-r * 0.08, -r * 0.48, r * 0.50, -r * 0.24);
        ctx.quadraticCurveTo(r * 0.10, r * 0.05, r * 0.28, r * 0.34);
        ctx.quadraticCurveTo(-r * 0.08, r * 0.18, -r * 0.48, r * 0.24);
        ctx.stroke();
      }
      ctx.restore();
    }

    // 3D Extruded Vertical Bar Column (isometric top + lit side + grounded shadow)
    function bar3DVertical(cx, baseY, bw, bh, tk, pct, highlight = 0, deltaTag = null) {
      const h = Math.max(8, bh);
      const dx = bw * 0.26, dy = bw * 0.16;
      const x = cx - bw / 2, y = baseY - h;

      // Ground ambient occlusion shadow
      ctx.save();
      ctx.fillStyle = 'rgba(20, 24, 32, 0.10)';
      ctx.beginPath();
      ctx.ellipse(cx + dx * 0.4, baseY + 8, bw * 0.72, 11, 0, 0, TAU);
      ctx.fill();

      // Glow aura when highlighted
      if (highlight > 0.05) {
        ctx.shadowColor = tk.color;
        ctx.shadowBlur = 24 * highlight;
      }

      // Front face
      ctx.fillStyle = tk.color;
      ctx.fillRect(x, y, bw, h);
      // Right extruded depth face
      ctx.fillStyle = tk.side;
      ctx.beginPath();
      ctx.moveTo(x + bw, y);
      ctx.lineTo(x + bw + dx, y - dy);
      ctx.lineTo(x + bw + dx, baseY - dy);
      ctx.lineTo(x + bw, baseY);
      ctx.closePath();
      ctx.fill();
      // Top lit cap
      ctx.fillStyle = tk.top;
      ctx.beginPath();
      ctx.moveTo(x, y);
      ctx.lineTo(x + dx, y - dy);
      ctx.lineTo(x + bw + dx, y - dy);
      ctx.lineTo(x + bw, y);
      ctx.closePath();
      ctx.fill();
      // Crisp top highlight edge
      ctx.strokeStyle = 'rgba(255,255,255,0.45)';
      ctx.lineWidth = 1.5;
      ctx.beginPath();
      ctx.moveTo(x, y);
      ctx.lineTo(x + bw, y);
      ctx.lineTo(x + bw + dx, y - dy);
      ctx.stroke();
      ctx.restore();

      // Percentage readout above bar
      drawTxt(pct.toFixed(1) + '%', cx + dx * 0.35, y - dy - 26, 28 + highlight * 5, tk.color, 'center', 180, 800, true);
      if (deltaTag && highlight > 0.15) {
        ctx.save();
        ctx.globalAlpha *= highlight;
        pill(deltaTag, cx + dx * 0.35, y - dy - 66, tk.color, PAPER, 18, 14, 30);
        ctx.restore();
      }
      // Label below base
      drawTxt(tk.ch, cx, baseY + 34, 32, INK, 'center', 120, 800);
      drawTxt(tk.code, cx, baseY + 62, 14, INK_SOFT, 'center', 140, 700, true);
    }

    // 2.5D Frosted Acrylic Character Standee (preserves jp_daily art, adds grounded pedestal & breathing)
    function drawStandee(member, x, baseY, height, accentColor = TEAL, alpha = 1) {
      const im = member && image(member.src);
      if (!im || alpha <= 0.01) return;
      const ratio = (im.naturalWidth || 1024) / Math.max(1, im.naturalHeight || 1536);
      const drawH = height + Math.sin(t * 2.6 + x * 0.01) * 4;
      const drawW = drawH * ratio;
      ctx.save();
      ctx.globalAlpha *= alpha;
      ctx.translate(x, baseY);

      // Soft studio floor shadow
      ctx.fillStyle = 'rgba(18, 22, 30, 0.13)';
      ctx.beginPath();
      ctx.ellipse(0, 8, Math.max(110, drawW * 0.42), 18, 0, 0, TAU);
      ctx.fill();

      // Frosted acrylic standee base (behind feet)
      const pedW = Math.max(190, drawW * 0.56);
      const pedH = 38;
      rr(-pedW / 2, -16, pedW, pedH, 12, '#DFDBD0', '#16192022', 1.5);
      rr(-pedW / 2, -22, pedW, pedH, 12, 'rgba(255,254,250,0.96)', '#16192028', 1.8);

      // Portrait with subtle crisp acrylic edge glow
      ctx.save();
      ctx.shadowColor = 'rgba(255, 255, 255, 0.85)';
      ctx.shadowBlur = 4;
      ctx.drawImage(im, -drawW / 2, -drawH - 6, drawW, drawH);
      ctx.restore();

      // Nameplate pill on pedestal
      ctx.fillStyle = accentColor;
      ctx.beginPath();
      ctx.arc(-pedW / 2 + 22, -3, 5.5, 0, TAU);
      ctx.fill();
      drawTxt(member.title || '', 8, -3, 19, INK, 'center', pedW - 44, 800, true);
      ctx.restore();
    }

    // Perspective 3D Architectural Grid
    function drawGrid3D(cam, alpha = 0.34) {
      ctx.save();
      ctx.globalAlpha *= alpha;
      const gridColor = alertAmt > 0.3 ? '#9A5A54' : coolAmt > 0.3 ? '#4C728A' : hotAmt > 0.3 ? '#9C7352' : '#646B68';
      for (let j = -26; j <= 26; j++) {
        const major = j % 4 === 0;
        ctx.strokeStyle = gridColor + (major ? '55' : '24');
        ctx.lineWidth = major ? 1.3 : 0.8;
        ctx.beginPath();
        const a1 = cam.project(j * 88, -2200), a2 = cam.project(j * 88, 2200);
        ctx.moveTo(a1[0], a1[1]); ctx.lineTo(a2[0], a2[1]);
        const b1 = cam.project(-2200, j * 88), b2 = cam.project(2200, j * 88);
        ctx.moveTo(b1[0], b1[1]); ctx.lineTo(b2[0], b2[1]);
        ctx.stroke();
      }
      ctx.restore();
    }

    // Dieter Rams Precision Rotary Temperature Dial
    function drawDial(cx, cy, radius, T, accentCol, subLabel = 'SOFTMAX  pᵢ ∝ pᵢ^(1/T)') {
      ctx.save();
      ctx.translate(cx, cy);

      // Outer housing + shadow
      ctx.save();
      ctx.shadowColor = 'rgba(18, 22, 28, 0.12)';
      ctx.shadowBlur = 32;
      ctx.shadowOffsetY = 14;
      ctx.beginPath();
      ctx.arc(0, 6, radius, 0, TAU);
      ctx.fillStyle = '#D9D4C8';
      ctx.fill();
      ctx.restore();

      ctx.beginPath();
      ctx.arc(0, 0, radius, 0, TAU);
      ctx.fillStyle = PAPER;
      ctx.fill();
      ctx.strokeStyle = '#16192028';
      ctx.lineWidth = 2.5;
      ctx.stroke();

      // Inner recessed track
      const rArc = radius * 0.78;
      const startA = Math.PI * 0.78, endA = Math.PI * 2.22;
      const frac = C.clamp(T / 2.0, 0, 1);
      const curA = lerp(startA, endA, frac);

      ctx.beginPath();
      ctx.arc(0, 0, rArc, startA, endA);
      ctx.strokeStyle = '#E6E2D8';
      ctx.lineWidth = radius * 0.085;
      ctx.lineCap = 'round';
      ctx.stroke();

      // Active glowing arc
      ctx.beginPath();
      ctx.arc(0, 0, rArc, startA, curA);
      ctx.strokeStyle = accentCol;
      ctx.lineWidth = radius * 0.085;
      ctx.lineCap = 'round';
      ctx.stroke();

      // Precision ticks
      for (let i = 0; i <= 20; i++) {
        const ang = lerp(startA, endA, i / 20);
        const major = i % 5 === 0;
        const r0 = radius * (major ? 0.62 : 0.66);
        const r1 = radius * 0.71;
        ctx.beginPath();
        ctx.moveTo(Math.cos(ang) * r0, Math.sin(ang) * r0);
        ctx.lineTo(Math.cos(ang) * r1, Math.sin(ang) * r1);
        ctx.strokeStyle = major ? INK : '#16192044';
        ctx.lineWidth = major ? 2.4 : 1.3;
        ctx.stroke();
      }

      // Indicator dot on rim
      ctx.beginPath();
      ctx.arc(Math.cos(curA) * rArc, Math.sin(curA) * rArc, radius * 0.065, 0, TAU);
      ctx.fillStyle = PAPER;
      ctx.fill();
      ctx.strokeStyle = accentCol;
      ctx.lineWidth = 4;
      ctx.stroke();

      // Center digital readout (cleanly tucked inside inner ring, zero arc overlap)
      drawTxt('TEMPERATURE', 0, -radius * 0.26, radius * 0.10, INK_SOFT, 'center', radius * 1.1, 800, true);
      drawTxt(T.toFixed(2), 0, radius * 0.03, radius * 0.36, INK, 'center', radius * 1.1, 800, true);
      drawTxt('低 · 集中', -radius * 0.27, radius * 0.38, radius * 0.095, CYAN, 'center', radius * 0.5, 800);
      drawTxt('高 · 发散', radius * 0.27, radius * 0.38, radius * 0.095, CORAL, 'center', radius * 0.5, 800);

      // Formula pill below dial
      pill(subLabel, 0, radius + 30, '#16192012', INK_SOFT, 15, 14, 28);
      ctx.restore();
    }

    // 3D Glass Rotary Sampling Chamber (true z-sorted orbiting token spheres)
    function drawGlassSampler(cx, cy, radius, spinAngle, fillProgress, ejectU) {
      ctx.save();
      ctx.translate(cx, cy);

      // Pedestal shadow & base positioned cleanly below the glass drum
      ctx.fillStyle = 'rgba(18, 22, 28, 0.13)';
      ctx.beginPath();
      ctx.ellipse(0, radius + 66, radius * 0.88, 16, 0, 0, TAU);
      ctx.fill();
      card3D(-radius * 0.74, radius * 0.86, radius * 1.48, 66, { r: 16, fill: '#222831', border: '#161920', depth: 6, shadow: false });

      // Frosted glass drum body
      const drumGrad = ctx.createRadialGradient(-radius * 0.3, -radius * 0.32, radius * 0.1, 0, 0, radius);
      drumGrad.addColorStop(0, 'rgba(255, 255, 255, 0.94)');
      drumGrad.addColorStop(0.75, 'rgba(235, 244, 241, 0.86)');
      drumGrad.addColorStop(1, 'rgba(205, 225, 218, 0.90)');
      ctx.beginPath();
      ctx.arc(0, 0, radius, 0, TAU);
      ctx.fillStyle = drumGrad;
      ctx.fill();
      ctx.strokeStyle = '#16192030';
      ctx.lineWidth = 3;
      ctx.stroke();

      // Label clearly legible on lower front bezel below the glass rim
      drawTxt('SAMPLER · 10 TOKENS', 0, radius + 28, 16, '#E7F4EF', 'center', radius * 1.32, 800, true);

      // Inner precision ring
      ctx.beginPath();
      ctx.arc(0, 0, radius * 0.88, 0, TAU);
      ctx.strokeStyle = '#0E816826';
      ctx.lineWidth = 1.5;
      ctx.setLineDash([6, 6]);
      ctx.stroke();
      ctx.setLineDash([]);

      // 10 3D spheres: 6 Cat (0), 3 Dog (1), 1 Bird (2)
      const types = [0, 0, 1, 0, 2, 0, 1, 0, 0, 1];
      const spheres = [];
      for (let i = 0; i < 10; i++) {
        if (i === 9 && ejectU > 0.02) continue; // Dog #9 ejects!
        const delay = types[i] * 0.24 + (i % 3) * 0.05;
        const f = C.clamp((fillProgress - delay) / 0.36, 0, 1);
        const fe = ease(f, '0/100');
        if (fe <= 0.01) continue;
        const ring = i < 6 ? 0.56 : 0.24;
        const baseA = (i < 6 ? (i / 6) : ((i - 6) / 4)) * TAU + spinAngle * (i < 6 ? 1 : -1.25);
        const sx = Math.cos(baseA) * radius * ring;
        const sy = Math.sin(baseA) * radius * ring * 0.92 - (1 - fe) * 90;
        const sz = Math.sin(baseA + 0.6); // depth for subtle shading & sorting
        spheres.push({ sx, sy, sz, tk: TOKENS[types[i]], scale: fe * (0.94 + 0.10 * sz) });
      }
      spheres.sort((u, v) => u.sz - v.sz);

      const orbR = radius * 0.205;
      for (const sp of spheres) {
        ctx.save();
        ctx.translate(sp.sx, sp.sy);
        ctx.scale(sp.scale, sp.scale);
        const sg = ctx.createRadialGradient(-orbR * 0.32, -orbR * 0.34, orbR * 0.1, 0, 0, orbR);
        sg.addColorStop(0, PAPER);
        sg.addColorStop(0.55, sp.tk.tint);
        sg.addColorStop(1, sp.tk.color);
        ctx.beginPath();
        ctx.arc(0, 0, orbR, 0, TAU);
        ctx.fillStyle = sg;
        ctx.fill();
        ctx.strokeStyle = sp.tk.color;
        ctx.lineWidth = 2;
        ctx.stroke();
        drawTxt(sp.tk.ch, 0, 1, orbR * 0.92, INK, 'center', orbR * 1.8, 800);
        ctx.restore();
      }

      // Glossy glass specular arc on top-left
      ctx.beginPath();
      ctx.arc(0, 0, radius * 0.87, Math.PI * 1.08, Math.PI * 1.44);
      ctx.strokeStyle = 'rgba(255, 255, 255, 0.82)';
      ctx.lineWidth = 10;
      ctx.lineCap = 'round';
      ctx.stroke();
      ctx.restore();
    }

    // 2. Transform into normalized studio canvas space (1600x900 logical in 16:9, 1080x1920 in 9:16)
    const unit = V ? W / 1080 : W / 1600;
    const isLab = ['odds', 'machine', 'dial', 'cool', 'hot'].includes(shot);
    let cam;
    if (isLab) {
      cam = labCamera(shot, a, dur, V);
    } else {
      // Gentle living 3D perspective camera for non-lab scenes too!
      const drift = Math.sin(t * 0.7) * 0.008;
      const enterZ = shot === 'fork' ? 1.12 - 0.12 * E(0, 0.85, '100/100')
        : shot === 'end' ? 1.0 + 0.08 * E(0, 0.85, '100/100')
        : 1.0 + 0.025 * p;
      cam = makeCamera({
        cx: 0,
        cz: 0,
        tilt: (V ? 0.14 : 0.18) + drift,
        yaw: (shot === 'stories' ? 0.045 : shot === 'mistake' ? -0.04 : 0.025) + drift * 0.5,
        scale: enterZ,
      });
    }

    ctx.save();
    ctx.translate(W * 0.5, V ? H * 0.455 : H * 0.475);
    ctx.scale(unit, unit);

    // Draw continuous 3D studio grid
    drawGrid3D(cam, isLab ? 0.36 : 0.28);

    const cast = S.cast || [];

    // =========================================================================
    // SCENE 1: FORK — Opening Hook (Claude + Gemini + 3D flipping token cards)
    // =========================================================================
    if (shot === 'fork') {
      const promptIn = E(0.04, 0.68, '100/100');
      const card1In = E(0.45, 0.50, '0/100');
      const card2In = E(0.70, 0.50, '0/100');
      const flip1 = E(1.00, 0.48, '100/100');
      const flip2 = E(b - 0.14, 0.52, '100/100');
      const claudeIn = E(0.14, 0.55, '0/100');
      const geminiIn = E(0.32, 0.55, '0/100');

      const [px, py] = cam.project(0, V ? -310 : -215);
      // Prompt header card
      ctx.save();
      ctx.translate(px, py - (1 - promptIn) * 60);
      ctx.globalAlpha *= promptIn;
      const pw = V ? 780 : 680, ph = V ? 116 : 112;
      card3D(-pw / 2, -ph / 2, pw, ph, { r: 22, accent: TEAL });
      drawTxt('PROMPT', -pw / 2 + 34, -ph / 2 + 28, 15, TEAL, 'left', 140, 800, true);
      drawTxt('窗台上，来了一只', -pw / 2 + 34, 14, V ? 46 : 48, INK, 'left', 480, 800);
      rr(pw / 2 - 122, -24, 88, 66, 14, TEAL_LIGHT, TEAL + '55', 2);
      drawTxt('?', pw / 2 - 78, 10, 44, TEAL, 'center', 70, 800, true);
      ctx.restore();

      // Two 3D answer cards + Bezier connector threads
      for (let i = 0; i < 2; i++) {
        const uIn = i === 0 ? card1In : card2In;
        const flip = i === 0 ? flip1 : flip2;
        const tk = TOKENS[i];
        const wx = (i === 0 ? -1 : 1) * (V ? 205 : 215);
        const wz = V ? -35 : 80;
        const [cx, cy] = cam.project(wx, wz);

        // Connector from prompt bottom to card top
        ctx.save();
        ctx.globalAlpha *= uIn;
        ctx.beginPath();
        ctx.moveTo(px, py + ph / 2);
        ctx.bezierCurveTo(px, (py + cy) * 0.5, cx, (py + cy) * 0.5, cx, cy - 115);
        ctx.strokeStyle = tk.color + 'AA';
        ctx.lineWidth = 3;
        ctx.stroke();
        ctx.restore();

        ctx.save();
        ctx.translate(cx, cy + (1 - uIn) * 75);
        ctx.globalAlpha *= uIn;
        const scaleX = Math.max(0.03, Math.abs(Math.cos(flip * Math.PI)));
        ctx.scale(scaleX, 1);
        const cw = V ? 330 : 320, ch = V ? 250 : 255;
        card3D(-cw / 2, -ch / 2, cw, ch, { r: 22, accent: tk.color });
        pill(i === 0 ? 'RUN #01' : 'RUN #02', 0, -ch / 2 + 38, tk.color, PAPER, 18, 16, 30);
        if (flip < 0.5) {
          drawTxt('?', 0, 26, 92, '#16192030', 'center', 120, 800, true);
        } else {
          tokenEmblem(i, 0, -6, 26);
          drawTxt(tk.ch, 0, 62, 58, INK, 'center', 180, 800);
          drawTxt(tk.code, 0, 102, 15, tk.color, 'center', 180, 700, true);
        }
        ctx.restore();
      }

      // Flanking AI-Girl Standees (Claude left, Gemini right)
      if (V) {
        drawStandee(cast[0], -215 - (1 - claudeIn) * 120, 445, 360, CORAL, claudeIn);
        drawStandee(cast[1], 215 + (1 - geminiIn) * 120, 445, 360, VIOLET, geminiIn);
      } else {
        drawStandee(cast[0], -560 - (1 - claudeIn) * 140, 290, 560, CORAL, claudeIn);
        drawStandee(cast[1], 560 + (1 - geminiIn) * 140, 290, 560, VIOLET, geminiIn);
      }
    }

    // =========================================================================
    // SCENE 2 & 3: WINDOW -> GUESS — Editorial Prompt Terminal + Claude Verdict
    // =========================================================================
    if (shot === 'window' || shot === 'guess') {
      const isGuess = shot === 'guess';
      const cardIn = isGuess ? 1 : E(0.04, 0.65, '0/100');
      const revealCat = isGuess ? E(0.05, 0.52, '0/100') : 0;
      const stampIn = isGuess ? E(b - 0.05, 0.56, '100/100') : 0;
      const charIn = isGuess ? E(0.08, 0.55, '0/100') : E(0.18, 0.58, '0/100');

      const [tx, ty] = cam.project(V ? 0 : -180, V ? -160 : -10);
      ctx.save();
      ctx.translate(tx, ty + (1 - cardIn) * 60);
      ctx.globalAlpha *= cardIn;
      const cw = V ? 840 : 880, ch = V ? 380 : 390;
      card3D(-cw / 2, -ch / 2, cw, ch, { r: 26, accent: TEAL });

      // Terminal top bar
      pill(isGuess ? 'TOP-1 CANDIDATE' : 'NEXT-TOKEN PREDICTION', -cw / 2 + 150, -ch / 2 + 44, TEAL_LIGHT, TEAL, 16, 16, 30);
      drawTxt('STEP 01', cw / 2 - 42, -ch / 2 + 44, 16, INK_SOFT, 'right', 140, 700, true);

      // Typing prompt text
      const sentence = '窗台上，来了一只';
      const shown = isGuess ? 8 : Math.max(0, Math.min(8, Math.floor((a - b + 0.20) * 6.5)));
      const textX = -cw / 2 + 54;
      const textY = -12;
      drawTxt(sentence.slice(0, shown), textX, textY, V ? 56 : 62, INK, 'left', 560, 800);

      // Token slot at end of sentence
      const slotX = textX + (V ? 470 : 520);
      if (isGuess) {
        ctx.save();
        ctx.translate(slotX + 64, textY);
        const popScale = 0.6 + 0.4 * revealCat;
        ctx.scale(popScale, popScale);
        ctx.globalAlpha *= revealCat;
        rr(-64, -52, 128, 104, 18, TEAL_LIGHT, TEAL, 3);
        drawTxt('猫', 0, 2, 62, TEAL, 'center', 100, 800);
        ctx.restore();
      } else {
        rr(slotX, textY - 46, 126, 92, 16, '#F0EDE5', '#16192030', 2);
        const blink = Math.sin(t * 9) > 0 ? 1 : 0.25;
        ctx.save();
        ctx.globalAlpha *= blink;
        rr(slotX + 18, textY - 28, 5, 56, 2, TEAL, null);
        ctx.restore();
        drawTxt('?', slotX + 74, textY + 2, 46, '#16192040', 'center', 60, 800, true);
      }

      // Bottom bar inside terminal: mini probability preview or verdict stamp
      if (isGuess) {
        ctx.save();
        ctx.translate(0, 108 + (1 - stampIn) * 35);
        ctx.globalAlpha *= stampIn;
        rr(-cw / 2 + 54, -36, cw - 108, 72, 16, '#161920', null);
        drawTxt('最可能', -148, 2, 34, TEAL_LIGHT, 'center', 200, 800);
        drawTxt('≠', -36, 2, 38, CORAL, 'center', 60, 800, true);
        drawTxt('一定会选', 112, 2, 34, PAPER, 'center', 240, 800);
        ctx.restore();
      } else {
        drawTxt('模型会给每一个候选字打分，再按概率抽取下一个词元。', textX, 110, 24, INK_SOFT, 'left', cw - 108, 600);
      }
      ctx.restore();

      // Co-host standee on right (Gemini curious in window, Claude thinking in guess!)
      const activeMember = isGuess ? (cast[0] || cast[1]) : (cast[1] || cast[0]);
      if (V) {
        drawStandee(activeMember, 0, 440 + (1 - charIn) * 60, 390, isGuess ? TEAL : VIOLET, charIn);
      } else {
        drawStandee(activeMember, 495 + (1 - charIn) * 110, 285, 550, isGuess ? TEAL : VIOLET, charIn);
      }
    }

    // =========================================================================
    // SCENES 4–8: LAB WORLD (odds -> machine -> dial -> cool -> hot)
    // Seamless 3D desk with 3D extruded bars, glass sampler, Rams dial & standees!
    // =========================================================================
    if (isLab) {
      const T = shot === 'cool' ? lerp(1.0, 0.5, E(0.28, 1.35, '100/100'))
        : shot === 'hot' ? lerp(0.5, 2.0, E(0.18, 1.30, '100/100'))
        : 1.0;
      const probs = softmaxFromBase([0.6, 0.3, 0.1], T);

      const hasHost = (shot === 'cool' || shot === 'hot') && !!cast[0];
      const deckPos = V
        ? [0, shot === 'odds' ? -40 : 120]
        : [shot === 'odds' ? 0 : (hasHost ? 55 : 190), 0];
      const leftPos = V
        ? [shot === 'cool' ? -165 : shot === 'hot' ? 165 : 0, -355]
        : [hasHost ? -505 : -430, 0];

      // Determine how much the left station shows Sampler vs Dial
      const leg = seamLeg(shot, a, dur);
      const showSampler = shot === 'machine' || (shot === 'odds' && leg?.into === 'machine') || (shot === 'dial' && leg?.into === 'dial');
      const showDial = ['dial', 'cool', 'hot'].includes(shot) || (shot === 'machine' && leg?.into === 'dial');

      let samplerAlpha = 0, dialAlpha = 0;
      if (shot === 'odds') samplerAlpha = leg?.into === 'machine' ? ease(leg.phase, '80/80') : 0;
      else if (shot === 'machine') {
        samplerAlpha = leg?.into === 'dial' ? 1 - ease(leg.phase, '80/80') : 1;
        dialAlpha = leg?.into === 'dial' ? ease(leg.phase, '80/80') : 0;
      } else if (shot === 'dial') {
        samplerAlpha = leg?.into === 'dial' ? 1 - ease(leg.phase, '80/80') : 0;
        dialAlpha = leg?.into === 'dial' ? ease(leg.phase, '80/80') : 1;
      } else {
        dialAlpha = 1;
      }

      // Helper to render the 3D Lab Desk contents (so we can blur it cleanly during Dog eject!)
      const drawLabScene = () => {
        // 1. 3D Extruded Bar Deck (right or center)
        const [bx, by, bk] = cam.project(deckPos[0], deckPos[1]);
        ctx.save();
        ctx.translate(bx, by);
        ctx.scale(bk, bk);
        const dw = V ? 780 : (hasHost ? 640 : 710), dh = V ? 395 : 460;
        const deckIn = shot === 'odds' ? E(0.02, 0.65, '0/100') : 1;
        ctx.globalAlpha *= deckIn;
        ctx.translate(0, (1 - deckIn) * 60);

        const deckAccent = shot === 'cool' ? CYAN : shot === 'hot' ? CORAL : TEAL;
        card3D(-dw / 2, -dh / 2, dw, dh, { r: 24, accent: deckAccent });
        drawTxt('下一个词元的概率分布', -dw / 2 + 34, -dh / 2 + 40, 26, INK, 'left', 380, 800);
        pill('T = ' + T.toFixed(2), dw / 2 - 84, -dh / 2 + 40, deckAccent + '1A', deckAccent, 18, 16, 30);

        // Baseline rail
        const baseY = dh / 2 - 88;
        const maxBarH = V ? 165 : 205;
        ctx.strokeStyle = '#1619201A';
        ctx.lineWidth = 2;
        ctx.beginPath();
        ctx.moveTo(-dw / 2 + 44, baseY);
        ctx.lineTo(dw / 2 - 44, baseY);
        ctx.stroke();

        // Three 3D extruded vertical columns!
        const colSpacing = V ? 225 : (hasHost ? 190 : 210);
        for (let i = 0; i < 3; i++) {
          const revealU = shot === 'odds' ? E(b - 0.15 + i * 0.96, 0.56, '0/100') : 1;
          const pct = probs[i] * 100 * revealU;
          const bh = (pct / 85) * maxBarH;
          const hl = (shot === 'cool' && i === 0) ? E(b - 0.15, 0.65, '100/100')
            : (shot === 'hot' && i === 2) ? E(b - 0.15, 0.65, '100/100')
            : 0;
          const delta = (shot === 'cool' && i === 0) ? '+18.3% 集中'
            : (shot === 'hot' && i === 2) ? '×8.8 逆袭'
            : null;
          bar3DVertical((i - 1) * colSpacing, baseY, V ? 76 : 78, bh, TOKENS[i], pct, hl, delta);
        }
        ctx.restore();

        // 2. Left/Top Station: Glass Rotary Sampler OR Dieter Rams Dial
        const [lx, ly, lk] = cam.project(leftPos[0], leftPos[1]);
        if (showSampler && samplerAlpha > 0.01) {
          const fillP = shot === 'machine' ? C.clamp((a - 0.35) / 1.55, 0, 1) : 1;
          const spinU = shot === 'machine' ? E(b - 0.12, 1.25, '100/33') : 0;
          const ejectU = shot === 'machine' ? E(b + 1.05, 0.65, '0/100') : 0;
          ctx.save();
          ctx.translate(lx, ly);
          ctx.scale(lk * (0.85 + 0.15 * samplerAlpha), lk * (0.85 + 0.15 * samplerAlpha));
          ctx.globalAlpha *= samplerAlpha;
          drawGlassSampler(0, -18, V ? 142 : 185, spinU * TAU * 2.8, fillP, ejectU);
          ctx.restore();
        }
        if (showDial && dialAlpha > 0.01) {
          const dialAccent = shot === 'cool' ? CYAN : shot === 'hot' ? CORAL : TEAL;
          ctx.save();
          ctx.translate(lx, ly);
          ctx.scale(lk * (0.85 + 0.15 * dialAlpha), lk * (0.85 + 0.15 * dialAlpha));
          ctx.globalAlpha *= dialAlpha;
          drawDial(0, -10, V ? 146 : (hasHost ? 175 : 192), T, dialAccent);
          ctx.restore();
        }

        // 3. Co-host Standee reactions during cool (Claude) and hot (Gemini) — ZERO overlap!
        if (shot === 'cool' && cast[0]) {
          const u = E(b - 0.15, 0.58, '0/100');
          if (V) {
            drawStandee(cast[0], 210, -165 + (1 - u) * 50, 290, CYAN, u);
          } else {
            drawStandee(cast[0], 595 + (1 - u) * 85, 265, 455, CYAN, u);
          }
        }
        if (shot === 'hot' && cast[0]) {
          const u = E(b - 0.15, 0.58, '0/100');
          if (V) {
            drawStandee(cast[0], -210, -165 + (1 - u) * 50, 290, CORAL, u);
          } else {
            drawStandee(cast[0], 595 + (1 - u) * 85, 265, 455, CORAL, u);
          }
        }
      };

      // True Depth-of-Field foreground focus when Dog orb ejects in Scene 5 (`machine`)!
      const dogPopup = shot === 'machine' ? E(b + 1.10, 0.58, '0/100') * (1 - E(dur - 0.45, 0.40, '100/0')) : 0;
      if (dogPopup > 0.02) {
        if (!dofCanvas || dofCanvas.width !== W || dofCanvas.height !== H) {
          dofCanvas = document.createElement('canvas');
          dofCanvas.width = W; dofCanvas.height = H;
        }
        const bctx = dofCanvas.getContext('2d');
        bctx.setTransform(1, 0, 0, 1, 0, 0);
        bctx.clearRect(0, 0, W, H);
        bctx.save();
        bctx.translate(W * 0.5, V ? H * 0.455 : H * 0.475);
        bctx.scale(unit, unit);
        // Temporarily swap ctx to bctx? Cleaner: draw directly on main ctx then copy-blur!
        drawLabScene();
        ctx.restore();
        bctx.setTransform(1, 0, 0, 1, 0, 0);
        bctx.filter = `blur(${(dogPopup * 9).toFixed(1)}px)`;
        bctx.drawImage(ctx.canvas, 0, 0);
        bctx.filter = 'none';
        ctx.drawImage(dofCanvas, 0, 0);

        // Re-enter logical space for crisp foreground reveal card + shocked GPT standee!
        ctx.save();
        ctx.translate(W * 0.5, V ? H * 0.455 : H * 0.475);
        ctx.scale(unit, unit);
        ctx.save();
        const sc = 0.72 + 0.28 * dogPopup;
        ctx.translate(V ? 0 : -110, V ? -75 : -10);
        ctx.scale(sc, sc);
        ctx.globalAlpha *= dogPopup;
        card3D(-245, -165, 490, 330, { r: 28, accent: CORAL });
        pill('SAMPLED · 30% UPSET', 0, -118, CORAL, PAPER, 18, 18, 32);
        tokenEmblem(1, 0, -28, 34);
        drawTxt('抽中了「狗」', 0, 56, 52, INK, 'center', 420, 800);
        drawTxt('哪怕只有 30%，随机抽样也会命中', 0, 112, 22, INK_SOFT, 'center', 420, 600);
        ctx.restore();

        if (cast[0]) {
          drawStandee(cast[0], V ? 0 : 410, V ? 445 : 275, V ? 350 : 500, CORAL, dogPopup);
        }
      } else {
        drawLabScene();
      }
    }

    // =========================================================================
    // SCENES 9 & 10: APPEND -> STORIES — 3D Autoregressive Branching Tree
    // =========================================================================
    if (shot === 'append' || shot === 'stories') {
      const isStories = shot === 'stories';
      const panU = isStories ? 1 : E(b - 0.20, 1.05, '100/100');
      const snapDog = isStories ? 1 : E(0.18, 0.58, '0/100');
      const catLineU = isStories ? E(0.15, 0.62, '0/100') : 0;
      const dogLineU = isStories ? E(b - 0.12, 0.62, '0/100') : 0;

      // Root prompt node on left/top
      const [rx, ry] = cam.project(V ? 0 : lerp(-120, -455, panU), V ? -395 : 0);
      ctx.save();
      ctx.translate(rx, ry);
      const rw = V ? 740 : 390, rh = V ? 108 : 138;
      card3D(-rw / 2, -rh / 2, rw, rh, { r: 20, accent: INK });
      pill('CONTEXT', -rw / 2 + 76, -rh / 2 + 30, INK, PAPER, 14, 12, 24);
      drawTxt('窗台上，来了一只', 0, 14, V ? 36 : 34, INK, 'center', rw - 44, 800);
      ctx.restore();

      // Magnetic Dog token snapping onto root during Scene 9 before split
      if (!isStories && panU < 0.85) {
        const aTok = 1 - C.clamp((panU - 0.25) / 0.5, 0, 1);
        const [dx, dy] = cam.project(V ? 0 : 210 - 65 * snapDog, V ? -205 : 0);
        ctx.save();
        ctx.translate(dx, dy);
        ctx.globalAlpha *= snapDog * aTok;
        card3D(-92, -62, 184, 124, { r: 20, accent: CORAL });
        tokenEmblem(1, -36, 4, 20);
        drawTxt('狗', 28, 4, 48, CORAL, 'center', 80, 800);
        ctx.restore();
      }

      // Dual branching story tracks!
      if (panU > 0.05) {
        const branches = [
          { tk: TOKENS[0], text: '打了个哈欠。', tag: 'BRANCH A · 60%', u: catLineU, char: cast[0] },
          { tk: TOKENS[1], text: '叼走了我的拖鞋。', tag: 'BRANCH B · 30%', u: dogLineU, char: cast[1] },
        ];
        for (let i = 0; i < 2; i++) {
          const br = branches[i];
          const [bx, by] = cam.project(V ? 22 : 165, V ? (-180 + i * 215) : (-150 + i * 300));
          ctx.save();
          ctx.globalAlpha *= panU;
          const bw = V ? 730 : 720, bh = V ? 166 : 210;
          // Glowing Bezier branch edge (in 9:16 route neatly down left spine so it never crosses Branch A!)
          ctx.beginPath();
          if (V) {
            const spineX = bx - bw / 2 - 34;
            ctx.moveTo(rx - rw / 2 + 44, ry + rh / 2);
            ctx.lineTo(spineX, ry + rh / 2 + 24);
            ctx.lineTo(spineX, by);
            ctx.lineTo(bx - bw / 2, by);
          } else {
            ctx.moveTo(rx + rw / 2, ry);
            ctx.bezierCurveTo((rx + bx) * 0.48, ry, (rx + bx) * 0.48, by, bx - bw / 2, by);
          }
          ctx.strokeStyle = br.tk.color;
          ctx.lineWidth = 3.5;
          ctx.stroke();

          // Branch Card
          ctx.translate(bx, by);
          card3D(-bw / 2, -bh / 2, bw, bh, { r: 22, accent: br.tk.color });
          pill(br.tag, -bw / 2 + 112, -bh / 2 + 32, br.tk.tint, br.tk.color, 15, 14, 26);

          // Token chip
          tokenEmblem(i, -bw / 2 + 64, 16, 25);
          drawTxt(br.tk.ch + '，', -bw / 2 + 112, 18, V ? 38 : 44, br.tk.color, 'left', 120, 800);

          // Continuation text (pops in smoothly on beat)
          if (isStories) {
            ctx.save();
            ctx.globalAlpha *= br.u;
            ctx.translate((1 - br.u) * 40, 0);
            drawTxt(br.text, -bw / 2 + 204, 18, V ? 36 : 44, INK, 'left', bw - 250, 800);
            ctx.restore();
          } else {
            drawTxt('下一步概率重新计算…', -bw / 2 + 204, 18, 26, INK_SOFT, 'left', bw - 250, 600);
          }
          ctx.restore();
        }
        // Cleanly spaced standees below cards in 9:16 or right in 16:9 during stories!
        if (isStories && cast[0] && cast[1]) {
          if (V) {
            drawStandee(cast[0], -215, 470, 275, TEAL, catLineU);
            drawStandee(cast[1], 215, 470, 275, CORAL, dogLineU);
          } else {
            drawStandee(cast[0], 645, -25, 255, TEAL, catLineU);
            drawStandee(cast[1], 645, 295, 255, CORAL, dogLineU);
          }
        }
      }
    }

    // =========================================================================
    // SCENES 11 & 12: MISTAKE -> END — 7×8=54 Plot Twist & Sharp Thesis Finale
    // =========================================================================
    if (shot === 'mistake' || shot === 'end') {
      const isEnd = shot === 'end';
      const shiftU = isEnd ? 1 : E(b - 0.12, 0.95, '100/100');
      const T = lerp(1.0, 0.5, shiftU);
      const [p54, p56] = softmaxFromBase([0.6, 0.4], T);
      const cardIn = isEnd ? 1 : E(0.05, 0.60, '0/100');
      const thesisU = isEnd ? E(0.18, 0.65, '100/100') : 0;

      const [mx, my] = cam.project(V ? 0 : -195, V ? -160 : -15);
      ctx.save();
      ctx.translate(mx, my + (1 - cardIn) * 60);
      ctx.globalAlpha *= cardIn;

      const cw = V ? 840 : 820, ch = V ? 460 : 480;
      const accent = shiftU > 0.3 ? CORAL : INK;
      card3D(-cw / 2, -ch / 2, cw, ch, { r: 26, accent });

      pill('假设模型一开始偏了', -cw / 2 + 136, -ch / 2 + 44, '#16192012', INK_SOFT, 16, 16, 30);
      pill('T = ' + T.toFixed(2), cw / 2 - 86, -ch / 2 + 44, shiftU > 0.3 ? CORAL : TEAL, PAPER, 18, 16, 32);

      drawTxt('7 × 8 = ?', 0, -ch / 2 + 124, 62, INK, 'center', 500, 800, true);

      // Horizontal 3D comparison bars for 54 (wrong) vs 56 (right)
      const rows = [
        { val: '54', prob: p54, col: shiftU > 0.25 ? CORAL : '#363C47', mark: '✕ 错误答案', wrong: true },
        { val: '56', prob: p56, col: shiftU > 0.25 ? TEAL : '#7A828F', mark: '✓ 正确答案', wrong: false },
      ];
      for (let i = 0; i < 2; i++) {
        const r = rows[i];
        const ry = -ch / 2 + 225 + i * 112;
        const barX = -cw / 2 + 150;
        const barMaxW = cw - 360;
        const bw = barMaxW * r.prob;

        drawTxt(r.val, -cw / 2 + 80, ry, 48, r.wrong && shiftU > 0.25 ? CORAL : INK, 'center', 100, 800, true);
        // Track
        rr(barX, ry - 24, barMaxW, 48, 12, '#ECE9E0', null);
        // Extruded 3D bar
        rr(barX, ry - 24, Math.max(18, bw), 48, 12, r.col, null);
        rr(barX, ry - 24, Math.max(18, bw), 10, 6, 'rgba(255,255,255,0.22)', null);
        // Percentage + status
        drawTxt((r.prob * 100).toFixed(1) + '%', cw / 2 - 108, ry - 8, 34, r.col, 'center', 170, 800, true);
        if (shiftU > 0.25) {
          ctx.save();
          ctx.globalAlpha *= shiftU;
          drawTxt(r.mark, cw / 2 - 108, ry + 22, 16, r.col, 'center', 170, 800);
          ctx.restore();
        }
      }

      // Razor-sharp thesis strip in Scene 12 (`end`)
      if (isEnd) {
        ctx.save();
        ctx.translate(0, ch / 2 - 42 + (1 - thesisU) * 28);
        ctx.globalAlpha *= thesisU;
        rr(-cw / 2 + 36, -34, cw - 72, 68, 16, INK, null);
        drawTxt('低温 = 更稳定', -170, 1, 30, TEAL_LIGHT, 'center', 280, 800);
        drawTxt('·', 0, 1, 32, '#FFFFFF55', 'center', 40, 800);
        drawTxt('稳定 ≠ 更正确', 170, 1, 30, '#FFB7AA', 'center', 280, 800);
        ctx.restore();
      }
      ctx.restore();

      // Claude reacts: calm coat -> sweating panic in `end` (or after shiftU)!
      const sweatMode = isEnd || shiftU > 0.55;
      const activeClaude = sweatMode && cast[1] ? cast[1] : cast[0];
      if (V) {
        drawStandee(activeClaude, 0, 445, 365, sweatMode ? CORAL : TEAL, cardIn);
      } else {
        drawStandee(activeClaude, 505, 290, 560, sweatMode ? CORAL : TEAL, cardIn);
      }
    }

    ctx.restore();

    // =========================================================================
    // 3. Minimal Editorial Header & Frosted-Glass Keyword-Highlighted Captions
    // =========================================================================
    const [chNum, chTitle] = CHAPTERS[shot] || [1, '温度采样'];
    const padX = V ? 92 : 74;
    const headY = V ? H * 0.168 : 66; // Strictly inside 9:16 mobile safe zone y >= 15.5%!

    // Accent bar + title
    const headAccent = alertAmt > 0.3 ? CORAL : hotAmt > 0.3 ? CORAL : coolAmt > 0.3 ? CYAN : TEAL;
    rr(padX, headY - 16, 6, 32, 3, headAccent, null);
    drawTxt(chTitle, padX + 20, headY + 1, V ? 30 : 30, INK, 'left', W * 0.62, 800);
    // Chapter progress dots & counter (skip top-right when --debug-motion HUD is visible in 16:9)
    if (!window.__CINELOOM_CONFIG?.debug_motion) {
      drawTxt(`0${chNum}  /  06`, W - padX, headY + 1, 22, INK_SOFT, 'right', 180, 700, true);
    }

    // Frosted-Glass Editorial Caption Plate (replaces heavy solid black pill!)
    const caps = S.captions || [];
    const lineIdx = caps.length > 1 && a >= b ? 1 : 0;
    const lineText = caps[lineIdx] || '';
    if (lineText) {
      const capY = V ? H * 0.745 : H - 72; // 9:16 strictly <= 78% safe zone!
      const capSize = V ? 34 : 34;
      ctx.font = font(capSize, 800);
      const cleanW = Math.min(W * (V ? 0.80 : 0.72), Math.ceil(ctx.measureText(lineText).width) + 74);
      const capH = V ? 68 : 64;

      ctx.save();
      ctx.shadowColor = 'rgba(18, 22, 30, 0.12)';
      ctx.shadowBlur = 24;
      ctx.shadowOffsetY = 8;
      rr(W / 2 - cleanW / 2, capY - capH / 2, cleanW, capH, 18, 'rgba(255, 254, 250, 0.94)', '#16192022', 1.8);
      ctx.restore();

      // Subtle colored left lead dot inside glass plate
      ctx.fillStyle = headAccent;
      ctx.beginPath();
      ctx.arc(W / 2 - cleanW / 2 + 22, capY, 5, 0, TAU);
      ctx.fill();

      // Keyword highlighting inside caption
      const kwRules = [
        ['更稳定地答错', CORAL],
        ['猫', TEAL],
        ['狗', CORAL],
        ['小鸟', VIOLET],
        ['鸟', VIOLET],
        ['温度', headAccent],
        ['零点五', CYAN],
        ['调到二', CORAL],
        ['六成', TEAL],
        ['八成', TEAL],
        ['三成', CORAL],
        ['一成', VIOLET],
        ['两成', VIOLET],
        ['抽奖机', TEAL],
      ];
      // Tokenize caption text cleanly for colored spans
      let parts = [{ text: lineText, color: INK }];
      for (const [kw, col] of kwRules) {
        const next = [];
        for (const seg of parts) {
          if (seg.color !== INK || !seg.text.includes(kw)) { next.push(seg); continue; }
          const split = seg.text.split(kw);
          split.forEach((chunk, idx) => {
            if (chunk) next.push({ text: chunk, color: INK });
            if (idx < split.length - 1) next.push({ text: kw, color: col });
          });
        }
        parts = next;
      }
      ctx.font = font(capSize, 800);
      const totalW = parts.reduce((acc, seg) => acc + ctx.measureText(seg.text).width, 0);
      let cursorX = W / 2 - totalW / 2 + 8;
      ctx.textAlign = 'left';
      ctx.textBaseline = 'middle';
      for (const seg of parts) {
        ctx.fillStyle = seg.color;
        ctx.fillText(seg.text, cursorX, capY + 1);
        cursorX += ctx.measureText(seg.text).width;
      }
    }
  }

  return { render, probe, moving, softmaxFromBase, labCamera };
})();
