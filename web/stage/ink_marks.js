// A stroke is a fixed path revealed by its own absolute clock.
window.CineInkMarks = (() => {
  'use strict';
  const colors = {highlight:'#FDE04788', circle:'#DF482E', underline:'#007E70',
                  bracket:'#152333', strike:'#DF482E'};
  const clamp = x => Math.max(0,Math.min(1,x));
  function pen(id,index,m) {
    let s = 2166136261;
    for (const ch of JSON.stringify([id,index,m.type,m.rect,m.seed ?? 0]))
      s = Math.imul(s ^ ch.codePointAt(0),16777619);
    return () => ((s = (Math.imul(s,1664525)+1013904223) >>> 0) / 2147483648 - 1);
  }

  function stroke(c,n,index,m,p) {
    if (p <= 0) return;
    const rand = pen(n.id,index,m);
    const [x,y,w,h] = m.rect;
    const weight = m.width ?? Math.max(2,n.w*.006);
    const color = m.color || colors[m.type];
    c.save();
    c.translate(x,y);
    c.lineJoin = c.lineCap = 'round';
    c.strokeStyle = c.fillStyle = color;
    c.lineWidth = weight;

    // Sample on a fixed lattice. Only the tip advances between frames.
    function path(progress,count,point,fill=false) {
      const stop = clamp(progress)*count;
      if (!stop) return;
      c.beginPath();
      c.moveTo(...point(0));
      for (let i=1; i<stop; i++) c.lineTo(...point(i/count));
      c.lineTo(...point(stop/count));
      if (!fill) c.stroke();
    }
    if (m.type === 'highlight') {
      c.globalCompositeOperation = 'multiply';
      const band = m.width ?? h*.92, slant = Math.min(band*.14,w*.08);
      const bend = band*.023*rand(), tilt = band*.03*rand();
      const alpha = c.globalAlpha;
      function sweep(offset,depth,opacity) {
        c.globalAlpha = alpha*opacity;
        const edge = (u,v) => [(w-slant)*u+slant*(1-v),
          (h-band)/2 + band*v + bend*Math.sin(Math.PI*u)+tilt*(u-.5)];
        path(p,32,u=>edge(u,offset),true);
        for (let i=Math.ceil(p*32); i>=0; i--) c.lineTo(...edge(Math.min(p,i/32),offset+depth));
        c.closePath(); c.fill();
      }
      sweep(0,.99,.96);
      sweep(.03,.12,.16);
      sweep(.81,.22,.21);
    } else if (m.type === 'circle') {
      const phase = rand()*.15, skew = -.045+rand()*.03, bend = rand()*.02;
      path(p,128,u=>{
        const a = -.68+phase+u*6.61;
        return [w*(.5+.49*Math.cos(a)+bend*Math.sin(2*a)),
                h*(.5+.47*Math.sin(a)+skew*Math.cos(a)+.024*(u-.5))];
      });
    } else if (m.type === 'bracket') {
      const hook = Math.min(w*.14,weight*3), gap = weight*1.4;
      for (const side of m.side==='both' ? [-1,1] : [m.side==='left' ? -1 : 1]) {
        const left = side<0 ? -gap : w+gap, bow = weight*rand()*.35;
        path(p,50,u=>[left-side*hook*Math.max(0,1-Math.min(u,1-u)*10)+bow*Math.sin(Math.PI*u),
                      h*clamp((u-.1)/.8)]);
      }
      if (m.note && p>.58) {
        const left = m.side==='left', size = Math.min(h*.75,Math.max(14,n.w*.042));
        c.font = 'bold '+size+'px "Microsoft YaHei",sans-serif';
        c.textAlign = left ? 'right' : 'left';
        c.textBaseline = 'middle';
        c.globalAlpha *= clamp((p-.58)/.42);
        c.fillText(m.note,left ? -4*weight : w+4*weight,h/2,
                   Math.max(1,(left ? x : n.w-x-w)-5*weight));
      }
    } else {
      const strike = m.type==='strike', bow = rand()*.4;
      const baseline = u => (strike ? h*(.66-.33*u) : h+weight*(1.1-.45*u)) +
                              weight*bow*Math.sin(u*Math.PI);
      path(strike ? p : p/.65,40,u=>[u*w,baseline(u)]);
      if (!strike && p>.62) {
        c.globalAlpha *= .84;
        const tip = clamp((p-.62)/.38);
        const edge = (u,side) => [w*(.06+.9*u),baseline(u)+weight*(1.4+.58*u+side*.32*(1-u*u))];
        path(tip,40,u=>edge(u,-1),true);
        for (let i=Math.ceil(tip*40); i>=0; i--) c.lineTo(...edge(Math.min(tip,i/40),1));
        c.fill();
      }
    }
    c.restore();
  }

  function draw(c,n,t) {
    n.ink_marks.forEach((m,index)=>{
      if (t<m.start || t>=m.end_at) return;
      const u = clamp((t-m.start)/(m.end-m.start));
      c.save();
      if (m.fade_out) c.globalAlpha *= clamp((m.end_at-t)/m.fade_out);
      stroke(c,n,index,m,u*u*(3-2*u));
      c.restore();
    });
  }
  return {draw,stroke};
})();
