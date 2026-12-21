/**
 * CineLoom Classic Built-in Scenes (100% 向下兼容 V4 初代 6 个经典全程序化场景).
 */
(function (global) {
  'use strict';

  const C = global.CineCore;
  const W = C.W, H = C.H;
  const { STARS, RAIN, PETALS, EMBERS } = C.POOLS;

  function renderCourtyardHook(ctx, t, p) {
    const sky = ctx.createLinearGradient(0, 0, 0, H);
    sky.addColorStop(0, '#070C17');
    sky.addColorStop(0.55, '#132036');
    sky.addColorStop(1, '#1B2535');
    ctx.fillStyle = sky;
    ctx.fillRect(0, 0, W, H);

    STARS.slice(0, 75).forEach((st) => {
      const tw = 0.35 + 0.55 * (0.5 + 0.5 * Math.sin(t * 2.4 + st.ph));
      ctx.fillStyle = st.col;
      ctx.globalAlpha = tw * 0.55;
      ctx.beginPath();
      ctx.arc(st.x, st.y * 0.72, st.r * 0.85, 0, Math.PI * 2);
      ctx.fill();
    });
    ctx.globalAlpha = 1;

    const mx = 1610, my = 148;
    const moonHalo = ctx.createRadialGradient(mx, my, 42, mx, my, 420);
    moonHalo.addColorStop(0, 'rgba(255,244,208,0.42)');
    moonHalo.addColorStop(0.32, 'rgba(218,225,245,0.14)');
    moonHalo.addColorStop(1, 'rgba(20,30,52,0)');
    ctx.fillStyle = moonHalo;
    ctx.fillRect(mx - 420, 0, 840, 620);

    ctx.fillStyle = '#FFF5D6';
    ctx.beginPath();
    ctx.arc(mx, my, 64, 0, Math.PI * 2);
    ctx.fill();

    C.drawCloud(ctx, 520 + t * 14, 175, 1.35, '#1C2A40', 0.42);
    C.drawCloud(ctx, 1280 + t * 10, 230, 1.15, '#1D2D46', 0.36);

    C.drawHills(ctx, 700, 68, 0.0024, 0.6, '#152030');
    C.drawHills(ctx, 750, 38, 0.0038, 2.2, '#1C2634');

    const floorG = ctx.createLinearGradient(0, 748, 0, H);
    floorG.addColorStop(0, '#1D222D');
    floorG.addColorStop(1, '#0F131B');
    ctx.fillStyle = floorG;
    ctx.fillRect(0, 748, W, H - 748);

    ctx.fillStyle = '#262C36';
    ctx.fillRect(0, 635, W, 118);
    ctx.fillStyle = '#1B2028';
    ctx.fillRect(0, 628, W, 10);

    const hx = 975, hy = 355;
    ctx.fillStyle = '#272628';
    ctx.beginPath();
    ctx.moveTo(hx - 60, hy + 150);
    ctx.lineTo(hx + 70, hy);
    ctx.lineTo(hx + 455, hy);
    ctx.lineTo(hx + 585, hy + 150);
    ctx.closePath();
    ctx.fill();

    const wallG = ctx.createLinearGradient(hx, hy + 150, hx + 520, hy + 400);
    wallG.addColorStop(0, '#4B443B');
    wallG.addColorStop(1, '#312C28');
    ctx.fillStyle = wallG;
    ctx.fillRect(hx + 18, hy + 150, 488, 246);

    const wx = hx + 72, wy = hy + 216;
    const winGlow = ctx.createRadialGradient(wx + 60, wy + 55, 10, wx + 60, wy + 55, 180);
    winGlow.addColorStop(0, 'rgba(255,212,126,0.34)');
    winGlow.addColorStop(1, 'rgba(255,190,90,0)');
    ctx.fillStyle = winGlow;
    ctx.fillRect(wx - 110, wy - 90, 340, 290);

    ctx.fillStyle = '#F3CD80';
    ctx.fillRect(wx, wy, 124, 110);
    ctx.strokeStyle = '#383028';
    ctx.lineWidth = 5;
    ctx.strokeRect(wx, wy, 124, 110);
    for (let gx = wx + 31; gx < wx + 120; gx += 31) {
      ctx.beginPath(); ctx.moveTo(gx, wy); ctx.lineTo(gx, wy + 110); ctx.stroke();
    }
    ctx.beginPath(); ctx.moveTo(wx, wy + 55); ctx.lineTo(wx + 124, wy + 55); ctx.stroke();

    const dx = hx + 272, dy = hy + 178, dw = 122, dh = 218;
    const flicker = 0.94 + 0.06 * Math.sin(t * 7.5) + 0.03 * Math.cos(t * 13.0);
    const doorG = ctx.createLinearGradient(dx, dy, dx, dy + dh);
    doorG.addColorStop(0, '#FFE4A6');
    doorG.addColorStop(1, '#EAA84C');
    ctx.fillStyle = doorG;
    ctx.fillRect(dx, dy, dw, dh);

    const beamG = ctx.createLinearGradient(dx + dw * 0.5, dy + dh, dx + dw * 0.5 + 90, H);
    beamG.addColorStop(0, `rgba(248, 198, 108, ${(0.58 * flicker).toFixed(3)})`);
    beamG.addColorStop(0.55, `rgba(222, 165, 80, ${(0.22 * flicker).toFixed(3)})`);
    beamG.addColorStop(1, 'rgba(200, 145, 70, 0.03)');
    ctx.fillStyle = beamG;
    ctx.beginPath();
    ctx.moveTo(dx, dy + dh);
    ctx.lineTo(dx + dw, dy + dh);
    ctx.lineTo(dx + dw + 215, H);
    ctx.lineTo(dx - 85, H);
    ctx.closePath();
    ctx.fill();

    const px = hx + 212 + Math.sin(t * 0.55) * 4;
    const py = hy + 398;
    ctx.fillStyle = 'rgba(8,10,16,0.45)';
    ctx.beginPath(); ctx.ellipse(px - 22, py + 4, 46, 10, 0, 0, Math.PI * 2); ctx.fill();
    ctx.fillStyle = '#3D3B3A';
    ctx.beginPath();
    ctx.moveTo(px - 22, py - 185); ctx.lineTo(px + 22, py - 185); ctx.lineTo(px + 34, py); ctx.lineTo(px - 28, py);
    ctx.closePath(); ctx.fill();
    ctx.fillStyle = '#5C4A42';
    ctx.beginPath();
    ctx.moveTo(px - 22, py - 185); ctx.lineTo(px + 14, py - 178); ctx.lineTo(px + 24, py - 58); ctx.lineTo(px - 26, py - 68);
    ctx.closePath(); ctx.fill();
    ctx.fillStyle = '#CFA586';
    ctx.beginPath(); ctx.arc(px + 2, py - 216, 22, 0, Math.PI * 2); ctx.fill();
    ctx.fillStyle = '#222124';
    ctx.beginPath(); ctx.arc(px - 3, py - 222, 23, Math.PI * 0.72, Math.PI * 1.98); ctx.fill();
    ctx.fillStyle = '#2B292D';
    ctx.beginPath();
    ctx.moveTo(px - 10, py - 204);
    ctx.quadraticCurveTo(px + 16, py - 196, px + 22, py - 172);
    ctx.quadraticCurveTo(px + 6, py - 165, px - 8, py - 184);
    ctx.closePath(); ctx.fill();

    const sway = Math.sin(t * 2.1) * 7;
    const lx = px + 54 + sway;
    const ly = py - 108;
    ctx.strokeStyle = '#3D3B3A';
    ctx.lineWidth = 11; ctx.lineCap = 'round';
    ctx.beginPath(); ctx.moveTo(px + 12, py - 164); ctx.lineTo(px + 48, py - 134); ctx.stroke();
    ctx.strokeStyle = '#9C7B48'; ctx.lineWidth = 2.5;
    ctx.beginPath(); ctx.moveTo(px + 48, py - 134); ctx.lineTo(lx, ly - 14); ctx.stroke();

    const lGlow = ctx.createRadialGradient(lx, ly, 4, lx, ly, 125 * flicker);
    lGlow.addColorStop(0, 'rgba(255,222,126,0.92)');
    lGlow.addColorStop(0.28, 'rgba(246,158,64,0.36)');
    lGlow.addColorStop(1, 'rgba(246,158,64,0)');
    ctx.fillStyle = lGlow;
    ctx.beginPath(); ctx.arc(lx, ly, 125 * flicker, 0, Math.PI * 2); ctx.fill();
    ctx.fillStyle = '#FFE8A3';
    ctx.beginPath(); ctx.ellipse(lx, ly, 11, 15, 0, 0, Math.PI * 2); ctx.fill();

    ctx.save();
    ctx.strokeStyle = '#151218'; ctx.lineCap = 'round'; ctx.lineWidth = 18;
    ctx.beginPath(); ctx.moveTo(220, 760); ctx.quadraticCurveTo(210, 560, 290, 415); ctx.stroke();
    ctx.lineWidth = 11;
    ctx.beginPath(); ctx.moveTo(232, 590); ctx.quadraticCurveTo(135, 515, 52, 468); ctx.stroke();
    ctx.beginPath(); ctx.moveTo(255, 505); ctx.quadraticCurveTo(368, 445, 478, 395); ctx.stroke();
    ctx.restore();

    PETALS.slice(0, 42).forEach((pt) => {
      const px2 = (pt.x + t * pt.vx + Math.sin(t * 1.8 + pt.ph) * 24) % 1080;
      const py2 = 160 + ((pt.y + t * pt.vy) % 720);
      ctx.save();
      ctx.translate(px2, py2);
      ctx.rotate(t * 1.2 + pt.ph);
      ctx.fillStyle = pt.col;
      ctx.beginPath(); ctx.ellipse(0, 0, pt.r, pt.r * 0.56, 0, 0, Math.PI * 2); ctx.fill();
      ctx.restore();
    });
  }

  function renderRainyRiverBoat(ctx, t, p) {
    const horizon = 505;
    const sky = ctx.createLinearGradient(0, 0, 0, horizon);
    sky.addColorStop(0, '#4E5B64');
    sky.addColorStop(1, '#68757E');
    ctx.fillStyle = sky;
    ctx.fillRect(0, 0, W, horizon);

    C.drawCloud(ctx, ((340 + t * 24) % (W + 400)) - 200, 128, 1.45, '#303940', 0.42);
    C.drawCloud(ctx, ((1020 + t * 18) % (W + 400)) - 200, 235, 1.8, '#283138', 0.46);
    C.drawCloud(ctx, ((1520 + t * 28) % (W + 400)) - 200, 165, 1.25, '#323B42', 0.38);
    C.drawHills(ctx, horizon + 14, 72, 0.0029, 1.1, '#263943');

    const seaG = ctx.createLinearGradient(0, horizon, 0, H);
    seaG.addColorStop(0, '#243C48');
    seaG.addColorStop(1, '#192C36');
    ctx.fillStyle = seaG;
    ctx.fillRect(0, horizon, W, H - horizon);

    ctx.strokeStyle = 'rgba(182, 206, 214, 0.24)';
    ctx.lineWidth = 2.6; ctx.lineCap = 'round';
    for (let row = 0; row < 7; row++) {
      const wy = horizon + 46 + row * 78;
      const spd = (row % 2 === 0 ? -1 : 1) * (20 + row * 5);
      for (let col = -1; col < 14; col++) {
        const wx = ((col * 168 + row * 72 + t * spd) % (W + 220) + (W + 220)) % (W + 220) - 110;
        const bob = Math.sin(t * 2.2 + col + row) * 3.5;
        ctx.beginPath(); ctx.arc(wx, wy + bob, 16 + row * 1.4, Math.PI * 1.12, Math.PI * 1.88); ctx.stroke();
      }
    }

    const shipX = C.lerp(830, 1210, C.easeInOut(p));
    const shipY = 632 + Math.sin(t * 2.4) * 9;
    const pitch = Math.sin(t * 2.1 + 0.5) * 0.038;

    ctx.save();
    ctx.fillStyle = 'rgba(232, 240, 244, 0.72)';
    for (let fi = 0; fi < 11; fi++) {
      const fx = shipX - 190 + fi * 38 + Math.sin(t * 4.5 + fi) * 5;
      const fy = shipY + 34 + Math.cos(t * 3.8 + fi * 0.9) * 2.5;
      ctx.beginPath(); ctx.ellipse(fx, fy, 24, 6.5, 0, 0, Math.PI * 2); ctx.fill();
    }
    ctx.restore();

    ctx.save();
    ctx.translate(shipX, shipY);
    ctx.rotate(pitch);
    C.drawSmoke(ctx, 10, -162, t, 8, -95, 190, 26, '#232A30');

    ctx.strokeStyle = '#332C28'; ctx.lineWidth = 7;
    ctx.beginPath(); ctx.moveTo(-78, -24); ctx.lineTo(-78, -268); ctx.stroke();
    ctx.beginPath(); ctx.moveTo(86, -24); ctx.lineTo(86, -252); ctx.stroke();

    const billow = Math.sin(t * 3.2) * 8;
    const drawSail = (mx, topY, w, h) => {
      ctx.fillStyle = '#EFE9DC';
      ctx.beginPath();
      ctx.moveTo(mx - w * 0.5, topY);
      ctx.lineTo(mx + w * 0.5, topY);
      ctx.quadraticCurveTo(mx + w * 0.5 + 14 + billow, topY + h * 0.5, mx + w * 0.48, topY + h);
      ctx.lineTo(mx - w * 0.52, topY + h);
      ctx.quadraticCurveTo(mx - w * 0.52 + 12 + billow, topY + h * 0.5, mx - w * 0.5, topY);
      ctx.closePath(); ctx.fill();
    };
    drawSail(-78, -245, 76, 56); drawSail(-78, -178, 86, 60); drawSail(-78, -108, 94, 64);
    drawSail(86, -230, 72, 54); drawSail(86, -166, 82, 58); drawSail(86, -98, 88, 60);

    ctx.fillStyle = '#1E252B'; ctx.fillRect(-10, -166, 36, 146);
    ctx.fillStyle = '#A64632'; ctx.fillRect(-10, -142, 36, 14);
    ctx.strokeStyle = '#3D2B22'; ctx.lineWidth = 6;
    ctx.beginPath(); ctx.moveTo(168, -16); ctx.lineTo(264, -76); ctx.stroke();

    ctx.fillStyle = '#1B2229';
    ctx.beginPath();
    ctx.moveTo(-188, -28); ctx.lineTo(192, -28); ctx.lineTo(164, 34); ctx.lineTo(-162, 34);
    ctx.closePath(); ctx.fill();

    for (let wi = -142; wi <= 132; wi += 28) {
      ctx.fillStyle = (wi === 26 || wi === 82) ? '#F7C96B' : '#E7E4DC';
      ctx.fillRect(wi, -10, 16, 13);
    }

    const bowGlow = ctx.createRadialGradient(178, -2, 6, 178, -2, 86);
    bowGlow.addColorStop(0, 'rgba(255, 212, 118, 0.92)');
    bowGlow.addColorStop(0.4, 'rgba(240, 165, 65, 0.34)');
    bowGlow.addColorStop(1, 'rgba(240, 165, 65, 0)');
    ctx.fillStyle = bowGlow;
    ctx.beginPath(); ctx.arc(178, -2, 86, 0, Math.PI * 2); ctx.fill();
    ctx.restore();

    ctx.fillStyle = '#0D131A';
    ctx.fillRect(0, 745, 340, 335);
    ctx.fillRect(0, 680, 340, 16);
    for (let rx = 28; rx <= 318; rx += 46) ctx.fillRect(rx, 690, 12, 62);
    ctx.beginPath(); ctx.arc(218, 578, 22, 0, Math.PI * 2); ctx.fill();
    ctx.beginPath();
    ctx.moveTo(192, 604); ctx.lineTo(244, 604); ctx.lineTo(256, 750); ctx.lineTo(180, 750);
    ctx.closePath(); ctx.fill();

    ctx.strokeStyle = 'rgba(218, 232, 240, 0.32)'; ctx.lineWidth = 1.8;
    RAIN.slice(0, 110).forEach((rd) => {
      const rx = ((rd.x - t * rd.spd * 0.24) % (W + 260) + (W + 260)) % (W + 260) - 80;
      const ry = (rd.y + t * rd.spd) % (H + 80) - 40;
      ctx.globalAlpha = rd.op;
      ctx.beginPath(); ctx.moveTo(rx, ry); ctx.lineTo(rx - rd.len * 0.22, ry + rd.len); ctx.stroke();
    });
    ctx.globalAlpha = 1;
  }

  function renderFourLanternsLoss(ctx, t, p) {
    const topC = C.mixRGB([76, 30, 26], [16, 18, 28], C.easeInOut(p));
    const midC = C.mixRGB([112, 48, 34], [28, 24, 34], C.easeInOut(p));
    const sky = ctx.createLinearGradient(0, 0, 0, 620);
    sky.addColorStop(0, topC);
    sky.addColorStop(1, midC);
    ctx.fillStyle = sky;
    ctx.fillRect(0, 0, W, 620);

    C.drawCloud(ctx, 560 - t * 18, 175, 1.9, '#1A1114', 0.46);
    C.drawCloud(ctx, 1360 - t * 14, 245, 2.2, '#1A1114', 0.42);
    C.drawHills(ctx, 630, 74, 0.0026, 2.5, '#1D1418');

    const waterG = ctx.createLinearGradient(0, 615, 0, H);
    waterG.addColorStop(0, '#14151D');
    waterG.addColorStop(1, '#080A10');
    ctx.fillStyle = waterG;
    ctx.fillRect(0, 615, W, H - 615);

    const extTimes = [-1.0, 0.20, 0.52, 0.78];
    const lxPos = [640, 960, 1280, 1580];
    const lyPos = [700, 725, 708, 735];

    lxPos.forEach((lx, idx) => {
      const ly = lyPos[idx] + Math.sin(t * 2.0 + idx * 1.4) * 5;
      const extAt = extTimes[idx];
      const alive = p < extAt;
      const dying = p >= extAt - 0.07 && p < extAt;

      ctx.fillStyle = '#0D0C10';
      ctx.beginPath(); ctx.ellipse(lx, ly + 18, 42, 12, 0, 0, Math.PI * 2); ctx.fill();
      ctx.fillStyle = '#2A2322';
      ctx.beginPath();
      ctx.moveTo(lx - 34, ly + 12); ctx.quadraticCurveTo(lx, ly + 30, lx + 34, ly + 12);
      ctx.lineTo(lx + 24, ly - 4); ctx.lineTo(lx - 24, ly - 4); ctx.closePath(); ctx.fill();

      if (alive) {
        const flk = dying ? (0.45 + 0.55 * Math.abs(Math.sin(t * 36))) : (0.9 + 0.1 * Math.sin(t * 9 + idx));
        const rad = (dying ? 95 : 155) * flk;
        const glow = ctx.createRadialGradient(lx, ly - 24, 6, lx, ly - 24, rad);
        glow.addColorStop(0, 'rgba(255,230,145,0.92)');
        glow.addColorStop(0.32, 'rgba(235,132,52,0.38)');
        glow.addColorStop(1, 'rgba(235,132,52,0)');
        ctx.fillStyle = glow;
        ctx.beginPath(); ctx.arc(lx, ly - 24, rad, 0, Math.PI * 2); ctx.fill();

        ctx.fillStyle = `rgba(242,165,72,${(0.22 * flk).toFixed(3)})`;
        for (let ri = 0; ri < 5; ri++) {
          ctx.beginPath(); ctx.ellipse(lx + Math.sin(t * 3 + ri) * 8, ly + 42 + ri * 22, 34 - ri * 4, 4, 0, 0, Math.PI * 2); ctx.fill();
        }
        const fh = (38 + Math.sin(t * 14 + idx) * 6) * flk;
        ctx.fillStyle = '#FFE89E';
        ctx.beginPath();
        ctx.moveTo(lx, ly - 8 - fh);
        ctx.quadraticCurveTo(lx + 15, ly - 18, lx, ly - 4);
        ctx.quadraticCurveTo(lx - 15, ly - 18, lx, ly - 8 - fh);
        ctx.fill();
      } else {
        C.drawSmoke(ctx, lx, ly - 10, t + idx * 0.7, 6, 36, 175, 16, '#8A868E');
      }
    });

    EMBERS.slice(0, 40).forEach((em) => {
      const ey = H - ((em.y + t * em.vy) % (H + 40));
      const ex = em.x + Math.sin(t * 1.8 + em.ph) * 28;
      ctx.fillStyle = '#F29D4B';
      ctx.globalAlpha = em.op * (1 - p * 0.55);
      ctx.beginPath(); ctx.arc(ex, ey, em.r, 0, Math.PI * 2); ctx.fill();
    });
    ctx.globalAlpha = 1;

    ctx.fillStyle = '#07070A';
    ctx.beginPath();
    ctx.moveTo(60, H);
    ctx.quadraticCurveTo(105, 720, 215, 650);
    ctx.quadraticCurveTo(320, 620, 392, 680);
    ctx.quadraticCurveTo(475, 760, 505, H);
    ctx.closePath(); ctx.fill();
    ctx.beginPath(); ctx.arc(286, 560, 74, 0, Math.PI * 2); ctx.fill();
    ctx.beginPath();
    ctx.moveTo(318, 588); ctx.quadraticCurveTo(372, 628, 344, 695); ctx.lineTo(278, 668);
    ctx.closePath(); ctx.fill();
  }

  function renderStudyRainLamp(ctx, t, p) {
    ctx.fillStyle = '#0B0F17';
    ctx.fillRect(0, 0, W, H);

    const wx = 392, wy = 190, ww = 356, wh = 550;
    ctx.save();
    ctx.beginPath();
    ctx.moveTo(wx, wy + wh); ctx.lineTo(wx, wy + 180);
    ctx.arc(wx + ww / 2, wy + 180, ww / 2, Math.PI, 0);
    ctx.lineTo(wx + ww, wy + wh); ctx.closePath(); ctx.clip();

    const flash = Math.sin(t * 1.9) > 0.96 ? 0.26 : 0.0;
    const wSky = ctx.createLinearGradient(wx, wy, wx, wy + wh);
    wSky.addColorStop(0, C.mixRGB([22, 34, 52], [110, 130, 160], flash));
    wSky.addColorStop(1, C.mixRGB([34, 50, 70], [120, 145, 175], flash));
    ctx.fillStyle = wSky;
    ctx.fillRect(wx, wy, ww, wh);

    ctx.strokeStyle = 'rgba(210,228,244,0.42)'; ctx.lineWidth = 2;
    RAIN.slice(0, 48).forEach((rd) => {
      const rx = wx + ((rd.x - t * rd.spd * 0.25) % (ww + 80) + (ww + 80)) % (ww + 80) - 20;
      const ry = wy + ((rd.y + t * rd.spd) % wh);
      ctx.beginPath(); ctx.moveTo(rx, ry); ctx.lineTo(rx - 9, ry + 34); ctx.stroke();
    });
    ctx.restore();

    ctx.strokeStyle = '#181E28'; ctx.lineWidth = 14;
    ctx.beginPath();
    ctx.moveTo(wx, wy + wh); ctx.lineTo(wx, wy + 180);
    ctx.arc(wx + ww / 2, wy + 180, ww / 2, Math.PI, 0);
    ctx.lineTo(wx + ww, wy + wh); ctx.closePath(); ctx.stroke();
    ctx.lineWidth = 7;
    ctx.beginPath();
    ctx.moveTo(wx + ww / 2, wy - 20); ctx.lineTo(wx + ww / 2, wy + wh);
    ctx.moveTo(wx, wy + 290); ctx.lineTo(wx + ww, wy + 290);
    ctx.moveTo(wx, wy + 440); ctx.lineTo(wx + ww, wy + 440);
    ctx.stroke();

    ctx.fillStyle = '#171413';
    ctx.fillRect(680, 725, 980, 44);
    ctx.fillRect(730, 769, 36, 310);
    ctx.fillRect(1560, 769, 36, 310);

    const lampX = 1235, lampY = 468;
    const flk = 0.94 + 0.06 * Math.sin(t * 6.4);
    const cone = ctx.createLinearGradient(lampX, lampY + 25, lampX - 80, 780);
    cone.addColorStop(0, `rgba(255, 224, 140, ${(0.58 * flk).toFixed(3)})`);
    cone.addColorStop(0.55, `rgba(235, 170, 78, ${(0.22 * flk).toFixed(3)})`);
    cone.addColorStop(1, 'rgba(220, 150, 65, 0.02)');
    ctx.fillStyle = cone;
    ctx.beginPath();
    ctx.moveTo(lampX - 42, lampY + 24); ctx.lineTo(lampX + 42, lampY + 24);
    ctx.lineTo(lampX + 260, 760); ctx.lineTo(lampX - 360, 760);
    ctx.closePath(); ctx.fill();

    ctx.strokeStyle = '#38302A'; ctx.lineWidth = 10;
    ctx.beginPath();
    ctx.moveTo(lampX + 48, 725); ctx.lineTo(lampX + 48, lampY - 22);
    ctx.quadraticCurveTo(lampX + 48, lampY - 45, lampX, lampY - 26); ctx.stroke();
    ctx.fillStyle = '#253D34';
    ctx.beginPath();
    ctx.moveTo(lampX - 54, lampY + 24); ctx.lineTo(lampX + 54, lampY + 24);
    ctx.lineTo(lampX + 34, lampY - 24); ctx.lineTo(lampX - 34, lampY - 24);
    ctx.closePath(); ctx.fill();

    const pgWave = Math.sin(t * 2.6) * 4;
    ctx.fillStyle = '#E8DEC8';
    ctx.beginPath();
    ctx.moveTo(950, 724);
    ctx.quadraticCurveTo(1045, 704 + pgWave, 1118, 722);
    ctx.quadraticCurveTo(1188, 702 - pgWave, 1272, 724);
    ctx.lineTo(1260, 730); ctx.lineTo(962, 730); ctx.closePath(); ctx.fill();

    ctx.fillStyle = '#1D222B'; ctx.fillRect(880, 694, 34, 32);
    ctx.strokeStyle = '#D9C7A3'; ctx.lineWidth = 4;
    ctx.beginPath(); ctx.moveTo(897, 696); ctx.quadraticCurveTo(860, 632, 835, 592); ctx.stroke();

    EMBERS.slice(0, 35).forEach((em) => {
      const dx = 920 + ((em.x + t * 14) % 520);
      const dy = 490 + ((em.y + Math.sin(t + em.ph) * 20) % 240);
      ctx.fillStyle = '#FFE4A8';
      ctx.globalAlpha = 0.25 + 0.35 * (0.5 + 0.5 * Math.sin(t * 2.5 + em.ph));
      ctx.beginPath(); ctx.arc(dx, dy, em.r * 0.72, 0, Math.PI * 2); ctx.fill();
    });
    ctx.globalAlpha = 1;
  }

  function renderSunsetToStarsEpic(ctx, t, p) {
    const horizon = 695;
    const nightMix = C.easeInOut((p - 0.16) / 0.68);
    const sky = ctx.createLinearGradient(0, 0, 0, horizon);
    sky.addColorStop(0, C.mixRGB([96, 36, 22], [7, 11, 24], nightMix));
    sky.addColorStop(0.55, C.mixRGB([176, 82, 38], [17, 26, 48], nightMix));
    sky.addColorStop(1, C.mixRGB([236, 146, 68], [32, 42, 68], nightMix));
    ctx.fillStyle = sky;
    ctx.fillRect(0, 0, W, horizon);

    const sunX = 1040;
    const sunY = C.lerp(520, horizon + 125, C.easeInOut(p / 0.78));
    const sunVis = C.clamp(1 - (p - 0.55) / 0.32, 0, 1);

    if (sunVis > 0.01) {
      ctx.save();
      ctx.beginPath(); ctx.rect(0, 0, W, horizon); ctx.clip();
      ctx.translate(sunX, sunY); ctx.rotate(t * 0.045);
      const nRays = 16;
      for (let ri = 0; ri < nRays; ri++) {
        const a0 = (ri / nRays) * Math.PI * 2;
        const a1 = a0 + (Math.PI / nRays) * 0.62;
        const rg = ctx.createRadialGradient(0, 0, 60, 0, 0, 1280);
        rg.addColorStop(0, `rgba(255, 226, 150, ${(0.26 * sunVis).toFixed(3)})`);
        rg.addColorStop(0.55, `rgba(244, 165, 76, ${(0.09 * sunVis).toFixed(3)})`);
        rg.addColorStop(1, 'rgba(244, 165, 76, 0)');
        ctx.fillStyle = rg;
        ctx.beginPath(); ctx.moveTo(0, 0); ctx.arc(0, 0, 1280, a0, a1); ctx.closePath(); ctx.fill();
      }
      ctx.restore();

      ctx.save();
      ctx.beginPath(); ctx.rect(0, 0, W, horizon); ctx.clip();
      const sHalo = ctx.createRadialGradient(sunX, sunY, 50, sunX, sunY, 340);
      sHalo.addColorStop(0, `rgba(255,244,198,${(0.95 * sunVis).toFixed(3)})`);
      sHalo.addColorStop(0.38, `rgba(246,162,72,${(0.48 * sunVis).toFixed(3)})`);
      sHalo.addColorStop(1, 'rgba(246,162,72,0)');
      ctx.fillStyle = sHalo;
      ctx.beginPath(); ctx.arc(sunX, sunY, 340, 0, Math.PI * 2); ctx.fill();
      ctx.fillStyle = '#FFF4CC'; ctx.globalAlpha = sunVis;
      ctx.beginPath(); ctx.arc(sunX, sunY, 96, 0, Math.PI * 2); ctx.fill();
      ctx.restore();
    }

    if (nightMix > 0.08) {
      ctx.save();
      ctx.translate(1060, 290); ctx.rotate(-0.32);
      const mw = ctx.createRadialGradient(0, 0, 30, 0, 0, 760);
      mw.addColorStop(0, `rgba(170, 205, 255, ${(0.12 * nightMix).toFixed(3)})`);
      mw.addColorStop(1, 'rgba(170, 205, 255, 0)');
      ctx.fillStyle = mw; ctx.scale(1.8, 0.42);
      ctx.beginPath(); ctx.arc(0, 0, 620, 0, Math.PI * 2); ctx.fill();
      ctx.restore();

      STARS.slice(0, 190).forEach((st) => {
        const vis = C.easeOut((nightMix - st.appear * 0.72) / 0.35);
        if (vis <= 0.01) return;
        const tw = 0.55 + 0.45 * Math.sin(t * 4.2 + st.ph);
        ctx.fillStyle = st.col; ctx.globalAlpha = vis * tw;
        ctx.beginPath(); ctx.arc(st.x, st.y, st.r, 0, Math.PI * 2); ctx.fill();
        if (st.r > 2.75 && vis > 0.6) {
          ctx.strokeStyle = st.col; ctx.lineWidth = 1.1; ctx.globalAlpha = vis * tw * 0.55;
          ctx.beginPath();
          ctx.moveTo(st.x - 9, st.y); ctx.lineTo(st.x + 9, st.y);
          ctx.moveTo(st.x, st.y - 9); ctx.lineTo(st.x, st.y + 9);
          ctx.stroke();
        }
      });
      ctx.globalAlpha = 1;
    }

    C.drawCloud(ctx, 580 + t * 14, 240, 1.85, C.mixRGB([96, 46, 32], [18, 28, 48], nightMix), 0.34);
    C.drawCloud(ctx, 1460 + t * 10, 310, 1.55, C.mixRGB([92, 42, 30], [16, 26, 46], nightMix), 0.30);
    C.drawHills(ctx, horizon + 8, 52, 0.0022, 0.8, C.mixRGB([54, 28, 22], [11, 17, 30], nightMix));
    C.drawBirds(ctx, t, p, { count: 7, color: C.mixRGB([30, 18, 16], [220, 228, 244], nightMix * 0.55) });

    const seaG = ctx.createLinearGradient(0, horizon, 0, H);
    seaG.addColorStop(0, C.mixRGB([56, 30, 26], [10, 17, 32], nightMix));
    seaG.addColorStop(1, '#060911');
    ctx.fillStyle = seaG;
    ctx.fillRect(0, horizon, W, H - horizon);

    for (let wi = 0; wi < 16; wi++) {
      const wy = horizon + 18 + wi * 22;
      const spread = 160 - wi * 6;
      const wx = sunX + Math.sin(t * 2.8 + wi * 1.1) * 26;
      ctx.fillStyle = C.mixRGB([255, 198, 108], [160, 200, 245], nightMix);
      ctx.globalAlpha = (0.38 - wi * 0.018) * (0.45 + 0.55 * sunVis + 0.25 * nightMix);
      ctx.beginPath();
      ctx.ellipse(wx, wy, Math.max(24, spread * (0.65 + 0.35 * Math.sin(t * 3.4 + wi))), 3.5, 0, 0, Math.PI * 2);
      ctx.fill();
    }
    ctx.globalAlpha = 1;

    ctx.fillStyle = '#06070B';
    ctx.beginPath();
    ctx.moveTo(0, H); ctx.lineTo(0, 810);
    ctx.quadraticCurveTo(220, 775, 470, 845);
    ctx.quadraticCurveTo(605, 895, 680, H);
    ctx.closePath(); ctx.fill();

    const capeSway = Math.sin(t * 2.2) * 14;
    ctx.beginPath();
    ctx.moveTo(260, 835);
    ctx.quadraticCurveTo(232 + capeSway * 0.4, 640, 295, 520);
    ctx.lineTo(395, 530);
    ctx.quadraticCurveTo(445 + capeSway, 680, 455 + capeSway * 0.6, 855);
    ctx.closePath(); ctx.fill();
    ctx.beginPath(); ctx.arc(348, 456, 56, 0, Math.PI * 2); ctx.fill();
    ctx.beginPath();
    ctx.moveTo(372, 478); ctx.quadraticCurveTo(426, 518, 396, 578); ctx.lineTo(334, 548);
    ctx.closePath(); ctx.fill();

    ctx.strokeStyle = C.mixRGB([255, 192, 102], [140, 195, 255], nightMix);
    ctx.globalAlpha = 0.42; ctx.lineWidth = 3;
    ctx.beginPath(); ctx.arc(348, 456, 56, -0.9, 0.85); ctx.stroke();
    ctx.globalAlpha = 1;
  }

  function renderStarlightOutro(ctx, t, p) {
    const sky = ctx.createLinearGradient(0, 0, 0, H);
    sky.addColorStop(0, '#060A14');
    sky.addColorStop(0.68, '#101A30');
    sky.addColorStop(1, '#070B14');
    ctx.fillStyle = sky;
    ctx.fillRect(0, 0, W, H);

    STARS.slice(0, 190).forEach((st) => {
      const tw = 0.45 + 0.55 * Math.sin(t * 3.2 + st.ph);
      ctx.fillStyle = st.col; ctx.globalAlpha = tw * 0.88;
      ctx.beginPath(); ctx.arc((st.x + t * 5) % W, st.y * 1.15, st.r, 0, Math.PI * 2); ctx.fill();
    });
    ctx.globalAlpha = 1;

    const hGlow = ctx.createRadialGradient(W / 2, 845, 20, W / 2, 845, 620);
    hGlow.addColorStop(0, 'rgba(232,177,86,0.18)');
    hGlow.addColorStop(1, 'rgba(10,16,32,0)');
    ctx.fillStyle = hGlow;
    ctx.fillRect(0, 480, W, 600);
    C.drawHills(ctx, 870, 32, 0.0022, 1.4, '#070A12');
  }

  global.CineClassicScenes = {
    courtyard_hook: renderCourtyardHook,
    rainy_river_boat: renderRainyRiverBoat,
    four_lanterns_loss: renderFourLanternsLoss,
    study_rain_lamp: renderStudyRainLamp,
    sunset_to_stars_epic: renderSunsetToStarsEpic,
    starlight_outro: renderStarlightOutro,
  };
})(window);
