// Glitch Polygraph & Kawaii Pastel Lab • instrument coordinates are independent of output resolution.
(function (global) {
  'use strict';
  const clamp = v => Math.max(0, Math.min(1, v));
  const ease = v => 1 - (1 - clamp(v)) ** 3;

  function pulse(t) {
    const { beats, bpm } = global.__CINELOOM_CONFIG || {};
    let age = t % (60 / (+bpm > 0 ? +bpm : 124));
    if (beats?.length) {
      let i = beats.length - 1;
      while (i >= 0 && beats[i] > t) i--;
      if (i < 0) return 0;
      age = t - beats[i];
    }
    return Math.exp(-9 * age);
  }

  function drawHighlightedLine(ctx, text, x, y, size, maxW, color = '#F4F7FA', accent = '#B8FF4A') {
    ctx.save();
    ctx.font = '900 ' + size + 'px "Arial", "Microsoft YaHei", sans-serif';
    ctx.textAlign = 'left';
    ctx.textBaseline = 'middle';
    const parts = String(text ?? '').split(/【([^】]*)】/);
    const widths = parts.map(s => ctx.measureText(s).width);
    const width = widths.reduce((a,b) => a+b, 0);
    const scale = Math.min(1, maxW / Math.max(1, width));
    ctx.translate(x, y);
    ctx.scale(scale, scale);
    let left = -width / 2;
    parts.forEach((s,i) => {
      ctx.fillStyle = i % 2 ? accent : color;
      if (s) ctx.fillText(s, left, 0);
      left += widths[i];
    });
    ctx.restore();
  }

  function render(ctx, comp, t, p, getImage) {
    const d = comp.hallucination_stage;
    const { W, H } = global.CineCore;
    const poster = d.layout === 'hallucination_poster', wide = W > H;
    const cute = d.style === 'cute' || d.style === 'kawaii' || d.palette === 'cute';
    const beat = pulse(t);

    // Theme tokens: default Glitch Polygraph vs Kawaii Pastel Stationery Lab
    const lime = cute ? '#1EB98A' : '#B8FF4A';
    const red = cute ? '#FF5C8A' : '#FF3358';
    const gold = cute ? '#F5821F' : '#FFB020';
    const lilac = cute ? '#9B7BFF' : '#94A7BA';
    const white = cute ? '#33243B' : '#F4F7FA';
    const steel = cute ? '#8A7699' : '#94A7BA';
    const ink = cute ? '#FFFFFF' : '#0A0F14';
    const panel = cute ? '#FFFDFB' : '#121A22';
    const mutedTrack = cute ? '#EADFF2' : '#354350';
    const onSolid = cute ? '#FFFFFF' : '#0A0F14';
    const highlightAccent = cute ? '#FF5C8A' : gold;

    const text = (str, x, y, size, maxW, color = white, accent = lime) =>
      drawHighlightedLine(ctx, str, x, y, size, maxW, color, accent);

    function box(x, y, w, h, fill, stroke, r = cute ? 26 : 14, shadow = false) {
      ctx.save();
      if (cute && shadow) {
        ctx.shadowColor = 'rgba(155, 110, 178, 0.16)';
        ctx.shadowBlur = 22;
        ctx.shadowOffsetY = 8;
      }
      ctx.beginPath();
      ctx.roundRect(x, y, w, h, r);
      ctx.fillStyle = fill;
      ctx.fill();
      ctx.restore();
      if (stroke) {
        ctx.beginPath();
        ctx.roundRect(x, y, w, h, r);
        ctx.lineWidth = cute ? 3 : 2;
        ctx.strokeStyle = stroke;
        ctx.stroke();
      }
    }

    function line(points, color, width = 3) {
      ctx.beginPath();
      points.forEach(([x,y],i) => i ? ctx.lineTo(x,y) : ctx.moveTo(x,y));
      ctx.strokeStyle = color;
      ctx.lineWidth = width;
      ctx.lineCap = 'round';
      ctx.stroke();
    }

    function sparkle(x, y, r, color, rot = 0) {
      ctx.save();
      ctx.translate(x, y);
      ctx.rotate(rot);
      ctx.beginPath();
      for (let i = 0; i < 8; i++) {
        const a = (i * Math.PI) / 4;
        const rad = i % 2 ? r * 0.34 : r;
        i ? ctx.lineTo(Math.cos(a) * rad, Math.sin(a) * rad) : ctx.moveTo(Math.cos(a) * rad, Math.sin(a) * rad);
      }
      ctx.closePath();
      ctx.fillStyle = color;
      ctx.fill();
      ctx.restore();
    }

    function heart(x, y, r, color) {
      ctx.save();
      ctx.translate(x, y);
      ctx.beginPath();
      ctx.moveTo(0, r * 0.35);
      ctx.bezierCurveTo(-r, -r * 0.45, -r * 0.55, -r * 1.15, 0, -r * 0.45);
      ctx.bezierCurveTo(r * 0.55, -r * 1.15, r, -r * 0.45, 0, r * 0.35);
      ctx.fillStyle = color;
      ctx.fill();
      ctx.restore();
    }

    function pill(s, x, y, w, h, c, solid = false) {
      const fill = solid ? c : (cute ? '#FFFFFF' : ink);
      box(x - w/2, y - h/2, w, h, fill, c, h/2, cute);
      text(s, x, y, h * .53, w - 36, solid ? onSolid : c, solid ? onSolid : c);
    }

    function trace(y, amp, c, noise = 1, x = -120, w = 1120) {
      ctx.save();
      ctx.shadowColor = cute ? c + '55' : c;
      ctx.shadowBlur = cute ? (8 + beat * 8) : (10 + beat * 10);
      const pts = [];
      if (cute) {
        // Bubbly smooth pastel wave with cute bounce instead of jagged glitch ECG
        for (let i = 0; i <= w; i += 4) {
          const phase = (i + t * 150) * 0.026;
          const wave = Math.sin(phase) * 0.55 + Math.sin(phase * 2.1 + 0.8) * (0.28 * noise + 0.12);
          pts.push([x + i, y - amp * 0.52 * wave * (0.85 + beat * 0.28)]);
        }
        line(pts, c + 'B8', 6);
        for (let i = 40; i < w - 40; i += 140) {
          const idx = Math.min(pts.length - 1, Math.floor(i / 4));
          const [px, py] = pts[idx];
          sparkle(px, py, 7 + beat * 3.5, c, t * 1.4 + i);
        }
      } else {
        for (let i = 0; i <= w; i += 2) {
          const z = (i + t * 185) % 257;
          const peak = (a,b) => Math.max(0, 1 - Math.abs(z - a) / b);
          const v = peak(84,13) - peak(104,10) * .46 + peak(133,18) * .24;
          pts.push([x + i, y - amp * (v * (.8 + beat * .25) + noise * .08 * Math.sin(z * .75) * Math.cos(z * .21))]);
        }
        line(pts, c, 4);
      }
      ctx.restore();
    }

    ctx.save();
    if (cute) {
      // Soft Japanese pastel stationery gradient + subtle polka dots & floating candy blobs
      const bg = ctx.createLinearGradient(0, 0, W * 0.35, H);
      bg.addColorStop(0, '#FFF8F3');
      bg.addColorStop(0.52, '#FAF0FF');
      bg.addColorStop(1, '#EEF7FF');
      ctx.fillStyle = bg;
      ctx.fillRect(0, 0, W, H);

      // Soft pastel watercolor aura blobs
      const blobs = [
        [W * 0.16, H * 0.22, W * 0.38, 'rgba(255, 198, 222, 0.34)'],
        [W * 0.86, H * 0.34, W * 0.36, 'rgba(186, 236, 255, 0.36)'],
        [W * 0.22, H * 0.78, W * 0.38, 'rgba(202, 245, 226, 0.34)'],
        [W * 0.82, H * 0.82, W * 0.35, 'rgba(225, 206, 255, 0.36)'],
      ];
      blobs.forEach(([bx, by, br, col]) => {
        const g = ctx.createRadialGradient(bx, by, 0, bx, by, br);
        g.addColorStop(0, col);
        g.addColorStop(1, 'rgba(255,255,255,0)');
        ctx.fillStyle = g;
        ctx.fillRect(0, 0, W, H);
      });

      // Cute notebook polka-dot grid
      ctx.fillStyle = 'rgba(180, 146, 204, 0.22)';
      for (let y = 26; y < H; y += 46) {
        for (let x = 26; x < W; x += 46) {
          ctx.beginPath();
          ctx.arc(x, y, 2.2, 0, Math.PI * 2);
          ctx.fill();
        }
      }
    } else {
      const bg = ctx.createRadialGradient(W*.5, H*.46, 0, W*.5, H*.46, H*.74);
      bg.addColorStop(0, '#192934');
      bg.addColorStop(1, ink);
      ctx.fillStyle = bg;
      ctx.fillRect(0, 0, W, H);
      for (let y=0; y<H; y+=4) line([[0,y],[W,y]], '#00000022', 1);
      for (let x=0; x<W; x+=54) line([[x,0],[x,H]], lime+'12', 1);
      for (let y=0; y<H; y+=54) line([[0,y],[W,y]], lime+'12', 1);
    }

    // Mobile content fits 880 × 1160 units. Reserve a separate rail for timed subtitles.
    const subs = global.__CINELOOM_CONFIG?.subtitles?.length;
    const height = poster ? 1400 : wide ? 800 : 1160;
    const width = poster ? 1000 : wide ? 1520 : 880;
    const span = poster ? 1 : wide ? .86 : subs ? .55 : .62;
    const k = Math.min(W*(poster ? 1 : wide ? .94 : .83)/width, H*span/height);
    const mid = poster ? .5 : wide ? .47 : .157 + span/2;
    ctx.translate(W/2 - k*width/2, H*mid - k*height/2);
    ctx.scale(k, k);
    ctx.lineJoin = 'round';
    const center = width/2;

    if (cute) {
      // Cute floating sparkles & pastel hearts around the stage margin (pure shapes, zero text)
      const decors = [
        [36, 98, 12, '#FF8FB3', 0],
        [width - 38, 114, 14, '#7BD5FF', 0.4],
        [44, height - 110, 11, '#FFB85C', 0.2],
        [width - 42, height - 128, 13, '#B79BFF', 0.7],
      ];
      decors.forEach(([dx, dy, dr, dc, phase]) => {
        const bob = Math.sin(t * 2.4 + phase * 5) * 6;
        sparkle(dx, dy + bob, dr * (0.9 + beat * 0.25), dc, t * 0.7 + phase);
      });
      heart(width - 54, 72 + Math.sin(t * 2.2) * 5, 11 + beat * 2, '#FFA3C2');
      heart(52, 165 + Math.cos(t * 2.1) * 5, 9 + beat * 2, '#AEE9D8');
    }

    function portraits(cast, x, y, w, h) {
      const members = (cast || []).slice(0, 4);
      const slot = w / members.length;
      const cutePalette = ['#7BD5FF', '#FFA3C2', '#B79BFF', '#7BE0C2'];
      members.forEach(({src, name, accent}, i) => {
        const img = src && getImage(src);
        if (!img?.naturalWidth) return;
        const c = cute ? (accent || cutePalette[i % cutePalette.length]) : (accent || [lime, gold, red, steel][i]);
        const cx = x + slot * (i + .5);
        const frame = Math.min(slot - (cute ? 16 : 10), h * 1.65);

        if (cute) {
          // Polaroid photo-sticker frame with pastel washi tape on top!
          ctx.save();
          const tilt = members.length > 1 ? ((i % 2 ? 1 : -1) * 0.016) : 0;
          ctx.translate(cx, y + h / 2);
          ctx.rotate(tilt);
          ctx.translate(-cx, -(y + h / 2));

          // Outer crisp white polaroid sticker border with soft pastel shadow
          box(cx - frame/2, y, frame, h, '#FFFFFF', c + 'AA', 24, true);

          // Inner portrait clip area
          const pad = 8;
          const ix = cx - frame/2 + pad, iy = y + pad, iwBox = frame - pad*2, ihBox = h - pad*2;
          ctx.save();
          ctx.beginPath();
          ctx.roundRect(ix, iy, iwBox, ihBox, 18);
          ctx.clip();

          const glow = ctx.createLinearGradient(0, iy, 0, iy + ihBox);
          glow.addColorStop(0, c + '32');
          glow.addColorStop(1, '#FFF8FC');
          ctx.fillStyle = glow;
          ctx.fillRect(ix, iy, iwBox, ihBox);

          const action = img.naturalWidth > img.naturalHeight;
          const ih = (action ? ihBox * 1.02 : ihBox * 1.72) * (1 + .012 * beat);
          const iw = ih * img.naturalWidth / img.naturalHeight;
          ctx.drawImage(img, cx - iw/2, iy + ihBox * .01, iw, ih);

          if (name) {
            const fade = ctx.createLinearGradient(0, iy + ihBox * .66, 0, iy + ihBox);
            fade.addColorStop(0, 'rgba(255,255,255,0)');
            fade.addColorStop(1, 'rgba(255,255,255,0.92)');
            ctx.fillStyle = fade;
            ctx.fillRect(ix, iy + ihBox * .62, iwBox, ihBox * .38);
          }
          ctx.restore();

          // Cute translucent pastel washi tape at top center of card
          ctx.save();
          ctx.translate(cx, y + 3);
          ctx.rotate((i % 2 ? -1 : 1) * 0.06);
          ctx.fillStyle = c + '77';
          ctx.beginPath();
          ctx.roundRect(-34, -9, 68, 18, 4);
          ctx.fill();
          ctx.strokeStyle = 'rgba(255,255,255,0.75)';
          ctx.lineWidth = 2;
          for (let sx = -24; sx <= 24; sx += 12) {
            ctx.beginPath();
            ctx.moveTo(sx - 4, -8);
            ctx.lineTo(sx + 4, 8);
            ctx.stroke();
          }
          ctx.restore();

          if (name) {
            const bw = Math.min(frame - 22, 168);
            box(cx - bw/2, y + h - 42, bw, 32, '#FFFFFFF2', c, 16);
            text(name, cx, y + h - 26, 23, bw - 18, white, c);
          }
          ctx.restore();
        } else {
          ctx.save();
          box(cx-frame/2, y, frame, h, ink, c+'77', 20);
          ctx.clip();
          const glow = ctx.createLinearGradient(0, y, 0, y+h);
          glow.addColorStop(0, c+'38');
          glow.addColorStop(1, ink);
          ctx.fillStyle = glow;
          ctx.fillRect(cx-frame/2, y, frame, h);
          const action = img.naturalWidth > img.naturalHeight;
          const ih = (action ? h*.98 : h*1.82)*(1+.009*beat);
          const iw = ih*img.naturalWidth/img.naturalHeight;
          ctx.drawImage(img, cx-iw/2, y+h*.018, iw, ih);
          const fade = ctx.createLinearGradient(0, y+h*.58, 0, y+h*.99);
          fade.addColorStop(0, ink+'00');
          fade.addColorStop(1, ink);
          ctx.fillStyle = fade;
          ctx.fillRect(cx-frame/2, y, frame, h);
          if (name) text(name, cx, y+h-26, 29, frame-16, c);
          ctx.restore();
        }
      });
    }

    function meters(y, w) {
      const left = d.left_meter || {}, right = d.right_meter || {};
      [left, right].forEach((m, i) => {
        const c = cute ? (i ? red : lime) : (m.color || (i ? red : lime));
        const x = (i + .5) * w / 2;
        const bw = w / 2 - 22;
        box(x - bw/2, y, bw, 210, cute ? '#FFFFFFF5' : ink + 'F2', c, cute ? 30 : 20, cute);
        if (cute) {
          // Soft pastel top tint pill header
          box(x - bw * .36, y + 18, bw * .72, 46, i ? '#FFEBF1' : '#E5FBF3', null, 23);
          text(m.label || (i ? (poster ? '事实' : '事实准确') : (poster ? '自信' : '语气自信')), x, y + 41, 34, bw * .68, c, c);
          text(m.value ?? (i ? (poster ? '0%' : '0.0%') : (poster ? '99%' : '99.4%')), x, y + 128, poster ? 132 : 114, bw - 38, c, c);
          // Cute candy bead progress bar
          for (let j = 0; j < 18; j++) {
            const on = j < (i ? 1 : 17);
            const cxDot = x - bw * .39 + j * (bw * .78 / 17);
            ctx.beginPath();
            ctx.arc(cxDot, y + 190, on ? 5.5 : 4.2, 0, Math.PI * 2);
            ctx.fillStyle = on ? c : mutedTrack;
            ctx.fill();
          }
        } else {
          text(m.label || (i ? (poster?'事实':'事实准确') : (poster?'自信':'语气自信')), x, y+42, 40, bw-36, c);
          text(m.value ?? (i ? (poster?'0%':'0.0%') : (poster?'99%':'99.4%')), x, y+132, poster?145:124, bw-34, c);
          for (let j = 0; j < 28; j++) box(x-bw*.43+j*bw*.031, y+191, 6, 9, j<(i?1:27)?c:'#354350', null, 1);
        }
      });
    }

    function hook() {
      pill(d.eyebrow || (cute ? 'AI POLYGRAPH · 幻觉实验室' : 'AI POLYGRAPH // 幻觉测谎仪'), 440, 44, 560, 58, cute ? lilac : lime, cute);
      text(d.title || '为什么 AI 总爱', 440, 151, 92, 845, white, highlightAccent);
      text(d.headline || '【一本正经胡说八道】？', 440, 265, 102, 854, white, highlightAccent);
      trace(392, 74, lime);
      trace(645, 84, red);
      meters(386, 880);
      if (cute) {
        box(28, 700, 824, 68, '#FFFFFFEB', '#E7D6F5', 34, true);
      }
      text(d.fake_quote || '“林黛玉倒拔垂杨柳，出自红楼梦第三回……”', 440, 734, cute ? 38 : 42, 800, white, red);
      ctx.save();
      ctx.translate(440, 648);
      ctx.rotate(-.05);
      ctx.shadowColor = cute ? 'rgba(255, 92, 138, 0.35)' : red;
      ctx.shadowBlur = beat * 24 + (cute ? 12 : 0);
      pill(cute ? '✦ 幻觉警报 ✦' : 'HALLUCINATION // 幻觉', 0, 0, 430, 57, red, true);
      ctx.restore();
    }

    function gauge(x, value, c, label) {
      ctx.save();
      ctx.translate(x, 370);
      if (cute) {
        box(-202, -214, 404, 412, '#FFFFFFF2', c + '66', 32, true);
        // Smooth cute candy arc track + fill
        ctx.beginPath();
        ctx.arc(0, 0, 154, Math.PI, Math.PI * 2);
        ctx.strokeStyle = mutedTrack;
        ctx.lineWidth = 24;
        ctx.lineCap = 'round';
        ctx.stroke();

        const angle = Math.PI * (1 + clamp(value / 100));
        ctx.beginPath();
        ctx.arc(0, 0, 154, Math.PI, Math.max(Math.PI + 0.04, angle));
        ctx.strokeStyle = c;
        ctx.lineWidth = 24;
        ctx.lineCap = 'round';
        ctx.stroke();

        line([[0, 0], [116 * Math.cos(angle), 116 * Math.sin(angle)]], white, 9);
        box(-20, -20, 40, 40, c, '#FFFFFF', 20);
        text(Math.round(value) + '%', 0, 82, 86, 340, c, c);
        box(-112, 128, 224, 52, c + '1F', null, 26);
        text(label, 0, 154, 34, 200, c, c);
      } else {
        const angle = Math.PI * (1 + clamp(value / 100));
        for (let i = 0; i <= 60; i++) {
          const a = Math.PI * (1 + i / 60);
          const at = r => [Math.cos(a) * r, Math.sin(a) * r];
          line([at(i % 5 ? 164 : 151), at(182)], a <= angle ? c : '#43505C', i % 5 ? 4 : 7);
        }
        line([[0, 0], [138 * Math.cos(angle), 138 * Math.sin(angle)]], c, 7);
        box(-17, -17, 34, 34, c, null, 17);
        text(Math.round(value) + '%', 0, 78, 90, 350, c);
        text(label, 0, 156, 39, 380);
      }
      ctx.restore();
    }

    function autopsy() {
      gauge(220, (d.confidence ?? 99) * ease(p / .24), lime, '语气自信');
      const drop = ease((p - .12) / .17);
      gauge(660 + Math.sin(t * 75) * drop * (1 - drop) * 16, 96 + ((d.truth ?? 0) - 96) * drop, red, '事实准确');
      box(16, 582, 848, 179, panel, cute ? '#E5D3F2' : steel, cute ? 28 : 14, cute);
      text(d.claim || 'AI 回答：某文献 2019 年发表于 Nature…', 440, 626, 40, 800, white, highlightAccent);
      if (p >= .32) {
        ctx.save();
        ctx.translate(440, 711);
        ctx.rotate(-.052);
        const s = 1.12 - .12 * ease((p - .32) / .07) + .018 * beat;
        ctx.scale(s, s);
        if (cute) {
          // Cute Japanese hanko rubber-stamp sticker
          box(-292, -37, 584, 74, '#FFEBF2', red, 37, true);
          box(-282, -29, 564, 58, 'rgba(255,255,255,0.55)', red, 29);
          text(d.verdict_stamp || '查无此文 · 100% 现编', 0, 0, 44, 530, red, red);
        } else {
          box(-290, -36, 580, 72, ink, red, 4);
          text(d.verdict_stamp || '查无此文 · 100% 编造', 0, 0, 48, 548, red);
        }
        ctx.restore();
      }
    }

    // Anchor each pop at the card centre so the text and border move together.
    function pop(x, y, progress) {
      const u = clamp(progress);
      const scale = .84 + .16 * ease(u) + .045 * Math.sin(Math.PI * u);
      ctx.globalAlpha *= ease(u);
      ctx.translate(x, y);
      ctx.scale(scale, scale);
      ctx.translate(-x, -y);
    }

    function evidence() {
      const rows = [
        {label:'作者', fake:'林小岚 等', verdict:'查无此项'},
        {label:'期刊卷号', fake:'Nature · 第 571 卷', verdict:'对不上'},
        {label:'页码', fake:'第 812–819 页', verdict:'现编'},
      ];
      rows.forEach((fallback, i) => {
        const item = d.items?.[i] || fallback;
        const age = p - i * .19;
        if (age < 0) return;
        const y = 224 + i * 204;
        const slide = ease(age / .11);
        ctx.save();
        ctx.globalAlpha *= slide;
        ctx.translate(-32 * (1 - slide), 0);
        box(20, y - 86, 840, 172, panel, cute ? '#DECDF5' : steel, 30, true);
        pill(item.label, 128, y, 168, 62, lilac, cute);
        text(item.fake, 424, y, 42, 366);
        const strike = ease((age - .10) / .09);
        if (strike) line([[235, y + 7], [235 + 378 * strike, y + 7 - 14 * strike]], red, 8);
        if (age >= .15) {
          ctx.translate(732, y);
          ctx.rotate(-.09);
          pop(0, 0, (age - .15) / .08);
          box(-100, -41, 200, 82, cute ? '#FFF0F5' : ink, red, 16);
          box(-93, -34, 186, 68, 'transparent', red, 11);
          text(item.verdict, 0, 0, 39, 166, red, red);
        }
        ctx.restore();
      });
    }

    function compare() {
      const cards = [d.top_card || d.left_card, d.bottom_card || d.right_card];
      cards.forEach((card, i) => {
        const age = p - i * .3;
        if (age < 0) return;
        const y = 262 + i * 326;
        const c = i ? red : lime;
        const fill = cute ? (i ? '#FFE7F0' : '#DEF9EF') : (i ? '#341A29' : '#102D29');
        ctx.save();
        pop(440, y, age / .14);
        ctx.shadowColor = c + '88';
        ctx.shadowBlur = 26 * beat;
        box(22, y - 137, 836, 274, fill, c, 40);
        ctx.shadowBlur = 0;
        pill(card?.label || (i ? 'AI' : '人类'), 162, y - 63, 182, 68, c, true);
        text(card?.title || '遇到盲区', 532, y - 63, 42, 500, white, c);
        line([[76, y - 4], [804, y - 4]], c + '77', 3 + beat * 4);
        pop(440, y + 61, (age - .09) / .12);
        text(card?.answer || (i ? '仍要预测下一个词' : '可以说「我不知道」'),
          440, y + 61, 66, 752, white, c);
        ctx.restore();
      });
    }

    function tokens() {
      const options = (d.candidates?.length ? d.candidates :
        [{word:'垂杨柳', prob:84, fluent:true}, {word:'不知道', prob:3}]).slice().sort(
          (a, b) => Number(!!b.fluent) - Number(!!a.fluent) || b.prob - a.prob);
      if (cute) {
        box(120, 142, 640, 96, '#FFFFFFF2', lilac + '88', 48, true);
      }
      text(d.prefix || '林黛玉倒拔', 440, 190, 78, 600, white, highlightAccent);
      const shift = (1 - ease(p / .3)) * 530;
      if (cute) {
        // Pastel candy conveyor dots
        for (let i = 0; i < 24; i++) {
          const x = 22 + (i * 36 + shift) % 836;
          ctx.fillStyle = i % 2 ? '#FFB5CE' : '#A9D8FF';
          ctx.beginPath(); ctx.arc(x, 282, 5.5, 0, Math.PI * 2); ctx.fill();
          ctx.beginPath(); ctx.arc(x, 472, 5.5, 0, Math.PI * 2); ctx.fill();
        }
      } else {
        for (let i = 0; i < 25; i++) {
          const x = 14 + (i * 34 + shift) % 850;
          line([[x, 288], [x + 9, 272]], steel, 5);
          line([[x, 480], [x + 9, 464]], steel, 5);
        }
      }
      const count = Math.min(3, options.length), slot = 852 / count;
      const offset = Math.floor(shift / 60);
      for (let i = 0; i < count; i++) {
        const o = options[(i + offset) % options.length];
        const x = 14 + slot * (i + .5);
        const locked = i === 0 && shift < 1;
        box(x - slot/2 + 8, 308, slot - 16, 136,
          locked ? (cute ? '#E4FBF3' : lime) : panel,
          locked ? lime : (cute ? '#DECDE9' : steel),
          cute ? 28 : 14, cute);
        text(o.word + '  ' + o.prob + '%', x, 376 + shift % 60 * .36, 54, slot - 40,
          locked ? (cute ? lime : ink) : steel, locked ? lime : steel);
      }
      const disconnect = ease((p - .28) / .12);
      const gap = -19 + disconnect * (40 + beat * 9);
      for (const side of [-1, 1]) {
        const x = 440 + side * (gap + 50);
        line([[x, 565], [440 + side * 264, 565]], cute ? '#FFB057' : gold, 7);
        box(x - 30, 535, 60, 60, cute ? '#FFB057' : gold, cute ? '#FFFFFF' : null, cute ? 18 : 8, cute);
        for (const y of [553, 577]) line([[x, y], [x - side * 48, y]], cute ? '#FFB057' : gold, 7);
      }
      if (p < .34) return;
      ctx.save();
      pop(440, 650, (p - .34) / .11);
      line([[452, 515], [428, 561], [452, 559], [431, 610]], red, 7);
      if (cute) {
        pill('FACT DB  ×  OFFLINE', 440, 654, 410, 50, red, false);
        text(d.truth_status || '事实核验库：未连接 ✗', 440, 725, 44, 800, gold, red);
      } else {
        text('FACT DB  ×  OFFLINE', 440, 654, 39, 800, red);
        text(d.truth_status || '事实核验库：未连接 ✗', 440, 721, 46, 820, gold);
      }
      ctx.restore();
    }

    function compression() {
      if (cute) {
        box(16, 166, 376, 72, '#FFFFFFEB', '#C5B8F5', 22, true);
        box(488, 166, 376, 72, '#FFFFFFEB', '#FFC28A', 22, true);
      }
      text(d.source_label || '100 TB 人类文本', 204, 202, 41, 355, white, lilac);
      text(d.compressed_label || '几十 GB 浮点权重', 676, 202, 41, 355, gold, gold);
      for (let j = 0; j < 9; j++) {
        const y = 269 + j * 28;
        if (p < j * .016) continue;
        line([[302, y], [440, 381], [568, 381 + (j - 4) * 14]], cute ? '#C7A9FF88' : lime + '66', cute ? 3 : 2);
        const u = (t * 1.6 + j * .17) % 1;
        if (cute) {
          ctx.beginPath();
          ctx.arc(302 + 138 * u, y + (381 - y) * u, 5, 0, Math.PI * 2);
          ctx.fillStyle = j % 2 ? '#FF7BA9' : '#4FD4AD';
          ctx.fill();
        } else {
          box(302 + 138 * u, y + (381 - y) * u, 8, 5, lime, null, 1);
        }
        const bookPalette = ['#FFD4E5', '#D6F3FF', '#FFF0B8', '#D7F7EA', '#E8D9FF'];
        for (let i = 0; i < 12; i++) {
          const x = 35 + i * 22;
          box(x, y, 17, 21, cute ? bookPalette[(i + j) % bookPalette.length] : ((i + j) % 3 ? steel : white), cute ? '#C9B2D9' : null, cute ? 4 : 2);
          line([[x + 4, y + 6], [x + 12, y + 6]], cute ? '#FFFFFF' : ink, 2);
        }
      }
      ctx.save();
      ctx.shadowBlur = 24 + beat * 20;
      ctx.shadowColor = cute ? '#C49BFF' : lime;
      ctx.beginPath();
      ctx.ellipse(440, 381, 30, 144, 0, 0, Math.PI * 2);
      ctx.fillStyle = cute ? 'rgba(196, 155, 255, 0.42)' : lime + '77';
      ctx.fill();
      ctx.strokeStyle = cute ? lilac : lime;
      ctx.lineWidth = 5;
      ctx.stroke();
      ctx.restore();
      const jellyPalette = cute ? ['#FF8AB3', '#8EDBFF', '#FFC26E', '#BFA3FF', '#6EE0BF'] : [red, steel, gold, '#536573', lime];
      for (let j = 0; j < 5; j++) {
        const reveal = ease((p - .12 - j * .03) / .10);
        if (!reveal) continue;
        const dx = (reveal - 1) * 64 + Math.sin(j + Math.floor(t * 13)) * beat * (cute ? 12 : 18);
        for (let i = 0; i < 6; i++) {
          const c = (i * 7 + j * 3) % 5;
          box(557 + i * 45 + dx, 281 + j * 43, 37, 36, jellyPalette[c], cute ? '#FFFFFF' : null, cute ? 11 : 6);
        }
      }
      const chips = (d.glitch_chips || ['年份串台', '作者张冠李戴', '论文标题现编']).slice(0, 4);
      chips.forEach((s, i) => {
        const u = ease((p - .3 - .1 * i) / .09);
        ctx.save();
        ctx.globalAlpha = u;
        const x = chips.length === 3 && i === 2 ? 440 : 228 + (i % 2) * 424;
        pill(s, x, 605 + Math.floor(i / 2) * 94 + 22 * (1 - u), 392, 68, red, cute);
        ctx.restore();
      });
    }

    function shields() {
      const items = d.shields || [{title:'开启联网搜索 RAG'}, {title:'强制给出处与推理链'}, {title:'多模型交叉复核'}];
      items.slice(0, 3).forEach((item, i) => {
        const y = 207 + i * 165;
        const age = p - i * .25;
        const active = age >= 0;
        ctx.save();
        if (active) pop(440, y, .45 + age / .12);
        const c = active ? lime : (cute ? '#C6B4D6' : steel);
        box(20, y - 70, 840, 140,
          active ? (cute ? '#EEFCF6' : '#192A21') : panel,
          c, cute ? 28 : 14, cute);
        if (cute) {
          box(56, y - 46, 92, 92, active ? lime : '#F2EBF7', null, 28);
          text(item.num || '0' + (i + 1), 102, y, 40, 74, active ? '#FFFFFF' : steel, active ? '#FFFFFF' : steel);
          text(item.title, 494, y - (item.desc ? 22 : 0), 47, 645, active ? white : steel, lime);
          if (item.desc) text(item.desc, 494, y + 32, 30, 640, steel, steel);
        } else {
          line([[60,y-45],[144,y-45],[140,y+18],[102,y+48],[64,y+18],[60,y-45]], c, 5);
          text(item.num || '0'+(i+1), 102, y-5, 39, 68, c);
          text(item.title, 494, y-(item.desc?24:0), 49, 653, active?white:steel);
          if (item.desc) text(item.desc, 494, y+33, 31, 650, steel);
        }
        ctx.restore();
      });
      const done = p >= .75;
      trace(698, done ? 23 : 96, done ? lime : red, done ? 0 : 1);
      pill(done ? (d.status_text || 'FACT VERIFIED ✓') : 'VERIFYING …', 440, 688, 440, 67, done ? lime : gold, true);
    }

    function outro() {
      const y = height * (wide ? .48 : .54);
      if (cute) {
        box(center - 410, y - 220, 820, 440, '#FFFFFFEB', '#E4CFF5', 40, true);
      }
      trace(y, 38, cute ? lilac : lime, 0, center - 380, 760);
      text(d.title || '关注我 · 下一幕继续', center, y - 120, 78, 760, white, highlightAccent);
      text(d.sub || 'AI 原理极速拆解', center, y + 86, 48, 760, cute ? red : gold, red);
      (d.credits || []).slice(0, 2).forEach((s, i) => text(s, center, y + 162 + i * 44, 28, 760, steel, steel));
    }

    if (poster) {
      trace(322, 107, red, 1, -100, 1200);
      trace(328, 85, lime, 1, -100, 1200);
      meters(46, 1000);
      text(d.title || '为什么 AI 总爱', 500, 456, 126, 956, white, highlightAccent);
      text(d.subtitle || '【一本正经胡说八道】？', 500, 605, 132, 962, white, highlightAccent);
      portraits(d.cast, 0, 722, 1000, 484);
      pill(d.badge || 'AI POLYGRAPH // 幻觉测谎仪', 500, 1302, 870, 100, cute ? red : gold, true);
    } else if (d.layout === 'lab_outro') {
      outro();
    } else {
      const steps = {
        confidence_gauge: ['PHENOMENON // 幻觉现场', autopsy],
        fake_evidence: ['EVIDENCE // 拆开这条引用', evidence],
        compare_strip: ['COMPARE // 遇到盲区时', compare],
        next_token_trap: ['CAUSE 01 // 概率接龙陷阱', tokens],
        memory_blur: ['CAUSE 02 // 权重有损压缩', compression],
        antidote_shield: ['ANTIDOTE // 3 招反制幻觉', shields],
      };
      const step = steps[d.layout];
      if (step) {
        if (cute) {
          pill(d.step || step[0], 440, 52, 620, 56, lilac, true);
        } else {
          line([[14,54],[90,54]], lime, 7);
          line([[790,54],[866,54]], lime, 7);
          text(d.step || step[0], 440, 54, 47, 660, lime);
        }
        step[1]();
      } else hook();

      const group = !step || d.layout === 'antidote_shield' || d.layout === 'compare_strip';
      const cast = group && d.cast?.length ? d.cast : [{src: d.guide_src || d.src}];
      const cap = d.caption;
      if (wide) {
        const many = cast.length > 2;
        const top = cap ? 70 : 110;
        portraits(cast.slice(0, many ? 2 : cast.length), 932, top, 588, many ? 278 : 552);
        if (many) portraits(cast.slice(2, 4), 932, top + 290, 588, 278);
      } else {
        portraits(cast, 6, 801, 868, cap ? 245 : 337);
      }
      if (cap) {
        ctx.save();
        if (step) pop(wide ? 1226 : 440, wide ? 716 : 1105, (p - .47) / .09);
        if (cute && !wide) {
          box(18, 1066, 844, 78, '#FFFFFFF0', '#E5D3F2', 39, true);
        }
        text(cap, wide ? 1226 : 440, wide ? 716 : 1105, cute ? 44 : 52, wide ? 560 : 800, white, highlightAccent);
        ctx.restore();
      }
    }
    ctx.restore();
  }

  global.CineHallucinationLab = { render, pulse, drawHighlightedLine };
})(window);
