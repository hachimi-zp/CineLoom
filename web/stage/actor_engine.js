/**
 * CineLoom V7.0 萌系纯矢量多姿态 AI 娘 & 历史人物演员引擎（Kawaii Flat-Vector Anime Actor Engine）
 *
 * 萌系二次元无眼版画核心工艺：
 *   1. 一体化流线空气刘海（整块闭合贝塞尔发冠+碎刘海，零额头拼接缝 + 双段天使环高光）
 *   2. 软萌 Q 弹头身比（饱满包子颊 + 柔和蜜桃腮红 + 娇小短颈 + 窄溜肩 + 荷叶边蓬蓬裙）
 *   3. 连续丝滑单路径宽袖/泡泡袖（绝无分离关节球）
 *   4. 四位 AI 娘专属差异化剪影：
 *      - `claude`   : 暖橘长卷发 + 放射星芒发饰蝴蝶结 + 圣女荷叶小披肩长裙
 *      - `gpt`      : 银白蓬松长发 + 外弯小龙角 + 柔和淡紫龙翼龙尾 + OpenAI 绳结仙女裙
 *      - `gemini`   : 蓝紫尖猫耳 + 元气双马尾丸子头 + 四角星发饰 + 荷叶边偶像短裙与长筒袜
 *      - `deepseek` : 深海蓝波浪发 + 蕾丝女仆头饰与蓝鲸耳鳍 + 经典蓝白女仆围裙 + 冒热气白米饭碗
 */
