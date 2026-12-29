// Shared comic components. Positions are in 1080-wide portrait design units.
window.CineDialogue = (() => {
  'use strict';
  const themes={
    peach:{ink:'#281e32',paper:'#fff6df',base:'#ffd294',hot:'#ed5433',accent:'#694397',cool:'#247f80'},
    lilac:{ink:'#211c39',paper:'#fffaed',base:'#c4b6ff',hot:'#7746c1',accent:'#e35e35',cool:'#287480'}
  };
  const clamp=x=>Math.max(0,Math.min(1,x));
  const ease=x=>1-(1-clamp(x))**3;
  function kit(c,palette=themes.peach) {
    const {ink,paper,hot,cool,accent}=palette;
    function panel(x,y,w,h,fill,r=22,weight=5,shade=0){
      function path(dx){c.beginPath();c.roundRect(x+dx,y+dx,w,h,r);}
      if(shade){path(shade);c.fillStyle=ink;c.fill();}
      path(0);c.fillStyle=fill;c.fill();
      if(weight){c.lineWidth=weight;c.strokeStyle=ink;c.stroke();}
    }
    function type(value,x,y,size,color,width,weight=900,font='Arial'){
      c.save();c.font=weight+' '+size+'px "'+font+'","PingFang SC","Microsoft YaHei",sans-serif';
      c.fillStyle=color;c.textAlign='center';c.textBaseline='middle';
      c.fillText(String(value),x,y,width);c.restore();
    }
    function sparkle(x,y,r,color){
      c.save();c.translate(x,y);c.beginPath();c.moveTo(0,-r);
      for(let i=0;i<4;i++){c.quadraticCurveTo(.12*r,-.12*r,r,0);c.rotate(Math.PI/2);}
      c.fillStyle=color;c.fill();c.restore();
    }
    function bubble(label,line,x,y,w,tip,scale=1){
      const rows=String(line).split('\n').slice(0,2);
      const h=rows.length>1?185:136;
      c.save();c.translate(x,y);c.scale(scale,scale);
      panel(-w/2,0,w,h,paper,42,6,11);
      c.beginPath();c.moveTo(tip-58,4);c.lineTo(tip+14,-57);c.lineTo(tip+28,4);
      c.fillStyle=paper;c.fill();c.lineWidth=6;c.strokeStyle=ink;c.stroke();
      panel(-w/2+30,-26,180,54,ink,22,0);
      type(label,-w/2+120,1,32,paper,151);
      rows.forEach((s,i)=>type(s,0,(h+10)/2+(i-(rows.length-1)/2)*65,54,ink,w-56));
      c.restore();
    }
    function mark(x,y,emotion,p){
      const symbol={curious:'?',surprised:'!',smile:'✦',listen:'…'}[emotion];
      if(!symbol)return;
      c.save();c.translate(x,y);c.rotate(.16+.09*Math.sin(p*9));
      const z=1+.23*Math.sin(clamp(p*4)*Math.PI);
      c.scale(z,z);type(symbol,4,7,118,ink,118);type(symbol,0,0,118,hot,118);c.restore();
    }
    function data(layout,values,p,unit=''){
      const n=values.length, peak=Math.max(1,...values);
      const width=766/n, start=540-383;
      panel(112,484,856,238,paper,30,5,10);
      if(layout==='experiment'){
        const u=ease((p-.19)*2.45), fraction=values[0]?clamp(values[1]/values[0]):0;
        panel(166,589,748,68,'#f2d4bd',10,0);
        const edge=748*(1-u*(1-fraction));
        if(edge>0)panel(166,589,edge,68,cool,10,0);
        c.strokeStyle=ink;c.lineWidth=4;c.setLineDash([7,7]);
        c.beginPath();c.moveTo(166+748*fraction,568);c.lineTo(166+748*fraction,678);c.stroke();c.setLineDash([]);
        type(values[0]+(unit?' '+unit:''),540,536,46,ink,400);
        c.save();c.globalAlpha=clamp((u-.8)*5);
        if(fraction>0)type(values[1],166+374*fraction,624,44,paper,650*fraction);
        if(fraction<1)type('−'+Number((values[0]-values[1]).toFixed(2)),540+374*fraction,624,44,ink,650*(1-fraction));
        c.restore();
        return;
      }
      values.forEach((v,i)=>{
        const x=start+width*(i+.5), u=i===0?1:ease((p-.09-i*.12)*3.4);
        if(layout==='chart'){
          const h=120*v/peak*u;
          if(h)panel(x-width*.34,684-h,width*.68,h,i?hot:ink,8,0);
          type(Number((v*u).toFixed(1)),x,648-h,52,ink,width*.86);
        }else{
          const color=i===n-1?cool:i?hot:ink;
          if(i) {
            panel(x-width*.66,600,width*.32*u,7,ink,2,0);
            type('→',x-width*.5,559,46,ink,width*.32);
          }
          c.save();c.globalAlpha=u;
          panel(x-width*.33,548,width*.66,110,color,28,0);
          type(v,x,605,53,paper,width*.59);c.restore();
        }
      });
    }
    return {type,panel,sparkle,bubble,mark,data};
  }
  function background(c,W,H,pal,t) {
    const {base,paper,hot}=pal;
    c.fillStyle=base;c.fillRect(0,0,W,H);
    c.save();c.translate(W*.49,H*.49);c.rotate(.035*t);
    c.fillStyle=paper+'55';
    for(let i=0;i<22;i++){
      c.rotate(Math.PI/11);c.beginPath();c.moveTo(0,0);
      c.lineTo(2300,-105);c.lineTo(2300,85);c.fill();
    }
    c.restore();
    c.fillStyle=hot+'38';c.beginPath();
    for(let y=0;y<H;y+=22)for(let x=(y%44?11:0);x<W;x+=22){
      const r=4*Math.max(0,1-Math.min(x,W-x)/280);
      if(r){c.moveTo(x+r,y);c.arc(x,y,r,0,Math.PI*2);}
    }
    c.fill();
    c.fillStyle=paper;c.beginPath();c.arc(W/2,H*.564,W*.442,0,Math.PI*2);c.fill();
  }
  // Horizontal shots reserve the left panel for titles and data.
  function render(c,comp,t,p,get){
    const s=comp.dialogue_stage, W=c.canvas.width,H=c.canvas.height;
    const poster=s.layout==='dialogue_poster',wide=W>H, duo=s.layout==='duet';
    const data=['chart','experiment','timeline'].includes(s.layout);
    const cast=s.cast||[], speaker=Number(s.speaker||0);
    const pal=Object.hasOwn(themes,s.theme)?themes[s.theme]:themes.peach;
    const {ink,paper,hot}=pal, ui=kit(c,pal);
    const {type,panel,sparkle}=ui;
    const elapsed=p*(comp.sceneSeconds||3);
    background(c,W,H,pal,t);
    c.save();
    if(wide)c.translate(-52,-128);
    const titleY=poster?411:data?385:419;
    const titleSize=poster?146:data?107:126;
    c.save();c.translate(540,titleY);c.rotate(-.035);
    type(s.title,6,9,titleSize,paper,840);type(s.title,0,0,titleSize,ink,840);c.restore();
    if(!data){
      panel(303,titleY+94,474,72,hot,36,4,6);
      type(s.sub||'',540,titleY+132,42,paper,421);
    }else ui.data(s.layout,s.values,p,s.unit);
    for(const sign of [-1,1])sparkle(540+sign*417,titleY+(data?11:87),27+6*Math.sin(t*5+sign),hot);
    c.restore();
    const center=wide?1430:540;
    if(poster){
      const img=get(cast[0]?.src);
      if(img)c.drawImage(img,-25,472,1130,1695);
      return;
    }
    const zoom=1+(s.zoom??.042)*(s.ease ? CineCore.applyEase(p,s.ease) : ease(p));
    const order=duo?[1-speaker,speaker]:[0];
    for(const i of order){
      const m=cast[i], img=m&&get(m.src);
      if(!img)continue;
      const active=i===speaker, state=CinePortrait.state(s,i,t,p,comp.sceneSeconds||3);
      const size=(wide?(duo?705:860):duo?805:data?950:1120)*(active?1:.95)*zoom;
      const x=center+(duo?(i?1:-1)*(wide?216:260):0)+(m.dx||0);
      const heightOffset=m.dy||0;
      const y=(wide?(duo?105:12):duo?647:data?638:501)+(active?0:38)+32*(1-ease(elapsed*4));
      c.save();c.translate(x,y+heightOffset);
      const flip=m.flip??(duo && i===0 && /claude_casual_coat/.test(m.src));
      const unit=size/512*(m.scale||1);
      c.scale(flip?-unit:unit,unit);c.translate(-256,0);
      CinePortrait.draw(c,img,m,state);c.restore();
      if(active)ui.mark(wide?(duo?1430:1076):duo?(i?537:547):189,wide?258:data?939:775,state.mood,p);
    }
    const fade=c.createLinearGradient(0,H*.69,0,H);
    fade.addColorStop(0,'#251e3200');fade.addColorStop(1,'#251e32cb');
    c.fillStyle=fade;c.fillRect(0,H*.69,W,H*.31);
    const caption=s.line||'';
    const rows=caption.length>14&&!caption.includes('\n')?
      caption.replace(/^(.{5,12}?[，。！？])(.+)$/,'$1\n$2'):caption;
    const cy=wide?724:rows.includes('\n')?1282:1315;
    ui.bubble(cast[speaker]?.name||'', rows,wide?488:540,cy,840,wide?270:duo?(speaker?245:-216):136,.96+.04*ease(elapsed*6));
    if(s.footer && p>.61){
      c.save();c.globalAlpha=ease((p-.61)*6);
      panel(wide?307:359,cy-30,302,56,hot,26,0);
      type(s.footer,wide?458:510,cy-1,30,paper,278);c.restore();
    }
    // A short ink wipe at the cut, with an opt-out for seamless shots.
    if(s.wipe && elapsed<.21){
      const edge=(1-ease(elapsed/.21))*(W+220);
      c.fillStyle=ink;c.beginPath();c.moveTo(0,0);c.lineTo(edge,0);c.lineTo(Math.max(0,edge-220),H);c.lineTo(0,H);c.fill();
    }
  }
  return {render,kit,themes,background};
})();
