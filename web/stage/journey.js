// Spatial Atlas props for a cloud request, all sampled from the film clock.
window.CineJourney = (() => {
  'use strict';
  const C=window.CineCore, TAU=Math.PI*2;
  const ink='#17232A', teal='#08765F', gold='#FFA33A', coral='#CF4B2C', plum='#6354A4';
  const ease=(t,d,s='53/77')=>C.applyEase(C.clamp(t/d,0,1),s);
  const mix=(a,b,t)=>a+(b-a)*t;
  function line(g,pts,c,w=2) {
    g.strokeStyle=c;g.lineWidth=w;g.lineCap='round';g.lineJoin='round';g.beginPath();
    pts.forEach(([x,y],i)=>i?g.lineTo(x,y):g.moveTo(x,y));g.stroke();
  }
  function dot(g,x,y,r,c) {g.beginPath();g.arc(x,y,r,0,TAU);g.fillStyle=c;g.fill();}
  function box(g,x,y,w,h,r,c,border) {
    g.beginPath();g.roundRect(x,y,w,h,r);g.fillStyle=c;g.fill();
    if(border){g.lineWidth=2;g.strokeStyle=border;g.stroke();}
  }
  function text(g,msg,x,y,sz,c=ink,max=1100,mono=false) {
    g.font='800 '+sz+'px '+(mono?'Menlo,':'')+'"PingFang SC","Microsoft YaHei",sans-serif';
    g.textBaseline='middle';g.textAlign='center';g.fillStyle=c;g.fillText(msg,x,y,max);
  }
  function plane(g,x,y,r,a) {
    g.save();g.translate(x,y);g.rotate(a);g.scale(r,r);
    for (const [col,pts] of [['#8F3519',[[-30,0],[-36,36],[58,0]]],
      ['#FFC56C',[[-62,-31],[66,0],[-25,0]]],['#F36429',[[-50,34],[-25,0],[66,0]]],
      ['#FFF1CD',[[-25,0],[-36,30],[-12,6],[66,0]]]]) {
      g.beginPath();pts.forEach(([x,y],i)=>i?g.lineTo(x,y):g.moveTo(x,y));g.closePath();
      g.fillStyle=col;g.fill();g.strokeStyle='#983B1D';g.lineWidth=1.4;g.stroke();
    }
    g.restore();
  }
  function position(f,q) {
    const v=ease(q,1,'56/72'),lift=Math.sin(Math.PI*v);
    return [mix(f.x1,f.x2,v),mix(f.y1,f.y2,v)+lift*f.arc,65+145*lift];
  }
  function fly(g,proj,f,t) {
    if(t<0 || t>=f.duration)return;
    const u=t/f.duration;
    const point=q=>proj(...position(f,q));
    g.save();g.globalAlpha*=Math.min(1,u*7,(1-u)*6);
    const [x,y,,s]=point(u), b=point(Math.min(.999,u+.01));
    if(f.trail!==false){g.setLineDash([9,8]);line(g,Array.from({length:29},(_,i)=>point(u*i/28)),coral,3);}
    g.setLineDash([]);plane(g,x,y,C.clamp(s*1.45,.8,2.25),Math.atan2(b[1]-y,b[0]-x));g.restore();
  }
  const dark={top:'#536473',front:'#192633',left:'#0F1B27',right:'#293D4D',back:ink,edge:'#859298',brushed:true};
  const light={...dark,top:'#FFFEF6',front:'#CFD7D5',left:'#9CAEA9',right:'#D9E1DA',edge:'#647371'};
  const jade={...dark,top:'#0D9674',front:'#055B49',left:'#053F34',right:'#117561',edge:'#9ACCBF'};
  function keyboard(g,P,n,t,D,showPlane) {
    const x=n.wx,y=n.wy;
    D.foot(g,P,x,y,655,270,55);
    D.drawBox3D(g,P,x-323,y-130,0,646,260,24,light);
    const rows=['QWERTYUIOP','ASDFGHJKL','ZXCVBNM'];
    for(let j=0;j<4;j++) {
      const chars=j===3?['⌥','','⌘','发送']:Array.from(rows[j]);
      let left=x-291+j*11;
      chars.forEach((ch,i)=>{
        const hit=ch==='发送', w=j<3?52:[53,267,53,127][i];
        const ty=y-113+j*59,age=t-(hit?1.38:(i+j*2)*.092);
        const dz=22-13*Math.sin(Math.PI*C.clamp(age/.29,0,1));
        D.drawBox3D(g,P,left,ty,24,w,49,dz,hit?jade:light);
        const [a,b,,s]=P(left+w/2,ty+24,25+dz);
        text(g,ch,a,b,18*s,hit?'white':ink,w*s*.9,true);
        left+=w+7;
      });
    }
    if(showPlane && t>1.4) {
      const p=ease(t-1.4,2.4,'40/70'),a=P(x+201-356*p,y+85-193*p,55+p*250);
      plane(g,a[0],a[1]+7*Math.sin(t*3),a[3]*1.28,-.37);
    }
  }

  // Land mask sampled at 2° from Natural Earth 1:110m land (public domain).
  const mask=atob('/////////////////////////////////////////////////////////////wH8/////////////////////////w8A/v////////////////////////8BAAD/////fwAB////////////////AwAg/////38A4PD///////////////8AAID/////BwAA+P//////////////DwAAAP//8v8/AADg//////////////8BAAAAAMAhAA8AAPj/////////////fwAAAAAAAAB8AAAAgP/////8//////8DAAAAAAAAAAMAAAAAAMj/H/7/////AAAAAAAAAAAwAAAAAAAAgAcABP/5fwAAAAAAAAAAAAQAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAMAAAAAAAAAAAAAAAAAAAAAAAAAAAA4AAAAAAAAAAAAAAAAAAAAAAAAAAAAAAHAAAAAAAAAAAAAAAAAAAAAAAAAAAA8AAAAAAAAAAAEAAAAAAAAAAAAAAAAAAeAAAAAAAAAAAAAAAAAAAAAAAAAAAA4AEAAAAAAAAAAAAAAAAAwAAAAAAAAAA8AAAAAAAAAAAAAAAAgAAYAAAAAAAA4AUAAAAAAAAAAAAAAAAMAAMAAAAAAAB+AAAAAAAAAAAAAAAAAABgAAAAAAAA4D8AAAAAAAAAAAAAAAAfAAIAAAAAAAD8AQAAAAAAAAAAAAAB+AEQAAAAAAAAwP8AAAAA+AAAAAAA8OA/AAAAAAAAAAD8HwAAAIAfAAAAAAD//wcAAAAAAAAAwP8BAAAA/AMAAAAA+P9/AAAAAAAAAAD4PwAAAMA/AAAAAID//wcAAAAAAAAAgP8DAAAA/gcBAAAA+P8/AAAAAAAAAAD4/wAAAOD/MAAAAID//wEAAAAAAAAAgP8/AAAA/g8DAAAA8P8fEAAAAAAAAAD4/wMAAPD/cAAAAAD4fwAAAAAAAAAAwP8/AAAA/x8HAAAAgH8GAAAAAAAAAAD//wcAAPD/QwAAAADwYwACAAAAAAAA8P9/AAAA/z8EAAAAADgCAAAAAAAAAID//wcAAOD/AwAAAAAAAAAAAAAAAAAA+P//AAAA/z8AAAAAEAELBAAAAAAAAMD//x8AAPD/AwAAADgA+BAAAAAAAAAA/v//AAAA/z8AAABAgIAHAAAAAAAAAMD//wMAAPj/AwAAAOZGHQAAAAAAAAAA/P8HAADA/38AAAAwHhgAAAAAAAAAAMD/HwAAAPj/DwAAgOEFAAAAAAAAAAAA+P8BAACA//8BAAAoHAAAAAAAAAAAAID/DwAAFv7/PwAAQIMBAAAAAAAAAAAA+B8AAPD///8HAAQAAAEAAAAAAAAAAFD/AACA////fwBQgAQAAAAAAAAAAACA8AAAAPz///8MAAPIAAEAAAAAAAAAAAwAAADA////FwA4gB8EAAAAAAAAAADwAAAAAP7//78HgAP4QAAAAAAAAAAA8AMAAADA////+QF44A8EAAAAAAAAAMAzQAAAAPz//59/wA9+AQAAAAAAAAAAHoYAAADg/////Qf+8w8AAAAAAAAAAOABAwAAAPz//+//4P//TwAAAAAAAABAHwAAAACA//9//oL///8DAAAAAAAAAPoBAgAAAPj///fn////PwAAAAAAAADAPyAAAAAA/v//v/////8HAAAAAAAAAP//AQAAAOD/9/7/////fwAAAAAAAAD4/z8AAAAA/A8A//////+DAQAAAAAAwP//DwAAAIB/QPT/////P/IAAAAAAAD+//8AAAAAGC7w//////9nDAAAAAAA8P//DwAAAOADtP//////HwIBAAAAAAD///8DAAAAPGTv//////9/EAAAAAAA8P//fwAAAOCP+cD//////x8DAAAAAAD///9vAAAA4O+f/v//////AwAAAAAA8P///4MAAAD+/////////38CAAAAAID+//8vBgAA4P//////////LwAAAAAA/P///z8AAAD7//////////8CAAAAAOD//5//AwAANv//////////PxAAAAEA/v//+R8AAMBB8P///////z8ABwCAAPj//wF/AAAAGDT+////////B/AAAB7g//8HeAIAAADgx/////////9BBAD4+///f4AHwAEAAH7+/////////08PAP////8fwAIeAADA5////////////8/4/////4sf8AN4APB5/f//////////B///////4YP/AQAA/n/9v////////w/w//3npBsP8P8BAID/AHD7///////7ARgAkD/MPwD/XwAAwAAguP////c/AQgAAAAX0d4A/P8HAAAAAAPA//83AAAAAAAAABz1A+D//wAAAADAAOD/A4AbAAAAAAAMQD78//8fAEAAAAAAAAYAAAAAAAAAAGC4D////wAAHwAAAAA8AAAAAAAAAAAAgP7P//9/AAAAAAAAIAAAAAAAAAAAAAAA/gHwPwAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAA');
  const land=[];
  for(let i=0;i<16200;i++) if(mask.charCodeAt(i>>3)&(1<<(i%8))) {
    const a=(i%180*2-179)*TAU/360,b=(Math.floor(i/180)*2-89)*TAU/360;
    land.push([Math.cos(a)*Math.cos(b),Math.sin(a)*Math.cos(b),Math.sin(b)]);
  }
  function earth(g,t,span) {
    const r=231, angle=.36+t*.115, ca=Math.cos(angle),sa=Math.sin(angle);
    const orient=([x,y,z])=>{
      const f=x*ca+y*sa;
      return [r*(y*ca-x*sa),r*(.39*f-.921*z),.921*f+.39*z];
    };
    const bg=g.createRadialGradient(-110,-140,10,-50,-59,314);
    bg.addColorStop(0,'#FFFFFF');bg.addColorStop(.7,'#D8EFE5');bg.addColorStop(1,'#9DBFB9');
    g.save();g.shadowColor='#14292438';g.shadowBlur=27;g.shadowOffsetY=17;
    dot(g,0,0,r,bg);g.restore();
    g.beginPath();g.arc(0,0,r,0,TAU);g.clip();
    for(let k=-6;k<=6;k++){
      for(const meridian of [true,false]) {
        const pts=[];
        for(let i=0;i<=90;i++){
          const a=meridian?k*TAU/12:i*TAU/90;
          const b=meridian?(i/90-.5)*Math.PI:k*Math.PI/12;
          const p=orient([Math.cos(b)*Math.cos(a),Math.cos(b)*Math.sin(a),Math.sin(b)]);
          if(p[2]>=0)pts.push(p);else if(pts.length){line(g,pts,'#44857842',1);pts.length=0;}
        }
        if(pts.length)line(g,pts,'#44857842',1);
      }
    }
    g.fillStyle='#087961';g.beginPath();
    for(const v of land) {
      const [x,y,d]=orient(v);
      if(d>0){const q=1+1.85*d;g.moveTo(x+q,y);g.arc(x,y,q,0,TAU);}
    }
    g.fill();
  }
  function globe(g,t,span,story,showPlane) {
    g.save();earth(g,t,span);g.restore();
    const point=u=>[-185+369*u,57-322*Math.sin(Math.PI*u)-95*u];
    const u=ease(t-1.35,span*.65,'41/54');
    g.save();g.setLineDash([8,8]);line(g,Array.from({length:81},(_,i)=>point(i/80)),ink,2.3);g.restore();
    line(g,Array.from({length:61},(_,i)=>point(u*i/60)),coral,4);
    for(const [x,y] of [point(0),point(1)]) {
      dot(g,x,y,15+4*Math.sin(t*5),'#F875333D');dot(g,x,y,10,'white');dot(g,x,y,6,coral);
    }
    const [x,y]=point(u);
    if(showPlane)plane(g,x,y,.81,Math.atan2(-322*Math.PI*Math.cos(Math.PI*u)-95,369));
  }
  function servers(g,P,n,t,D) {
    for (const i of [-1,0,1]) {
      const x=n.wx+i*182,y=n.wy+i*22;
      D.foot(g,P,x,y,153,125,362);
      D.drawBox3D(g,P,x-76,y-60,0,152,120,356,dark);
      for(let j=0;j<10;j++) {
        const z=12+j*34,a=P(x-65,y+62,z),b=P(x+65,y+62,z);
        D.polygon(g,[a,b,P(x+65,y+62,z+26),P(x-65,y+62,z+26)],j===5&&i===0?'#217968':'#273847','#778693');
        for(let k=0;k<7;k++){
          const px=x-51+k*9;
          line(g,[P(px,y+63,z+7),P(px,y+63,z+19)],'#0D1822',3*a[3]);
        }
        for(let k=0;k<3;k++){
          const [u,v]=P(x+30+k*11,y+63,z+13);
          dot(g,u,v,2.7*a[3],Math.sin(5*t+i+j*2+k)>0?(k===0?'#F9CA55':'#70F9B9'):'#132532');
        }
      }
    }
  }
  function plaque(g,w,h,name,num) {
    g.save();g.shadowColor='#17262D2B';g.shadowBlur=26;g.shadowOffsetY=13;
    box(g,-w/2,-h/2+6,w,h,20,'#BBC5BF',ink);g.restore();
    box(g,-w/2,-h/2,w,h,20,'#FFFEF9',ink);
    text(g,name,0,40-h/2,19,teal,w-108,true);
    line(g,[[25-w/2,67-h/2],[w/2-25,67-h/2]],'#D7DCD5',1.6);
    for(let i=0;i<3;i++)dot(g,31-w/2+14*i,39-h/2,4,i===0?teal:'#C4D1CC');
    text(g,num,w/2-45,40-h/2,16,ink,54,true);
  }
  function tokens(g,t,b,story,showPlane) {
    plaque(g,890,410,'TOKENIZER    /    分词示意','04');
    const words=['请','用','六个','字','，','说','一句','晚安'];
    const split=ease(t-b[1],1.5);
    const row=ease(t-b[2]+.16,1.2);
    const num=ease(t-b[2]-2,1.85);
    const open=story ? ease(t-1.82,.81,'36/69') : 1;
    if(showPlane && open<1) {
      g.save();g.globalAlpha*=1-open;
      plane(g,0,-24-32*Math.sin(open*Math.PI),1.12,-.19);g.restore();
    }
    words.forEach((word,i)=>{
      const x=(i-3.5)*101*open,y=-24-row*26-32*Math.sin(open*Math.PI)*(i%2?1:-1);
      const col=i===2?coral:i===7?teal:ink;
      g.save();g.globalAlpha*=split;
      box(g,x-45,y-39,90,78,12,col);g.restore();
      g.save();g.globalAlpha*=open;
      text(g,word,x,y,32,split>.52?'white':col);g.restore();
      g.save();g.globalAlpha*=row;
      line(g,[[x,y+42],[x,y+70]],'#8A9B9F',1.6);
      text(g,['038','021','306','091','006','313','107','802'][i],x,y+93,24,teal,87,true);
      for(let j=0;j<6;j++){
        const v=Math.sin(3.56*i+j*2.27+1.32);
        box(g,x-40+14*j,110-Math.max(0,v)*38*num,10,1+Math.abs(v)*38*num,3,v>0?teal:'#C97746');
      }
      g.restore();
    });
    text(g,'切分、编号和向量均为示意',0,172,18,'#647077');
  }

  function attention(g,t,b){
    plaque(g,924,478,'ATTENTION    /    信息如何汇合','05');
    const entries=['隔着','八个时区','请用','六个字','说一句','晚安'];
    const hot=[3,1], phases=[ease(t-b[1]-.54,1.2),ease(t-6.3,1.32)];
    const agg=ease(t-b[2],2.8);
    const x=i=>(i-2.5)*145;
    entries.forEach((w,i)=>{
      const h=hot.indexOf(i),lit=h<0?0:phases[h],col=i===3?coral:teal;
      g.save();g.globalAlpha*=.17+.83*lit;g.lineWidth=lit*4+1.9;g.strokeStyle=lit?col:'#536D72';
      g.beginPath();g.moveTo(x(i),-60);g.bezierCurveTo(x(i),48,0,-5,0,116);g.stroke();g.restore();
      if(h>=0) {
        const v=(t*.85+i*.25)%1;
        dot(g,x(i)*(1-v)*(1-v)*(1+2*v),-60*(1-v)**3+144*v*(1-v)**2-15*v*v*(1-v)+116*v**3,6*lit,col);
      }
      box(g,x(i)-66,-120,132,63,10,lit>.5?col:'#EEF2EE');
      text(g,w,x(i),-88,25,lit>.5?'white':ink,118);
    });
    if(phases[0])text(g,'长度',229,44,23,coral);
    if(phases[1])text(g,'距离',-273,44,23,teal);
    box(g,-168,102,336,68,34,ink);
    text(g,agg>.56?'下一步的上下文':'汇集信息',0,136,26,'white');
    text(g,'关联示意  ·  非实测注意力权重',0,203,17,'#627573');
  }

  function decode(g,t,b) {
    plaque(g,802,428,'DECODE    /    生成路径示意','07');
    const u=ease(t-b[1],1.45), choice=ease(t-b[2],1.25);
    const start=mix(0,-207,u);
    for(const [j,s] of ['光','亮'].entries()){
      const y=j?116:-52;
      g.save();g.globalAlpha*=u*(j?1:1-.77*choice);
      const color=j?teal:plum;
      line(g,[[-145,34],[-38,34],[-38,y],[112,y]],color,4);
      if(j)dot(g,-38+150*choice,y,8,coral);
      box(g,112,y-59,126,118,16,j&&choice>.45?teal:'white',color);
      text(g,s,175,y,64,j&&choice>.45?'#FFFFFF':color);
      g.restore();
    }
    box(g,start-62,-25,124,118,16,ink);
    text(g,'月',start,35,64,'#FFFFFF');
    if(choice>.6){text(g,'✓',284,116,42,teal);}
  }

  function stream(g,t,b) {
    plaque(g,862,413,'STREAM    /    已生成的片段','08');
    const stages=[0,0,b[1]+.4,b[1]+.4,b[1]+2.55,b[1]+2.55];
    const last=stages.filter(x=>t>=x).length;
    for(let i=0;i<6;i++){
      const x=(i-2.5)*125;
      const u=ease(t-stages[i],.5,'28/90');
      box(g,x-56,-54+24*(1-u),112,121,13,u>.2?(i<2?ink:teal):'#E5EAE5');
      if (i>1 && u>.2){
        const y=7+24*(1-u);
        box(g,x-32,y-21,64,46,6,'#FFF7DA');
        line(g,[[x-32,y-17],[x,y+6],[x+32,y-17]],teal,3);
        dot(g,x,y+5,5,coral);
      } else text(g,u>.2?'月亮'[i]:'·',x,9+24*(1-u),58,u>.2?'white':'#8DA197');
    }
    box(g,-364,111,728,8,4,'#CDDBD5');box(g,-364,111,728*last/6,8,4,teal);
    text(g,last===6?'发送完成':'正在接收…',0,159,23,teal);
  }

  function timing(g,t,b) {
    plaque(g,872,430,'LATENCY    /    两种等待','09');
    const start=-368;
    const u=ease(t-.9,3.2), v=ease(t-b[1],3.2);
    text(g,'发出请求',start+44,-78,22);
    text(g,'首个词元',49,-78,22,coral);
    text(g,'回复完成',315,-78,22);
    line(g,[[start,-21],[365,-21]],'#D6DAD3',4);
    line(g,[[start,-21],[start+418*u,-21]],teal,6);
    for (const x of [start,50,362])dot(g,x,-21,8,x===50?coral:ink);
    ['网络','排队','预填充'].forEach((w,i)=>{
      const x=start+138*i;
      g.save();g.globalAlpha*=C.clamp(u*3-i,0,1);
      box(g,x,19,128,65,10,i===1?ink:teal);text(g,w,x+64,52,22,'white');g.restore();
    });
    for(let i=0;i<6;i++){
      g.save();g.globalAlpha*=C.clamp(v*6-i,0,1);
      box(g,58+i*52,19,46,65,9,'#F8E4D6');text(g,'▍',82+i*52,52,23,coral);
      dot(g,81+i*52,-21,6,coral);g.restore();
    }
    text(g,v>.35?'后续速度  /  解码与传输':'首个词元延迟  /  TTFT',0,151,26,ink);
  }

  function letter(g,t,b,story,showPlane) {
    g.save();g.shadowColor='#0F132440';g.shadowBlur=36;g.shadowOffsetY=18;
    box(g,-447,-254,894,515,24,'#FAFAF7',ink);g.restore();
    const sky=g.createLinearGradient(0,-250,0,238);
    sky.addColorStop(0,'#12243B');sky.addColorStop(.58,'#29516A');sky.addColorStop(1,'#E3A076');
    box(g,-432,-239,864,482,15,sky);
    g.save();g.clip();
    for(let i=0;i<94;i++) {
      const x=Math.sin(33*i+1)*440,y=-75+Math.cos(i*7)*160;
      dot(g,x,y,1.26+.72*Math.sin(i+t*2),'#FFF8DBB8');
    }
    const my=-64-40*ease(t,7);
    const halo=g.createRadialGradient(0,my,8,0,my,149);
    halo.addColorStop(0,'#FFDB9C99');halo.addColorStop(1,'#FFDB9C00');
    dot(g,0,my,149,halo);dot(g,0,my,58,'#FFF3D1');
    for(const [j,shade] of ['#28415B','#102C3C'].entries()) {
      for(let i=0;i<28;i++){
        const x=i*36-502+j*12+t*(2+j*2),h=49+(.5+.5*Math.sin(i*9+j))*(47+Math.abs(x)*.12)-j*19;
        g.fillStyle=shade;g.fillRect(x,244-h,37,h);
        for(let k=0;k<10;k++) if(Math.sin(k*9+i*123)>.33&&Math.floor(k/2)*15<h-14){
          g.fillStyle='#FDD89AB0';g.fillRect(x+7+k%2*15,254-h+Math.floor(k/2)*15,6,7);
        }
      }
    }
    const lineT=b[2];
    if (story) {
      // A bank across the skyline, a folded envelope, then the six-character note.
      const u=ease(t-1.35,lineT-2.05,'42/64');
      const fold=ease(t-lineT+1.16,.52), unfold=ease(t-lineT+.53,.67);
      if(showPlane && fold<1) {
        g.save();g.globalAlpha*=1-fold;
        plane(g,-510*(1-u),-37+95*u-139*Math.sin(Math.PI*u),.66+.25*u,-.54*Math.cos(Math.PI*u));
        g.restore();
      }
      if(fold>0) {
        g.save();g.translate(0,51);g.globalAlpha*=fold;
        const w=132+502*unfold, h=79+36*unfold;
        g.save();g.shadowColor='#13233977';g.shadowBlur=18;g.shadowOffsetY=9;
        box(g,-w/2,-h/2,w,h,10,'#FFF5DE','#FFCA76');g.restore();
        g.save();g.globalAlpha*=1-unfold;
        line(g,[[-w/2+5,-h/2+4],[0,9-h*unfold],[w/2-5,-h/2+4]],'#DDA55C',3);
        dot(g,0,9-h*unfold,10,coral);g.restore();g.restore();
      }
    } else {
      const u=ease(t-1,5.3,'42/64');
      if(showPlane && u<1)plane(g,-517+1050*u,-57-135*Math.sin(u*Math.PI),.55,-.47*Math.cos(Math.PI*u));
    }
    for(let j=0;j<6;j++){
      const f=ease(t-lineT-[0,.14,.5,.66,.88,1.11][j],.45,'30/80');
      g.save();g.globalAlpha=f;text(g,'月亮替我抱你'[j],(j-2.5)*93,50+(1-f)*25,67,story?ink:'#FFFBEC');g.restore();
    }
    g.restore();
  }
  const props={tokens,attention,decode,stream,timing,letter,earth:globe};
  function draw(g,P,n,t,u,D,airborne=false) {
    const age=t-n.origin;
    // The camera sees multiple desks during a handoff. Only the active desk
    // owns the plane, and flight owns it exclusively while crossing the gap.
    const showPlane=!airborne && age>=0 && age<n.span;
    g.save();g.globalAlpha*=u;
    if(n.prop==='keyboard')keyboard(g,P,n,age,D,showPlane);
    else if(n.prop==='servers')servers(g,P,n,age,D);
    else {
      const [x,y,,s]=P(n.wx,n.wy,n.wz);
      D.foot(g,P,n.wx,n.wy+n.h*.37,n.w*.78,42,n.h*.5,.57);
      g.translate(x,y+(1-u)*36);
      g.scale(s*(.9+u*.1),s*(.9+u*.1));
      props[n.prop](g,age,n.prop==='earth'?n.span:n.beats,n.paper_story,showPlane);
    }
    g.restore();
  }
  return {draw,fly,position,plane};
})();
