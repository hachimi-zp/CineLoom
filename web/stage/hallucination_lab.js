// Glitch Polygraph • instrument coordinates are independent of output resolution.
(function (global) {
  'use strict';
  const lime = '#B8FF4A', red = '#FF3358', gold = '#FFB020';
  const white = '#F4F7FA', steel = '#94A7BA', ink = '#0A0F14', panel = '#121A22';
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

  function drawHighlightedLine(ctx, text, x, y, size, maxW, color = white, accent = lime) {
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
    const beat = pulse(t);
    const text = (...args) => drawHighlightedLine(ctx, ...args);
    function box(x,y,w,h,fill,stroke,r=14) {
      ctx.beginPath();
      ctx.roundRect(x,y,w,h,r);
      ctx.fillStyle = fill;
      ctx.fill();
      if (stroke) {
        ctx.lineWidth = 2;
        ctx.strokeStyle = stroke;
        ctx.stroke();
      }
    }
    function line(points,color,width=3) {
      ctx.beginPath();
      points.forEach(([x,y],i) => i ? ctx.lineTo(x,y) : ctx.moveTo(x,y));
      ctx.strokeStyle = color;
      ctx.lineWidth = width;
      ctx.stroke();
    }
    function pill(s,x,y,w,h,c,solid=false) {
      box(x-w/2,y-h/2,w,h,solid ? c : ink,c,h/2);
      text(s,x,y,h*.55,w-32,solid ? ink : c);
    }
    function trace(y,amp,c,noise=1,x=-120,w=1120) {
      ctx.save();
      ctx.shadowColor = c;
      ctx.shadowBlur = 10 + beat*10;
      const pts = [];
      for (let i=0; i<=w; i+=2) {
        const z = (i + t*185) % 257;
        const peak = (a,b) => Math.max(0,1-Math.abs(z-a)/b);
        const v = peak(84,13)-peak(104,10)*.46+peak(133,18)*.24;
        pts.push([x+i,y-amp*(v*(.8+beat*.25)+noise*.08*Math.sin(z*.75)*Math.cos(z*.21))]);
      }
      line(pts,c,4);
      ctx.restore();
    }

    ctx.save();
    const bg = ctx.createRadialGradient(W*.5,H*.46,0,W*.5,H*.46,H*.74);
    bg.addColorStop(0,'#192934');
    bg.addColorStop(1,ink);
    ctx.fillStyle = bg;
    ctx.fillRect(0,0,W,H);
    for (let y=0;y<H;y+=4) line([[0,y],[W,y]],'#00000022',1);
    for (let x=0;x<W;x+=54) line([[x,0],[x,H]],lime+'12',1);
    for (let y=0;y<H;y+=54) line([[0,y],[W,y]],lime+'12',1);

    // Mobile content fits 880 × 1160 units. Reserve a separate rail for timed subtitles.
    const subs = global.__CINELOOM_CONFIG?.subtitles?.length;
    const height = poster ? 1400 : wide ? 800 : 1160;
    const width = poster ? 1000 : wide ? 1520 : 880;
    const span = poster ? 1 : wide ? .86 : subs ? .55 : .62;
    const k = Math.min(W*(poster ? 1 : wide ? .94 : .83)/width,H*span/height);
    const mid = poster ? .5 : wide ? .47 : .157 + span/2;
    ctx.translate(W/2-k*width/2,H*mid-k*height/2);
    ctx.scale(k,k);
    ctx.lineJoin = 'round';
    const center = width/2;

    function portraits(cast,x,y,w,h) {
      const members = (cast || []).slice(0,4);
      const slot = w/members.length;
      members.forEach(({src,name,accent},i) => {
        const img = src && getImage(src);
        if (!img?.naturalWidth) return;
        const c = accent || [lime,gold,red,steel][i];
        const cx = x + slot*(i+.5);
        const frame = Math.min(slot-10,h*1.65);
        ctx.save();
        box(cx-frame/2,y,frame,h,ink,c+'77',20);
        ctx.clip();
        const glow = ctx.createLinearGradient(0,y,0,y+h);
        glow.addColorStop(0,c+'38');
        glow.addColorStop(1,ink);
        ctx.fillStyle = glow;
        ctx.fillRect(cx-frame/2,y,frame,h);
        const action = img.naturalWidth > img.naturalHeight;
        const ih = (action ? h*.98 : h*1.82)*(1+.009*beat);
        const iw = ih*img.naturalWidth/img.naturalHeight;
        ctx.drawImage(img,cx-iw/2,y+h*.018,iw,ih);
        const fade = ctx.createLinearGradient(0,y+h*.58,0,y+h*.99);
        fade.addColorStop(0,ink+'00');
        fade.addColorStop(1,ink);
        ctx.fillStyle = fade;
        ctx.fillRect(cx-frame/2,y,frame,h);
        if (name) text(name,cx,y+h-26,29,frame-16,c);
        ctx.restore();
      });
    }

    function meters(y,w) {
      const left = d.left_meter || {}, right = d.right_meter || {};
      [left,right].forEach((m,i) => {
        const c = m.color || (i ? red : lime);
        const x = (i+.5)*w/2;
        const bw = w/2-22;
        box(x-bw/2,y,bw,210,ink+'F2',c,20);
        text(m.label || (i ? (poster?'事实':'事实准确') : (poster?'自信':'语气自信')),x,y+42,40,bw-36,c);
        text(m.value ?? (i ? (poster?'0%':'0.0%') : (poster?'99%':'99.4%')),x,y+132,poster?145:124,bw-34,c);
        for(let j=0;j<28;j++) box(x-bw*.43+j*bw*.031,y+191,6,9,j<(i?1:27)?c:'#354350',null,1);
      });
    }

    function hook() {
      pill(d.eyebrow || 'AI POLYGRAPH // 幻觉测谎仪',440,44,550,58,lime);
      text(d.title || '为什么 AI 总爱',440,151,94,850);
      text(d.headline || '【一本正经胡说八道】？',440,265,104,858,white,gold);
      trace(392,74,lime);
      trace(645,84,red);
      meters(386,880);
      text(d.fake_quote || '“林黛玉倒拔垂杨柳，出自红楼梦第三回……”',440,734,42,848);
      ctx.save();
      ctx.translate(440,648);
      ctx.rotate(-.055);
      ctx.shadowColor = red;
      ctx.shadowBlur = beat*26;
      pill('HALLUCINATION // 幻觉',0,0,430,57,red,true);
      ctx.restore();
    }

    function gauge(x,value,c,label) {
      ctx.save();
      ctx.translate(x,370);
      const angle = Math.PI*(1+clamp(value/100));
      for(let i=0;i<=60;i++) {
        const a = Math.PI*(1+i/60);
        const at = r => [Math.cos(a)*r,Math.sin(a)*r];
        line([at(i%5?164:151),at(182)],a<=angle?c:'#43505C',i%5?4:7);
      }
      line([[0,0],[138*Math.cos(angle),138*Math.sin(angle)]],c,7);
      box(-17,-17,34,34,c,null,17);
      text(Math.round(value)+'%',0,78,90,350,c);
      text(label,0,156,39,380);
      ctx.restore();
    }

    function autopsy() {
      gauge(220,(d.confidence ?? 99)*ease(p/.4),lime,'语气自信');
      const drop = ease((p-.18)/.21);
      gauge(660+Math.sin(t*75)*drop*4,96+((d.truth ?? 0)-96)*drop,red,'事实准确');
      box(16,577,848,184,panel,steel);
      text(d.claim || 'AI 回答：某文献 2019 年发表于 Nature…',440,623,42,810);
      if (p >= .32) {
        ctx.save();
        ctx.translate(440,711);
        ctx.rotate(-.062);
        const s = 1.22-.22*ease((p-.32)/.06);
        ctx.scale(s,s);
        box(-290,-36,580,72,ink,red,4);
        text(d.verdict_stamp || '查无此文 · 100% 编造',0,0,48,548,red);
        ctx.restore();
      }
    }

    function tokens() {
      const options = (d.candidates?.length ? d.candidates :
        [{word:'垂杨柳',prob:84,fluent:true},{word:'不知道',prob:3}]).slice().sort(
          (a,b) => Number(!!b.fluent)-Number(!!a.fluent) || b.prob-a.prob);
      text(d.prefix || '林黛玉倒拔',440,191,82,832);
      const shift = (1-ease(p/.42))*530;
      for(let i=0;i<25;i++) {
        const x = 14+(i*34+shift)%850;
        line([[x,288],[x+9,272]],steel,5);
        line([[x,480],[x+9,464]],steel,5);
      }
      const count = Math.min(3,options.length), slot = 852/count;
      const offset = Math.floor(shift/60);
      for (let i=0;i<count;i++) {
        const o = options[(i+offset)%options.length];
        const x = 14+slot*(i+.5);
        const locked = i===0 && shift<1;
        box(x-slot/2+6,310,slot-12,134,locked?lime:panel,locked?lime:steel);
        text(o.word+'  '+o.prob+'%',x,377+shift%60*.36,57,slot-38,locked?ink:steel);
      }
      const gap = 14+beat*9;
      for(const side of [-1,1]) {
        const x = 440+side*(gap+50);
        line([[x,565],[440+side*264,565]],gold,6);
        box(x-30,535,60,60,gold,null,8);
        for(const y of [553,577]) line([[x,y],[x-side*48,y]],gold,7);
      }
      line([[452,515],[428,561],[452,559],[431,610]],red,7);
      text('FACT DB  ×  OFFLINE',440,654,39,800,red);
      text(d.truth_status || '事实核验库：未连接 ✗',440,721,46,820,gold);
    }

    function compression() {
      text(d.source_label || '100 TB 人类文本',200,202,43,375);
      text(d.compressed_label || '几十 GB 浮点权重',680,202,43,375,gold);
      for(let j=0;j<9;j++) {
        const y = 269+j*28;
        line([[302,y],[440,381],[568,381+(j-4)*14]],lime+'66',2);
        const u = (t*1.6+j*.17)%1;
        box(302+138*u,y+(381-y)*u,8,5,lime,null,1);
        for(let i=0;i<12;i++) {
          const x = 35+i*22;
          box(x,y,17,21,(i+j)%3?steel:white,null,2);
          line([[x+4,y+5],[x+12,y+5]],ink,2);
        }
      }
      ctx.save();
      ctx.shadowBlur = 24+beat*22;
      ctx.shadowColor = lime;
      ctx.beginPath();
      ctx.ellipse(440,381,29,144,0,0,Math.PI*2);
      ctx.fillStyle = lime+'77';
      ctx.fill();
      ctx.strokeStyle = lime;
      ctx.lineWidth = 5;
      ctx.stroke();
      ctx.restore();
      for(let j=0;j<5;j++) {
        const dx = Math.sin(j+Math.floor(t*13))*beat*18;
        for(let i=0;i<6;i++) {
          const c = (i*7+j*3)%5;
          box(557+i*45+dx,281+j*43,37,36,[red,steel,gold,'#536573',lime][c],null,6);
        }
      }
      const chips = (d.glitch_chips || ['年份串台','作者张冠李戴','论文标题现编']).slice(0,4);
      chips.forEach((s,i) => {
        const u = ease((p-.055*i)/.12);
        ctx.save();
        ctx.globalAlpha = u;
        const x = chips.length===3 && i===2 ? 440 : 228+(i%2)*424;
        pill(s,x,605+Math.floor(i/2)*94+22*(1-u),392,68,red);
        ctx.restore();
      });
    }

    function shields() {
      const items = d.shields || [{title:'开启联网搜索 RAG'},{title:'强制给出处与推理链'},{title:'多模型交叉复核'}];
      items.slice(0,3).forEach((item,i) => {
        const y = 207+i*165;
        const active = p >= .08+i*.26;
        const c = active ? lime : steel;
        box(20,y-70,840,140,active?'#192A21':panel,c);
        line([[60,y-45],[144,y-45],[140,y+18],[102,y+48],[64,y+18],[60,y-45]],c,5);
        text(item.num || '0'+(i+1),102,y-5,39,68,c);
        text(item.title,494,y-(item.desc?24:0),49,653,active?white:steel);
        if (item.desc) text(item.desc,494,y+33,31,650,steel);
      });
      const done = p>=.6;
      trace(698,done?23:96,done?lime:red,done?0:1);
      pill(done?(d.status_text || 'FACT VERIFIED ✓'):'VERIFYING …',440,688,440,67,done?lime:gold,true);
    }

    function outro() {
      const y = height*(wide ? .48 : .54);
      trace(y,38,lime,0,center-420,840);
      text(d.title || '关注我 · 下一幕继续',center,y-139,83,844);
      text(d.sub || 'AI 原理极速拆解',center,y+88,52,825,gold);
      (d.credits || []).slice(0,2).forEach((s,i) => text(s,center,y+174+i*50,32,836,steel));
    }

    if (poster) {
      trace(322,107,red,1,-100,1200);
      trace(328,85,lime,1,-100,1200);
      meters(46,1000);
      text(d.title || '为什么 AI 总爱',500,456,130,964);
      text(d.subtitle || '【一本正经胡说八道】？',500,605,136,968,white,gold);
      portraits(d.cast,0,722,1000,484);
      pill(d.badge || 'AI POLYGRAPH // 幻觉测谎仪',500,1302,870,100,gold,true);
    } else if (d.layout === 'lab_outro') {
      outro();
    } else {
      const steps = {
        confidence_gauge: ['PHENOMENON // 幻觉现场',autopsy],
        next_token_trap: ['CAUSE 01 // 概率接龙陷阱',tokens],
        memory_blur: ['CAUSE 02 // 权重有损压缩',compression],
        antidote_shield: ['ANTIDOTE // 3 招反制幻觉',shields],
      };
      const step = steps[d.layout];
      if (step) {
        line([[14,54],[90,54]],lime,7);
        line([[790,54],[866,54]],lime,7);
        text(d.step || step[0],440,54,47,660,lime);
        step[1]();
      } else hook();

      const group = !step || d.layout === 'antidote_shield';
      const cast = group && d.cast?.length ? d.cast : [{src:d.guide_src || d.src}];
      const cap = d.caption;
      if (wide) {
        const many = cast.length>2;
        const top = cap ? 70 : 110;
        portraits(cast.slice(0,many?2:cast.length),932,top,588,many?278:552);
        if (many) portraits(cast.slice(2,4),932,top+290,588,278);
      } else {
        portraits(cast,6,801,868,cap?245:337);
      }
      if (cap) text(cap,wide?1226:440,wide?716:1106,52,wide?580:850,white,gold);
    }
    ctx.restore();
  }

  global.CineHallucinationLab = { render, pulse, drawHighlightedLine };
})(window);
