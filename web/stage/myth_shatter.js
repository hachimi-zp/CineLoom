/* Crimson Verdict — all motion is a function of timeline time and scene progress. */
(function (global) {
  'use strict';
  const C = global.CineCore;
  const ink = '#0E0C0B', paper = '#F3ECE1', edge = '#D8CCB8', red = '#E5382B';
  const gold = '#F2BA49', honey = '#F5C76B', tau = 2 * Math.PI;
  const sans = 'Arial, "Microsoft YaHei", "PingFang SC", sans-serif';
  const serif = 'Georgia, "Songti SC", SimSun, serif';
  const mono = 'Consolas, monospace';
  const unit = x => Math.max(0, Math.min(1, x));
  const ramp = (x, a, b) => C.easeOut((x - a) / (b - a));
  function noise(i) {
    const n = Math.imul(i + 73, 0x45d9f3b);
    return (Math.imul(n ^ (n >>> 16), 0x45d9f3b) >>> 0) / 4294967296;
  }

  function pulse(t) {
    const { beats, bpm } = global.__CINELOOM_CONFIG || {};
    if (beats?.length) {
      let lo = 0, hi = beats.length;
      while (lo < hi) {
        const mid = (lo + hi) >>> 1;
        if (beats[mid] <= t) lo = mid + 1;
        else hi = mid;
      }
      return lo ? Math.exp(-9 * (t - beats[lo - 1])) : 0;
    }
    return bpm > 0 ? Math.exp(-9 * (t % (60 / bpm))) : 0;
  }

  // Static stock is cached per worker. No accumulated frames or random state.
  let stock;
  function backdrop(w, h, quiet) {
    if (stock?.width === w && stock.height === h && stock.quiet === quiet) return stock;
    stock = document.createElement('canvas');
    stock.width = w;
    stock.height = h;
    stock.quiet = quiet;
    const c = stock.getContext('2d');
    const g = c.createRadialGradient(w*.5, h*.42, 0, w*.5, h*.42, Math.max(w,h)*.62);
    g.addColorStop(0, quiet ? '#241B14' : '#36241B');
    g.addColorStop(.58, quiet ? '#100D10' : '#1A1513');
    g.addColorStop(1, quiet ? '#0B0A0D' : ink);
    c.fillStyle = g;
    c.fillRect(0, 0, w, h);
    const pixels = c.getImageData(0, 0, w, h);
    for (let i = 0; i < pixels.data.length; i += 4) {
      const d = (noise(i) - .5) * (quiet ? 6 : 15);
      for (let k = 0; k < 3; k++) pixels.data[i+k] += d;
    }
    c.putImageData(pixels, 0, 0);
    if (!quiet) {
      c.fillStyle = '#F3ECE109';
      for (let i = 1; i < 12; i++) c.fillRect(Math.round(w*i/12), 0, 1, h);
      c.strokeStyle = '#D8CCB842';
      c.strokeRect(36.5, 36.5, w-73, h-73);
      for (let i = 0; i < 4; i++) {
        c.fillStyle = i % 2 ? gold : red;
        c.fillRect(i < 2 ? 36 : w-96, i % 2 ? h-39 : 35, 60, 4);
      }
    }
    return stock;
  }

  function render(ctx, comp, t, p, getImage) {
    const cfg = comp.shatter_stage;
    const { W, H } = C, tall = H > W, X = W/2;
    const posterMode = cfg.layout === 'shatter_poster', feed = tall && !posterMode;
    const beat = pulse(t), quiet = cfg.layout === 'human_spark';
    const cast = cfg.cast || [];
    ctx.save();
    ctx.drawImage(backdrop(W, H, quiet), 0, 0);
    ctx.textAlign = 'left';
    ctx.textBaseline = 'middle';

    function drawHighlightedLine(value, x, y, size, maxW = C.W * (feed ? 0.84 : 0.88),
                                 color = paper, accent = gold, face = sans, weight = 900) {
      if (value == null || value === '') return;
      const parts = String(value).split(/【([^】]*)】/g);
      ctx.save();
      ctx.font = weight + ' ' + size + 'px ' + face;
      const widths = parts.map(s => ctx.measureText(s).width);
      const width = widths.reduce((a,b) => a+b, 0);
      const scale = Math.min(1, maxW / (width || 1), (feed ? .84 : .88)*W / (width || 1));
      ctx.translate(x, y);
      ctx.scale(scale, scale);
      let left = -width/2;
      parts.forEach((s,i) => {
        ctx.fillStyle = i%2 ? accent : color;
        ctx.fillText(s, left, 0);
        left += widths[i];
      });
      ctx.restore();
    }
    const text = drawHighlightedLine;
    function rect(x,y,w,h,color) {
      ctx.fillStyle = color;
      ctx.fillRect(x,y,w,h);
    }
    function path(points, color, width = 0) {
      ctx.beginPath();
      points.forEach(([x,y],i) => i ? ctx.lineTo(x,y) : ctx.moveTo(x,y));
      if (width) {
        ctx.strokeStyle = color;
        ctx.lineWidth = width;
        ctx.stroke();
      } else {
        ctx.fillStyle = color;
        ctx.fill();
      }
    }
    function circle(x,y,r,color,width = 0) {
      ctx.beginPath();
      ctx.arc(x,y,r,0,tau);
      ctx.fillStyle = ctx.strokeStyle = color;
      ctx.lineWidth = width || 1;
      width ? ctx.stroke() : ctx.fill();
    }
    function glow(x,y,r,color) {
      const g = ctx.createRadialGradient(x,y,0,x,y,r);
      g.addColorStop(0,color);
      g.addColorStop(1,'transparent');
      rect(x-r,y-r,r*2,r*2,g);
    }
    function stamp(label,x,y,w,h,angle) {
      ctx.save();
      ctx.translate(x,y);
      ctx.rotate(angle);
      ctx.strokeStyle = red;
      for (const inset of [0,8]) {
        ctx.lineWidth = inset ? 2 : 6;
        ctx.strokeRect(-w/2+inset,-h/2+inset,w-2*inset,h-2*inset);
      }
      text(label,0,0,h*.69,w-36,red,red,mono);
      for (let i=0;i<180;i++) rect((noise(i)-.5)*w,(noise(i+211)-.5)*h,5,2,'#29130C55');
      ctx.restore();
    }
    function slash(x,y,w,h,k=1,jagged=false) {
      if (k<=0) return;
      const pts = [[x-w/2,y+h/2]];
      for (let i=1;i<=24;i++) {
        const u = k*i/24;
        pts.push([x+w*(u-.5),y+h*(.5-u)+(jagged ? 18*(noise(i)-.5) : 0)]);
      }
      ctx.save();
      ctx.shadowColor = red;
      ctx.shadowBlur = 22+beat*9;
      path(pts,red,Math.min(24,w*.055));
      ctx.shadowBlur = 0;
      path(pts,'#FFE0C8',Math.min(4,w*.01));
      ctx.restore();
    }
    function shards(x,y,r,k,count) {
      if (k<=0 || k>=1) return;
      ctx.save();
      ctx.globalAlpha *= (1-k*k);
      for (let i=0;i<count;i++) {
        const angle = noise(i+211)*tau;
        const d = r*(.15+.95*noise(i))*Math.sqrt(k);
        const s = (4+noise(i+151)*29)*Math.min(1,r/400);
        ctx.save();
        ctx.translate(x+Math.cos(angle)*d,y+Math.sin(angle)*d*.74+r*k*k*.23);
        ctx.rotate(angle+k*9);
        path([[0,0],[s,-s*.5],[-s*.5,s*1.8]], [red,edge,gold,'#613429'][i%4]);
        path([[s,-s*.5],[-s*.5,s*1.8]],paper,1);
        ctx.restore();
      }
      ctx.restore();
    }
    function sheet(x,y,w,h) {
      const pts = [];
      for (const side of [-1,1]) {
        for (let i=0;i<=74;i++) pts.push([x+side*w*(.5-i/74), y+side*(h/2-noise(i+side*11)*11)]);
      }
      path(pts,paper);
      ctx.strokeStyle = edge;
      ctx.lineWidth = 3;
      ctx.strokeRect(x-w/2+16,y-h/2+18,w-32,h-36);
      for (let j=30;j<h-20;j+=12) rect(x-w/2+18,y-h/2+j,w-36,1,'#77634217');
    }

    // Each cutout has a private viewport. Crop only below the shoulders.
    function portraits(members,x,top,w,bottom,rings=false) {
      const people = members.filter(m => m?.src);
      if (!people.length) return;
      const slot = w/people.length;
      if (tall && people.length === 4 && bottom-top > slot*2.25) {
        const padding = (bottom-top-slot*2.25)/2;
        top += padding;
        bottom -= padding;
      }
      people.forEach((m,i) => {
        const img = getImage(m.src);
        if (!img?.naturalWidth) return;
        const cx = x+slot*(i+.5), color = m.accent || (i%2 ? gold : red);
        const label = m.name || m.role;
        const h = bottom-top-(label ? 54 : 0);
        const halfBody = img.naturalWidth > img.naturalHeight * 1.05;
        const width = halfBody
          ? Math.min(slot*1.04, h*1.58)
          : Math.min(slot*.99, h*1.18, img.naturalWidth*h*1.95/img.naturalHeight);
        const height = width*img.naturalHeight/img.naturalWidth;
        const dy = halfBody ? Math.max(top+4, top+h-height+6) : top+6+Math.max(0,(h-height)*.53);
        ctx.save();
        ctx.beginPath();
        ctx.rect(cx-slot/2,top,slot,h);
        ctx.clip();
        glow(cx,top+h*.53,Math.min(slot*.69,h*.69),i%2 ? '#D2883688' : '#D52F2888');
        for (let j=-9;j<=9;j++) {
          const dx = j*slot/19;
          path([[cx+dx,top+h*.96],[cx+dx,top+h*(.07+.22*noise(j+13))]],'#F3ECE117',1);
        }
        if (rings) {
          for (let j=0;j<4;j++) circle(cx,top+h*.43,slot*(.27+j*.09+.04*beat),'#FFC26165',2);
        }
        ctx.shadowColor = color;
        ctx.shadowBlur = 12+beat*7;
        ctx.drawImage(img,cx-width/2,dy,width,height);
        ctx.shadowBlur = 0;
        const fade = ctx.createLinearGradient(0,top+h*(halfBody ? .72 : .67),0,top+h);
        fade.addColorStop(0,'#0E0C0B00');
        fade.addColorStop(1,ink);
        rect(cx-slot/2,top,slot,h,fade);
        ctx.restore();
        if (label) {
          rect(cx-slot*.38,bottom-54,slot*.76,3,color);
          text([m.name,m.role].filter(Boolean).join(' / '),cx,bottom-26,26,slot*.85,paper,gold,mono);
        }
      });
    }

    function emblem(kind,x,y,r) {
      ctx.save();
      ctx.translate(x,y);
      ctx.scale(r/100,r/100);
      circle(0,0,99,'#E5382B66',2);
      circle(0,0,93,'#F2BA4944',1);
      switch (kind) {
        case 'go':
          for (let i=-9;i<=9;i++) {
            rect(i*7,-63,1,127,'#D8CCB877');
            rect(-63,i*7,127,1,'#D8CCB877');
          }
          glow(28,-35,32,red);
          circle(28,-35,8+beat*3,gold);
          text('37',28,-12,18,32,paper);
          break;
        case 'code':
          for (let i=0;i<6;i++) {
            const u = (i+t*2)%6;
            rect(-58,-47+u*16,10,5,gold);
            rect(-38,-47+u*16,25+noise(i)*58,5,i%2 ? red : paper);
          }
          rect(52,37,9,19,beat>.5 ? paper : gold);
          break;
        case 'vision':
          for (let i=0;i<8;i++) {
            ctx.rotate(tau/8);
            path([[24,0],[62,-42],[76,0],[50,32]],i%2 ? gold : red);
          }
          circle(0,0,15+beat*4,paper);
          break;
        case 'math':
          for (let i=0;i<3;i++) {
            ctx.rotate(tau/3);
            path([[0,-76],[66,38],[-66,38],[0,-76],[0,38]],gold,3);
          }
          circle(0,0,38,red,4);
          break;
        case 'lab':
          path([[-24,-62],[24,-62],[18,-56],[18,-10],[62,54],[-62,54],[-18,-10],[-18,-56],[-24,-62]],gold,5);
          path([[-22,12],[22,12],[45,45],[-45,45]],red);
          circle(0,-24,7,paper);
          break;
        case 'spark':
          for (let i=0;i<16;i++) {
            ctx.rotate(tau/16);
            path([[0,-80+i%2*31],[6,-10],[-6,-10]],i%2 ? red : gold);
          }
          break;
        default:
          path([[-54,54],[-26,10],[-19,-12],[-46,3],[-65,-13],[-29,-51],[-30,-77],
                [-7,-62],[23,-57],[49,-29],[56,12],[44,54]],gold);
          circle(-21,-37,5,ink);
          path([[29,-33],[41,-7],[34,26]],ink,5);
          rect(-61,61,115,9,red);
      }
      ctx.restore();
    }

    function hook() {
      const k = ramp(p,.25,.55);
      const tagsY = feed ? 635 : (tall ? 540 : 382);
      text(cfg.eyebrow,X,feed ? 305 : (tall ? 116 : 82),30,undefined,edge,gold,mono);
      text(cfg.title,X,feed ? 412 : (tall ? 265 : 185),feed ? 100 : 112);
      text(cfg.headline,X,feed ? 530 : (tall ? 414 : 296),feed ? 96 : 108,undefined,paper,red);
      for (let i=0;i<7;i++) {
        const x = X+(i-3)*(feed ? 108 : 116);
        const y = tagsY+28*(1-ramp(p,i*.023,.18+i*.023));
        path([[x-46,y-22],[x+36,y-22],[x+46,y-10],[x+46,y+22],[x-46,y+22]],red);
        text('0'+(i+1),x,y,32,84,paper,gold,mono);
      }
      if (k) {
        ctx.save();
        ctx.globalAlpha *= k;
        const shake = Math.sin(p*220)*6*(1-k);
        stamp(cfg.stamp || 'IMPOSSIBLE?',X+shake,(feed ? 775 : (tall ? 745 : 490))+shake,
              (feed ? 640 : (tall ? 710 : 536))*(1.12-.12*k),feed ? 114 : (tall ? 135 : 89),-.055);
        ctx.restore();
      }
      portraits(cast.slice(0,4),W*.06,(feed ? 900 : (tall ? 940 : 582))+30*(1-ramp(p,.1,.4)),W*.88,feed ? 1495 : H*.85);
      if (p<.22) {
        const door = X*(1-ramp(p,0,.22));
        for (const s of [-1,1]) {
          const x = s<0 ? door : W-door;
          rect(x,0,-s*X,H,'#211916');
          rect(x,0,-s*10,H,red);
          for (let j=0;j<12;j++) rect(x-s*40,100+j*H/14,-s*20,5,gold);
        }
      }
    }

    function clipping() {
      const d = p-(cfg.slash_at ?? .42);
      const split = ramp(d,0,.16);
      const w = W*(feed ? .82 : (tall ? .84 : .72)), h = feed ? 670 : (tall ? 790 : 650), y = H*.465;
      const impact = d<0 ? 0 : Math.exp(-32*d);
      ctx.save();
      ctx.translate(13*impact*Math.sin(213*d),10*impact*Math.sin(321*d));
      ctx.save();
      ctx.globalAlpha *= d < 0 ? 1 : ramp(d,.14,.21);
      text(cfg.index,X,H*(feed ? .158 : .082),34,W*.55,gold,red,mono);
      ctx.restore();
      if (split<1) {
        ctx.save();
        ctx.beginPath();
        ctx.rect(0,0,W,feed ? 1500 : H*.85);
        ctx.clip();
        for (const side of d < 0 ? [-1] : [-1,1]) {
          ctx.save();
          ctx.translate(X+side*w*.16*split,y+side*h*.32*split+55*(1-ramp(p,0,.2)));
          ctx.rotate(-.018-.035*(1-ramp(p,0,.18))+side*.15*split);
          ctx.globalAlpha *= 1-split;
          if (d>=0) {
            ctx.beginPath();
            ctx.moveTo(-w,h*.56);
            ctx.lineTo(w,-h*.56);
            ctx.lineTo(w,side*h);
            ctx.lineTo(-w,side*h);
            ctx.clip();
          }
          sheet(0,0,w,h);
          text(cfg.era,0,-h*.36,40,w*.84,ink,red,mono);
          rect(-w*.44,-h*.28,w*.88,5,ink);
          rect(-w*.44,-h*.26,w*.88,1,ink);
          text(cfg.myth,0,-h*.085,88,w*.87,ink,red,serif);
          text(cfg.authority,0,h*.096,38,w*.83,'#675248',red,serif,500);
          stamp(cfg.stamp_before || 'IMPOSSIBLE',0,h*.298,w*.49,102,-.09);
          ctx.restore();
        }
        ctx.restore();
      }
      shards(X,y,Math.max(W,H)*.7,d/.34,92);
      if (d>=.08) {
        ctx.save();
        const k = ramp(d,.08,.21);
        ctx.globalAlpha *= k;
        const actor = cfg.character || (cfg.src && {src:cfg.src});
        const cx = actor && !tall ? W*.31 : X, column = actor && !tall ? W*.49 : W*(feed ? .84 : .86);
        const r = feed ? 88 : (tall ? 95 : 119);
        const row = feed ? 485 : (tall ? 418 : 399);
        emblem(cfg.motif,cx-column*.355,row,r);
        text(cfg.year,cx+column*.132,row,(feed ? 236 : (tall ? 260 : 310))*(.75+.25*k),Math.min(870,column*.69),gold);
        rect(cx-column*.5,row+(feed ? 152 : 172),column,5,red);
        text(cfg.fact,cx,feed ? 730 : (tall ? 717 : 684),feed ? 76 : 82,column);
        text(cfg.sub,cx,feed ? 825 : (tall ? 824 : 798),feed ? 38 : 41,column,edge,gold,serif,500);
        if (actor) portraits([actor],feed ? W*.12 : (tall ? W*.17 : W*.59),feed ? 905 : (tall ? 923 : 158),
                             feed ? W*.76 : (tall ? W*.66 : W*.35),feed ? 1495 : H*.85,true);
        ctx.restore();
      }
      if (d>=0 && d<.16) {
        ctx.save();
        ctx.globalAlpha *= 1-unit((d-.05)/.11);
        slash(X,y,w*1.09,h*.61,ramp(d,0,.064));
        rect(-20,-20,W+40,H+40,'rgba(255,214,170,'+impact*.52+')');
        ctx.restore();
      }
      ctx.restore();
    }

    function duel() {
      const x = tall ? X : W*.285, w = tall ? W*(feed ? .84 : .84) : W*.45;
      const y = feed ? 415 : (tall ? 265 : 224);
      const center = tall ? X : W*.739, top = feed ? 965 : (tall ? 933 : 143);
      const width = W*(tall ? .88 : .425);
      const pBottom = feed ? 1495 : H*.85;
      shards(center,top+240,width*.78,(p-.08)/.49,74);
      text(cfg.index,x,H*(feed ? .158 : .081),32,w,gold,red,mono);
      sheet(x,y,w,feed ? 132 : 160);
      for (let i=0;i<5;i++) {
        const a = x+w*(noise(i+48)-.5)*.9, s = i%2 ? 1 : -1;
        path([[a,y+s*64],[a-19,y+s*48],[a-9,y+s*44],[a-33,y+s*26]],ink,3);
      }
      text(cfg.myth,x,y,feed ? 48 : 55,w*.92,ink,red,serif);
      slash(x,y,w*.97,feed ? 76 : 88,ramp(p,.045,.19),true);
      const k = ramp(p,.08,.34);
      ctx.save();
      ctx.globalAlpha *= k;
      text(cfg.year,x,y+(feed ? 175 : 220),feed ? 210 : 246,w,gold);
      text(cfg.fact,x,y+(feed ? 320 : 395),feed ? 68 : 75,w);
      text(cfg.sub,x,y+(feed ? 394 : 481),feed ? 35 : 38,w,edge,gold,serif,500);
      const metrics = (cfg.metrics || []).slice(0,3);
      metrics.forEach((m,i) => {
        const step = w/metrics.length, left = x-w/2+i*step;
        const my = y+(feed ? 446 : 542), mh = feed ? 60 : 68;
        rect(left+5,my,step-10,mh,'#43231C');
        rect(left+5,my,step-10,4,red);
        text(m,left+step/2,my+mh/2,feed ? 28 : 30,step-28);
      });
      glow(center,top+240,width*.62,'#C52B2188');
      portraits(cast.slice(0,2),center-width/2,top+90*(1-k),width,pBottom,true);
      ctx.restore();
      ctx.save();
      ctx.beginPath();
      ctx.rect(center-width/2,top,width,pBottom-top);
      ctx.clip();
      for (let i=0;i<22;i++) {
        const a = tau*i/22, r = width*(.23+.39*k+.09*noise(i));
        const ax = center+Math.cos(a)*r, ay = top+240+Math.sin(a)*r*.77;
        ctx.save();
        ctx.globalAlpha *= 1-k;
        path([[center,top+240],[ax,ay],[ax+90*Math.sin(a),ay-90*Math.cos(a)]],i%3 ? '#211B1B' : edge);
        path([[center,top+240],[ax,ay]],red,3);
        ctx.restore();
      }
      ctx.restore();
    }

    function walls() {
      text(cfg.headline,X,feed ? 320 : (tall ? 147 : 115),feed ? 76 : 85);
      text(cfg.sub,X,feed ? 408 : (tall ? 254 : 209),feed ? 33 : 36,undefined,edge,gold,serif,500);
      const step = W*(feed ? .84 : .88)/(tall ? 4 : 7), w = step-14, h = feed ? 204 : (tall ? 236 : 263);
      (cfg.walls || []).slice(0,7).forEach((item,i) => {
        const x = tall ? X+step*(i<4 ? i-1.5 : i-5) : X+step*(i-3);
        const y = feed ? (i<4 ? 565 : 805) : (tall ? (i<4 ? 449 : 731) : 421);
        const d = p-.05-i*.094;
        const k = ramp(d,0,.066), shock = Math.sin(k*Math.PI);
        ctx.save();
        ctx.translate(x,y+18*k);
        ctx.rotate(.067*shock);
        ctx.scale(1,1-.17*shock);
        rect(-w/2,-h/2,w,h,k ? '#39201B' : paper);
        rect(-w/2,-h/2,w,7,k ? red : edge);
        text(item.num,0,-h*.31,28,w*.85,k ? edge : ink,red,mono);
        text(item.label,0,-8,feed ? 38 : 43,w*.88,k ? paper : ink);
        if (k) {
          ctx.shadowColor = gold;
          ctx.shadowBlur = 9+shock*20;
        }
        text(item.year,0,h*.29,feed ? 56 : 66,w*.89,k ? gold : ink);
        ctx.shadowBlur = 0;
        slash(0,-12,w*.98,h*.48,k);
        ctx.restore();
        glow(x,y,step*.83,'rgba(229,56,43,'+shock*.53+')');
        shards(x,y,step,d/.19,21);
      });
      portraits(cast.slice(0,4),W*.06,feed ? 965 : (tall ? 976 : 616),W*.88,feed ? 1495 : H*.85);
    }

    function spark() {
      const y = H*(feed ? .43 : .42);
      text(cfg.eyebrow,X,H*(feed ? .185 : .112),30,undefined,honey,honey,mono,500);
      text(cfg.lead,X,H*(feed ? .285 : .246),62,undefined,paper,honey,serif);
      for (let i=0;i<98;i++) {
        const v = (noise(i+234)+t*.022)%1;
        circle(W*noise(i),H*(1-v),.6+noise(i+89)*1.9,'rgba(245,199,107,'+Math.sin(v*Math.PI)*.41+')');
      }
      const u = unit(p/.64), amp = 1+.085*Math.sin(t*4)+beat*.08;
      const pts = [];
      const bump = (a,b) => Math.exp(-Math.pow((a-b)*112,2));
      for (let i=0;i<=Math.floor(u*1000);i++) {
        const f = i/1000;
        const a = f% .25;
        const v = 13*bump(a,.048)-23*bump(a,.092)+100*bump(a,.107)-46*bump(a,.122)+22*bump(a,.175);
        pts.push([W*(.106+.788*f),y-v*amp]);
      }
      path(pts,honey,3);
      const [ex,ey] = pts[pts.length-1];
      glow(ex,ey,153*amp,'#FFAF3888');
      glow(ex,ey,39*amp,honey);
      circle(ex,ey,8*amp,paper);
      (cfg.lines || []).slice(0,3).forEach((line,i) => {
        ctx.save();
        ctx.globalAlpha *= ramp(p,.16+i*.1,.39+i*.1);
        text(line,X,H*((feed ? .555 : .564)+(feed ? .068 : .089)*i),feed ? 56 : 63,undefined,paper,honey,serif,600);
        ctx.restore();
      });
      text(cfg.footer,X,H*(feed ? .765 : .834),28,undefined,edge,honey,serif,400);
    }

    function poster() {
      text(cfg.eyebrow,X,105,37,undefined,edge,gold,mono);
      sheet(X,307,940,256);
      text(cfg.myth_banner,X,307,111,844,ink,red,serif);
      slash(X,307,953,149);
      text(cfg.title,X,557,110);
      text(cfg.subtitle,X,704,125,undefined,paper,red);
      portraits(cast.slice(0,4),52,815,W-104,1238);
      ctx.fillStyle = red;
      ctx.beginPath();
      ctx.roundRect(221,1270,638,91,46);
      ctx.fill();
      text(cfg.badge,X,1315,46,568);
    }

    function outro() {
      ctx.globalAlpha *= ramp(p,0,.2);
      text(cfg.title,X,H*(feed ? .37 : .37),feed ? 88 : 98,undefined,paper,gold,serif);
      rect(W*.34,H*(feed ? .455 : .466),W*.32,4,red);
      text(cfg.sub,X,H*(feed ? .525 : .55),42,undefined,gold);
      (cfg.credits || []).slice(0,2).forEach((line,i) =>
        text(line,X,H*((feed ? .655 : .708)+.052*i),28,undefined,edge,gold,mono,400));
    }

    const layouts = { verdict_hook: hook, clipping_slash: clipping, duel_shatter: duel,
      wall_collapse: walls, human_spark: spark, verdict_outro: outro, shatter_poster: poster };
    layouts[cfg.layout]?.();
    ctx.restore();
  }

  global.CineMythShatter = { render };
})(window);
