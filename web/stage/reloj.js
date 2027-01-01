// Episode art for the critical-line desk. All cue times are absolute for random seeks.
window.CineReloj = function (c, n, W, H, t) {
  const ink='#152333', teal='#008472', red='#e54629', gray='#526171', navy='#403c85';
  const mid=W/2, tau=Math.PI*2, f=n.folio, end=t>(n.reprise ?? 26.68);
  const accent=f==='lean'?navy:f==='proof'?'#ca5525':teal;
  const u=(at,d=.45)=>{const x=Math.max(0,Math.min(1,(t-at)/d));return x*x*(3-2*x)};
  const step=i=>u(n.steps[i].start,n.steps[i].end-n.steps[i].start);
  function box(x,y,w,h,col,r=0) {
    c.fillStyle=col;c.beginPath();c.roundRect(x,y,w,h,r);c.fill();
  }
  function dot(x,y,r,col) {
    c.fillStyle=col;c.beginPath();c.arc(x,y,r,0,tau);c.fill();
  }
  function rule(x,y,x1,y1,col=ink,l=3) {
    c.beginPath();c.moveTo(x,y);c.lineTo(x1,y1);c.strokeStyle=col;c.lineWidth=l;c.stroke();
  }
  function type(s,x,y,size,color=ink,align='center',face='Microsoft YaHei',weight=900,max=W-82) {
    c.fillStyle=color;c.textBaseline='middle';c.textAlign=align;
    c.font=weight+' '+size+'px "'+face+'", "Microsoft YaHei", sans-serif';
    c.fillText(s,x,y,max);
  }
  function badge(s,x,y,w,h,col,angle=0,p=1) {
    if(p<=0)return;
    c.save();c.translate(x,y-20*(1-p));c.rotate(angle);
    const z=1+.28*Math.sin(p*Math.PI);c.scale(z,z);c.globalAlpha*=p;
    box(-w/2,-h/2,w,h,col,12);type(s,0,-3,h*.624,'white');c.restore();
  }
  function clock(x,y,r,angle,col,alpha=1) {
    c.save();c.globalAlpha*=alpha;c.translate(x,y);c.scale(r/300,r/300);
    for(let i=0;i<60;i++) {
      rule(0,-294,0,i%5?-278:-252,col,i%5?3:9);c.rotate(tau/60);
    }
    c.rotate(angle*.1);rule(0,18,0,-152,col,14);
    c.rotate(angle*.9);rule(0,37,0,-234,col,7);dot(0,0,18,col);dot(0,0,7,'white');c.restore();
  }
  function grid(x,y,w,h,space=56) {
    for(let i=0;i<w;i+=space)rule(x+i,y,x+i,y+h,'#dce5e9',2);
    for(let i=0;i<h;i+=space)rule(x,y+i,x+w,y+i,'#dce5e9',2);
  }
  // The four stops share one date scale. Everything is seekable from the
  // compiled step times, including the counter and the punched paper tape.
  if(f==='history') {
    const y=n.year, reveal=step(0), hit=step(1);
    const at=n.steps[0].start, elapsed=t-at;
    box(0,0,W,H,'#fffefa');
    for(let j=144;j<H;j+=48)rule(0,j,W,j,'#e9edef',1.4);
    box(0,0,20,115,teal);
    type('黎曼猜想',54,57,43,ink,'left');
    type((y-1859)+' 年后',846,58,41,teal,'right');
    rule(48,108,852,108,ink,4);
    type(String(y),450,238,170,ink,'center','Consolas');
    type(n.title,450,419,75);
    if(y===1900) {
      type(n.items[0],450,534,81,teal);
      const x0=150,y0=668;
      for(let i=0;i<23;i++) {
        const x=x0+(i%5)*150, yy=y0+Math.floor(i/5)*87;
        const a=u(at+i*.033,.24);
        box(x-57,yy-34,114,68,'#e8eeee',8);
        if(!a)continue;
        c.save();c.globalAlpha=a;
        if(i===7)box(x-57,yy-34,114,68,teal,8);
        type(String(i+1).padStart(2,'0'),x,yy+2,51,i===7?'white':ink,'center','Consolas');
        c.restore();
      }
      const p=u(at+.91,.48);
      c.beginPath();c.ellipse(450,755,75,46,-.22,-.76,-.76+p*tau*1.07);
      c.strokeStyle=red;c.lineWidth=9;c.stroke();
      badge(n.items[1],450,1181,734,126,red,-.024,hit);
    } else if(y===1914) {
      type(n.items[0],450,545,76,teal);
      grid(78,637,750,410,55);
      rule(450,611,450,1075,teal,6);
      const shift=elapsed*72;
      for(let i=-2;i<15;i++){
        const yy=1032-i*52+shift;
        if(yy<619||yy>1064)continue;
        // The fourth point waits at the incoming mark, then joins the stream.
        const lead=n.lead_dot && i===4;
        const py=lead ? 850+(yy-850)*u(at+.34,.34) : yy;
        const radius=lead ? 11+4*u(at,.4) : 15*u(at+(1064-yy)*.0017,.24);
        const r=radius*Math.min(1,(1064-yy)/34,(yy-619)/34);
        dot(450,py,r,ink);
        dot(450,py,r*.42,'white');
      }
      type('½',277,821,134,teal,'center','Georgia');
      type('∞',646,818,158,ink,'center','Georgia');
      badge(n.items[1],450,1181,755,125,red,-.028,hit);
    } else if(y===1950) {
      // Console and spooled paper are schematic, not a hardware reconstruction.
      box(126,539,658,354,'#ccd5d6',22);
      box(116,525,658,350,ink,22);
      box(125,534,640,332,'#eef1ec',14);
      for(let i=0;i<2;i++){
        const x=231+i*214;
        dot(x,665,94,ink);dot(x,665,81,'white');dot(x,665,26,teal);
        for(let j=0;j<5;j++){
          const a=j*tau/5+elapsed*3.6;
          dot(x+Math.cos(a)*53,665+Math.sin(a)*53,17,ink);
        }
      }
      for(let j=0;j<4;j++)for(let i=0;i<4;i++){
        dot(597+39*i,596+43*j,12,(i+j+Math.floor(10*elapsed))%4===0?red:teal);
      }
      box(179,799,528,24,ink,9);
      const h=44+157*u(at,.62);
      box(208,811,470,h,ink);
      box(213,811,460,h-5,'white');
      for(let j=0;j<6;j++){
        const py=830+j*31;
        if(py<803+h){dot(235,py,7,gray);dot(650,py,7,gray);}
      }
      if(h>122){
        type('前 '+Math.round(1104*reveal).toLocaleString('en-US')+' 个',444,911,76,ink,'center','Microsoft YaHei',900,375);
      }
      type('逐个检验零点',450,1070,57,ink);
      badge(n.items[1],450,1198,705,116,teal,-.022,hit);
    } else if(y===2000) {
      type(n.items[0],450,536,72,teal);
      c.save();c.translate(450,853);c.rotate(-.046);
      box(-376,-194,752,389,ink,14);box(-369,-187,738,375,'#f4f8f4',9);
      rule(-339,-105,339,-105,ink,3);
      type('C M I',-328,-141,39,ink,'left','Consolas');
      type('奖金  /  每题',327,-141,35,ink,'right');
      type('$'+Math.round(1000000*reveal).toLocaleString('en-US'),0,5,119,teal,'center','Consolas',900,680);
      rule(-338,111,338,111,gray,2);
      for(let j=0;j<7;j++)box(-324+j*95,137,78,21,j===3?red:ink,3);
      c.restore();
      badge(n.items[1],450,1182,772,125,red,.015,hit);
    }
    const xp=yr=>160+580*(yr-1859)/167;
    rule(160,1348,740,1348,'#c0cdcc',5);
    const prev={1900:1859,1914:1900,1950:1914,2000:1950}[y];
    const now=xp(prev+(y-prev)*u(at-.22,1.01));
    rule(160,1348,now,1348,teal,8);
    for(const yr of [1859,1900,1914,1950,2000,2026])dot(xp(yr),1348,10,xp(yr)<=now?teal:gray);
    dot(now,1348,19,red);dot(now,1348,8,'white');
    type('1859',53,1348,34,gray,'left','Consolas');
    type('2026',847,1348,34,gray,'right','Consolas');
    type('示意',450,1406,25,gray);
    return;
  }
  if(f==='both'){
    box(0,0,W,H,ink);
    type('机器怎么验「全部」？',mid,144,124,'white');
    badge(n.items[0],mid,360,1090,184,red,-.018,step(0));
    return;
  }
  box(0,0,W,H,'#fffefa');
  for(let y=144;y<H;y+=48) rule(0,y,W,y,'#e9edef',1.4);
  const index={question:'01',line:'02',test:'03',proof:'04',lean:'05'}[f];
  box(0,0,20,115,accent);
  type('黎曼猜想',54,57,43,ink,'left');
  type(({question:end?'2026  /  12.23':'1859 — 2026',line:'1859    /    示意',test:'假设情景  /  示意',proof:'2026  /  11.20',lean:'2026  /  12.11'})[f],846,58,36,accent,'right','Consolas');
  rule(48,108,852,108,ink,4);
  type('R H    /    '+index,60,H-55,25,gray,'left','Consolas');
  if(f==='question') {
    clock(435,1031,391,1.22*t,teal,.32);
    if(!end){
      type('前 10 万亿个零点',450,217,88);
      badge('全在一条线上',450,374,740,130,teal,-.028);
      type(n.items[0],450,543,107,red);
      rule(138,621,138+611*step(0),609,red,9);
    } else {
      type('167 年后',450,207,80);
      badge('机器验过了',450,364,663,144,teal,-.026);
      badge(n.items[1],450,541,700,155,red,.018,step(3));
    }
    type('CMI',841,H-55,26,gray,'right');
  }
  if(f==='line') {
    type('黎曼问',450,223,87);
    type('所有非平凡零点',450,360,91);
    badge('都在这条线上吗？',450,515,808,124,teal,-.019);
    grid(84,634,736,591);
    rule(450,621,450,1227,teal,6);
    for(let j=0;j<9;j++) {
      const y=1180-j*62;
      const p=u(3.43+j*.242,.32);
      if(p>0){dot(450,y,23*p,ink);dot(450,y,10*p,'white')}
    }
    type('ζ(s) = 0',244,902,68,ink,'center','Georgia');
    type('实部',641,842,48,teal);
    type('½',641,964,142,teal,'center','Georgia');
    type('0',86,1254,40);type('1',812,1254,40);type('1/2',450,1254,56,teal,'center','Consolas');
    rule(52,1226,844,1226,ink,4);
    type('临 界 线',450,1348,43,gray);
  }
  if(f==='test') {
    const shift=step(0),fail=step(1),all=step(2),pause=step(3);
    c.save();c.globalAlpha=1-pause;
    type(all>.5?'验再多也不够':n.title,450,238,88);
    grid(84,381,736,655);
    rule(450,348,450,1060,teal,7);
    for(let j=0;j<11;j++){
      const y=1020-j*63;
      if(j!==6)dot(450,y,18,teal);
    }
    const x=450+211*shift;
    rule(450,642,x,642,red,5);
    dot(x,642,29,red);
    c.strokeStyle=red;c.lineWidth=7;c.beginPath();c.arc(x,642,63,-1,-1+tau*shift);c.stroke();
    if(shift>.73) type('假如',x,510,50,red);
    type('½',450,1115,60,teal,'center','Georgia');
    badge(all>.4?n.items[0]:'猜想就不成立',450,1252,774,128,all>.4?ink:red,-.035,fail);
    c.restore();
    if(pause>0) {
      c.save();c.globalAlpha=pause;
      clock(450,649,378,Math.min(t-13.4,.9)*6.1,ink);
      badge('167 年',450,694,508,171,red,-.055);
      type('1859    —    2026',450,1148,65,gray,'center','Consolas');
      type('不管时钟怎么说',450,1272,63);
      c.restore();
    }
  }
  if(f==='proof'||f==='lean') {
    const first=f==='proof';
    clock(450,1020,369,t*.89,accent,.30);
    type(first?'Alpöge × Claude':'OpenAI',450,218,first?88:106,accent,'center','Georgia');
    type(first?'公布了证明':'公布另一份证明',450,357,94);
    rule(129,420,129+642*step(0),420,accent,8);
    badge(first?'通过形式化验证':'也涵盖黎曼猜想',450,519,746,109,accent,-.024,step(1));
  }
};
