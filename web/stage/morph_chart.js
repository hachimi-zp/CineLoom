// Every item owns two shapes. The second starts coincident and transparent,
// so a comparison can split from (or merge into) any other layout.
window.CineMorphChart = (() => {
  'use strict';
  const C = window.CineCore;
  const colors = ['#345E83','#429699','#007E70','#CC633E','#8171A0','#B18939','#586E75','#9F4459'];
  const isInt = v => Math.abs(v - Math.round(v)) < 1e-6;
  const formatNum = (v, decimals) => {
    const r = decimals ? Math.round(v * 10) / 10 : Math.round(v);
    return String(Object.is(r, -0) ? 0 : r);
  };
  const stepDecimals = s => (s.mode==='compare' ? s.values.concat(s.values_b) : s.values).every(isInt) ? 0 : 1;
  const stepShares = s => {
    const abs = s.values.map(v => Math.abs(v));
    const total = abs.reduce((a, b) => a + b, 0);
    return total ? abs.map(v => (v / total) * 100) : abs.map(() => 0);
  };
  function allocatePercentages(values) {
    const abs = values.map(v => Math.max(0, Math.abs(v)));
    const total = abs.reduce((a, b) => a + b, 0);
    if (!total) return abs.map(() => 0);
    const raw = abs.map(v => (v / total) * 100);
    const floors = raw.map(v => Math.floor(v));
    const rem = 100 - floors.reduce((a, b) => a + b, 0);
    if (rem > 0) {
      const order = raw.map((v, i) => ({i, frac: v - floors[i]}))
        .sort((a, b) => (b.frac - a.frac) || (a.i - b.i));
      for (let k = 0; k < rem && k < order.length; k++) floors[order[k].i] += 1;
    }
    return floors;
  }
  function displayLabels(frame) {
    const prevStack = frame.prev.mode==='stacked', nextStack = frame.next.mode==='stacked';
    const unitSwitch = prevStack !== nextStack;
    const showPct = unitSwitch ? (frame.u >= .5 ? nextStack : prevStack) : nextStack;
    const fade = unitSwitch ? (frame.u < .5 ? Math.max(0, 1 - 2 * frame.u) : Math.max(0, 2 * frame.u - 1)) : 1;
    const decimals = unitSwitch
      ? stepDecimals(prevStack ? frame.next : frame.prev)
      : Math.max(stepDecimals(frame.prev), stepDecimals(frame.next));
    const prevShares = stepShares(frame.prev), nextShares = stepShares(frame.next);
    const pcts = showPct ? allocatePercentages(prevShares.map((v, i) => C.lerp(v, nextShares[i], frame.u))) : null;
    return frame.items.map(([a, b], i) => {
      const rawA = unitSwitch ? C.lerp(frame.prev.values[i], frame.next.values[i], frame.u) : a.val;
      const prevB = frame.prev.mode==='compare' ? frame.prev.values_b[i] : frame.prev.values[i];
      const nextB = frame.next.mode==='compare' ? frame.next.values_b[i] : frame.next.values[i];
      const rawB = unitSwitch ? C.lerp(prevB, nextB, frame.u) : b.val;
      return {
        primary: showPct ? pcts[i] + '%' : formatNum(rawA, decimals),
        secondary: formatNum(rawB, decimals),
        fade,
      };
    });
  }
  const mix = (a,b,u) => Object.fromEntries(Object.keys(a).map(k=>[k,C.lerp(a[k],b[k],u)]));

  function layout(n,s) {
    const W=n.w, H=n.h, count=n.items.length, slot=.86*W/count;
    const stack=s.mode==='stacked', line=s.mode==='line', pair=s.mode==='compare';
    const values=pair ? s.values.concat(s.values_b) : s.values;
    const low=Math.min(0,...values), high=Math.max(0,...values,s.max_value || 0);
    const y = v => H*(.73-.365*(v-low)/(high-low || 1));
    const sum=s.values.reduce((a,b)=>a+Math.abs(b),0);
    let edge=.07*W;
    return n.items.map((item,i)=>{
      const active=s.highlight==null || s.highlight===item.id || s.highlight===i;
      const col=(i+.5)*slot+.07*W;
      const share=sum ? Math.abs(s.values[i])/sum : 0;
      const span=.86*W*share, center=edge+span/2;
      edge+=span;
      function shape(secondary) {
        const value=secondary && pair ? s.values_b[i] : s.values[i];
        const dot=Math.min(.021*W,.027*H,slot*.18);
        const cx=stack ? center : col+(pair ? (secondary ? .218 : -.218)*slot : 0);
        const cy=stack ? .535*H : line ? y(value) : (y(0)+y(value))/2;
        const w=stack ? span : line ? 2*dot : slot*(pair ? .37 : .61);
        const h=stack ? .137*H : line ? 2*dot : Math.abs(y(value)-y(0));
        const radius=stack ? 0 : line ? dot : Math.min(W*.012,h/2,w/4);
        return {x:cx-w/2,y:cy-h/2,w,h,radius,cx,cy,
          val:stack ? share*100 : value,
          labelX:stack ? col : cx,
          labelY:stack ? H*.401 : y(value)+(value<0 ? .037 : -.042)*H,
          nameX:col, nameY:H*(stack ? .695 : .796),
          alpha:(active ? 1 : .56)*(secondary ? (pair ? .52 : 0) : 1),
          emphasis:active ? 1 : .65, pair:+pair, stack:+stack, line:+line, zero:y(0)};
      }
      return [shape(false),shape(true)];
    });
  }

  function state(n,t) {
    let k=n.steps.length-1;
    while (k>=0 && n.steps[k].start>t) k--;
    if (k<0) return null;
    const next=n.steps[k], prev=n.steps[k-1];
    const u=t>=next.end ? 1 : C.clamp(C.applyEase((t-next.start)/(next.end-next.start),next.ease),0,1);
    const to=layout(n,next);
    if (u===1) return {prev:next,next,u,items:to};
    const from=prev ? layout(n,prev) : to.map(pair=>pair.map(g=>({
      ...g, y:g.zero, cy:g.zero, h:0, radius:0, val:0, labelY:g.zero, alpha:0, emphasis:0
    })));
    const items=to.map((pair,i)=>pair.map((g,j)=>mix(from[i][j],g,u)));
    return {prev:prev || next,next,u,items};
  }

  function draw(c,n,palette,t) {
    const W=n.w, H=n.h, S=Math.min(W,H*1.25), x=.07*W, right=W-x;
    const ink='#152333', muted='#435564', accent=n.color || '#007E70';
    const slot=(right-x)/n.items.length, frame=state(n,t);
    c.save();
    c.textBaseline='middle';
    function text(str,tx,ty,size,max,color=ink,align='left',weight=700,numeric=false) {
      if (!str) return;
      c.font=weight+' '+size+'px '+(numeric ? 'Consolas,' : '')+'"Microsoft YaHei",sans-serif';
      c.textAlign=align; c.fillStyle=color;
      c.fillText(str,tx,ty,max);
    }
    function rule(a,b,d,e,color,width) {
      c.beginPath(); c.moveTo(a,b); c.lineTo(d,e);
      c.strokeStyle=color; c.lineWidth=width; c.stroke();
    }
    function blend(getter,paint) {
      const a=getter(frame.prev), b=getter(frame.next);
      if (a===b) { paint(b); return; }
      c.save();
      c.globalAlpha=Math.max(0,1-2*frame.u); paint(a);
      c.globalAlpha=Math.max(0,2*frame.u-1); paint(b);
      c.restore();
    }
    c.fillStyle='#fff'; c.fillRect(0,0,W,H);
    c.fillStyle=accent; c.fillRect(x,.044*H,.014*W,.034*H);
    text(n.tag || 'DATA',x+.034*W,.061*H,.035*S,.48*W,accent);
    text(n.title,x,.156*H,.078*S,.86*W);
    rule(x,.865*H,right,.865*H,ink,S*.0025);
    const source=n.illustrative ? '示意' : [n.source,n.as_of].filter(Boolean).join('  ·  ') || '待补来源';
    text(source,right,.951*H,.029*S,.85*W,muted,'right',500);
    if (!frame) { c.restore(); return; }
    const {items}=frame, g=items[0][0];
    const titles={bar:'绝对值',stacked:'构成占比',line:'变化趋势',compare:'双组对照'};
    blend(s=>titles[s.mode],v=>text(v,right,.061*H,.034*S,.3*W,muted,'right'));
    blend(s=>s.headline || n.subtitle,v=>text(v,x,.242*H,.047*S,.84*W,accent));
    blend(s=>s.caption,v=>text(v,x,.91*H,.037*S,.86*W));
    blend(s=>s.mode==='stacked' ? '' : s.unit ?? n.unit,
          v=>text(v,right,.303*H,.03*S,.35*W,muted,'right',500));
    if (g.pair) {
      c.save();
      c.globalAlpha=g.pair;
      text('A  实色    B  浅色',x,.303*H,.03*S,.48*W,muted);
      c.restore();
    }

    c.save();
    c.globalAlpha=1-g.stack;
    for (let i=0;i<=4;i++) {
      const y=(.365+.365*i/4)*H;
      rule(x,y,right,y,'#DCE4E6',S*.002);
    }
    rule(x,g.zero,right,g.zero,'#86999D',S*.003);
    c.restore();
    c.save();
    c.globalAlpha=g.line*g.emphasis;
    c.lineJoin='round';
    c.beginPath();
    items.forEach(([a],i)=> i ? c.lineTo(a.cx,a.cy) : c.moveTo(a.cx,a.cy));
    c.strokeStyle=ink; c.lineWidth=S*.008; c.stroke();
    c.restore();

    items.forEach(([a,b],i)=>{
      const item=n.items[i], color=item.color || colors[i];
      c.save();
      if (a.stack) {
        c.globalAlpha=a.stack*a.emphasis;
        rule(a.labelX,a.labelY+.032*H,a.cx,a.y,color,S*.003);
        rule(a.cx,a.y+a.h,a.nameX,a.nameY-.032*H,color,S*.003);
      }
      for (const part of [b,a]) {
        if (!part.alpha || part.w<=0 || part.h<=0) continue;
        c.globalAlpha=part.alpha;
        c.beginPath();
        c.roundRect(part.x,part.y,part.w,part.h,part.radius);
        c.fillStyle=color; c.fill();
        if (part.line || part.stack) {
          c.globalAlpha*=Math.max(part.line,part.stack);
          c.lineWidth=S*(.003+.003*part.line); c.strokeStyle='#fff'; c.stroke();
        }
      }
      c.restore();
    });
    const labels = displayLabels(frame);
    items.forEach(([a,b],i)=>{
      c.save();
      c.globalAlpha=a.emphasis;
      text(n.items[i].label,a.nameX,a.nameY,Math.min(.049*S,.39*slot),slot*.96,ink,'center');
      const lbl = labels[i];
      if (lbl.fade > 0) {
        for (const part of [a,b]) {
          if (part===b && !part.pair) continue;
          c.globalAlpha=part.emphasis*lbl.fade*(part===b ? Math.max(0,part.pair*4-3) : 1);
          const value=part===b ? lbl.secondary : lbl.primary;
          text(value,part.labelX,part.labelY,Math.min(S*(.064-.019*part.pair),slot*.41),
               slot*(.96-.55*part.pair),ink,'center',700,true);
        }
      }
      c.restore();
    });
    c.restore();
  }
  return {draw,state,layout,allocatePercentages,displayLabels};
})();
