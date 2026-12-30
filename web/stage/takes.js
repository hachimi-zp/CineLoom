// V14. All poses and camera coordinates come from film time, including seeks.
window.CineTakes = (() => {
  'use strict';
  const C = window.CineCore, ink='#132e32', red='#c9362e', jade='#007a65', paper='#fffdf5';
  const sat = x => C.clamp(x,0,1), ease=(x,e='33/100')=>C.applyEase(sat(x),e);
  const tau = 2*Math.PI;
  function box(g,x,y,w,h,r,color,stroke,lw=5) {
    g.beginPath();g.roundRect(x,y,w,h,r);g.fillStyle=color;g.fill();
    if(stroke){g.strokeStyle=stroke;g.lineWidth=lw;g.stroke();}
  }
  function shape(g,pts,col,stroke,width=6) {
    g.beginPath();pts.forEach(([x,y],i)=>i?g.lineTo(x,y):g.moveTo(x,y));g.closePath();
    g.fillStyle=col;g.fill();
    if(stroke){g.lineWidth=width;g.strokeStyle=stroke;g.stroke();}
  }
  function text(g,s,x,y,size,col=ink,w=1800,align='center',weight=900) {
    g.font=weight+' '+size+'px "PingFang SC","Microsoft YaHei",sans-serif';
    g.textAlign=align;g.textBaseline='middle';g.fillStyle=col;g.fillText(s,x,y,w);
  }
  function star(g,x,y,r,color) {
    shape(g,Array.from({length:8},(_,i)=>{
      const a=i*tau/8, d=i%2?r*.26:r;
      return [x+d*Math.cos(a),y+d*Math.sin(a)];
    }),color);
  }
  // Torso lean, head tilt, wrist rotation, lift and horizontal travel. Radians,
  // then pixels on the 512-unit rig. Short secondary impulses overlap the hold.
  const actions={
    breathe:[0,0,0,0,0], nod:[0,.062,.02,4,0], tilt:[.016,-.075,.035,3,-3],
    wave:[-.02,.018,.13,8,0], point:[.026,-.035,-.125,4,10], present:[-.015,.034,.08,0,-6],
    raise:[-.044,.009,.16,11,0], show:[.02,-.032,.094,7,13],
    chin:[.008,-.048,-.09,-4,0], fold:[-.015,.021,-.043,-6,-6],
    read:[.027,.063,-.025,-12,3], tap:[0,.013,.056,-3,2],
    shock:[-.048,-.055,.12,20,-19], question:[.04,.062,-.063,3,20],
    sigh:[.008,.058,-.06,-14,0], proud:[-.018,-.047,.042,9,-2],
    give:[.025,.034,-.081,4,26], receive:[-.018,.035,.057,-2,-15],
    flip:[.01,.037,.119,2,7], write:[.039,.068,-.08,-8,9],
    freeze:[0,0,0,0,0], peek:[.072,-.074,.065,4,74],
    slam:[.045,.054,-.14,-22,10], retreat:[-.05,-.026,.09,-15,-85]
  };
  const styles={
    gpt:[1,.19],claude:[.62,.34],gemini:[1.04,.16],
    deepseek:[.46,.39],qwen:[.82,.14],kimi:[.72,.29]
  };
  function pose(m,t,d,voice) {
    const beat=m.beats?.find(b=>t>=b.t && t<b.t+b.duration);
    const name=beat?.action || m.action || 'breathe', u=t-(beat?.t||0), len=beat?.duration||d;
    const [gain,rise]=styles[m.name.toLowerCase()] || [.8,.24];
    const v=actions[name], phase=sat(u/len);
    const env=ease(u/Math.min(len*.42,rise),'56/88')*ease((len-u)/Math.min(.36,len*.35));
    const amp=gain*env, cycle=Math.sin(u*10);
    const a=CinePortrait.state({cast:[m],speaker:-1},0,t,phase,len);
    const still=name==='freeze';
    const jolt=name==='shock'||name==='slam'?1+.65*Math.sin(21*u)*Math.exp(-4*u):1;
    const wrist=['wave','tap','write','flip'].includes(name)?cycle:1;
    a.lift=(still?0:a.lift)+v[3]*amp*jolt;
    a.head=still?0:.012*Math.sin(2*t)+amp*v[1]*(name==='nod'?cycle:1);
    a.hand=still?0:v[2]*amp*wrist+.009*Math.sin(2*t);
    a.other=still?0:-a.hand*.45+.014*Math.sin(2*t-.2);
    a.hair=still?0:.017*Math.sin(t*2-.4)+a.head*.27;
    a.fringe=still?0:.013*Math.sin(t*2-.9)-a.head*.2;
    a.pendant=still?0:.054*Math.sin(t*3-.6)-a.head*.3;
    if(still)a.hem=0;
    a.open=voice;a.mood=name==='shock'?'surprised':name==='proud'?'smile':'talk';
    a.dx=v[4]*amp;a.lean=v[0]*amp*jolt;
    a.action=name;a.progress=phase;a.weight=env;
    if(name==='fold'){a.hand=-.17*amp;a.other=.11*amp;}
    if(name==='chin')a.hand=.23*amp;
    if(name==='raise')a.hand=.22*amp;
    return a;
  }
  // Graphic inserts follow the performing wrist rather than the screen.
  // The paper is local to the pose; no scene-level prop ownership is implied.
  function insert(g,m,a) {
    const {action,progress:u,weight:v}=a;
    if(v<.01)return;
    const def=CinePortrait.profiles[m.src.split('/').pop().replace(/\.png$/,'')];
    const joint=def?.layers.find(l=>l.id==='hand');
    if(!joint)return;
    const [x,y]=joint.pivot;
    g.save();g.translate(x,y);g.rotate(a.hand);g.translate(-x,-y);
    const gem=m.src.includes('gemini'), gpt=m.src.includes('gpt');
    const wx=gem?382:gpt?72:150, wy=gem?305:gpt?331:288;
    g.translate(wx,wy);g.globalAlpha*=v;
    if(['read','flip'].includes(action)){
      g.translate((256-wx)*.88,72);g.rotate(-a.lean);
      for(const side of [-1,1]){
        g.save();g.scale(side,1);
        shape(g,[[0,0],[109,-21],[105,91],[0,119]],'#643d31',ink,2);
        shape(g,[[0,-7],[106,-29],[100,84],[0,111]],paper,ink,1.5);
        for(let i=0;i<6;i++)shape(g,[[11,7+i*14],[90,-9+i*14],[90,-7+i*14],[11,9+i*14]],'#ad9782');
        g.restore();
      }
      if(action==='flip'){
        const dx=99*Math.cos(Math.PI*ease((u-.18)/.6,'63/73'));
        shape(g,[[0,-7],[dx,-37],[dx,77],[0,111]],paper,'#866353',1.4);
      }
    }else if(['show','receive','give'].includes(action)){
      const dir=gem?1:-1;
      const shift=action==='give'?ease(u):action==='receive'?1-ease(u):0;
      g.translate(dir*shift*92,-91);g.rotate(dir*.09);
      box(g,-80,-47,160,106,5,paper,ink,2);
      box(g,-65,-30,60,9,1,jade);
      for(let i=0;i<3;i++)box(g,-65,-9+i*17,128,3,1,'#9bb6b1');
      if(m.label)text(g,m.label,0,7,22,ink,134);
    }else if(['point','write','tap'].includes(action)){
      g.scale(gem?-.36:.36,.36);
      const writing=action==='write';
      const px=-107+(writing?75*u:0),py=action==='point'? -102:128;
      pencil(g,px,py+(writing?11*Math.sin(u*44):0),action==='point'?.77:-.93);
      if(writing){
        g.beginPath();g.moveTo(-107,128);
        for(let j=0;j<=u*48;j++)g.lineTo(-107+75*j/48,128+11*Math.sin(j*44/48));
        g.strokeStyle=red;g.lineWidth=4;g.stroke();
      }
    }else if(action==='slam'){
      for(let i=0;i<5;i++)star(g,-45+i*22,39+Math.sin(i)*10,9*Math.sin(u*Math.PI),red);
    }
    g.restore();
  }
  function actor(g,m,im,x,y,s,t,d,voice,mirror) {
    if(!im)return;
    const a=pose(m,t,d,voice);
    const face=CinePortrait.profiles[m.src.split('/').pop().replace(/\.png$/,'')]?.mouth||[256,245];
    g.save();g.translate(x,y);g.scale(mirror?-s:s,s);
    g.translate(a.dx,-a.lift*.55);g.rotate(a.lean);
    g.translate(-face[0],50-face[1]);
    CinePortrait.draw(g,im,m,a);
    insert(g,m,a);
    g.restore();
  }
  function probe(k,t) {
    const span=k.shot==='reaction'?.22:k.shot==='pullback'?1.1:.54;
    if(t<span)return [k.ease||'56/86',sat(t/span)];
    if(k.badge && t>=k.badge.at && t<k.badge.at+.14)return ['0/100',(t-k.badge.at)/.14];
    if(k.turn && t>k.duration-.34)return ['100/0',sat(1+(t-k.duration)/.34)];
    for(const l of k.lines||[])if(t>=l.start && t<l.start+.16)return ['0/100',(t-l.start)/.16];
    if(k.shot==='follow'||k.shot==='rack')return ['64/72',sat(t/k.duration)];
    return [null,1];
  }

  const dotTiles=new Map();
  function dots(g,color) {
    if(!dotTiles.has(color)){
      const tile=document.createElement('canvas');tile.width=tile.height=24;
      const c=tile.getContext('2d');c.fillStyle=color;
      for(const i of [6,18]){c.beginPath();c.arc(i,i,2.25,0,tau);c.fill();}
      dotTiles.set(color,tile);
    }
    g.fillStyle=g.createPattern(dotTiles.get(color),'repeat');g.fillRect(-300,-200,2600,1550);
  }
  function rays(g,x,y,t,col,n=60) {
    g.save();g.translate(x,y);g.rotate(.026*t);
    for(let i=0;i<n;i++){
      g.rotate(tau/n);const r=75+(i*137%275);
      shape(g,[[r,0],[2100,4],[2100,38+(i*53)%90]],col);
    }
    g.restore();
  }
  function fx(g,id,x,y,s,t,color) {
    g.save();g.translate(x,y);g.scale(s,s);
    if(id==='sweat'){
      g.translate(131,-29+22*ease(t/.45));g.fillStyle='#72cce5';g.strokeStyle=ink;g.lineWidth=3;
      const drop=new Path2D('M0 -34 Q-36 14 0 17 Q33 15 0 -34');g.fill(drop);g.stroke(drop);
    }else if(id==='deadpan'){
      text(g,'•••',130,-100,35,ink);
    }else if(id==='shock'){
      g.rotate(.15);text(g,'!?',155,-119,66,red);
    }else if(id==='shine'||id==='idea'){
      for(const [a,b,r] of [[122,-110,26],[-117,-50,17],[106,12,11]])
        star(g,a,b,r*(1+.18*Math.sin(6*t+a)),id==='idea'?'#ed9d13':color);
    }
    g.restore();
  }
  function bubble(g,l,x,y,w,target,t,color) {
    const style=l.style||'say', words=l.text.split('|');
    const size=Math.min(w<650?55:88,w*.84/Math.max(...words.map(v=>v.length)));
    const h=size*1.21*words.length+86;
    const u=ease((t-l.start)/.16,'0/100'), sign=target<x?-1:1;
    const bg=style==='aside'?ink:paper;
    g.save();g.translate(x,y);g.scale(.84+.16*u,.84+.16*u);g.globalAlpha*=u;
    if(style==='whisper')g.setLineDash([13,9]);
    if(style==='yell'){
      const pts=Array.from({length:40},(_,i)=>{
        const a=tau*i/40, r=i%2?1:1.13+(i%3)*.04;
        const pow=v=>Math.sign(v)*Math.pow(Math.abs(v),.56);
        return [pow(Math.cos(a))*w*.5*r,pow(Math.sin(a))*h*.53*r];
      });
      shape(g,pts,paper,ink,7);
    }else{
      box(g,-w/2+8,-h/2+11,w,h,style==='think'?h/2:47,ink);
      box(g,-w/2,-h/2,w,h,style==='think'?h/2:47,bg,ink);
      if(style==='think'){
        for(let j=0;j<2;j++)box(g,sign*(w*.39+j*40)-13,h*.44+j*35,34-j*12,34-j*12,20,paper,ink,4);
      }else{
        const tip=Math.sign(target-x)*Math.min(w*.43,Math.abs(target-x));
        const a=sign*w*.24;
        g.beginPath();g.moveTo(a,h*.5-5);g.lineTo(tip,h*.5+88);g.lineTo(a+sign*130,h*.5-5);
        g.fillStyle=bg;g.fill();g.strokeStyle=ink;g.stroke();
      }
    }
    g.setLineDash([]);
    words.forEach((line,i)=>{
      const hot=l.hot || '', j=hot?line.indexOf(hot):-1;
      const yy=(i-(words.length-1)/2)*size*1.21;
      const fg=style==='aside'?paper:ink;
      const accent=style==='aside'?'#ffe185':color;
      if(j<0) text(g,line,0,yy,size,fg,w*.88);
      else {
        const parts=[line.slice(0,j),hot,line.slice(j+hot.length)];
        g.font='900 '+size+'px "PingFang SC","Microsoft YaHei",sans-serif';
        let left=-g.measureText(line).width/2;
        for(let k=0;k<3;k++){text(g,parts[k],left,yy,size,k===1?accent:fg,w,'left');left+=g.measureText(parts[k]).width;}
      }
    });
    g.restore();
  }
  function pencil(g,x,y,a) {
    g.save();g.translate(x,y);g.rotate(a);
    g.shadowColor='#56241e66';g.shadowOffsetY=13;g.shadowBlur=16;
    shape(g,[[0,0],[78,-21],[510,-21],[510,21],[78,21]],'#ffd49b',ink,3);
    g.shadowColor='transparent';
    shape(g,[[0,0],[28,-7],[28,7]],red);
    box(g,75,-21,410,42,1,'#be3229');box(g,75,-17,404,9,1,'#ff8571');
    box(g,76,9,410,12,0,'#832a29');box(g,465,-22,28,44,1,'#dfba67');
    box(g,490,-22,42,44,6,ink);g.restore();
  }

  function sheet(g,p,x,y,s,a,t,follow) {
    g.save();g.translate(x,y);g.rotate(a);g.scale(s,s);
    g.shadowColor='#16282c44';g.shadowOffsetY=24;g.shadowBlur=33;
    box(g,-433,-309,866,618,13,'#e3dac4',ink,4);g.shadowColor='transparent';
    box(g,-433,-325,866,630,12,paper,ink,5);
    text(g,p.heading||'全国甲卷   /   理科数学',-362,-252,32,ink,590,'left');
    text(g,'01',349,-252,42,jade);
    box(g,-366,-207,732,4,0,ink);
    for(let i=0;i<5;i++)box(g,-366,-116+i*78,732,2,0,'#cbd4cb');
    const extra=p.reply?.split('，')||['我选 C'];
    const mark=ease((t-(p.reveal??0))/.34,'76/80');
    const base=extra[0], tail=extra.slice(1).join('，');
    text(g,base,tail?-185:0,-31,96,ink,335);
    if(tail){
      g.save();g.globalAlpha*=mark;text(g,'，'+tail,133,-31,88,ink,398);g.restore();
    }
    const dest=tail?290:110;
    const u=ease((t-(p.circle??.3))/.43,'68/78');
    const angle=-Math.PI*.74+u*tau*1.07;
    if(u>0){
      g.beginPath();g.ellipse(dest,-33,65,73,-.1,-Math.PI*.74,angle);
      g.strokeStyle=p.color||red;g.lineWidth=8;g.lineCap='round';g.stroke();
    }
    const stamp=ease((t-(p.stamp??.9))/.14,'0/100');
    if(stamp && p.label){
      g.save();g.translate(221,179);g.rotate(-.14);g.scale(1.5-.5*stamp,1.5-.5*stamp);
      g.globalAlpha*=stamp;box(g,-133,-69,266,138,10,paper,p.color,8);
      box(g,-123,-59,246,118,6,paper,p.color,2);
      text(g,p.label,0,0,89,p.color,212);g.restore();
    }
    if(p.foot)text(g,p.foot,-359,190,31,jade,367,'left',750);
    if(follow){
      const leave=ease((t-(p.circle??.3)-.53)/.47,'65/82');
      const xx=dest+65*Math.cos(angle)+650*leave;
      pencil(g,xx,-32+73*Math.sin(angle)-370*leave,-.82+.08*u);
    }
    g.restore();
  }
  function rects(layout) {
    switch(layout){
      case 'strip':return [[0,0,628,1080],[646,0,628,1080],[1292,0,628,1080]];
      case 'lead':return [[0,0,1130,1080],[1148,0,772,530],[1148,548,772,532]];
      case 'duo':return [[0,0,952,1080],[968,0,952,1080]];
      case 'slash':return [[0,0,1070,1080],[850,0,1070,1080]];
      case 'inset':return [[0,0,1920,1080],[1310,486,530,487]];
      default:return [[0,0,1920,1080]];
    }
  }
  function panel(g,k,m,i,r,im,t,line,volume) {
    const [x,y,w,h]=r, wide=w>1200, left=m.side!=='right', dir=left?1:-1;
    const color=m.color||jade;
    const z=ease((t-i*.08)/.32,'33/100');
    const mood=m.fx, shock=mood==='shock';
    g.save();g.translate(x,y);
    if(k.layout==='inset'&&i)g.rotate(-.055);
    const angle=k.layout==='slash'?238:0;
    const corners=i?[[angle,0],[w,0],[w,h],[0,h]]:[[0,0],[w,0],[w-angle,h],[0,h]];
    shape(g,corners,m.paper||'#bde6dd',ink,12);
    g.clip();
    if(mood==='deadpan')g.filter='grayscale(1)';
    const faceX=w*(wide?(left?.262:.738):.5)+(angle?(i?61:-61):0);
    const faceY=h*(wide?.45:k.title?.327:.445);
    const bump=k.shot==='reaction'?1+.105*ease(t/.23,'78/88'):1;
    const s=Math.min(h/496,w/322)*bump*(m.zoom||1);
    dots(g,color+'38');
    rays(g,faceX,faceY,t,'#ffffff72',shock?79:36);
    if(mood==='tension'||shock)rays(g,faceX,faceY,t,ink+'23',68);
    if(shock&&t<.1){g.fillStyle='#fffbef';g.globalAlpha=1-t*10;g.fillRect(0,0,w,h);g.globalAlpha=1;}
    const enter=(1-z)*((k.layout==='strip'||k.layout==='lead')?195:58);
    const mx=faceX-enter*dir+dir*16*Math.sin(t*.96)+(k.breakout && i===0?190:0);
    const mirror=m.mirror??left;
    actor(g,m,im,mx,faceY,s,t,k.duration,line?.speaker===i?volume:0,mirror);
    fx(g,mood,mx,faceY,s,t,color);
    if(!k.title){
    const nx=wide?(left?117:w-435):w/2-128;
    g.save();g.translate(nx,wide?h-153:82);g.rotate(-.043);
    box(g,7,7,256,73,7,paper);box(g,0,0,256,73,7,ink);
    star(g,39,36,21,m.paper||'#ace1d4');text(g,m.name,146,36,35,paper,176);
    g.restore();
    }
    if(line?.speaker===i && !line.caption && k.layout!=='strip'){
      const size=wide?(shock?685:774):Math.min(635,w*.72);
      const bx=wide?w*(left?.70:.30):w/2+(angle?(i?98:-98):0);
      const by=wide?h*.38:h*.724;
      bubble(g,line,bx,by,size,mx,t,shock?red:color);
    }
    g.restore();
    if(k.breakout && !i && k.layout==='slash' && line?.speaker!==0){
      g.save();g.beginPath();g.rect(0,0,w+94,h*.63);g.clip();
      actor(g,m,im,mx,faceY,s,t,k.duration,line?.speaker===i?volume:0,mirror);
      g.restore();
    }
  }
  function title(g,k,t) {
    const u=ease(t/.48,'60/85');
    g.save();g.translate(960,788+(1-u)*95);g.rotate(-.038);g.scale(.71+.18*u,.71+.18*u);
    box(g,-735+11,-235+16,1470,470,14,ink);
    box(g,-735,-235,1470,470,14,paper,ink,9);
    box(g,-658,-131,1316,3,0,ink);
    text(g,k.kicker||'特别企划',-652,-180,36,jade,930,'left');
    for(let i=0;i<9;i++)box(g,463+i*23,-199,6+i%3*3,33,1,ink);
    text(g,k.title[0],0,-23,134,ink,1330);
    const v=ease((t-.22)/.53,'70/80');
    box(g,-626,78,1252*v,115,4,jade);
    if(v>.1){g.save();g.beginPath();g.rect(-626,74,1252*v,126);g.clip();
      text(g,k.title[1],0,135,82,paper,1190);g.restore();}
    star(g,718,-224,74,red);star(g,718,-224,29,paper);
    g.restore();
  }
  function draw(g,a,clock,image,W,H) {
    const k=a.take, t=Math.max(0,clock-a.scene_start),d=k.duration;
    const cast=k.cast||[], layout=k.layout||'solo', shot=k.shot;
    const line=k.lines?.find(l=>l.start<=t && t<l.end);
    const j=t*30,i=Math.floor(j), levels=a.levels||[];
    const volume=levels.length?C.lerp(levels[i]||0,levels[i+1]||0,j-i)/100:0;
    const scale=Math.min(W/1920,H/1080), u=ease(t/d,'54/73');
    g.save();g.fillStyle=paper;g.fillRect(0,0,W,H);
    g.translate(W/2,H/2);g.scale(scale,scale);g.translate(-960,-540);
    g.beginPath();g.rect(0,0,1920,1080);g.clip();
    g.save();
    const push=shot==='pullback'?1+.32*(1-ease(t/1.12,'38/90')):
      shot==='reverse'?1.05+.029*u:1.042+.027*u;
    g.translate(960,540);g.scale(push,push);g.translate(-960,-540);
    g.fillStyle='#f2efe3';g.fillRect(-250,-200,2450,1540);
    g.strokeStyle='#214f491a';g.lineWidth=2;g.beginPath();
    for(let q=-300;q<2300;q+=54){g.moveTo(q+47*u,-100);g.lineTo(q+47*u,1300);g.moveTo(-120,q);g.lineTo(2220,q);}g.stroke();
    if(cast.length){
      g.fillStyle=ink;g.fillRect(0,0,1920,1080);
      const rect=rects(layout);
      cast.forEach((m,n)=>{
        if(shot==='shoulder'&&n===1)return;
        panel(g,k,m,n,rect[n],image(m.src),t,line,volume);
      });
      if(shot==='shoulder'){
        const m=cast[1], left=cast[0].side==='right';
        g.save();g.filter='blur(12px)';
        actor(g,m,image(m.src),left?-85-80*u:2005+80*u,1036,3.61,t,d,0,!left);
        g.restore();
      }
    }
    const pages=k.papers||[];
    if(pages.length){
      const both=pages.length===2;
      const move=shot==='follow'?ease(t/.95,'58/83'):0;
      pages.forEach((p,n)=>{
        const x=both?509+n*902:shot==='follow'?1140-420*move:960;
        const y=both?547+Math.sin(2*t+n)*9:555;
        g.save();
        if(shot==='rack'&&t<.56)g.filter='blur('+15*(1-ease(t/.56))+'px)';
        sheet(g,p,x,y,both?.94:shot==='pov'?1.36:1.24,(both?(n?.052:-.052):-.06)+.016*u,t,shot==='follow');
        g.restore();
      });
      if(shot==='rack'){
        g.save();g.filter='blur('+12*ease(t/.7)+'px)';pencil(g,1180+320*u,822,-.69);g.restore();
      }
    }
    g.restore();
    if(k.bridge){
      const f=ease(t/d,'54/73');
      pencil(g,250+990*f,822-240*Math.sin(Math.PI*f),-.34+.3*f);
    }
    if(k.badge){
      const v=ease((t-(k.badge.at||0))/.14,'0/100');
      if(v>0){
        g.save();g.translate(1326,755);g.rotate(-.15);
        g.globalAlpha=v;g.scale(1.7-.7*v,1.7-.7*v);
        box(g,-233,-106,466,212,15,paper,red,13);
        box(g,-214,-90,428,180,7,paper,red,4);
        text(g,k.badge.text,0,0,141,red,392);
        g.restore();
      }
    }
    if(k.title)title(g,k,t);
    if(k.tag){
      g.save();g.translate(82,76);box(g,0,0,365,56,5,ink);
      text(g,k.tag,182,29,28,paper,328);g.restore();
    }
    if(line && (line.speaker==null||line.caption||layout==='strip')&&!k.title){
      const label=line.text.replaceAll('|','');
      const w=Math.min(1650,Math.max(386,label.length*53+98));
      box(g,960-w/2,914,w,95,15,ink);text(g,label,960,962,49,paper,w-69);
    }
    if(shot==='wipe'&&t<.48){
      const x=2120+2360*ease(t/.48,'0/100');
      shape(g,[[x-2260,0],[x-108,0],[x-285,1080],[x-2420,1080]],paper,ink);
    }
    if(k.turn){
      const v=ease((t-d+.34)/.34,'100/0');
      if(v>0){
        g.save();g.translate(2180-2390*v,0);g.rotate(-.12);
        box(g,0,-128,2420,1580,24,paper,ink);
        for(let y=12;y<1500;y+=87)box(g,83,y,2330,3,0,'#b3c8c0');
        box(g,152,-100,6,1590,0,red);
        if(k.turn==='page')shape(g,[[0,0],[232*v,0],[0,1080]],'#e2d9c3',ink);
        g.restore();
      }
    }
    g.restore();
  }
  return {draw,probe,pose,actions};
})();
