/**
 * CineLoom Cyber-Cinema Original Stage Engine (window.CineCyber):
 * 100% original tech-chronicle / high-fashion anime OP visual primitives.
 * Deterministic pure functions of (t, p) for multi-worker headless Chrome rendering.
 *
 * Layouts:
 *   - monolith_title    : 3D perspective grid + orbital rings + 4 glass character prisms + live year counter
 *   - crt_terminal      : 1956 mainframe phosphor CRT monitor + live oscilloscope + typewriter console
 *   - cryo_winter       : Glacial frost lattice + flatlining ECG signal + RGB chromatic glitch year
 *   - neural_burst      : 3D projected rotating neural constellation + compute scaling curve / milestone slams
 *   - pose_snap         : High-fashion editorial think -> point beat-snap impact cut with ghost typography
 *   - chronicle_runway  : Chronological AI debut runway + 36-bar beat spectrum + 13-node timeline tracker
 *   - panoramic_gallery : 13-star constellation web OR smooth horizontal tracking camera pan across all 13 AIs
 *   - cyber_poster      : 3:4 (1080x1440) anthology poster with 4-prism showcase & timeline ribbon
 */
(function (global) {
  'use strict';

  const C = global.CineCore;
  const FONT_SERIF = '"Songti SC","Noto Serif SC","Noto Serif CJK SC","STSong",Georgia,serif';
  const FONT_SANS = '"Noto Sans SC","PingFang SC","Microsoft YaHei",sans-serif';
  const FONT_MONO = '"SF Mono","Consolas","Cascadia Code","Menlo",monospace';

  function rand(i) {
    return Math.abs(Math.sin(i * 917.31 + 13.7) * 43758.5453) % 1;
  }

  function pulse(t) {
    const cfg = global.__CINELOOM_CONFIG || {};
    const beats = cfg.beats;
    const bpm = cfg.bpm || 0;
    if (Array.isArray(beats) && beats.length) {
      let lo = 0, hi = beats.length;
      while (lo < hi) {
        const mid = (lo + hi) >> 1;
        if (beats[mid] <= t) lo = mid + 1;
        else hi = mid;
      }
      if (!lo) return 0;
      return Math.exp(-10.5 * Math.max(0, t - beats[lo - 1]));
    }
    return bpm > 0 ? Math.exp(-10.5 * (t % (60 / bpm))) : 0;
  }

  function drawAuroraAndStars(g, W, H, t, starCount, palette) {
    const cTop = (palette && palette[0]) || '#040712';
    const cMid = (palette && palette[1]) || '#0A1328';
    const cBot = (palette && palette[2]) || '#060A18';
    const bg = g.createLinearGradient(0, 0, 0, H);
    bg.addColorStop(0, cTop);
    bg.addColorStop(0.55, cMid);
    bg.addColorStop(1, cBot);
    g.fillStyle = bg;
    g.fillRect(0, 0, W, H);

    // Subtle flowing aurora bands
    g.save();
    const ribbons = [
      { y: H * 0.24, amp: H * 0.06, col: 'rgba(62, 198, 255, 0.10)', spd: 0.35, ph: 0.2 },
      { y: H * 0.34, amp: H * 0.08, col: 'rgba(164, 108, 255, 0.11)', spd: -0.28, ph: 2.1 },
      { y: H * 0.28, amp: H * 0.05, col: 'rgba(246, 196, 98, 0.07)', spd: 0.22, ph: 4.0 },
    ];
    ribbons.forEach((rb) => {
      const grad = g.createLinearGradient(0, rb.y - H * 0.18, 0, rb.y + H * 0.18);
      grad.addColorStop(0, 'rgba(0,0,0,0)');
      grad.addColorStop(0.5, rb.col);
      grad.addColorStop(1, 'rgba(0,0,0,0)');
      g.fillStyle = grad;
      g.beginPath();
      g.moveTo(0, rb.y - H * 0.16);
      for (let x = 0; x <= W; x += 64) {
        const y = rb.y + Math.sin(x * 0.0028 + t * rb.spd + rb.ph) * rb.amp;
        g.lineTo(x, y - H * 0.09);
      }
      for (let x = W; x >= 0; x -= 64) {
        const y = rb.y + Math.sin(x * 0.0028 + t * rb.spd + rb.ph + 0.6) * rb.amp;
        g.lineTo(x, y + H * 0.11);
      }
      g.closePath();
      g.fill();
    });
    g.restore();

    // Crisp deterministic starfield
    g.save();
    const n = starCount || 140;
    for (let i = 1; i <= n; i++) {
      const x = rand(i * 1.37) * W;
      const y = (rand(i * 3.91) * H * 0.88 - t * (2 + (i % 5)) + H * 4) % (H * 0.92);
      const tw = 0.32 + 0.68 * (0.5 + 0.5 * Math.sin(t * 2.6 + i * 1.7));
      g.globalAlpha = tw * 0.85;
      g.fillStyle = i % 7 === 0 ? '#FFE2A8' : (i % 11 === 0 ? '#8BE4FF' : '#F2F6FF');
      const r = i % 13 === 0 ? 2.3 : (0.7 + rand(i * 7.1) * 1.3);
      g.beginPath();
      g.arc(x, y, r, 0, Math.PI * 2);
      g.fill();
    }
    g.restore();
  }

  function drawPerspectiveGrid(g, W, H, horizonY, t, color) {
    g.save();
    const strokeCol = color || 'rgba(84, 198, 255, 0.22)';
    const gridH = H - horizonY;
    const vx = W * 0.5;

    // Fade mask toward horizon
    const fade = g.createLinearGradient(0, horizonY, 0, H);
    fade.addColorStop(0, 'rgba(84, 198, 255, 0.02)');
    fade.addColorStop(0.28, strokeCol);
    fade.addColorStop(1, 'rgba(84, 198, 255, 0.36)');
    g.strokeStyle = fade;
    g.lineWidth = 1.4;

    // Perspective vertical rays
    const cols = 18;
    for (let i = -cols; i <= cols; i++) {
      const bx = vx + i * (W * 0.115);
      g.beginPath();
      g.moveTo(vx + i * 14, horizonY);
      g.lineTo(bx, H);
      g.stroke();
    }

    // Scrolling horizontal depth lines (exponential perspective spacing)
    const rows = 14;
    const phase = (t * 0.42) % 1;
    for (let r = 0; r < rows; r++) {
      const u = (r + phase) / rows;
      const y = horizonY + Math.pow(u, 2.35) * gridH;
      g.globalAlpha = C.clamp(u * 0.9, 0.05, 0.85);
      g.beginPath();
      g.moveTo(0, y);
      g.lineTo(W, y);
      g.stroke();
    }

    // Glowing horizon seam
    g.globalAlpha = 1;
    const seam = g.createLinearGradient(0, horizonY, W, horizonY);
    seam.addColorStop(0, 'rgba(84,198,255,0)');
    seam.addColorStop(0.5, 'rgba(130,224,255,0.65)');
    seam.addColorStop(1, 'rgba(84,198,255,0)');
    g.strokeStyle = seam;
    g.lineWidth = 2;
    g.beginPath();
    g.moveTo(0, horizonY);
    g.lineTo(W, horizonY);
    g.stroke();
    g.restore();
  }

  function drawHighlightedLine(g, raw, cx, cy, fontSize, baseColor, accentColor, fontFamily) {
    const tokens = [];
    String(raw || '').split(/(【[^】]+】)/).forEach((seg) => {
      if (!seg) return;
      const isKw = seg.startsWith('【') && seg.endsWith('】');
      tokens.push({ text: isKw ? seg.slice(1, -1) : seg, kw: isKw });
    });
    g.save();
    g.font = `700 ${fontSize}px ${fontFamily || FONT_SERIF}`;
    g.textBaseline = 'middle';
    g.textAlign = 'left';
    let totalW = 0;
    tokens.forEach((tk) => { totalW += g.measureText(tk.text).width; });
    const maxW = C.W * 0.89;
    if (totalW > maxW && totalW > 0) {
      const scaled = Math.max(24, Math.floor(fontSize * (maxW / totalW)));
      g.font = `700 ${scaled}px ${fontFamily || FONT_SERIF}`;
      totalW = 0;
      tokens.forEach((tk) => { totalW += g.measureText(tk.text).width; });
    }
    let x = cx - totalW * 0.5;
    tokens.forEach((tk) => {
      const w = g.measureText(tk.text).width;
      g.fillStyle = 'rgba(4, 7, 14, 0.85)';
      g.fillText(tk.text, x + 2, cy + 3);
      g.fillStyle = tk.kw ? (accentColor || '#F6C25B') : (baseColor || '#F5F7FC');
      g.fillText(tk.text, x, cy);
      x += w;
    });
    g.restore();
  }

  function drawImageFitInClip(g, img, boxX, boxY, boxW, boxH, scaleMul, focusY) {
    if (!img) return;
    const iw = Math.max(1, img.naturalWidth || img.width);
    const ih = Math.max(1, img.naturalHeight || img.height);
    const sc = Math.max(boxW / iw, boxH / ih) * (scaleMul || 1.0);
    const dw = iw * sc;
    const dh = ih * sc;
    const dx = boxX + (boxW - dw) * 0.5;
    const dy = boxY + (boxH - dh) * (focusY !== undefined ? focusY : 0.14);
    g.drawImage(img, dx, dy, dw, dh);
  }

  // =========================================================================
  // 1. MONOLITH TITLE (16:9 / 9:16) & CYBER POSTER (3:4)
  // =========================================================================
  function renderMonolithTitle(g, cfg, t, p, getImage, isPoster) {
    const W = C.W, H = C.H, tall = H > W;
    const hit = pulse(t);
    const enter = C.easeOut(C.clamp(p * 3.4, 0, 1));

    drawAuroraAndStars(g, W, H, t, isPoster ? 130 : 170, ['#040712', '#0B152C', '#050812']);

    // Perspective grid floor
    const horizonY = isPoster ? H * 0.74 : (tall ? H * 0.68 : H * 0.72);
    drawPerspectiveGrid(g, W, H, horizonY, t, 'rgba(92, 206, 255, 0.24)');

    // Rotating orbital telemetry rings behind title
    const cx = W * 0.5;
    const cy = isPoster ? H * 0.44 : (tall ? H * 0.34 : H * 0.46);
    const baseR = isPoster ? 340 : (tall ? 310 : 340);
    g.save();
    g.translate(cx, cy);
    for (let ri = 0; ri < 3; ri++) {
      const r = baseR + ri * 58 + hit * 10;
      g.save();
      g.rotate(t * (ri % 2 === 0 ? 0.12 : -0.09) + ri * 1.1);
      g.strokeStyle = ri === 1 ? 'rgba(246, 198, 104, 0.34)' : 'rgba(98, 208, 255, 0.22)';
      g.lineWidth = ri === 1 ? 2.0 : 1.2;
      g.setLineDash(ri === 0 ? [18, 14] : (ri === 2 ? [4, 12] : []));
      g.beginPath();
      g.arc(0, 0, r, 0, Math.PI * 2);
      g.stroke();
      g.restore();
    }
    g.restore();

    // 4 Slanted architectural glass character prisms
    const panels = Array.isArray(cfg.panels) ? cfg.panels : [];
    if (panels.length) {
      const count = panels.length;
      panels.forEach((pn, idx) => {
        const img = getImage(pn.src);
        const accent = pn.accent || '#76C7FF';
        const delay = isPoster ? 0 : idx * 0.06;
        const u = isPoster ? 1 : C.easeOut(C.clamp((p - delay) / 0.28, 0, 1));
        if (u <= 0.01) return;

        let px, py, pw, ph, skew;
        if (isPoster) {
          const gap = 22;
          pw = (W - 110 - gap * (count - 1)) / count;
          ph = 590;
          px = 55 + idx * (pw + gap);
          py = 655 + (idx % 2 === 0 ? -24 : 24);
          skew = -14;
        } else if (tall) {
          const gap = 18;
          pw = (W - 96 - gap * (count - 1)) / count;
          ph = 670;
          px = 48 + idx * (pw + gap);
          py = H * 0.51 + (idx % 2 === 0 ? -26 : 26) + (1 - u) * 70;
          skew = -14;
        } else {
          // 16:9: 2 flanking left, 2 flanking right of central title monolith
          pw = 250;
          ph = 690;
          const leftPair = idx < 2;
          px = leftPair
            ? (74 + idx * 272) - (1 - u) * 90
            : (W - 74 - (count - idx) * 272 + 22) + (1 - u) * 90;
          py = 195 + (idx % 2 === 0 ? -34 : 34);
          skew = leftPair ? 20 : -20;
        }

        g.save();
        g.globalAlpha = u;
        // Slanted glass polygon
        g.beginPath();
        g.moveTo(px + skew, py);
        g.lineTo(px + pw + skew, py);
        g.lineTo(px + pw - skew, py + ph);
        g.lineTo(px - skew, py + ph);
        g.closePath();

        // Fill glass tint
        const gFill = g.createLinearGradient(px, py, px, py + ph);
        gFill.addColorStop(0, C.rgbaFromHex(accent, 0.24));
        gFill.addColorStop(0.55, 'rgba(10, 16, 32, 0.72)');
        gFill.addColorStop(1, C.rgbaFromHex(accent, 0.14));
        g.fillStyle = gFill;
        g.fill();

        g.save();
        g.clip();
        if (img) {
          drawImageFitInClip(g, img, px - 42, py + 12, pw + 84, ph + 60, 1.06, 0.08);
        }
        // Bottom glass fade for tag legibility
        const leg = g.createLinearGradient(0, py + ph - 120, 0, py + ph);
        leg.addColorStop(0, 'rgba(6, 10, 20, 0)');
        leg.addColorStop(1, 'rgba(6, 10, 20, 0.90)');
        g.fillStyle = leg;
        g.fillRect(px - 40, py + ph - 120, pw + 80, 120);
        g.restore();

        // Crisp neon prism frame border
        g.strokeStyle = C.rgbaFromHex(accent, 0.76);
        g.lineWidth = 2.2;
        g.stroke();

        // Top glowing accent cap
        g.strokeStyle = '#FFFFFF';
        g.lineWidth = 3.5;
        g.beginPath();
        g.moveTo(px + skew + 12, py);
        g.lineTo(px + pw + skew - 12, py);
        g.stroke();

        // Panel name + debut stamp
        if (pn.name) {
          g.textAlign = 'center';
          g.textBaseline = 'middle';
          g.font = `800 ${isPoster || tall ? 24 : 26}px ${FONT_SANS}`;
          g.fillStyle = '#F7FAFF';
          g.fillText(pn.name, px + pw * 0.5 - skew * 0.55, py + ph - 48);
          if (pn.debut) {
            g.font = `600 ${isPoster || tall ? 16 : 18}px ${FONT_MONO}`;
            g.fillStyle = accent;
            g.fillText(pn.debut, px + pw * 0.5 - skew * 0.7, py + ph - 20);
          }
        }
        g.restore();
      });
    }

    // Center Monumental Title Lockup
    const titleY = isPoster ? 320 : (tall ? 440 : 515);
    g.save();
    g.globalAlpha = enter;
    // Soft radial backing scrim for crisp contrast
    const backR = isPoster ? 460 : (tall ? 440 : 420);
    const rg = g.createRadialGradient(cx, titleY, 20, cx, titleY, backR);
    rg.addColorStop(0, 'rgba(4, 8, 18, 0.88)');
    rg.addColorStop(0.68, 'rgba(4, 8, 18, 0.52)');
    rg.addColorStop(1, 'rgba(4, 8, 18, 0)');
    g.fillStyle = rg;
    g.beginPath();
    g.arc(cx, titleY, backR, 0, Math.PI * 2);
    g.fill();

    // Eyebrow pill
    const eyebrow = String(cfg.eyebrow || '1956 DARTMOUTH ── 2026');
    g.font = `700 ${isPoster ? 24 : (tall ? 26 : 24)}px ${FONT_MONO}`;
    const ew = g.measureText(eyebrow).width + 44;
    const ey = titleY - (isPoster ? 148 : (tall ? 156 : 142));
    g.fillStyle = 'rgba(12, 24, 48, 0.82)';
    g.beginPath();
    g.roundRect(cx - ew * 0.5, ey - 22, ew, 44, 22);
    g.fill();
    g.strokeStyle = 'rgba(104, 214, 255, 0.65)';
    g.lineWidth = 1.6;
    g.stroke();
    g.fillStyle = '#8FE4FF';
    g.textAlign = 'center';
    g.textBaseline = 'middle';
    g.fillText(eyebrow, cx, ey + 1);

    // Main title
    const titleSize = isPoster ? 124 : (tall ? 118 : 114);
    g.font = `900 ${titleSize}px ${FONT_SERIF}`;
    g.fillStyle = 'rgba(0, 0, 0, 0.72)';
    g.fillText(String(cfg.title || '七十年豪赌'), cx + 4, titleY + 5);
    const tGrad = g.createLinearGradient(cx - 280, titleY - 60, cx + 280, titleY + 60);
    tGrad.addColorStop(0, '#FFFFFF');
    tGrad.addColorStop(0.52, '#FFF3D2');
    tGrad.addColorStop(1, '#9FE8FF');
    g.fillStyle = tGrad;
    g.fillText(String(cfg.title || '七十年豪赌'), cx, titleY);

    // English subtitle
    const subStr = String(cfg.english || '13 AI MODELS · CHRONOLOGICAL ARCHIVE');
    g.font = `700 ${isPoster ? 24 : (tall ? 25 : 23)}px ${FONT_MONO}`;
    g.fillStyle = '#F2C56A';
    g.fillText(subStr, cx, titleY + (isPoster ? 105 : 104));

    // Live ticking year telemetry (1956 -> 2026)
    const tickU = isPoster ? 1.0 : C.easeOut(C.clamp((p - 0.10) / 0.72, 0, 1));
    const curYear = Math.round(C.lerp(1956, 2026, tickU));
    const yearStr = isPoster ? '2018.06 GPT · 2019.03 ERNIE · 2023.12 GEMINI' : `1956  ──────────▶  ${curYear}`;
    g.font = `700 ${isPoster ? 22 : (tall ? 30 : 28)}px ${FONT_MONO}`;
    g.fillStyle = isPoster ? 'rgba(218, 234, 255, 0.85)' : '#EBF6FF';
    g.fillText(yearStr, cx, isPoster ? H - 86 : titleY + 170);

    // Thin corner architectural brackets
    g.strokeStyle = 'rgba(116, 218, 255, 0.42)';
    g.lineWidth = 2;
    const m = 42, bl = 26;
    [[m, m, 1, 1], [W - m, m, -1, 1], [m, H - m, 1, -1], [W - m, H - m, -1, -1]].forEach(([bx, by, sx, sy]) => {
      g.beginPath();
      g.moveTo(bx + sx * bl, by);
      g.lineTo(bx, by);
      g.lineTo(bx, by + sy * bl);
      g.stroke();
    });
    g.restore();
  }

  // =========================================================================
  // 2. CRT TERMINAL (1956 Dartmouth Mainframe Phosphor Console)
  // =========================================================================
  function renderCrtTerminal(g, cfg, t, p) {
    const W = C.W, H = C.H, tall = H > W;
    const hit = pulse(t);

    // Dark emerald-slate studio backdrop
    const bg = g.createRadialGradient(W * 0.5, H * 0.44, 40, W * 0.5, H * 0.44, Math.max(W, H) * 0.72);
    bg.addColorStop(0, '#0C211D');
    bg.addColorStop(0.55, '#061210');
    bg.addColorStop(1, '#020608');
    g.fillStyle = bg;
    g.fillRect(0, 0, W, H);

    // Monitor dimensions
    const mw = tall ? W - 84 : 1360;
    const mh = tall ? 760 : 620;
    const mx = (W - mw) * 0.5;
    const my = tall ? H * 0.24 : H * 0.14;

    g.save();
    // Outer monitor halo
    g.shadowColor = 'rgba(66, 245, 179, 0.25)';
    g.shadowBlur = 42;
    g.fillStyle = 'rgba(4, 16, 14, 0.94)';
    g.beginPath();
    g.roundRect(mx, my, mw, mh, 20);
    g.fill();
    g.shadowBlur = 0;

    // Bezel border
    g.strokeStyle = 'rgba(84, 240, 182, 0.55)';
    g.lineWidth = 2.5;
    g.stroke();

    // Header telemetry bar
    const hh = 56;
    g.fillStyle = 'rgba(42, 168, 126, 0.14)';
    g.beginPath();
    g.roundRect(mx + 2, my + 2, mw - 4, hh, [18, 18, 0, 0]);
    g.fill();
    g.strokeStyle = 'rgba(84, 240, 182, 0.28)';
    g.lineWidth = 1.2;
    g.beginPath();
    g.moveTo(mx, my + hh);
    g.lineTo(mx + mw, my + hh);
    g.stroke();

    // Header status LED + text
    g.fillStyle = '#48F7B8';
    g.beginPath();
    g.arc(mx + 30, my + hh * 0.5, 6 + hit * 2, 0, Math.PI * 2);
    g.fill();
    g.font = `700 ${tall ? 20 : 21}px ${FONT_MONO}`;
    g.fillStyle = '#7AFCD0';
    g.textAlign = 'left';
    g.textBaseline = 'middle';
    g.fillText(String(cfg.header || 'IBM-704 // DARTMOUTH COLLEGE · AUG 1956'), mx + 52, my + hh * 0.5 + 1);

    // Live phosphor oscilloscope on top-right of terminal header
    const oscW = tall ? 180 : 280;
    const oscX = mx + mw - oscW - 26;
    const oscY = my + hh * 0.5;
    g.strokeStyle = '#5BFFCA';
    g.lineWidth = 2;
    g.beginPath();
    for (let i = 0; i <= 50; i++) {
      const u = i / 50;
      const sx = oscX + u * oscW;
      const sy = oscY + Math.sin(u * Math.PI * 6 + t * 9.5) * (9 + hit * 7) * Math.sin(u * Math.PI);
      if (i === 0) g.moveTo(sx, sy); else g.lineTo(sx, sy);
    }
    g.stroke();

    // Typewriter terminal lines
    const lines = Array.isArray(cfg.lines) ? cfg.lines : [];
    const totalChars = lines.reduce((acc, s) => acc + String(s).length, 0) || 1;
    const typeU = C.clamp((p - 0.04) / 0.72, 0, 1);
    let budget = Math.floor(typeU * totalChars);

    const fontSize = tall ? 28 : 34;
    const lineH = tall ? 66 : 74;
    const startX = mx + (tall ? 34 : 58);
    let curY = my + hh + (tall ? 78 : 84);
    let cursorX = startX, cursorY = curY;

    g.font = `600 ${fontSize}px ${FONT_MONO}`;
    g.textAlign = 'left';
    g.textBaseline = 'middle';
    lines.forEach((raw, li) => {
      const str = String(raw);
      const take = C.clamp(budget, 0, str.length);
      budget = Math.max(0, budget - str.length);
      if (take <= 0 && li > 0) return;
      const shown = str.slice(0, take);
      const isHighlight = li === lines.length - 1;
      g.fillStyle = isHighlight ? '#FFE394' : '#74FFCA';
      g.shadowColor = isHighlight ? 'rgba(255, 224, 130, 0.45)' : 'rgba(84, 255, 194, 0.45)';
      g.shadowBlur = 10;
      g.fillText(shown, startX, curY);
      g.shadowBlur = 0;
      if (take < str.length || li === lines.length - 1) {
        cursorX = startX + g.measureText(shown).width + 8;
        cursorY = curY;
      }
      curY += lineH;
    });

    // Blinking phosphor block cursor
    if (Math.floor(t * 4.5) % 2 === 0) {
      g.fillStyle = '#84FFD2';
      g.fillRect(cursorX, cursorY - fontSize * 0.45, Math.round(fontSize * 0.52), Math.round(fontSize * 0.92));
    }

    // Subtle CRT scanlines inside glass
    g.save();
    g.beginPath();
    g.roundRect(mx, my, mw, mh, 20);
    g.clip();
    g.fillStyle = 'rgba(0, 0, 0, 0.16)';
    for (let sy = my; sy < my + mh; sy += 5) {
      g.fillRect(mx, sy, mw, 2);
    }
    g.restore();
    g.restore();

    // Big Year badge + Chinese narrative caption below monitor
    const capBaseY = my + mh + (tall ? 120 : 108);
    if (cfg.year_badge) {
      g.save();
      g.font = `900 ${tall ? 78 : 66}px ${FONT_MONO}`;
      g.fillStyle = 'rgba(116, 255, 202, 0.92)';
      g.textAlign = 'center';
      g.textBaseline = 'middle';
      g.fillText(String(cfg.year_badge), W * 0.5, capBaseY - (tall ? 12 : 18));
      g.restore();
    }
    const captions = Array.isArray(cfg.captions) ? cfg.captions : [];
    const capStartY = cfg.year_badge ? capBaseY + (tall ? 76 : 58) : capBaseY;
    captions.forEach((ln, idx) => {
      const ca = C.easeOut(C.clamp((p - 0.18 - idx * 0.12) / 0.20, 0, 1));
      g.save();
      g.globalAlpha = ca;
      drawHighlightedLine(g, ln, W * 0.5, capStartY + idx * (tall ? 76 : 62), tall ? 46 : 44, '#EEF7F4', '#F8C962', FONT_SERIF);
      g.restore();
    });
  }

  // =========================================================================
  // 3. CRYO WINTER (AI Winter Signal Flatline & Frost Glitch)
  // =========================================================================
  function renderCryoWinter(g, cfg, t, p) {
    const W = C.W, H = C.H, tall = H > W;
    const hit = pulse(t);
    const flatOnly = !!cfg.flatline_only;

    const bg = g.createLinearGradient(0, 0, 0, H);
    bg.addColorStop(0, flatOnly ? '#03060C' : '#060D1A');
    bg.addColorStop(0.5, flatOnly ? '#060B15' : '#0D1C32');
    bg.addColorStop(1, '#03060C');
    g.fillStyle = bg;
    g.fillRect(0, 0, W, H);

    // Crystalline frost veins growing from corners
    if (!flatOnly) {
      g.save();
      const frostU = C.easeOut(C.clamp(p * 1.6, 0, 1));
      g.strokeStyle = 'rgba(138, 210, 255, 0.24)';
      g.lineWidth = 2;
      const drawCrystal = (ox, oy, ang, len, depth) => {
        if (depth <= 0 || len < 16) return;
        const ex = ox + Math.cos(ang) * len;
        const ey = oy + Math.sin(ang) * len;
        g.beginPath(); g.moveTo(ox, oy); g.lineTo(ex, ey); g.stroke();
        drawCrystal(ex, ey, ang - 0.52, len * 0.62, depth - 1);
        drawCrystal(ex, ey, ang + 0.52, len * 0.62, depth - 1);
      };
      const baseLen = (tall ? 150 : 185) * frostU;
      drawCrystal(0, 0, 0.68, baseLen, 4);
      drawCrystal(W, 0, Math.PI - 0.68, baseLen, 4);
      drawCrystal(0, H, -0.68, baseLen, 4);
      drawCrystal(W, H, Math.PI + 0.68, baseLen, 4);
      g.restore();
    }

    // Flatlining neural ECG telemetry across center horizon
    const ecgY = H * (flatOnly ? 0.56 : 0.62);
    const drawX1 = W * (0.08 + 0.84 * C.easeOut(C.clamp(p * 1.45, 0, 1)));
    g.save();
    g.strokeStyle = flatOnly ? 'rgba(130, 198, 255, 0.55)' : 'rgba(104, 214, 255, 0.78)';
    g.lineWidth = 2.6;
    g.shadowColor = 'rgba(92, 200, 255, 0.65)';
    g.shadowBlur = 12;
    g.beginPath();
    const steps = 160;
    for (let i = 0; i <= steps; i++) {
      const u = i / steps;
      const x = W * 0.08 + u * W * 0.84;
      if (x > drawX1) break;
      let dy = 0;
      if (!flatOnly && u < 0.36) {
        const pulsePos = (u % 0.14) / 0.14;
        if (pulsePos > 0.35 && pulsePos < 0.48) dy = -78 * (1 - u * 1.6);
        else if (pulsePos >= 0.48 && pulsePos < 0.58) dy = 42 * (1 - u * 1.6);
      } else if (!flatOnly && u < 0.42) {
        dy = Math.sin(u * 190) * 16 * (1 - (u - 0.36) / 0.06);
      }
      if (i === 0) g.moveTo(x, ecgY + dy); else g.lineTo(x, ecgY + dy);
    }
    g.stroke();
    // Moving dot tip
    g.fillStyle = '#E6F8FF';
    g.beginPath();
    g.arc(drawX1, ecgY, 5.5, 0, Math.PI * 2);
    g.fill();
    g.restore();

    if (flatOnly) {
      // Pre-drop stark dramatic silence line
      const a = C.easeOut(C.clamp(p / 0.25, 0, 1));
      g.save();
      g.globalAlpha = a;
      g.font = `700 ${tall ? 24 : 22}px ${FONT_MONO}`;
      g.fillStyle = 'rgba(132, 204, 255, 0.72)';
      g.textAlign = 'center';
      g.textBaseline = 'middle';
      g.fillText(String(cfg.status || 'STATUS // SIGNAL_FROZEN'), W * 0.5, ecgY - 125);
      drawHighlightedLine(g, cfg.minimal_line || '半个世纪，几乎无人相信。', W * 0.5, ecgY - 56, tall ? 56 : 62, '#EEF5FF', '#8EDBFF', FONT_SERIF);
      g.restore();
      return;
    }

    // Glitch Hero Year
    const heroY = H * 0.40;
    const yearStr = String(cfg.hero || '1974');
    const yearSize = tall ? 196 : 220;
    const glitchDx = (hit > 0.45 ? 8 : 3.5) * (Math.sin(t * 37) > 0 ? 1 : -1);
    g.save();
    g.font = `900 ${yearSize}px ${FONT_MONO}`;
    g.textAlign = 'center';
    g.textBaseline = 'middle';
    // Chromatic RGB aberration channels
    g.fillStyle = 'rgba(72, 218, 255, 0.52)';
    g.fillText(yearStr, W * 0.5 - glitchDx, heroY);
    g.fillStyle = 'rgba(255, 92, 128, 0.45)';
    g.fillText(yearStr, W * 0.5 + glitchDx, heroY);
    g.fillStyle = '#F2F8FF';
    g.fillText(yearStr, W * 0.5, heroY);

    // Status pill above year
    if (cfg.status) {
      g.font = `700 ${tall ? 24 : 23}px ${FONT_MONO}`;
      g.fillStyle = '#7ED2FF';
      g.fillText(String(cfg.status), W * 0.5, heroY - yearSize * 0.66);
    }
    // Subtitle below flatline
    if (cfg.sub) {
      drawHighlightedLine(g, cfg.sub, W * 0.5, ecgY + 86, tall ? 44 : 46, '#DCE9F8', '#86D6FF', FONT_SERIF);
    }
    g.restore();
  }

  // =========================================================================
  // 4. NEURAL BURST (DROP #1 — 3D Neural Constellation + Compute Curve)
  // =========================================================================
  function draw3DNeuralMesh(g, cx, cy, radius, t, accentHex, hit, spinSpeed) {
    const N = 34;
    const pts = [];
    const rotY = t * (spinSpeed || 0.48);
    const rotX = 0.35 + Math.sin(t * 0.42) * 0.18;
    const cyR = Math.cos(rotY), syR = Math.sin(rotY);
    const cxR = Math.cos(rotX), sxR = Math.sin(rotX);

    for (let i = 0; i < N; i++) {
      // Fibonacci sphere distribution
      const phi = Math.acos(1 - 2 * (i + 0.5) / N);
      const theta = Math.PI * (1 + Math.sqrt(5)) * i;
      const rMod = radius * (0.72 + 0.36 * rand(i * 5.3) + hit * 0.08);
      const x0 = Math.sin(phi) * Math.cos(theta) * rMod;
      const y0 = Math.cos(phi) * rMod;
      const z0 = Math.sin(phi) * Math.sin(theta) * rMod;

      // Rotate Y then X
      const x1 = x0 * cyR - z0 * syR;
      const z1 = x0 * syR + z0 * cyR;
      const y2 = y0 * cxR - z1 * sxR;
      const z2 = y0 * sxR + z1 * cxR;

      const persp = 760 / (760 - z2);
      pts.push({
        x: cx + x1 * persp,
        y: cy + y2 * persp,
        z: z2,
        s: persp,
      });
    }

    g.save();
    // Draw synaptic connections
    const maxDist = radius * 0.72;
    for (let i = 0; i < N; i++) {
      for (let j = i + 1; j < N; j++) {
        const dx = pts[i].x - pts[j].x;
        const dy = pts[i].y - pts[j].y;
        const d = Math.hypot(dx, dy);
        if (d < maxDist) {
          const alpha = (1 - d / maxDist) * (0.30 + hit * 0.22);
          g.strokeStyle = C.rgbaFromHex(accentHex, alpha);
          g.lineWidth = 1.4;
          g.beginPath();
          g.moveTo(pts[i].x, pts[i].y);
          g.lineTo(pts[j].x, pts[j].y);
          g.stroke();

          // Firing synaptic light packet on selected edges
          if ((i + j) % 7 === 0) {
            const pu = (t * 1.4 + (i * 0.19)) % 1;
            const px = C.lerp(pts[i].x, pts[j].x, pu);
            const py = C.lerp(pts[i].y, pts[j].y, pu);
            g.fillStyle = '#FFFFFF';
            g.globalAlpha = 0.75 * Math.sin(pu * Math.PI);
            g.beginPath();
            g.arc(px, py, 2.8, 0, Math.PI * 2);
            g.fill();
            g.globalAlpha = 1;
          }
        }
      }
    }
    // Draw 3D nodes
    pts.sort((a, b) => a.z - b.z);
    pts.forEach((pt) => {
      const r = C.clamp(4.2 * pt.s + hit * 2.2, 2.2, 9.5);
      const rg = g.createRadialGradient(pt.x, pt.y, 1, pt.x, pt.y, r * 3.2);
      rg.addColorStop(0, '#FFFFFF');
      rg.addColorStop(0.35, C.rgbaFromHex(accentHex, 0.85));
      rg.addColorStop(1, C.rgbaFromHex(accentHex, 0));
      g.fillStyle = rg;
      g.beginPath();
      g.arc(pt.x, pt.y, r * 3.2, 0, Math.PI * 2);
      g.fill();
    });
    g.restore();
  }

  function renderNeuralBurst(g, cfg, t, p) {
    const W = C.W, H = C.H, tall = H > W;
    const hit = pulse(t);
    const accent = cfg.accent || '#F6C25B';
    const bgColors = cfg.bg || ['#070B18', '#141933', '#060812'];

    drawAuroraAndStars(g, W, H, t, 110, bgColors);

    // Beat shockwave rings
    g.save();
    const ringR = (tall ? 260 : 310) + (1 - hit) * 260;
    g.strokeStyle = C.rgbaFromHex(accent, hit * 0.45);
    g.lineWidth = 3.5;
    g.beginPath();
    g.arc(W * 0.5, H * 0.48, ringR, 0, Math.PI * 2);
    g.stroke();
    g.restore();

    if (cfg.mode === 'compute_curve') {
      // Live exponential FLOPS scaling curve (1956 -> 2026)
      draw3DNeuralMesh(g, W * 0.5, H * 0.44, tall ? 310 : 340, t, accent, hit, 0.35);

      const padX = tall ? 88 : 170;
      const topY = tall ? H * 0.26 : 190;
      const botY = tall ? H * 0.68 : 740;
      const gw = W - padX * 2;
      const gh = botY - topY;

      g.save();
      // Telemetry axes
      g.strokeStyle = 'rgba(255, 255, 255, 0.16)';
      g.lineWidth = 1.5;
      for (let i = 0; i <= 4; i++) {
        const gy = topY + (gh * i) / 4;
        g.beginPath(); g.moveTo(padX, gy); g.lineTo(W - padX, gy); g.stroke();
      }

      // Exponential climb curve
      const drawU = C.easeOut(C.clamp(p / 0.78, 0, 1));
      const curvePt = (u) => {
        const x = padX + u * gw;
        const y = botY - Math.pow(u, 3.1) * gh;
        return [x, y];
      };

      // Glow fill under curve
      const areaG = g.createLinearGradient(0, topY, 0, botY);
      areaG.addColorStop(0, C.rgbaFromHex(accent, 0.36));
      areaG.addColorStop(1, C.rgbaFromHex(accent, 0.02));
      g.fillStyle = areaG;
      g.beginPath();
      g.moveTo(padX, botY);
      for (let i = 0; i <= 80; i++) {
        const u = (i / 80) * drawU;
        const [x, y] = curvePt(u);
        g.lineTo(x, y);
      }
      const [tipX, tipY] = curvePt(drawU);
      g.lineTo(tipX, botY);
      g.closePath();
      g.fill();

      // Main glowing stroke
      g.strokeStyle = accent;
      g.lineWidth = 5;
      g.shadowColor = accent;
      g.shadowBlur = 18;
      g.beginPath();
      for (let i = 0; i <= 80; i++) {
        const u = (i / 80) * drawU;
        const [x, y] = curvePt(u);
        if (i === 0) g.moveTo(x, y); else g.lineTo(x, y);
      }
      g.stroke();
      g.shadowBlur = 0;

      // Milestone points along curve
      const stops = Array.isArray(cfg.milestones) ? cfg.milestones : [
        { u: 0.04, year: '1956', label: '达特茅斯' },
        { u: 0.44, year: '2012', label: 'AlexNet' },
        { u: 0.66, year: '2017', label: 'Transformer' },
        { u: 0.86, year: '2022', label: '大模型爆发' },
        { u: 0.99, year: '2026', label: '10²⁶ FLOPs' },
      ];
      stops.forEach((st) => {
        if (st.u > drawU + 0.02) return;
        const [sx, sy] = curvePt(st.u);
        const pop = C.easeOut(C.clamp((drawU - st.u + 0.04) / 0.08, 0, 1));
        g.globalAlpha = pop;
        g.fillStyle = '#FFFFFF';
        g.beginPath(); g.arc(sx, sy, 8, 0, Math.PI * 2); g.fill();
        g.strokeStyle = accent; g.lineWidth = 3;
        g.beginPath(); g.arc(sx, sy, 15 + hit * 5, 0, Math.PI * 2); g.stroke();

        g.textAlign = st.u > 0.85 ? 'right' : (st.u < 0.12 ? 'left' : 'center');
        g.font = `800 ${tall ? 26 : 24}px ${FONT_MONO}`;
        g.fillStyle = accent;
        g.fillText(st.year, sx, sy - 46);
        g.font = `700 ${tall ? 24 : 22}px ${FONT_SANS}`;
        g.fillStyle = '#F2F6FF';
        g.fillText(st.label, sx, sy - 18);
      });
      g.globalAlpha = 1;

      // Bottom title headline
      const capY = botY + (tall ? 120 : 122);
      g.textAlign = 'center';
      g.textBaseline = 'middle';
      if (cfg.headline) {
        g.font = `900 ${tall ? 68 : 74}px ${FONT_SERIF}`;
        g.fillStyle = '#FFF9EC';
        g.fillText(String(cfg.headline), W * 0.5, capY);
      }
      if (cfg.sub) {
        drawHighlightedLine(g, cfg.sub, W * 0.5, capY + (tall ? 82 : 76), tall ? 40 : 40, '#DCE7F8', accent, FONT_SERIF);
      }
      g.restore();
      return;
    }

    // Milestone Slam Mode (1997 / 2012 / 2016 / 2017)
    draw3DNeuralMesh(g, W * 0.5, H * 0.48, tall ? 330 : 390, t, accent, hit, cfg.spin || 0.75);

    const punch = 0.88 + 0.12 * C.easeOutBack(C.clamp(p * 4.5, 0, 1)) + hit * 0.03;
    g.save();
    g.translate(W * 0.5, H * 0.47);
    g.scale(punch, punch);

    // Subtle dark disc for ultra-crisp legibility over 3D mesh
    const disc = g.createRadialGradient(0, 0, 10, 0, 0, tall ? 330 : 370);
    disc.addColorStop(0, 'rgba(5, 8, 18, 0.82)');
    disc.addColorStop(0.7, 'rgba(5, 8, 18, 0.40)');
    disc.addColorStop(1, 'rgba(5, 8, 18, 0)');
    g.fillStyle = disc;
    g.beginPath(); g.arc(0, 0, tall ? 330 : 370, 0, Math.PI * 2); g.fill();

    g.textAlign = 'center';
    g.textBaseline = 'middle';
    if (cfg.kicker) {
      g.font = `800 ${tall ? 28 : 26}px ${FONT_MONO}`;
      g.fillStyle = accent;
      g.fillText(String(cfg.kicker), 0, -138);
    }
    const heroSize = tall ? 200 : 230;
    g.font = `900 ${heroSize}px ${FONT_MONO}`;
    g.fillStyle = 'rgba(0,0,0,0.65)';
    g.fillText(String(cfg.hero || '2017'), 4, 6);
    g.fillStyle = '#FFFFFF';
    g.fillText(String(cfg.hero || '2017'), 0, 0);

    if (cfg.sub) {
      drawHighlightedLine(g, cfg.sub, 0, 142, tall ? 46 : 48, '#EEF5FF', accent, FONT_SERIF);
    }
    if (cfg.metric) {
      g.font = `700 ${tall ? 28 : 26}px ${FONT_MONO}`;
      g.fillStyle = C.rgbaFromHex(accent, 0.92);
      g.fillText(String(cfg.metric), 0, 210);
    }
    g.restore();
  }

  // =========================================================================
  // 5. POSE SNAP (4 Distinct Beat-Snap Modes: gate_reveal / editorial_cards / cyber_matrix / star_prism)
  // =========================================================================
  function renderPoseSnap(g, cfg, t, p, getImage) {
    const W = C.W, H = C.H, tall = H > W;
    const hit = pulse(t);
    const snapP = cfg.snap_p !== undefined ? Number(cfg.snap_p) : 0.50;
    const snapped = p >= snapP;
    const localP = snapped
      ? C.clamp((p - snapP) / Math.max(0.01, 1 - snapP), 0, 1)
      : C.clamp(p / Math.max(0.01, snapP), 0, 1);

    const accent = cfg.accent || '#78C2FF';
    const bgCols = cfg.bg || ['#070D1D', '#122447', '#060A16'];
    const fxMode = String(cfg.snap_fx || 'cyber_matrix');
    drawAuroraAndStars(g, W, H, t, 120, bgCols);

    // Phase-specific background visual language (each character gets a distinct snap aesthetic!)
    g.save();
    if (!snapped) {
      // Quiet contemplative atmospheric diagonal light during Phase 1 (think pose)
      const bGrad = g.createLinearGradient(0, 0, W, H);
      bGrad.addColorStop(0, C.rgbaFromHex(accent, 0.15));
      bGrad.addColorStop(0.55, C.rgbaFromHex(accent, 0.04));
      bGrad.addColorStop(1, 'rgba(0,0,0,0)');
      g.fillStyle = bGrad;
      g.beginPath();
      g.moveTo(0, 0); g.lineTo(W * 0.72, 0); g.lineTo(W, H); g.lineTo(W * 0.28, H);
      g.closePath();
      g.fill();
    } else if (fxMode === 'gate_reveal') {
      // GPT: Vertical golden-violet star-gate parting wide with ascending radiant pillars!
      const openU = C.easeOut(C.clamp(localP * 2.8, 0, 1));
      const gapW = W * (tall ? 0.86 : 0.62) * openU;
      const coreG = g.createLinearGradient(W * 0.5 - gapW * 0.5, 0, W * 0.5 + gapW * 0.5, 0);
      coreG.addColorStop(0, 'rgba(0,0,0,0)');
      coreG.addColorStop(0.25, C.rgbaFromHex(accent, 0.26));
      coreG.addColorStop(0.5, C.rgbaFromHex('#FFF1C4', 0.24 + hit * 0.10));
      coreG.addColorStop(0.75, C.rgbaFromHex(accent, 0.26));
      coreG.addColorStop(1, 'rgba(0,0,0,0)');
      g.fillStyle = coreG;
      g.fillRect(W * 0.5 - gapW * 0.5, 0, gapW, H);
      // Parting twin luminous gate seams
      [W * 0.5 - gapW * 0.5, W * 0.5 + gapW * 0.5].forEach((gx) => {
        g.strokeStyle = C.rgbaFromHex(accent, 0.85);
        g.lineWidth = 3;
        g.beginPath(); g.moveTo(gx, 0); g.lineTo(gx, H); g.stroke();
      });
      // Rising luminous light motes
      for (let i = 0; i < 24; i++) {
        const mx = W * 0.5 + (rand(i * 4.7) - 0.5) * gapW * 0.9;
        const my = H - ((rand(i * 9.1) * H + t * (160 + (i % 5) * 40)) % (H + 80));
        g.fillStyle = i % 2 === 0 ? '#FFF2CC' : accent;
        g.globalAlpha = 0.55;
        g.fillRect(mx, my, 3, 28 + (i % 4) * 14);
      }
      g.globalAlpha = 1;
    } else if (fxMode === 'editorial_cards') {
      // Claude: Warm amber architectural magazine focus frames + golden floating sparkles!
      const u = C.easeOut(C.clamp(localP * 3.0, 0, 1));
      const pad = tall ? 66 : 110;
      const fx = pad, fy = tall ? 210 : 128, fw = W - pad * 2, fh = tall ? H * 0.55 : H - 256;
      g.strokeStyle = C.rgbaFromHex(accent, 0.55);
      g.lineWidth = 2.4;
      g.strokeRect(fx + (1 - u) * 30, fy + (1 - u) * 20, fw - (1 - u) * 60, fh - (1 - u) * 40);
      // Inner golden viewfinder crosshair ticks
      g.strokeStyle = 'rgba(255, 232, 186, 0.45)';
      g.lineWidth = 2;
      g.beginPath();
      g.moveTo(W * 0.5 - 42, fy); g.lineTo(W * 0.5 + 42, fy);
      g.moveTo(fx, H * 0.44 - 36); g.lineTo(fx, H * 0.44 + 36);
      g.moveTo(fx + fw, H * 0.44 - 36); g.lineTo(fx + fw, H * 0.44 + 36);
      g.stroke();
      // Warm diagonal silk bands
      const band = g.createLinearGradient(0, 0, W, H);
      band.addColorStop(0, C.rgbaFromHex(accent, 0.24));
      band.addColorStop(0.5, 'rgba(255, 198, 118, 0.08)');
      band.addColorStop(1, 'rgba(0,0,0,0)');
      g.fillStyle = band;
      g.fillRect(fx, fy, fw, fh);
      // Four-point warm golden stars
      for (let i = 0; i < 12; i++) {
        const sx = fx + rand(i * 11.3) * fw;
        const sy = fy + rand(i * 7.7) * fh;
        const sr = (8 + rand(i * 3.1) * 14) * (0.7 + 0.3 * Math.sin(t * 4 + i));
        g.fillStyle = '#FFE4A8';
        g.globalAlpha = 0.72;
        g.save(); g.translate(sx, sy);
        g.beginPath(); g.moveTo(0, -sr);
        for (let k = 0; k < 4; k++) { g.quadraticCurveTo(sr * 0.14, -sr * 0.14, sr, 0); g.rotate(Math.PI * 0.5); }
        g.fill(); g.restore();
      }
      g.globalAlpha = 1;
    } else if (fxMode === 'star_prism') {
      // Gemini: Rotating violet-cyan diamond star prisms + radial constellation rings!
      const rot = t * 0.28;
      g.save();
      g.translate(W * 0.5, H * (tall ? 0.43 : 0.48));
      [1, -1].forEach((dir, ri) => {
        g.save();
        g.rotate(rot * dir + ri * 0.4);
        const s = (tall ? 330 : 380) + ri * 95 + hit * 24;
        g.strokeStyle = ri === 0 ? C.rgbaFromHex('#6AE8FF', 0.48) : C.rgbaFromHex(accent, 0.55);
        g.lineWidth = 2.6;
        g.beginPath();
        g.moveTo(0, -s); g.lineTo(s * 0.85, 0); g.lineTo(0, s); g.lineTo(-s * 0.85, 0); g.closePath();
        g.stroke();
        g.restore();
      });
      // Soft twin-color nebula burst
      const neb = g.createRadialGradient(0, 0, 20, 0, 0, tall ? 460 : 540);
      neb.addColorStop(0, C.rgbaFromHex('#72EAFF', 0.28 + hit * 0.12));
      neb.addColorStop(0.5, C.rgbaFromHex(accent, 0.20));
      neb.addColorStop(1, 'rgba(0,0,0,0)');
      g.fillStyle = neb;
      g.beginPath(); g.arc(0, 0, tall ? 460 : 540, 0, Math.PI * 2); g.fill();
      g.restore();
    } else {
      // DeepSeek (cyber_matrix): Electric cyan digital rain columns + breakthrough speed-lines!
      g.font = `700 18px ${FONT_MONO}`;
      g.fillStyle = C.rgbaFromHex(accent, 0.26);
      const cols = tall ? 18 : 30;
      for (let c = 0; c < cols; c++) {
        const cx = (c + 0.5) * (W / cols);
        const dropY = ((t * (260 + (c % 5) * 65) + rand(c * 13) * H) % (H + 260)) - 220;
        for (let r = 0; r < 6; r++) {
          g.globalAlpha = (1 - r / 6) * 0.38;
          g.fillText((c + r) % 2 === 0 ? '01' : 'R1', cx, dropY - r * 26);
        }
      }
      g.globalAlpha = 1;
      g.strokeStyle = C.rgbaFromHex(accent, 0.24 + hit * 0.16);
      g.lineWidth = 2.2;
      for (let i = 0; i < 20; i++) {
        const ang = (i / 20) * Math.PI * 2 + t * 0.22;
        const r0 = (tall ? 250 : 320) + rand(i * 9) * 140;
        const r1 = Math.max(W, H) * 0.95;
        g.beginPath();
        g.moveTo(W * 0.5 + Math.cos(ang) * r0, H * 0.48 + Math.sin(ang) * r0);
        g.lineTo(W * 0.5 + Math.cos(ang) * r1, H * 0.48 + Math.sin(ang) * r1);
        g.stroke();
      }
    }
    g.restore();

    // Giant ghosted kinetic watermark typography scrolling behind character
    g.save();
    const wmText = String(cfg.name || 'AI').toUpperCase();
    const wmSize = tall ? 210 : 300;
    const wmDrift = (snapped ? -1 : 1) * localP * 85;
    g.font = `900 ${wmSize}px ${FONT_SANS}`;
    g.textAlign = 'center';
    g.textBaseline = 'middle';
    g.fillStyle = C.rgbaFromHex(accent, snapped ? 0.15 : 0.08);
    g.fillText(wmText, W * 0.5 + wmDrift, tall ? H * 0.28 : H * 0.31);
    g.strokeStyle = C.rgbaFromHex(accent, snapped ? 0.24 : 0.13);
    g.lineWidth = 2;
    g.strokeText(wmText, W * 0.5 - wmDrift * 0.7, tall ? H * 0.54 : H * 0.65);
    g.restore();

    // Character artwork: think_src -> second_src (auto-handles BOTH landscape half-body AND portrait full-body!)
    const activeSrc = snapped ? (cfg.point_src || cfg.think_src) : cfg.think_src;
    const img = getImage(activeSrc);
    if (img) {
      const iw = Math.max(1, img.naturalWidth || img.width);
      const ih = Math.max(1, img.naturalHeight || img.height);
      const isPortraitArt = ih > iw * 1.1; // Full-body standing art (e.g. gpt_stand, gemini_stand)
      const enterPunch = snapped
        ? (isPortraitArt
            ? (1.08 - 0.08 * C.easeOut(C.clamp(localP * 2.2, 0, 1)) + hit * 0.022)
            : (0.93 + 0.09 * C.easeOutBack(C.clamp(localP * 4.0, 0, 1)) + hit * 0.025))
        : (1.0 + 0.04 * localP);

      let dw, dh, bottomY;
      if (isPortraitArt) {
        dh = (tall ? 1120 : 940) * enterPunch;
        dw = dh * (iw / ih);
        bottomY = tall ? H * 0.74 : H * 1.03;
      } else {
        const baseH = tall ? 660 : 950;
        dh = baseH * enterPunch;
        dw = dh * (iw / ih);
        if (tall && dw > W * 1.06) {
          dw = W * 1.06 * enterPunch;
          dh = dw * (ih / iw);
        }
        bottomY = tall ? H * 0.67 : H * 1.02;
      }
      const cx = W * 0.5 + (snapped ? 0 : (1 - C.easeOut(C.clamp(localP * 3, 0, 1))) * -36);

      if (snapped) {
        const hg = g.createRadialGradient(cx, bottomY - dh * 0.55, 20, cx, bottomY - dh * 0.55, dh * 0.55);
        hg.addColorStop(0, C.rgbaFromHex(accent, 0.36));
        hg.addColorStop(1, C.rgbaFromHex(accent, 0));
        g.fillStyle = hg;
        g.beginPath();
        g.arc(cx, bottomY - dh * 0.55, dh * 0.55, 0, Math.PI * 2);
        g.fill();
      }
      g.drawImage(img, cx - dw * 0.5, bottomY - dh, dw, dh);
      if (tall && !isPortraitArt) {
        const featherH = 110;
        const fg = g.createLinearGradient(0, bottomY - featherH, 0, bottomY + 14);
        fg.addColorStop(0, 'rgba(6, 10, 20, 0)');
        fg.addColorStop(0.75, 'rgba(6, 10, 20, 0.75)');
        fg.addColorStop(1, 'rgba(5, 8, 16, 1)');
        g.fillStyle = fg;
        g.fillRect(0, bottomY - featherH, W, featherH + 20);
      }
    }

    // Top-left BIG Debut Date & Lab Header
    g.save();
    const bx = tall ? 52 : 76;
    const by = tall ? 96 : 60;
    g.textAlign = 'left';
    g.textBaseline = 'top';
    g.font = `900 ${tall ? 60 : 62}px ${FONT_MONO}`;
    g.fillStyle = accent;
    g.shadowColor = C.rgbaFromHex(accent, 0.5);
    g.shadowBlur = 16;
    g.fillText(String(cfg.debut || '2023'), bx, by);
    g.shadowBlur = 0;
    g.font = `700 ${tall ? 24 : 23}px ${FONT_MONO}`;
    g.fillStyle = 'rgba(235, 244, 255, 0.80)';
    g.fillText(`FIRST DEBUT · ${cfg.lab || 'AI LAB'}`, bx + 2, by + (tall ? 68 : 68));

    // Top-right pose state tag
    const stateStr = snapped ? String(cfg.snap_tag || 'MODE // BREAKTHROUGH') : 'MODE // THINKING';
    g.font = `700 ${tall ? 20 : 20}px ${FONT_MONO}`;
    g.fillStyle = snapped ? accent : 'rgba(220, 232, 250, 0.55)';
    g.textAlign = 'right';
    g.fillText(stateStr, W - bx, by + 18);
    g.restore();

    // Bottom dark gradient scrim + BIG Contribution Manifesto
    const scrimH = tall ? 660 : 365;
    const sg = g.createLinearGradient(0, H - scrimH, 0, H);
    sg.addColorStop(0, 'rgba(5, 8, 16, 0)');
    sg.addColorStop(0.38, 'rgba(5, 8, 16, 0.82)');
    sg.addColorStop(1, 'rgba(4, 7, 14, 0.97)');
    g.fillStyle = sg;
    g.fillRect(0, H - scrimH, W, scrimH);

    const textY = tall ? H * 0.76 : H * 0.825;
    g.save();
    g.textAlign = 'center';
    g.textBaseline = 'middle';
    g.font = `900 ${tall ? 76 : 68}px ${FONT_SANS}`;
    g.fillStyle = '#FFFFFF';
    g.fillText(String(cfg.name || ''), W * 0.5, textY - (tall ? 64 : 58));

    const lineText = snapped ? (cfg.point_line || cfg.think_line) : cfg.think_line;
    const lineAlpha = C.easeOut(C.clamp(localP * 4.0, 0, 1));
    g.globalAlpha = lineAlpha;
    drawHighlightedLine(g, lineText, W * 0.5, textY + (tall ? 28 : 26), tall ? 46 : 48, '#F7F9FF', accent, FONT_SERIF);
    g.restore();

    // Brief anime impact flash right at the snap beat!
    if (snapped && localP < 0.14) {
      const flashA = (1 - localP / 0.14) * 0.62;
      g.save();
      g.fillStyle = `rgba(255, 255, 255, ${flashA.toFixed(3)})`;
      g.fillRect(0, 0, W, H);
      g.restore();
    }
  }

  // =========================================================================
  // 6. CHRONICLE RUNWAY (DROP #2 — 14 AI Girls: HUGE Debut Date + HUGE Contribution!)
  // =========================================================================
  function renderChronicleRunway(g, cfg, t, p, getImage) {
    const W = C.W, H = C.H, tall = H > W;
    const items = Array.isArray(cfg.items) ? cfg.items : [];
    if (!items.length) return;

    const total = items.length;
    const idx = Math.min(total - 1, Math.floor(p * total));
    const localP = C.clamp(p * total - idx, 0, 1);
    const it = items[idx];
    const hit = pulse(t);
    const enter = C.easeOut(C.clamp(localP / 0.24, 0, 1));
    const accent = it.accent || '#74C4FF';
    const bgCols = it.bg || ['#0A1224', '#162646', '#070B16'];
    const charRight = it.side ? (it.side === 'right') : (idx % 2 === 1);

    // 1) Per-AI editorial gradient + stars
    drawAuroraAndStars(g, W, H, t, 85, bgCols);

    // 2) Architectural glass spotlight prism
    g.save();
    const beamX = tall ? W * 0.5 : (charRight ? W * 0.72 : W * 0.28);
    const beamG = g.createLinearGradient(beamX, 0, beamX, H);
    beamG.addColorStop(0, C.rgbaFromHex(accent, 0.34 + hit * 0.12));
    beamG.addColorStop(0.65, C.rgbaFromHex(accent, 0.10));
    beamG.addColorStop(1, 'rgba(0,0,0,0)');
    g.fillStyle = beamG;
    g.beginPath();
    g.moveTo(beamX - (tall ? 150 : 170), 0);
    g.lineTo(beamX + (tall ? 150 : 170), 0);
    g.lineTo(beamX + (tall ? 430 : 450), H);
    g.lineTo(beamX - (tall ? 430 : 450), H);
    g.closePath();
    g.fill();

    g.strokeStyle = C.rgbaFromHex(accent, 0.24);
    g.lineWidth = 2;
    for (let s = -1; s <= 1; s++) {
      g.beginPath();
      g.moveTo(beamX + s * 210 - 150, 0);
      g.lineTo(beamX + s * 210 + 170, H);
      g.stroke();
    }
    g.restore();

    // 3) Colossal ghosted debut YEAR behind character
    const yearBig = String(it.debut || '2023').slice(0, 4);
    g.save();
    g.font = `900 ${tall ? 300 : 430}px ${FONT_MONO}`;
    g.textAlign = 'center';
    g.textBaseline = 'middle';
    g.fillStyle = C.rgbaFromHex(accent, 0.10 + hit * 0.04);
    const ghostX = tall ? W * 0.5 : (charRight ? W * 0.32 : W * 0.68);
    const ghostY = tall ? H * 0.26 : H * 0.45;
    g.fillText(yearBig, ghostX, ghostY);
    g.restore();

    // 4) 36-bar beat-synced translucent audio spectrum equalizer
    g.save();
    const bars = 36;
    const eqBaseY = tall ? H * 0.72 : H * 0.85;
    const barGap = W / bars;
    for (let b = 0; b < bars; b++) {
      const wave = 0.35 + 0.65 * Math.abs(Math.sin(t * 7.2 + b * 0.65 + idx * 1.3));
      const bh = (20 + wave * (tall ? 95 : 128)) * (0.65 + hit * 0.65);
      g.fillStyle = C.rgbaFromHex(accent, 0.18 + wave * 0.18);
      g.fillRect(b * barGap + 4, eqBaseY - bh, Math.max(4, barGap - 8), bh);
    }
    g.restore();

    // 5) Full-body character artwork
    const img = getImage(it.src);
    if (img) {
      const beatScale = 1.0 + 0.036 * localP + hit * 0.020;
      const targetH = Math.round((tall ? (it.vertical_height || 960) : (it.height || 900)) * beatScale);
      const asp = (img.naturalWidth || img.width || 1) / Math.max(1, img.naturalHeight || img.height || 1);
      const targetW = Math.round(targetH * asp);
      const slideX = (1 - enter) * (charRight ? 75 : -75);
      const px = tall ? W * 0.5 + slideX * 0.5 : (charRight ? W * 0.73 : W * 0.27) + slideX;
      const py = tall ? H * 0.72 : H * 1.02;

      const halo = g.createRadialGradient(px, py - targetH * 0.52, 20, px, py - targetH * 0.52, targetH * 0.46);
      halo.addColorStop(0, C.rgbaFromHex(accent, 0.34));
      halo.addColorStop(1, C.rgbaFromHex(accent, 0));
      g.fillStyle = halo;
      g.beginPath();
      g.arc(px, py - targetH * 0.52, targetH * 0.46, 0, Math.PI * 2);
      g.fill();

      g.drawImage(img, px - targetW * 0.5, py - targetH, targetW, targetH);
    }

    // 6) Bottom dark glass scrim for ultra-crisp big typography & timeline
    const scrimH = tall ? 660 : 270;
    const fg = g.createLinearGradient(0, H - scrimH, 0, H);
    fg.addColorStop(0, 'rgba(5, 8, 16, 0)');
    fg.addColorStop(0.32, 'rgba(5, 8, 16, 0.84)');
    fg.addColorStop(1, 'rgba(4, 6, 12, 0.97)');
    g.fillStyle = fg;
    g.fillRect(0, H - scrimH, W, scrimH);

    // 7) HUGE DEBUT DATE + BIGGEST CONTRIBUTION HERO TYPOGRAPHY!
    g.save();
    g.globalAlpha = C.clamp(enter * 1.3, 0, 1);
    const numTag = `${String(idx + 1).padStart(2, '0')} / ${String(total).padStart(2, '0')}`;
    const debutStr = String(it.debut || '2023');
    const contribLines = Array.isArray(it.contrib_lines) && it.contrib_lines.length
      ? it.contrib_lines
      : [String(it.milestone || '')];

    if (!tall) {
      // 16:9 Wide Blockbuster Info Column (left or right opposite character)
      const tx = charRight ? 105 : W - 105;
      const align = charRight ? 'left' : 'right';
      g.textAlign = align;
      g.textBaseline = 'middle';

      // Top index + debut tag
      g.font = `700 24px ${FONT_MONO}`;
      g.fillStyle = 'rgba(220, 234, 255, 0.68)';
      g.fillText(`AI CHRONICLE  ·  ${numTag}  ·  FIRST DEBUT`, tx, 94);

      // MASSIVE GLOWING DEBUT DATE (110px!)
      const dateY = 232;
      g.font = `900 112px ${FONT_MONO}`;
      g.fillStyle = accent;
      g.shadowColor = C.rgbaFromHex(accent, 0.55);
      g.shadowBlur = 22;
      g.fillText(debutStr, tx, dateY);
      g.shadowBlur = 0;

      // Optional sub-note (e.g. ERNIE 1.0 -> 2023.03 文心一言)
      if (it.debut_note) {
        g.font = `700 24px ${FONT_SANS}`;
        g.fillStyle = 'rgba(230, 240, 255, 0.78)';
        g.fillText(String(it.debut_note), tx, dateY + 66);
      }

      // Bold Model Name + Lab
      const nameY = it.debut_note ? 416 : 395;
      g.font = `900 96px ${FONT_SANS}`;
      g.fillStyle = '#FFFFFF';
      g.fillText(String(it.name || ''), tx, nameY);

      g.font = `700 30px ${FONT_SANS}`;
      g.fillStyle = accent;
      g.fillText(String(it.lab || ''), tx, nameY + 66);

      // Thick glowing accent divider
      const divY = nameY + 114;
      g.fillStyle = accent;
      g.fillRect(charRight ? tx : tx - 180, divY, 180, 5);

      // HUGE TWO-LINE BIGGEST CONTRIBUTION (56px bold!)
      const contribStartY = divY + 72;
      contribLines.forEach((rawLn, li) => {
        const yPos = contribStartY + li * 74;
        const tokens = [];
        String(rawLn).split(/(【[^】]+】)/).forEach((seg) => {
          if (!seg) return;
          const isKw = seg.startsWith('【') && seg.endsWith('】');
          tokens.push({ text: isKw ? seg.slice(1, -1) : seg, kw: isKw });
        });
        g.font = `900 56px ${FONT_SERIF}`;
        let totalW = 0;
        tokens.forEach((tk) => { totalW += g.measureText(tk.text).width; });
        let curX = charRight ? tx : (tx - totalW);
        g.textAlign = 'left';
        tokens.forEach((tk) => {
          const tw = g.measureText(tk.text).width;
          g.fillStyle = 'rgba(4, 7, 14, 0.85)';
          g.fillText(tk.text, curX + 2, yPos + 3);
          g.fillStyle = tk.kw ? accent : '#FFFFFF';
          g.fillText(tk.text, curX, yPos);
          curX += tw;
        });
        g.textAlign = align;
      });
    } else {
      // 9:16 Vertical: MASSIVE Debut Date at Top + BIG Contribution Card at Bottom!
      g.textBaseline = 'middle';
      g.font = `700 24px ${FONT_MONO}`;
      g.fillStyle = 'rgba(225, 236, 255, 0.70)';
      g.textAlign = 'left';
      g.fillText('FIRST DEBUT', 54, 106);
      g.textAlign = 'right';
      g.fillText(numTag, W - 54, 106);

      // HUGE 98px Debut Date top-center!
      g.textAlign = 'center';
      g.font = `900 98px ${FONT_MONO}`;
      g.fillStyle = accent;
      g.shadowColor = C.rgbaFromHex(accent, 0.55);
      g.shadowBlur = 22;
      g.fillText(debutStr, W * 0.5, 192);
      g.shadowBlur = 0;

      if (it.debut_note) {
        g.font = `700 24px ${FONT_SANS}`;
        g.fillStyle = 'rgba(232, 240, 255, 0.82)';
        g.fillText(String(it.debut_note), W * 0.5, 256);
      }

      // Bottom Blockbuster Model Name + HUGE 2-Line Contribution
      const nameY = H - 462;
      g.font = `700 28px ${FONT_SANS}`;
      g.fillStyle = accent;
      g.fillText(String(it.lab || ''), W * 0.5, nameY - 58);

      g.font = `900 84px ${FONT_SANS}`;
      g.fillStyle = '#FFFFFF';
      g.fillText(String(it.name || ''), W * 0.5, nameY + 12);

      contribLines.forEach((rawLn, li) => {
        drawHighlightedLine(g, rawLn, W * 0.5, nameY + 96 + li * 66, 48, '#FFFFFF', accent, FONT_SERIF);
      });
    }
    g.restore();

    // 8) Bottom Chronological 14-Node Timeline Scrubber!
    g.save();
    const tlY = tall ? H - 140 : H - 88;
    const tlX0 = tall ? 56 : 105;
    const tlX1 = W - tlX0;
    const tlSpan = tlX1 - tlX0;
    const activeX = tlX0 + (idx / Math.max(1, total - 1)) * tlSpan;

    g.strokeStyle = 'rgba(255, 255, 255, 0.22)';
    g.lineWidth = 3;
    g.beginPath(); g.moveTo(tlX0, tlY); g.lineTo(tlX1, tlY); g.stroke();

    const railG = g.createLinearGradient(tlX0, tlY, activeX, tlY);
    railG.addColorStop(0, '#F5C45E');
    railG.addColorStop(1, accent);
    g.strokeStyle = railG;
    g.lineWidth = 4.5;
    g.beginPath(); g.moveTo(tlX0, tlY); g.lineTo(activeX, tlY); g.stroke();

    for (let i = 0; i < total; i++) {
      const nx = tlX0 + (i / Math.max(1, total - 1)) * tlSpan;
      const isCur = i === idx;
      const isPast = i < idx;
      const sz = isCur ? 11 + hit * 3 : (isPast ? 6 : 5);
      g.save();
      g.translate(nx, tlY);
      g.rotate(Math.PI * 0.25);
      g.fillStyle = isCur ? '#FFFFFF' : (isPast ? '#F5C45E' : 'rgba(255,255,255,0.34)');
      if (isCur) {
        g.shadowColor = accent;
        g.shadowBlur = 16;
      }
      g.fillRect(-sz * 0.5, -sz * 0.5, sz, sz);
      g.restore();

      if (isCur || i === 0 || i === total - 1) {
        g.font = `${isCur ? '800' : '600'} ${tall ? 20 : 19}px ${FONT_MONO}`;
        g.textAlign = i === 0 ? 'left' : (i === total - 1 ? 'right' : 'center');
        g.textBaseline = 'top';
        g.fillStyle = isCur ? '#FFFFFF' : 'rgba(210, 224, 245, 0.55)';
        const lbl = String(items[i].debut || '').slice(0, 7);
        if (isCur || Math.abs(nx - activeX) > 105) {
          g.fillText(lbl, nx, tlY + 18);
        }
      }
    }
    g.restore();
  }

  // =========================================================================
  // 7. PANORAMIC GALLERY (Finale: Constellation Web OR 13-AI Horizontal Pan!)
  // =========================================================================
  function renderPanoramicGallery(g, cfg, t, p, getImage) {
    const W = C.W, H = C.H, tall = H > W;
    const hit = pulse(t);
    const cast = Array.isArray(cfg.cast) ? cfg.cast : [];

    drawAuroraAndStars(g, W, H, t, 200, ['#040814', '#0E1934', '#080D1C']);

    if (cfg.mode === 'constellation_web') {
      // 13 luminous chronological star nodes connecting across the night sky
      const n = cast.length || 13;
      const nodes = [];
      const cx = W * 0.5;
      const cy = H * (tall ? 0.42 : 0.43);
      const rx = W * (tall ? 0.40 : 0.39);
      const ry = H * (tall ? 0.24 : 0.29);

      for (let i = 0; i < n; i++) {
        const u = i / Math.max(1, n - 1);
        let nx, ny;
        if (tall) {
          // Vertical ascending S-constellation from bottom (2018.06) to top (2023.12) — zero label crowding!
          const colLane = i % 2 === 0 ? -1 : 1;
          nx = cx + colLane * (W * 0.24) + Math.sin(u * Math.PI * 3.0) * (W * 0.08);
          ny = H * 0.66 - u * (H * 0.52);
        } else {
          // Graceful S-wave constellation arc from left (2018) to right (2023.12)
          nx = cx + (u - 0.5) * rx * 2;
          ny = cy + Math.sin(u * Math.PI * 2.2 - 0.5) * ry * 0.72 + Math.cos(u * Math.PI * 3.7) * ry * 0.25;
        }
        nodes.push({
          x: nx,
          y: ny,
          name: (cast[i] && cast[i].name) || `AI-${i + 1}`,
          debut: (cast[i] && cast[i].debut) || '',
          accent: (cast[i] && cast[i].accent) || '#F5C45E',
        });
      }

      const reveal = C.easeOut(C.clamp(p / 0.62, 0, 1)) * (n - 1);

      g.save();
      // Constellation filaments connecting chronological neighbors + harmonic cross-links
      for (let i = 0; i < n - 1; i++) {
        const segU = C.clamp(reveal - i, 0, 1);
        if (segU <= 0) break;
        const a = nodes[i], b = nodes[i + 1];
        const ex = C.lerp(a.x, b.x, segU);
        const ey = C.lerp(a.y, b.y, segU);
        const lg = g.createLinearGradient(a.x, a.y, b.x, b.y);
        lg.addColorStop(0, C.rgbaFromHex(a.accent, 0.85));
        lg.addColorStop(1, C.rgbaFromHex(b.accent, 0.85));
        g.strokeStyle = lg;
        g.lineWidth = 3.2;
        g.shadowColor = b.accent;
        g.shadowBlur = 12;
        g.beginPath(); g.moveTo(a.x, a.y); g.lineTo(ex, ey); g.stroke();
      }
      // Subtle harmonic cross-constellation filaments
      g.shadowBlur = 0;
      for (let i = 0; i < n - 3; i += 2) {
        if (reveal < i + 3) break;
        g.strokeStyle = 'rgba(138, 212, 255, 0.14)';
        g.lineWidth = 1.2;
        g.beginPath();
        g.moveTo(nodes[i].x, nodes[i].y);
        g.lineTo(nodes[i + 3].x, nodes[i + 3].y);
        g.stroke();
      }

      // Draw glowing named stars
      nodes.forEach((nd, i) => {
        const pop = C.easeOut(C.clamp(reveal - i + 0.65, 0, 1));
        if (pop <= 0.01) return;
        const r = (18 + hit * 7) * pop;
        const rg = g.createRadialGradient(nd.x, nd.y, 1, nd.x, nd.y, r * 2.2);
        rg.addColorStop(0, '#FFFFFF');
        rg.addColorStop(0.32, C.rgbaFromHex(nd.accent, 0.88));
        rg.addColorStop(1, C.rgbaFromHex(nd.accent, 0));
        g.fillStyle = rg;
        g.beginPath(); g.arc(nd.x, nd.y, r * 2.2, 0, Math.PI * 2); g.fill();
        g.fillStyle = '#FFFFFF';
        g.beginPath(); g.arc(nd.x, nd.y, 5.5 * pop, 0, Math.PI * 2); g.fill();

        if (tall) {
          const onLeft = nd.x < cx;
          const lx = nd.x + (onLeft ? -28 : 28);
          g.globalAlpha = pop;
          g.textAlign = onLeft ? 'right' : 'left';
          g.textBaseline = 'middle';
          g.font = `800 25px ${FONT_SANS}`;
          g.fillStyle = '#FFFFFF';
          g.fillText(nd.name, lx, nd.y - 10);
          g.font = `600 18px ${FONT_MONO}`;
          g.fillStyle = nd.accent;
          g.fillText(String(nd.debut).slice(0, 7), lx, nd.y + 16);
          g.globalAlpha = 1;
        } else {
          const above = i % 2 === 0;
          const ly = nd.y + (above ? -34 : 38);
          g.globalAlpha = pop;
          g.textAlign = 'center';
          g.textBaseline = 'middle';
          g.font = `800 24px ${FONT_SANS}`;
          g.fillStyle = '#FFFFFF';
          g.fillText(nd.name, nd.x, ly);
          g.font = `600 16px ${FONT_MONO}`;
          g.fillStyle = nd.accent;
          g.fillText(String(nd.debut).slice(0, 7), nd.x, ly + (above ? -24 : 24));
          g.globalAlpha = 1;
        }
      });
      g.restore();

      // Centered poetic title lockup below constellation
      const capY = H * (tall ? 0.76 : 0.80);
      g.save();
      g.globalAlpha = C.easeOut(C.clamp((p - 0.16) / 0.24, 0, 1));
      if (cfg.headline) {
        g.font = `900 ${tall ? 64 : 68}px ${FONT_SERIF}`;
        g.fillStyle = '#FFF7E6';
        g.textAlign = 'center';
        g.textBaseline = 'middle';
        g.fillText(String(cfg.headline), W * 0.5, capY);
      }
      if (cfg.sub) {
        drawHighlightedLine(g, cfg.sub, W * 0.5, capY + (tall ? 82 : 74), tall ? 42 : 42, '#DCE7F8', '#F6C25B', FONT_SERIF);
      }
      g.restore();
      return;
    }

    // Mode B: GALLERY PAN — Silky slow cinema tracking camera across ALL 14 AI-girls in debut order!
    const horizonY = tall ? H * 0.73 : H * 0.81;
    drawPerspectiveGrid(g, W, H, horizonY, t * 0.32, 'rgba(116, 188, 255, 0.18)');

    const count = cast.length;
    const spacing = tall ? 400 : 420;
    const charH = tall ? 820 : 700;
    const spanW = (count - 1) * spacing;
    // Start & end with the viewport already filled (no empty half-screen travel!), cutting pan velocity by ~3x for crisp 30fps clarity!
    const edgeInset = Math.min(spanW * 0.35, tall ? W * 0.24 : W * 0.34);
    const panU = C.easeInOut(C.clamp((p - 0.02) / 0.96, 0, 1));
    const camX = C.lerp(edgeInset, spanW - edgeInset, panU);
    const floorY = tall ? H * 0.75 : H * 0.84;

    // Draw each visible character on the panoramic luminous walkway
    cast.forEach((it, i) => {
      const worldX = i * spacing;
      const sx = W * 0.5 + (worldX - camX);
      if (sx < -420 || sx > W + 420) return;

      const accent = it.accent || '#74C4FF';
      const img = getImage(it.src);

      g.save();
      // Luminous floor pedestal ring
      const ped = g.createRadialGradient(sx, floorY, 6, sx, floorY, 165);
      ped.addColorStop(0, C.rgbaFromHex(accent, 0.48 + hit * 0.14));
      ped.addColorStop(0.55, C.rgbaFromHex(accent, 0.14));
      ped.addColorStop(1, C.rgbaFromHex(accent, 0));
      g.fillStyle = ped;
      g.beginPath();
      g.ellipse(sx, floorY, 165, 28, 0, 0, Math.PI * 2);
      g.fill();

      // Subtle vertical spotlight column behind each character
      const colG = g.createLinearGradient(sx, floorY - charH * 1.1, sx, floorY);
      colG.addColorStop(0, 'rgba(0,0,0,0)');
      colG.addColorStop(0.5, C.rgbaFromHex(accent, 0.12));
      colG.addColorStop(1, C.rgbaFromHex(accent, 0.24));
      g.fillStyle = colG;
      g.fillRect(sx - 120, floorY - charH * 1.05, 240, charH * 1.05);

      if (img) {
        const asp = (img.naturalWidth || img.width || 1) / Math.max(1, img.naturalHeight || img.height || 1);
        const breathe = Math.sin(t * 2.2 + i * 0.9) * 4;
        const dh = charH;
        const dw = dh * asp;

        // Soft mirrored glass-floor reflection!
        g.save();
        g.beginPath();
        g.rect(sx - dw * 0.55, floorY, dw * 1.1, 190);
        g.clip();
        g.translate(sx, floorY);
        g.scale(1, -0.36);
        g.globalAlpha = 0.22;
        g.drawImage(img, -dw * 0.5, -dh, dw, dh);
        g.restore();

        // Main character
        g.drawImage(img, sx - dw * 0.5, floorY - dh + breathe, dw, dh);
      }

      // Pedestal debut tag below feet
      g.textAlign = 'center';
      g.textBaseline = 'middle';
      g.font = `800 ${tall ? 30 : 28}px ${FONT_SANS}`;
      g.fillStyle = '#FFFFFF';
      g.fillText(String(it.name || ''), sx, floorY + 42);
      g.font = `700 ${tall ? 22 : 20}px ${FONT_MONO}`;
      g.fillStyle = accent;
      g.fillText(String(it.debut || '').slice(0, 7), sx, floorY + 74);
      g.restore();
    });

    // Top subtle cinematic caption banner
    if (cfg.top_quote) {
      const topScrim = g.createLinearGradient(0, 0, 0, tall ? 300 : 200);
      topScrim.addColorStop(0, 'rgba(4, 7, 15, 0.86)');
      topScrim.addColorStop(1, 'rgba(4, 7, 15, 0)');
      g.fillStyle = topScrim;
      g.fillRect(0, 0, W, tall ? 300 : 200);

      drawHighlightedLine(g, cfg.top_quote, W * 0.5, tall ? 165 : 88, tall ? 37 : 46, '#F4F7FF', '#F6C25B', FONT_SERIF);
    }

    // Bottom progress mini-bar showing pan position across 2018 -> 2023.12
    const barY = H - (tall ? 105 : 44);
    const barW = tall ? W - 140 : 620;
    const barX = (W - barW) * 0.5;
    g.save();
    g.fillStyle = 'rgba(255, 255, 255, 0.16)';
    g.beginPath(); g.roundRect(barX, barY, barW, 4, 2); g.fill();
    g.fillStyle = '#F6C25B';
    g.beginPath(); g.roundRect(barX, barY, Math.max(12, barW * panU), 4, 2); g.fill();
    g.restore();
  }

  function render(g, comp, t, p, getImage) {
    const cfg = comp.cyber_stage;
    if (!cfg || typeof cfg !== 'object') return;
    switch (cfg.layout) {
      case 'monolith_title':
        renderMonolithTitle(g, cfg, t, p, getImage, false);
        break;
      case 'cyber_poster':
        renderMonolithTitle(g, cfg, t, p, getImage, true);
        break;
      case 'crt_terminal':
        renderCrtTerminal(g, cfg, t, p);
        break;
      case 'cryo_winter':
        renderCryoWinter(g, cfg, t, p);
        break;
      case 'neural_burst':
        renderNeuralBurst(g, cfg, t, p);
        break;
      case 'pose_snap':
        renderPoseSnap(g, cfg, t, p, getImage);
        break;
      case 'chronicle_runway':
        renderChronicleRunway(g, cfg, t, p, getImage);
        break;
      case 'panoramic_gallery':
        renderPanoramicGallery(g, cfg, t, p, getImage);
        break;
    }
  }

  global.CineCyber = { render, pulse };
})(window);
