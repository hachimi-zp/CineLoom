// Inference microscope. Each frame is reconstructed from scene progress and absolute time.
(function (global) {
  'use strict';
  const C = global.CineCore;
  const ice = '#5af6ff', gold = '#ffca62', white = '#f3faff', muted = '#a5c5e2';
  const spectrum = [ice, '#b69aff', gold, '#64ffbe', '#ff89bc', '#83abff'];
  const tau = 2 * Math.PI;
  const unit = x => Math.max(0, Math.min(1, x));
  const ramp = (p, a, b) => unit((p - a) / (b - a));
  const mix = (a, b, u) => a + (b - a) * u;
  const frac = x => x - Math.floor(x);
  const seed = i => frac(Math.sin(i * 179.17 + 23) * 8375.32);

  function pulse(t) {
    const { beats, bpm } = global.__CINELOOM_CONFIG || {};
    if (Array.isArray(beats) && beats.length) {
      let lo = 0, hi = beats.length;
      while (lo < hi) {
        const mid = (lo + hi) >> 1;
        if (beats[mid] <= t) lo = mid + 1;
        else hi = mid;
      }
      return lo ? Math.exp(-9 * (t - beats[lo - 1])) : 0;
    }
    return Math.exp(-5 * frac(t * (bpm > 0 ? bpm : 120) / 60));
  }

  function drawHighlightedLine(ctx, text, x, y, size, color = white, accent = ice,
                               maxW = C.W * 0.90, mono = false) {
    ctx.save();
    ctx.textBaseline = 'middle';
    ctx.textAlign = 'left';
    const runs = String(text).split(/(【[^】]*】)/).filter(Boolean).map(s =>
      s.startsWith('【') && s.endsWith('】') ? [s.slice(1, -1), accent] : [s, color]);
    ctx.font = 'bold ' + size + 'px ' + (mono ? 'Consolas, monospace' : '"Microsoft YaHei", sans-serif');
    const width = runs.reduce((n, [s]) => n + ctx.measureText(s).width, 0);
    ctx.translate(x, y);
    const scale = Math.min(1, maxW / (width || 1));
    ctx.scale(scale, scale);
    let left = -width / 2;
    for (const [str, ink] of runs) {
      ctx.fillStyle = ink;
      ctx.fillText(str, left, 0);
      left += ctx.measureText(str).width;
    }
    ctx.restore();
  }

  function render(ctx, comp, t, p, getImage = () => null) {
    const cfg = comp.micro_stage;
    const { W, H } = C, tall = H > W, mid = W / 2, beat = pulse(t);
    const poster = cfg.layout === 'micro_poster', feed = tall && !poster;
    const storm = cfg.layout === 'storm_finale';
    const cast = (cfg.cast || []).filter(Boolean).slice(0, 4);
    const guideSrc = cfg.guide_src || cfg.src;
    const guide = guideSrc && getImage(guideSrc);
    const label = (s, x, y, size, w, ink = white, mono = false) =>
      drawHighlightedLine(ctx, s, x, y, size, ink, ice, w || (feed ? W * .84 : C.W * .90), mono);

    function box(x, y, w, h, fill, edge, r = 16) {
      ctx.beginPath();
      ctx.roundRect(x - w / 2, y - h / 2, w, h, r);
      ctx.fillStyle = fill;
      ctx.fill();
      if (edge) {
        ctx.strokeStyle = edge;
        ctx.lineWidth = 2;
        ctx.stroke();
      }
    }
    function stroke(a, b, ink, width = 1, control) {
      ctx.beginPath();
      ctx.moveTo(...a);
      if (control) ctx.quadraticCurveTo(...control, ...b);
      else ctx.lineTo(...b);
      ctx.lineWidth = width;
      ctx.strokeStyle = ink;
      ctx.stroke();
    }
    function ellipse(x, y, rx, ry, ink, line = 0) {
      ctx.beginPath();
      ctx.ellipse(x, y, rx, ry, 0, 0, tau);
      if (line) {
        ctx.strokeStyle = ink;
        ctx.lineWidth = line;
        ctx.stroke();
      } else {
        ctx.fillStyle = ink;
        ctx.fill();
      }
    }
    function bloom(x, y, r, ink, alpha) {
      const g = ctx.createRadialGradient(x, y, 0, x, y, r);
      g.addColorStop(0, ink);
      g.addColorStop(1, 'transparent');
      ctx.save();
      ctx.globalAlpha *= alpha;
      ellipse(x, y, r, r, g);
      ctx.restore();
    }
    function neon(ink, radius, fn) {
      ctx.save();
      ctx.shadowColor = ink;
      ctx.shadowBlur = radius;
      fn();
      ctx.restore();
    }
    function backdrop() {
      ctx.fillStyle = '#040816';
      ctx.fillRect(0, 0, W, H);
      bloom(mid, H * .47, W * .64, '#174e86', .55);
      bloom(W * .8, H * .7, 700, '#552599', .29);
      const horizon = H * .57;
      for (let i = -16; i <= 16; i++)
        stroke([mid + i * 28, horizon], [mid + i * 220, H], '#58dfff22');
      for (let i = 0; i < 16; i++) {
        const y = horizon + (H - horizon) * (i / 16) ** 2;
        stroke([0, y], [W, y], '#58dfff25');
      }
      if (storm) {
        for (let i = 0; i < 4; i++) {
          const x = W * (.125 + i * .25);
          const ink = cast[i]?.accent || spectrum[i];
          ctx.save();
          ctx.translate(x, H * .48);
          ctx.rotate(.22 * Math.sin(t + i));
          ctx.scale(.26, 1);
          bloom(0, 0, H * .68, ink, .48);
          ctx.restore();
          ellipse(mid, H * .52, W * (.24 + i * .12 + beat * .025), H * (.23 + i * .07), ink, 1);
        }
      }
      for (let i = 0; i < (storm ? 170 : 74); i++) {
        const x = W * frac(seed(i) + t * .009);
        const y = H * frac(seed(i + 300) - t * (.012 + seed(i) * .021));
        const ink = spectrum[i % 6];
        if (storm && i % 4 === 0) {
          ctx.globalAlpha = .35;
          label('#' + (10000 + i * 431), x, y, 21, 90, ink, true);
          stroke([x, y], [mid, H * .52], ink);
          ctx.globalAlpha = 1;
        } else {
          bloom(x, y, 12, ink, .32);
          ellipse(x, y, 2 + beat, 2 + beat, ink);
        }
      }
    }

    // Fit full-body sprites onto pedestal; frame landscape half-body action poses with smooth waist fade.
    function portrait(img, x, base, w, h, ink, phase) {
      const halfBody = !!(img && img.width && img.height && img.width > img.height * 1.05);
      bloom(x, base - h * .45, Math.min(w, h) * .72, ink, .24);
      if (!halfBody) {
        ellipse(x, base, w * .48, 15, ink, 2 + beat * 3);
        ellipse(x, base, w * .39, 9, ink, 1);
      }
      if (!img || !img.width || !img.height) return;
      const k = halfBody
        ? Math.min((w * 1.12) / img.width, (h * 1.02) / img.height)
        : Math.min(w / img.width, h / img.height);
      const dw = img.width * k;
      const dh = img.height * k * (.991 + .009 * Math.sin(2.5 * t + phase));
      if (halfBody) {
        ctx.save();
        ctx.beginPath();
        ctx.roundRect(x - w * .56, base - h * 1.04, w * 1.12, h * 1.04, 24);
        ctx.clip();
        ctx.drawImage(img, x - dw / 2, base - dh + 4, dw, dh);
        const fade = ctx.createLinearGradient(0, base - dh * .32, 0, base);
        fade.addColorStop(0, 'rgba(4,8,22,0)');
        fade.addColorStop(1, '#040816ee');
        ctx.fillStyle = fade;
        ctx.fillRect(x - w * .6, base - dh * .34, w * 1.2, dh * .36);
        ctx.restore();
        neon(ink, 10 + beat * 8, () => stroke([x - w * .42, base], [x + w * .42, base], ink, 3));
      } else {
        ctx.drawImage(img, x - dw / 2, base - dh, dw, dh);
      }
    }
    function ensemble() {
      const trio = storm && feed && cast.length === 3;
      const cols = storm && tall ? 2 : cast.length;
      cast.forEach((m, i) => {
        const ink = m.accent || spectrum[i];
        const flank = !storm && !tall;
        const slot = trio ? W * .42 : (flank ? W * .16 : W * .88 / cols);
        const x = trio ? (i === 0 ? mid : W * (i === 1 ? .28 : .72))
          : (flank ? W * (i % 2 ? .883 : .117) : W * .06 + slot * (i % cols + .5));
        const fastHook = cfg.layout === 'enter_hook' && cfg.show_timer === false;
        const base = trio ? H * (i === 0 ? .438 : .690)
          : flank ? H * (.4 + Math.floor(i / 2) * .41)
          : storm ? H * (feed ? .438 + .255 * Math.floor(i / 2) : (tall ? .426 + .357 * Math.floor(i / 2) : .745))
          : H * (feed ? (fastHook ? .742 : .742) : .867);
        const h = H * (trio ? .192 : storm ? (feed ? .185 : (tall ? .25 : .51)) : flank ? .29 : (feed ? (fastHook ? .245 : .182) : .244));
        if (!storm) box(x, base - h / 2 + 24, slot * .92, h + 74, '#081932d9', ink, 24);
        portrait(getImage(m.src), x, base, slot * .84, h, ink, i);
        label(m.name || '', x, base + (feed && storm ? 28 : 36), storm ? (feed ? 34 : 42) : 28, slot * .82, ink);
        if (storm) label(m.role || '', x, base + (feed ? 60 : 83), feed ? 23 : 27, slot * .88, muted);
      });
    }

    function hook() {
      const showTimer = cfg.show_timer !== false;
      const w = W * (!tall && cast.length ? .54 : (feed ? .84 : .88));
      const y = H * (feed && cast.length ? (showTimer ? .385 : .408) : (tall && cast.length ? .363 : .48));
      const keyX = mid + w * .355;
      const hitAt = showTimer ? .35 : .22;
      const press = Math.exp(-(((p - hitAt) / .048) ** 2));
      const wave = poster ? .44 : ramp(p, hitAt, showTimer ? .84 : .78);
      if (wave && wave < 1) {
        ctx.globalAlpha = 1 - wave;
        for (const r of [wave * 810, wave * 750])
          neon(ice, 22, () => ellipse(keyX, y, r, r, ice, 5));
        ctx.globalAlpha = 1;
      }
      label(cfg.eyebrow || 'LLM   /   INFERENCE', mid, H * (feed ? .168 : (tall && !poster ? .106 : .074)), 30, w, ice, true);
      const title = String(cfg.title || '你按下回车的【0.3 秒】').split('\n');
      title.forEach((s, i) => label(s, mid, H * (feed ? .235 : (tall ? .177 : .223)) +
        (i - (title.length - 1) / 2) * 110 / title.length, Math.min(88, 100 / title.length), w));
      label(cfg.sub || 'AI 内部发生了什么？', mid, H * (feed ? .308 : (tall ? .267 : .33)), 41, w, muted);
      neon(ice, 18 + press * 36, () => box(mid, y, w, feed ? 132 : 144, '#08172e', ice, 32));
      const chars = Array.from(cfg.prompt || '为什么天空是蓝色的？');
      const promptShown = showTimer
        ? chars.slice(0, Math.ceil(chars.length * unit(p / .29))).join('') + (p < .34 ? '▏' : '')
        : chars.join('');
      label(promptShown, mid - w * .13, y, feed ? 46 : 51, w * .64);
      box(keyX, y + 8, w * .25, feed ? 88 : 98, '#147998');
      box(keyX, y - 6 + press * 13, w * .25, feed ? 84 : 94, ice);
      label('[ ↵ ENTER ]', keyX, y - 6 + press * 13, feed ? 32 : 36, w * .226, '#052041', true);
      if (showTimer) {
        const timer = String(cfg.timer || '0.300 s');
        const u = ramp(p, .35, .83);
        const display = u === 1 ? timer : timer.replace(/\d+(\.\d+)?/, n => (Number(n) * u).toFixed(3));
        const cy = y + (feed ? H * .108 : (tall ? H * .146 : 222));
        neon(ice, 24, () => label(display, mid, cy, feed ? 128 : (tall ? 146 : 175), w * .9, white, true));
        for (let i = 0; i <= 60; i++) {
          const x = mid + (i / 60 - .5) * w * .75;
          const top = cy + (feed ? 74 : (tall ? 88 : 106));
          stroke([x, top], [x, top + (i % 5 ? 8 : 21)], i <= u * 60 ? ice : '#385177', 3);
        }
      }
      ensemble();
    }

    // Diagram coordinates occupy a 1000 × 650 design plane separate from the guide.
    function shatter() {
      const source = cfg.source_text || '为什么天空是蓝色的';
      const parts = cfg.tokens?.length ? cfg.tokens :
        (source === '为什么天空是蓝色的' ? ['为什么', '天空', '是', '蓝色', '的'] : Array.from(source));
      const words = parts.map(v => v.text ?? v);
      const n = words.length, stride = 970 / n;
      ctx.font = 'bold 78px "Microsoft YaHei", sans-serif';
      const widths = words.map(s => ctx.measureText(s).width);
      const total = widths.reduce((a, b) => a + b, 0);
      const scale = Math.min(1, 908 / (total || 1));
      let left = 500 - total * scale / 2;
      const scan = ramp(p, .12, .38);
      if (words.join('') !== source && p < .12) {
        label(source, 500, 315, 78, 908);
        return;
      }
      words.forEach((word, i) => {
        const w = widths[i] * scale;
        const start = left + w / 2;
        left += w;
        const u = C.easeInOut(ramp(p, .12 + .26 * start / 1000, .41 + .26 * start / 1000));
        const x = mix(start, 15 + stride * (i + .5), u);
        const y = 315 + u * ((i % 2 ? 120 : -120) + 12 * Math.sin(t * 2 + i));
        const ink = parts[i].color || spectrum[i % 6];
        if (u) {
          ctx.globalAlpha = u;
          stroke([start, 315], [x, y], ink, 2);
          ellipse(start, 315, 5, 5, ink);
          neon(ink, 13 + beat * 12, () => box(x, y, stride * .91, 138, '#091932', ink));
          const id = parts[i].id ?? (18422 + i * 30686) % 100000;
          label('#' + String(id).replace(/^#/, ''), x, y + 105, 32 + beat * 4, stride * .91, ink, true);
          ctx.globalAlpha = 1;
        }
        label(word, x, y, mix(78 * scale, 55, u), mix(w + 1, stride * .8, u), u ? ink : white);
      });
      if (scan > 0 && scan < 1) {
        const x = scan * 1000;
        bloom(x, 315, 125, ice, .6);
        neon(ice, 20, () => stroke([x, 125], [x, 505], ice, 6));
      }
    }

    function galaxy() {
      const hero = cfg.hero_token || '天空';
      const stars = cfg.concepts?.length ? cfg.concepts : [
        {label: hero, x: .25, y: .04, z: .2, cluster: 1},
        {label: '蓝色', x: .65, y: .48, z: .23, cluster: 1},
        {label: '云', x: .08, y: .77, z: -.1, cluster: 1},
        {label: '散射', x: .8, y: -.29, z: -.1, cluster: 1},
        {label: '苹果', x: -.85, y: .39, z: .25, cluster: 2},
        {label: '代码', x: -.65, y: -.46, z: -.19, cluster: 2}
      ];
      const target = stars.find(s => s.label === hero) || {x: .15, y: 0, z: 0, cluster: stars[0].cluster};
      const norm = Math.max(1, ...stars.map(s => Math.hypot(s.x, s.y, s.z)));
      const angle = -.42 + .86 * p;
      const c = Math.cos(angle), s = Math.sin(angle);
      function project(x, y, z) {
        const depth = z * c - x * s;
        const f = 1 / (1 - .22 * (depth * .9 + y * .435));
        return [500 + (x * c + z * s) * f * 338, 280 - (y * .9 - depth * .435) * f * 214];
      }
      const point = a => project(a.x / norm, a.y / norm, a.z / norm);
      for (let i = -6; i <= 6; i++) {
        const v = i / 6;
        stroke(project(v, -.52, -1), project(v, -.52, 1), '#70acff54');
        stroke(project(-1, -.52, v), project(1, -.52, v), '#70acff54');
      }
      [[1, 0, 0], [0, 1, 0], [0, 0, 1]].forEach((v, i) => {
        const end = project(...v);
        stroke(project(...v.map(x => -x)), end, '#8fb6cb99', 2);
        label('XYZ'[i], end[0] + (i === 1 ? -32 : 0), end[1] - 19, 23, 33, muted, true);
      });
      for (let i = 0; i < 170; i++) {
        const a = project(seed(i) * 2 - 1, seed(i + 170) * 1.6 - .8, seed(i + 340) * 2 - 1);
        const r = 2 + Math.sin(i + t * 4);
        ellipse(...a, r, r, muted);
      }
      const [tx, ty] = point(target);
      const heroInk = target.accent || gold;
      const u = C.easeOut(ramp(p, .04, .59));
      const flight = q => [mix(50, tx, q), mix(495, ty, q) - 135 * Math.sin(q * Math.PI)];
      for (let i = 1; i <= 32; i++)
        stroke(flight(u * (i - 1) / 32), flight(u * i / 32), ice, i / 9);
      for (const star of stars) {
        if (star === target) continue;
        const [x, y] = point(star);
        const near = star.cluster === target.cluster;
        const ink = star.accent || (near ? ice : spectrum[1]);
        if (near) {
          ctx.globalAlpha = ramp(p, .38, .6);
          neon(ink, 12, () => stroke([tx, ty], [x, y], ink, 3 + beat));
          ctx.globalAlpha = 1;
        }
        bloom(x, y, 53, ink, .74);
        ellipse(x, y, 10, 10, ink);
        label(star.label, x, y - 32, 32, 130);
      }
      const [x, y] = flight(u);
      neon(heroInk, 22, () => box(x, y, 134, 66, '#281d19', heroInk));
      label(hero, x, y, 40, 119, heroInk);
      ctx.globalAlpha = ramp(p, .42, .64);
      box(145, 53, 221, 52, '#091932', ice);
      label('cos = 0.94', 145, 53, 31, 203, ice, true);
      ctx.globalAlpha = 1;
      box(500, 600, 810, 72, '#091932', '#477496', 36);
      label('[' + (.82 * u).toFixed(2) + ', -' + (.41 * u).toFixed(2) +
        ', +' + (.94 * u).toFixed(2) + ', ... × 12,288D]', 500, 600, 33, 780, ice, true);
    }

    function attention() {
      const words = cfg.tokens?.length ? cfg.tokens : ['为什么', '天空', '是', '蓝色', '的', '？'];
      const links = cfg.links || [{from: 0, to: 4, weight: .16}, {from: 1, to: 3, weight: .89},
        {from: 2, to: 5, weight: .23}, {from: 0, to: 1, weight: .72}];
      const n = words.length, step = 970 / n, cell = 176 / n;
      const pos = i => [15 + (i + .5) * step, 500 + Math.sin(Math.PI * (i + .5) / n) * 43];
      const index = a => typeof a === 'number' ? a : words.indexOf(a);
      box(874, 117, 200, 200, '#071029', '#35679a');
      for (let i = 0; i < n * n; i++) {
        ctx.globalAlpha = .14 + seed(i) * .24;
        box(786 + (i % n + .5) * cell, 29 + (Math.floor(i / n) + .5) * cell,
          cell * .84, cell * .84, ice, null, 3);
      }
      ctx.globalAlpha = 1;
      links.forEach(({from, to, weight}, i) => {
        const a = index(from), b = index(to);
        if (Math.min(a, b) < 0 || Math.max(a, b) >= n) return;
        const u = ramp(p, .06 + i * .54 / links.length, .29 + i * .54 / links.length);
        const strong = weight >= .7, ink = strong ? gold : ice;
        const A = pos(a), B = pos(b);
        const ctrl = [(A[0] + B[0]) / 2, 270 - Math.min(450, Math.abs(a - b) * 109 + i * 38)];
        const at = q => A.map((v, j) => mix(mix(v, ctrl[j], q), mix(ctrl[j], B[j], q), q));
        ctx.globalAlpha = u * (strong ? 1 : .34);
        box(786 + (b + .5) * cell, 29 + (a + .5) * cell, cell * .88, cell * .88, ink, null, 3);
        neon(ink, strong ? 20 : 0, () => {
          stroke(A, B, ink, strong ? 7 + beat * 3 : 2, ctrl);
          ellipse(...at(frac(t * .86 + i * .32)), strong ? 11 : 5, strong ? 11 : 5, white);
        });
        if (strong) {
          const [x, y] = at(.5);
          box(x, y, 122, 56, '#241d17', gold, 28);
          label(Number(weight).toFixed(2), x, y, 34, 105, gold, true);
        }
        ctx.globalAlpha = 1;
      });
      words.forEach((word, i) => {
        const xy = pos(i);
        box(...xy, step * .9, 90, '#0c2342', ice);
        label(word.text ?? word, ...xy, 42, step * .81);
      });
    }

    function sampling() {
      const rows = cfg.candidates?.length ? cfg.candidates : [
        {word: '瑞利散射', prob: .784, selected: true}, {word: '折射', prob: .131},
        {word: '反射', prob: .062}, {word: '其他', prob: .023}
      ];
      const norm = rows.some(v => v.prob > 1) ? 100 : 1;
      const u = ramp(p, .05, .55);
      const pitch = 425 / rows.length;
      const list = rows.map((v, i) => ({
        ...v, value: mix(.47 + .37 * Math.sin(i * 2 + u * 12), v.prob / norm, u) * unit(u * 6)
      }));
      list.sort((a, b) => b.value - a.value);
      list.forEach(({word, value, selected}, i) => {
        const y = 20 + pitch * (i + .5), h = Math.min(54, pitch * .55);
        const win = selected && u === 1, ink = win ? gold : ice;
        const w = 541 * unit(value);
        label(word, 121, y, h * .76, 218, win ? gold : white);
        box(515, y, 550, h, '#142d4e');
        if (w > 0) neon(ink, win ? 26 : 8, () => box(244 + w / 2, y, w, Math.max(1, h - 4), ink));
        label((value * 100).toFixed(1) + '%' + (win ? ' ✓' : ''), 894, y, h * .72, 190, ink, true);
        if (win && p < .78) {
          const k = ramp(p, .55, .78);
          bloom(244 + w, y, 154 * (1 - k), white, 1 - k);
          ctx.globalAlpha = 1 - k;
          ellipse(244 + w, y, 131 * k, 131 * k, gold, 4);
          ctx.globalAlpha = 1;
        }
      });
      const reply = Array.from(cfg.output_text || '天空是蓝色的，主要是因为瑞利散射。');
      const q = ramp(p, .56, .92);
      box(500, 548, 965, 158, '#07172e', '#487095', 28);
      label('OUTPUT', 118, 509, 28, 150, muted, true);
      if (q === 1) label('0.300 s · DONE', 814, 509, 30, 310, ice, true);
      label(reply.slice(0, Math.floor(q * reply.length)).join('') + (q < 1 ? '▏' : ''),
        500, 571, 44, 895);
    }

    function lesson(step, draw) {
      const x = guide && !tall ? W * .35 : mid;
      const badgeY = H * (feed ? .162 : (tall ? .119 : .088));
      const y = H * (guide && feed ? .348 : (guide && tall ? .337 : .469));
      const scale = Math.min((guide && !tall ? W * .62 : W * (feed ? .88 : .91)) / 1000,
        H * (guide && feed ? .305 : (guide && tall ? .36 : .66)) / 650);
      box(x, badgeY, 690, 68, '#0c1e38', '#447e9b', 34);
      label(cfg.step || step, x, badgeY, 32, 644, ice, true);
      ctx.save();
      ctx.translate(x - 500 * scale, y - 325 * scale);
      ctx.scale(scale, scale);
      draw();
      ctx.restore();
      if (guide) portrait(guide, tall ? mid : W * .824, H * (feed ? .716 : .812), tall ? W * .66 : W * .298,
        H * (feed ? .198 : (tall ? .241 : .68)), ice, 0);
      const scrimTop = H * (feed ? .70 : .81);
      const scrim = ctx.createLinearGradient(0, scrimTop, 0, H);
      scrim.addColorStop(0, 'transparent');
      scrim.addColorStop(.45, '#020512e8');
      scrim.addColorStop(1, '#020512f2');
      ctx.fillStyle = scrim;
      ctx.fillRect(0, scrimTop, W, H - scrimTop);
      label(cfg.caption || '', mid, H * (feed ? .768 : .91), feed ? 58 : 68, W * (feed ? .84 : .90));
    }

    ctx.save();
    backdrop();
    switch (cfg.layout) {
      case 'enter_hook':
      case 'micro_poster': hook(); break;
      case 'token_shatter': lesson('STEP 01 // TOKENIZATION', shatter); break;
      case 'embedding_galaxy': lesson('STEP 02 // EMBEDDING · 12,288D', galaxy); break;
      case 'attention_web': lesson('STEP 03 // SELF-ATTENTION', attention); break;
      case 'softmax_slot': lesson('STEP 04 // PROBABILITY SAMPLING', sampling); break;
      case 'storm_finale':
        ensemble();
        label(cfg.headline || '从【一个问题】到一个答案', mid, H * (feed ? .168 : (tall ? .124 : .105)), feed ? 76 : 87, W * (feed ? .84 : .90));
        label(cfg.sub || '', mid, H * (feed ? .768 : .91), feed ? 50 : 61, W * (feed ? .84 : .90));
        break;
    }
    ctx.restore();
  }

  global.CineLlmMicro = { render, pulse, drawHighlightedLine };
})(window);
