// Flight log. Altitude is a visual scale, in five ten-kilometre bands.
window.CineAgiLadder = (() => {
  const skies = [
    ['#285987','#ffa883','#fff5d9'], ['#004488','#36c6ef','#efffff'],
    ['#362c78','#ed6872','#ffdc86'], ['#0a144b','#5940ad','#fa99af'],
    ['#030826','#22205e','#ac73bc']
  ];
  const ink = '#091936', gold = '#ffdf84', white = '#fff';
  function render(ctx, comp, t, p, get) {
    const s = comp.agi_stage, H = ctx.canvas.height;
    const {type, portrait, polygon} = CineCore.portraitTools(ctx, get);
    const {layout, title, sub, cast = [], lines = []} = s;
    const poster = layout === 'agi_poster', intro = poster || layout === 'ladder_hook';
    const split = layout === 'takeoff_split', card = layout === 'level_card';
    const level = split ? 3 : Math.min(5, Math.max(1, Number(s.level) || 5));
    const beat = t * (comp.bpm || 135) / 60;
    const pulse = Math.exp(-5 * (beat % 1));
    const rise = 95 * (1-p)**6 - 48*p;
    const sky = ctx.createLinearGradient(0,0,0,H);
    skies[level-1].forEach((c,i) => sky.addColorStop(i*.5,c));
    ctx.fillStyle = sky;
    ctx.fillRect(0,0,1080,H);
    const rng = CineCore.mkRng(721);
    const sunY = H * .59 + 80*p;
    const light = ctx.createRadialGradient(765,sunY,0,765,sunY,680);
    light.addColorStop(0,'#fffdea');
    light.addColorStop(.2,'#ffdf9e95');
    light.addColorStop(1,'#fff1aa00');
    ctx.fillStyle = light;
    ctx.fillRect(0,0,1080,H);
    for (let i=0; i<190; i++) {
      const x = rng()*1080, y = (rng()*H + p*120) % H;
      const r = rng()*3 + pulse;
      ctx.fillStyle = level >= 3 ? '#fff9e5cc' : '#ffffff66';
      ctx.fillRect(x,y,r,r);
      if (i%14 === 0) {
        ctx.fillRect(x-r*2,y,r*5,1);
        ctx.fillRect(x,y-r*2,1,r*5);
      }
    }
    for (let i=0; i<32; i++) {
      const x = rng()*1080, y = (rng()*2400+p*2800)%2400-400;
      polygon('#ffffff45', x,y, x+3,y, x+(x-540)*.12,y+90+190*pulse);
    }
    for (let i=0; i<26; i++) {
      CineCore.drawCloud(ctx, rng()*1300-100, H*.52+rng()*500+p*190,
        1+rng()*4, white, .10+rng()*.23);
    }
    // Curved limb and a pair of thin atmospheric bands.
    for (const [dy,c] of [[0,'#fff3bd'],[5,'#99dfff'],[17,ink]]) {
      ctx.fillStyle = c;
      ctx.beginPath();
      ctx.arc(540,H*.80+1490+dy,1500,0,Math.PI*2);
      ctx.fill();
    }
    if (intro) {
      type('L1    /    L2    /    L3    /    L4    /    L5',540,350,37,gold);
      type(title,540,478,106,white);
      type(sub,540,584,56,gold);
      const base = poster ? 1250 : 1390;
      for (let i=0; i<5; i++) {
        const x = 100+i*180, y = base-i*91;
        if (i<4) portrait(cast[i]?.src,x+106,y-(poster ? 263 : 360)+rise*.52,poster ? 275 : 325);
        polygon(ink,x-10,y,x+168,y,x+168,H,x-10,H);
        polygon(gold,x-10,y,x+168,y,x+195,y-14,x+20,y-14);
        type('L'+(i+1),x+80,y+63,52,i===4 ? gold : white);
      }
      return;
    }
    if (card || split) {
      const altitude = split ? 30 : 10*(level-1+p);
      type('FLIGHT   /   '+altitude.toFixed(1)+' KM',540,351,38,white);
      type(split ? title : 'L'+level+'   '+title,540,470,94,white);
      portrait(s.src,625,625+rise,805+9*pulse);
      // Fixed scale with a climbing capsule.
      ctx.fillStyle = '#071b3dcc';
      ctx.beginPath();
      ctx.roundRect(96,562,150,566,75);
      ctx.fill();
      for (let i=0;i<5;i++) {
        type('L'+(5-i),163,645+i*100,42,i===5-level ? gold : white);
        ctx.fillStyle = gold;
        ctx.fillRect(211,643+i*100,19,3);
      }
      const y = 1095-altitude*10;
      polygon(gold,232,y,267,y-19,267,y+19);
      polygon(ink,0,1150,1080,1090,1080,H,0,H);
      polygon(gold,0,1150,1080,1090,1080,1096,0,1156);
      // Flight instrument below the copy, with a live progress needle.
      ctx.save();
      ctx.translate(540,2120);
      for (let i=-30;i<=30;i++) {
        ctx.save();
        ctx.rotate(i*.027);
        ctx.fillStyle = i%5 ? '#446289' : '#abe5ff';
        ctx.fillRect(-2,-490,4,i%5 ? 21 : 54);
        ctx.restore();
      }
      ctx.rotate((altitude/50-.5)*1.62);
      polygon(gold,-13,-531,13,-531,0,-491);
      ctx.restore();
      if (split) {
        polygon('#213458',64,1190,554,1190,507,1460,20,1460);
        polygon(gold,565,1190,1055,1190,1010,1460,518,1460);
        lines.forEach((line,i) => type(line,i<2 ? 301 : 773,1274+(i%2)*101,
          46,i<2 ? white : ink,392));
      } else {
        type(sub,540,1241,61,gold);
        type(s.caption,540,1384,47,white);
      }
    } else if (layout === 'agi_horizon') {
      type('L4   →   L5',540,428,118,gold);
      type(title,540,595,87,white);
      type(sub,540,738,54,white);
      polygon(ink,0,1150,1080,1120,1080,H,0,H);
      lines.forEach((line,i) => type(line,540,1260+114*i,73,i ? gold : white));
    } else {
      type(title,540,740,74,white);
      ctx.fillStyle = gold;
      ctx.fillRect(468,842,144,4);
      type(sub,540,908,46,gold);
    }
  }
  return {render};
})();
