// A moon gate, a letter slot and two points of view. All distances are stage pixels.
(function (global) {
  'use strict';
  const gold = '#F5C76B', paper = '#F4ECE0', ink = '#24140c', red = '#C93B2B';
  const serif = 'Georgia, "Songti SC", SimSun, "Noto Serif CJK SC", serif';
  const tau = Math.PI * 2;
  const wave = (p, a, b) => {
    const u = Math.min(1, Math.max(0, (p - a) / (b - a)));
    return u * u * (3 - 2 * u);
  };
  function pulse(t, bpm = 120) {
    const beat = t * (Number(bpm) || 120) / 60;
    return Math.exp(-6 * (beat - Math.floor(beat)));
  }

  function drawHighlightedLine(ctx, text, x, y, size, width, color = paper, accent = gold, weight = 700) {
    if (!text) return;
    ctx.save();
    ctx.font = weight + ' ' + size + 'px ' + serif;
    ctx.textBaseline = 'middle';
    ctx.textAlign = 'left';
    const runs = String(text).split(/【([^】]*)】/);
    const advances = runs.map(s => ctx.measureText(s).width);
    const total = advances.reduce((a, b) => a + b, 0);
    ctx.translate(x, y);
    const scale = Math.min(1, width / (total + size * .12));
    ctx.scale(scale, scale);
    let pen = -total / 2;
    runs.forEach((s, i) => {
      ctx.fillStyle = i % 2 ? accent : color;
      if (s) ctx.fillText(s, pen, 0);
      pen += advances[i];
    });
    ctx.restore();
  }

  function render(c, comp, t, p, getImage) {
    const s = comp.room_stage;
    const { W, H } = global.CineCore;
    const X = W / 2, tall = H > W, poster = s.layout === 'chinese_room_poster';
    const mobile = tall && !poster, beat = pulse(t, comp.bpm);
    const cast = (s.cast || []).map(m => m?.src).filter(Boolean);
    const image = key => key && getImage?.(key);
    const rect = (x, y, w, h, fill) => {
      c.fillStyle = fill;
      c.fillRect(x, y, w, h);
    };
    function path(points, color, width = 0) {
      c.beginPath();
      points.forEach(([x, y], i) => i ? c.lineTo(x, y) : c.moveTo(x, y));
      if (width) {
        c.strokeStyle = color;
        c.lineWidth = width;
        c.stroke();
      } else {
        c.fillStyle = color;
        c.fill();
      }
    }
    function grad(x, y, dx, dy, ...colors) {
      const g = c.createLinearGradient(x, y, x + dx, y + dy);
      colors.forEach((col, i) => g.addColorStop(i / (colors.length - 1), col));
      return g;
    }
    function glow(x, y, rx, ry, color) {
      c.save();
      c.translate(x, y);
      c.scale(rx, ry);
      const g = c.createRadialGradient(0, 0, 0, 0, 0, 1);
      g.addColorStop(0, color);
      g.addColorStop(1, 'transparent');
      rect(-1, -1, 2, 2, g);
      c.restore();
    }
    function line(text, y, size, width = W * .81, color = paper, x = X, weight = 700) {
      drawHighlightedLine(c, text, x, y, size, width, color, gold, weight);
    }
    function heading(text, y = mobile ? .185 : .1) {
      line(text, y * H, mobile ? 34 : 38, W * .79, gold);
      const b = y * H + 41;
      for (const d of [-1, 1]) {
        rect(X + d * 13, b, d * W * .145, 2, '#d5964e95');
      }
      path([[X-7, b], [X, b-7], [X+7, b], [X, b+7]], gold);
    }
    function caption() {
      line(s.caption, H * (mobile ? .748 : .899), 48);
    }
    // Concentric brass inlay with cut radial marks and four stepped corner joints.
    function gate(y, radius) {
      c.save();
      c.translate(X, y);
      for (const [r, w, color] of [[0, 32, '#110b08'], [17, 3, '#8b542b'], [-17, 2, '#ce9048'], [-26, 1, '#98562c']]) {
        c.beginPath();
        c.arc(0, 0, radius + r, 0, tau);
        c.lineWidth = w;
        c.strokeStyle = color;
        c.stroke();
      }
      c.save();
      c.rotate(t * 0.045);
      for (let i = 0; i < 240; i++) {
        rect(-1, radius - 10, 2, i % 5 ? 8 : 20, '#b57839a0');
        c.rotate(tau / 240);
      }
      c.restore();
      for (let i = 0; i < 4; i++) {
        path([[-43, -radius], [-22, -radius], [-22, -radius-16], [22, -radius-16],
          [22, -radius+16], [-4, -radius+16], [-4, -radius-2], [43, -radius-2]], gold, 3);
        c.rotate(tau / 4);
      }
      c.restore();
    }
    function backdrop() {
      rect(0, 0, W, H, grad(0, 0, 0, H, '#0d0b0a', '#392113', '#100c09'));
      const quiet = ['quiet_question', 'room_outro'].includes(s.layout);
      if (!quiet) {
        for (let x = X % 132 - 132; x < W; x += 132) {
          rect(x, 0, 132, H, grad(x, 0, 132, 0, '#0b0705', '#331e12', '#201510', '#120b08'));
          for (let j=0; j<20; j++) {
            const u = x + j*6 + 4;
            c.beginPath();
            c.moveTo(u, 0);
            c.bezierCurveTo(u+24*Math.sin(j), H*.36, u-20*Math.cos(j), H*.67, u, H);
            c.strokeStyle = '#c7854215';
            c.lineWidth = 1.5;
            c.stroke();
          }
        }
        // Recessed bookcases either side of the door.
        for (const d of [-1, 1]) {
          c.save();
          c.translate(d < 0 ? 0 : W, 0);
          c.scale(-d, 1);
          const depth = W * (tall ? .127 : .202);
          rect(0, 0, depth, H, '#100907');
          for (let y=70; y<H+160; y+=158) {
            for (let x=2; x<depth-22; x+=23) {
              const h = 85 + 47*Math.abs(Math.sin(x*y));
              rect(x, y-h, 21, h, grad(x, 0, 21, 0, '#2b180c', '#794323', '#301a10'));
              rect(x+5, y-h+10, 11, h*.4, '#e1af6655');
              rect(x, y-13, 21, 2, '#ca854b');
            }
            rect(0, y, depth, 18, grad(0, y, 0, 18, '#b47035', '#47220e', '#100806'));
          }
          rect(depth, 0, 28, H, grad(depth, 0, 28, 0, '#090705', '#794225', '#1b0c06'));
          c.restore();
        }
      }
      const bg = image(s.bg_src);
      if (bg) {
        const k = Math.max(W/bg.width, H/bg.height)*(1.02+.035*p);
        c.save();
        c.globalAlpha = quiet ? .22 : .58;
        c.drawImage(bg, X-bg.width*k/2,(H-bg.height*k)/2, bg.width*k, bg.height*k);
        c.restore();
      }
      const shade = c.createRadialGradient(X, H*.46, 0, X, H*.46, Math.hypot(X, H*.54));
      shade.addColorStop(0, '#0d090666');
      shade.addColorStop(.55, '#0d090698');
      shade.addColorStop(1, '#070605fa');
      rect(0, 0, W, H, shade);
    }

    // Oval lockets crop a standing figure to a bust, leaving headroom for hair.
    function portrait(key, x, y, r, rim = gold) {
      const img = image(key);
      if (!img) return;
      glow(x, y, r*1.62, r*1.9, rim+'80');
      c.save();
      c.translate(x, y);
      for (const offset of [9, 0]) {
        c.beginPath();
        c.ellipse(0, 0, r+offset, r*1.18+offset, 0, 0, tau);
        c.lineWidth = offset ? 2 : 5;
        c.strokeStyle = rim;
        c.stroke();
      }
      c.clip();
      rect(-r, -r*1.2, 2*r, r*2.4, grad(0, -r, 0, 2*r, '#34190c', '#b27432', '#2b140b'));
      const k = Math.max(2*r/img.width, 2.36*r/img.height) *
        (img.height > img.width * 1.4 ? 1.36 : 1);
      c.drawImage(img, -img.width*k/2, -1.18*r, img.width*k, img.height*k);
      rect(-r, 0, 2*r, 1.2*r, grad(0, 0, 0, r*1.2, 'transparent', '#170b06bc'));
      c.restore();
    }
    function slot(x, y, w) {
      glow(x, y, w*.96, 196+beat*22, '#f0831da0');
      rect(x-w/2-25, y-39, w+50, 78, grad(0, y-39, 0, 78, gold, '#48220d', '#170c06', '#b4712d'));
      rect(x-w/2-4, y-22, w+8, 44, '#100905');
      for (const d of [-1, 1]) {
        rect(x+d*(w/2+14)-4, y-4, 8, 8, gold);
      }
      rect(x-w/2, y-12, w, 24, grad(0, y-12, 0, 24, '#dc7117', '#fffbd7', '#ffb227'));
      glow(x, y, w*.72, 46, '#fff0a8ce');
    }
    function slip(text, x, y, w, h, stamp=false) {
      rect(x-w/2+6, y-h/2+10, w, h, '#080503a8');
      rect(x-w/2, y-h/2, w, h, grad(x-w/2, 0, w, 0, '#c38c4d', paper, '#fff5d8', '#e9c184'));
      c.strokeStyle = '#925526';
      c.lineWidth = 2;
      c.strokeRect(x-w/2+9, y-h/2+9, w-18, h-18);
      drawHighlightedLine(c, text, x-(stamp ? 28 : 0), y, Math.min(52, h*.43), w-(stamp ? 118 : 50), ink, red);
      if (stamp) {
        c.save();
        c.translate(x+w/2-48, y);
        c.rotate(-.11);
        rect(-25, -25, 50, 50, red);
        c.strokeStyle = paper;
        c.strokeRect(-21, -21, 42, 42);
        path([[-12, 0], [-4, 10], [13, -11]], paper, 5);
        c.restore();
      }
    }


    function opening() {
      const y = H*(poster ? .47 : mobile ? .486 : .57);
      const w = W*(tall ? .39 : .26);
      gate(H*(poster ? .44 : mobile ? .47 : .5), tall ? 484 : 509);
      glow(X, H*(poster ? .098 : mobile ? .185 : .105), W*.49, 105, '#090604');
      const beam = grad(0, y, 0, H-y, '#ffdb8080', '#ed87232b', '#e09b3e00');
      path([[X-w/2, y], [X+w/2, y], [X+W*.84, H], [X-W*.84, H]], beam);
      for (let i=0;i<16;i++) {
        const u = i/16-.5;
        const end = u + .009 + .029*Math.pow(Math.sin(i*9+.14*t), 2);
        path([[X+u*w, y], [X+end*w, y], [X+end*W*1.68, H], [X+u*W*1.68, H]], beam);
      }
      slot(X, y, w);
      heading(s.eyebrow || '1980  ·  JOHN SEARLE THOUGHT EXPERIMENT', poster ? .095 : mobile ? .185 : .105);
      line(s.title || (poster ? '把 AI 关进【中文屋】' : '如果把 AI 关进'), H*(poster ? .217 : mobile ? .273 : .236), poster ? 109 : 84);
      line(s.headline || (poster ? s.sub || '它真的懂你吗？' : '【中文屋】密室'), H*(poster ? .336 : mobile ? .357 : .382), poster ? 130 : 144);
      const members = cast.length ? cast : [s.src || s.guide_src || s.outside_src, s.inside_src].filter(Boolean);
      members.slice(0, 2).forEach((key, i) => {
        const dx = tall ? (poster ? 320 : 209) : 614;
        portrait(key, X+(members.length>1 || poster ? (i ? dx:-dx) : tall ? 0:-dx),
          H*(poster ? .711 : mobile ? .611 : .528), poster ? 154 : mobile ? 123 : 185);
      });
      if (poster) {
        c.save();
        c.translate(X, H*.565);
        c.rotate(-.062);
        slip(s.slip || '「你懂我吗？」', 0, 0, 412, 114);
        c.restore();
        rect(145, 1238, 790, 106, '#8d2117');
        c.strokeStyle = gold;
        c.lineWidth = 3;
        c.strokeRect(153, 1246, 774, 90);
        line(s.badge || '1980 经典思想实验 · 2026 终极追问', 1292, 41, 734, '#ffe2a0');
      } else {
        line(s.sub || '它真的懂你在说什么，还是只是在查字典？', H*(mobile ? .743 : .84), 48);
      }
    }

    function exchange() {
      const y = H*(mobile ? .463 : .51);
      const offset = mobile ? 252 : 425;
      const arrive = wave(p, .08, .42), leave = wave(p, .52, .85);
      const q = arrive-leave;
      c.save();
      c.translate(X, y);
      if (!mobile) c.rotate(Math.PI/2);
      rect(-1060, -56, 2120, 112, grad(0, -56, 0, 112, '#915428', '#381808', '#110705', '#90481a'));
      slot(0, 0, 405);
      c.restore();
      heading(s.step || 'ACT 01  //  门外与门内');
      const labels = [s.outside_label || '门外 · 人类提问', s.inside_label || '门内 · 只看不懂的符号规则书'];
      [s.outside_src, s.inside_src].forEach((key, i) => {
        const d = i*2-1;
        const x = mobile ? X : X+d*offset;
        const yy = mobile ? y+d*offset : y;
        glow(x, yy, 425, 213, i ? '#ba5d244a' : '#ebac4f3a');
        portrait(key, mobile ? 212 : x, mobile ? yy : yy-218, mobile ? 92 : 97);
        line(labels[i], mobile ? yy+d*107 : yy+150, 42, mobile ? 624 : 710, gold, x+(mobile ? 96 : 0));
      });
      const matchX = mobile ? X+96 : X+offset;
      const matchY = mobile ? y+offset : y;
      const fire = wave(p, .37, .44)*(1-wave(p, .56, .72));
      glow(matchX, matchY, 382, 208, 'rgba(255, 168, 46, '+fire*.9+')');
      for (let i=0;i<38;i++) {
        const a = i*2.4, r = 1+((p*6+i*.37)%1)*.55;
        rect(matchX+214*r*Math.cos(a), matchY+61*r*Math.sin(a), 5*fire, 9*fire, gold);
      }
      if (p >= .37) {
        line('规则 #4821 → 匹配输出', mobile ? matchY+167 : y+238, 33, 550, fire>.2 ? paper : gold, matchX);
      }
      // Turn edge-on through the slot, then open flat again on the other side.
      const travel = 2*q-1;
      const flat = wave(Math.abs(travel), 0, mobile ? .66 : .95);
      c.save();
      c.translate(mobile ? X+96*flat : X+travel*offset, mobile ? y+travel*offset : y);
      if (mobile) c.scale(.66+.34*flat, .16+.84*flat);
      else c.scale(.032+.968*flat, 1);
      slip(p<.49 ? s.slip_in || '「今天开心吗？」' : s.slip_out || '「今天阳光很好！」',
        0, 0, mobile ? 565 : 613, 119);
      c.restore();
      caption();
    }

    function symbolStream() {
      heading(s.step || 'ACT 02  //  汉字变成冰冷编码');
      const guide = s.guide_src || s.src || cast[0];
      const topY = H * (mobile ? .315 : .42);
      const railY = H * (mobile ? .49 : .58);
      const chars = s.symbols || ['月', '痛', '梦', '爱', '思', '语', '意', '魂'];
      const codes = s.codes || ['#4821', '#9037', '#1024', '#7719', '#6102', '#3388'];
      const cols = mobile ? 5 : 7;
      const spanW = mobile ? W * .66 : W * .72;

      // Flowing parchment characters above the brass prism turning into glowing token codes below (2 waves per column)
      for (let i = 0; i < cols; i++) {
        const cx = X - spanW / 2 + (spanW / (cols - 1)) * i;
        for (let k = 0; k < 2; k++) {
          const drift = (t * 0.48 + i * 0.19 + k * 0.5) % 1;
          const dropY = railY - 210 + drift * 370;
          const passed = dropY > railY;
          const alpha = Math.sin(drift * Math.PI);
          c.save();
          c.globalAlpha = Math.min(1, 0.35 + 0.75 * alpha);
          if (!passed) {
            glow(cx, dropY, 48, 48, '#f5c76b55');
            rect(cx - 32, dropY - 32, 64, 64, '#2a180d');
            c.strokeStyle = '#d5964e';
            c.lineWidth = 2;
            c.strokeRect(cx - 32, dropY - 32, 64, 64);
            line(chars[(i * 2 + k + Math.floor(t * 1.2)) % chars.length], dropY, 36, 56, paper, cx);
          } else {
            glow(cx, dropY, 68, 36, '#6ec5ff55');
            rect(cx - 56, dropY - 22, 112, 44, '#112233');
            c.strokeStyle = '#7ec8f2';
            c.lineWidth = 2;
            c.strokeRect(cx - 56, dropY - 22, 112, 44);
            line(codes[(i * 2 + k + Math.floor(t * 1.4)) % codes.length], dropY, 26, 98, '#aee2ff', cx);
          }
          c.restore();
        }
      }

      // Central brass conversion prism bar
      glow(X, railY, W * .44, 62 + beat * 16, '#f5b84b88');
      rect(X - W * .41, railY - 10, W * .82, 20, grad(X - W * .41, 0, W * .82, 0, '#6e3b18', gold, '#fff4cf', gold, '#6e3b18'));
      line(s.prism_label || '笔画拆解 → 符号查表', railY - 40, 32, W * .72, gold);

      // Character portrait + punchy thesis card below prism
      const cardY = H * (mobile ? .632 : .75);
      const cw = mobile ? 830 : 1120, ch = mobile ? 198 : 172;
      glow(X, cardY, cw * .65, ch * .95, '#d58b3c66');
      rect(X - cw / 2, cardY - ch / 2, cw, ch, grad(X - cw / 2, 0, cw, 0, '#1e120b', '#321c10', '#1c100a'));
      c.strokeStyle = gold;
      c.lineWidth = 2.5;
      c.strokeRect(X - cw / 2 + 8, cardY - ch / 2 + 8, cw - 16, ch - 16);
      if (guide) portrait(guide, X - cw / 2 + 114, cardY, mobile ? 76 : 68, gold);
      const tx = guide ? X + 78 : X;
      const maxW = guide ? cw - 248 : cw - 72;
      line(s.headline || '在他眼里，汉字只是【一堆无意义形状】', cardY - 30, 44, maxW, paper, tx);
      line(s.sub || '拆成笔画 → 匹配编号 → 吐出指定纸条', cardY + 36, 33, maxW, gold, tx);
      if (s.caption) caption();
    }

    function rules() {
      heading(s.step || 'ACT 02  //  符号操控 ≠ 真正理解');
      const guide = s.guide_src || s.src;
      const x = !mobile && guide ? X+194 : X;
      const w = mobile ? 870 : 1090;
      portrait(guide, mobile ? X : 330, H*(mobile ? .297 : .514), mobile ? 92 : 183);
      const rows = s.rules || ['若见「月」→ 查卷三 · 返「思乡」', '若见「痛」→ 查卷九 · 返「安慰」', '全程无需懂得【任何一个字的意思】'];
      const activeIdx = Math.min(rows.length - 1, Math.floor(p * rows.length));
      rows.slice(0, 3).forEach((rule, i) => {
        const y = H*(mobile ? (guide ? .43 : .325) : .306)+i*(mobile ? (guide ? 191 : 286) : 215);
        const u = wave(p, i*.22, i*.22+.18);
        const isCurrent = i === activeIdx;
        glow(x, y, w*.74, isCurrent ? 210 + beat*24 : 152, isCurrent ? '#ffbe5599' : '#e09b3e44');
        rect(x-w*.58, y+60, w*1.16, 37, grad(0, y+60, 0, 37, '#e09b3e', '#732e17', '#150805'));
        c.save();
        c.translate(x, y);
        const popY = isCurrent ? (1 + 0.025 * beat) : 1;
        c.scale(1, (.1+.9*u+.063*Math.sin(Math.PI*u)) * popY);
        slip(rule, 0, 0, w, 143, u>.85);
        if (isCurrent && u > .85) {
          // Moving golden light-sweep across the active parchment rule
          const sweepX = ((t * 2.2) % 1.4 - 0.7) * w;
          const sw = grad(sweepX - 90, 0, 180, 0, 'transparent', '#fff6cf55', 'transparent');
          rect(-w/2, -71, w, 142, sw);
        }
        c.restore();
      });
      caption();
    }

    function focusCard() {
      const cool = s.tone === 'cool' || s.tone === 'blue';
      const rim = cool ? '#8ED8FF' : gold;
      heading(s.eyebrow || (cool ? '2026  ·  MODERN LLM' : '1980  ·  JOHN SEARLE'));

      const cardY = H * (mobile ? .475 : .51);
      const cw = mobile ? 864 : 1220, ch = mobile ? 660 : 540;
      const enter = wave(p, 0, 0.22);
      const slideY = (1 - enter) * 28;

      if (cool) {
        // Pulsing neural constellation peeking vibrantly around the modern LLM card
        const nodes = [];
        for (let i = 0; i < 16; i++) {
          const ang = (i / 16) * tau + t * 0.25;
          const radX = (mobile ? 415 : 540) + 34 * Math.sin(i * 3 + t * 1.6);
          const radY = (mobile ? 430 : 370) + 28 * Math.cos(i * 2 + t * 1.3);
          nodes.push([X + Math.cos(ang) * radX, cardY + Math.sin(ang) * radY]);
        }
        c.save();
        for (let i = 0; i < nodes.length; i++) {
          for (let j = i + 1; j < nodes.length; j++) {
            if ((i + j) % 3 === 0) path([nodes[i], nodes[j]], '#78d2ff44', 1.8);
          }
        }
        nodes.forEach(([nx, ny], i) => {
          glow(nx, ny, 30 + beat * 12, 30 + beat * 12, i % 2 ? '#78d2ff99' : '#f5c76b88');
          rect(nx - 4, ny - 4, 8, 8, i % 2 ? '#c4ecff' : gold);
        });
        c.restore();
      } else {
        // Rotating antique brass halo behind 1980 Searle thesis
        gate(cardY, mobile ? 390 : 340);
      }

      c.save();
      c.translate(X, cardY + slideY);
      const scale = 0.96 + 0.04 * enter + 0.008 * beat;
      c.scale(scale, scale);
      glow(0, 0, cw * .72, ch * .82, cool ? '#4c96d688' : '#df8f3899');
      rect(-cw/2, -ch/2, cw, ch, grad(-cw/2, -ch/2, cw, ch,
        ...(cool ? ['#0e1d2e', '#1e354d', '#0b1623'] : ['#b98042', '#f7e7c2', '#d7aa6c'])));
      c.strokeStyle = cool ? rim : '#7a441e';
      c.lineWidth = 3;
      c.strokeRect(-cw/2 + 14, -ch/2 + 14, cw - 28, ch - 28);

      const portraitSrc = s.guide_src || s.src || cast[0];
      if (portraitSrc) {
        portrait(portraitSrc, 0, -ch * .21, mobile ? 114 : 96, rim);
      }
      const badgeText = s.year_tag || (cool ? '2026 · 万亿参数时代' : '1980 · 思想实验原典');
      const bw = 390;
      rect(-bw/2, ch * .02 - 24, bw, 48, cool ? '#163452' : '#8a2319');
      c.strokeStyle = rim;
      c.lineWidth = 2;
      c.strokeRect(-bw/2 + 4, ch * .02 - 20, bw - 8, 40);
      line(badgeText, ch * .02, 29, bw - 26, cool ? '#c7eeff' : '#ffe4a8', 0);

      line(s.title || (cool ? '现代大模型 (2026)' : '约翰·塞尔 (1980)'), ch * .145, 56, cw - 72, cool ? rim : '#88271a', 0);
      const quotes = String(s.quote || '').split('\n').slice(0, 3);
      quotes.forEach((qline, idx) => {
        const qAlpha = idx === 0 ? 1 : wave(p, 0.12 + idx * 0.16, 0.30 + idx * 0.16);
        c.save();
        c.globalAlpha = 0.25 + 0.75 * qAlpha;
        drawHighlightedLine(c, qline, 0, ch * .275 + idx * 62, 45, cw - 76,
          cool ? paper : ink, cool ? gold : red);
        c.restore();
      });
      c.restore();
      caption();
    }

    function paradox() {
      heading(s.eyebrow || 'THE PARADOX  ·  2026');
      const pivot = H*(mobile ? .46 : .5);
      const tiltWave = Math.sin(p * Math.PI * 2.4 + t * 1.4);
      const drift = 16 * tiltWave + 6 * beat;
      const half = mobile ? 366 : 451;
      const beamY = mobile ? pivot : 213;
      glow(X, beamY, half, 110 + beat * 24, '#efa84785');
      path([[X-half, beamY-drift], [X+half, beamY+drift]], gold, 5);
      path([[X, beamY-25], [X+17, beamY], [X, beamY+25], [X-17, beamY]], gold);
      for (const d of [-1, 1]) {
        const a = X+d*half, b = beamY+d*drift;
        path([[a-46, b+65], [a, b], [a+46, b+65]], gold, 2);
        path([[a-58, b+65], [a+58, b+65], [a+30, b+76], [a-30, b+76]], gold);
      }
      // Energy spark arc pulsing at the fulcrum
      for (let k = 0; k < 10; k++) {
        const ang = k * (tau / 10) + t * 2.6;
        const rad = 28 + 18 * beat + (k % 2) * 14;
        rect(X + Math.cos(ang) * rad - 2, beamY + Math.sin(ang) * rad - 2, 4, 4, k % 2 ? '#9be0ff' : gold);
      }
      [s.left_card || {title : '约翰·塞尔 (1980)', quote : '语法永远不等于语义\n查字典的人不懂中文'},
       s.right_card || {title : '现代大模型 (2026)', quote : '当规则书扩展到万亿参数\n『理解』本身是不是一种涌现？'}].forEach((card, i) => {
        const d = i*2-1;
        const slideIn = wave(p, i * 0.08, 0.24 + i * 0.08);
        const x = mobile ? X : X+d*half;
        const y = (mobile ? pivot+d*245 : 569)+d*drift + d*(1-slideIn)*26;
        const w = mobile ? 868 : 825, h = mobile ? 338 : 485;
        const rim = i ? '#afdaed' : gold;
        const activeSide = (i === 0 && tiltWave < 0) || (i === 1 && tiltWave >= 0);
        glow(x, y, w*.74, h*.92, i ? (activeSide ? '#78b4f0b0' : '#6187b775') : (activeSide ? '#eb9b3dc0' : '#d2823285'));
        rect(x-w/2, y-h/2, w, h, grad(x-w/2, y, w, 0, ...(i ? ['#122130', '#263948', '#101a22']:['#bd8647', '#f6e6bf', '#dfb678'])));
        c.strokeStyle = i ? rim : '#804b24';
        c.lineWidth = activeSide ? 3.5 : 2;
        c.strokeRect(x-w/2+12, y-h/2+12, w-24, h-24);
        const key = cast[i];
        const tx = x+(mobile && key ? 113 : 0);
        portrait(key, mobile ? x-313 : x, mobile ? y : y-131, mobile ? 98 : 75, rim);
        const max = mobile && key ? 602 : w-65;
        const base = y+(!mobile && key ? 81 : 0);
        line(card.title, base-85, 47, max, i ? rim : '#88271a', tx);
        String(card.quote || '').split('\n').slice(0, 3).forEach((v, j) =>
          drawHighlightedLine(c, v, tx, base-7+j*56, 43, max, i ? paper : ink, i ? gold : red));
      });
      caption();
    }


    function reflection(outro) {
      const bloom = outro ? 1 : (0.55 + 0.45 * wave(p, 0.15, 0.65));
      const y = H*(mobile ? .326 : .267)+11*Math.sin(1.9*t);
      glow(X, y, 480 * bloom + beat * 35, 510 * bloom + beat * 35, '#d36b1866');
      glow(X, y, 168+beat*18, 214+beat*18, '#f9a531c0');
      rect(X-1, 0, 2, y+163, '#966334');
      rect(X-5, y+116, 10, 57, red);
      c.save();
      c.translate(X, y);
      c.rotate(Math.sin(1.4 * t) * 0.04);
      c.beginPath();
      c.ellipse(0, 0, 69, 94, 0, 0, tau);
      c.clip();
      rect(-70, -95, 140, 190, grad(-70, 0, 140, 0, '#b44018', '#ffc660', '#fffacf', '#ffc660', '#b44018'));
      for (let j=-90;j<=90;j+=10) rect(-70, j, 140, 2, '#a253254d');
      c.beginPath();
      c.ellipse(0, 0, 39, 96, 0, 0, tau);
      c.strokeStyle = '#a3391288';
      c.stroke();
      for (const k of [-1, 1]) rect(-60, k*78-8, 120, 16, ink);
      c.restore();
      if (outro) {
        line(s.title || '关注我 · 下一幕继续', H*.503, 86);
        line(s.sub || 'AI 时代思想实验', H*.582, 49, W*.8, gold);
        (s.credits || []).slice(0, 2).forEach((v, i) => line(v, H*(mobile ? .679 : .752)+i*59, 34, W*.8, paper, X, 400));
      } else {
        heading(s.eyebrow || 'OPEN QUESTION', mobile ? .201 : .076);
        const lines = s.lines || ['如果它能安慰你的失眠、写出你的心事——', '它到底是真的【懂你】，', '还是人类自己，也只是一间更复杂的【中文屋】？'];
        const thresholds = [0, 0.22, 0.50];
        lines.slice(0, 3).forEach((v, i) => {
          const rev = i === 0 ? 1 : wave(p, thresholds[i], thresholds[i] + 0.16);
          if (rev <= 0.01) return;
          c.save();
          c.globalAlpha = rev;
          const dy = (1 - rev) * 26;
          line(v, H*(mobile ? .475 : .465)+i*(mobile ? 139 : 119) + dy, i===1 ? 76 : 56);
          c.restore();
        });
        const footRev = wave(p, 0.70, 0.86);
        if (s.footer && footRev > 0.01) {
          c.save();
          c.globalAlpha = footRev;
          line(s.footer, H*(mobile ? .737 : .88) + (1 - footRev) * 16, 37, W*.8, gold);
          c.restore();
        }
      }
    }

    c.save();
    backdrop();
    // Dust follows closed, time-indexed trajectories so seeks and workers agree.
    for (let i=1;i<=186;i++) {
      const x = (i*.618034%1)*W+16*Math.sin(t+i);
      const y = ((i*.41327+1-(t*(8+i%23)/H)%1)%1)*H;
      const r = 1.7+1.45*Math.sin(i*13+t);
      rect(x, y, r, r*1.35, '#f5c76b99');
    }
    switch (s.layout) {
      case 'chinese_room_poster':
      case 'room_hook': opening(); break;
      case 'slot_exchange': exchange(); break;
      case 'symbol_stream': symbolStream(); break;
      case 'rulebook_wall': rules(); break;
      case 'focus_card': focusCard(); break;
      case 'mirror_paradox': paradox(); break;
      case 'quiet_question': reflection(false); break;
      case 'room_outro': reflection(true); break;
    }
    c.restore();
  }
  global.CineChineseRoom = { render, pulse, drawHighlightedLine };
})(window);

