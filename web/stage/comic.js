// All pose changes are hard cuts between drawings. Never animate the eyes.
window.CineComic = (() => {
  'use strict';
  const ink='#312332', paper='#fff9e9', red='#d94430';
  const palettes=[['#ffdb91','#ef693d'],['#d9d2ff','#8663c4'],['#bde9f6','#3067a6']];
  const clamp=x=>Math.max(0,Math.min(1,x));
  const ease=x=>1-(1-clamp(x))**3;
  const mouth=[[277,253,-.12],[230,273,-.05],[250,281,-.07]];
  function type(c,str,x,y,size,max,col=ink,outline=0) {
    c.save(); c.translate(x,y);
    c.font='900 '+size+'px "PingFang SC","Microsoft YaHei","Noto Sans CJK SC",sans-serif';
    c.textAlign='center'; c.textBaseline='middle'; c.lineJoin='round';
    c.scale(Math.min(1,max/Math.max(1,c.measureText(str).width)),1);
    if(outline){c.lineWidth=outline;c.strokeStyle=paper;c.strokeText(str,0,0);}
    c.fillStyle=col;c.fillText(str,0,0);c.restore();
  }
  function box(c,x,y,w,h,r,fill,weight=0) {
    c.beginPath(); c.roundRect(x,y,w,h,r); c.fillStyle=fill;c.fill();
    if(weight){c.strokeStyle=ink;c.lineWidth=weight;c.stroke();}
  }
  function sheet(c,w,h) {
    c.fillStyle=paper;c.fillRect(0,0,w,h);
    c.strokeStyle='#c7ac8c42';c.lineWidth=1.5;c.beginPath();
    for(let x=0;x<w;x+=44){c.moveTo(x,0);c.lineTo(x,h);}
    for(let y=0;y<h;y+=44){c.moveTo(0,y);c.lineTo(w,y);}
    c.stroke();
    for(const y of [0,h-45]){
      box(c,0,y,w,45,0,ink);
      for(let i=0;i<w;i+=56)box(c,i+9,y+13,30,18,4,paper);
    }
  }
  function screen(c,w,h,slot,impact,t){
    const [light,dark]=palettes[slot];
    c.fillStyle=light;c.fillRect(0,0,w,h);
    c.save();c.translate(w*.52,h*.58);c.rotate(.045*Math.sin(t*2));
    c.fillStyle=impact?paper+'bf':paper+'65';
    for(let i=0;i<32;i++){
      c.rotate(Math.PI/16);c.beginPath();
      c.moveTo(0,impact?-h*.15:0);c.lineTo(-100,-2100);c.lineTo(impact?16:98,-2100);c.fill();
    }
    c.restore();
    c.fillStyle=dark+'55';c.beginPath();
    for(let j=0;j<h;j+=19)for(let i=(j%38?0:9);i<w;i+=19){
      const r=1+3.2*Math.abs(1-j/h*2);c.moveTo(i+r,j);c.arc(i,j,r,0,Math.PI*2);
    }
    c.fill();
  }
  function balloon(c,text,x,y,w,h,style,tail=0) {
    const rows=text.split('\n');
    c.save();c.translate(x,y);c.lineJoin='round';c.lineWidth=Math.max(3,w*.008);
    c.strokeStyle=ink;c.fillStyle=paper;
    const rx=w/2,ry=h/2;
    c.beginPath();
    if(style==='burst'){
      for(let i=0;i<48;i++){
        const a=i*Math.PI/24, r=i%2?.88:1.06+.045*Math.cos(7*a);
        c.lineTo(rx*r*Math.cos(a),ry*r*Math.sin(a));
      }
      c.closePath();
    }else c.ellipse(0,0,rx,ry,0,0,Math.PI*2);
    c.fill();c.stroke();
    if(style==='thought'){
      for(let i=0;i<2;i++){
        c.beginPath();c.arc(tail*w+i*13,ry*(1.13+.28*i),ry*(.14-i*.055),0,Math.PI*2);
        c.fill();c.stroke();
      }
    }else if(style!=='burst'){
      c.beginPath();c.moveTo(tail*w-w*.06,ry*.96);c.lineTo(tail*w+w*.06,ry*1.38);
      c.lineTo(tail*w+w*.035,ry*.94);c.fill();c.stroke();
    }
    const size=h*(rows.length>1?.26:.39);
    rows.forEach((s,i)=>type(c,s,0,(i-(rows.length-1)*.5)*size*1.25,size,w*.79));
    c.restore();
  }
  function lettering(c,word,x,y,size,angle,accent,t){
    if(!word)return;
    c.save();c.translate(x,y);c.rotate(angle);
    const pop=1+.12*Math.sin(clamp(t*3.2)*Math.PI);
    c.scale(pop,pop);
    type(c,word,4,6,size,size*2.6,ink,13);
    type(c,word,0,0,size,size*2.6,accent,4);c.restore();
  }
  function actor(c,image,member,x,base,size,time,active,open,beat){
    if(!image)return;
    const slot=member.slot, alt=member.pose==='reaction';
    const phase=time*2.25+slot*1.7;
    const lift=3.6*Math.sin(phase-.22*Math.sin(phase));
    const kick=beat*(alt?23:10);
    c.save(); c.translate(x,base);c.scale(size/512,size/512);
    c.rotate(.012*Math.sin(phase-.4)+(active?-.026:.021)*beat);
    c.translate(-256,-512-lift-kick);
    c.drawImage(image,slot*512,alt?512:0,512,512,0,0,512,512);
    // Open only the small, neutral mouth. The reaction poses retain their painted mouths.
    if(active && !alt && open>.07){
      const [mx,my,rot]=mouth[slot];
      c.save();c.translate(mx,my);c.rotate(rot);
      c.beginPath();c.moveTo(-11,-1);c.quadraticCurveTo(0,3-7*open,11,-1);
      c.quadraticCurveTo(0,3+22*open,-11,-1);c.fillStyle='#9e4547';c.fill();
      c.clip();c.fillStyle='#ff9691';c.beginPath();c.ellipse(0,11*open,8,5,0,0,Math.PI*2);c.fill();
      c.restore();
    }
    c.restore();
  }
  function panel(c,s,get,x,y,w,h,t,elapsed,open,mini=false){
    const wide=w>h*1.3, idx=s.speaker||0, cast=s.cast;
    const slot=cast[idx].slot, count=cast.length, impact=s.bubble==='burst';
    c.save();c.translate(x,y);
    box(c,8,10,w,h,4,ink);c.save();c.beginPath();c.rect(0,0,w,h);c.clip();
    screen(c,w,h,slot,impact,t);
    const groupX=w*(wide?(count===1?.72:.702):.5);
    const size=wide?(count===1?h*.95:Math.min(w*.34,h*.86)):Math.min(h*.77,w*(count===1?.98:count===2?.75:.62));
    const beat=mini?0:Math.sin(clamp(elapsed/.45)*Math.PI);
    const scale=mini?1:1+.035*ease(elapsed/2);
    const order=cast.map((_,i)=>i).filter(i=>i!==idx).concat(idx);
    for(const i of order){
      const m=cast[i],active=i===idx;
      const cx=groupX+(i-(count-1)/2)*w*(wide?.17:count===2?.39:.30);
      const d=size*scale*(active?1:.9);
      const enter=mini?1:ease((elapsed-i*.035)/.32);
      actor(c,get(m.src),m,cx,h+d*(.11+.19*(1-enter))-(active?0:d*.036),d,t,active,open,beat);
    }
    const bw=w*(wide?.39:impact?.72:.8);
    const bh=wide?h*.37:h*(mini?.32:.247);
    balloon(c,s.line,wide?w*.242:w*.5,wide?h*.45:h*(mini?.2:.194),bw,bh,s.bubble,
            wide?.13:count===2?.12:-.06);
    if(mini && s.sfx && !wide){
      lettering(c,s.sfx,w*(count>1?.82:.15),h*.43,27,-.17,palettes[slot][1],1);
    }
    if(!mini) {
      const name=cast[idx].name, nw=252;
      box(c,wide?77:66,h-139,nw,82,9,ink);
      type(c,name,(wide?77:66)+nw/2,h-97,44,nw-26,paper);
      lettering(c,s.sfx,wide?w*.321:w*(count>1?.81:.17),wide?h*.785:h*(count===1?.46:.414),
                wide?86:67,-.22,palettes[slot][1],elapsed);
    }
    c.restore();c.lineWidth=mini?6:10;c.strokeStyle=ink;c.strokeRect(0,0,w,h);c.restore();
  }
  function headline(c,title,x,y,w,step){
    c.save();c.translate(x,y);c.rotate(-.025);
    box(c,-w/2,-8,w,33,1,'#ffc346');
    type(c,title,0,-19,91,w-40,ink,9);
    c.restore();
    if(step){
      for(let i=0;i<4;i++)box(c,x-92+49*i,y+58,36,9,3,i<=(step-1)%4?red:'#cbb9a5');
    }
  }
  function render(c,comp,t,p,get){
    const s=comp.dialogue_stage, w=c.canvas.width,h=c.canvas.height, wide=w>h;
    sheet(c,w,h);
    if(s.layout==='comic_poster'){
      if(s.panels?.length===4){
        headline(c,s.title,540,200,845);
        s.panels.forEach((b,i)=>{
          const image=get(s.cast[0].src);
          panel(c,b,()=>image,58+(i%2)*491,300+Math.floor(i/2)*528,468,503,0,1,0,true);
        });
        return;
      }
      screen(c,w,h,2,true,0);
      const m=s.cast[0];
      actor(c,get(m.src),m,540,1528,1040,0,false,0,0);
      headline(c,s.title,540,415,810);
      lettering(c,'?!',203,637,121,-.32,red,1);
      return;
    }
    const duration=comp.sceneSeconds||3, elapsed=duration*p, active=duration-(s.recap||0);
    const page=s.page?.length===4 && elapsed>=active;
    headline(c,s.title,w/2,wide?142:407,wide?755:736,s.step);
    if(page){
      const pw=wide?797:445, ph=wide?339:425, gap=22;
      s.page.forEach((b,i)=>{
        const u=ease((elapsed-active-i*.054)/.19);
        const x=w/2-pw-gap/2+(i%2)*(pw+gap), y=(wide?246:504)+Math.floor(i/2)*(ph+gap);
        c.save();c.globalAlpha=u;
        panel(c,b,get,x,y+18*(1-u),pw,ph,t,1,0,true);c.restore();
      });
    }else{
      const a=CinePortrait.state(s,s.speaker||0,t,clamp(elapsed/active),active);
      const dy=24*(1-(s.ease ? CineCore.applyEase(elapsed/.23,s.ease) : ease(elapsed/.23)));
      panel(c,s,get,wide?115:73,(wide?246:503)+dy,wide?1690:934,wide?706:1010,t,elapsed,a.open);
    }
    if(s.footer && (page || (!s.recap && p>.65))){
      const y=wide?1017:1443;
      box(c,w/2-254,y-39,508,77,36,ink);
      type(c,s.footer,w/2,y,42,470,paper);
    }
  }
  return {render,panel,balloon,lettering,actor};
})();
