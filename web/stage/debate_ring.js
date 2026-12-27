// Comic arena: spotlights, clipped portrait slashes and a beat-driven waveform.
window.CineDebateRing = (() => {
  const ink = '#100920', paper = '#fffaf0', lime = '#edff54';
  const colors = ['#4effc1','#ff956b','#a39aff','#52cfff'];
  function render(ctx, comp, t, p, get) {
    const s = comp.debate_stage, H = ctx.canvas.height;
    const {type, portrait, polygon} = CineCore.portraitTools(ctx, get);
    const {layout, cast = [], lines = [], title, sub} = s;
    const poster = layout === 'debate_poster';
    const clash = layout === 'clash_split';
    const beat = t*(comp.bpm || 130)/60, hit = Math.exp(-6*(beat%1));
    const bg = ctx.createRadialGradient(540,860,50,540,860,1060);
    bg.addColorStop(0,'#a633ef');
    bg.addColorStop(.6,'#381666');
    bg.addColorStop(1,ink);
    ctx.fillStyle = bg;
    ctx.fillRect(0,0,1080,H);
    for (let i=0; i<32; i++) {
      const a = i*Math.PI/16+t*.025;
      polygon('#13032c3a',540,900,540+1600*Math.cos(a),900+1600*Math.sin(a),
        540+1600*Math.cos(a+.095),900+1600*Math.sin(a+.095));
    }
    for (const x of [60,1020]) {
      const dx = 1080-x+Math.sin(t*2+x)*340;
      polygon('#ffdeff20',x,0,dx-280,H,dx+280,H);
    }
    for (let i=0; i<72; i++) {
      const h = (poster ? .28 : 1)*(12+(1+Math.sin(i*7+beat*3))*(23+hit*55));
      ctx.fillStyle = i%3 ? '#f077ff' : '#6ccaff';
      ctx.fillRect(i*15, H-(poster ? 63 : 184)-h, 9, 2*h);
    }
    function strip(i,x,y,w,h,skew) {
      ctx.save();
      polygon(colors[i],x+skew,y,x+w+skew,y,x+w,y+h,x,y+h);
      ctx.clip();
      for (let j=0;j<13;j++) {
        ctx.fillStyle = '#180c3328';
        ctx.fillRect(x-90,y+j*11,w+180,4);
      }
      portrait(cast[i]?.src,x+w/2+skew*.62,y+16+25*Math.sin(t*2+i),w*1.76);
      ctx.restore();
    }
    if (layout === 'debate_outro') {
      type(title,540,823,76,paper);
      type(sub,540,960,45,lime);
      return;
    }
    type('AI   /   拟人演绎    ·    非实测',540,351,36,paper);
    if (poster || layout === 'debate_hook' || clash) {
      type(title,540,486,clash ? 103 : 80,lime);
      const y = poster ? 591 : 633, h = poster ? 482 : 564;
      for (let i=0;i<4;i++) strip(i, i*280-86,y,267,h,124);
      if (clash) {
        for (let i=0;i<16;i++) {
          const a = i*2.4, r = 150+hit*240;
          polygon(lime,540,910,540+r*Math.cos(a),910+r*Math.sin(a),
            540+70*Math.cos(a+.15),910+70*Math.sin(a+.15));
        }
        polygon(paper,600,563,455,935,536,915,470,1250,663,841,562,860);
        polygon(ink,399,856,676,828,654,980,375,1008);
        type('VS',531,916,110,lime);
      }
      type(sub,540,poster ? 1200 : 1350,102,paper);
      return;
    }
    if (layout === 'verdict_board') {
      type(title,540,490,84,lime);
      cast.slice(0,4).forEach((m,i) => {
        const y = 615+i*216;
        polygon(ink,89,y,998,y-17,978,y+174,69,y+191);
        strip(i,90,y,155,178,20);
        type(m.name,410,y+85,51,colors[i],284);
        type(m.tag,752,y+51,49,paper,394);
        type(m.caption,752,y+124,36,colors[i],400);
      });
      return;
    }
    const index = ['GPT','Claude','Gemini','DeepSeek'].indexOf(s.name);
    const accent = colors[index] || lime;
    type(s.name,540,487,126,accent);
    ctx.save();
    ctx.beginPath();
    ctx.rect(0,0,1080,1300);
    ctx.clip();
    portrait(s.src,540,593+60*(1-p)**7-22*p,865+hit*28);
    ctx.restore();
    // Two offset ink layers keep the balloon distinct from the moving beams.
    polygon(ink,35,1165,245,1155,202,997,411,1142,1058,1087,1010,1558,70,1600);
    polygon(paper,54,1181,271,1168,233,1040,405,1159,1036,1107,993,1539,89,1579);
    polygon(ink,534,1029,986,1003,960,1152,514,1175);
    polygon(accent,549,1043,966,1020,945,1136,533,1158);
    type(title,748,1089,61,ink,366);
    lines.forEach((line,i) => type(line,540,1353+(i-(lines.length-1)/2)*88,66,ink,825));
  }
  return {render};
})();
