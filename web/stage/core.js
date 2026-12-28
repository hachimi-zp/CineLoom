/**
 * CineLoom Core Primitives (V5.0):
 * - 动态画幅支持（16:9 1920x1080 与 9:16 1080x1920 原生自适应）
 * - 归一化确定性粒子池（任意画幅满屏铺满、零闪烁）
 * - 通用程序化画笔与精确时间戳驱动 3D 机械翻页时钟
 */
(function (global) {
  'use strict';

  const core = {
    W: 1920,
    H: 1080,
    aspect: '16:9',
  };

  function setViewport(w, h, aspect) {
    core.W = w || 1920;
    core.H = h || 1080;
    core.aspect = aspect || (core.H > core.W ? '9:16' : '16:9');
  }

  function clamp(v, a, b) { return Math.max(a, Math.min(b, v)); }
  function lerp(a, b, t) { return a + (b - a) * clamp(t, 0, 1); }
  function easeLinear(t) { return clamp(t, 0, 1); }
  function easeIn(t) { t = clamp(t, 0, 1); return t * t * t; }
  function easeOut(t) { t = clamp(t, 0, 1); return 1 - Math.pow(1 - t, 3); }
  function easeInOut(t) { t = clamp(t, 0, 1); return t < 0.5 ? 2 * t * t : 1 - Math.pow(-2 * t + 2, 2) / 2; }
  function easeOutBack(t) {
    t = clamp(t, 0, 1);
    const c1 = 1.65, c3 = c1 + 1;
    return 1 + c3 * Math.pow(t - 1, 3) + c1 * Math.pow(t - 1, 2);
  }
  // Solve x(s) = t. Keep a bracket even during Newton steps: at 100/100
  // the derivative vanishes inside the interval, not just at the endpoints.
  function cubicBezier(x1,y1,x2,y2) {
    if (![x1,y1,x2,y2].every(Number.isFinite) || Math.min(x1,x2)<0 || Math.max(x1,x2)>1)
      throw new RangeError('Invalid cubic-bezier controls');
    const evalAt=(s,a,b)=>3*s*(1-s)*((1-s)*a+s*b)+s*s*s;
    return t=>{
      if (!(t>0)) return 0;
      if (t>=1) return 1;
      // Exact inverse near the stationary inflection avoids cancellation.
      if (x1===1 && x2===0) return evalAt(.5+Math.cbrt((t-.5)/4),y1,y2);
      let lo=0, hi=1, s=t;
      for(let i=0;i<48;i++){
        const error=evalAt(s,x1,x2)-t;
        if(error===0 || hi-lo<1e-12)break;
        if(error<0)lo=s;else hi=s;
        const d=3*((1-s)**2*x1+2*s*(1-s)*(x2-x1)+s*s*(1-x2));
        const next=d>1e-9 && i<10 ? s-error/d : NaN;
        s=next>lo && next<hi ? next : (lo+hi)/2;
      }
      return evalAt(s,y1,y2);
    };
  }
  const aeEase=(x,y)=>cubicBezier(clamp(x,0,100)/100,0,1-clamp(y,0,100)/100,1);
  const curves=new Map(Object.entries({
    linear:easeLinear, ease_in:easeIn, ease_out:easeOut, ease_out_back:easeOutBack,
    ease_in_out:easeInOut, ae_snap:aeEase(100,100), ae_charge:aeEase(100,33),
    ae_glide:aeEase(33,100), ae_cue_out:aeEase(0,100), ae_drop_in:aeEase(100,0)
  }));
  function applyEase(t,spec) {
    if(!spec)return easeInOut(t);
    if(curves.has(spec))return curves.get(spec)(t);
    const key=String(spec).trim();
    const pair=key.match(/^(\d+(?:\.\d+)?)\s*\/\s*(\d+(?:\.\d+)?)$/);
    const css=key.match(/^cubic-bezier\(([^()]+)\)$/);
    const a=css && css[1].split(',').map(v=>v.trim()?Number(v):NaN);
    let curve=easeInOut;
    if(pair && +pair[1]<=100 && +pair[2]<=100)curve=aeEase(+pair[1],+pair[2]);
    else if(a && a.length===4 && a.every(Number.isFinite) && [a[0],a[2]].every(x=>x>=0&&x<=1))
      curve=cubicBezier(...a);
    curves.set(spec,curve);
    return curve(t);
  }
  // Shared by director and snapshots. Keep the zero line visible for overshoot curves.
  function velocityGraph(ctx, spec, phase, w, h, dt=1/60) {
    const speed = t => spec ? sampleCurveVelocity(spec,t,dt) : 0;
    const values = Array.from({length:121}, (_,i)=>speed(i/120));
    const lo = Math.min(0,...values), hi = Math.max(1,...values);
    const y = v => h-3-(v-lo)/(hi-lo)*(h-6);
    ctx.save();
    ctx.strokeStyle = '#45555a';
    ctx.lineWidth = 1;
    ctx.beginPath();
    for (const fraction of [0,.25,.5,.75,1]) {
      ctx.moveTo(w*fraction,0); ctx.lineTo(w*fraction,h);
    }
    ctx.moveTo(0,y(0)); ctx.lineTo(w,y(0)); ctx.stroke();
    ctx.beginPath();
    values.forEach((v,i)=>ctx.lineTo(i*w/120,y(v)));
    ctx.strokeStyle = '#83e4c9';
    ctx.lineWidth = 3;
    ctx.stroke();
    const v = speed(phase);
    ctx.fillStyle = '#ffcb70';
    ctx.beginPath(); ctx.arc(phase*w,y(v),5,0,Math.PI*2); ctx.fill();
    ctx.restore();
    return v;
  }

  function sampleCurveVelocity(spec,t,dt=1/60){
    const step=Number.isFinite(dt)&&dt>0?dt:1/60;
    const a=clamp(t-step,0,1),b=clamp(t+step,0,1);
    return b>a?(applyEase(b,spec)-applyEase(a,spec))/(b-a):0;
  }
  function hexToRgb(hex) {
    if (Array.isArray(hex)) return hex;
    const clean = String(hex || '#000000').replace('#', '').trim();
    if (clean.length === 3) {
      return [
        parseInt(clean[0] + clean[0], 16),
        parseInt(clean[1] + clean[1], 16),
        parseInt(clean[2] + clean[2], 16),
      ];
    }
    const n = parseInt(clean.slice(0, 6), 16) || 0;
    return [(n >> 16) & 255, (n >> 8) & 255, n & 255];
  }

  function mixRGB(c1, c2, t) {
    const a = hexToRgb(c1);
    const b = hexToRgb(c2);
    t = clamp(t, 0, 1);
    return `rgb(${Math.round(lerp(a[0], b[0], t))},${Math.round(lerp(a[1], b[1], t))},${Math.round(lerp(a[2], b[2], t))})`;
  }

  function rgbaFromHex(hex, alpha) {
    const [r, g, b] = hexToRgb(hex);
    return `rgba(${r},${g},${b},${clamp(alpha, 0, 1).toFixed(3)})`;
  }

  function mkRng(seed) {
    let s = seed >>> 0;
    return function () {
      s = (s * 1664525 + 1013904223) >>> 0;
      return s / 4294967296;
    };
  }

  // 归一化确定性粒子池（u, v ∈ [0, 1] 同时兼容 16:9 与 9:16 满屏渲染）
  const rng = mkRng(19160507);
  const POOLS = {
    STARS: Array.from({ length: 240 }, (_, i) => {
      const u = rng(), v = rng();
      return {
        u, v,
        x: u * 1920,
        y: v * (1080 * 0.72),
        r: 0.9 + rng() * 2.5,
        ph: rng() * Math.PI * 2,
        appear: rng() * 0.58,
        col: i % 5 === 0 ? '#FFE7B3' : (i % 9 === 0 ? '#A5E3FF' : '#F8F6F0'),
      };
    }),
    RAIN: Array.from({ length: 240 }, () => {
      const u = rng(), v = rng();
      return {
        u, v,
        x: u * (1920 + 360),
        y: v * 1080,
        len: 26 + rng() * 38,
        spd: 580 + rng() * 340,
        op: 0.16 + rng() * 0.25,
      };
    }),
    SNOW: Array.from({ length: 120 }, () => {
      const u = rng(), v = rng();
      return {
        u, v,
        x: u * 1920,
        y: v * 1080,
        r: 2.0 + rng() * 4.2,
        vy: 42 + rng() * 68,
        vx: -18 + rng() * 36,
        ph: rng() * Math.PI * 2,
        op: 0.35 + rng() * 0.5,
      };
    }),
    PETALS: Array.from({ length: 64 }, () => {
      const u = rng(), v = rng();
      return {
        u, v,
        x: u * 1920,
        y: v * 1080,
        r: 3.5 + rng() * 5.2,
        vx: 24 + rng() * 34,
        vy: 18 + rng() * 26,
        ph: rng() * Math.PI * 2,
        col: rng() > 0.35 ? 'rgba(232,146,154,0.68)' : 'rgba(252,226,214,0.62)',
      };
    }),
    BAMBOO_LEAVES: Array.from({ length: 60 }, () => {
      const u = rng(), v = rng();
      return {
        u, v,
        x: u * (1920 + 240),
        y: v * 1080,
        len: 15 + rng() * 14,
        vx: -95 - rng() * 85,
        vy: 38 + rng() * 44,
        ph: rng() * Math.PI * 2,
        op: 0.42 + rng() * 0.42,
      };
    }),
    EMBERS: Array.from({ length: 100 }, () => {
      const u = rng(), v = rng();
      return {
        u, v,
        x: u * 1920,
        y: v * 1080,
        r: 1.5 + rng() * 3.2,
        vy: 28 + rng() * 52,
        ph: rng() * Math.PI * 2,
        op: 0.35 + rng() * 0.55,
      };
    }),
  };

  function drawCloud(ctx, x, y, scale, color, alpha) {
    ctx.save();
    ctx.translate(x, y);
    ctx.scale(scale, scale);
    ctx.fillStyle = color;
    ctx.globalAlpha = alpha;
    const puffs = [[-64, 8, 36], [-26, -8, 46], [22, -4, 42], [62, 10, 34], [0, 14, 38]];
    puffs.forEach(([px, py, pr]) => {
      ctx.beginPath();
      ctx.ellipse(px, py, pr * 1.45, pr * 0.72, 0, 0, Math.PI * 2);
      ctx.fill();
    });
    ctx.restore();
  }

  function drawHills(ctx, baseY, amp, freq, phase, color, spanW, spanH) {
    const ww = spanW || core.W;
    const hh = spanH || core.H;
    ctx.beginPath();
    ctx.moveTo(-140, hh + 120);
    for (let x = -140; x <= ww + 140; x += 24) {
      const y = baseY - Math.sin(x * freq + phase) * amp - Math.sin(x * freq * 2.1 + phase * 1.7) * (amp * 0.38);
      ctx.lineTo(x, y);
    }
    ctx.lineTo(ww + 140, hh + 120);
    ctx.closePath();
    ctx.fillStyle = color;
    ctx.fill();
  }

  function drawSmoke(ctx, x, y, t, count, driftX, riseH, baseR, col) {
    for (let i = 0; i < count; i++) {
      const life = ((t * 0.42 + i / count) % 1);
      const sx = x + driftX * life + Math.sin(life * 5 + i) * 14 * life;
      const sy = y - riseH * life;
      const sr = baseR * (0.45 + life * 1.65);
      const op = Math.sin(life * Math.PI) * 0.36;
      ctx.save();
      ctx.fillStyle = col;
      ctx.globalAlpha = op;
      ctx.beginPath();
      ctx.arc(sx, sy, sr, 0, Math.PI * 2);
      ctx.fill();
      ctx.restore();
    }
  }

  function drawBirds(ctx, t, p, opts) {
    const isVert = core.aspect === '9:16';
    const count = (opts && opts.count) || 7;
    const startX = (opts && opts.start_x !== undefined) ? opts.start_x : (isVert ? 120 : 540);
    const travelX = (opts && opts.travel_x !== undefined) ? opts.travel_x : (isVert ? 680 : 860);
    const baseY = (opts && opts.y !== undefined) ? opts.y : (isVert ? 620 : 290);
    const color = (opts && opts.color) || '#DCE4F4';
    const alpha = (opts && opts.alpha !== undefined) ? opts.alpha : 0.85;

    ctx.save();
    ctx.globalAlpha = alpha;
    for (let bi = 0; bi < count; bi++) {
      const bx = startX + p * travelX + bi * (isVert ? 58 : 74) - (bi % 2) * 28;
      const by = baseY + Math.sin(bi * 1.3) * 62 - p * 58 + Math.sin(t * 3.5 + bi) * 8;
      const flap = Math.sin(t * 7.8 + bi * 1.1) * 10;
      const bs = 0.72 + (bi % 3) * 0.22;
      ctx.save();
      ctx.translate(bx, by);
      ctx.scale(bs, bs);
      ctx.strokeStyle = color;
      ctx.lineWidth = 3.2;
      ctx.lineCap = 'round';
      ctx.beginPath();
      ctx.moveTo(-22, flap);
      ctx.quadraticCurveTo(-10, -10 - flap * 0.4, 0, 0);
      ctx.quadraticCurveTo(10, -10 - flap * 0.4, 22, flap);
      ctx.stroke();
      ctx.restore();
    }
    ctx.restore();
  }

  // 动态位宽 3D 机械翻页时钟（支持精确解析后的 milestone.t 与 2~6 位翻牌）
  function createFlipClockController(scenes) {
    const fcDigitsEl = document.getElementById('fcDigits');
    const fcYearLbl = document.getElementById('fcYearLbl');
    const fcSubLbl = document.getElementById('fcSubLbl');
    const fcPanel = document.getElementById('flipClock');

    const YEAR_EVENTS = [];
    let lastTracked = '';
    scenes.forEach((sc) => {
      const span = Math.max(0.1, sc.end - sc.start);
      const ms = (sc.params && sc.params.milestones) || [];
      const unit = (sc.params && sc.params.clock_unit !== undefined) ? String(sc.params.clock_unit) : ' 年';
      if (ms.length) {
        ms.forEach((m) => {
          const y = String(m.year || '');
          if (y) {
            const evT = m.t !== undefined ? Number(m.t) : (sc.start + span * (m.at || 0));
            YEAR_EVENTS.push({
              t: evT,
              year: y,
              prev: lastTracked,
              sub: m.sub || '',
              unit: m.unit !== undefined ? String(m.unit) : unit,
              label: m.label || '',
              sceneIdx: sc.index,
            });
            lastTracked = y;
          }
        });
      } else if (sc.year) {
        const y = String(sc.year);
        YEAR_EVENTS.push({
          t: sc.start,
          year: y,
          prev: lastTracked,
          sub: sc.year_sub || '',
          unit,
          label: (sc.params && sc.params.clock_label) || '',
          sceneIdx: sc.index,
        });
        lastTracked = y;
      } else {
        lastTracked = '';
      }
    });

    let tiles = [];
    let currentTileCount = 0;

    function ensureTiles(count) {
      if (count === currentTileCount) return;
      currentTileCount = count;
      fcDigitsEl.innerHTML = '';
      tiles = Array.from({ length: count }, (_, i) => {
        const tile = document.createElement('div');
        tile.className = 'fc-tile';
        tile.innerHTML = `
          <div class="fc-half fc-top"><span id="fcTop${i}">0</span></div>
          <div class="fc-half fc-bot"><span id="fcBot${i}">0</span></div>
          <div class="fc-flap fc-flap-top" id="fcFT${i}"><span id="fcFTs${i}">0</span></div>
          <div class="fc-flap fc-flap-bot" id="fcFB${i}"><span id="fcFBs${i}">0</span></div>
        `;
        fcDigitsEl.appendChild(tile);
        return {
          tile,
          topS: tile.querySelector('#fcTop' + i),
          botS: tile.querySelector('#fcBot' + i),
          ft: tile.querySelector('#fcFT' + i),
          ftS: tile.querySelector('#fcFTs' + i),
          fb: tile.querySelector('#fcFB' + i),
          fbS: tile.querySelector('#fcFBs' + i),
        };
      });
    }

    ensureTiles(4);

    return function updateFlipClock(t, cur) {
      let activeEv = null;
      for (let i = 0; i < YEAR_EVENTS.length; i++) {
        if (YEAR_EVENTS[i].sceneIdx === cur.index && YEAR_EVENTS[i].t <= t + 0.0001) {
          activeEv = YEAR_EVENTS[i];
        }
      }
      if (!activeEv) {
        fcPanel.style.opacity = '0';
        return;
      }

      const len = clamp(activeEv.year.length, 2, 6);
      ensureTiles(len);

      const dt = Math.max(0, t - activeEv.t);
      const isFresh = !activeEv.prev || activeEv.prev.length !== activeEv.year.length;
      const popU = isFresh ? easeOutBack(dt / 0.34) : 1.0;
      const op = isFresh ? clamp(easeOut(dt / 0.20), 0, 1) : 1.0;
      fcPanel.style.opacity = op.toFixed(3);
      fcPanel.style.transform = `translateY(${((1 - popU) * 18).toFixed(1)}px) scale(${(0.92 + 0.08 * popU).toFixed(4)})`;

      const newD = activeEv.year.padEnd(len, ' ').slice(0, len);
      const oldD = (activeEv.prev || '0'.repeat(len)).padEnd(len, ' ').slice(0, len);
      const flipDur = 0.38;

      let changedRank = 0;
      for (let i = 0; i < len; i++) {
        const ch = tiles[i];
        const nd = newD[i];
        const parsed = parseInt(nd, 10);
        const od = isFresh ? (Number.isNaN(parsed) ? '-' : String((parsed + 7) % 10)) : oldD[i];
        const changed = isFresh || nd !== oldD[i];
        if (!changed) {
          ch.topS.textContent = nd;
          ch.botS.textContent = nd;
          ch.ft.style.display = 'none';
          ch.fb.style.display = 'none';
          ch.tile.style.transform = 'none';
          continue;
        }
        const delay = changedRank * 0.065;
        changedRank++;
        const u = clamp((dt - delay) / flipDur, 0, 1);

        if (u <= 0) {
          ch.topS.textContent = od;
          ch.botS.textContent = od;
          ch.ft.style.display = 'none';
          ch.fb.style.display = 'none';
          ch.tile.style.transform = 'none';
        } else if (u < 0.5) {
          const ang = -90 * easeInOut(u / 0.5);
          ch.topS.textContent = nd;
          ch.botS.textContent = od;
          ch.ftS.textContent = od;
          ch.ft.style.display = 'block';
          ch.ft.style.transform = `rotateX(${ang.toFixed(1)}deg)`;
          ch.ft.style.filter = `brightness(${(1 - (u / 0.5) * 0.42).toFixed(2)})`;
          ch.fb.style.display = 'none';
          ch.tile.style.transform = 'none';
        } else if (u < 1.0) {
          const u2 = (u - 0.5) / 0.5;
          const ang = 90 * (1 - easeOut(u2));
          ch.topS.textContent = nd;
          ch.botS.textContent = od;
          ch.ft.style.display = 'none';
          ch.fbS.textContent = nd;
          ch.fb.style.display = 'block';
          ch.fb.style.transform = `rotateX(${ang.toFixed(1)}deg)`;
          ch.fb.style.filter = `brightness(${(0.72 + u2 * 0.34).toFixed(2)})`;
          const bump = Math.sin(u2 * Math.PI) * 2.5;
          ch.tile.style.transform = `translateY(${bump.toFixed(1)}px)`;
        } else {
          ch.topS.textContent = nd;
          ch.botS.textContent = nd;
          ch.ft.style.display = 'none';
          ch.fb.style.display = 'none';
          ch.tile.style.transform = 'none';
        }
      }

      fcYearLbl.textContent = activeEv.label || (activeEv.year + activeEv.unit);
      fcSubLbl.textContent = activeEv.sub || '';
      fcSubLbl.style.opacity = clamp(easeOut(dt / 0.28), 0, 1).toFixed(3);
    };
  }

  // 确定性 35mm 电影颗粒离屏纹理（预烘焙透明噪点，单次 source-over 绘制，<1ms/帧且跨 Worker 像素一致）
  let grainTile = null;
  function getGrainTile() {
    if (grainTile) return grainTile;
    const gw = 512, gh = 288;
    const c = document.createElement('canvas');
    c.width = gw; c.height = gh;
    const gctx = c.getContext('2d');
    const img = gctx.createImageData(gw, gh);
    const grng = mkRng(20261222);
    const d = img.data;
    for (let i = 0; i < d.length; i += 4) {
      const r = grng();
      const bright = r > 0.5 ? 255 : 0;
      const a = Math.floor(Math.abs(r - 0.5) * 2 * 140);
      d[i] = bright;
      d[i + 1] = bright;
      d[i + 2] = bright;
      d[i + 3] = a;
    }
    gctx.putImageData(img, 0, 0);
    grainTile = c;
    return c;
  }

  function drawFilmGrain(ctx, frameIdx, strength) {
    const alpha = clamp(Number(strength) || 0, 0, 0.25);
    if (alpha <= 0.002) return;
    const tile = getGrainTile();
    const fi = Math.abs(Math.floor(frameIdx || 0));
    const flipX = (fi & 1) ? -1 : 1;
    const flipY = (fi & 2) ? -1 : 1;
    const jitX = ((fi * 29) % 48) - 24;
    const jitY = ((fi * 43) % 48) - 24;
    ctx.save();
    ctx.globalAlpha = alpha * 1.35;
    ctx.translate(core.W * 0.5 + jitX, core.H * 0.5 + jitY);
    ctx.scale(flipX, flipY);
    ctx.drawImage(tile, -core.W * 0.55, -core.H * 0.55, core.W * 1.1, core.H * 1.1);
    ctx.restore();
  }

  // Antigravity exports have a white page. Key the border-connected area
  // once on load, retaining light fabric and highlights inside the outline.
  function keyPaper(img) {
    const w = img.naturalWidth, h = img.naturalHeight;
    const canvas = document.createElement('canvas');
    canvas.width = w;
    canvas.height = h;
    const ctx = canvas.getContext('2d');
    ctx.drawImage(img, 0, 0);
    const pixels = ctx.getImageData(0, 0, w, h);
    const data = pixels.data;
    const queue = new Uint32Array(w * h);
    let end = 0;
    function visit(i) {
      const k = 4 * i;
      if (!data[k + 3] || Math.min(data[k], data[k+1], data[k+2]) < 239) return;
      data[k + 3] = 0;
      queue[end++] = i;
    }
    for (let x = 0; x < w; x++) { visit(x); visit(w * (h - 1) + x); }
    for (let y = 0; y < h; y++) { visit(y * w); visit(y * w + w - 1); }
    // Seed plain paper enclosed by hair loops too. Require a solid
    // white patch so tiny eye reflections and pale fabric stay intact.
    for (let y = 3; y < h - 3; y += 3) {
      for (let x = 3; x < w - 3; x += 3) {
        const i = y * w + x;
        let paper = true;
        for (let dy = -3; dy <= 3 && paper; dy += 3) {
          for (let dx = -3; dx <= 3; dx += 3) {
            const k = (i + dy * w + dx) * 4;
            if (Math.min(data[k], data[k+1], data[k+2]) < 251) {
              paper = false;
              break;
            }
          }
        }
        if (paper) visit(i);
      }
    }
    for (let j = 0; j < end; j++) {
      const i = queue[j];
      if (i % w) visit(i - 1);
      if (i % w < w - 1) visit(i + 1);
      if (i >= w) visit(i - w);
      if (i < w * (h - 1)) visit(i + w);
    }
    ctx.putImageData(pixels, 0, 0);
    return canvas;
  }

  // Portrait stages use a 1080px artboard. Fit before painting so text metrics
  // and the actual ink agree even with different platform fallback fonts.
  function portraitTools(ctx, lookup) {
    function type(value, x, y, size, color, width = 850, weight = 900) {
      if (!value) return;
      ctx.fillStyle = color;
      ctx.textAlign = 'center';
      ctx.textBaseline = 'middle';
      const font = px => weight + ' ' + px + 'px "Microsoft YaHei", "PingFang SC", sans-serif';
      ctx.font = font(size);
      const measured = ctx.measureText(value).width;
      if (measured > width) ctx.font = font(size * width / measured);
      ctx.fillText(value, x, y);
    }
    function portrait(src, x, top, width) {
      const img = src && lookup(src);
      if (!img) return;
      const height = width * img.height / img.width;
      ctx.drawImage(img, x - width / 2, top - height * ((src.includes('gpt') || src === 'portrait0') ? .028 : .088), width, height);
    }
    function polygon(color, ...points) {
      ctx.fillStyle = color;
      ctx.beginPath();
      for (let i = 0; i < points.length; i += 2) ctx.lineTo(points[i], points[i+1]);
      ctx.closePath();
      ctx.fill();
    }
    return {type, portrait, polygon};
  }

  Object.assign(core, {
    portraitTools,
    keyPaper,
    setViewport,
    clamp,
    lerp,
    easeLinear,
    easeIn,
    easeOut,
    easeInOut,
    easeOutBack,
    cubicBezier, aeEase, sampleCurveVelocity, applyEase, velocityGraph,
    hexToRgb,
    mixRGB,
    rgbaFromHex,
    mkRng,
    POOLS,
    drawCloud,
    drawHills,
    drawSmoke,
    drawBirds,
    drawFilmGrain,
    createFlipClockController,
  });

  global.CineCore = core;
})(window);
