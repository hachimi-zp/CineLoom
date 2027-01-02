// CineLoom V11 Spatial Atlas: True 3D Perspective Infinite Timeline, Model Cards,
// 3D Extruded Voxel Stacks, Dual-Fan GPU Props, Tournament Elimination Brackets,
// Leaderboards, Prompt Showcases & 2.5D AI-Girl Standees.
// 100% deterministic, random-access seekable, compatible with 60fps + 180° shutter blur.
window.CineSpatialAtlas = (() => {
  'use strict';
  const C = window.CineCore;
  const RAD = Math.PI / 180;
  const TAU = Math.PI * 2;

  const THEMES = {
    atlas_light: {
      bgCenter: '#F7F7F5',
      bgEdge: '#E7E8E6',
      grid: '#DCDEDB',
      gridMajor: '#CACDC8',
      ink: '#15181E',
      muted: '#5D6570',
      accent: '#188868',
      warn: '#D94436',
      gold: '#E5B422',
      cardBg: '#FFFFFF',
    },
    paper_studio: {
      bgCenter: '#FAF8F2',
      bgEdge: '#E8E4D8',
      grid: '#E4E0D4',
      gridMajor: '#D2CDBE',
      ink: '#181A1F',
      muted: '#5A635E',
      accent: '#1F8A70',
      warn: '#D94E3B',
      gold: '#E5B422',
      cardBg: '#FFFEFA',
    },
    engineering: {
      bgCenter:'#324256',bgEdge:'#0D1722',grid:'#425267',gridMajor:'#586D83',
      ink:'#142437',muted:'#4B6073',accent:'#146D7F',warn:'#B33C24',gold:'#DA9335',cardBg:'#F5FAFC',light:'#65E6DF',
    },
    night_desk: {
      bgCenter:'#42354D',bgEdge:'#161627',grid:'#52455B',gridMajor:'#625467',
      ink:'#32203A',muted:'#745C6B',accent:'#A74B31',warn:'#C63D28',gold:'#FFC878',cardBg:'#FFF9F0',light:'#FFCA83',
    },
    blueprint: {
      bgCenter:'#174B80',bgEdge:'#0B2750',grid:'#235A8D',gridMajor:'#3C70A8',
      ink:'#102D51',muted:'#415C79',accent:'#196594',warn:'#C33F38',gold:'#FFBA51',cardBg:'#F4FBFF',light:'#A5E7FF',
    },
    slate_lab: {
      bgCenter: '#F1F5F9',
      bgEdge: '#DCE4EE',
      grid: '#D7E0EC',
      gridMajor: '#BFCDE0',
      ink: '#162235',
      muted: '#53647A',
      accent: '#2F65B5',
      warn: '#C24653',
      gold: '#D99E26',
      cardBg: '#FFFFFF',
    },
  };

  const focusIds = (k) => [].concat(k?.focus_node || []);
  // Bound retained RGBA surfaces per browser, including intermediate MG states.
  const cardCache = new Map();
  const cardPad = 22;
  let cachePixels = 0;
  function rememberCard(key, result) {
    const cost = result.canvas.width * result.canvas.height;
    const limit = 16 * 1024 * 1024;
    if (cost > limit) return;
    while (cachePixels + cost > limit) {
      const oldest = cardCache.keys().next().value;
      const {canvas} = cardCache.get(oldest);
      cachePixels -= canvas.width * canvas.height;
      cardCache.delete(oldest);
    }
    cardCache.set(key,result);
    cachePixels += cost;
  }

  // One optical axis for the forward projection, orbit inversion and grid framing.
  const opticalX = (w,h) => w * .5;

  function shotPose(atlas, k, W, H) {
    const ids = (H > W && k.portrait_focus) || focusIds(k);
    const list = atlas.nodes.filter((n) => ids.includes(n.id));
    const portrait = H > W;
    const tilt = (k.tilt_x_deg ?? 34) * RAD;
    const yaw = (k.yaw_deg ?? -12) * RAD;

    let x = k.cam_x ?? 0;
    let y = k.cam_y ?? 0;
    let z = k.zoom ?? 1;

    if (list.length) {
      const l = Math.min(...list.map((n) => n.wx - n.w * 0.5));
      const r = Math.max(...list.map((n) => n.wx + n.w * 0.5));
      const u = Math.min(...list.map((n) => n.kind === 'character_standee' ? n.wy - n.h * 1.15 : n.wy - n.h * 0.5));
      const d = Math.max(...list.map((n) => n.kind === 'character_standee' ? n.wy + 95 : n.wy + n.h * 0.5));
      if (k.cam_x == null) x = (l + r) * 0.5;
      if (k.cam_y == null) y = (u + d) * 0.5;

      const co = Math.abs(Math.cos(yaw)), si = Math.abs(Math.sin(yaw));
      const bw = Math.max(120, (r - l) * co + (d - u) * si);
      const bh = Math.max(120, ((d - u) * co + (r - l) * si) * Math.max(0.48, Math.cos(tilt)));
      const fit = Math.min((W * (portrait ? 0.92 : 0.80)) / bw, (H * (portrait ? 0.66 : 0.68)) / bh);
      z = fit * (k.zoom ?? 1);
      if (portrait) z = Math.min(fit * 1.06, Math.max(fit * .95, z));
    }
    if (portrait && !list.length) z *= atlas.portrait_zoom ?? 1;
    return { x, y, z, tilt, yaw, lens: k.lens ?? 1.48 };
  }

  // A match cut has two optical axes. During the short reveal both marks
  // project to the exact same screen point, including on a portrait canvas.
  function matchPose(b, source, dest, u) {
    const smooth = x => { x = C.clamp(x,0,1); return x*x*(3-2*x); };
    const a = b.cut - .085, d = b.cut + .085;
    const peak = b.kind === 'through' ? 9 : 2.2;
    function aim(pose, mark, weight) {
      const z = C.lerp(pose.z, peak, weight);
      // Interpolate the projected offset, not the world distance. This keeps
      // an off-centre mark from escaping the viewport as magnification rises.
      const offset = (1-weight)*pose.z/z;
      return {...pose, z, tilt:pose.tilt*(1-weight), yaw:pose.yaw*(1-weight),
        x:mark[0]+(pose.x-mark[0])*offset, y:mark[1]+(pose.y-mark[1])*offset};
    }
    const outgoing = aim(source,b.from,smooth(u/a));
    const incoming = aim(dest,b.to,smooth((1-u)/(1-d)));
    if (u<=a) return outgoing;
    if (u>=d) return incoming;
    const mix = smooth((u-a)/(d-a));
    return {...(mix<.5 ? outgoing : incoming), reveal:{outgoing,incoming,mix,kind:b.kind}};
  }

  function cameraAt(atlas, t, W, H) {
    const track = atlas.track || [atlas];
    let cur = shotPose(atlas, track[0], W, H);
    for (const k of track.slice(1)) {
      if (t <= k.start) break;
      const dest = shotPose(atlas, k, W, H);
      if (t >= k.end) { cur = dest; continue; }
      const u = (t-k.start)/(k.end-k.start);
      const kind = k.bridge?.kind;
      if (kind==='through' || kind==='match') return matchPose(k.bridge,cur,dest,u);
      const eased = C.applyEase(u, k.ease || (k.move ? '56/70' : '100/100'));
      const p = kind==='whip' ? eased*eased*(3-2*eased) : eased;
      const source = cur;
      // Endpoint-preserving dolly and perpendicular quadratic control point.
      const arch = 4*p*(1-p);
      const dx = dest.x-source.x, dy = dest.y-source.y;
      const bend = (k.arc ?? (k.move==='sweep' ? Math.min(310, .21*Math.hypot(dx,dy)) : 0))*arch / (Math.hypot(dx,dy) || 1);
      cur = {
        x: C.lerp(cur.x, dest.x, p) - dy*bend,
        y: C.lerp(cur.y, dest.y, p) + dx*bend,
        z: C.lerp(cur.z, dest.z, p) * C.lerp(1, k.dolly ?? (k.move==='dive' ? .48 : k.move==='sweep' ? .87 : 1), arch),
        lens: C.lerp(cur.lens, dest.lens, p),
        tilt: C.lerp(cur.tilt, dest.tilt, p),
        yaw: C.lerp(cur.yaw, dest.yaw, p),
      };
      if (kind==='pullback') cur.z *= 1-.29*arch;
      if (kind==='whip') cur.yaw += .13*arch*Math.sign(dx || 1);
      if (kind==='wipe') cur.wipe = {p, label:k.bridge.label, sign:Math.sign(dx || dy || 1)};
      if (kind==='rack') cur.rack = {source,dest,p,arch};
      if (k.move==='rebound') {
        // One small overshoot with zero velocity at both ends.
        const kick = Math.sin(Math.PI*u)**2 * Math.max(0,u-.34)**2;
        cur.x += dx*.85*kick;
        cur.y += dy*.85*kick;
        cur.z *= 1 + .70*kick;
      }
      if (k.move==='orbit') cur.yaw += arch*.34;
      if (k.move==='follow') {
        const [x,y,h]=window.CineJourney.position(k.flight,u);
        const lift = h*Math.tan(cur.tilt);
        // Flight and easing may have different speed curves. Pin the plane to
        // the optical center at half-time, then hand back to the arrival framing.
        const lock = Math.sin(Math.PI*u)**2;
        cur.x = C.lerp(cur.x,x-lift*Math.sin(cur.yaw),lock);
        cur.y = C.lerp(cur.y,y-lift*Math.cos(cur.yaw),lock);
      }
      if (k.pivot) {
        // Track the pivot between its endpoint screen positions, even as the
        // lens changes. Invert the ground-plane pinhole projection at each phase.
        const a = makeProjector(source,W,H)(...k.pivot);
        const b = makeProjector(dest,W,H)(...k.pivot);
        const sx = C.lerp(a[0],b[0],p) - opticalX(W,H);
        const sy = C.lerp(a[1],b[1],p) - H*(H>W ? .475 : .495);
        const sn = Math.sin(cur.tilt), cs = Math.cos(cur.tilt);
        const focal = Math.max(W,H)*cur.lens;
        const denom = cs + sy*sn/focal;
        if (cs > .05 && denom > .05) {
          const rx = sx*cs/denom, ry = sy/denom;
          const co = Math.cos(cur.yaw), si = Math.sin(cur.yaw);
          cur.x = k.pivot[0] - (rx*co + ry*si)/cur.z - dy*bend;
          cur.y = k.pivot[1] - (ry*co - rx*si)/cur.z + dx*bend;
        }
      }
      break;
    }
    return cur;
  }

  // All phases depend only on the absolute clock, including the return to the desk.
  function actionAt(m, t) {
    if (t < m.start || t >= m.end) return 0;
    if (!m.ramp) return C.applyEase((t - m.start) / (m.end - m.start), m.ease || '65/80');
    return C.applyEase(Math.min(1, (t - m.start) / m.ramp, (m.end - t) / m.ramp), m.ease || '66/78');
  }

  function _evalStandeeBeat(action, p, intensity, dir, ease) {
    const k = C.clamp(p, 0, 1);
    const amp = intensity ?? 1;
    let dx = 0, dy = 0, rot = 0, scale = 1, alphaMul = 1;
    if (action === 'enter') {
      const u = C.applyEase(k, ease || '0/100');
      alphaMul = u;
      scale = 0.90 + 0.10 * u;
      dy = (1 - u) * 38;
    } else if (action === 'exit') {
      const u = C.applyEase(k, ease || '100/0');
      alphaMul = 1 - u;
      scale = 1 - 0.08 * u;
      dy = u * 32;
    } else if (action === 'lean') {
      const bell = Math.sin(Math.PI * C.applyEase(k, ease || '56/76'));
      rot = dir * 0.052 * amp * bell;
      dx = dir * 10 * amp * bell;
      scale = 1 + 0.015 * amp * bell;
    } else if (action === 'rebound') {
      const env = Math.sin(Math.PI * k);
      const lift = Math.pow(Math.max(0, env), 1.25);
      const snap = Math.max(0, Math.sin(Math.PI * Math.min(1, k * 2.0))) * (1 - k);
      dy = -(18 * lift + 9 * snap) * amp;
      scale = 1 + 0.042 * lift * amp;
      rot = -dir * 0.046 * env * Math.cos(Math.PI * k * 0.65) * amp;
    } else if (action === 'speak') {
      const env = Math.sin(Math.PI * k);
      dy = -11 * env * amp;
      scale = 1 + 0.024 * env * amp;
      rot = dir * 0.022 * env * amp;
    } else if (action === 'breath') {
      const env = Math.sin(Math.PI * k) ** 2;
      scale = 1 + 0.018 * env * amp;
      dy = -5 * env * amp;
    } else if (action === 'react') {
      const env = Math.sin(Math.PI * k);
      dy = -14 * env * amp;
      scale = 1 + 0.032 * env * amp;
      rot = dir * 0.036 * env * amp;
    }
    return { dx, dy, rot, scale, alphaMul };
  }

  // Deterministic whole-standee performance state at absolute time t.
  // Anchored strictly at pedestal base; uniform scale only; settles identically to rest after each beat.
  function standeeState(atlas, n, t) {
    const enabled = Boolean(n.perform_enabled || atlas.dialogue || (atlas.motion || []).some(m => m.type === 'perform' && m.target === n.id));
    const st = {
      enabled,
      dx: 0,
      dy: 0,
      rot: 0,
      scale: 1,
      alpha: 1,
      src: n.src,
      marker: 'none',
      markerP: 0,
      bubble: null,
      bubbleP: 0,
      side: 'auto',
      role: 'idle',
      dim: 0,
      active: false,
    };
    if (!enabled) return st;

    const defaultDir = n.wx < 0 ? 1 : -1;
    const popEnvelope = (age, dur) => {
      const inP = C.applyEase(C.clamp(age / Math.min(0.20, dur * 0.35), 0, 1), '0/100');
      const outP = C.applyEase(C.clamp((dur - age) / Math.min(0.18, dur * 0.30), 0, 1), '0/100');
      return Math.min(inP, outP);
    };

    // 1. Standalone `perform` actions (sorted chronologically)
    for (const m of atlas.motion || []) {
      if (m.type !== 'perform' || m.target !== n.id) continue;
      if (t < m.start) {
        if (m.action === 'enter' && st.alpha === 1 && m.start > n.enter + 1e-6) {
          // Only hide before a scheduled `enter` if no prior `enter` already revealed it
          const hadEnter = (atlas.motion || []).some(x => x.type === 'perform' && x.target === n.id && x.action === 'enter' && x.start < m.start);
          if (!hadEnter) st.alpha = 0;
        }
        continue;
      }
      if (t >= m.end) {
        if (m.action === 'exit') st.alpha = 0;
        else if (m.action === 'enter') st.alpha = 1;
        continue;
      }
      const dur = Math.max(0.01, m.end - m.start);
      const age = t - m.start;
      const p = age / dur;
      const dir = m.side === 'left' ? -1 : m.side === 'right' ? 1 : defaultDir;
      const beat = _evalStandeeBeat(m.action, p, m.intensity, dir, m.ease);
      st.dx += beat.dx;
      st.dy += beat.dy;
      st.rot += beat.rot;
      st.scale *= beat.scale;
      if (m.action === 'enter' || m.action === 'exit') st.alpha = beat.alphaMul;
      if (m.resolved_src) st.src = m.resolved_src;
      if (m.side && m.side !== 'auto') st.side = m.side;
      if (m.marker && m.marker !== 'none') {
        st.marker = m.marker;
        st.markerP = popEnvelope(age, dur);
      }
      if (m.bubble) {
        st.bubble = m.bubble;
        st.bubbleP = popEnvelope(age, dur);
      }
      if (m.action === 'speak') st.role = 'speaker';
      st.active = true;
    }

    // 2. Dialogue turns (speaker/listener switching without competing focus)
    const dlg = atlas.dialogue;
    if (dlg && Array.isArray(dlg.turns)) {
      const turn = dlg.turns.find(tr => t >= tr.start && t < tr.end);
      if (turn) {
        const dur = Math.max(0.01, turn.end - turn.start);
        const age = t - turn.start;
        if (turn.speaker === n.id) {
          st.role = 'speaker';
          st.dim = 0;
          if (turn.resolved_src) st.src = turn.resolved_src;
          if (turn.side && turn.side !== 'auto') st.side = turn.side;
          const beatDur = Math.min(0.75, dur * 0.60);
          if (age < beatDur) {
            const dir = turn.side === 'left' ? -1 : turn.side === 'right' ? 1 : defaultDir;
            const beat = _evalStandeeBeat(turn.action || 'speak', age / beatDur, turn.intensity, dir, null);
            st.dx += beat.dx;
            st.dy += beat.dy;
            st.rot += beat.rot;
            st.scale *= beat.scale;
            st.active = true;
          }
          const env = popEnvelope(age, dur);
          if (turn.marker && turn.marker !== 'none') {
            st.marker = turn.marker;
            st.markerP = env;
            if (age < 0.22 || dur - age < 0.20) st.active = true;
          }
          if (turn.bubble) {
            st.bubble = turn.bubble;
            st.bubbleP = env;
            if (age < 0.22 || dur - age < 0.20) st.active = true;
          }
        } else if (turn.listener === n.id) {
          st.role = 'listener';
          st.dim = C.clamp(dlg.listener_dim ?? 0.14, 0, 0.35);
          if (turn.listener_src) st.src = turn.listener_src;
          if (turn.listener_action) {
            const beatDur = Math.min(0.75, dur * 0.50);
            if (age < beatDur) {
              const beat = _evalStandeeBeat(turn.listener_action, age / beatDur, 0.65, defaultDir, null);
              st.dx += beat.dx;
              st.dy += beat.dy;
              st.rot += beat.rot;
              st.scale *= beat.scale;
              st.active = true;
            }
          }
        }
      }
    }
    return st;
  }

  function objectAt(atlas, n, t) {
    let scale = 1, label = n.label, spread = 0, gesture = null;
    for (const m of atlas.motion || []) {
      if (m.target !== n.id || t < m.start) continue;
      if (m.type === 'resize') {
        const u = t >= m.end ? 1 : actionAt(m, t);
        scale = C.lerp(scale, m.scale, u);
        if (u >= .5 && m.label != null) label = m.label;
      }
      if (m.type === 'explode') spread = actionAt(m, t);
      if (m.type === 'gesture' && t < m.end) gesture = m;
    }
    const perform = n.kind === 'character_standee' ? standeeState(atlas, n, t) : null;
    return {scale, label, spread, gesture, perform};
  }

  // Rotate both camera-space basis vectors towards the image plane. At u=0
  // the four corners must coincide with the original world projection.
  function readingProjector(cam, n, u, W, H, centerZ) {
    const src = makeProjector(cam, W, H)(n.wx, n.wy, centerZ);
    const portrait = H > W, f = Math.max(W, H) * (cam.lens ?? 1.48);
    const fit = Math.min(W * (portrait ? .835 : .61) / n.w, H * (portrait ? .56 : .61) / n.h);
    const s = C.lerp(src[3], fit, u);
    const cx = opticalX(W,H);
    const tx = C.lerp(src[0], cx, u);
    const ty = C.lerp(src[1], H * (portrait ? .47 : .465), u) - Math.sin(u * Math.PI) * H * .046;
    const cy = H * (portrait ? .475 : .495);
    const co = Math.cos(cam.yaw * (1-u)), si = Math.sin(cam.yaw * (1-u));
    const cs = Math.cos(cam.tilt * (1-u)), sn = Math.sin(cam.tilt * (1-u));
    return (x, y) => {
      const dx = (x - n.wx) * s, dy = (y - n.wy) * s;
      const rx = dx * co - dy * si, ry = dy * co + dx * si;
      const q = f / Math.max(f * .22, f - ry * sn);
      return [cx + (tx - cx + rx)*q, cy + (ty - cy + ry*cs)*q];
    };
  }

  let focusBuffer;
  // Projection, grid and focus geometry stay in design pixels at draft density.
  const logicalWidth = ctx => ctx.designWidth || ctx.canvas.width;
  const logicalHeight = ctx => ctx.designHeight || ctx.canvas.height;

  function rackFocus(ctx, u) {
    const w = logicalWidth(ctx), h = logicalHeight(ctx);
    focusBuffer ||= document.createElement('canvas');
    if (focusBuffer.width !== w/2 || focusBuffer.height !== h/2) {
      focusBuffer.width = w/2; focusBuffer.height = h/2;
    }
    const g = focusBuffer.getContext('2d');
    g.drawImage(ctx.canvas, 0, 0, w/2, h/2);
    ctx.save();
    ctx.globalAlpha = Math.min(1, u*2);
    ctx.filter = 'blur(' + (10*u) + 'px)';
    ctx.drawImage(focusBuffer, 0, 0, w, h);
    ctx.filter = 'none';
    ctx.globalAlpha = .11*u;
    ctx.fillStyle = '#172434';
    ctx.fillRect(0,0,w,h);
    ctx.restore();
  }

  // Anchor major lines in world coordinates. Cross-fade octaves on zoom.
  function drawGrid(ctx, cam, proj, palette) {
    const zoom = Math.log2(1 / Math.max(.04, cam.z));
    const level = Math.floor(zoom), frac = zoom - level;
    const near = Math.max(logicalWidth(ctx),logicalHeight(ctx)) * (cam.lens ?? 1.48) * .78;
    function line(a,b) {
      if (!cam.studio) { ctx.moveTo(a[0],a[1]);ctx.lineTo(b[0],b[1]);return; }
      if (a[2] >= near && b[2] >= near) return;
      if (a[2] > near || b[2] > near) {
        const [p,q] = a[2] > near ? [a,b] : [b,a];
        const u = (near-q[2])/(p[2]-q[2]);
        const cx = opticalX(logicalWidth(ctx),logicalHeight(ctx)), cy = logicalHeight(ctx)*(logicalHeight(ctx)>logicalWidth(ctx) ? .475 : .495);
        for (const [j,center] of [[0,cx],[1,cy]]) {
          p[j] = center + C.lerp((q[j]-center)*p[3]/q[3],p[j]-center,u);
        }
      }
      ctx.moveTo(a[0],a[1]);ctx.lineTo(b[0],b[1]);
    }
    ctx.save();
    for (const [octave, alpha] of [[level, 1-frac], [level+1, frac]]) {
      if (alpha < .001) continue;
      const step = 72 * 2**octave;
      const x = Math.floor(cam.x / step), y = Math.floor(cam.y / step);
      ctx.globalAlpha = alpha;
      for (const major of [false,true]) {
        ctx.beginPath();
        ctx.strokeStyle = major ? palette.gridMajor : palette.grid;
        ctx.lineWidth = major ? 1.35 : .9;
        for (let i = -54; i <= 54; i++) {
          if (((x+i)%4 === 0) === major) {
            const a = proj((x+i)*step,(y-54)*step), b = proj((x+i)*step,(y+54)*step);
            line(a,b);
          }
          if (((y+i)%4 === 0) === major) {
            const a = proj((x-54)*step,(y+i)*step), b = proj((x+54)*step,(y+i)*step);
            line(a,b);
          }
        }
        ctx.stroke();
      }
    }
    ctx.restore();
  }

  function tracePath(ctx, pts, phase, color) {
    const lengths = pts.slice(1).map(([x,y],i) => Math.hypot(x-pts[i][0],y-pts[i][1]));
    let remaining = phase * lengths.reduce((a,b)=>a+b,0);
    ctx.save();
    ctx.setLineDash([]);
    ctx.lineWidth *= 2.1;
    ctx.beginPath();ctx.moveTo(pts[0][0], pts[0][1]);
    for (let i=0;i<lengths.length;i++) {
      const p = Math.min(1,remaining / Math.max(1e-6,lengths[i]));
      const x = C.lerp(pts[i][0],pts[i+1][0],p), y = C.lerp(pts[i][1],pts[i+1][1],p);
      ctx.lineTo(x,y);
      remaining -= lengths[i];
      if (remaining <= 0 || i === lengths.length-1) {
        ctx.stroke();
        ctx.beginPath();ctx.arc(x,y,ctx.lineWidth*1.3,0,TAU);
        ctx.fillStyle = color;ctx.fill();
        ctx.lineWidth = 3;ctx.strokeStyle = '#fff';ctx.stroke();
        break;
      }
    }
    ctx.restore();
  }

  function probe(atlas, t) {
    if (atlas.take) return window.CineTakes.probe(atlas.take,t-atlas.scene_start);
    for(const track of atlas.prop_tracks || []) for(const k of track.keys) {
      if(t>=k.start && t<k.end) return [k.ease,(t-k.start)/(k.end-k.start)];
    }
    for(const p of atlas.panels || []) {
      if(t>=p.start && t<p.end && (t-p.start<.32 || p.end-t<.24))
        return ['18/92',Math.min((t-p.start)/.32,(p.end-t)/.24)];
    }
    for (const k of (atlas.track || []).slice(1)) {
      if (t >= k.start && t < k.end) {
        return [k.ease || (k.move ? '56/70' : '100/100'), (t - k.start) / Math.max(0.01, k.end - k.start)];
      }
    }
    for (const n of atlas.nodes || []) {
      for (const layer of cardClocks(n)) {
        if (t >= layer.start && t < layer.end)
          return [n.kind==='morph_chart' && layer.mode ? layer.ease : '0/100', (t-layer.start)/(layer.end-layer.start)];
      }
      const length = ['character_standee','voxel_stack','gpu_prop','memory_module'].includes(n.kind) ? .52 : .48;
      if (!n.present && t >= n.enter && t < n.enter+length) return ['0/100', (t-n.enter)/length];
      if (n.eliminated_abs != null && t >= n.eliminated_abs && t < n.eliminated_abs + 0.36) {
        return ['0/100', (t - n.eliminated_abs) / 0.36];
      }
    }
    for (const m of atlas.motion || []) {
      if (t < m.start || t >= m.end) continue;
      const phase = m.ramp ? Math.min(t-m.start,m.end-t)/m.ramp : (t-m.start)/(m.end-m.start);
      if (phase < 1) return [m.ease || (m.ramp ? '66/78' : '65/80'), phase];
    }
    for (const tr of atlas.dialogue?.turns || []) {
      if (t < tr.start || t >= tr.end) continue;
      const dur = Math.max(0.01, tr.end - tr.start), age = t - tr.start;
      const beatDur = Math.min(0.75, dur * 0.60);
      if (age < beatDur) return ['56/76', age / beatDur];
      if ((tr.bubble || (tr.marker && tr.marker !== 'none')) && dur - age < 0.20)
        return ['0/100', (dur - age) / 0.20];
    }
    for (const edge of atlas.edges || []) {
      if (edge.flow && t >= edge.enter && t < edge.enter + edge.flow)
        return ['54/68', (t-edge.enter)/edge.flow];
    }
    for (const sp of atlas.timeline_spines || []) {
      if (t >= sp.enter && t < sp.enter+.72) return ['100/100', (t-sp.enter)/.72];
    }
    return [null, 1];
  }

  function cardClocks(n) {
    const clocks = [...(n.graphics || []), ...(n.steps || []), ...(n.paper_marks || [])];
    for (const m of n.ink_marks || []) {
      clocks.push(m);
      if (m.end_at != null) clocks.push({start:m.end_at-m.fade_out, end:m.end_at});
    }
    return clocks;
  }

  // A hold is reusable only if every visible layer is time independent.
  // Include discrete states so even a seek across a short cue invalidates it.
  function holdKey(atlas, t, W, H) {
    if (atlas.take || atlas.flight || atlas.edges?.length || atlas.timeline_spines?.length ||
        atlas.panels?.some(p => t >= p.start && t < p.end) || moving(atlas,t)) return null;
    const cam = cameraAt(atlas,t,W,H);
    const proj = makeProjector(cam,W,H);
    const state = [cam];
    for (const track of atlas.prop_tracks || []) {
      if (track.keys.some(k => t >= k.start && t < k.end)) return null;
      state.push(track.keys.filter(k => t >= k.end).length);
    }
    for (const m of atlas.motion || []) {
      if (t >= m.start && t < m.end) return null;
    }
    for (const n of atlas.nodes || []) {
      if (t < n.enter || t >= n.leave) continue;
      if (['character_standee','voxel_stack','memory_module','gpu_prop','lab_prop','journey_prop','layer_tower'].includes(n.kind)) {
        const base = proj(n.wx,n.wy);
        if (Math.abs(base[0]-W/2) > W/2 + (n.w+n.h)*base[3]) continue;
        if (n.kind === 'character_standee' && n.perform_enabled) {
          const ps = standeeState(atlas, n, t);
          if (ps.active || (!n.present && t < n.enter + .52)) return null;
          state.push([n.id, ps.alpha > 0 ? 1 : 0, ps.src, ps.role, ps.marker, ps.bubble || '']);
          continue;
        }
      }
      if (n.study_sheet || n.folio || !['card','morph_chart'].includes(n.kind) || (!n.present && t < n.enter+.48)) return null;
      state.push([n.id,cardClocks(n).filter(l => t >= l.end).length]);
    }
    return JSON.stringify(state);
  }

  function moving(atlas, t) {
    return probe(atlas, t)[0] !== null;
  }

  function font(size, weight = 700, mono = false) {
    return `${weight} ${size}px ${mono ? 'Menlo,Consolas,' : '"SF Pro Display","PingFang SC","Helvetica Neue","Microsoft YaHei",'}sans-serif`;
  }

  // Exact 3D pinhole projection: (wx, wy, wz) -> [sx, sy, depth, scale]
  // wz is vertical height UP from the tilted drafting plane!
  function makeProjector(cam, W, H) {
    const co = Math.cos(cam.yaw), si = Math.sin(cam.yaw);
    const cs = Math.cos(cam.tilt), sn = Math.sin(cam.tilt);
    const vertical = H > W;
    const focal = Math.max(W, H) * (cam.lens ?? 1.48); // Strong cinematic perspective foreshortening!
    const cy = H * (vertical ? 0.475 : 0.495);

    return function proj(wx, wy, wz = 0) {
      const dx = (wx - cam.x) * cam.z;
      const dy = (wy - cam.y) * cam.z;
      const dz = wz * cam.z;
      const rx = dx * co - dy * si;
      const ry = dy * co + dx * si;
      // Camera looks down onto plane tilted by `tilt`:
      // ry > 0 is closer to viewer (lower on screen), ry < 0 is farther away (higher on screen).
      const depth = ry * sn + dz * cs;
      const denom = Math.max(focal * 0.22, focal - depth);
      const q = focal / denom;
      const sx = opticalX(W,H) + rx * q;
      const sy = cy + (ry * cs - dz * sn) * q;
      return [sx, sy, depth, cam.z * q];
    };
  }

  // Draw a 2D offscreen canvas texture onto a TRUE 3D-projected perspective plane via sub-triangle warping!
  // Subdividing (nx x ny) projects every grid vertex through the exact pinhole camera -> zero affine shear error!
  function drawPerspectivePlane(ctx, tex, proj, wx, wy, wz, w, h, nx = 6, ny = 4, alpha = 1) {
    if (alpha <= 0.01) return;
    const tw = tex.width, th = tex.height;
    const x0 = wx - w * 0.5, y0 = wy - h * 0.5;

    // Precompute projected grid vertices
    const pts = [];
    for (let j = 0; j <= ny; j++) {
      const row = [];
      const vy = y0 + (j / ny) * h;
      for (let i = 0; i <= nx; i++) {
        const vx = x0 + (i / nx) * w;
        const p = proj(vx, vy, wz);
        row.push([p[0], p[1], (i / nx) * tw, (j / ny) * th]);
      }
      pts.push(row);
    }

    function drawTri(a, b, c) {
      const [x0, y0, u0, v0] = a;
      const [x1, y1, u1, v1] = b;
      const [x2, y2, u2, v2] = c;
      const denom = u0 * (v1 - v2) + u1 * (v2 - v0) + u2 * (v0 - v1);
      if (Math.abs(denom) < 1e-6) return;

      // Expand clip triangle slightly (0.55px) from centroid to eliminate Skia sub-pixel seams
      const cx = (x0 + x1 + x2) / 3, cy = (y0 + y1 + y2) / 3;
      const pad = (x, y) => {
        const dx = x - cx, dy = y - cy;
        const len = Math.hypot(dx, dy) || 1;
        return [x + (dx / len) * 0.6, y + (dy / len) * 0.6];
      };
      const [px0, py0] = pad(x0, y0);
      const [px1, py1] = pad(x1, y1);
      const [px2, py2] = pad(x2, y2);

      const m11 = (x0 * (v1 - v2) + x1 * (v2 - v0) + x2 * (v0 - v1)) / denom;
      const m12 = (x0 * (u2 - u1) + x1 * (u0 - u2) + x2 * (u1 - u0)) / denom;
      const m13 = (x0 * (u1 * v2 - u2 * v1) + x1 * (u2 * v0 - u0 * v2) + x2 * (u0 * v1 - u1 * v0)) / denom;
      const m21 = (y0 * (v1 - v2) + y1 * (v2 - v0) + y2 * (v0 - v1)) / denom;
      const m22 = (y0 * (u2 - u1) + y1 * (u0 - u2) + y2 * (u1 - u0)) / denom;
      const m23 = (y0 * (u1 * v2 - u2 * v1) + y1 * (u2 * v0 - u0 * v2) + y2 * (u0 * v1 - u1 * v0)) / denom;

      ctx.save();
      ctx.beginPath();
      ctx.moveTo(px0, py0);
      ctx.lineTo(px1, py1);
      ctx.lineTo(px2, py2);
      ctx.closePath();
      ctx.clip();
      ctx.transform(m11, m21, m12, m22, m13, m23);
      ctx.drawImage(tex, 0, 0);
      ctx.restore();
    }

    ctx.save();
    ctx.globalAlpha *= alpha;
    for (let j = 0; j < ny; j++) {
      for (let i = 0; i < nx; i++) {
        const tl = pts[j][i], tr = pts[j][i + 1], br = pts[j + 1][i + 1], bl = pts[j + 1][i];
        drawTri(tl, tr, br);
        drawTri(tl, br, bl);
      }
    }
    ctx.restore();
  }

  // Geometric brand watermarks clipped softly inside model_card (replicates GPT-4o / FLUX / Qwen style!)
  function drawBrandWatermark(c, kind, w, h, color) {
    c.save();
    c.globalAlpha = 0.095;
    c.strokeStyle = color;
    c.fillStyle = color;
    const cx = w * 0.62, cy = h * 0.56, r = Math.min(w, h) * 0.42;
    c.translate(cx, cy);
    if (kind === 'openai' || kind === 'gpt') {
      // Interlocking 6-petal hexagonal knot
      c.lineWidth = r * 0.16;
      for (let i = 0; i < 6; i++) {
        c.save();
        c.rotate((i * Math.PI) / 3);
        c.beginPath();
        c.roundRect(-r * 0.28, -r * 0.85, r * 0.56, r * 0.92, r * 0.28);
        c.stroke();
        c.restore();
      }
    } else if (kind === 'claude') {
      // 12-ray sunburst asterisk
      c.lineWidth = r * 0.14;
      c.lineCap = 'round';
      for (let i = 0; i < 12; i++) {
        const ang = (i * TAU) / 12;
        c.beginPath();
        c.moveTo(Math.cos(ang) * r * 0.24, Math.sin(ang) * r * 0.24);
        c.lineTo(Math.cos(ang) * r * 0.95, Math.sin(ang) * r * 0.95);
        c.stroke();
      }
    } else if (kind === 'gemini') {
      // 4-point star sparkle
      c.beginPath();
      c.moveTo(0, -r);
      c.quadraticCurveTo(r * 0.18, -r * 0.18, r, 0);
      c.quadraticCurveTo(r * 0.18, r * 0.18, 0, r);
      c.quadraticCurveTo(-r * 0.18, r * 0.18, -r, 0);
      c.quadraticCurveTo(-r * 0.18, -r * 0.18, 0, -r);
      c.fill();
    } else if (kind === 'flux' || kind === 'open') {
      // Bold diagonal precision stripes
      c.lineWidth = r * 0.20;
      for (let i = -2; i <= 2; i++) {
        c.beginPath();
        c.moveTo(i * r * 0.42 - r * 0.5, r * 0.9);
        c.lineTo(i * r * 0.42 + r * 0.5, -r * 0.9);
        c.stroke();
      }
    } else {
      // Architectural concentric rings
      c.lineWidth = r * 0.12;
      c.beginPath(); c.arc(0, 0, r * 0.85, 0, TAU); c.stroke();
      c.beginPath(); c.arc(0, 0, r * 0.48, 0, TAU); c.stroke();
    }
    c.restore();
  }

  // Reuse the original MG pen strokes in local paper coordinates, before projection.
  function drawCardGraphics(c, layers, t) {
    const mg = window.CineInfographicEngine;
    for (const l of layers) {
      if (t < l.start) continue;
      const u = C.clamp((t-l.start)/(l.end-l.start), 0, 1);
      const v = 1 - Math.pow(1-u, 3);
      const {type, x=0, y=0, size=28, w=100, h=32, color='#162E38'} = l;
      c.save();
      c.translate(x,y);
      c.rotate((l.angle || 0)*Math.PI/180);
      c.fillStyle = c.strokeStyle = color;
      c.lineWidth = l.weight || 4;
      c.lineCap = c.lineJoin = 'round';
      if (type === 'circle') mg.drawHandCircle(c,0,0,w/2,h/2,u,color,c.lineWidth);
      else if (type === 'underline') mg.drawHandUnderline(c,-w/2,w/2,0,u,color,c.lineWidth);
      else if (type === 'strike') mg.drawHandStrike(c,-w/2,w/2,0,u,color,c.lineWidth);
      else if (type === 'check') {
        c.beginPath(); c.moveTo(-w/2,0);
        const q = Math.min(1, u*3);
        c.lineTo(-w/2+w*.33*q,h*.46*q);
        if (u>1/3) c.lineTo(-w*.17+w*.67*(u*1.5-.5),h*(.46-.96*(u*1.5-.5)));
        c.stroke();
      } else {
        c.globalAlpha *= Math.min(1, u*4);
        if (type === 'box' || type === 'bar') {
          const width = type === 'bar' ? w*v*(l.ratio??1) : w;
          c.beginPath(); c.roundRect(-w/2,-h/2,width,h,Math.max(0,l.radius ?? 6)); c.fill();
        } else {
          const stamp = type === 'stamp';
          if (stamp) {
            const scale = 1+.6*(1-v)-.07*Math.sin(Math.PI*u);
            c.scale(scale,scale);
            c.beginPath();c.roundRect(-w/2,-h/2,w,h,7);c.stroke();
          } else if(type!=='answer') c.translate(0,(1-v)*10);
          c.font = font(size, l.weight || 850, !!l.mono);
          c.textAlign = 'center'; c.textBaseline = 'middle';
          const value = type === 'number' ? Math.round(C.lerp(l.from || 0,l.value || 0,v))+(l.suffix || '') : l.text || '';
          if(type!=='answer')c.fillText(value,0,0,l.w ? w*(stamp ? .85 : 1) : 4096);
          if(type==='answer') {
            const total=c.measureText(value).width;
            const before=c.measureText(value.slice(0,l.index)).width;
            const glyph=c.measureText(value[l.index]).width;
            const dx=(before+glyph/2-total/2)*Math.min(1,w/total);
            mg.drawHandCircle(c,dx,0,size*.57,size*.59,u,l.ink,4);
          }
        }
      }
      c.restore();
    }
  }

  // Keep 2x textures for final output and 1x for the half-density draft.
  // Rebuild from the authored state at each seek, including shutter subframes.
  function stepState(node, t) {
    const n = {...node};
    if (node.items) n.items = node.items.slice();
    if (node.series) n.series = node.series.map(s=>({...s,values:s.values.slice()}));
    if (node.pair) n.pair = node.pair.slice();
    for (const step of node.steps || []) {
      if (step.start > t) break;
      const v = Math.min(1, (t-step.start)/(step.end-step.start));
      const u = v*v*(3-2*v);
      n.active = {...step, u};
      if (step.trial) {
        n.previous = n.pair[1];
        n.pair[1] = step.trial;
      }
      if (step.text != null) n.items[step.index] = step.text;
      if (step.value != null) {
        const values = n.series[step.series].values;
        values[step.index] += (step.value-values[step.index])*u;
      }
    }
    return n;
  }

  function drawComparison(c, n, W, H) {
    const ink = '#162F40', teal = '#087766', red = '#C64329';
    const {mode, u=1, note} = n.active || {};
    const opt = n.comparison, choice = n.pair[0].rule === 'last_choice';
    c.save(); c.scale(W/1000,H/610); c.textBaseline='middle';
    function box(x,y,w,h,r,col) {
      c.fillStyle=col; c.beginPath(); c.roundRect(x,y,w,h,r); c.fill();
    }
    function text(s,x,y,size,col=ink,width=900,align='left',weight=800) {
      c.fillStyle=col; c.font=font(size,weight); c.textAlign=align;
      c.fillText(s,x,y,width);
    }
    box(0,0,1000,610,0,'#FFFCF4');
    box(0,0,1000,12,0,ink);
    box(40,40,160,42,8,ink);
    text(n.tag || '对照实验',120,62,23,'white',140,'center');
    text(opt.source || '示例数据',220,63,22,'#48606B',723,'left',650);
    const title = mode==='replace' ? opt.replace_title :
      (mode==='recap' || (mode==='reveal' && u>.5)) ? opt.result_title : null;
    text(title || (mode==='reveal' ? opt.replace_title : null) || n.title || '对照实验',40,137,54,ink,690);
    if (choice) text('标准答案  '+n.pair[0].scale[0],952,138,32,ink,207,'right');
    box(40,182,920,3,0,ink);
    n.pair.forEach((r,i)=>{
      const y=264+i*148, col=r.color || teal;
      const replacing=i && mode==='replace', revealing=i && mode==='reveal';
      const inspecting=i && mode==='inspect';
      box(38,y-60,924,120,14,(replacing || (revealing && u<.5))?'#EFF1ED':col+'0D');
      text('0'+(i+1),65,y,30,'#5B7077');
      box(131,y-29,2,58,0,'#B6C1B9');
      if (choice) {
        const x=162, size=49;
        c.font=font(size,800);
        const width=s=>c.measureText(s).width;
        const k=Math.min(1,536/width(r.reply));
        const old=n.previous;
        const clauses=r.reply.split('，');
        const canSwap=replacing && clauses.length===2 && clauses.slice().reverse().join('，')===old.reply;
        c.save(); c.translate(x,y); c.scale(k,1);
        if (canSwap) {
          const [a,b]=clauses, arc=Math.sin(Math.PI*u)*35;
          text(a,width(b+'，')*(1-u),-arc,size);
          text(b,width(a+'，')*u,arc,size);
          c.globalAlpha=Math.abs(1-2*u);
          text('，',width(u<.5?b:a),0,size);
        } else if (replacing) {
          c.globalAlpha=1-u; text(old.reply,0,0,size);
          c.globalAlpha=u; text(r.reply,0,0,size);
        } else text(r.reply,0,0,size,ink,Math.max(900,width(r.reply)));
        c.restore();
        if (inspecting || revealing || (i && mode==='recap')) {
          const pos=x+k*width(Array.from(r.reply).slice(0,r.index).join(''))+k*width(r.letter)/2;
          const p=Math.min(1,u/.58);
          if (p<1) {
            const scan=pos+(680-pos)*(1-p);
            box(scan-27,y-38,54,76,6,'#F0B33485');
            box(scan-27,y-38,4,76,2,'#D88B0C');
            box(scan+26,y+33,681-scan,4,2,'#EFB947');
          }
          const lap=Math.max(0,(u-.49)/.51);
          if (lap>0) {
            c.beginPath(); c.ellipse(pos,y,33,39,-.32,-2,-2+6.65*lap);
            c.strokeStyle=col; c.lineWidth=5; c.lineCap='round'; c.stroke();
          }
        }
      } else {
        const v=replacing ? n.previous.value+(r.value-n.previous.value)*u : r.value;
        text(i ? opt.test_label || '实验组' : opt.control_label || '对照组',162,y,34,ink,194);
        box(372,y-10,300,20,10,'#D8DFDF');
        if (v>0) box(372,y-10,300*v/r.scale[0],20,10,col);
      }
      const p=revealing ? Math.max(0,(u-.46)/.54) : 1;
      const score=replacing ? n.previous : r;
      c.save(); c.translate(842,y);
      c.globalAlpha=replacing ? Math.max(0,1-u*3) : p;
      const scale=1+.20*Math.sin(Math.PI*p);
      c.rotate(-.068); c.scale(scale,scale);
      c.strokeStyle=score.color||teal; c.lineWidth=4;
      c.beginPath(); c.roundRect(-91,-40,182,80,10); c.stroke();
      // Discrete awards never show impossible intermediate grades.
      text(score.label,0,1,53,score.color||teal,157,'center',900);
      c.restore();
    });
    box(40,496,920,3,0,ink);
    if (mode==='recap' && n.previous) {
      const old=n.previous;
      text((old.reply || opt.test_label || '原值')+'   '+old.label,44,548,28,old.color||red,363);
      text('→   '+n.pair[1].label,425,548,34,teal,151);
      text(note,952,548,30,ink,346,'right');
    } else {
      box(42,529,9,37,4,mode==='inspect'?red:teal);
      text((mode==='reveal' && u<.5 ? opt.retry_prompt : note) || opt.prompt || '',72,550,32,ink,870);
    }
    c.restore();
  }

  function renderCardTexture(n, palette, image, animProgress, eliminatedU, t, scale) {
    const pad = cardPad;
    const cw = Math.ceil((n.w + pad * 2) * scale);
    const ch = Math.ceil((n.h + pad * 2) * scale);
    // Boot paints once before image decoding finishes. Never cache that placeholder.
    const isDynamic = (n.paper_marks && !image(n.src)) || n.study_sheet || n.folio
      || n.kind === 'leaderboard' || n.kind === 'prompt_showcase'
      || ((n.kind === 'chart_card' || n.kind === 'radar_card') && animProgress < 0.999)
      || (n.kind === 'bracket_node' && n.eliminated_abs != null);
    // Layer clocks are absolute so seeking and rendering scenes out of order agree.
    const layers = n.graphics || [];
    const clocks = cardClocks(n);
    const changing = clocks.some(l => t >= l.start && t < l.end);
    const cacheKey = isDynamic || changing ? null : JSON.stringify([n, palette, scale, clocks.filter(l => t >= l.end).length]);
    if (cacheKey && cardCache.has(cacheKey)) {
      const hit = cardCache.get(cacheKey);
      cardCache.delete(cacheKey);
      cardCache.set(cacheKey,hit);
      return hit;
    }

    if (n.steps && n.kind !== 'morph_chart') n = stepState(n,t);
    const canvas = document.createElement('canvas');
    canvas.width = cw;
    canvas.height = ch;
    const c = canvas.getContext('2d');
    c.scale(scale, scale);
    c.translate(pad, pad);

    const W = n.w, H = n.h;
    const accent = n.color || palette.accent;
    const r = n.kind === 'bracket_node' ? 14 : 20;

    // Blank MG cards share an immutable paper base (including both shadows).
    // Never reuse a surface after painting a timed annotation onto it.
    if (n.kind === 'card' && n.blank && layers.length) {
      const base = renderCardTexture({kind:'card', blank:true, w:W, h:H,
        winner:n.winner, color:n.color, bg:n.bg}, palette, image, 0, 0, 0, scale);
      c.drawImage(base.canvas,-pad,-pad,cw/scale,ch/scale);
      c.beginPath();
      c.roundRect(0,0,W,H,r);
      c.clip();
      drawCardGraphics(c,layers,t);
      if (n.ink_marks?.length) window.CineInkMarks.draw(c,n,t);
      const result = {canvas,pad};
      if(cacheKey) rememberCard(cacheKey,result);
      return result;
    }

    if (palette.studio) {
      c.save();
      c.shadowBlur=24;c.shadowOffsetX=6;c.shadowOffsetY=13;c.shadowColor='#0F192933';
      c.beginPath();c.roundRect(0,5,W,H,r);c.fillStyle='#BCC4C1';c.fill();
      c.lineWidth=1.35;c.strokeStyle='#495659';c.stroke();c.restore();
    }
    // Grounded soft shadow + clean black-stroked editorial card body
    c.save();
    c.shadowColor = 'rgba(18, 22, 28, 0.13)';
    c.shadowBlur = 18;
    c.shadowOffsetX = 0;
    c.shadowOffsetY = 9;
    c.beginPath();
    c.roundRect(0, 0, W, H, r);
    c.fillStyle = n.bg || palette.cardBg;
    c.fill();
    c.restore();

    c.beginPath();
    c.roundRect(0, 0, W, H, r);
    c.fillStyle = n.bg || palette.cardBg;
    c.fill();
    c.lineWidth = n.winner ? 4 : 2.6;
    c.strokeStyle = n.winner ? accent : palette.ink;
    c.stroke();

    // Clip interior for watermarks & thumbnails
    c.save();
    c.beginPath();
    c.roundRect(0, 0, W, H, r);
    c.clip();

    if (n.paper_marks) window.CinePaperMarks(c,n,image(n.src),t);
    else if (n.kind === 'morph_chart') window.CineMorphChart.draw(c,n,palette,t);
    else if (n.study_sheet) window.CineStudySheet(c,n.study_sheet,W,H,t);
    else if (n.folio) window.CineReloj(c,n,W,H,t);
    else if (n.comparison) drawComparison(c,n,W,H);
    else if (n.kind === 'model_card') {
      if (palette.studio && !n.bg) paperStock(c,W,H,accent);
      if (n.watermark) drawBrandWatermark(c, n.watermark, W, H, palette.ink);
      // Top-left monospace meta (e.g. "OPENAI · 2025.03.25")
      c.font = font(16, 700, true);
      c.fillStyle = palette.muted;
      c.textAlign = 'left';
      c.textBaseline = 'middle';
      c.fillText(n.meta || n.date || '', 26, 34, W - 150);

      // Top-right badge pill ("闭源" / "Apache 2.0" / "开源")
      if (n.badge) {
        const bCol = n.badge_color || (n.badge.includes('闭源') ? palette.ink : palette.accent);
        c.font = font(15, 800, true);
        const bw = Math.ceil(c.measureText(n.badge).width) + 24;
        c.beginPath();
        c.roundRect(W - bw - 22, 19, bw, 30, 8);
        c.fillStyle = bCol;
        c.fill();
        c.fillStyle = '#FFFFFF';
        c.textAlign = 'center';
        c.fillText(n.badge, W - bw / 2 - 22, 35, bw - 10);
      }

      // Optional embedded thumbnail on right side of card!
      const thumbImg = n.thumb && image(n.thumb);
      const hasThumb = !!thumbImg;
      const textMaxW = hasThumb ? W * 0.58 : W - 52;
      if (hasThumb) {
        const tx = W * 0.64, ty = 58, tw = W * 0.31, th = H - 76;
        c.save();
        c.beginPath();
        c.roundRect(tx, ty, tw, th, 12);
        c.fillStyle = '#F0F1EE';
        c.fill();
        c.clip();
        const ir = thumbImg.width / Math.max(1, thumbImg.height);
        const tr = tw / Math.max(1, th);
        let dw = tw, dh = th, dx = tx, dy = ty;
        if (ir > tr) { dw = th * ir; dx = tx - (dw - tw) * 0.5; }
        else { dh = tw / ir; dy = ty - (dh - th) * 0.15; }
        c.drawImage(thumbImg, dx, dy, dw, dh);
        c.restore();
        c.beginPath();
        c.roundRect(tx, ty, tw, th, 12);
        c.strokeStyle = palette.ink + '33';
        c.lineWidth = 1.6;
        c.stroke();
      }

      // A constant-width bit ruler keeps packing ratios comparable across cards.
      if (n.bit_groups) {
        const cols = n.bit_groups, gap = 10, width = (W-52-(cols-1)*gap)/cols;
        for (let i=0;i<cols;i++) {
          const x = 26+i*(width+gap), y = H*.54;
          c.fillStyle = i%2 ? palette.ink : accent;
          c.beginPath(); c.roundRect(x,y,width,H*.20,7); c.fill();
          c.strokeStyle = '#ffffff66'; c.lineWidth = 1.4;
          for (let j=1;j<16/cols;j++) {
            const a = x+width*j*cols/16;
            c.beginPath(); c.moveTo(a,y+H*.15); c.lineTo(a,y+H*.2); c.stroke();
          }
          c.fillStyle = '#FFFFFF'; c.font = font(20,800,true); c.textAlign = 'center';
          c.fillText(16/cols+' bit', x+width/2, y+H*.088,width-10);
        }
      }
      // Huge bold editorial title (like "GPT-4o", "FLUX.2", "Qwen-Image")
      const titleSize = n.title_size || (W >= 540 ? 64 : 42);
      c.font = font(titleSize, 900);
      c.fillStyle = palette.ink;
      c.textAlign = 'left';
      c.textBaseline = 'middle';
      c.fillText(n.title || '', 26, H * (n.bit_groups ? .34 : .50), textMaxW);

      // Subtitle / spec line
      if (n.subtitle) {
        c.font = font(palette.mobile ? 25 : (W >= 540 ? 22 : 18), 600);
        c.fillStyle = palette.muted;
        c.fillText(n.subtitle, 26, H * (n.bit_groups ? .86 : .78), textMaxW);
      }
      // Accent strip at bottom
      if (n.accent_bar !== false) {
        c.fillStyle = accent;
        c.fillRect(0, H - 6, W, 6);
      }
    } else if (n.kind === 'bracket_node') {
      // Square thumbnail top + crisp model name bottom + yellow LoRA pill + red X elimination stamp!
      const thumbImg = (n.src || n.thumb) && image(n.src || n.thumb);
      const imgH = H - 52;
      c.fillStyle = n.tint || '#EEF0EE';
      c.fillRect(0, 0, W, imgH);
      if (thumbImg) {
        const ir = thumbImg.width / Math.max(1, thumbImg.height);
        const tr = W / Math.max(1, imgH);
        let dw = W, dh = imgH, dx = 0, dy = 0;
        if (ir > tr) { dw = imgH * ir; dx = -(dw - W) * 0.5; }
        else { dh = W / ir; dy = -(dh - imgH) * 0.12; }
        c.save();
        c.beginPath(); c.rect(0, 0, W, imgH); c.clip();
        if (eliminatedU > 0.2) c.filter = `grayscale(${Math.round(eliminatedU * 75)}%)`;
        c.drawImage(thumbImg, dx, dy, dw, dh);
        c.restore();
      } else {
        c.font = font(42, 900);
        c.fillStyle = accent;
        c.textAlign = 'center';
        c.textBaseline = 'middle';
        c.fillText(n.symbol || (n.title || '?').slice(0, 2), W / 2, imgH / 2, W * 0.85);
      }

      // Yellow LoRA / tag badge at bottom-left of image
      if (n.tag) {
        c.font = font(14, 900, true);
        const tw = Math.ceil(c.measureText(n.tag).width) + 14;
        c.fillStyle = n.tag_color || palette.gold;
        c.beginPath();
        c.roundRect(10, imgH - 30, tw, 22, 5);
        c.fill();
        c.strokeStyle = palette.ink;
        c.lineWidth = 1.5;
        c.stroke();
        c.fillStyle = palette.ink;
        c.textAlign = 'center';
        c.textBaseline = 'middle';
        c.fillText(n.tag, 10 + tw / 2, imgH - 18.5);
      }

      // Divider & bottom title
      c.strokeStyle = palette.ink;
      c.lineWidth = 2;
      c.beginPath(); c.moveTo(0, imgH); c.lineTo(W, imgH); c.stroke();
      c.font = font(n.winner ? 22 : 18, 850);
      c.fillStyle = n.winner ? accent : palette.ink;
      c.textAlign = 'center';
      c.textBaseline = 'middle';
      c.fillText(n.title || '', W / 2, imgH + 26, W - 18);

      // Animated Red Circular X Elimination Stamp (replicates 19:48!)
      if (eliminatedU > 0.02) {
        c.save();
        c.translate(W - 28, 28);
        const sc = 1.5 - 0.5 * eliminatedU;
        c.scale(sc, sc);
        c.globalAlpha = eliminatedU;
        c.beginPath();
        c.arc(0, 0, 19, 0, TAU);
        c.fillStyle = palette.warn;
        c.fill();
        c.strokeStyle = '#FFFFFF';
        c.lineWidth = 3;
        c.beginPath();
        c.moveTo(-7, -7); c.lineTo(7, 7);
        c.moveTo(7, -7); c.lineTo(-7, 7);
        c.stroke();
        c.restore();
      }
    } else if (n.kind === 'leaderboard') {
      // Arena Blind-Test Leaderboard Table (replicates 00:21!)
      c.font = font(18, 800, true);
      c.fillStyle = palette.accent;
      c.textAlign = 'left';
      c.textBaseline = 'middle';
      c.fillText(n.tag || 'ARENA LEADERBOARD', 30, 34);
      c.font = font(30, 900);
      c.fillStyle = palette.ink;
      c.fillText(n.title || '盲测榜单', 30, 72, W - 60);

      const rows = n.rows || [];
      const rowH = Math.min(54, (H - 140) / Math.max(1, rows.length));
      const maxVal = Math.max(...rows.map((r) => Number(r.score) || 1), 1);
      const minVal = Math.min(...rows.map((r) => Number(r.score) || 0)) * 0.85;
      rows.forEach((row, idx) => {
        const ry = 112 + idx * rowH;
        const barU = C.applyEase(C.clamp((animProgress - idx * 0.08) / 0.55, 0, 1), '0/100');
        if (idx === 0) {
          c.fillStyle = palette.accent + '14';
          c.beginPath(); c.roundRect(22, ry - rowH * 0.42, W - 44, rowH * 0.84, 10); c.fill();
        }
        c.font = font(20, 800, true);
        c.fillStyle = idx === 0 ? palette.accent : palette.muted;
        c.textAlign = 'left';
        c.fillText(n.illustrative ? '•' : String(row.rank ?? idx + 1).padStart(2, '0'), 34, ry);

        c.font = font(21, 800);
        c.fillStyle = palette.ink;
        c.fillText(row.name || '', 84, ry, W * 0.34);

        const bx = W * 0.46, bwMax = W * 0.36;
        const frac = C.clamp(((Number(row.score) || 0) - minVal) / Math.max(1, maxVal - minVal), 0.15, 1);
        c.fillStyle = '#EAECEB';
        c.beginPath(); c.roundRect(bx, ry - 9, bwMax, 18, 9); c.fill();
        c.fillStyle = row.color || (idx === 0 ? palette.accent : palette.ink);
        c.beginPath(); c.roundRect(bx, ry - 9, Math.max(16, bwMax * frac * barU), 18, 9); c.fill();

        c.font = font(20, 800, true);
        c.fillStyle = idx === 0 ? palette.accent : palette.ink;
        c.textAlign = 'right';
        if (!n.illustrative) c.fillText(String(row.score ?? ''), W - 34, ry);
      });

      if (n.footer || n.source) {
        c.font = font(14, 600, true);
        c.fillStyle = palette.muted;
        c.textAlign = 'left';
        const credit = n.source && !n.illustrative ?
          String(n.source).replace(/^https?:\/\//,'').split('/')[0]+' · '+(n.as_of || '') : '';
        c.fillText([credit,n.footer].filter(Boolean).join('   /   '), 30, H - 24, W - 60);
      }
    } else if (n.kind === 'prompt_showcase') {
      // Blurred mosaic gallery wall + crisp center hero image + ChatGPT floating prompt pill (replicates 00:05!)
      const tileCols = 8, tileRows = 5;
      const tw = W / tileCols, th = H / tileRows;
      const gallery = (n.gallery || []).map((s) => image(s)).filter(Boolean);
      c.save();
      c.filter = 'blur(11px)';
      for (let rIdx = 0; rIdx < tileRows; rIdx++) {
        for (let cIdx = 0; cIdx < tileCols; cIdx++) {
          const gImg = gallery[(rIdx * tileCols + cIdx) % Math.max(1, gallery.length)];
          if (gImg) {
            c.drawImage(gImg, cIdx * tw + 4, rIdx * th + 4, tw - 8, th - 8);
          } else {
            const hues = ['#D8E8E2', '#EEDCD6', '#DDD9EC', '#E9E4D4', '#D7E2EC'];
            c.fillStyle = hues[(rIdx * 3 + cIdx) % hues.length];
            c.fillRect(cIdx * tw + 6, rIdx * th + 6, tw - 12, th - 12);
          }
        }
      }
      c.restore();
      // Soft veil so center hero pops cleanly
      c.fillStyle = 'rgba(247, 247, 245, 0.42)';
      c.fillRect(0, 0, W, H);

      // Center crisp hero square card
      const heroSize = Math.min(W * 0.40, H * 0.56);
      const hx = (W - heroSize) * 0.5, hy = H * 0.11;
      c.save();
      c.shadowColor = 'rgba(18, 22, 28, 0.22)';
      c.shadowBlur = 28;
      c.shadowOffsetY = 12;
      c.beginPath(); c.roundRect(hx, hy, heroSize, heroSize, 22);
      c.fillStyle = '#FFFFFF'; c.fill();
      c.restore();

      const heroImg = n.src && image(n.src);
      c.save();
      c.beginPath(); c.roundRect(hx, hy, heroSize, heroSize, 22); c.clip();
      c.fillStyle = '#F2F3F0';
      c.fillRect(hx, hy, heroSize, heroSize);
      if (heroImg) {
        const ir = heroImg.width / Math.max(1, heroImg.height);
        const dw = ir >= 1 ? heroSize * ir : heroSize;
        const dh = ir >= 1 ? heroSize : heroSize / ir;
        c.drawImage(heroImg, hx - (dw - heroSize) * 0.5, hy - (dh - heroSize) * 0.08, dw, dh);
      }
      c.restore();
      c.beginPath(); c.roundRect(hx, hy, heroSize, heroSize, 22);
      c.strokeStyle = palette.ink; c.lineWidth = 3.2; c.stroke();

      // Floating ChatGPT-style prompt bar (✦ + typed prompt + circular send arrow!)
      const pw = Math.min(W * 0.66, 620), ph = 84;
      const px = (W - pw) * 0.5, py = hy + heroSize + 28;
      c.save();
      c.shadowColor = 'rgba(18, 22, 28, 0.18)';
      c.shadowBlur = 24;
      c.shadowOffsetY = 10;
      c.beginPath(); c.roundRect(px, py, pw, ph, ph / 2);
      c.fillStyle = '#FFFFFF'; c.fill();
      c.restore();
      c.beginPath(); c.roundRect(px, py, pw, ph, ph / 2);
      c.strokeStyle = palette.ink; c.lineWidth = 3; c.stroke();

      // Sparkle icon
      c.fillStyle = palette.ink;
      c.font = font(32, 900);
      c.textAlign = 'center';
      c.textBaseline = 'middle';
      c.fillText('✦', px + 42, py + ph / 2 + 1);

      // Typewriter prompt text
      const fullPrompt = n.prompt || '一句话重塑整个行业';
      const typedLen = Math.max(1, Math.round(fullPrompt.length * C.clamp(animProgress * 1.45, 0, 1)));
      c.font = font(30, 800);
      c.fillStyle = palette.ink;
      c.textAlign = 'left';
      c.fillText(fullPrompt.slice(0, typedLen), px + 76, py + ph / 2 + 1, pw - 165);

      // Circular send arrow button (pulses when prompt finishes typing)
      const clicked = animProgress > 0.72;
      const br = 28;
      c.save();
      c.translate(px + pw - 42, py + ph / 2);
      const bScale = clicked ? 0.92 + 0.08 * Math.sin((animProgress - 0.72) * 20) : 1;
      c.scale(bScale, bScale);
      c.beginPath(); c.arc(0, 0, br, 0, TAU);
      c.fillStyle = clicked ? palette.accent : palette.ink;
      c.fill();
      c.strokeStyle = '#FFFFFF'; c.lineWidth = 3.5; c.lineCap = 'round'; c.lineJoin = 'round';
      c.beginPath();
      c.moveTo(0, 10); c.lineTo(0, -10);
      c.moveTo(-8, -2); c.lineTo(0, -10); c.lineTo(8, -2);
      c.stroke();
      c.restore();
    } else if (n.kind === 'chart_card') {
      // Dynamic 3D-perspective Swiss trend/cost/speed curve card
      const padX = 32, headerH = 92;
      c.fillStyle = accent;
      c.beginPath(); c.roundRect(padX, 24, 108, 28, 14); c.fill();
      c.font = font(palette.mobile ? 19 : 14, 800, true);
      c.fillStyle = '#FFFFFF'; c.textAlign = 'center'; c.textBaseline = 'middle';
      c.fillText(n.tag || 'TREND', padX + 54, 39, 96);

      if (n.highlight_badge) {
        c.font = font(palette.mobile ? 21 : 16, 850, true);
        const bw = Math.min(200, c.measureText(n.highlight_badge).width + 28);
        c.fillStyle = accent + '1C';
        c.beginPath(); c.roundRect(W - padX - bw, 22, bw, 32, 16); c.fill();
        c.strokeStyle = accent; c.lineWidth = 1.6; c.stroke();
        c.fillStyle = accent; c.textAlign = 'center';
        c.fillText(n.highlight_badge, W - padX - bw / 2, 39, bw - 16);
      }

      c.font = font(palette.mobile ? 36 : 30, 880);
      c.fillStyle = palette.ink; c.textAlign = 'left';
      c.fillText(n.title || '趋势曲线', padX, 74, W - padX * 2);

      const series = (n.series && n.series.length) ? n.series : [
        { name: n.series_name || '主曲线', color: accent, values: n.values || [12, 26, 48, 76, 94] }
      ];
      const labels = n.labels || series[0].values.map((_, i) => `T${i + 1}`);
      const allVals = series.flatMap((s) => s.values || []).map(Number).filter(Number.isFinite);
      const minV = n.min != null ? Number(n.min) : Math.min(0, ...allVals);
      const maxV = n.max != null ? Number(n.max) : Math.max(1, ...allVals) * 1.12;
      const spanV = Math.max(1e-6, maxV - minV);

      const gx = padX + 42, gy = headerH + 14, gw = W - gx - padX - 18, gh = H - gy - 46;
      // Horizontal guide grid
      for (let gi = 0; gi <= 3; gi++) {
        const yy = gy + gh * (gi / 3);
        c.strokeStyle = palette.grid; c.lineWidth = 1.2;
        c.beginPath(); c.moveTo(gx, yy); c.lineTo(gx + gw, yy); c.stroke();
        const tickVal = maxV - spanV * (gi / 3);
        const tickTxt = Math.abs(tickVal) >= 100 ? String(Math.round(tickVal)) : tickVal.toFixed(tickVal % 1 ? 1 : 0);
        c.font = font(palette.mobile ? 18 : 13, 700, true); c.fillStyle = palette.muted; c.textAlign = 'right';
        c.fillText(tickTxt + (n.unit || ''), gx - 10, yy + 1);
      }

      // X-axis labels
      const steps = Math.max(2, labels.length);
      c.font = font(palette.mobile ? 19 : 14, 700, true); c.fillStyle = palette.muted; c.textAlign = 'center';
      labels.forEach((lbl, li) => {
        const lx = gx + gw * (li / (steps - 1));
        c.fillText(String(lbl), lx, gy + gh + 22, 80);
      });

      const prog = C.applyEase(C.clamp(animProgress, 0, 1), '33/100');
      series.forEach((s, si) => {
        const vals = (s.values || []).map(Number);
        if (vals.length < 2) return;
        const col = s.color || (si === 0 ? accent : '#3B82F6');
        const pts = vals.map((v, vi) => [
          gx + gw * (vi / Math.max(1, vals.length - 1)),
          gy + gh * (1 - (v - minV) / spanV),
        ]);
        const segFloat = prog * (pts.length - 1);
        const whole = Math.floor(segFloat);
        const frac = segFloat - whole;
        const drawn = pts.slice(0, whole + 1);
        if (whole < pts.length - 1 && frac > 0.001) {
          const a = pts[whole], b = pts[whole + 1];
          drawn.push([a[0] + (b[0] - a[0]) * frac, a[1] + (b[1] - a[1]) * frac]);
        }
        if (drawn.length < 2) return;

        // Soft area fill under primary curve
        if (si === 0) {
          const grad = c.createLinearGradient(0, gy, 0, gy + gh);
          grad.addColorStop(0, col + '36');
          grad.addColorStop(1, col + '04');
          c.beginPath();
          c.moveTo(drawn[0][0], gy + gh);
          drawn.forEach(([px, py]) => c.lineTo(px, py));
          c.lineTo(drawn[drawn.length - 1][0], gy + gh);
          c.closePath();
          c.fillStyle = grad; c.fill();
        }
        c.beginPath();
        drawn.forEach(([px, py], i) => (i === 0 ? c.moveTo(px, py) : c.lineTo(px, py)));
        c.strokeStyle = col; c.lineWidth = si === 0 ? 4.2 : 3; c.lineJoin = 'round'; c.lineCap = 'round'; c.stroke();

        if (n.active?.series === si && n.active.index <= whole) {
          const i=n.active.index, [x,y]=pts[i];
          c.beginPath(); c.arc(x,y,10+5*n.active.u,0,TAU);
          c.fillStyle=col+'45'; c.fill();
          c.font=font(22,850); c.fillStyle=palette.ink; c.textAlign='center';
          c.fillText(String(+vals[i].toFixed(2)),x,y+(y<gy+30?32:-24),60);
        }
        // Highlight endpoint dot
        const tip = drawn[drawn.length - 1];
        c.beginPath(); c.arc(tip[0], tip[1], 7, 0, TAU);
        c.fillStyle = '#FFFFFF'; c.fill();
        c.strokeStyle = col; c.lineWidth = 3.2; c.stroke();
      });

      // Compact top-right legend if multi-series
      if (series.length > 1) {
        let lx = W - padX;
        for (let si = series.length - 1; si >= 0; si--) {
          const s = series[si], col = s.color || accent;
          c.font = font(palette.mobile ? 19 : 14, 750);
          const tw = c.measureText(s.name || '').width;
          lx -= tw;
          c.fillStyle = palette.ink; c.textAlign = 'left';
          c.fillText(s.name || '', lx, 74);
          lx -= 18;
          c.fillStyle = col; c.beginPath(); c.arc(lx + 6, 74, 5, 0, TAU); c.fill();
          lx -= 14;
        }
      }
    } else if (n.kind === 'radar_card') {
      // Dynamic 3D-perspective capability radar / A-vs-B comparison card
      const padX = 28;
      c.fillStyle = accent;
      c.beginPath(); c.roundRect(padX, 22, 108, 28, 14); c.fill();
      c.font = font(palette.mobile ? 19 : 14, 800, true);
      c.fillStyle = '#FFFFFF'; c.textAlign = 'center'; c.textBaseline = 'middle';
      c.fillText(n.tag || 'RADAR', padX + 54, 37, 96);

      c.font = font(palette.mobile ? 32 : 28, 880);
      c.fillStyle = palette.ink; c.textAlign = 'left';
      c.fillText(n.title || '能力维度对比', padX, 70, W - padX * 2);

      const axes = (n.axes && n.axes.length >= 3) ? n.axes : ['推理', '代码', '长文本', '多模态', '性价比'];
      const series = (n.series && n.series.length) ? n.series : [
        { name: 'Model A', color: accent, values: [92, 88, 85, 80, 90] },
        { name: 'Model B', color: '#D94E3B', values: [78, 94, 88, 72, 76] },
      ];
      const maxVal = Number(n.max || 100);
      const cx = W * 0.5, cy = H * 0.58 + 6;
      const rad = Math.min(W * 0.265, H * 0.255);
      const k = axes.length;

      // Concentric web rings
      for (let ring = 1; ring <= 4; ring++) {
        const rr = rad * (ring / 4);
        c.beginPath();
        for (let i = 0; i < k; i++) {
          const ang = -Math.PI / 2 + (TAU * i) / k;
          const x = cx + Math.cos(ang) * rr, y = cy + Math.sin(ang) * rr;
          i === 0 ? c.moveTo(x, y) : c.lineTo(x, y);
        }
        c.closePath();
        c.strokeStyle = ring === 4 ? palette.cardBorder : palette.grid;
        c.lineWidth = ring === 4 ? 1.8 : 1.1; c.stroke();
      }
      // Spokes & axis labels
      for (let i = 0; i < k; i++) {
        const ang = -Math.PI / 2 + (TAU * i) / k;
        c.beginPath(); c.moveTo(cx, cy); c.lineTo(cx + Math.cos(ang) * rad, cy + Math.sin(ang) * rad);
        c.strokeStyle = palette.grid; c.lineWidth = 1.2; c.stroke();
        const selected = n.active?.index === i;
        if (selected) {
          c.strokeStyle = series[n.active.series].color || accent;
          c.lineWidth = 2+3*n.active.u; c.stroke();
        }
        const lx = cx + Math.cos(ang) * (rad + 26), ly = cy + Math.sin(ang) * (rad + 20);
        c.font = font(palette.mobile ? 21 : 16, 800); c.fillStyle = palette.ink;
        c.textAlign = Math.cos(ang) > 0.25 ? 'left' : (Math.cos(ang) < -0.25 ? 'right' : 'center');
        c.textBaseline = 'middle';
        if (selected) {
          const s=series[n.active.series];
          c.fillStyle=s.color || accent;
          c.fillText(axes[i]+' '+Number(s.values[i].toFixed(2)),lx,ly,92);
        } else c.fillText(String(axes[i]), lx, ly, 92);
      }

      const prog = C.applyEase(C.clamp(animProgress, 0, 1), '0/100');
      series.forEach((s, si) => {
        const col = s.color || (si === 0 ? accent : '#3B82F6');
        const vals = s.values || [];
        c.beginPath();
        for (let i = 0; i < k; i++) {
          const ang = -Math.PI / 2 + (TAU * i) / k;
          const frac = C.clamp(Number(vals[i] ?? 50) / maxVal, 0.05, 1) * prog;
          const x = cx + Math.cos(ang) * rad * frac, y = cy + Math.sin(ang) * rad * frac;
          i === 0 ? c.moveTo(x, y) : c.lineTo(x, y);
        }
        c.closePath();
        c.fillStyle = col + '2E'; c.fill();
        c.strokeStyle = col; c.lineWidth = 3.2; c.stroke();
        for (let i = 0; i < k; i++) {
          const ang = -Math.PI / 2 + (TAU * i) / k;
          const frac = C.clamp(Number(vals[i] ?? 50) / maxVal, 0.05, 1) * prog;
          c.beginPath(); c.arc(cx + Math.cos(ang) * rad * frac, cy + Math.sin(ang) * rad * frac, 4.5, 0, TAU);
          c.fillStyle = col; c.fill();
        }
      });

      // Legend at bottom
      const legGap = 150;
      const startX = W * 0.5 - ((series.length - 1) * legGap) * 0.5;
      series.forEach((s, si) => {
        const col = s.color || accent;
        const lx = startX + si * legGap;
        c.fillStyle = col; c.beginPath(); c.roundRect(lx - 46, H - 30, 16, 10, 5); c.fill();
        c.font = font(palette.mobile ? 20 : 15, 800); c.fillStyle = palette.ink; c.textAlign = 'left';
        c.fillText(s.name || '', lx - 24, H - 24, 118);
      });
    } else if (!n.blank) {
      // Standard crisp editorial card
      c.fillStyle = accent;
      c.beginPath(); c.roundRect(24, 24, 118, 32, 16); c.fill();
      c.font = font(palette.mobile ? 21 : 16, 800, true);
      c.fillStyle = '#FFFFFF'; c.textAlign = 'center'; c.textBaseline = 'middle';
      c.fillText(n.tag || 'NOTE', 83, 41, 102);

      c.font = font(palette.mobile ? 38 : 34, 850);
      c.fillStyle = palette.ink; c.textAlign = 'left';
      c.fillText(n.title || '', 26, 94, W - 52);

      (n.items || []).forEach((item, idx) => {
        const iy = 148 + idx * 42;
        const selected = n.active?.index === idx;
        if (selected) {
          c.fillStyle = accent+'22';
          c.beginPath(); c.roundRect(21,iy-19,(W-42)*n.active.u,38,8); c.fill();
        }
        c.fillStyle = accent;
        c.beginPath(); c.arc(34, iy, 5.5, 0, TAU); c.fill();
        c.font = font(palette.mobile ? 27 : 23, 600);
        c.fillStyle = palette.muted;
        if (selected) c.fillStyle = palette.ink;
        c.fillText(item, 54, iy, W - 78);
      });
    }

    if (layers.length) drawCardGraphics(c, layers, t);
    if (n.ink_marks?.length) window.CineInkMarks.draw(c,n,t);
    c.restore();
    const result = { canvas, pad };
    if (cacheKey) rememberCard(cacheKey, result);
    return result;
  }

  // A unit penumbra in desk coordinates. Reproject its axes for every
  // subframe so that contact and cast shadows foreshorten with the object.
  let penumbra;
  function foot(ctx, proj, x, y, w, d, height, opacity = 1) {
    if (!penumbra) {
      penumbra = document.createElement('canvas');
      penumbra.width = penumbra.height = 192;
      const c = penumbra.getContext('2d');
      c.filter = 'blur(11px)';
      c.fillStyle = '#111A25';
      c.beginPath(); c.roundRect(32,32,128,128,12); c.fill();
    }
    const contact = (cx,cy,sx,sy,alpha) => {
      const p = proj(cx,cy), a = proj(cx+1,cy), b = proj(cx,cy+1);
      ctx.save();
      ctx.globalAlpha *= alpha*opacity;
      ctx.transform(a[0]-p[0],a[1]-p[1],b[0]-p[0],b[1]-p[1],p[0],p[1]);
      ctx.drawImage(penumbra,-.75*sx,-.75*sy,1.5*sx,1.5*sy);
      ctx.restore();
    };
    contact(x+height*.16,y+height*.12,w+height*.37,d+height*.32,.14);
    contact(x+2,y+3,w+14,d+11,.31);
  }

  function polygon(ctx, points, fill, edge, width = 1) {
    ctx.beginPath();
    for (const [i, p] of points.entries()) {
      if (i === 0) ctx.moveTo(p[0],p[1]);
      else ctx.lineTo(p[0],p[1]);
    }
    ctx.closePath();
    ctx.fillStyle = fill;
    ctx.fill();
    if (edge) { ctx.strokeStyle = edge; ctx.lineWidth = width; ctx.stroke(); }
  }

  // Face-local coordinates keep the trims, heatsink vents and fasteners
  // attached to the casing while the camera circles the circuit board.
  function casing(ctx,proj,x,y,z,w,d,h,color) {
    const front = (u,v) => proj(x+w*u, y+d+1, z+h*v);
    const top = (u,v) => proj(x+w*u, y+d*v, z+h+1);
    const metal = ctx.createLinearGradient(...front(0,1).slice(0,2),...front(1,0).slice(0,2));
    metal.addColorStop(0,'#687781');
    metal.addColorStop(.3,'#28323D');
    metal.addColorStop(.66,'#111A25');
    metal.addColorStop(1,'#435363');
    polygon(ctx,[[.012,.15],[.06,.03],[.94,.03],[.988,.15],[.988,.85],[.94,.97],[.06,.97],[.012,.85]]
      .map(p=>front(...p)),metal,'#9AA4AC');
    for (let i=0;i<32;i++) {
      const u = .046+i*.028;
      polygon(ctx,[top(u,.15),top(u+.014,.15),top(u+.037,.86),top(u+.023,.86)],'#0C141A','#536270',.65);
    }
    for (const u of [.046,.954]) for (const v of [.17,.83]) {
      const [px,py,,s] = front(u,v);
      ctx.beginPath();ctx.arc(px,py,3.3*s,0,TAU);
      ctx.fillStyle = '#B4C3C8';ctx.fill();
      ctx.strokeStyle = '#121B21';ctx.lineWidth = 1.1*s;ctx.stroke();
      ctx.beginPath();ctx.moveTo(px-s*1.7,py+s);ctx.lineTo(px+s*1.7,py-s);ctx.stroke();
    }
    for (const u of [.08,.72])
      polygon(ctx,[front(u,.925),front(u+.19,.925),front(u+.20,.965),front(u+.01,.965)],color);
    polygon(ctx,[front(.506,.24),front(.524,.26),front(.494,.76),front(.476,.74)],'#CCE6DA');
  }

  function drawModule(ctx,proj,n,u,palette) {
    const x = n.wx-n.w/2, y = n.wy-12, h = n.h, w = n.w, z = (1-u)*70;
    const metal = {top:'#566473',front:'#1B2833',right:'#152633',left:'#293A47',back:'#111C24',edge:'#8796A3'};
    ctx.save();ctx.globalAlpha *= u;
    foot(ctx,proj,n.wx,n.wy,w,24,h);
    drawBox3D(ctx,proj,x,y,z,w,24,h,{...metal,front:n.color || palette.accent});
    const pt = (a,b) => proj(x+w*a,y+25,z+h*b);
    for (let i=0;i<36;i++) {
      if (i===16) continue;
      const k = .035+i*.026;
      polygon(ctx,[pt(k,.02),pt(k+.018,.02),pt(k+.018,.12),pt(k,.12)],'#E1B85D');
      ctx.beginPath(); ctx.moveTo(...pt(k,.14).slice(0,2)); ctx.lineTo(...pt(k+.02,.29).slice(0,2));
      ctx.lineTo(...pt(k+.02,.38).slice(0,2));ctx.lineWidth=1.6;ctx.strokeStyle='#A6C5A7';ctx.stroke();
    }
    for (let i=0;i<8;i++) {
      const sx = x+(.035+i*.12)*w;
      drawBox3D(ctx,proj,sx,y+25,z+h*.28,w*.093,10,h*.53,metal);
      const p = proj(sx+9,y+36,z+h*.74);
      ctx.beginPath();ctx.arc(p[0],p[1],2.2*p[3],0,TAU);ctx.fillStyle='#9CA7AB';ctx.fill();
    }
    drawBox3D(ctx,proj,x,y,z+h*.9,w,27,h*.1,metal);
    ctx.restore();
  }

  // The defocus pass covers only the projected prop. A shared half-resolution
  // buffer keeps foreground occlusion inexpensive without blurring the captions.
  let nearLayer;
  function nearProp(ctx,proj,n,draw) {
    const pts = [];
    for (const a of [-.5,.5]) for (const b of [-16,24]) for (const z of [0,n.h+70])
      pts.push(proj(n.wx+n.w*a,n.wy+b,z));
    const xs = pts.map(p=>p[0]), ys = pts.map(p=>p[1]);
    const x = Math.max(0,Math.floor(Math.min(...xs)-64)), y = Math.max(0,Math.floor(Math.min(...ys)-64));
    const w = Math.min(logicalWidth(ctx),Math.ceil(Math.max(...xs)+128))-x;
    const h = Math.min(logicalHeight(ctx),Math.ceil(Math.max(...ys)+128))-y;
    if (w<=0 || h<=0) return;
    const blur = C.clamp((proj(n.wx,n.wy,n.h*.5)[2]-200)/52,0,15);
    if (blur < .5) { draw(ctx); return; }
    nearLayer ||= document.createElement('canvas');
    if (nearLayer.width!==logicalWidth(ctx)/2 || nearLayer.height!==logicalHeight(ctx)/2) {
      nearLayer.width=logicalWidth(ctx)/2;nearLayer.height=logicalHeight(ctx)/2;
    }
    const g=nearLayer.getContext('2d');
    g.setTransform(.5,0,0,.5,0,0);
    g.clearRect(0,0,logicalWidth(ctx),logicalHeight(ctx));
    draw(g);
    ctx.save();
    ctx.filter='blur('+blur+'px)';
    ctx.drawImage(nearLayer,x/2,y/2,w/2,h/2,x,y,w,h);
    ctx.restore();
  }

  function paperStock(c,w,h,accent) {
    const wash = c.createLinearGradient(0,0,w*.7,h);
    wash.addColorStop(0,'#F1F2EE');
    wash.addColorStop(.39,'#FFFFFC');
    wash.addColorStop(.67,'#F9F9F4');
    wash.addColorStop(1,'#EAEDE8');
    c.fillStyle=wash;
    c.fillRect(0,0,w,h);
    // Seeded fine paper grain, baked once per cached card.
    let seed=37;
    const rand=()=>((seed=Math.imul(seed,1664525)+1013904223>>>0)/4294967296);
    c.fillStyle='rgba(38,44,46,.085)';
    for (let i=0;i<w*h*.09;i++) c.fillRect(rand()*w,rand()*h,.8,.68);
    c.save();
    c.strokeStyle='#243A4930';c.lineWidth=1;
    c.setLineDash([3,4]);c.beginPath();c.moveTo(25,60);c.lineTo(w-25,60);c.stroke();
    c.restore();
    c.fillStyle=accent;
    c.fillRect(0,21,7,26);
    for (let i=0;i<4;i++) {
      c.fillStyle=i===0?accent:'#23344126';
      c.fillRect(w-28-i*8,h-22,4,8);
    }
  }

  // Draw a TRUE 3D pinhole-projected extruded box (used for Voxel Cube Stacks & 3D GPU Hardware!)
  function drawBox3D(ctx, proj, x0, y0, z0, sx, sy, sz, cols) {
    // 8 vertices of box [x0..x0+sx, y0..y0+sy, z0..z0+sz]
    const v = [
      proj(x0, y0, z0), proj(x0 + sx, y0, z0), proj(x0 + sx, y0 + sy, z0), proj(x0, y0 + sy, z0),
      proj(x0, y0, z0 + sz), proj(x0 + sx, y0, z0 + sz), proj(x0 + sx, y0 + sy, z0 + sz), proj(x0, y0 + sy, z0 + sz),
    ];
    // Faces with outward visibility determined by signed 2D screen-space area (backface culling!)
    const faces = [
      { idx: [4, 5, 6, 7], fill: cols.top },    // Top (+Z)
      { idx: [3, 2, 6, 7], fill: cols.front },  // Front (+Y)
      { idx: [1, 2, 6, 5], fill: cols.right },  // Right (+X)
      { idx: [0, 3, 7, 4], fill: cols.left },   // Left (-X)
      { idx: [0, 1, 5, 4], fill: cols.back },   // Back (-Y)
    ];
    // Sort visible faces back-to-front by average depth
    const drawList = [];
    for (const f of faces) {
      const pts = f.idx.map((i) => v[i]);
      const avgDepth = pts.reduce((a, p) => a + p[2], 0) / 4;
      drawList.push({ pts, fill: f.fill, avgDepth });
    }
    drawList.sort((a, b) => a.avgDepth - b.avgDepth);

    for (const f of drawList) {
      ctx.beginPath();
      ctx.moveTo(f.pts[0][0], f.pts[0][1]);
      for (let i = 1; i < 4; i++) ctx.lineTo(f.pts[i][0], f.pts[i][1]);
      ctx.closePath();
      if (cols.brushed) {
        const g = ctx.createLinearGradient(...f.pts[0].slice(0,2),...f.pts[2].slice(0,2));
        g.addColorStop(0, '#FFFFFF32');g.addColorStop(.48,'#FFFFFF08');g.addColorStop(1,'#00071242');
        ctx.fillStyle=f.fill;ctx.fill();ctx.fillStyle=g;
      } else ctx.fillStyle = f.fill;
      ctx.fill();
      ctx.strokeStyle = cols.edge || 'rgba(255,255,255,0.16)';
      ctx.lineWidth = cols.edgeWidth ?? 1.2;
      ctx.stroke();
    }
    return v;
  }

  // Draw TRUE 3D Voxel Cube Stack (replicates 11:23 "60亿 / 200亿 / 320亿 / 800亿"!)
  function drawVoxelStack(ctx, proj, n, enterU, palette, state) {
    const gx = Math.max(1, Number(n.cols) || 2);
    const gy = Math.max(1, Number(n.rows) || 2);
    const gz = Math.max(1, Number(n.layers) || 2);
    const cell = Math.min(n.w / gx, n.h / gy) * 0.86;
    const gap = cell * 0.08;
    const pitch = cell * state.scale, split = cell * .6 * state.spread;
    const totW = gx * cell, totD = gy * cell;
    const ox = n.wx - totW * 0.5, oy = n.wy - totD * 0.5;
    const baseCols = {
      top: n.voxel_top || '#2B303A',
      front: n.voxel_front || '#181B22',
      right: n.voxel_right || '#21252E',
      left: n.voxel_left || '#12151B',
      back: '#101218',
      edge: 'rgba(255,255,255,0.20)',
      edgeWidth: 1.1,
    };

    if (palette.studio) {
      baseCols.brushed = true;
      for (let j=0;j<gy;j++) for (let i=0;i<gx;i++) {
        foot(ctx,proj,n.wx+(i-(gx-1)/2)*(cell+split),n.wy+(j-(gy-1)/2)*(cell+split),
          cell-gap,cell-gap,gz*pitch,enterU*.84);
      }
    } else {
      // Grounded soft shadow polygon on desk plane z=0
      const sPts = [
        proj(ox - 10, oy - 6, 0),
        proj(ox + totW + 16, oy - 6, 0),
        proj(ox + totW + 16, oy + totD + 16, 0),
        proj(ox - 10, oy + totD + 16, 0),
      ];
      ctx.save();
      ctx.fillStyle = 'rgba(18, 22, 28, 0.16)';
      ctx.beginPath();
      ctx.moveTo(sPts[0][0], sPts[0][1]);
      for (let i = 1; i < 4; i++) ctx.lineTo(sPts[i][0], sPts[i][1]);
      ctx.closePath();
      ctx.fill();
      ctx.restore();

    }
    // Build all cubes and painter-sort back-to-front by projected center depth!
    const cubes = [];
    for (let k = 0; k < gz; k++) {
      const layerU = C.clamp((enterU * gz - k * 0.55) / 0.85, 0, 1);
      if (layerU <= 0.01) continue;
      for (let j = 0; j < gy; j++) {
        for (let i = 0; i < gx; i++) {
          const cx = ox + i * cell + gap * 0.5 + (i-(gx-1)/2)*split;
          const cy = oy + j * cell + gap * 0.5 + (j-(gy-1)/2)*split;
          const cz = k * (pitch+split) + (1 - layerU) * 140;
          const mid = proj(cx + cell * 0.5, cy + cell * 0.5, cz + pitch * 0.5);
          cubes.push({ cx, cy, cz, sz: pitch * .92 * layerU, depth: mid[2] });
        }
      }
    }
    cubes.sort((a, b) => a.depth - b.depth);
    for (const cb of cubes) {
      drawBox3D(ctx, proj, cb.cx, cb.cy, cb.cz, cell - gap, cell - gap, cb.sz, baseCols);
    }

    // Crisp parameter count pill floating cleanly on top face (e.g. "800亿")
    if (n.label && enterU > 0.25) {
      const topCenter = proj(n.wx, n.wy, gz * pitch + (gz-1)*split + 40);
      const sc = topCenter[3];
      ctx.save();
      ctx.globalAlpha *= enterU;
      ctx.translate(topCenter[0], topCenter[1]);
      const fs = Math.max(15, Math.min(34, 24 * sc));
      ctx.font = font(fs, 900, true);
      const tw = Math.ceil(ctx.measureText(n.label).width) + 22;
      const th = fs + 14;
      ctx.beginPath();
      ctx.roundRect(-tw / 2, -th / 2, tw, th, 8);
      ctx.fillStyle = n.color || palette.ink;
      ctx.fill();
      ctx.strokeStyle = '#FFFFFF';
      ctx.lineWidth = 2;
      ctx.stroke();
      ctx.fillStyle = '#FFFFFF';
      ctx.textAlign = 'center';
      ctx.textBaseline = 'middle';
      ctx.fillText(n.label, 0, 1);
      ctx.restore();
    }
  }

  // Draw TRUE 3D Extruded Dual-Fan GPU Hardware Prop standing on the tilted desk (replicates 11:23 "16G"!)
  function drawGpuProp(ctx, proj, n, enterU, t, palette, spread) {
    const gw = n.w, gd = 52, gh = n.h * 0.72;
    const ox = n.wx - gw * 0.5, oy = n.wy - gd * 0.5, oz = (1 - enterU) * 100;
    const cols = {
      top: '#2C323C',
      front: '#171A21',
      right: '#222630',
      left: '#12141A',
      back: '#101217',
      edge: 'rgba(255,255,255,0.24)',
      edgeWidth: 1.5,
    };

    const offset = spread * gw * .42;
    if (palette.studio) {
      cols.brushed = true;
      foot(ctx,proj,n.wx,n.wy+offset,gw,gd,gh,enterU);
      if (spread > 0) {
        foot(ctx,proj,n.wx,n.wy,gw*.94,gd-14,gh,spread);
        foot(ctx,proj,n.wx,oy-offset,gw,9,gh,spread);
      }
    } else {
      // Ground shadow
      const sh = [
        proj(ox - 12, oy - 12, 0), proj(ox + gw + 18, oy - 12, 0),
        proj(ox + gw + 18, oy + gd + 22, 0), proj(ox - 12, oy + gd + 22, 0),
      ];
      ctx.save();
      ctx.fillStyle = 'rgba(18, 22, 28, 0.18)';
      ctx.beginPath();
      ctx.moveTo(sh[0][0], sh[0][1]);
      for (let i = 1; i < 4; i++) ctx.lineTo(sh[i][0], sh[i][1]);
      ctx.closePath(); ctx.fill();
      ctx.restore();

    }
    ctx.save();
    ctx.globalAlpha *= enterU;
    // Three component planes share the same perspective and front-face hub.
    if (spread > 0) {
      const pcb = {...cols, front:'#146952', top:'#45A787', right:'#164D42'};
      const metal = {...cols, front:'#A8B3BA', top:'#E6EBED', right:'#74828B'};
      const rear = oy-offset;
      drawBox3D(ctx,proj,ox,rear,oz,gw,7,gh,pcb);
      drawBox3D(ctx,proj,ox+gw*.16,rear,oz-8,gw*.65,5,9,{...pcb,front:'#CA9B40'});
      if (palette.studio) {
        // Copper traces, vias and a slotted PCIe contact strip on the rear board.
        const pcbPoint = (x,z) => proj(ox+gw*x,rear+7.1,oz+gh*z);
        for (let k=0;k<16;k++) {
          const a = .066+.058*k;
          const b = .32 + .024*k;
          const p = pcbPoint(a,.91);
          ctx.beginPath();ctx.moveTo(p[0],p[1]);
          for (const pt of [pcbPoint(a,.57),pcbPoint(b,.31),pcbPoint(b,.1)])
            ctx.lineTo(pt[0],pt[1]);
          ctx.lineWidth = 1.4;ctx.strokeStyle = '#84C6A7';ctx.stroke();
          ctx.beginPath();ctx.arc(p[0],p[1],2*p[3],0,TAU);
          ctx.fillStyle = '#E0B567';ctx.fill();
        }
        for (let k=0;k<40;k++) {
          const a = .16+.016*k;
          polygon(ctx,[pcbPoint(a,-.044),pcbPoint(a+.004,-.044),pcbPoint(a+.004,0),pcbPoint(a,0)],'#835324');
        }
      }
      for (let k=0;k<8;k++)
        drawBox3D(ctx,proj,ox+gw*(.045+.12*k),rear+7,oz+gh*.65,gw*.075,7,gh*.21,cols);
      drawBox3D(ctx,proj,ox+gw*.40,rear+7,oz+gh*.18,gw*.20,10,gh*.37,metal);
      const fins = Array.from({length:22},(_,k)=>ox+gw*(.025+.044*k));
      if (palette.studio) fins.sort((a,b)=>proj(a,oy)[2]-proj(b,oy)[2]);
      for (const x of fins)
        drawBox3D(ctx,proj,x,oy+7,oz+5,gw*.027,gd-14,gh-10,metal);
      if (palette.studio) {
        // Raised copper rails run across the radiator, never across the shroud.
        const copper = {...metal,top:'#FFD2A0',front:'#BD6941',left:'#9B502D',right:'#AF5833'};
        for (const z of [.23,.75]) drawBox3D(ctx,proj,ox+.05*gw,oy+gd-7,oz+gh*z,.90*gw,6,7,copper);
      }
    }
    const faceY = oy+offset;
    drawBox3D(ctx, proj, ox, faceY, oz, gw, gd, gh, cols);

    if (palette.studio) casing(ctx,proj,ox,faceY,oz,gw,gd,gh,'#84DCB5');

    // Dual spinning fans projected onto the front face (+Y = oy + gd)
    const fanR = Math.min(gw * 0.19, gh * 0.36);
    for (const fxFrac of [0.29, 0.71]) {
      const fx = ox + gw * fxFrac, fy = faceY + gd + 1, fz = oz + gh * 0.50;
      // Draw fan ring as projected 24-gon on front face
      ctx.beginPath();
      for (let i = 0; i <= 24; i++) {
        const ang = (i / 24) * TAU;
        const pt = proj(fx + Math.cos(ang) * fanR, fy, fz + Math.sin(ang) * fanR);
        if (i === 0) ctx.moveTo(pt[0], pt[1]); else ctx.lineTo(pt[0], pt[1]);
      }
      ctx.fillStyle = '#0D0F14';
      ctx.fill();
      ctx.strokeStyle = 'rgba(255,255,255,0.35)';
      ctx.lineWidth = 2;
      ctx.stroke();

      // 7 spinning blades
      for (let b = 0; b < 7; b++) {
        const ang = (b / 7) * TAU + t * 5.2;
        const blade = (angle, r) => proj(fx+Math.cos(ang+angle)*fanR*r,fy,fz+Math.sin(ang+angle)*fanR*r);
        const root = blade(0,.10), tip = blade(.73,.91), back = blade(.18,.87);
        const c1 = blade(-.05,.62), c2 = blade(.58,.98), c3 = blade(-.23,.56);
        ctx.beginPath();
        ctx.moveTo(root[0],root[1]);
        ctx.quadraticCurveTo(c1[0],c1[1],tip[0],tip[1]);
        ctx.quadraticCurveTo(c2[0],c2[1],back[0],back[1]);
        ctx.quadraticCurveTo(c3[0],c3[1],root[0],root[1]);
        ctx.fillStyle = palette.studio ? '#506272' : '#495461';
        ctx.fill();
        ctx.strokeStyle = '#818E99'; ctx.lineWidth = 1.1;
        ctx.stroke();
      }
      const hub = proj(fx, fy, fz);
      ctx.beginPath();
      ctx.arc(hub[0], hub[1], Math.max(4, fanR * 0.16 * hub[3]), 0, TAU);
      if (palette.studio) {ctx.strokeStyle='#C1D2D3';ctx.lineWidth=2.5;ctx.stroke();}
      ctx.fillStyle = palette.accent;
      ctx.fill();
    }

    // Glowing emerald VRAM badge on top ("16G" / "24G")
    if (n.label) {
      const top = proj(n.wx, n.wy-offset, oz + gh + 42);
      const fs = Math.max(16, Math.min(34, 26 * top[3]));
      ctx.save();
      ctx.translate(top[0], top[1]);
      ctx.font = font(fs, 900, true);
      const tw = Math.ceil(ctx.measureText(n.label).width) + 24;
      const th = fs + 14;
      ctx.beginPath(); ctx.roundRect(-tw / 2, -th / 2, tw, th, 8);
      ctx.fillStyle = n.color || palette.accent;
      ctx.fill();
      ctx.fillStyle = '#FFFFFF';
      ctx.textAlign = 'center'; ctx.textBaseline = 'middle';
      ctx.fillText(n.label, 0, 1);
      ctx.restore();
    }
    ctx.restore();
  }

  // Upright 2.5D AI-Girl Acrylic Standee grounded on the 3D tilted plane!
  function drawStandee(ctx, proj, n, enterU, t, image, palette, gesture, atlas, perf) {
    const ps = perf || standeeState(atlas, n, t);
    const alpha = enterU * (ps.enabled ? ps.alpha : 1);
    if (alpha <= 0.01) return;
    const img = image(ps.src || n.src) || image(n.src);
    if (!img) return;
    const base = proj(n.wx, n.wy, 0);
    const sc = base[3] * (0.86 + 0.14 * enterU);
    const accent = n.color || palette.accent;
    ctx.save();
    if (palette.studio) foot(ctx,proj,n.wx,n.wy,n.w*.83,38,n.h*.38,alpha);
    ctx.translate(base[0], base[1] + (1 - enterU) * 45 * base[3]);
    ctx.scale(sc, sc);
    ctx.globalAlpha *= alpha;

    const w = n.w, h = n.h;
    // Soft floor shadow
    ctx.fillStyle = palette.studio ? '#14212B18' : 'rgba(22, 26, 32, 0.16)';
    ctx.beginPath(); ctx.ellipse(ps.dx * 0.35, 8, w * 0.48 * ps.scale, 17, 0, 0, TAU); ctx.fill();

    // Subtle speaker pedestal highlight ring (no jarring color wash)
    if (ps.enabled && ps.role === 'speaker') {
      ctx.save();
      ctx.strokeStyle = accent + '88';
      ctx.lineWidth = 4;
      ctx.beginPath(); ctx.roundRect(-w * 0.45, -58, w * 0.90, 58, 18); ctx.stroke();
      ctx.restore();
    }

    // Acrylic pedestal base
    ctx.beginPath(); ctx.roundRect(-w * 0.42, -46, w * 0.84, 52, 16);
    ctx.fillStyle = '#CFD2CE'; ctx.fill(); ctx.strokeStyle = palette.ink; ctx.lineWidth = 2; ctx.stroke();
    ctx.beginPath(); ctx.roundRect(-w * 0.42, -54, w * 0.84, 48, 15);
    ctx.fillStyle = '#FFFFFF'; ctx.fill(); ctx.strokeStyle = palette.ink; ctx.lineWidth = 2.2; ctx.stroke();

    // Portrait standing vertically:
    // - V15 performance mode (`ps.enabled`): strictly rock-solid at rest (zero sine wobble!),
    //   pedestal-anchored uniform transform only; original eyes/mouth/arms 100% untouched!
    // - Legacy presets (`!ps.enabled`): preserve original gentle sine float.
    const drawH = ps.enabled ? (h - 42) : (h - 42 + Math.sin(t * 2.4 + n.wx * 0.01) * 3);
    const drawW = drawH * (img.width / Math.max(1, img.height));
    ctx.save();
    ctx.shadowColor = 'rgba(20, 22, 26, 0.18)';
    ctx.shadowBlur = 14;
    ctx.shadowOffsetX = 6;
    ctx.shadowOffsetY = 6;
    if (ps.enabled) {
      if (ps.dim > 0.005) ctx.globalAlpha *= (1 - ps.dim);
      // Anchor at pedestal top (0, -42): translate, rotate, uniform scale — zero rubber stretch!
      ctx.translate(ps.dx, -42 + ps.dy);
      ctx.rotate(ps.rot);
      ctx.scale(ps.scale, ps.scale);
      ctx.drawImage(img, -drawW / 2, -drawH, drawW, drawH);
    } else if (n.rigged && window.CinePortrait) {
      const length = gesture ? gesture.end-gesture.start : 1;
      const phase = gesture ? (t-gesture.start)/length : 0;
      const actor = {cast:[n],speaker:gesture ? 0 : -1,emotion:gesture?.emotion || 'talk',
                     gesture:gesture?.gesture || 'nod'};
      const pose = CinePortrait.state(actor,0,t,phase,length);
      if (gesture && atlas.levels) {
        const j = (t-atlas.scene_start)*30, i = Math.floor(j);
        pose.open = C.lerp(atlas.levels[i] || 0, atlas.levels[i+1] || 0, j-i)/100;
      }
      ctx.translate(-drawW/2,-drawH-42);
      ctx.scale(drawW/512,drawH/768);
      ctx.shadowColor = 'transparent';
      CinePortrait.draw(ctx,img,n,pose);
    } else ctx.drawImage(img, -drawW / 2, -drawH - 42, drawW, drawH);
    ctx.restore();

    // Pedestal dot & title
    ctx.fillStyle = accent;
    ctx.beginPath(); ctx.roundRect(-w * 0.34, -41, 11, 24, 5); ctx.fill();
    ctx.font = font(24, 850, true);
    ctx.fillStyle = palette.ink;
    ctx.textAlign = 'center'; ctx.textBaseline = 'middle';
    ctx.fillText(n.title || '', 8, -28, w * 0.62);
    ctx.restore();
  }

  function _boxOverlapArea(a, b) {
    const ox = Math.max(0, Math.min(a.r, b.r) - Math.max(a.l, b.l));
    const oy = Math.max(0, Math.min(a.b, b.b) - Math.max(a.t, b.t));
    return ox * oy;
  }

  // Spatially projected speech bubble & reaction symbols attached to standee position.
  // Leaves cleanly when standee exits or moves off-screen; avoids face, captions, cards & scores.
  function drawStandeeCallout(ctx, proj, n, ps, W, H, palette, avoidBoxes, reviewObjects) {
    if (!ps || !ps.enabled || ps.alpha <= 0.04) return;
    const hasMarker = ps.marker && ps.marker !== 'none' && ps.markerP > 0.02;
    const hasBubble = Boolean(ps.bubble && ps.bubbleP > 0.02);
    if (!hasMarker && !hasBubble) return;

    const base = proj(n.wx, n.wy, 0);
    const sc = base[3];
    const standeeW = n.w * sc;
    const standeeH = n.h * sc;
    // When standee exits viewport, reaction symbols & bubbles leave with it.
    if (base[0] < -standeeW * 0.30 || base[0] > W + standeeW * 0.30 || base[1] < 20 || base[1] > H + standeeH * 0.45) {
      return;
    }

    const vertical = H > W;
    const minTop = vertical ? H * 0.11 : 86;
    const maxBottom = vertical ? H * 0.74 : H - 134;
    const headTop = base[1] - standeeH + ps.dy * sc;
    const headX = base[0] + ps.dx * sc;
    const accent = n.color || palette.accent;

    // Face protection box (upper 42% of standee height, central 54% width)
    const faceBox = {
      l: headX - standeeW * 0.27,
      r: headX + standeeW * 0.27,
      t: headTop + standeeH * 0.03,
      b: headTop + standeeH * 0.44,
    };
    const obstacles = [faceBox, ...(avoidBoxes || [])];
    const prefSide = ps.side === 'left' ? -1 : ps.side === 'right' ? 1 : (n.wx < 0 ? -1 : 1);

    const placeBox = (bw, bh, anchorY) => {
      const candidates = [
        { side: prefSide, x: headX + prefSide * (standeeW * 0.38 + bw * 0.50), y: anchorY },
        { side: 0, x: headX, y: headTop - bh * 0.56 - 10 },
        { side: -prefSide, x: headX - prefSide * (standeeW * 0.38 + bw * 0.50), y: anchorY },
        { side: prefSide, x: headX + prefSide * (standeeW * 0.32 + bw * 0.50), y: headTop - bh * 0.42 },
      ];
      let best = null;
      for (let ci = 0; ci < candidates.length; ci++) {
        const cand = candidates[ci];
        const cx = C.clamp(cand.x, 20 + bw / 2, W - 20 - bw / 2);
        const cy = C.clamp(cand.y, minTop + bh / 2, maxBottom - bh / 2);
        const rect = { l: cx - bw / 2, r: cx + bw / 2, t: cy - bh / 2, b: cy + bh / 2 };
        let penalty = ci * 8;
        for (const ob of obstacles) penalty += _boxOverlapArea(rect, ob);
        if (!best || penalty < best.penalty) best = { cx, cy, rect, side: cand.side, penalty };
      }
      return best;
    };

    // 1. Reaction marker (question / sweat / shock / spark)
    if (hasMarker) {
      const mSize = C.clamp(Math.round(52 * Math.min(1.18, Math.max(0.75, sc * 1.15))), 42, 64);
      const placed = placeBox(mSize, mSize, headTop + standeeH * 0.14);
      const pop = 0.72 + 0.28 * ps.markerP;
      ctx.save();
      ctx.globalAlpha *= ps.alpha * ps.markerP;
      ctx.translate(placed.cx, placed.cy);
      ctx.scale(pop, pop);
      if (ps.marker === 'question') {
        ctx.fillStyle = '#FFFFFF';
        ctx.strokeStyle = accent;
        ctx.lineWidth = 3.5;
        ctx.shadowColor = 'rgba(20, 24, 30, 0.16)';
        ctx.shadowBlur = 10;
        ctx.shadowOffsetY = 3;
        ctx.beginPath(); ctx.arc(0, 0, mSize * 0.46, 0, TAU); ctx.fill(); ctx.stroke();
        ctx.shadowColor = 'transparent';
        ctx.fillStyle = accent;
        ctx.font = font(Math.round(mSize * 0.62), 900);
        ctx.textAlign = 'center'; ctx.textBaseline = 'middle';
        ctx.fillText('?', 0, 2);
      } else if (ps.marker === 'sweat') {
        ctx.fillStyle = '#E0F2FE';
        ctx.strokeStyle = '#0284C7';
        ctx.lineWidth = 3;
        const r = mSize * 0.34;
        ctx.beginPath();
        ctx.moveTo(0, -r * 1.35);
        ctx.bezierCurveTo(r * 1.05, -r * 0.1, r * 1.05, r * 1.1, 0, r * 1.1);
        ctx.bezierCurveTo(-r * 1.05, r * 1.1, -r * 1.05, -r * 0.1, 0, -r * 1.35);
        ctx.closePath();
        ctx.fill(); ctx.stroke();
        ctx.fillStyle = '#FFFFFF';
        ctx.beginPath(); ctx.ellipse(-r * 0.28, r * 0.18, r * 0.16, r * 0.32, -0.3, 0, TAU); ctx.fill();
      } else if (ps.marker === 'shock') {
        ctx.strokeStyle = accent;
        ctx.lineWidth = 4;
        ctx.lineCap = 'round';
        const angles = [-2.25, -1.57, -0.88];
        for (const a of angles) {
          ctx.beginPath();
          ctx.moveTo(Math.cos(a) * mSize * 0.18, Math.sin(a) * mSize * 0.18 + 6);
          ctx.lineTo(Math.cos(a) * mSize * 0.52, Math.sin(a) * mSize * 0.52 + 6);
          ctx.stroke();
        }
      } else if (ps.marker === 'spark') {
        ctx.fillStyle = '#FEF3C7';
        ctx.strokeStyle = '#D97706';
        ctx.lineWidth = 2.8;
        const outer = mSize * 0.44, inner = mSize * 0.16;
        ctx.beginPath();
        for (let i = 0; i < 8; i++) {
          const r = i % 2 === 0 ? outer : inner;
          const a = (i * Math.PI) / 4;
          const px = Math.cos(a) * r, py = Math.sin(a) * r;
          if (i === 0) ctx.moveTo(px, py); else ctx.lineTo(px, py);
        }
        ctx.closePath();
        ctx.fill(); ctx.stroke();
      }
      ctx.restore();
      obstacles.push(placed.rect);
      if (reviewObjects) reviewObjects.push({ id: `${n.id}_marker`, ...placed.rect, order: Infinity });
    }

    // 2. Editorial Speech Bubble
    if (hasBubble) {
      const fSize = vertical ? 28 : 24;
      ctx.save();
      ctx.font = font(fSize, 800);
      const padX = 22, padY = 14;
      const textW = Math.min(vertical ? 340 : 320, Math.ceil(ctx.measureText(ps.bubble).width));
      const bw = textW + padX * 2;
      const bh = fSize + padY * 2;
      const placed = placeBox(bw, bh, headTop + standeeH * 0.20);
      const pop = 0.84 + 0.16 * ps.bubbleP;
      ctx.globalAlpha *= ps.alpha * ps.bubbleP;
      ctx.translate(placed.cx, placed.cy);
      ctx.scale(pop, pop);
      ctx.shadowColor = 'rgba(20, 24, 30, 0.14)';
      ctx.shadowBlur = 14;
      ctx.shadowOffsetY = 4;
      ctx.fillStyle = '#FFFFFF';
      ctx.strokeStyle = accent;
      ctx.lineWidth = 3;
      ctx.beginPath();
      ctx.roundRect(-bw / 2, -bh / 2, bw, bh, 14);
      ctx.fill();
      ctx.shadowColor = 'transparent';
      ctx.stroke();

      // Subtle pointer tail facing standee
      const tailDir = placed.cx < headX ? 1 : -1;
      const tx = tailDir * (bw / 2 - 20);
      const ty = bh / 2 - 1;
      ctx.fillStyle = '#FFFFFF';
      ctx.beginPath();
      ctx.moveTo(tx - 8, ty);
      ctx.lineTo(tx + tailDir * 10, ty + 11);
      ctx.lineTo(tx + 8, ty);
      ctx.closePath();
      ctx.fill();
      ctx.beginPath();
      ctx.moveTo(tx - 8, ty + 1);
      ctx.lineTo(tx + tailDir * 10, ty + 11);
      ctx.lineTo(tx + 8, ty + 1);
      ctx.stroke();

      ctx.fillStyle = palette.ink;
      ctx.textAlign = 'center'; ctx.textBaseline = 'middle';
      ctx.fillText(ps.bubble, 0, 1, textW);
      ctx.restore();
      if (reviewObjects) reviewObjects.push({ id: `${n.id}_bubble`, ...placed.rect, order: Infinity });
    }
  }

  // The editor's node size includes interaction padding. Check the actual base
  // of the prop in perspective rather than treating that size as a billboard.
  function overlapsCaption(n,proj,left,right,top,bottom) {
    const [x,y,,s]=proj(n.wx,n.wy,n.wz);
    const intersects=(l,r,a,b)=>l<right && r>left && a<bottom && b>top;
    if (n.kind==='character_standee')
      return intersects(x-n.w*s/2,x+n.w*s/2,y-n.h*s,y);
    if (n.kind==='journey_prop' && n.prop==='earth')
      return Math.hypot(x-C.clamp(x,left,right),y-C.clamp(y,top,bottom))<231*s;
    const size=Math.min(n.w/640,n.h/360);
    const box=n.kind==='lab_prop' ? [312*size,122*size,320*size] :
      n.kind==='journey_prop' && n.prop==='servers' ? [258,85,356] : null;
    if (box) {
      const pts=[];
      for (const dx of [-box[0],box[0]]) for (const dy of [-box[1],box[1]])
        for (const dz of [0,box[2]]) pts.push(proj(n.wx+dx,n.wy+dy,n.wz+dz));
      const xx=pts.map(p=>p[0]), yy=pts.map(p=>p[1]);
      return intersects(Math.min(...xx),Math.max(...xx),Math.min(...yy),Math.max(...yy));
    }
    return intersects(x-n.w*s/2,x+n.w*s/2,y-n.h*s/2,y+n.h*s/2);
  }

  function shadeHex(hex, delta) {
    const m = /^#([0-9a-f]{6})$/i.exec(String(hex || '').trim());
    if (!m) return hex || '#334155';
    const n = parseInt(m[1], 16);
    const ch = (shift) => C.clamp(Math.round(((n >> shift) & 255) + 255 * delta), 0, 255);
    return '#' + [ch(16), ch(8), ch(0)].map((v) => v.toString(16).padStart(2, '0')).join('');
  }

  function drawLayerTower(ctx, proj, n, enterU, palette, spread = 0) {
    // True 3D isometric stackable/explodable architecture tower (Hardware -> Kernel -> Model -> Agent)
    const layers = (n.layers && n.layers.length) ? n.layers : [
      { label: '算力底座', sub: 'GPU / 互联', color: '#334155' },
      { label: '推理引擎', sub: 'KV Cache / 调度', color: '#2563EB' },
      { label: '基座模型', sub: 'MoE / 长上下文', color: '#0E9F6E' },
      { label: '智能体层', sub: '工具 / 规划', color: '#D97706' },
    ];
    const w = n.w ? Math.min(n.w, 280) : 260, d = Math.min(w * 0.72, n.h || 190);
    const slabH = Number(n.slab_h || 26);
    const baseGap = Number(n.gap || 10);
    const explodeGap = baseGap + spread * 34;
    const x0 = n.wx - w * 0.5, y0 = n.wy - d * 0.5;
    const totalH = layers.length * (slabH + explodeGap);

    ctx.save();
    ctx.globalAlpha *= enterU;
    foot(ctx, proj, n.wx, n.wy, w * 0.96, d * 0.96, totalH * 0.75, 0.9);

    // Subtle vertical alignment guide rods when exploded
    if (spread > 0.04) {
      ctx.save();
      ctx.setLineDash([5, 5]);
      ctx.strokeStyle = palette.accent + '66';
      ctx.lineWidth = 1.6;
      for (const [cx, cy] of [[x0 + 12, y0 + 12], [x0 + w - 12, y0 + 12], [x0 + w - 12, y0 + d - 12]]) {
        const p0 = proj(cx, cy, 4);
        const p1 = proj(cx, cy, totalH - explodeGap + slabH);
        ctx.beginPath(); ctx.moveTo(p0[0], p0[1]); ctx.lineTo(p1[0], p1[1]); ctx.stroke();
      }
      ctx.restore();
    }

    // Pass 1: Draw all 3D extruded slabs strictly bottom-to-top
    const slabZs = layers.map((_, idx) => (n.wz || 0) + idx * (slabH + explodeGap) + (1 - enterU) * (44 + idx * 14));
    layers.forEach((ly, idx) => {
      const col = ly.color || palette.accent;
      drawBox3D(ctx, proj, x0, y0, slabZs[idx], w, d, slabH, {
        top: shadeHex(col, 0.16),
        front: col,
        right: shadeHex(col, -0.22),
        left: shadeHex(col, -0.14),
        back: shadeHex(col, -0.32),
        edge: '#FFFFFF66',
      });
    });

    // Pass 2: Draw all floating callout leader lines & label pills ABOVE every 3D slab (zero occlusion!)
    layers.forEach((ly, idx) => {
      const col = ly.color || palette.accent;
      const z = slabZs[idx];
      const edgePt = proj(x0 + w, y0 + d * 0.5, z + slabH * 0.55);
      const anchor = proj(x0 + w + 42, y0 + d * 0.5, z + slabH * 0.55);
      const scale = C.clamp(anchor[3], 0.55, 1.25);
      const tagAlpha = idx === layers.length - 1 ? 1 : C.clamp(0.55 + spread * 0.45, 0, 1);
      ctx.save();
      ctx.globalAlpha *= tagAlpha;
      ctx.strokeStyle = col; ctx.lineWidth = 2 * scale;
      ctx.beginPath();
      ctx.moveTo(edgePt[0], edgePt[1]);
      ctx.lineTo(anchor[0], anchor[1]);
      ctx.stroke();
      ctx.beginPath(); ctx.arc(edgePt[0], edgePt[1], 3.5 * scale, 0, TAU);
      ctx.fillStyle = col; ctx.fill();

      const tx = anchor[0] + 6 * scale, ty = anchor[1];
      ctx.font = font(Math.round(18 * scale), 850);
      const tw = Math.max(92 * scale, ctx.measureText(ly.label || '').width + 24 * scale);
      const th = (ly.sub ? 42 : 30) * scale;
      ctx.fillStyle = '#FFFFFFF2';
      ctx.shadowColor = 'rgba(15,23,42,0.12)'; ctx.shadowBlur = 12; ctx.shadowOffsetY = 4;
      ctx.beginPath(); ctx.roundRect(tx, ty - th * 0.5, tw, th, 8 * scale); ctx.fill();
      ctx.shadowColor = 'transparent';
      ctx.strokeStyle = col; ctx.lineWidth = 1.8 * scale; ctx.stroke();
      ctx.fillStyle = palette.ink; ctx.textAlign = 'left'; ctx.textBaseline = 'middle';
      ctx.fillText(ly.label || '', tx + 11 * scale, ty - (ly.sub ? 7 : 0) * scale);
      if (ly.sub) {
        ctx.font = font(Math.round(12 * scale), 650);
        ctx.fillStyle = palette.muted;
        ctx.fillText(ly.sub, tx + 11 * scale, ty + 10 * scale);
      }
      ctx.restore();
    });

    if (n.title) {
      const lbl = proj(n.wx, y0 + d + 42, 0);
      ctx.font = font(Math.round(24 * C.clamp(lbl[3], 0.7, 1.3)), 880);
      ctx.fillStyle = palette.ink; ctx.textAlign = 'center'; ctx.textBaseline = 'middle';
      ctx.fillText(n.title, lbl[0], lbl[1]);
    }
    ctx.restore();
  }

  // Static cast. Only the printed type, camera and second-beat ticket move.
  function drawHook(ctx, n, t, image, W, H) {
    const mobile = H > W, x = W * .5;
    const ink = '#0F172A', red = '#DC2626';
    const elapsed = Math.max(0,t-n.enter);
    const pop = u => 1 - (1-C.clamp(u/.22,0,1))**3;
    const beat = elapsed >= n.beat1_end;
    const push = C.clamp((elapsed-n.total_dur+.26)/.26,0,1);
    const portraits = (n.gallery || [n.src]).map(src=>src && image(src)).filter(Boolean);
    const team = [n.left_team?.name, n.right_team?.name];
    const title = n.hero_title || n.title || n.question || n.prompt || team.filter(Boolean).join(' VS ') || n.kicker;
    const punch = n.hero_subtitle || n.subtitle || n.question || n.clues?.[0]?.title || n.milestones?.at(-1)?.title;
    const next = n.question || n.clues?.at(-1)?.title || n.milestones?.at(-1)?.title || n.counter?.label || punch;
    ctx.save();
    ctx.fillStyle='#F7F8FA'; ctx.fillRect(0,0,W,H);
    ctx.translate(x,H*.48); ctx.scale(1+.045*push**2,1+.045*push**2); ctx.translate(-x,-H*.48);
    ctx.strokeStyle='#DDE2E9'; ctx.lineWidth=1;
    ctx.beginPath();
    for(let i=0;i<W;i+=62){ctx.moveTo(i,0);ctx.lineTo(i,H);}
    for(let i=0;i<H;i+=62){ctx.moveTo(0,i);ctx.lineTo(W,i);}
    ctx.stroke();
    ctx.fillStyle='#FFE3CC';ctx.beginPath();ctx.moveTo(0,0);ctx.lineTo(x*.73,0);ctx.lineTo(0,H);ctx.fill();
    ctx.fillStyle='#CDE2FF';ctx.beginPath();ctx.moveTo(W,0);ctx.lineTo(W,H);ctx.lineTo(x*1.2,H);ctx.fill();
    ctx.textAlign='center';ctx.textBaseline='middle';
    function label(text,cx,cy,width,size,color,bg) {
      if (!text) return;
      if(bg){ctx.fillStyle=bg;ctx.beginPath();ctx.roundRect(cx-width/2,cy-size*.73,width,size*1.46,12);ctx.fill();}
      ctx.font=font(size,950);ctx.fillStyle=color;
      ctx.fillText(text,cx,cy+1,width-(bg ? size*.45 : 0));
    }
    const base = mobile ? H*.755 : H*.79;
    const left = 0, right = 1;
    ctx.save();ctx.beginPath();ctx.rect(W*left,0,W*(right-left),base);ctx.clip();
    portraits.slice(0,2).forEach((img,i)=>{
      const w = W*(mobile ? .66 : .465);
      const cx = x+(i?1:-1)*W*(mobile ? .245 : .373);
      ctx.drawImage(img,cx-w/2,mobile?H*.33:-H*.025,w,w*img.height/img.width);
    });
    ctx.restore();
    const badge = n.kicker || n.hero_badge || n.counter?.value || n.milestones?.[0]?.year || 'VS';
    label(badge,x,H*(mobile ? .095 : .165),W*(mobile ? .50 : .235),mobile?52:56,'#fff',ink);
    const y=H*(mobile ? .198 : .365);
    const wide=W*(mobile ? .90 : .467);
    ctx.save();ctx.translate(x,y);const scale=.935+.065*pop(elapsed);ctx.scale(scale,scale);
    label(title,0,0,wide,mobile?108:108,ink);
    label(beat?next:punch,0,H*(mobile ? .095 : .185)+(beat?32*(1-pop(elapsed-n.beat1_end)):0),
          wide,mobile?102:122,'#fff',red);
    ctx.restore();
    if(team.some(Boolean) || portraits.length>1) {
      ctx.fillStyle=ink;
      ctx.fillRect(W*left,base-3,W*(right-left),6);
      const gap=W*(mobile ? .275 : .273);
      label(team[0]||'A',x-gap,base,W*(mobile ? .36 : .26),mobile?56:65,'#fff',ink);
      label(team[1]||'B',x+gap,base,W*(mobile ? .36 : .26),mobile?56:65,'#fff',ink);
      label('VS',x,base,W*.18,mobile?64:90,red,'#F7F8FA');
    }
    ctx.fillStyle=red;ctx.fillRect(W*left,H*(mobile ? .855 : .99),W*(right-left)*Math.min(1,elapsed/n.total_dur),7);
    ctx.restore();
  }

  function drawWorld(ctx, comp, t, p, image, palette, W, H, cam) {
    const atlas = comp.atlas_stage;
    const vertical = H > W;

    // 1. Clean studio radial vignette backdrop (or full-bleed prompt_showcase wall!)
    const fullBleedPrompt = (atlas.nodes || []).find((n) => n.kind === 'prompt_showcase' && n.full_bleed && t >= n.enter && (!n.fast_hook || t < n.hook_end));
    if (fullBleedPrompt && fullBleedPrompt.fast_hook) {
      drawHook(ctx,fullBleedPrompt,t,image,W,H);
      return {fullBleedPrompt,boundsOut:[]};
    }
    // Fit legacy full-screen openers into the same platform-safe viewport.
    if (vertical && fullBleedPrompt) {
      ctx.save();ctx.fillStyle=palette.bgCenter;ctx.fillRect(0,0,W,H);
      ctx.translate(W*.05,H*.015);ctx.scale(.8,.8);
    }
    if (fullBleedPrompt && fullBleedPrompt.style === 'kinetic_trilogy') {
      // Bright Swiss/Apple studio 3-beat kinetic opener — synced to 3 spoken sentences, zero static dead air!
      const lt = Math.max(0, t - fullBleedPrompt.enter);
      const b1End = Number(fullBleedPrompt.beat1_end ?? 4.95);
      const b2End = Number(fullBleedPrompt.beat2_end ?? 8.35);
      const totalDur = Number(fullBleedPrompt.total_dur ?? 12.36);

      // Clean bright studio paper gradient + subtle drifting dot/line grid
      const bg = ctx.createRadialGradient(W * 0.5, H * 0.45, W * 0.04, W * 0.5, H * 0.48, Math.max(W, H) * 0.75);
      bg.addColorStop(0, '#FAFAF8');
      bg.addColorStop(1, '#ECEDE9');
      ctx.fillStyle = bg;
      ctx.fillRect(0, 0, W, H);

      const gridDriftX = (lt * 14) % 56;
      const gridDriftY = (lt * 8) % 56;
      ctx.save();
      ctx.strokeStyle = 'rgba(21, 27, 34, 0.045)';
      ctx.lineWidth = 1;
      for (let gx = -56 + gridDriftX; gx < W + 56; gx += 56) {
        ctx.beginPath(); ctx.moveTo(gx, 0); ctx.lineTo(gx, H); ctx.stroke();
      }
      for (let gy = -56 + gridDriftY; gy < H + 56; gy += 56) {
        ctx.beginPath(); ctx.moveTo(0, gy); ctx.lineTo(W, gy); ctx.stroke();
      }
      ctx.restore();

      // ---------------- BEAT 1: Minimalist Floating Prompt Pill (0 -> b1End) ----------------
      if (lt < b1End + 0.45) {
        const enterU = C.applyEase(C.clamp(lt / 0.55, 0, 1), '0/100');
        const exitU = lt > b1End - 0.30 ? C.applyEase(C.clamp((lt - (b1End - 0.30)) / 0.45, 0, 1), '100/0') : 0;
        const alpha1 = enterU * (1 - exitU);
        const camScale1 = (0.94 + 0.09 * C.clamp(lt / b1End, 0, 1)) * (1 + exitU * 0.14);

        ctx.save();
        ctx.globalAlpha = C.clamp(alpha1, 0, 1);
        ctx.translate(W * 0.5, H * 0.47 - exitU * 40);
        ctx.scale(camScale1, camScale1);

        // Top crisp date pill
        const tagText = fullBleedPrompt.date_tag || '2022.11.30  ·  HELLO, WORLD';
        ctx.save();
        ctx.font = font(21, 700, true);
        const tagW = ctx.measureText(tagText).width + 58;
        ctx.beginPath(); ctx.roundRect(-tagW / 2, -138, tagW, 42, 21);
        ctx.fillStyle = '#FFFFFF'; ctx.fill();
        ctx.strokeStyle = 'rgba(21, 27, 34, 0.14)'; ctx.lineWidth = 1.6; ctx.stroke();
        ctx.beginPath(); ctx.arc(-tagW / 2 + 22, -117, 5.5, 0, TAU);
        ctx.fillStyle = palette.accent; ctx.fill();
        ctx.fillStyle = '#334155'; ctx.textAlign = 'left'; ctx.textBaseline = 'middle';
        ctx.fillText(tagText, -tagW / 2 + 38, -116);
        ctx.restore();

        // Main sleek minimalist prompt bar
        const pw = Math.min(W * 0.54, 920), ph = 114;
        const clickT = b1End - 1.05;
        const clicked = lt >= clickT;
        const rippleP = clicked ? C.clamp((lt - clickT) / 0.95, 0, 1) : 0;

        // Concentric shockwave rings on send!
        if (clicked && rippleP < 1) {
          for (let r = 0; r < 2; r++) {
            const rp = C.clamp(rippleP - r * 0.16, 0, 1);
            if (rp <= 0) continue;
            ctx.save();
            ctx.strokeStyle = palette.accent;
            ctx.globalAlpha = (1 - rp) * 0.45;
            ctx.lineWidth = 3 * (1 - rp) + 1;
            const rr = 34 + rp * 520;
            ctx.beginPath(); ctx.arc(pw / 2 - 58, 0, rr, 0, TAU); ctx.stroke();
            ctx.restore();
          }
        }

        ctx.save();
        ctx.shadowColor = 'rgba(18, 22, 28, 0.14)';
        ctx.shadowBlur = 44; ctx.shadowOffsetY = 18;
        ctx.beginPath(); ctx.roundRect(-pw / 2, -ph / 2, pw, ph, ph / 2);
        ctx.fillStyle = '#FFFFFF'; ctx.fill();
        ctx.restore();

        ctx.beginPath(); ctx.roundRect(-pw / 2, -ph / 2, pw, ph, ph / 2);
        ctx.strokeStyle = clicked ? palette.accent : palette.ink;
        ctx.lineWidth = clicked ? 3.4 : 2.8;
        ctx.stroke();

        // Left sparkle
        ctx.fillStyle = clicked ? palette.accent : palette.ink;
        ctx.font = font(36, 900); ctx.textAlign = 'center'; ctx.textBaseline = 'middle';
        ctx.fillText('✦', -pw / 2 + 54, 1);

        // Smooth typewriter prompt text
        const fullText = fullBleedPrompt.prompt || 'Hello, World — 写一首关于未来的诗';
        const typeP = C.clamp((lt - 0.55) / (clickT - 0.85), 0, 1);
        const chars = Math.max(0, Math.round(fullText.length * typeP));
        const shown = fullText.slice(0, chars);
        ctx.font = font(38, 800); ctx.fillStyle = palette.ink; ctx.textAlign = 'left'; ctx.textBaseline = 'middle';
        ctx.fillText(shown, -pw / 2 + 96, 2, pw - 210);
        // Blinking caret while typing
        if (!clicked && Math.floor(lt * 2.8) % 2 === 0) {
          const cw = ctx.measureText(shown).width;
          ctx.fillStyle = palette.accent;
          ctx.fillRect(-pw / 2 + 100 + Math.min(cw, pw - 210), -20, 3.5, 42);
        }

        // Circular send button
        ctx.save();
        ctx.translate(pw / 2 - 58, 0);
        const btnScale = clicked ? 0.90 + 0.10 * Math.min(1, (lt - clickT) / 0.18) : 1;
        ctx.scale(btnScale, btnScale);
        ctx.beginPath(); ctx.arc(0, 0, 36, 0, TAU);
        ctx.fillStyle = clicked ? palette.accent : palette.ink; ctx.fill();
        ctx.strokeStyle = '#FFFFFF'; ctx.lineWidth = 4.2; ctx.lineCap = 'round'; ctx.lineJoin = 'round';
        ctx.beginPath(); ctx.moveTo(0, 12); ctx.lineTo(0, -12);
        ctx.moveTo(-10, -2); ctx.lineTo(0, -12); ctx.lineTo(10, -2); ctx.stroke();
        ctx.restore();

        // Subtle live streaming response dots below pill after click
        if (clicked) {
          const subA = C.clamp((lt - clickT) / 0.35, 0, 1);
          ctx.save();
          ctx.globalAlpha = subA * 0.85;
          ctx.font = font(24, 650); ctx.fillStyle = '#475569'; ctx.textAlign = 'center';
          ctx.fillText(fullBleedPrompt.status_text || '正在改写算力与智能的边界…', 0, 96);
          ctx.restore();
        }
        ctx.restore();
      }

      // ---------------- BEAT 2: 12-Model Radial Parallax Wave (b1End -> b2End) ----------------
      if (lt >= b1End - 0.18 && lt < b2End + 0.42) {
        const b2t = lt - b1End;
        const enter2 = C.applyEase(C.clamp((lt - (b1End - 0.18)) / 0.45, 0, 1), '0/100');
        const exit2 = lt > b2End - 0.28 ? C.applyEase(C.clamp((lt - (b2End - 0.28)) / 0.42, 0, 1), '100/0') : 0;
        const alpha2 = enter2 * (1 - exit2);
        const driftScale = (0.92 + 0.14 * C.clamp(b2t / (b2End - b1End), 0, 1)) * (1 + exit2 * 0.22);

        const cards = fullBleedPrompt.wave_models || [
          { name: 'GPT-4', tag: '闭源旗舰', color: '#10A37F', x: -0.34, y: -0.25 },
          { name: 'Claude', tag: '代码审美', color: '#D94E3B', x: -0.02, y: -0.29 },
          { name: 'Gemini', tag: '原生多模态', color: '#3B82F6', x: 0.31, y: -0.24 },
          { name: 'Llama', tag: '开源星火', color: '#2563EB', x: -0.39, y: -0.02 },
          { name: 'Mistral', tag: '欧洲黑马', color: '#F59E0B', x: 0.38, y: 0.00 },
          { name: 'DeepSeek', tag: '稀疏 MoE', color: '#1D4ED8', x: -0.26, y: 0.22 },
          { name: 'Qwen', tag: '全尺寸开源', color: '#6366F1', x: 0.03, y: 0.25 },
          { name: 'Grok', tag: '实时数据', color: '#111827', x: 0.31, y: 0.22 },
          { name: 'Kimi', tag: '超长文档', color: '#0F766E', x: -0.18, y: -0.10 },
          { name: 'GLM', tag: '智能体', color: '#0EA5E9', x: 0.18, y: -0.09 },
          { name: 'MiniMax', tag: '视听生成', color: '#EF4444', x: -0.16, y: 0.09 },
          { name: 'Seed', tag: '国民多模态', color: '#8B5CF6', x: 0.17, y: 0.10 },
        ];

        ctx.save();
        ctx.globalAlpha = C.clamp(alpha2, 0, 1);
        ctx.translate(W * 0.5, H * 0.46);
        ctx.scale(driftScale, driftScale);

        // Delicate orthogonal/radial emerald energy lines from origin
        cards.forEach((m, idx) => {
          const delay = idx * 0.065;
          const p = C.applyEase(C.clamp((b2t - delay) / 0.42, 0, 1), '0/100');
          if (p <= 0.01) return;
          const tx = m.x * W * (0.76 + 0.24 * p);
          const ty = m.y * H * (0.76 + 0.24 * p);
          ctx.save();
          ctx.strokeStyle = 'rgba(34, 154, 121, 0.24)';
          ctx.lineWidth = 2;
          ctx.beginPath();
          ctx.moveTo(0, 0);
          ctx.lineTo(tx * 0.5, 0);
          ctx.lineTo(tx, ty);
          ctx.stroke();
          ctx.restore();
        });

        // Crisp white Swiss model cards popping in staggered waves
        cards.forEach((m, idx) => {
          const delay = idx * 0.065;
          const p = C.applyEase(C.clamp((b2t - delay) / 0.46, 0, 1), '0/100');
          if (p <= 0.01) return;
          const cw = 248, ch = 96;
          const cx = m.x * W * (0.78 + 0.22 * p);
          const cy = m.y * H * (0.78 + 0.22 * p);
          ctx.save();
          ctx.translate(cx, cy);
          ctx.scale(0.65 + 0.35 * p, 0.65 + 0.35 * p);
          ctx.globalAlpha *= p;
          ctx.save();
          ctx.shadowColor = 'rgba(18, 22, 28, 0.10)';
          ctx.shadowBlur = 24; ctx.shadowOffsetY = 10;
          ctx.beginPath(); ctx.roundRect(-cw / 2, -ch / 2, cw, ch, 18);
          ctx.fillStyle = '#FFFFFF'; ctx.fill();
          ctx.restore();
          ctx.beginPath(); ctx.roundRect(-cw / 2, -ch / 2, cw, ch, 18);
          ctx.strokeStyle = 'rgba(21, 27, 34, 0.16)'; ctx.lineWidth = 1.8; ctx.stroke();
          // Left accent bar
          ctx.beginPath(); ctx.roundRect(-cw / 2 + 12, -ch / 2 + 18, 7, ch - 36, 4);
          ctx.fillStyle = m.color || palette.accent; ctx.fill();
          // Model name & tag
          ctx.fillStyle = palette.ink;
          ctx.font = font(32, 900); ctx.textAlign = 'left'; ctx.textBaseline = 'middle';
          ctx.fillText(m.name, -cw / 2 + 32, -10, cw - 48);
          ctx.fillStyle = '#64748B';
          ctx.font = font(19, 700);
          ctx.fillText(m.tag, -cw / 2 + 32, 22, cw - 48);
          ctx.restore();
        });

        // Clean center anchor pill
        ctx.save();
        ctx.shadowColor = 'rgba(34, 154, 121, 0.18)'; ctx.shadowBlur = 28; ctx.shadowOffsetY = 10;
        ctx.beginPath(); ctx.roundRect(-190, -40, 380, 80, 40);
        ctx.fillStyle = palette.ink; ctx.fill();
        ctx.restore();
        ctx.fillStyle = '#FFFFFF';
        ctx.font = font(26, 850); ctx.textAlign = 'center'; ctx.textBaseline = 'middle';
        ctx.fillText(fullBleedPrompt.center_text || '✦  一句提问 · 引爆全球', 0, 1, 340);
        ctx.restore();
      }

      // ---------------- BEAT 3: Kinetic 1000-Day Editorial Title Lockup (b2End -> totalDur) ----------------
      if (lt >= b2End - 0.16) {
        const b3t = Math.max(0, lt - b2End);
        const enter3 = C.applyEase(C.clamp((lt - (b2End - 0.16)) / 0.42, 0, 1), '0/100');
        const zoomOutIntoScene2 = lt > totalDur - 1.0 ? C.applyEase(C.clamp((lt - (totalDur - 1.0)) / 1.0, 0, 1), '100/0') : 0;
        const scale3 = (0.90 + 0.10 * enter3) * (1 + zoomOutIntoScene2 * 0.16);

        ctx.save();
        ctx.globalAlpha = C.clamp(enter3, 0, 1);
        ctx.translate(W * 0.5, H * 0.44);
        ctx.scale(scale3, scale3);

        // Rapid counting odometer: 0001 -> 1000
        const countP = 1 - Math.pow(1 - C.clamp(b3t / 1.45, 0, 1), 3);
        const dayVal = Math.max(1, Math.round(1 + ((fullBleedPrompt.count || 1000) - 1) * countP));
        const dayStr = String(dayVal).padStart(fullBleedPrompt.count < 100 ? 2 : 4, '0');

        ctx.font = font(18, 800, true);
        ctx.fillStyle = palette.accent;
        ctx.textAlign = 'center'; ctx.textBaseline = 'middle';
        ctx.fillText(fullBleedPrompt.kicker || 'COMPUTE HISTORY  ·  2022 — 2026', 0, -172);

        // Massive crisp number + DAYS badge (optically centered lockup)
        ctx.font = font(196, 950, true);
        ctx.fillStyle = palette.ink;
        ctx.textAlign = 'center'; ctx.textBaseline = 'middle';
        ctx.fillText(dayStr, -86, -42);

        // Emerald pill "DAYS"
        ctx.save();
        if (fullBleedPrompt.count < 100) ctx.translate(-112, 0);
        ctx.beginPath(); ctx.roundRect(184, -96, 152, 66, 16);
        ctx.fillStyle = palette.accent; ctx.fill();
        ctx.fillStyle = '#FFFFFF';
        ctx.font = font(34, 900, true);
        ctx.textAlign = 'center'; ctx.textBaseline = 'middle';
        ctx.fillText(fullBleedPrompt.unit || 'DAYS', 260, -62, 132);
        ctx.restore();

        // Crisp emerald divider wipe
        const lineW = 680 * C.applyEase(C.clamp((b3t - 0.15) / 0.55, 0, 1), '0/100');
        ctx.fillStyle = palette.accent;
        ctx.fillRect(-lineW / 2, 74, lineW, 5);

        // Main editorial title & subtitle
        const titleU = C.applyEase(C.clamp((b3t - 0.25) / 0.50, 0, 1), '0/100');
        ctx.save();
        ctx.globalAlpha = titleU;
        ctx.translate(0, (1 - titleU) * 26);
        ctx.fillStyle = palette.ink;
        ctx.font = font(66, 900);
        ctx.textAlign = 'center'; ctx.textBaseline = 'middle';
        ctx.fillText(fullBleedPrompt.hero_title || 'AI 混战 1000 天', 0, 140);

        ctx.fillStyle = '#475569';
        ctx.font = font(32, 700);
        ctx.fillText(fullBleedPrompt.hero_subtitle || '15 个顶流模型如何改写算力史', 0, 206);
        ctx.restore();

        ctx.restore();
      }
    } else if (fullBleedPrompt && ['versus_clash', 'timeline_pulse', 'question_flip'].includes(fullBleedPrompt.style)) {
      // 3 additional Apple/Swiss bright studio 3-beat opener variants (zero dark terminal box!)
      const lt = Math.max(0, t - fullBleedPrompt.enter);
      const totalDur = Number(fullBleedPrompt.total_dur ?? 10.5);
      const b1End = Number(fullBleedPrompt.beat1_end ?? totalDur * 0.36);
      const b2End = Number(fullBleedPrompt.beat2_end ?? totalDur * 0.68);
      const styleKey = fullBleedPrompt.style;

      const bg = ctx.createRadialGradient(W * 0.5, H * 0.45, W * 0.04, W * 0.5, H * 0.48, Math.max(W, H) * 0.75);
      bg.addColorStop(0, '#FAFAF8');
      bg.addColorStop(1, '#ECEDE9');
      ctx.fillStyle = bg; ctx.fillRect(0, 0, W, H);
      ctx.save();
      ctx.strokeStyle = 'rgba(21, 27, 34, 0.045)'; ctx.lineWidth = 1;
      const dx = (lt * 12) % 56, dy = (lt * 7) % 56;
      for (let gx = -56 + dx; gx < W + 56; gx += 56) { ctx.beginPath(); ctx.moveTo(gx, 0); ctx.lineTo(gx, H); ctx.stroke(); }
      for (let gy = -56 + dy; gy < H + 56; gy += 56) { ctx.beginPath(); ctx.moveTo(0, gy); ctx.lineTo(W, gy); ctx.stroke(); }
      ctx.restore();

      const drawTitleLockup = (b3t) => {
        const enter3 = C.applyEase(C.clamp(b3t / 0.45, 0, 1), '0/100');
        const zoomOut = lt > totalDur - 0.9 ? C.applyEase(C.clamp((lt - (totalDur - 0.9)) / 0.9, 0, 1), '100/0') : 0;
        const sc3 = (0.92 + 0.08 * enter3) * (1 + zoomOut * 0.14);
        ctx.save();
        ctx.globalAlpha = enter3;
        ctx.translate(W * 0.5, H * 0.46);
        ctx.scale(sc3, sc3);
        ctx.font = font(20, 800, true); ctx.fillStyle = palette.accent;
        ctx.textAlign = 'center'; ctx.textBaseline = 'middle';
        ctx.fillText(fullBleedPrompt.kicker || '3D SPATIAL ATLAS · SPECIAL REPORT', 0, -110);
        ctx.font = font(84, 950); ctx.fillStyle = palette.ink;
        ctx.fillText(fullBleedPrompt.hero_title || fullBleedPrompt.title || '深度科普图解', 0, -24, W * 0.82);
        const lw = 560 * C.applyEase(C.clamp((b3t - 0.12) / 0.48, 0, 1), '0/100');
        ctx.fillStyle = palette.accent; ctx.fillRect(-lw / 2, 48, lw, 6);
        ctx.font = font(34, 700); ctx.fillStyle = '#475569';
        ctx.fillText(fullBleedPrompt.hero_subtitle || fullBleedPrompt.subtitle || '用真三维空间拆解核心原理', 0, 108, W * 0.78);
        ctx.restore();
      };

      if (styleKey === 'versus_clash') {
        const leftTeam = fullBleedPrompt.left_team || { name: '闭源旗舰', sub: '高算力 · 生态闭环', color: '#0E9F6E', items: ['GPT', 'Claude', 'Gemini'] };
        const rightTeam = fullBleedPrompt.right_team || { name: '开源阵营', sub: '低成本 · 本地可跑', color: '#2563EB', items: ['DeepSeek', 'Qwen', 'Llama'] };
        if (lt < b2End + 0.35) {
          const u1 = C.applyEase(C.clamp(lt / 0.65, 0, 1), '0/100');
          const ex = lt > b2End - 0.25 ? C.applyEase(C.clamp((lt - (b2End - 0.25)) / 0.38, 0, 1), '100/0') : 0;
          ctx.save(); ctx.globalAlpha = 1 - ex;
          const cw = Math.min(W * 0.34, 580), ch = 360;
          const counter = fullBleedPrompt.counter;
          if (counter && Number.isFinite(counter.value) && !vertical) {
            const count = Math.round(counter.value * C.applyEase(C.clamp(lt / 2.15, 0, 1), '0/100'));
            ctx.save();
            ctx.textAlign = 'center'; ctx.textBaseline = 'middle';
            ctx.fillStyle = palette.ink; ctx.font = font(62, 900, true);
            ctx.fillText(count.toLocaleString('en-US'), W / 2, H * 0.17);
            ctx.font = font(22, 800); ctx.fillStyle = palette.accent;
            ctx.fillText(counter.label || '', W / 2, H * 0.11);
            const progress = C.clamp((lt - b1End) / (b2End - b1End), 0, 1);
            if (progress > 0) {
              const side = progress < 0.44 ? -1 : 1;
              ctx.translate(W * (0.5 + 0.23 * side), H * 0.72);
              ctx.globalAlpha *= Math.min(1, progress * 20, Math.abs(progress - 0.44) * 24);
              const team = side === -1 ? leftTeam : rightTeam;
              ctx.fillStyle = team.color || palette.accent;
              ctx.font = font(32, 850);
              ctx.fillText(team.quote || '', 0, 0, cw);
            }
            ctx.restore();
          }
          const drawSide = (team, sign) => {
            const cx = W * 0.5 + sign * (W * 0.23 + (1 - u1) * 260);
            ctx.save(); ctx.translate(cx, H * 0.46);
            ctx.shadowColor = 'rgba(18,22,28,0.12)'; ctx.shadowBlur = 32; ctx.shadowOffsetY = 14;
            ctx.beginPath(); ctx.roundRect(-cw / 2, -ch / 2, cw, ch, 26); ctx.fillStyle = '#FFFFFF'; ctx.fill();
            ctx.shadowColor = 'transparent';
            ctx.strokeStyle = team.color || palette.accent; ctx.lineWidth = 3.2; ctx.stroke();
            ctx.fillStyle = team.color || palette.accent;
            ctx.beginPath(); ctx.roundRect(-cw / 2 + 24, -ch / 2 + 24, cw - 48, 10, 5); ctx.fill();
            ctx.font = font(48, 920); ctx.fillStyle = palette.ink; ctx.textAlign = 'center'; ctx.textBaseline = 'middle';
            ctx.fillText(team.name, 0, -64, cw - 56);
            ctx.font = font(24, 650); ctx.fillStyle = '#64748B';
            ctx.fillText(team.sub || '', 0, -10, cw - 56);
            if (lt >= b1End * 0.7) {
              const u2 = C.applyEase(C.clamp((lt - b1End * 0.7) / 0.55, 0, 1), '0/100');
              (team.items || []).slice(0, 3).forEach((it, idx) => {
                const bx = -cw / 2 + 40 + idx * ((cw - 80) / 3);
                const bw = (cw - 104) / 3;
                ctx.save(); ctx.globalAlpha *= u2;
                ctx.fillStyle = (team.color || palette.accent) + '1A';
                ctx.beginPath(); ctx.roundRect(bx, 58, bw, 56, 14); ctx.fill();
                ctx.font = font(22, 850); ctx.fillStyle = palette.ink;
                ctx.fillText(String(it), bx + bw / 2, 87, bw - 12);
                ctx.restore();
              });
            }
            ctx.restore();
          };
          drawSide(leftTeam, -1);
          drawSide(rightTeam, 1);
          // Center VS medallion
          ctx.save(); ctx.translate(W * 0.5, H * 0.46);
          ctx.scale(0.8 + 0.2 * u1, 0.8 + 0.2 * u1);
          ctx.beginPath(); ctx.arc(0, 0, 54, 0, TAU); ctx.fillStyle = palette.ink; ctx.fill();
          ctx.font = font(34, 950, true); ctx.fillStyle = '#FFFFFF'; ctx.textAlign = 'center'; ctx.textBaseline = 'middle';
          ctx.fillText('VS', 0, 2);
          ctx.restore();
          ctx.restore();
        }
        if (lt >= b2End - 0.15) drawTitleLockup(Math.max(0, lt - b2End));
      } else if (styleKey === 'timeline_pulse') {
        const ms = fullBleedPrompt.milestones || [
          { year: '2022', title: '对话爆发', color: '#0E9F6E' },
          { year: '2023', title: '开源破冰', color: '#2563EB' },
          { year: '2024', title: '推理跃迁', color: '#D97706' },
          { year: '2025', title: '智能体落地', color: '#D94E3B' },
        ];
        if (lt < b2End + 0.35) {
          const ex = lt > b2End - 0.25 ? C.applyEase(C.clamp((lt - (b2End - 0.25)) / 0.38, 0, 1), '100/0') : 0;
          const railP = C.applyEase(C.clamp(lt / (b1End * 0.9), 0, 1), '33/100');
          const x1 = W * 0.12, x2 = W * 0.88, y0 = H * 0.48;
          ctx.save(); ctx.globalAlpha = 1 - ex;
          ctx.strokeStyle = 'rgba(21,27,34,0.14)'; ctx.lineWidth = 6; ctx.lineCap = 'round';
          ctx.beginPath(); ctx.moveTo(x1, y0); ctx.lineTo(x2, y0); ctx.stroke();
          ctx.strokeStyle = palette.accent; ctx.lineWidth = 6;
          ctx.beginPath(); ctx.moveTo(x1, y0); ctx.lineTo(x1 + (x2 - x1) * railP, y0); ctx.stroke();
          ms.forEach((m, idx) => {
            const frac = ms.length > 1 ? idx / (ms.length - 1) : 0.5;
            const mx = x1 + (x2 - x1) * frac;
            const pop = C.applyEase(C.clamp((lt - frac * b1End * 0.85) / 0.42, 0, 1), '0/100');
            if (pop <= 0.01) return;
            const above = idx % 2 === 0 ? -1 : 1;
            const col = m.color || palette.accent;
            ctx.save(); ctx.globalAlpha *= pop;
            ctx.beginPath(); ctx.arc(mx, y0, 14, 0, TAU); ctx.fillStyle = '#FFFFFF'; ctx.fill();
            ctx.strokeStyle = col; ctx.lineWidth = 5; ctx.stroke();
            const cy = y0 + above * (112 + (1 - pop) * 32);
            ctx.strokeStyle = col + '88'; ctx.lineWidth = 2.5;
            ctx.beginPath(); ctx.moveTo(mx, y0 + above * 16); ctx.lineTo(mx, cy - above * 46); ctx.stroke();
            ctx.fillStyle = '#FFFFFF'; ctx.shadowColor = 'rgba(18,22,28,0.12)'; ctx.shadowBlur = 20; ctx.shadowOffsetY = 8;
            ctx.beginPath(); ctx.roundRect(mx - 120, cy - 46, 240, 92, 18); ctx.fill();
            ctx.shadowColor = 'transparent'; ctx.strokeStyle = col; ctx.lineWidth = 2.2; ctx.stroke();
            ctx.font = font(26, 920, true); ctx.fillStyle = col; ctx.textAlign = 'center'; ctx.textBaseline = 'middle';
            ctx.fillText(String(m.year), mx, cy - 14);
            ctx.font = font(22, 800); ctx.fillStyle = palette.ink;
            ctx.fillText(String(m.title), mx, cy + 20, 210);
            ctx.restore();
          });
          ctx.restore();
        }
        if (lt >= b2End - 0.15) drawTitleLockup(Math.max(0, lt - b2End));
      } else {
        // question_flip
        const clues = fullBleedPrompt.clues || [
          { tag: '线索 01', title: '表面现象', color: '#0E9F6E' },
          { tag: '线索 02', title: '底层机制', color: '#2563EB' },
          { tag: '线索 03', title: '关键变量', color: '#D97706' },
        ];
        if (lt < b2End + 0.35) {
          const ex = lt > b2End - 0.25 ? C.applyEase(C.clamp((lt - (b2End - 0.25)) / 0.38, 0, 1), '100/0') : 0;
          const flipU = C.applyEase(C.clamp((lt - b1End * 0.72) / 0.62, 0, 1), '50/50');
          ctx.save(); ctx.globalAlpha = 1 - ex;
          if (flipU < 0.5) {
            const sx = Math.max(0.02, Math.cos(flipU * Math.PI));
            const enter1 = C.applyEase(C.clamp(lt / 0.5, 0, 1), '0/100');
            ctx.save(); ctx.translate(W * 0.5, H * 0.46); ctx.scale(sx * (0.9 + 0.1 * enter1), 0.9 + 0.1 * enter1);
            ctx.shadowColor = 'rgba(18,22,28,0.14)'; ctx.shadowBlur = 36; ctx.shadowOffsetY = 16;
            ctx.beginPath(); ctx.roundRect(-430, -155, 860, 310, 30); ctx.fillStyle = '#FFFFFF'; ctx.fill();
            ctx.shadowColor = 'transparent'; ctx.strokeStyle = palette.ink; ctx.lineWidth = 3; ctx.stroke();
            ctx.beginPath(); ctx.arc(0, -84, 34, 0, TAU); ctx.fillStyle = palette.accent; ctx.fill();
            ctx.font = font(40, 950, true); ctx.fillStyle = '#FFFFFF'; ctx.textAlign = 'center'; ctx.textBaseline = 'middle';
            ctx.fillText('?', 0, -82);
            ctx.font = font(46, 900); ctx.fillStyle = palette.ink;
            ctx.fillText(fullBleedPrompt.question || fullBleedPrompt.prompt || '这背后到底发生了什么？', 0, 26, 760);
            ctx.restore();
          } else {
            const reveal = C.applyEase(C.clamp((flipU - 0.5) / 0.5, 0, 1), '0/100');
            clues.slice(0, 4).forEach((cl, idx) => {
              const cnt = Math.min(4, clues.length);
              const spacing = Math.min(370, (W * 0.78) / cnt);
              const cx = W * 0.5 + (idx - (cnt - 1) / 2) * spacing;
              const col = cl.color || palette.accent;
              ctx.save(); ctx.translate(cx, H * 0.46 + (1 - reveal) * 40); ctx.globalAlpha *= reveal;
              ctx.shadowColor = 'rgba(18,22,28,0.11)'; ctx.shadowBlur = 26; ctx.shadowOffsetY = 12;
              ctx.beginPath(); ctx.roundRect(-155, -120, 310, 240, 22); ctx.fillStyle = '#FFFFFF'; ctx.fill();
              ctx.shadowColor = 'transparent'; ctx.strokeStyle = col; ctx.lineWidth = 2.6; ctx.stroke();
              ctx.fillStyle = col; ctx.beginPath(); ctx.roundRect(-58, -88, 116, 32, 16); ctx.fill();
              ctx.font = font(16, 850, true); ctx.fillStyle = '#FFFFFF'; ctx.textAlign = 'center'; ctx.textBaseline = 'middle';
              ctx.fillText(cl.tag || `0${idx + 1}`, 0, -71);
              ctx.font = font(32, 900); ctx.fillStyle = palette.ink;
              ctx.fillText(cl.title || '', 0, 18, 270);
              ctx.restore();
            });
          }
          ctx.restore();
        }
        if (lt >= b2End - 0.15) drawTitleLockup(Math.max(0, lt - b2End));
      }
    } else if (fullBleedPrompt) {
      ctx.fillStyle = palette.bgCenter;
      ctx.fillRect(0, 0, W, H);
      const animP = C.clamp((t - fullBleedPrompt.enter) / 1.5, 0, 1);
      const tileCols = vertical ? 5 : 9, tileRows = vertical ? 9 : 5;
      const tw = W / tileCols, th = H / tileRows;
      const gallery = (fullBleedPrompt.gallery || []).map((s) => image(s)).filter(Boolean);
      ctx.save();
      ctx.filter = 'blur(14px)';
      for (let rIdx = 0; rIdx < tileRows; rIdx++) {
        for (let cIdx = 0; cIdx < tileCols; cIdx++) {
          const gImg = gallery[(rIdx * tileCols + cIdx) % Math.max(1, gallery.length)];
          if (gImg) ctx.drawImage(gImg, cIdx * tw + 6, rIdx * th + 6, tw - 12, th - 12);
          else {
            ctx.fillStyle = ['#D8E8E2', '#EEDCD6', '#DDD9EC', '#E9E4D4'][((rIdx * 3) + cIdx) % 4];
            ctx.fillRect(cIdx * tw + 8, rIdx * th + 8, tw - 16, th - 16);
          }
        }
      }
      ctx.restore();
      ctx.fillStyle = 'rgba(247, 247, 245, 0.36)';
      ctx.fillRect(0, 0, W, H);

      const enterU = C.applyEase((t - fullBleedPrompt.enter) / 0.55, '0/100');
      const heroSize = vertical ? W * 0.56 : H * 0.45;
      const hx = (W - heroSize) * 0.5, hy = vertical ? H * 0.25 : H * 0.16;
      ctx.save();
      ctx.translate(W * 0.5, hy + heroSize * 0.5 + (1 - enterU) * 45);
      ctx.scale(0.86 + 0.14 * enterU, 0.86 + 0.14 * enterU);
      ctx.globalAlpha *= enterU;
      ctx.save();
      ctx.shadowColor = 'rgba(18, 22, 28, 0.26)';
      ctx.shadowBlur = 32; ctx.shadowOffsetY = 14;
      ctx.beginPath(); ctx.roundRect(-heroSize / 2, -heroSize / 2, heroSize, heroSize, 26);
      ctx.fillStyle = '#FFFFFF'; ctx.fill();
      ctx.restore();
      const heroImg = fullBleedPrompt.src && image(fullBleedPrompt.src);
      ctx.save();
      ctx.beginPath(); ctx.roundRect(-heroSize / 2, -heroSize / 2, heroSize, heroSize, 26); ctx.clip();
      if (heroImg) {
        ctx.fillStyle = '#F2F3F0'; ctx.fillRect(-heroSize / 2, -heroSize / 2, heroSize, heroSize);
        const ir = heroImg.width / Math.max(1, heroImg.height);
        const dw = ir >= 1 ? heroSize * ir : heroSize;
        const dh = ir >= 1 ? heroSize : heroSize / ir;
        ctx.drawImage(heroImg, -dw / 2, -heroSize / 2 - (dh - heroSize) * 0.08, dw, dh);
      } else {
        // Universal dark minimalist AI dialog / singularity card (when no character src is supplied)
        const s = heroSize;
        const bgGrad = ctx.createLinearGradient(-s / 2, -s / 2, s / 2, s / 2);
        bgGrad.addColorStop(0, '#12161E');
        bgGrad.addColorStop(1, '#1B222D');
        ctx.fillStyle = bgGrad;
        ctx.fillRect(-s / 2, -s / 2, s, s);
        // Soft emerald radial glow
        const rg = ctx.createRadialGradient(0, -s * 0.08, s * 0.04, 0, -s * 0.08, s * 0.56);
        rg.addColorStop(0, 'rgba(34, 154, 121, 0.28)');
        rg.addColorStop(1, 'rgba(34, 154, 121, 0)');
        ctx.fillStyle = rg;
        ctx.fillRect(-s / 2, -s / 2, s, s);
        // Subtle technical grid
        ctx.strokeStyle = 'rgba(255, 255, 255, 0.05)';
        ctx.lineWidth = 1;
        const step = s / 8;
        for (let g = -s / 2 + step; g < s / 2; g += step) {
          ctx.beginPath(); ctx.moveTo(g, -s / 2); ctx.lineTo(g, s / 2); ctx.stroke();
          ctx.beginPath(); ctx.moveTo(-s / 2, g); ctx.lineTo(s / 2, g); ctx.stroke();
        }
        // Top minimal window bar
        const barH = s * 0.115;
        ctx.fillStyle = 'rgba(255, 255, 255, 0.04)';
        ctx.fillRect(-s / 2, -s / 2, s, barH);
        ctx.strokeStyle = 'rgba(255, 255, 255, 0.08)';
        ctx.beginPath(); ctx.moveTo(-s / 2, -s / 2 + barH); ctx.lineTo(s / 2, -s / 2 + barH); ctx.stroke();
        const dotColors = ['#FF5F56', '#FFBD2E', '#27C93F'];
        for (let d = 0; d < 3; d++) {
          ctx.beginPath();
          ctx.arc(-s / 2 + s * 0.07 + d * s * 0.048, -s / 2 + barH * 0.5, s * 0.013, 0, TAU);
          ctx.fillStyle = dotColors[d]; ctx.fill();
        }
        const badgeText = fullBleedPrompt.hero_badge || '2022.11.30 · ONLINE';
        ctx.font = font(Math.round(s * 0.036), 700, true);
        ctx.fillStyle = 'rgba(182, 238, 219, 0.86)';
        ctx.textAlign = 'right'; ctx.textBaseline = 'middle';
        ctx.fillText(badgeText, s / 2 - s * 0.06, -s / 2 + barH * 0.5);

        // Center breathing neural-orbit emblem
        const pulse = 1 + 0.035 * Math.sin(t * 2.6);
        const ey = -s * 0.15;
        ctx.save();
        ctx.translate(0, ey);
        ctx.scale(pulse, pulse);
        ctx.strokeStyle = 'rgba(46, 204, 155, 0.34)';
        ctx.lineWidth = 2;
        ctx.beginPath(); ctx.arc(0, 0, s * 0.115, 0, TAU); ctx.stroke();
        ctx.strokeStyle = 'rgba(255, 255, 255, 0.16)';
        ctx.setLineDash([5, 6]);
        ctx.beginPath(); ctx.arc(0, 0, s * 0.155, 0, TAU); ctx.stroke();
        ctx.setLineDash([]);
        ctx.fillStyle = '#32D29E';
        ctx.font = font(Math.round(s * 0.125), 900);
        ctx.textAlign = 'center'; ctx.textBaseline = 'middle';
        ctx.fillText('✦', 0, 2);
        ctx.restore();

        // Bold universal title & subtitle
        const heroTitle = fullBleedPrompt.hero_title || 'AI · 1000 DAYS';
        const heroSub = fullBleedPrompt.hero_subtitle || '算力史的奇点时刻';
        ctx.fillStyle = '#FFFFFF';
        ctx.font = font(Math.round(s * 0.105), 900);
        ctx.textAlign = 'center'; ctx.textBaseline = 'middle';
        ctx.fillText(heroTitle, 0, s * 0.095, s * 0.86);

        ctx.fillStyle = 'rgba(226, 232, 240, 0.84)';
        ctx.font = font(Math.round(s * 0.056), 700);
        ctx.fillText(heroSub, 0, s * 0.205, s * 0.86);

        // Minimal streaming terminal footer box
        const lines = Array.isArray(fullBleedPrompt.hero_lines) && fullBleedPrompt.hero_lines.length
          ? fullBleedPrompt.hero_lines
          : ['> 15 个顶流模型同台交锋', '> 从闭源高墙到开源平权'];
        const boxX = -s * 0.41, boxY = s * 0.285, boxW = s * 0.82, boxH = s * 0.155;
        ctx.beginPath(); ctx.roundRect(boxX, boxY, boxW, boxH, 12);
        ctx.fillStyle = 'rgba(255, 255, 255, 0.055)'; ctx.fill();
        ctx.strokeStyle = 'rgba(50, 210, 158, 0.24)'; ctx.lineWidth = 1.5; ctx.stroke();
        ctx.font = font(Math.round(s * 0.036), 650, true);
        ctx.textAlign = 'left'; ctx.textBaseline = 'middle';
        const blink = Math.floor(t * 2.2) % 2 === 0 ? ' ▊' : '';
        lines.slice(0, 2).forEach((ln, idx) => {
          ctx.fillStyle = idx === 0 ? '#9DEBD0' : 'rgba(226, 232, 240, 0.78)';
          const suffix = idx === Math.min(1, lines.length - 1) ? blink : '';
          ctx.fillText(String(ln) + suffix, boxX + s * 0.04, boxY + boxH * (idx === 0 ? 0.34 : 0.69), boxW - s * 0.08);
        });
      }
      ctx.restore();
      ctx.beginPath(); ctx.roundRect(-heroSize / 2, -heroSize / 2, heroSize, heroSize, 26);
      ctx.strokeStyle = palette.ink; ctx.lineWidth = 3.5; ctx.stroke();
      ctx.restore();

      // Floating ChatGPT-style prompt bar
      const pw = vertical ? W * 0.78 : Math.min(W * 0.48, 720), ph = vertical ? 92 : 96;
      const px = (W - pw) * 0.5, py = hy + heroSize + (vertical ? 44 : 42);
      const pillU = C.applyEase((t - fullBleedPrompt.enter - 0.15) / 0.55, '0/100');
      ctx.save();
      ctx.translate(0, (1 - pillU) * 36);
      ctx.globalAlpha *= pillU;
      ctx.save();
      ctx.shadowColor = 'rgba(18, 22, 28, 0.20)'; ctx.shadowBlur = 28; ctx.shadowOffsetY = 12;
      ctx.beginPath(); ctx.roundRect(px, py, pw, ph, ph / 2);
      ctx.fillStyle = '#FFFFFF'; ctx.fill();
      ctx.restore();
      ctx.beginPath(); ctx.roundRect(px, py, pw, ph, ph / 2);
      ctx.strokeStyle = palette.ink; ctx.lineWidth = 3.5; ctx.stroke();
      ctx.fillStyle = palette.ink;
      ctx.font = font(34, 900); ctx.textAlign = 'center'; ctx.textBaseline = 'middle';
      ctx.fillText('✦', px + 46, py + ph / 2 + 1);
      const fullText = fullBleedPrompt.prompt || '把背景换成雪山';
      const typed = Math.max(1, Math.round(fullText.length * C.clamp(animP * 1.4, 0, 1)));
      ctx.font = font(vertical ? 32 : 34, 850); ctx.fillStyle = palette.ink; ctx.textAlign = 'left';
      ctx.fillText(fullText.slice(0, typed), px + 84, py + ph / 2 + 1, pw - 176);
      const clicked = animP > 0.72;
      ctx.save();
      ctx.translate(px + pw - 48, py + ph / 2);
      const bs = clicked ? 0.92 + 0.08 * Math.sin((animP - 0.72) * 20) : 1;
      ctx.scale(bs, bs);
      ctx.beginPath(); ctx.arc(0, 0, 32, 0, TAU);
      ctx.fillStyle = clicked ? palette.accent : palette.ink; ctx.fill();
      ctx.strokeStyle = '#FFFFFF'; ctx.lineWidth = 4; ctx.lineCap = 'round'; ctx.lineJoin = 'round';
      ctx.beginPath(); ctx.moveTo(0, 11); ctx.lineTo(0, -11);
      ctx.moveTo(-9, -2); ctx.lineTo(0, -11); ctx.lineTo(9, -2); ctx.stroke();
      ctx.restore();
      ctx.restore();
    } else {
      const bg = ctx.createRadialGradient(W * 0.5, H * 0.44, W * 0.05, W * 0.5, H * 0.48, Math.max(W, H) * 0.72);
      bg.addColorStop(0, palette.bgCenter);
      bg.addColorStop(1, palette.bgEdge);
      ctx.fillStyle = bg;
      ctx.fillRect(0, 0, W, H);
    }

    if (vertical && fullBleedPrompt) ctx.restore();
    cam.studio = palette.studio;
    const proj = makeProjector(cam, W, H);

    // 2. Infinite 3D Perspective Drafting Grid (only when tilted or requested)
    if (!fullBleedPrompt && atlas.show_grid !== false) {
      drawGrid(ctx, cam, proj, palette);
      if (palette.light) {
        const lamp=ctx.createRadialGradient(W*.19,0,0,W*.19,0,W*.65);
        lamp.addColorStop(0,palette.light+'35');lamp.addColorStop(1,palette.light+'00');
        ctx.fillStyle=lamp;ctx.fillRect(0,0,W,H);
      }
    }

    // Keep full-bleed 9:16 3D spatial desk edge-to-edge (opt-in clip_vertical only if explicitly requested)
    ctx.save();
    if (vertical && atlas.clip_vertical === true) {
      ctx.beginPath();
      ctx.rect(W * 0.035, H * 0.125, W * 0.83, H * 0.59);
      ctx.clip();
    }

    // 3. Dated Timeline Spines (replicates 11:23 & 19:48 bold green highway!)
    for (const sp of atlas.timeline_spines || []) {
      if (t < sp.enter) continue;
      const u = C.applyEase((t - sp.enter) / 0.72, '100/100');
      const col = sp.color || palette.accent;
      const ex = C.lerp(sp.x1, sp.x2, u), ey = C.lerp(sp.y1, sp.y2, u);
      // Sample polyline along spine for exact perspective curvature/thickness
      const p1 = proj(sp.x1, sp.y1, 1), p2 = proj(ex, ey, 1);
      ctx.save();
      ctx.strokeStyle = col;
      ctx.lineWidth = Math.max(2.5, 4.8 * ((p1[3] + p2[3]) * 0.5));
      ctx.lineCap = 'round';
      ctx.beginPath();
      ctx.moveTo(p1[0], p1[1]);
      ctx.lineTo(p2[0], p2[1]);
      ctx.stroke();

      // Directional arrowhead at tip
      const ang = Math.atan2(p2[1] - p1[1], p2[0] - p1[0]);
      const aw = Math.max(10, 15 * p2[3]);
      ctx.fillStyle = col;
      ctx.beginPath();
      ctx.moveTo(p2[0], p2[1]);
      ctx.lineTo(p2[0] - Math.cos(ang - 0.45) * aw, p2[1] - Math.sin(ang - 0.45) * aw);
      ctx.lineTo(p2[0] - Math.cos(ang + 0.45) * aw, p2[1] - Math.sin(ang + 0.45) * aw);
      ctx.closePath();
      ctx.fill();

      // Dated milestone ticks along spine
      for (const tk of sp.ticks || []) {
        const tx = tk.wx ?? C.lerp(sp.x1, sp.x2, tk.at ?? 0.5);
        const ty = tk.wy ?? C.lerp(sp.y1, sp.y2, tk.at ?? 0.5);
        const frac = Math.hypot(tx - sp.x1, ty - sp.y1) / Math.max(1, Math.hypot(sp.x2 - sp.x1, sp.y2 - sp.y1));
        if (frac > u + 0.02) continue;
        const tp = proj(tx, ty, 2);
        const r = Math.max(4, 6.5 * tp[3]);
        ctx.beginPath(); ctx.arc(tp[0], tp[1], r, 0, TAU);
        ctx.fillStyle = '#FFFFFF'; ctx.fill();
        ctx.strokeStyle = col; ctx.lineWidth = Math.max(2, 3 * tp[3]); ctx.stroke();

        if (tk.label) {
          const lp = proj(tx, ty + (tk.offset_y ?? 42), 2);
          ctx.font = font(Math.max(12, Math.min(26, 20 * lp[3])), 800, true);
          ctx.fillStyle = tk.major ? palette.ink : palette.muted;
          ctx.textAlign = 'center'; ctx.textBaseline = 'middle';
          ctx.fillText(tk.label, lp[0], lp[1]);
        }
      }
      ctx.restore();
    }

    // 4. Orthogonal / Bracket / Dashed Connectors on Plane z=1
    const byId = new Map((atlas.nodes || []).map((n) => [n.id, n]));
    for (const ed of atlas.edges || []) {
      const a = ed.from ? byId.get(ed.from) : null;
      const b = ed.to ? byId.get(ed.to) : null;
      const readyAt = ed.flow ? ed.enter : Math.max(ed.enter, a ? a.enter : 0, b ? b.enter : 0);
      if (t < readyAt) continue;
      const u = C.applyEase((t - readyAt) / 0.45, '0/100');

      const x1 = a ? a.wx : Number(ed.x1), y1 = a ? a.wy : Number(ed.y1);
      const x2 = b ? b.wx : Number(ed.x2), y2 = b ? b.wy : Number(ed.y2);
      const col = ed.color || palette.accent;

      let worldPts;
      if (ed.style === 'orthogonal' || ed.style === 'bracket') {
        if (ed.elbow === 'horizontal') {
          const mx = ed.mid_x != null ? Number(ed.mid_x) : (x1 + x2) * 0.5;
          worldPts = [[x1, y1], [mx, y1], [mx, y2], [x2, y2]];
        } else {
          const my = ed.mid_y != null ? Number(ed.mid_y) : (y1 + y2) * 0.5;
          worldPts = [[x1, y1], [x1, my], [x2, my], [x2, y2]];
        }
      } else {
        worldPts = [[x1, y1], [x2, y2]];
      }

      const scrPts = worldPts.map(([px, py]) => proj(px, py, 1));
      ctx.save();
      ctx.globalAlpha *= u;
      ctx.strokeStyle = col;
      ctx.lineWidth = Math.max(2, (ed.width || 3.2) * ((scrPts[0][3] + scrPts[scrPts.length - 1][3]) * 0.5));
      ctx.lineJoin = 'round';
      ctx.lineCap = 'round';
      if (ed.style === 'dashed') {
        ctx.setLineDash([12, 9]);
        ctx.lineDashOffset = -t * 42;
      }
      ctx.beginPath();
      ctx.moveTo(scrPts[0][0], scrPts[0][1]);
      for (let i = 1; i < scrPts.length; i++) ctx.lineTo(scrPts[i][0], scrPts[i][1]);
      ctx.stroke();
      if (ed.flow && t < readyAt + ed.flow)
        tracePath(ctx, scrPts, C.applyEase((t-readyAt)/ed.flow, '54/68'), col);
      ctx.restore();
    }

    // 5. Render Flat 3D-Perspective Plane Cards FIRST (sorted back-to-front by camera depth),
    //    then Upright 3D Objects (Voxel Stacks, GPU Props, AI-Girl Standees) sorted back-to-front!
    const direction=window.CineDirection;
    const reviewing=!!window.__reviewBounds;
    const letters=[], objects=reviewing?[]:null;
    const flatNodes = [];
    const uprightNodes = [];
    for (const n of atlas.nodes || []) {
      if (t < n.enter || t>=n.leave) continue;
      if (n.kind === 'prompt_showcase' && n.full_bleed) continue;
      const centerDepth = proj(n.wx, n.wy, n.wz || 0)[2];
      const item = { n, depth: centerDepth };
      if (n.kind === 'journey_prop' || n.kind === 'lab_prop' || n.kind === 'memory_module' || n.kind === 'voxel_stack' || n.kind === 'gpu_prop' || n.kind === 'layer_tower' || n.kind === 'character_standee') {
        uprightNodes.push(item);
      } else {
        flatNodes.push(item);
      }
    }
    flatNodes.sort((a, b) => a.depth - b.depth);
    uprightNodes.sort((a, b) => a.depth - b.depth);

    const boundsOut = [];
    const read = (atlas.motion || []).find(m => m.type === 'read' && t >= m.start && t < m.end);
    const focus = read ? actionAt(read,t) : 0;
    let foreground;
    for (const { n } of flatNodes) {
      const enterU = n.present ? 1 : C.applyEase((t - n.enter) / 0.48, '0/100');
      const animP = C.clamp((t - n.enter) / 1.4, 0, 1);
      const elimU = n.eliminated_abs != null && t >= n.eliminated_abs
        ? C.applyEase((t - n.eliminated_abs) / 0.34, '0/100')
        : 0;
      const pad = cardPad;
      const liftZ = (n.wz || 0) + (1 - enterU) * 65;
      const scalePop = 0.88 + 0.12 * enterU;
      const drawW = (n.w + pad * 2) * scalePop;
      const drawH = (n.h + pad * 2) * scalePop;
      const subdivX = n.w >= 600 ? 8 : 6;
      const subdivY = n.h >= 400 ? 6 : 4;
      const raised = read?.target === n.id && focus > 0;
      const plane = raised ? readingProjector(cam, n, focus, W, H, liftZ) : proj;
      const draw = () => {
        // Only allocate/rasterize after projection rejects off-screen cards.
        let {canvas:tex} = renderCardTexture(n, palette, image, animP, elimU, t, ctx.designWidth ? 1 : 2);
        if (cam.rack) {
          const {source,dest,p,arch} = cam.rack;
          const distance = k => Math.hypot(n.wx-k.x,n.wy-k.y);
          const depth = distance(source)/Math.max(1,distance(source)+distance(dest));
          const blur = 16*arch*Math.abs(p-depth);
          if (blur>.4) {
            // Filter the texture once, before triangulation to avoid seams.
            const layer = document.createElement('canvas');
            layer.width = tex.width; layer.height = tex.height;
            const layerCtx = layer.getContext('2d');
            layerCtx.filter = 'blur('+blur*tex.width/(n.w+2*pad)+'px)';
            layerCtx.drawImage(tex,0,0);
            tex = layer;
          }
        }
        if (raised && focus === 1) {
          const a = plane(n.wx-drawW/2,n.wy-drawH/2), b = plane(n.wx+drawW/2,n.wy+drawH/2);
          ctx.drawImage(tex,a[0],a[1],b[0]-a[0],b[1]-a[1]);
        } else {
          drawPerspectivePlane(ctx, tex, plane, n.wx, n.wy, liftZ, drawW, drawH, subdivX, subdivY, enterU);
        }
      };
      if (palette.studio && raised)
        foot(ctx,proj,n.wx,n.wy,n.w*.95,n.h*.94,focus*240,Math.sin(focus*Math.PI)*.5);
      if (raised) foreground = draw;

      if(reviewing && enterU>.75) {
        const rect=(x,y,w,h)=>direction.bounds(n.id,[[-1,-1],[1,-1],[1,1],[-1,1]].map(([i,j])=>
          plane(n.wx+(x+i*w/2)*scalePop,n.wy+(y+j*h/2)*scalePop,liftZ)));
        const order=raised?Infinity:objects.length;
        if(n.obstacle)objects.push({...rect(0,0,n.w,n.h),order});
        for(const l of n.graphics||[]) {
          if(t<l.start || !['text','number','answer','stamp'].includes(l.type) || l.decorative)continue;
          const size=l.size||28;
          ctx.save();ctx.font=font(size,l.weight||850,!!l.mono);
          const width=Math.min(l.w||4096,ctx.measureText(l.text||String(l.value)).width);
          ctx.restore();
          letters.push({...rect(l.x-n.w/2,l.y-n.h/2,width,size),order});
        }
      }
      // Record screen bounds for automated testing
      const corners = [
        plane(n.wx - n.w * 0.5, n.wy - n.h * 0.5, liftZ),
        plane(n.wx + n.w * 0.5, n.wy - n.h * 0.5, liftZ),
        plane(n.wx + n.w * 0.5, n.wy + n.h * 0.5, liftZ),
        plane(n.wx - n.w * 0.5, n.wy + n.h * 0.5, liftZ),
      ];
      if (!raised && ![0,1].some(i => corners.every(q => q[i]<-90) ||
          corners.every(q => q[i]>(i ? H : W)+90))) draw();
      boundsOut.push({ id: n.id, points: corners.map((c) => [c[0], c[1]]) });
    }

    const callouts = [];
    const cardAvoidBoxes = boundsOut.map((b) => ({
      l: Math.min(...b.points.map((p) => p[0])),
      r: Math.max(...b.points.map((p) => p[0])),
      t: Math.min(...b.points.map((p) => p[1])),
      b: Math.max(...b.points.map((p) => p[1])),
    }));

    for (const { n } of uprightNodes) {
      const enterU = n.present ? 1 : C.applyEase((t - n.enter) / 0.52, '0/100');
      const base = proj(n.wx,n.wy);
      if (Math.abs(base[0]-W/2) > W/2 + (n.w+n.h)*base[3]) continue;
      if(reviewing && enterU>.75) {
        const [x,y,,s]=base;
        const actor=n.kind==='character_standee';
        const half=s*n.w*.39;
        objects.push({id:n.id,l:x-half,r:x+half,t:y-s*n.h*(actor?.94:.43),b:y+s*n.h*(actor?.01:.43),order:Infinity});
      }
      if (n.kind === 'lab_prop') {
        window.CineLab.draw(ctx,proj,n,t,enterU,{drawBox3D,foot,polygon});
        continue;
      }
      if (n.kind === 'journey_prop') {
        if (Math.abs(base[1]-H/2) > H/2 + (n.h+240)*base[3]) continue;
        const airborne=atlas.prop_tracks?.some(p=>p.kind==='plane') ||
          (atlas.flight && t-atlas.scene_start < atlas.flight.duration);
        window.CineJourney.draw(ctx, proj, n, t, enterU, {drawBox3D, polygon, foot}, airborne);
        continue;
      }
      if (n.kind === 'memory_module') {
        nearProp(ctx,proj,n,g=>drawModule(g,proj,n,enterU,palette));
        continue;
      }
      const state = objectAt(atlas,n,t);
      if (n.kind === 'voxel_stack') drawVoxelStack(ctx, proj, {...n,label:state.label}, enterU, palette, state);
      else if (n.kind === 'gpu_prop') drawGpuProp(ctx, proj, n, enterU, t, palette, state.spread);
      else if (n.kind === 'layer_tower') drawLayerTower(ctx, proj, n, enterU, palette, state.spread);
      else if (n.kind === 'character_standee') {
        drawStandee(ctx, proj, n, enterU, t, image, palette, state.gesture, atlas, state.perform);
        if (state.perform?.enabled) callouts.push({ n, ps: state.perform });
      }
    }

    ctx.restore();
    // Midground desktop props render first (sorted back-to-front by camera depth),
    // followed by raised focus card, standee callouts, and near-camera passing foreground parallax props.
    const midProps = (atlas.prop_tracks || []).filter(tr => tr.layer !== 'foreground');
    const fgProps = (atlas.prop_tracks || []).filter(tr => tr.layer === 'foreground');
    for (const track of midProps) direction.prop(ctx, proj, track, t, objects, W, H);
    if (atlas.flight && !atlas.flight.prop_id) window.CineJourney.fly(ctx,proj,atlas.flight,t-atlas.scene_start);
    if (foreground) {
      rackFocus(ctx,focus);
      foreground();
    }
    for (const { n, ps } of callouts) {
      drawStandeeCallout(ctx, proj, n, ps, W, H, palette, cardAvoidBoxes, objects);
    }
    for (const track of fgProps) direction.prop(ctx, proj, track, t, objects, W, H);
    // The traditional MG layer uses screen coordinates and stays below captions.
    if (comp.overlays || comp.compare || comp.crowd_sim || comp.stroke_paths) {
      window.CineInfographicEngine.renderInfographics(ctx, comp, t, p);
    }
    return {boundsOut, reviewing, letters, objects, foreground, fullBleedPrompt, uprightNodes, proj};
  }

  function drawMove(ctx,comp,t,p,image,palette,W,H) {
    const cam = cameraAt(comp.atlas_stage,t,W,H);
    const draw = pose => drawWorld(ctx,comp,t,p,image,palette,W,H,pose);
    if (cam.reveal) {
      const {outgoing,incoming,mix,kind} = cam.reveal;
      const first = draw(outgoing);
      const x = opticalX(W,H), y = H*(H>W ? .475 : .495);
      ctx.save(); ctx.beginPath();
      if (kind==='through') ctx.arc(x,y,mix*Math.hypot(x,H-y),0,Math.PI*2);
      else ctx.roundRect(x-W*1.2*mix,y-H*.55*mix,W*2.4*mix,H*1.1*mix,18*mix);
      ctx.clip();
      const second = draw(incoming);
      ctx.restore();
      return mix<.5 ? first : second;
    }
    const state = draw(cam);
    if (cam.wipe) {
      // A foreground sheet travels against the camera, below HUD and captions.
      const {p,sign} = cam.wipe;
      const size = W+.36*H;
      ctx.save();ctx.translate(W/2+sign*(.5-p)*size*2.25,H/2);ctx.rotate(sign*.14);
      ctx.fillStyle='#faf8ef';ctx.shadowColor='#162d3655';ctx.shadowBlur=28;
      ctx.fillRect(-size/2,-H,size,2*H);
      ctx.shadowBlur=0;
      ctx.fillStyle=palette.accent;ctx.fillRect(-size/2+32,-H,12,H*2);
      ctx.fillStyle='#203a5420';
      for(let i=-H;i<H;i+=60)ctx.fillRect(-size/2+54,i,size-60,2);
      if(cam.wipe.label) {
        ctx.textAlign='center';ctx.textBaseline='middle';
        ctx.font=font(Math.min(W,H)*.125,900,true);
        ctx.fillStyle=palette.accent;
        // Hold the stamp near the optical centre while the sheet crosses it.
        const drift=sign*(.5-p)*size*2.25;
        ctx.globalAlpha*=C.clamp(2-Math.abs(drift)/(W*.23),0,1);
        ctx.fillText(cam.wipe.label,-drift*.96,drift*sign*.14,W*.86);
      }
      ctx.restore();
    }
    return state;
  }

  function render(ctx, comp, t, p, image) {
    if (comp.atlas_stage.take) {
      window.__atlasBounds = [];
      return window.CineTakes.draw(ctx,comp.atlas_stage,t,image,logicalWidth(ctx),logicalHeight(ctx));
    }
    const atlas = comp.atlas_stage;
    const W = logicalWidth(ctx), H = logicalHeight(ctx);
    const vertical = H > W;
    const palette = { mobile: vertical, ...(THEMES[atlas.theme] || THEMES.atlas_light), ...(atlas.colors || {}), studio: atlas.finish === 'studio' };
    const direction = window.CineDirection;
    const panels=(atlas.panels||[]).filter(panel=>image(panel.src));
    const wash=panels.reduce((m,p)=>Math.max(m,Math.min(1,(t-p.start)/.17,(p.end-t)/.16)),0);
    // A fully opaque comic background covers the whole set. Keep its animated
    // artwork, captions and header live, and preserve bounds during review.
    const hidden = ctx.offlineAtlas && wash === 1 && !window.__reviewBounds && ctx.globalAlpha === 1;
    const {boundsOut, reviewing, letters, objects, foreground, fullBleedPrompt, uprightNodes, proj} =
      hidden ? {boundsOut:[]} : drawMove(ctx,comp,t,p,image,palette,W,H);
    if(wash>0){
      ctx.save();ctx.globalAlpha*=wash;ctx.fillStyle='#F2F1E8';ctx.fillRect(0,0,W,H);
      ctx.strokeStyle='#14332612';ctx.lineWidth=1;
      for(let i=-H;i<W;i+=33){ctx.beginPath();ctx.moveTo(i,0);ctx.lineTo(i+H,H);ctx.stroke();}
      ctx.restore();
      if(reviewing && wash===1){objects.length=0;letters.length=0;}
      for(const panel of panels)direction.panel(ctx,panel,t,W,H,image,objects);
    }
    window.__atlasBounds = boundsOut;

    // 6. Subtle Editorial Top Header with soft frosted paper backing so distant 3D nodes never clash
    if (atlas.headline) {
      const padX = vertical ? W * 0.042 : 68;
      const edge = vertical ? W * 0.958 : W - padX;
      const topY = vertical ? H * 0.068 : 60;
      ctx.save();
      ctx.font = font(vertical ? 39 : 30, 850);
      const tw = Math.min(edge - padX - 150, Math.ceil(ctx.measureText(atlas.headline).width));
      ctx.fillStyle = palette.cardBg + 'E6';
      ctx.beginPath(); ctx.roundRect(padX - 12, topY - 26, tw + 48, 52, 12); ctx.fill();
      ctx.fillStyle = palette.accent;
      ctx.beginPath(); ctx.roundRect(padX, topY - 15, 7, 30, 3); ctx.fill();
      ctx.fillStyle = palette.ink;
      ctx.textAlign = 'left'; ctx.textBaseline = 'middle';
      ctx.fillText(atlas.headline, padX + 20, topY + 1, edge - padX - 145);
      if (atlas.number && !window.__CINELOOM_CONFIG?.debug_motion) {
        ctx.font = font(21, 800, true);
        const nw = Math.ceil(ctx.measureText(atlas.number).width) + 22;
        ctx.fillStyle = palette.cardBg + 'E6';
        ctx.beginPath(); ctx.roundRect(edge - nw + 8, topY - 20, nw, 40, 10); ctx.fill();
        ctx.fillStyle = palette.accent;
        ctx.textAlign = 'right';
        ctx.fillText(atlas.number, edge, topY + 1);
      }
      ctx.restore();
    }

    // 7. Minimal Cinematic Outlined Subtitles (strict half-open interval prevents multi-subframe ghosting!)
    if (reviewing) {
      window.__reviewBounds = [];
      window.__reviewInk = direction.collisions(letters,objects,W,H,null);
    }
    let capText = atlas.timed_captions?.length && atlas.sync_subtitles !== false ? '' : atlas.caption || '';
    if (atlas.sync_subtitles !== false) {
      const subs = window.__CINELOOM_CONFIG?.subtitles || [];
      const active = subs.find((s) => t >= s.start && t < s.end);
      if (active) capText = active.plain || active.text || String(active.html || '').replace(/<[^>]+>/g, '') || capText;
    }
    if (capText) {
      renderCaptionBlock(
        ctx, capText, W, H, vertical, fullBleedPrompt, atlas, palette,
        proj, uprightNodes, letters, objects, foreground, wash
      );
    }
  }

  function wrapCaptionLines(ctx, rawText, maxWidth) {
    const text = String(rawText || '').replace(/\s+/g, ' ').trim();
    if (!text) return [];
    if (ctx.measureText(text).width <= maxWidth) return [text];

    // Atomic tokens: keep English words & numbers intact, apply CJK kinsoku punctuation grouping.
    const rawTokens = text.match(/[A-Za-z0-9]+(?:[.,_-][A-Za-z0-9]+)*|\s+|./gu) || [text];
    const noStart = /^[，。、：；？！…》」』）】”’.,:;!?)\]]$/;
    const noEnd = /^[《「『（【“‘(\[]$/;
    const tokens = [];
    for (let i = 0; i < rawTokens.length; i++) {
      const tok = rawTokens[i];
      if (noStart.test(tok) && tokens.length) {
        tokens[tokens.length - 1] += tok;
      } else if (noEnd.test(tok) && i + 1 < rawTokens.length) {
        rawTokens[i + 1] = tok + rawTokens[i + 1];
      } else {
        tokens.push(tok);
      }
    }
    if (tokens.length <= 1) return [text];

    const breakBonus = (s) => {
      const t = s.trimEnd();
      if (!t) return 0;
      const ch = t[t.length - 1];
      if (/[：；。？！:;?!]/.test(ch)) return 0.45;
      if (/[，、,—]/.test(ch)) return 0.28;
      if (/\s$/.test(s)) return 0.14;
      return 0;
    };

    // Fast path: balanced 2-line split with punctuation preference.
    let best2 = null;
    for (let k = 1; k < tokens.length; k++) {
      const left = tokens.slice(0, k).join('').trim();
      const right = tokens.slice(k).join('').trim();
      if (!left || !right) continue;
      const wL = ctx.measureText(left).width;
      const wR = ctx.measureText(right).width;
      if (wL <= maxWidth && wR <= maxWidth) {
        const balance = Math.abs(wL - wR) / maxWidth;
        const shortPenalty = Math.min(wL, wR) < maxWidth * 0.22 ? 0.35 : 0;
        const score = balance + shortPenalty - breakBonus(tokens[k - 1]);
        if (!best2 || score < best2.score) best2 = { score, lines: [left, right] };
      }
    }
    if (best2) return best2.lines;

    // Multi-line balanced DP (3+ lines) for extra-long subtitles.
    const n = tokens.length;
    const dp = new Array(n + 1).fill(Infinity);
    const nextIdx = new Array(n + 1).fill(n);
    dp[n] = 0;
    for (let i = n - 1; i >= 0; i--) {
      let acc = '';
      for (let j = i + 1; j <= n; j++) {
        acc += tokens[j - 1];
        const line = acc.trim();
        if (!line) continue;
        const w = ctx.measureText(line).width;
        if (w > maxWidth && j > i + 1) break;
        const isLast = j === n;
        const ratio = Math.max(0, 1 - w / maxWidth);
        const ragged = isLast ? ratio * ratio * 0.35 : ratio * ratio;
        const bonus = isLast ? 0 : breakBonus(tokens[j - 1]) * 0.35;
        const cost = 1.0 + ragged - bonus + dp[j];
        if (cost < dp[i]) {
          dp[i] = cost;
          nextIdx[i] = j;
        }
      }
    }
    const lines = [];
    for (let i = 0; i < n; ) {
      const j = Math.max(i + 1, nextIdx[i]);
      const line = tokens.slice(i, j).join('').trim();
      if (line) lines.push(line);
      i = j;
    }
    return lines.length ? lines : [text];
  }

  function renderCaptionBlock(ctx, capText, W, H, vertical, fullBleedPrompt, atlas, palette, proj, uprightNodes, letters, objects, foreground, wash) {
    const capX = W * .5;
    const capWidth = W * (vertical ? .88 : .86);
    const capSize = vertical ? 46 : 40;
    const lineHeight = Math.round(capSize * 1.34);
    const styleMode = atlas.caption_style || 'outline';
    ctx.save();
    ctx.font = font(capSize, 850);
    const lines = wrapCaptionLines(ctx, capText, capWidth);
    const maxLineW = Math.max(...lines.map((ln) => ctx.measureText(ln).width), 0);
    const totalH = lines.length * lineHeight;
    const baseCapY = vertical ? H * (fullBleedPrompt?.fast_hook ? .815 : .815) : H - 62;
    // Keep landscape multi-line subtitles cleanly above the bottom edge.
    const capCenterY = vertical ? baseCapY : Math.min(baseCapY, H - 30 - totalH * 0.5);
    const firstLineY = capCenterY - (lines.length - 1) * lineHeight * 0.5;

    if (window.__reviewBounds && !foreground && !fullBleedPrompt && wash < 1) {
      const halfW = Math.min(capWidth / 2, maxLineW * .5 + 16);
      const halfH = Math.max(32, totalH * .5 + 8);
      window.__reviewInk = window.CineDirection.collisions(letters, objects, W, H,
        { l: capX - halfW, r: capX + halfW, t: capCenterY - halfH, b: capCenterY + halfH });
      for (const { n } of uprightNodes) {
        if (overlapsCaption(n, proj, capX - halfW, capX + halfW, capCenterY - halfH, capCenterY + halfH))
          window.__reviewBounds.push(n.id);
      }
    }

    ctx.textAlign = 'center';
    ctx.textBaseline = 'middle';
    if (styleMode === 'pill') {
      const bw = Math.min(capWidth + 44, Math.ceil(maxLineW) + 64);
      const bh = Math.max(68, totalH + 22);
      ctx.beginPath(); ctx.roundRect(capX - bw / 2, capCenterY - bh / 2, bw, bh, 16);
      ctx.fillStyle = palette.ink; ctx.fill();
      ctx.fillStyle = '#FFFFFF';
      for (let i = 0; i < lines.length; i++) {
        const ly = firstLineY + i * lineHeight + 1;
        if (ctx.measureText(lines[i]).width > bw - 36) ctx.fillText(lines[i], capX, ly, bw - 36);
        else ctx.fillText(lines[i], capX, ly);
      }
    } else {
      // Pure cinematic white text with crisp charcoal outline & soft shadow — multi-line wrap, zero horizontal squishing!
      ctx.lineJoin = 'round';
      ctx.lineWidth = vertical ? 11 : 10;
      ctx.strokeStyle = 'rgba(20, 24, 30, 0.88)';
      for (let i = 0; i < lines.length; i++) {
        const ly = firstLineY + i * lineHeight;
        const tooWide = ctx.measureText(lines[i]).width > W * 0.94;
        ctx.shadowColor = 'rgba(0, 0, 0, 0.35)';
        ctx.shadowBlur = 10;
        ctx.shadowOffsetY = 3;
        if (tooWide) ctx.strokeText(lines[i], capX, ly, W * 0.94);
        else ctx.strokeText(lines[i], capX, ly);
        ctx.shadowColor = 'transparent';
        ctx.fillStyle = '#FFFFFF';
        if (tooWide) ctx.fillText(lines[i], capX, ly, W * 0.94);
        else ctx.fillText(lines[i], capX, ly);
      }
    }
    ctx.restore();
  }

  return { stepState, standeeState, render, cameraAt, probe, holdKey, moving, actionAt, objectAt, makeProjector, readingProjector, wrapCaptionLines };
})();