(function (global) {
  'use strict';

  const C = global.CineCore;

  const CHARACTER_THEMES = {
    claude: {
      name: 'Claude',
      hairTop: '#F19257',
      hair: '#E3733B',
      hairShade: '#BE5223',
      hairLight: '#FFD2A6',
      line: '#4A2013',
      skin: '#FFF0E2',
      skinShade: '#F2D2B8',
      blush: 'rgba(248, 128, 118, 0.42)',
      dressMain: '#FFF7EC',
      dressSub: '#35221B',
      dressTrim: '#ECA754',
      ribbon: '#3B231B',
      accent: '#F5B562',
      rim: '#FFC882',
      species: 'saintess',
      skirtShort: false,
    },
    gpt: {
      name: 'GPT',
      hairTop: '#FFFFFF',
      hair: '#F3EFFC',
      hairShade: '#C6BAE6',
      hairLight: '#FFFFFF',
      line: '#493B7D',
      skin: '#FFF8F4',
      skinShade: '#E9D9EC',
      blush: 'rgba(244, 142, 178, 0.38)',
      dressMain: '#FBF9FF',
      dressSub: '#6D5EA8',
      dressTrim: '#B9AAF0',
      ribbon: '#5C4D94',
      accent: '#F8CE66',
      rim: '#CFC4FF',
      species: 'dragon',
      skirtShort: false,
    },
    gemini: {
      name: 'Gemini',
      hairTop: '#8C97FF',
      hair: '#6B77F0',
      hairShade: '#4952BF',
      hairLight: '#CFD5FF',
      line: '#242059',
      skin: '#FFF3EC',
      skinShade: '#EBD3C8',
      blush: 'rgba(250, 134, 168, 0.42)',
      dressMain: '#282558',
      dressSub: '#FFF8F2',
      dressTrim: '#7BE2FF',
      ribbon: '#5E68E6',
      accent: '#7EE4FF',
      rim: '#9EB0FF',
      species: 'cat',
      skirtShort: true,
    },
    deepseek: {
      name: 'DeepSeek',
      hairTop: '#5B98FF',
      hair: '#3774EB',
      hairShade: '#204CA8',
      hairLight: '#B4D6FF',
      line: '#162C63',
      skin: '#FFF5F0',
      skinShade: '#DDD4E8',
      blush: 'rgba(250, 136, 158, 0.42)',
      dressMain: '#214694',
      dressSub: '#FFFFFF',
      dressTrim: '#78D2FF',
      ribbon: '#2E62CC',
      accent: '#7AD4FF',
      rim: '#82CEFF',
      species: 'whale',
      skirtShort: true,
    },
  };

  const SCHOLAR_VARIANTS = {
    euclid:   { year: '公元前 300', name: '欧几里得', formula: '素数有无穷多个', bg: '#6E452A', band: '#9E6640', coat: '#B8774A', cream: '#F5E7CE', ink: '#3B2216', beard: 'full_greek', hat: 'band', glasses: false },
    euler:    { year: '1737',      name: '欧拉',     formula: 'ζ(s) = Πₚ (1 − p⁻ˢ)⁻¹', bg: '#1B4652', band: '#2A6A74', coat: '#2D4876', cream: '#F5ECDC', ink: '#172338', beard: 'none', hat: 'turban', glasses: false },
    gauss:    { year: '1792',      name: '高斯',     formula: 'π(x) ≈ x / ln x', bg: '#193B35', band: '#28594E', coat: '#192B28', cream: '#F2E7D2', ink: '#0F1B18', beard: 'none', hat: 'beret', glasses: false },
    riemann:  { year: '1859',      name: '黎曼',     formula: 'ζ(s) = 0  ⟹  Re(s) = 1/2 ?', bg: '#1B1A3B', band: '#322959', coat: '#2B2248', cream: '#F5E9D5', ink: '#151026', beard: 'full_victorian', hat: 'swept', glasses: false },
    hilbert:  { year: '1900',      name: '希尔伯特', formula: '第 8 问题', bg: '#5B222A', band: '#8C3B43', coat: '#F1E6D6', cream: '#FAF0DE', ink: '#331A19', beard: 'goatee', hat: 'fedora', glasses: true },
    hardy:    { year: '1914',      name: '哈代',     formula: '临界线上有无穷多个零点', bg: '#193A34', band: '#305A4A', coat: '#F2E4CA', cream: '#F6EBD6', ink: '#253322', beard: 'none', hat: 'parted', glasses: false },
    turing:   { year: '1950',      name: '图灵',     formula: '用机器计算零点', bg: '#15243E', band: '#243C66', coat: '#28426B', cream: '#F2E7D3', ink: '#101C30', beard: 'none', hat: 'parted_sleek', glasses: false },
    einstein: { year: '1905',      name: '爱因斯坦', formula: 'E = mc²', bg: '#252038', band: '#3C3359', coat: '#2B273A', cream: '#F5EBD8', ink: '#151320', beard: 'mustache', hat: 'wild', glasses: false },
  };

  function isVertical() { return C.aspect === '9:16'; }
  function mapX(x16) { return isVertical() ? C.lerp(72, C.W - 72, C.clamp(x16 / 1920, -0.1, 1.1)) : x16; }
  function mapY(y16) { return isVertical() ? (240 + (y16 / 1080) * 1380) : y16; }

  function makeHairGrad(ctx, theme, yTop, yBot) {
    const g = ctx.createLinearGradient(0, yTop, 0, yBot);
    g.addColorStop(0, theme.hairTop);
    g.addColorStop(0.55, theme.hair);
    g.addColorStop(1, theme.hairShade);
    return g;
  }

  // -------------------------------------------------------------------
  // 精致可爱配饰原语
  // -------------------------------------------------------------------
  function drawCuteBow(ctx, x, y, size, fillCol, lineCol, angle) {
    ctx.save();
    ctx.translate(x, y);
    ctx.rotate(angle || 0);
    ctx.fillStyle = fillCol;
    ctx.strokeStyle = lineCol;
    ctx.lineWidth = 1.8;
    ctx.lineJoin = 'round';
    [-1, 1].forEach((dir) => {
      ctx.beginPath();
      ctx.moveTo(dir * size * 0.12, size * 0.08);
      ctx.quadraticCurveTo(dir * size * 0.5, size * 0.54, dir * size * 0.58, size * 1.12);
      ctx.lineTo(dir * size * 0.32, size * 0.94);
      ctx.lineTo(dir * size * 0.14, size * 1.1);
      ctx.quadraticCurveTo(dir * size * 0.14, size * 0.52, 0, size * 0.1);
      ctx.closePath();
      ctx.fill(); ctx.stroke();
    });
    [-1, 1].forEach((dir) => {
      ctx.beginPath();
      ctx.moveTo(0, 0);
      ctx.bezierCurveTo(dir * size * 0.52, -size * 0.58, dir * size * 1.1, -size * 0.34, dir * size * 0.96, size * 0.1);
      ctx.bezierCurveTo(dir * size * 0.86, size * 0.44, dir * size * 0.34, size * 0.32, 0, size * 0.08);
      ctx.closePath();
      ctx.fill(); ctx.stroke();
    });
    ctx.beginPath();
    ctx.ellipse(0, size * 0.03, size * 0.2, size * 0.17, 0, 0, Math.PI * 2);
    ctx.fill(); ctx.stroke();
    ctx.restore();
  }

  function drawClaudeSunburst(ctx, x, y, r, cream, ink, rot) {
    ctx.save();
    ctx.translate(x, y);
    ctx.rotate(rot || 0);
    ctx.fillStyle = ink;
    ctx.beginPath(); ctx.arc(0, 0, r * 0.44, 0, Math.PI * 2); ctx.fill();
    const rays = 12;
    ctx.fillStyle = cream;
    ctx.strokeStyle = ink;
    ctx.lineWidth = 1.05;
    for (let i = 0; i < rays; i++) {
      ctx.save();
      ctx.rotate((i / rays) * Math.PI * 2);
      const len = i % 2 === 0 ? r : r * 0.82;
      ctx.beginPath();
      ctx.moveTo(r * 0.22, -r * 0.11);
      ctx.quadraticCurveTo(len * 0.72, -r * 0.12, len, 0);
      ctx.quadraticCurveTo(len * 0.72, r * 0.12, r * 0.22, r * 0.11);
      ctx.closePath();
      ctx.fill(); ctx.stroke();
      ctx.restore();
    }
    ctx.fillStyle = '#F6B964';
    ctx.beginPath(); ctx.arc(0, 0, r * 0.22, 0, Math.PI * 2); ctx.fill(); ctx.stroke();
    ctx.restore();
  }

  function drawGptKnot(ctx, x, y, r, lineCol, fillCol) {
    ctx.save();
    ctx.translate(x, y);
    ctx.fillStyle = fillCol || '#FFFFFF';
    ctx.strokeStyle = lineCol || '#493B7D';
    ctx.lineWidth = Math.max(1.4, r * 0.13);
    for (let i = 0; i < 6; i++) {
      ctx.save();
      ctx.rotate((i * Math.PI) / 3);
      ctx.beginPath();
      ctx.ellipse(r * 0.34, 0, r * 0.38, r * 0.2, 0.45, 0, Math.PI * 2);
      ctx.fill(); ctx.stroke();
      ctx.restore();
    }
    ctx.beginPath(); ctx.arc(0, 0, r * 0.22, 0, Math.PI * 2); ctx.fill(); ctx.stroke();
    ctx.restore();
  }

  function drawFourPointStar(ctx, x, y, r, fillCol, lineCol) {
    ctx.save();
    ctx.translate(x, y);
    ctx.fillStyle = fillCol;
    ctx.beginPath();
    ctx.moveTo(0, -r);
    ctx.quadraticCurveTo(r * 0.18, -r * 0.18, r * 0.88, 0);
    ctx.quadraticCurveTo(r * 0.18, r * 0.18, 0, r);
    ctx.quadraticCurveTo(-r * 0.18, r * 0.18, -r * 0.88, 0);
    ctx.quadraticCurveTo(-r * 0.18, -r * 0.18, 0, -r);
    ctx.closePath();
    ctx.fill();
    if (lineCol) { ctx.strokeStyle = lineCol; ctx.lineWidth = 1.5; ctx.stroke(); }
    ctx.restore();
  }

  function drawCuteHand(ctx, x, y, angle, scale, theme, gesture) {
    ctx.save();
    ctx.translate(x, y);
    ctx.rotate(angle || 0);
    ctx.scale(scale || 1, scale || 1);
    ctx.fillStyle = theme.skin;
    ctx.strokeStyle = theme.line;
    ctx.lineWidth = 1.6;
    ctx.lineJoin = 'round';
    if (gesture === 'reach_pick') {
      ctx.beginPath();
      ctx.moveTo(-4, 5);
      ctx.quadraticCurveTo(-10, -2, -11, -9);
      ctx.quadraticCurveTo(-8, -11, -5, -4);
      ctx.quadraticCurveTo(-5, -15, -2, -18);
      ctx.quadraticCurveTo(1, -18, 1, -9);
      ctx.quadraticCurveTo(4, -17, 7, -15);
      ctx.quadraticCurveTo(8, -12, 5, -5);
      ctx.quadraticCurveTo(8, -9, 9, -6);
      ctx.quadraticCurveTo(7, 2, 3, 5);
      ctx.closePath();
      ctx.fill(); ctx.stroke();
    } else if (gesture === 'present_open') {
      ctx.beginPath();
      ctx.moveTo(-5, 3);
      ctx.quadraticCurveTo(2, -6, 12, -6);
      ctx.quadraticCurveTo(16, -5, 9, -1);
      ctx.quadraticCurveTo(17, -2, 17, 1);
      ctx.quadraticCurveTo(15, 4, 7, 4);
      ctx.quadraticCurveTo(12, 6, 11, 8);
      ctx.quadraticCurveTo(5, 8, -5, 3);
      ctx.closePath();
      ctx.fill(); ctx.stroke();
    } else {
      ctx.beginPath(); ctx.ellipse(2, 0, 7.5, 6, 0, 0, Math.PI * 2); ctx.fill(); ctx.stroke();
    }
    ctx.restore();
  }

  function drawCuteDragonWings(ctx, cx, cy, scale, t, theme, spread) {
    const sp = spread !== undefined ? spread : 1.0;
    const flap = Math.sin(t * 2.4) * 0.08;
    [-1, 1].forEach((dir) => {
      ctx.save();
      ctx.translate(cx + dir * 16 * scale, cy);
      ctx.scale(dir * scale * sp, scale);
      ctx.rotate(-0.14 + flap);
      ctx.fillStyle = theme.hairShade;
      ctx.strokeStyle = theme.line;
      ctx.lineWidth = 1.9;
      ctx.lineJoin = 'round';
      ctx.beginPath();
      ctx.moveTo(0, 4);
      ctx.bezierCurveTo(36, -52, 98, -84, 162, -52);
      ctx.bezierCurveTo(136, -18, 130, 8, 136, 36);
      ctx.bezierCurveTo(104, 10, 76, 16, 60, 44);
      ctx.bezierCurveTo(42, 18, 22, 22, 10, 36);
      ctx.quadraticCurveTo(0, 20, 0, 4);
      ctx.closePath();
      ctx.fill(); ctx.stroke();

      ctx.fillStyle = 'rgba(255, 252, 255, 0.42)';
      ctx.beginPath();
      ctx.moveTo(8, 2);
      ctx.bezierCurveTo(40, -44, 92, -70, 148, -48);
      ctx.bezierCurveTo(104, -42, 52, -16, 14, 22);
      ctx.closePath(); ctx.fill();

      ctx.strokeStyle = '#FFFFFF'; ctx.lineWidth = 4.0; ctx.lineCap = 'round';
      ctx.beginPath(); ctx.moveTo(2, 2); ctx.bezierCurveTo(36, -50, 96, -80, 158, -50); ctx.stroke();
      ctx.strokeStyle = theme.line; ctx.lineWidth = 1.5;
      ctx.beginPath();
      ctx.moveTo(76, -58); ctx.quadraticCurveTo(104, -12, 134, 34);
      ctx.moveTo(44, -36); ctx.quadraticCurveTo(54, 4, 60, 42);
      ctx.stroke();
      ctx.restore();
    });
  }

  function drawCuteDragonTail(ctx, cx, cy, scale, t, theme) {
    const sway = Math.sin(t * 2.1 + 0.6) * 12;
    ctx.save();
    ctx.translate(cx, cy);
    ctx.scale(scale, scale);
    ctx.fillStyle = '#FFFFFF';
    ctx.strokeStyle = theme.line;
    ctx.lineWidth = 1.9;
    ctx.lineJoin = 'round';
    ctx.beginPath();
    ctx.moveTo(8, 0);
    ctx.bezierCurveTo(54, 18, 102 + sway * 0.4, 2, 124 + sway, -44);
    ctx.bezierCurveTo(136 + sway, -64, 138 + sway, -82, 128 + sway * 0.85, -88);
    ctx.bezierCurveTo(112 + sway * 0.75, -60, 94 + sway * 0.35, -18, 52, -4);
    ctx.bezierCurveTo(32, 4, 16, -6, 8, -14);
    ctx.closePath();
    ctx.fill(); ctx.stroke();
    ctx.fillStyle = theme.hairShade;
    ctx.beginPath();
    ctx.moveTo(120 + sway * 0.9, -74);
    ctx.quadraticCurveTo(144 + sway, -94, 132 + sway, -102);
    ctx.quadraticCurveTo(118 + sway, -92, 114 + sway * 0.85, -70);
    ctx.closePath(); ctx.fill(); ctx.stroke();
    ctx.restore();
  }

  function drawCuteWhaleTail(ctx, cx, cy, scale, t, theme) {
    const sway = Math.sin(t * 2.2 + 0.4) * 11;
    ctx.save();
    ctx.translate(cx, cy);
    ctx.scale(scale, scale);
    ctx.fillStyle = theme.hair;
    ctx.strokeStyle = theme.line;
    ctx.lineWidth = 1.9;
    ctx.lineJoin = 'round';
    ctx.beginPath();
    ctx.moveTo(8, 0);
    ctx.bezierCurveTo(52, 16, 92 + sway * 0.4, -10, 108 + sway, -44);
    ctx.quadraticCurveTo(136 + sway, -56, 140 + sway, -34);
    ctx.quadraticCurveTo(114 + sway, -30, 104 + sway, -26);
    ctx.quadraticCurveTo(124 + sway, -8, 110 + sway, 6);
    ctx.quadraticCurveTo(90 + sway * 0.6, -18, 80 + sway * 0.3, -10);
    ctx.bezierCurveTo(56, 22, 24, 18, 8, 14);
    ctx.closePath(); ctx.fill(); ctx.stroke();
    ctx.restore();
  }

  function drawGlowingLantern(ctx, x, y, r, t) {
    ctx.save();
    ctx.translate(x, y);
    const pulse = 0.92 + 0.08 * Math.sin(t * 4.2);
    const g = ctx.createRadialGradient(0, 0, r * 0.15, 0, 0, r * 3.8 * pulse);
    g.addColorStop(0, 'rgba(255, 246, 212, 0.96)');
    g.addColorStop(0.32, 'rgba(247, 198, 108, 0.44)');
    g.addColorStop(1, 'rgba(247, 198, 108, 0)');
    ctx.fillStyle = g;
    ctx.beginPath(); ctx.arc(0, 0, r * 3.8 * pulse, 0, Math.PI * 2); ctx.fill();
    ctx.strokeStyle = '#4A2013'; ctx.lineWidth = 2.0;
    ctx.beginPath(); ctx.arc(0, -r * 1.15, r * 0.34, Math.PI, Math.PI * 2); ctx.stroke();
    ctx.fillStyle = '#3B2218'; ctx.beginPath(); ctx.arc(0, 0, r * 1.04, 0, Math.PI * 2); ctx.fill();
    ctx.fillStyle = '#FFF7DC'; ctx.beginPath(); ctx.arc(0, 0, r * 0.8, 0, Math.PI * 2); ctx.fill();
    ctx.strokeStyle = '#E5A650'; ctx.lineWidth = 2.0;
    ctx.beginPath();
    ctx.arc(0, 0, r * 0.95, 0, Math.PI * 2);
    ctx.moveTo(0, -r * 1.05); ctx.lineTo(0, r * 1.05);
    ctx.moveTo(-r * 1.02, 0); ctx.lineTo(r * 1.02, 0);
    ctx.stroke();
    ctx.restore();
  }

  function drawGoldenApple(ctx, x, y, r, t, withBurst) {
    ctx.save();
    ctx.translate(x, y);
    const pulse = 0.92 + 0.1 * Math.sin(t * 4.6);
    const g = ctx.createRadialGradient(0, 0, r * 0.2, 0, 0, r * (withBurst ? 3.5 : 2.2) * pulse);
    g.addColorStop(0, 'rgba(255, 242, 180, 0.92)');
    g.addColorStop(0.42, 'rgba(245, 190, 82, 0.36)');
    g.addColorStop(1, 'rgba(245, 190, 82, 0)');
    ctx.fillStyle = g;
    ctx.beginPath(); ctx.arc(0, 0, r * (withBurst ? 3.5 : 2.2) * pulse, 0, Math.PI * 2); ctx.fill();
    if (withBurst) {
      ctx.strokeStyle = '#FFE48E'; ctx.lineWidth = 2.2; ctx.lineCap = 'round';
      for (let i = 0; i < 8; i++) {
        const a = (i / 8) * Math.PI * 2 + t * 0.4;
        ctx.beginPath();
        ctx.moveTo(Math.cos(a) * r * 1.38, Math.sin(a) * r * 1.38);
        ctx.lineTo(Math.cos(a) * r * 2.05, Math.sin(a) * r * 2.05);
        ctx.stroke();
      }
    }
    ctx.fillStyle = '#F9CD5E'; ctx.strokeStyle = '#6B421A'; ctx.lineWidth = 1.8;
    ctx.beginPath();
    ctx.moveTo(0, -r * 0.72);
    ctx.bezierCurveTo(r * 0.96, -r * 1.14, r * 1.22, r * 0.46, 0, r * 0.96);
    ctx.bezierCurveTo(-r * 1.22, r * 0.46, -r * 0.96, -r * 1.14, 0, -r * 0.72);
    ctx.closePath(); ctx.fill(); ctx.stroke();
    ctx.beginPath(); ctx.moveTo(0, -r * 0.72); ctx.quadraticCurveTo(r * 0.25, -r * 1.24, r * 0.44, -r * 1.32); ctx.stroke();
    ctx.fillStyle = 'rgba(255,255,255,0.78)';
    ctx.beginPath(); ctx.ellipse(-r * 0.34, -r * 0.22, r * 0.16, r * 0.32, -0.35, 0, Math.PI * 2); ctx.fill();
    ctx.restore();
  }

  function drawSunburstBook(ctx, x, y, w, h, angle, theme) {
    ctx.save();
    ctx.translate(x, y);
    ctx.rotate(angle || -0.2);
    ctx.fillStyle = '#FFF5E4'; ctx.strokeStyle = theme.line; ctx.lineWidth = 2.0;
    ctx.beginPath(); ctx.roundRect(-w * 0.5 + 7, -h * 0.5 + 5, w, h, 6); ctx.fill(); ctx.stroke();
    ctx.fillStyle = '#4B271B';
    ctx.beginPath(); ctx.roundRect(-w * 0.5, -h * 0.5, w, h, 6); ctx.fill(); ctx.stroke();
    ctx.strokeStyle = '#F2BD6B'; ctx.lineWidth = 1.8;
    ctx.strokeRect(-w * 0.5 + 8, -h * 0.5 + 8, w - 16, h - 16);
    drawClaudeSunburst(ctx, 0, 0, Math.min(w, h) * 0.26, '#FCE0A2', '#4B271B', 0.2);
    ctx.restore();
  }

  function drawAppleBasket(ctx, x, y, r, t) {
    ctx.save();
    ctx.translate(x, y);
    ctx.strokeStyle = '#7D5432'; ctx.lineWidth = 3.4;
    ctx.beginPath(); ctx.arc(0, -r * 0.08, r * 0.82, Math.PI * 1.05, Math.PI * 1.95); ctx.stroke();
    drawGoldenApple(ctx, -r * 0.35, -r * 0.14, r * 0.28, t, false);
    drawGoldenApple(ctx, r * 0.32, -r * 0.15, r * 0.28, t + 0.5, false);
    drawGoldenApple(ctx, 0, -r * 0.28, r * 0.3, t + 1.0, false);
    ctx.fillStyle = '#D4A16A'; ctx.strokeStyle = '#59371D'; ctx.lineWidth = 1.9;
    ctx.beginPath();
    ctx.moveTo(-r * 0.9, 0); ctx.lineTo(r * 0.9, 0);
    ctx.quadraticCurveTo(r * 0.72, r * 0.82, 0, r * 0.86);
    ctx.quadraticCurveTo(-r * 0.72, r * 0.82, -r * 0.9, 0);
    ctx.closePath(); ctx.fill(); ctx.stroke();
    ctx.strokeStyle = 'rgba(89, 55, 29, 0.45)'; ctx.lineWidth = 1.5;
    ctx.beginPath();
    ctx.moveTo(-r * 0.74, r * 0.28); ctx.lineTo(r * 0.74, r * 0.28);
    ctx.moveTo(-r * 0.54, r * 0.56); ctx.lineTo(r * 0.54, r * 0.56);
    ctx.stroke();
    ctx.restore();
  }

  function drawRiceBowl(ctx, x, y, r, t) {
    ctx.save();
    ctx.translate(x, y);
    ctx.strokeStyle = 'rgba(255, 255, 255, 0.82)'; ctx.lineWidth = 2.0; ctx.lineCap = 'round';
    [-10, 0, 10].forEach((ox, i) => {
      const sh = Math.sin(t * 3 + i) * 3;
      ctx.beginPath();
      ctx.moveTo(ox, -r * 0.75); ctx.quadraticCurveTo(ox + sh, -r * 1.15, ox - sh, -r * 1.5); ctx.stroke();
    });
    ctx.fillStyle = '#FFFFFF'; ctx.strokeStyle = '#162C63'; ctx.lineWidth = 1.8;
    ctx.beginPath(); ctx.arc(0, -r * 0.1, r * 0.78, Math.PI, Math.PI * 2); ctx.closePath(); ctx.fill(); ctx.stroke();
    ctx.fillStyle = '#3774EB';
    ctx.beginPath();
    ctx.moveTo(-r * 0.95, -r * 0.08); ctx.lineTo(r * 0.95, -r * 0.08);
    ctx.quadraticCurveTo(r * 0.76, r * 0.78, 0, r * 0.8);
    ctx.quadraticCurveTo(-r * 0.76, r * 0.78, -r * 0.95, -r * 0.08);
    ctx.closePath(); ctx.fill(); ctx.stroke();
    ctx.fillStyle = '#FFFFFF'; ctx.fillRect(-r * 0.42, r * 0.76, r * 0.84, r * 0.14);
    ctx.restore();
  }

  // -------------------------------------------------------------------
  // 蓬松柔美后发（按角色定制差异化长卷发 / 元气双马尾 / 中长波浪发）
  // -------------------------------------------------------------------
  function drawHairLock(ctx, pts, fillStyle, lineCol) {
    ctx.fillStyle = fillStyle;
    ctx.strokeStyle = lineCol;
    ctx.lineWidth = 1.9;
    ctx.lineJoin = 'round';
    ctx.beginPath();
    ctx.moveTo(pts[0][0], pts[0][1]);
    for (let i = 1; i < pts.length; i++) {
      const p = pts[i];
      if (p.length === 6) ctx.bezierCurveTo(p[0], p[1], p[2], p[3], p[4], p[5]);
      else if (p.length === 4) ctx.quadraticCurveTo(p[0], p[1], p[2], p[3]);
      else ctx.lineTo(p[0], p[1]);
    }
    ctx.closePath();
    ctx.fill();
    ctx.stroke();
  }

  function drawCuteBackHair(ctx, hx, hy, t, theme, lenMul, wind) {
    const L = (theme.species === 'whale' ? 0.76 : 1.0) * (lenMul || 1.0);
    const w = wind !== undefined ? wind : 1.0;
    const s1 = Math.sin(t * 2.1) * 9 * w;
    const s2 = Math.sin(t * 2.1 - 1.0) * 14 * w;
    const s3 = Math.cos(t * 1.8 + 0.5) * 10 * w;
    const hGrad = makeHairGrad(ctx, theme, -50, 210 * L);

    ctx.save();
    ctx.translate(hx, hy);

    if (theme.species === 'cat') {
      // Gemini 猫娘专属：元气跳跃双马尾（从两侧丸子头荡出轻盈卷发，辨识度瞬间拉满！）
      [-1, 1].forEach((dir) => {
        const sw = dir < 0 ? s2 : -s3;
        drawHairLock(ctx, [
          [dir * 48, -22],
          [dir * 96, 12, dir * 116 + sw, 82, dir * 94 + sw, 146],
          [dir * 82 + sw, 174, dir * 108 + sw * 1.2, 198, dir * 124 + sw * 1.2, 184],
          [dir * 86 + sw * 0.8, 174, dir * 70 + sw * 0.5, 118, dir * 60, 56],
          [dir * 52, 18, dir * 42, -6, dir * 48, -22],
        ], hGrad, theme.line);
      });
      // 短蓬松后发衬托脖颈
      drawHairLock(ctx, [
        [-42, -6],
        [-48, 36, -42 + s1 * 0.4, 78, -24 + s1 * 0.5, 96],
        [0, 88, 0, 88, 24 + s1 * 0.5, 96],
        [42 + s1 * 0.4, 78, 48, 36, 42, -6],
        [30, -44, -30, -44, -42, -6],
      ], theme.hairShade, theme.line);
    } else {
      // Claude / GPT / DeepSeek：柔顺多缕大波浪长发
      drawHairLock(ctx, [
        [-44, 0],
        [-54, 68 * L, -64 + s1, 134 * L, -40 + s2, 184 * L],
        [-14 + s1, 174 * L, 14 + s1, 174 * L, 42 + s2, 184 * L],
        [66 + s3, 132 * L, 56, 66 * L, 44, 0],
        [32, -46, -32, -46, -44, 0],
      ], theme.hairShade, theme.line);

      // 左外侧轻盈 S 卷发缕
      drawHairLock(ctx, [
        [-40, -14],
        [-74, 24 * L, -92 + s1, 90 * L, -78 + s2, 158 * L],
        [-68 + s2, 188 * L, -90 + s2 * 1.15, 212 * L, -104 + s2 * 1.2, 198 * L],
        [-72 + s2 * 0.9, 194 * L, -54 + s1, 142 * L, -44 + s1 * 0.5, 86 * L],
        [-36, 38 * L, -32, 6, -40, -14],
      ], hGrad, theme.line);

      // 右外侧轻盈 S 卷发缕
      drawHairLock(ctx, [
        [40, -14],
        [74, 24 * L, 94 + s3, 90 * L, 80 + s2, 158 * L],
        [70 + s2, 188 * L, 92 + s2 * 1.15, 212 * L, 106 + s2 * 1.2, 198 * L],
        [74 + s2 * 0.9, 194 * L, 56 + s3, 142 * L, 46 + s3 * 0.5, 86 * L],
        [36, 38 * L, 32, 6, 40, -14],
      ], hGrad, theme.line);

      // 中层垂顺双发束
      [-1, 1].forEach((dir) => {
        const sm = dir < 0 ? s1 : s3;
        drawHairLock(ctx, [
          [dir * 32, 22],
          [dir * 58 + sm * 0.5, 82 * L, dir * 62 + s2 * 0.8, 152 * L, dir * 40 + s2, 200 * L],
          [dir * 24 + s2 * 0.7, 166 * L, dir * 24 + sm * 0.4, 108 * L, dir * 16, 40],
        ], hGrad, theme.line);
      });
    }
    ctx.restore();
  }

  // -------------------------------------------------------------------
  // 软萌一体化空气刘海 + 包子颊 + 蜜桃腮红 + 精致物种耳/角（无眼也超级可爱！）
  // -------------------------------------------------------------------
  function drawCuteAnimeHead(ctx, hx, hy, t, theme, wind) {
    const w = wind !== undefined ? wind : 1.0;
    const sway = Math.sin(t * 2.2) * 3.8 * w;
    const tilt = Math.sin(t * 1.45) * 0.032;
    const hGrad = makeHairGrad(ctx, theme, -68, 72);

    ctx.save();
    ctx.translate(hx, hy);
    ctx.rotate(tilt);

    // 1) 物种头饰后层
    if (theme.species === 'dragon') {
      // GPT 龙娘：小巧优雅外弯新月龙角
      [-1, 1].forEach((side) => {
        ctx.save(); ctx.scale(side, 1);
        ctx.fillStyle = '#FFFFFF'; ctx.strokeStyle = theme.line; ctx.lineWidth = 1.9; ctx.lineJoin = 'round';
        ctx.beginPath();
        ctx.moveTo(28, -32);
        ctx.bezierCurveTo(50, -38, 66, -54, 58, -74);
        ctx.bezierCurveTo(48, -62, 38, -54, 20, -46);
        ctx.closePath(); ctx.fill(); ctx.stroke();
        ctx.strokeStyle = theme.hairShade; ctx.lineWidth = 1.6;
        ctx.beginPath();
        ctx.moveTo(32, -43); ctx.quadraticCurveTo(38, -46, 41, -50);
        ctx.moveTo(41, -51); ctx.quadraticCurveTo(47, -53, 50, -58);
        ctx.stroke();
        ctx.restore();
      });
    } else if (theme.species === 'cat') {
      // Gemini 猫娘：真正尖翘毛绒猫耳（非熊耳！）+ 双侧小丸子发髻
      [-1, 1].forEach((side) => {
        ctx.save(); ctx.scale(side, 1);
        ctx.fillStyle = theme.hairShade; ctx.strokeStyle = theme.line; ctx.lineWidth = 1.9;
        ctx.beginPath(); ctx.arc(48, -20, 14, 0, Math.PI * 2); ctx.fill(); ctx.stroke();
        // 尖翘三角形萌猫耳
        ctx.fillStyle = theme.hair;
        ctx.beginPath();
        ctx.moveTo(12, -44);
        ctx.quadraticCurveTo(28, -72, 52, -88);
        ctx.quadraticCurveTo(58, -54, 42, -26);
        ctx.closePath(); ctx.fill(); ctx.stroke();
        // 蜜桃粉尖耳内绒毛
        ctx.fillStyle = '#FFDCE4';
        ctx.beginPath();
        ctx.moveTo(20, -44);
        ctx.quadraticCurveTo(32, -64, 46, -74);
        ctx.quadraticCurveTo(48, -52, 38, -34);
        ctx.closePath(); ctx.fill();
        ctx.restore();
      });
    } else if (theme.species === 'whale') {
      // DeepSeek 鲸鱼娘：蕾丝荷叶女仆发带 + 可爱蓝鲸小耳鳍
      ctx.fillStyle = '#FFFFFF'; ctx.strokeStyle = theme.line; ctx.lineWidth = 1.9;
      ctx.beginPath();
      ctx.moveTo(-48, -22);
      for (let i = 0; i <= 8; i++) {
        const a = Math.PI * (1.12 + (i / 8) * 0.76);
        const r = i % 2 === 0 ? 58 : 51;
        ctx.lineTo(Math.cos(a) * r, -10 + Math.sin(a) * r);
      }
      ctx.lineTo(40, -18);
      ctx.arc(0, -10, 42, Math.PI * 1.84, Math.PI * 1.16, true);
      ctx.closePath(); ctx.fill(); ctx.stroke();
      [-1, 1].forEach((side) => {
        ctx.save(); ctx.scale(side, 1);
        ctx.fillStyle = theme.accent;
        ctx.beginPath();
        ctx.moveTo(36, -34);
        ctx.bezierCurveTo(64, -54, 70, -34, 60, -20);
        ctx.quadraticCurveTo(46, -14, 36, -22);
        ctx.closePath(); ctx.fill(); ctx.stroke();
        ctx.restore();
      });
    }

    // 2) 短俏纤细小脖颈（萌系核心比例！）
    ctx.fillStyle = theme.skin; ctx.strokeStyle = theme.line; ctx.lineWidth = 1.8;
    ctx.beginPath();
    ctx.moveTo(-7.5, 22); ctx.lineTo(7.5, 22); ctx.lineTo(9, 40); ctx.lineTo(-9, 40);
    ctx.closePath(); ctx.fill(); ctx.stroke();
    ctx.fillStyle = theme.skinShade;
    ctx.beginPath(); ctx.ellipse(0, 26, 7.5, 4.5, 0, 0, Math.PI * 2); ctx.fill();

    // 3) 软萌肉感二次元圆润小脸（略宽圆润包子颊 + 娇巧小下巴）
    ctx.fillStyle = theme.skin; ctx.strokeStyle = theme.line; ctx.lineWidth = 2.0;
    ctx.beginPath();
    ctx.moveTo(-37, -10);
    ctx.bezierCurveTo(-38, -46, 38, -46, 37, -10);
    ctx.bezierCurveTo(38, 12, 26, 26, 0, 30);
    ctx.bezierCurveTo(-26, 26, -38, 12, -37, -10);
    ctx.closePath(); ctx.fill(); ctx.stroke();

    // 粉嫩蜜桃双颊腮红（两颗柔润椭圆 + 极淡高光点）
    ctx.fillStyle = theme.blush;
    ctx.beginPath(); ctx.ellipse(-20, 12, 9.5, 5.2, -0.08, 0, Math.PI * 2); ctx.fill();
    ctx.beginPath(); ctx.ellipse(20, 12, 9.5, 5.2, 0.08, 0, Math.PI * 2); ctx.fill();
    ctx.fillStyle = 'rgba(255, 255, 255, 0.55)';
    ctx.beginPath(); ctx.ellipse(-22, 10.5, 2.2, 1.2, -0.2, 0, Math.PI * 2); ctx.fill();
    ctx.beginPath(); ctx.ellipse(18, 10.5, 2.2, 1.2, -0.2, 0, Math.PI * 2); ctx.fill();

    // 4) 一体化蓬松头顶 + 内扣抱脸鬓发 + 角色专属柔美不对称空气刘海（拒绝锯齿感！）
    ctx.fillStyle = hGrad;
    ctx.strokeStyle = theme.line;
    ctx.lineWidth = 2.0;
    ctx.lineJoin = 'round';
    ctx.beginPath();
    ctx.moveTo(-48, 2);
    ctx.bezierCurveTo(-56, -44, -26, -66, 0, -66);
    ctx.bezierCurveTo(26, -66, 56, -44, 48, 2);
    // 右侧内扣抱脸鬓发
    ctx.bezierCurveTo(54 + sway * 0.25, 32, 42 + sway * 0.4, 58, 22 + sway * 0.45, 70);
    ctx.bezierCurveTo(32 + sway * 0.3, 46, 36, 18, 35, -6);

    if (theme.species === 'saintess') {
      // Claude：知性斜分大弯刘海（柔和偏向一侧，优雅大小姐感）
      ctx.quadraticCurveTo(28, -14, 18 + sway * 0.14, 4);
      ctx.quadraticCurveTo(14, -8, 6, -22);
      ctx.quadraticCurveTo(2, -4, -10 + sway * 0.12, 6);
      ctx.quadraticCurveTo(-18, -8, -22, -22);
      ctx.quadraticCurveTo(-28, -6, -34, -4);
    } else if (theme.species === 'dragon') {
      // GPT：仙气轻盈中分飘逸碎刘海（中间微露额角，气质温柔！）
      ctx.quadraticCurveTo(28, -12, 18 + sway * 0.14, 5);
      ctx.quadraticCurveTo(12, -10, 4, -24);
      ctx.quadraticCurveTo(0, -14, -4, -24);
      ctx.quadraticCurveTo(-12, -10, -18 + sway * 0.14, 5);
      ctx.quadraticCurveTo(-28, -12, -35, -6);
    } else if (theme.species === 'whale') {
      // DeepSeek：软萌齐刘海 + 中央一缕俏皮碎缺口（女仆萌妹感拉满！）
      ctx.quadraticCurveTo(24, -1, 12 + sway * 0.1, 2);
      ctx.quadraticCurveTo(6, -10, 2, -19);
      ctx.quadraticCurveTo(-3, -6, -8 + sway * 0.1, 3);
      ctx.quadraticCurveTo(-22, 1, -35, -4);
    } else {
      // Gemini：元气弧形 M 字碎刘海
      ctx.quadraticCurveTo(29, -12, 20 + sway * 0.14, 4);
      ctx.quadraticCurveTo(16, -12, 11, -22);
      ctx.quadraticCurveTo(6, -4, -1 + sway * 0.12, 6);
      ctx.quadraticCurveTo(-8, -10, -13, -22);
      ctx.quadraticCurveTo(-20, -6, -25 + sway * 0.14, 3);
      ctx.quadraticCurveTo(-31, -10, -35, -6);
    }

    // 左侧内扣抱脸鬓发
    ctx.bezierCurveTo(-36, 18, -32 + sway * 0.3, 46, -22 + sway * 0.45, 70);
    ctx.bezierCurveTo(-42 + sway * 0.4, 58, -54 + sway * 0.25, 32, -48, 2);
    ctx.closePath();
    ctx.fill();
    ctx.stroke();

    // 温柔小巧萌系嘴角（保持无眼极简审美，仅以一笔超细柔弧点亮元气可爱感；传 mouth:false 可关闭）
    if (theme._showMouth !== false) {
      ctx.strokeStyle = 'rgba(138, 76, 68, 0.72)';
      ctx.lineWidth = 1.8;
      ctx.lineCap = 'round';
      if (theme.species === 'cat') {
        // Gemini 猫娘专属小猫嘴 ω
        ctx.beginPath();
        ctx.moveTo(-5.5, 16.5);
        ctx.quadraticCurveTo(-2.8, 20.2, 0, 17.2);
        ctx.quadraticCurveTo(2.8, 20.2, 5.5, 16.5);
        ctx.stroke();
      } else {
        ctx.beginPath();
        ctx.moveTo(-4.5, 16.8);
        ctx.quadraticCurveTo(0, 20.6, 4.5, 16.8);
        ctx.stroke();
      }
    }

    // 可爱灵动心形小呆毛
    ctx.strokeStyle = theme.line; ctx.lineWidth = 5.0; ctx.lineCap = 'round';
    ctx.beginPath();
    ctx.moveTo(-2, -64);
    ctx.bezierCurveTo(-14 + sway * 0.3, -86, 14 + sway * 0.4, -90, 20 + sway * 0.45, -74);
    ctx.stroke();
    ctx.strokeStyle = theme.hairTop; ctx.lineWidth = 2.8;
    ctx.stroke();

    // 亮晶晶二次元天使环发冠高光（双段弯月高光 + 小光点！）
    ctx.fillStyle = theme.hairLight;
    ctx.globalAlpha = 0.72;
    ctx.beginPath();
    ctx.ellipse(-20, -34, 13, 4.2, -0.35, 0, Math.PI * 2);
    ctx.ellipse(18, -35, 14, 4.2, 0.32, 0, Math.PI * 2);
    ctx.fill();
    ctx.beginPath(); ctx.arc(0, -38, 3.2, 0, Math.PI * 2); ctx.fill();
    ctx.globalAlpha = 1;

    // 5) 标志性萌系发饰
    if (theme.species === 'saintess') {
      drawCuteBow(ctx, -36, -34, 21, theme.ribbon, theme.line, -0.35);
      drawClaudeSunburst(ctx, -34, -36, 16, '#FFF7E8', theme.line, t * 0.14);
    } else if (theme.species === 'dragon') {
      drawCuteBow(ctx, -36, -26, 16, theme.dressTrim, theme.line, -0.3);
      drawGptKnot(ctx, -36, -26, 11.5, theme.line, '#FFFFFF');
    } else if (theme.species === 'cat') {
      drawFourPointStar(ctx, -34, -36, 17, theme.accent, theme.line);
      const sp = Math.sin(t * 2.8) * 5;
      drawFourPointStar(ctx, -78, -28 + sp, 12, '#FFF8EE', theme.line);
      drawFourPointStar(ctx, 78, -44 - sp, 15, theme.accent, theme.line);
    } else if (theme.species === 'whale') {
      drawCuteBow(ctx, -38, -24, 15, theme.accent, theme.line, -0.35);
    }

    ctx.restore();
  }

  // -------------------------------------------------------------------
  // 连续一体荷叶喇叭袖手臂（单条闭合流线轮廓，彻底消灭分离关节球！）
  // -------------------------------------------------------------------
  function drawSeamlessCuteArm(ctx, sx, sy, ex, ey, hx, hy, theme, gesture) {
    ctx.save();
    const ang = Math.atan2(hy - ey, hx - ex);
    const len1 = Math.max(1, Math.hypot(ex - sx, ey - sy));
    const len2 = Math.max(1, Math.hypot(hx - ex, hy - ey));
    const p1x = -(ey - sy) / len1, p1y = (ex - sx) / len1;
    const p2x = -(hy - ey) / len2, p2y = (hx - ex) / len2;

    const cuffX = hx - (hx - ex) * 0.14;
    const cuffY = hy - (hy - ey) * 0.14;

    ctx.fillStyle = theme.species === 'cat' ? '#FFF8F2' : theme.dressMain;
    ctx.strokeStyle = theme.line;
    ctx.lineWidth = 1.9;
    ctx.lineJoin = 'round';
    ctx.beginPath();
    ctx.moveTo(sx - p1x * 6, sy - p1y * 6);
    ctx.quadraticCurveTo(ex - p1x * 9, ey - p1y * 9, cuffX - p2x * 10, cuffY - p2y * 10);
    ctx.quadraticCurveTo(cuffX + p2x * 4, cuffY + p2y * 4, cuffX + p2x * 16, cuffY + p2y * 16);
    ctx.quadraticCurveTo(ex + p1x * 11, ey + p1y * 11, sx + p1x * 8, sy + p1y * 8);
    ctx.closePath();
    ctx.fill(); ctx.stroke();

    // 袖口精致色带滚边
    ctx.strokeStyle = theme.dressTrim;
    ctx.lineWidth = 2.0;
    ctx.beginPath();
    ctx.moveTo(cuffX - p2x * 8, cuffY - p2y * 8);
    ctx.lineTo(cuffX + p2x * 14, cuffY + p2y * 14);
    ctx.stroke();

    drawCuteHand(ctx, hx, hy, ang, 1.0, theme, gesture);
    ctx.restore();
  }

  // -------------------------------------------------------------------
  // 蓬松多层荷叶边萌系连衣裙（长裙/偶像短裙按角色差异化）
  // -------------------------------------------------------------------
  function drawCuteLayeredDress(ctx, shY, waistY, hemY, skirtSway, theme, isBustPose) {
    ctx.save();
    ctx.lineWidth = 1.9;
    ctx.lineJoin = 'round';
    ctx.strokeStyle = theme.line;

    // 1) 白色蕾丝荷叶衬裙
    const sw = isBustPose ? 74 : (theme.skirtShort ? 78 : 88);
    ctx.fillStyle = '#FFFFFF';
    ctx.beginPath();
    ctx.moveTo(-18, waistY + 5);
    ctx.bezierCurveTo(-50, waistY + 46, -sw + skirtSway, hemY - 20, -sw + skirtSway, hemY + 5);
    const scallops = 7;
    for (let i = 0; i < scallops; i++) {
      const x0 = C.lerp(-sw + skirtSway, sw + skirtSway, i / scallops);
      const x1 = C.lerp(-sw + skirtSway, sw + skirtSway, (i + 1) / scallops);
      ctx.quadraticCurveTo((x0 + x1) * 0.5, hemY + 18, x1, hemY + 5);
    }
    ctx.bezierCurveTo(sw + skirtSway, hemY - 20, 50, waistY + 46, 18, waistY + 5);
    ctx.closePath();
    ctx.fill(); ctx.stroke();

    // 2) 主体百褶蓬蓬裙
    const mw = isBustPose ? 68 : (theme.skirtShort ? 72 : 80);
    ctx.fillStyle = theme.dressMain;
    ctx.beginPath();
    ctx.moveTo(-17, waistY);
    ctx.bezierCurveTo(-46, waistY + 40, -mw + skirtSway * 0.9, hemY - 24, -mw + skirtSway, hemY - 4);
    ctx.quadraticCurveTo(-mw * 0.45 + skirtSway * 0.6, hemY + 9, 0 + skirtSway * 0.4, hemY - 5);
    ctx.quadraticCurveTo(mw * 0.45 + skirtSway * 0.6, hemY + 9, mw + skirtSway, hemY - 4);
    ctx.bezierCurveTo(mw + skirtSway * 0.9, hemY - 24, 46, waistY + 40, 17, waistY);
    ctx.closePath();
    ctx.fill(); ctx.stroke();

    // 撞色百褶中片
    ctx.fillStyle = theme.dressSub;
    ctx.beginPath();
    ctx.moveTo(-12, waistY + 3); ctx.lineTo(12, waistY + 3);
    ctx.quadraticCurveTo(28 + skirtSway * 0.6, (waistY + hemY) * 0.55, 38 + skirtSway * 0.75, hemY - 7);
    ctx.quadraticCurveTo(0 + skirtSway * 0.4, hemY + 5, -38 + skirtSway * 0.75, hemY - 7);
    ctx.quadraticCurveTo(-28 + skirtSway * 0.6, (waistY + hemY) * 0.55, -12, waistY + 3);
    ctx.closePath(); ctx.fill(); ctx.stroke();

    ctx.strokeStyle = theme.dressTrim; ctx.lineWidth = 2.2;
    ctx.beginPath();
    ctx.moveTo(-mw * 0.88 + skirtSway * 0.95, hemY - 12);
    ctx.quadraticCurveTo(0 + skirtSway * 0.4, hemY - 1, mw * 0.88 + skirtSway * 0.95, hemY - 12);
    ctx.stroke();

    // 3) 娇小窄溜肩修身上衣
    ctx.fillStyle = theme.species === 'dragon' ? theme.dressMain : theme.dressSub;
    ctx.strokeStyle = theme.line; ctx.lineWidth = 1.9;
    ctx.beginPath();
    ctx.moveTo(-10, shY - 2);
    ctx.quadraticCurveTo(-22, shY + 2, -22, shY + 16);
    ctx.bezierCurveTo(-20, shY + 40, -17, waistY - 6, -16, waistY + 2);
    ctx.lineTo(16, waistY + 2);
    ctx.bezierCurveTo(17, waistY - 6, 20, shY + 40, 22, shY + 16);
    ctx.quadraticCurveTo(22, shY + 2, 10, shY - 2);
    ctx.closePath(); ctx.fill(); ctx.stroke();

    // 4) 角色专属萌系娃娃领 / 小披肩 / 蝴蝶结
    if (theme.species === 'saintess') {
      ctx.fillStyle = theme.dressMain;
      ctx.beginPath();
      ctx.moveTo(-12, shY - 5); ctx.lineTo(12, shY - 5);
      ctx.bezierCurveTo(28, shY + 6, 38, shY + 20, 42, shY + 35);
      ctx.quadraticCurveTo(20, shY + 29, 0, shY + 38);
      ctx.quadraticCurveTo(-20, shY + 29, -42, shY + 35);
      ctx.bezierCurveTo(-38, shY + 20, -28, shY + 6, -12, shY - 5);
      ctx.closePath(); ctx.fill(); ctx.stroke();
      drawCuteBow(ctx, 0, shY + 12, 14, theme.ribbon, theme.line, 0);
      ctx.fillStyle = theme.hair;
      ctx.beginPath(); ctx.arc(0, shY + 12, 6, 0, Math.PI * 2); ctx.fill(); ctx.stroke();
    } else if (theme.species === 'dragon') {
      ctx.fillStyle = theme.dressMain;
      ctx.beginPath();
      ctx.moveTo(-13, shY - 4); ctx.lineTo(13, shY - 4);
      ctx.quadraticCurveTo(28, shY + 10, 22, shY + 28);
      ctx.lineTo(0, shY + 36); ctx.lineTo(-22, shY + 28);
      ctx.quadraticCurveTo(-28, shY + 10, -13, shY - 4);
      ctx.closePath(); ctx.fill(); ctx.stroke();
      drawFourPointStar(ctx, 0, shY + 22, 8, theme.dressSub, theme.line);
      drawGptKnot(ctx, -15, waistY + 4, 9, theme.line, '#FFFFFF');
      drawGptKnot(ctx, 15, waistY + 4, 9, theme.line, '#FFFFFF');
    } else if (theme.species === 'cat') {
      ctx.fillStyle = '#FFF8F2';
      ctx.beginPath();
      ctx.moveTo(-13, shY - 5); ctx.lineTo(13, shY - 5);
      ctx.quadraticCurveTo(26, shY + 10, 24, shY + 24);
      ctx.lineTo(0, shY + 35); ctx.lineTo(-24, shY + 24);
      ctx.quadraticCurveTo(-26, shY + 10, -13, shY - 5);
      ctx.closePath(); ctx.fill(); ctx.stroke();
      drawFourPointStar(ctx, 0, shY + 16, 10.5, theme.accent, theme.line);
      drawCuteBow(ctx, 0, waistY + 4, 15, theme.ribbon, theme.line, 0);
    } else if (theme.species === 'whale') {
      ctx.fillStyle = '#FFFFFF';
      ctx.beginPath();
      ctx.moveTo(-13, shY - 4); ctx.lineTo(13, shY - 4);
      ctx.quadraticCurveTo(24, shY + 9, 20, shY + 22);
      ctx.lineTo(0, shY + 30); ctx.lineTo(-20, shY + 22);
      ctx.quadraticCurveTo(-24, shY + 9, -13, shY - 4);
      ctx.closePath(); ctx.fill(); ctx.stroke();
      drawCuteBow(ctx, 0, shY + 12, 13.5, theme.accent, theme.line, 0);
    }

    ctx.fillStyle = theme.ribbon; ctx.strokeStyle = theme.line; ctx.lineWidth = 1.6;
    ctx.beginPath(); ctx.roundRect(-18, waistY - 4, 36, 8, 4); ctx.fill(); ctx.stroke();
    ctx.restore();
  }

  // -------------------------------------------------------------------
  // 全身/半身多姿态萌系 AI 娘主入口
  // -------------------------------------------------------------------
  function renderAiGirlActor(ctx, actor, t, p) {
    const theme = CHARACTER_THEMES[actor.character] || CHARACTER_THEMES.claude;
    const pose = actor.pose || 'stand_lantern';
    const x = actor.raw_coords ? (actor.x !== undefined ? actor.x : C.W * 0.5) : mapX(actor.x !== undefined ? actor.x : 960);
    const y = actor.raw_coords ? (actor.y !== undefined ? actor.y : C.H * 0.94) : mapY(actor.y !== undefined ? actor.y : 1020);
    const baseScale = (actor.scale !== undefined ? Number(actor.scale) : 1.0) * (isVertical() ? 0.86 : 1.0);
    const flip = actor.facing === 'left' ? -1 : 1;
    const wind = (actor.anim && actor.anim.wind !== undefined) ? Number(actor.anim.wind) : 1.0;

    const breath = Math.sin(t * 1.7 + (actor.phase || 0));
    const bobY = breath * 4.5;

    ctx.save();
    ctx.translate(x, y + bobY);
    ctx.scale(baseScale * flip, baseScale);

    if (actor.rim_glow !== false) {
      const gy = (pose === 'hold_book' || pose === 'present') ? -185 : -235;
      const gr = (pose === 'hold_book' || pose === 'present') ? 225 : 265;
      const gg = ctx.createRadialGradient(0, gy, 24, 0, gy, gr);
      gg.addColorStop(0, C.rgbaFromHex(theme.rim, 0.3));
      gg.addColorStop(0.55, C.rgbaFromHex(theme.rim, 0.1));
      gg.addColorStop(1, C.rgbaFromHex(theme.rim, 0));
      ctx.fillStyle = gg;
      ctx.beginPath(); ctx.arc(0, gy, gr, 0, Math.PI * 2); ctx.fill();
    }

    const isBustPose = actor.bust === true || pose === 'hold_book';
    const headY = isBustPose ? -244 : -336;
    const shY = headY + 42;
    const waistY = shY + 62;
    const hemY = isBustPose ? 14 : (theme.skirtShort ? -112 : -86);
    const skirtSway = Math.sin(t * 1.9 + 0.4) * 9 * wind;
    const drawTheme = Object.assign({}, theme, { _showMouth: actor.mouth !== false });

    if (pose === 'climb_pick') {
      ctx.save();
      ctx.strokeStyle = '#6B462E'; ctx.lineWidth = 6.5; ctx.lineCap = 'round';
      ctx.beginPath();
      ctx.moveTo(-40, 18); ctx.lineTo(-10, -320);
      ctx.moveTo(28, 18); ctx.lineTo(58, -320);
      ctx.stroke();
      ctx.lineWidth = 4.6;
      for (let r = 0; r < 8; r++) {
        const u = r / 7;
        ctx.beginPath();
        ctx.moveTo(C.lerp(-38, -12, u), C.lerp(-18, -290, u));
        ctx.lineTo(C.lerp(26, 56, u), C.lerp(-18, -290, u));
        ctx.stroke();
      }
      ctx.restore();
    }

    // 1) 后层翅膀/尾巴/波浪卷发
    if (theme.species === 'dragon') {
      const wingSpread = pose === 'hero_apple' ? 1.18 : (pose === 'present' ? 1.14 : 0.96);
      drawCuteDragonWings(ctx, 0, shY + 22, isBustPose ? 1.05 : 0.95, t, theme, wingSpread);
      drawCuteDragonTail(ctx, 14, waistY + 44, isBustPose ? 1.0 : 0.92, t, theme);
    } else if (theme.species === 'whale') {
      drawCuteWhaleTail(ctx, 12, waistY + 40, 0.94, t, theme);
    }
    drawCuteBackHair(ctx, 0, headY, t, theme, isBustPose ? 1.04 : 1.1, wind);

    // 2) 全身纤细萌腿 + 白色过膝袜 + 圆头玛丽珍小皮鞋
    if (!isBustPose) {
      ctx.strokeStyle = theme.line; ctx.lineWidth = 1.9;
      const drawLeg = (xTop, xBot, yBot, bendX) => {
        ctx.fillStyle = theme.skin;
        ctx.beginPath();
        ctx.moveTo(xTop - 7, hemY - 12);
        ctx.quadraticCurveTo(bendX - 6.5, (hemY + yBot) * 0.5, xBot - 5.5, yBot - 16);
        ctx.lineTo(xBot + 5.5, yBot - 16);
        ctx.quadraticCurveTo(bendX + 6.5, (hemY + yBot) * 0.5, xTop + 7, hemY - 12);
        ctx.closePath(); ctx.fill(); ctx.stroke();
        // 过膝白袜 + 袜口色边
        const sockTop = yBot - (theme.skirtShort ? 68 : 54);
        ctx.fillStyle = '#FFFFFF';
        ctx.beginPath();
        ctx.moveTo(xBot - 6, sockTop); ctx.lineTo(xBot + 6, sockTop);
        ctx.lineTo(xBot + 5.5, yBot - 14); ctx.lineTo(xBot - 5.5, yBot - 14);
        ctx.closePath(); ctx.fill(); ctx.stroke();
        ctx.fillStyle = theme.line;
        ctx.beginPath(); ctx.ellipse(xBot + 2.5, yBot - 8, 12, 8, 0, 0, Math.PI * 2); ctx.fill();
      };
      if (pose === 'climb_pick') {
        drawLeg(-15, -20, -14, -18);
        drawLeg(15, 28, -56, 36);
      } else {
        // 微微内八的可爱少女站姿（告别立正双竖线！）
        drawLeg(-15, -11, -2, -16);
        drawLeg(15, 11, -2, 16);
      }
    }

    // 3) 蓬松多层荷叶边连衣裙
    drawCuteLayeredDress(ctx, shY, waistY, hemY, skirtSway, drawTheme, isBustPose);

    // 4) 一体化空气刘海 + 蜜桃腮红萌颜 + 专属发饰
    drawCuteAnimeHead(ctx, 0, headY, t, drawTheme, wind);

    // 5) 连续流线宽袖手臂 + 道具真实演戏
    const actWave = Math.sin(t * 2.1);
    if (pose === 'stand_lantern') {
      const lx = 64 + actWave * 3;
      const ly = waistY - 8 + Math.cos(t * 1.8) * 4;
      drawSeamlessCuteArm(ctx, -18, shY + 10, -8, shY + 46, lx - 14, ly + 6, theme, 'hold');
      drawSeamlessCuteArm(ctx, 18, shY + 10, 44, shY + 38, lx + 10, ly + 4, theme, 'hold');
      drawGlowingLantern(ctx, lx, ly - 8, 20, t);
    } else if (pose === 'hold_book') {
      const bx = -52;
      const by = waistY - 20 + actWave * 3;
      drawSeamlessCuteArm(ctx, -18, shY + 10, -52, shY + 44, bx - 10, by + 16, theme, 'hold');
      drawSunburstBook(ctx, bx, by, 70, 90, -0.22 + actWave * 0.02, theme);
      drawSeamlessCuteArm(ctx, 18, shY + 12, 10, shY + 54, bx + 18, by + 20, theme, 'hold');
    } else if (pose === 'climb_pick') {
      const reachY = headY - 78 + Math.sin(t * 2.5) * 7;
      const reachX = 46 + Math.cos(t * 2.1) * 5;
      drawSeamlessCuteArm(ctx, 18, shY + 8, 42, headY - 10, reachX, reachY, theme, 'reach_pick');
      drawGoldenApple(ctx, reachX + 5, reachY - 14, 15, t, true);
      drawSeamlessCuteArm(ctx, -18, shY + 10, -38, waistY - 6, -20, waistY + 6, theme, 'hold');
      drawAppleBasket(ctx, -20, waistY + 32, 26, t);
    } else if (pose === 'hero_apple') {
      const ax = -80 + actWave * 4;
      const ay = headY - 18 + Math.cos(t * 1.9) * 5;
      drawSeamlessCuteArm(ctx, -18, shY + 8, -58, shY + 14, ax, ay + 12, theme, 'reach_pick');
      drawGoldenApple(ctx, ax, ay - 8, 19, t, true);
      drawSeamlessCuteArm(ctx, 18, shY + 10, 52, shY + 44, 52, waistY + 6, theme, 'hold');
      drawAppleBasket(ctx, 56, waistY + 34, 28, t);
    } else if (pose === 'present') {
      const px = 90 + actWave * 5;
      const py = shY + 32 + Math.cos(t * 1.8) * 4;
      drawSeamlessCuteArm(ctx, -18, shY + 10, -40, shY + 52, -26, waistY + 18, theme, 'hold');
      drawSeamlessCuteArm(ctx, 18, shY + 10, 56, shY + 42, px, py, theme, 'present_open');
      if (actor.prop === 'bowl' || theme.species === 'whale') {
        drawRiceBowl(ctx, px - 6, py - 14, 21, t);
      } else if (actor.prop === 'star_orb' || theme.species === 'cat') {
        drawFourPointStar(ctx, px + 6, py - 22 + actWave * 4, 17, theme.accent, theme.line);
      }
    }

    ctx.restore();
  }

  // -------------------------------------------------------------------
  // 3/4 侧颜版画历史人物肖像（黎曼 / 希尔伯特 / 欧几里得等 8 位学者）
  // -------------------------------------------------------------------
  function drawScholarHeadAndShoulders(ctx, v, t, scale, showBody) {
    const s = scale || 1.0;
    const tilt = Math.sin(t * 1.15) * 0.014;
    ctx.save();
    ctx.scale(s, s);
    ctx.rotate(tilt);

    if (showBody !== false) {
      ctx.fillStyle = v.coat;
      ctx.beginPath();
      ctx.moveTo(-116, 174);
      ctx.bezierCurveTo(-112, 82, -74, 46, -24, 34);
      ctx.lineTo(24, 34);
      ctx.bezierCurveTo(72, 48, 110, 84, 120, 174);
      ctx.closePath(); ctx.fill();

      ctx.fillStyle = v.cream;
      ctx.beginPath(); ctx.moveTo(-22, 32); ctx.quadraticCurveTo(0, 42, 22, 32); ctx.lineTo(8, 102); ctx.lineTo(-8, 102); ctx.closePath(); ctx.fill();

      ctx.fillStyle = v.ink;
      ctx.beginPath();
      ctx.moveTo(-26, 34); ctx.bezierCurveTo(-48, 62, -52, 92, -16, 118); ctx.lineTo(-28, 72); ctx.lineTo(-16, 42); ctx.closePath();
      ctx.moveTo(26, 34); ctx.bezierCurveTo(48, 62, 52, 92, 16, 118); ctx.lineTo(28, 72); ctx.lineTo(16, 42); ctx.closePath();
      ctx.fill();
      ctx.beginPath(); ctx.moveTo(-7, 52); ctx.lineTo(7, 52); ctx.lineTo(10, 102); ctx.lineTo(0, 112); ctx.lineTo(-10, 102); ctx.closePath(); ctx.fill();
    }

    ctx.fillStyle = v.cream;
    ctx.beginPath(); ctx.moveTo(-16, 10); ctx.lineTo(16, 10); ctx.lineTo(18, 40); ctx.lineTo(-18, 40); ctx.closePath(); ctx.fill();

    ctx.fillStyle = v.cream;
    ctx.beginPath();
    ctx.moveTo(-26, -34);
    ctx.bezierCurveTo(-18, -68, 22, -68, 30, -34);
    ctx.bezierCurveTo(32, -24, 30, -16, 33, -10);
    ctx.lineTo(40, -1);
    ctx.quadraticCurveTo(34, 3, 33, 8);
    ctx.bezierCurveTo(32, 20, 22, 30, 8, 32);
    ctx.bezierCurveTo(-10, 32, -24, 22, -28, 6);
    ctx.bezierCurveTo(-34, 4, -34, -10, -26, -12);
    ctx.bezierCurveTo(-30, -20, -28, -28, -26, -34);
    ctx.closePath(); ctx.fill();

    if (v.hat === 'swept') {
      ctx.fillStyle = v.ink;
      ctx.beginPath();
      ctx.moveTo(-18, -62); ctx.bezierCurveTo(-46, -54, -56, -24, -48, 8);
      ctx.bezierCurveTo(-40, 22, -24, 24, -22, 6); ctx.bezierCurveTo(-24, -12, -22, -32, -8, -44);
      ctx.bezierCurveTo(6, -52, 22, -52, 28, -42); ctx.bezierCurveTo(20, -68, -4, -70, -18, -62);
      ctx.closePath(); ctx.fill();
    } else if (v.hat === 'fedora') {
      ctx.fillStyle = v.ink;
      ctx.beginPath(); ctx.moveTo(-26, -42); ctx.bezierCurveTo(-36, -22, -36, 0, -24, 8); ctx.lineTo(-18, -16); ctx.closePath(); ctx.fill();
      ctx.fillStyle = v.cream;
      ctx.beginPath(); ctx.ellipse(2, -54, 72, 16, -0.07, 0, Math.PI * 2); ctx.fill();
      ctx.beginPath(); ctx.moveTo(-36, -54); ctx.bezierCurveTo(-32, -88, -16, -98, 2, -96); ctx.bezierCurveTo(20, -98, 34, -84, 36, -54); ctx.closePath(); ctx.fill();
      ctx.fillStyle = v.ink; ctx.fillRect(-35, -66, 70, 11);
      ctx.strokeStyle = v.ink; ctx.lineWidth = 2.2;
      ctx.beginPath(); ctx.ellipse(2, -54, 72, 16, -0.07, 0, Math.PI * 2); ctx.stroke();
    } else if (v.hat === 'turban') {
      ctx.fillStyle = v.coat;
      ctx.beginPath(); ctx.moveTo(-36, -26); ctx.bezierCurveTo(-48, -64, -14, -92, 28, -74); ctx.bezierCurveTo(46, -64, 42, -38, 26, -34); ctx.bezierCurveTo(4, -46, -18, -42, -36, -26); ctx.closePath(); ctx.fill();
    } else if (v.hat === 'beret') {
      ctx.fillStyle = v.ink;
      ctx.beginPath(); ctx.ellipse(-6, -62, 58, 22, -0.15, 0, Math.PI * 2); ctx.fill();
      ctx.fillStyle = '#DED8CC';
      ctx.beginPath(); ctx.arc(-30, -22, 16, 0, Math.PI * 2); ctx.arc(-28, -4, 14, 0, Math.PI * 2); ctx.fill();
    } else if (v.hat === 'band') {
      ctx.fillStyle = v.coat;
      ctx.beginPath(); ctx.arc(-8, -42, 40, Math.PI * 0.85, Math.PI * 2.08); ctx.bezierCurveTo(-32, -26, -42, -8, -32, 14); ctx.closePath(); ctx.fill();
      ctx.strokeStyle = v.cream; ctx.lineWidth = 6;
      ctx.beginPath(); ctx.moveTo(-36, -46); ctx.quadraticCurveTo(0, -56, 30, -40); ctx.stroke();
    } else if (v.hat === 'parted' || v.hat === 'parted_sleek') {
      ctx.fillStyle = v.ink;
      ctx.beginPath(); ctx.moveTo(-30, -12); ctx.bezierCurveTo(-38, -56, -4, -78, 30, -56); ctx.bezierCurveTo(38, -48, 34, -34, 24, -38); ctx.bezierCurveTo(10, -48, -14, -42, -24, -14); ctx.closePath(); ctx.fill();
    } else if (v.hat === 'wild') {
      ctx.fillStyle = '#EAE4DA';
      for (let i = 0; i < 8; i++) {
        const a = Math.PI * (0.78 + (i / 7) * 1.25);
        ctx.beginPath(); ctx.arc(Math.cos(a) * 34 - 4, -26 + Math.sin(a) * 34, 20, 0, Math.PI * 2); ctx.fill();
      }
    }

    if (v.beard === 'full_victorian' || v.beard === 'full_greek') {
      ctx.fillStyle = v.beard === 'full_greek' ? v.coat : v.ink;
      ctx.beginPath(); ctx.moveTo(-22, -4); ctx.bezierCurveTo(-18, 22, -4, 46, 12, 48); ctx.bezierCurveTo(28, 46, 38, 26, 36, 4); ctx.quadraticCurveTo(24, 2, 18, 6); ctx.quadraticCurveTo(4, 14, -12, 4); ctx.closePath(); ctx.fill();
    } else if (v.beard === 'goatee') {
      ctx.fillStyle = v.ink;
      ctx.beginPath(); ctx.moveTo(14, 4); ctx.quadraticCurveTo(28, 0, 36, 6); ctx.quadraticCurveTo(26, 10, 14, 4); ctx.fill();
      ctx.beginPath(); ctx.moveTo(10, 16); ctx.lineTo(28, 16); ctx.lineTo(18, 38); ctx.closePath(); ctx.fill();
    } else if (v.beard === 'mustache') {
      ctx.fillStyle = '#EAE4DA';
      ctx.beginPath(); ctx.ellipse(22, 5, 16, 6, 0.1, 0, Math.PI * 2); ctx.fill();
    }

    if (v.glasses) {
      ctx.strokeStyle = v.ink; ctx.lineWidth = 2.4;
      ctx.beginPath();
      ctx.arc(10, -22, 9.5, 0, Math.PI * 2);
      ctx.arc(31, -22, 8.5, 0, Math.PI * 2);
      ctx.moveTo(19.5, -22); ctx.lineTo(22.5, -22);
      ctx.moveTo(0.5, -22); ctx.lineTo(-22, -16);
      ctx.stroke();
    }
    ctx.restore();
  }

  function renderScholarActor(ctx, actor, t, p) {
    const v = SCHOLAR_VARIANTS[actor.variant] || SCHOLAR_VARIANTS.riemann;
    const pose = actor.pose || 'bust_portrait';
    const x = mapX(actor.x !== undefined ? actor.x : 960);
    const y = mapY(actor.y !== undefined ? actor.y : 860);
    const scale = (actor.scale !== undefined ? Number(actor.scale) : 1.0) * (isVertical() ? 0.85 : 1.0);
    const flip = actor.facing === 'left' ? -1 : 1;

    ctx.save();
    ctx.translate(x, y);
    ctx.scale(scale * flip, scale);

    if (pose === 'write_desk') {
      drawScholarHeadAndShoulders(ctx, v, t, 1.55, true);
      ctx.fillStyle = '#241610'; ctx.fillRect(-280, 152, 560, 140);
      ctx.fillStyle = '#F2E2C2';
      ctx.beginPath(); ctx.moveTo(-180, 156); ctx.lineTo(28, 148); ctx.lineTo(10, 192); ctx.lineTo(-198, 200); ctx.closePath(); ctx.fill();
      const wx = -62 + Math.sin(t * 4.5) * 12;
      const wy = 168 + Math.cos(t * 7.2) * 3;
      ctx.fillStyle = v.coat;
      ctx.beginPath(); ctx.moveTo(-64, 118); ctx.quadraticCurveTo(-84, 160, wx - 16, wy + 12); ctx.lineTo(wx - 4, wy - 4); ctx.quadraticCurveTo(-48, 134, -36, 108); ctx.closePath(); ctx.fill();
      ctx.fillStyle = '#EFE2C6';
      ctx.beginPath(); ctx.moveTo(wx, wy); ctx.quadraticCurveTo(wx + 24, wy - 56, wx + 54, wy - 96); ctx.quadraticCurveTo(wx + 56, wy - 44, wx + 12, wy - 10); ctx.closePath(); ctx.fill();
      ctx.strokeStyle = '#6A4728'; ctx.lineWidth = 2.4;
      ctx.beginPath(); ctx.moveTo(wx, wy); ctx.quadraticCurveTo(wx + 26, wy - 48, wx + 52, wy - 92); ctx.stroke();
    } else if (pose === 'podium_speech') {
      const raise = Math.sin(t * 2.1) * 0.06;
      ctx.save();
      ctx.translate(-86, 62); ctx.rotate(-0.52 + raise);
      ctx.fillStyle = v.coat;
      ctx.beginPath(); ctx.moveTo(-18, 12); ctx.quadraticCurveTo(-24, -52, -14, -108); ctx.lineTo(14, -108); ctx.quadraticCurveTo(22, -52, 18, 12); ctx.closePath(); ctx.fill();
      drawCuteHand(ctx, 0, -118, -0.1, 1.35, { skin: v.cream, line: v.ink }, 'reach_pick');
      ctx.restore();

      drawScholarHeadAndShoulders(ctx, v, t, 1.48, true);
      ctx.fillStyle = '#4B2418';
      ctx.beginPath(); ctx.moveTo(-230, 148); ctx.lineTo(230, 148); ctx.lineTo(204, 280); ctx.lineTo(-204, 280); ctx.closePath(); ctx.fill();
      ctx.fillStyle = '#6E3924'; ctx.fillRect(-248, 132, 496, 22);
      ctx.strokeStyle = '#D9A858'; ctx.lineWidth = 5;
      ctx.beginPath(); ctx.moveTo(-162, 132); ctx.quadraticCurveTo(-176, 86, -138, 72); ctx.stroke();
      ctx.fillStyle = '#E6B862'; ctx.beginPath(); ctx.arc(-132, 74, 22, Math.PI, Math.PI * 2); ctx.fill();
    } else {
      drawScholarHeadAndShoulders(ctx, v, t, 1.65, true);
    }
    ctx.restore();
  }

  function renderActor(ctx, actor, t, p) {
    if (!actor || typeof actor !== 'object') return;
    if (actor.character === 'scholar') renderScholarActor(ctx, actor, t, p);
    else renderAiGirlActor(ctx, actor, t, p);
  }

  function renderActors(ctx, comp, t, p) {
    if (!Array.isArray(comp.actors)) return;
    comp.actors.forEach((actor) => { renderActor(ctx, actor, t, p); });
  }

  global.CineActorEngine = {
    CHARACTER_THEMES,
    SCHOLAR_VARIANTS,
    renderActor,
    renderActors,
    drawScholarHeadAndShoulders,
    drawGoldenApple,
    drawClaudeSunburst,
    drawGptKnot,
    drawFourPointStar,
  };
})(window);
