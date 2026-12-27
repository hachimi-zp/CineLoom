// Deterministic night sky. Glyph fragments follow the same paths on every seek.
window.CineMidnightChat = (() => {
  const gold='#ffdc9a', frost='#edf6ff', muted='#b3cbea';
  const clamp=x=>Math.max(0,Math.min(1,x));
  function render(c,comp,t,p,get) {
    const s=comp.chat_stage, {type,portrait}=CineCore.portraitTools(c,get);
    const {layout,title,sub,lines=[]}=s;
    const poster=layout==='midnight_poster', H=c.canvas.height;
    function pane(x,y,w,h,color,r=36) {
      c.beginPath(); c.roundRect(x,y,w,h,r);
      c.fillStyle=color; c.fill();
      c.lineWidth=2; c.strokeStyle='#c5e3ff35'; c.stroke();
    }
    function halo(x,y,r,color) {
      const g=c.createRadialGradient(x,y,0,x,y,r);
      g.addColorStop(0,color); g.addColorStop(1,'transparent');
      c.fillStyle=g; c.fillRect(x-r,y-r,2*r,2*r);
    }
    function spark(x,y,r,color) {
      c.fillStyle=color;
      c.beginPath(); c.arc(x,y,r,0,7); c.fill();
    }
    function face(src,x,y,w) {
      c.save(); c.beginPath(); c.arc(x,y,w/2,0,7); c.clip();
      c.fillStyle='#a5ccff55'; c.fillRect(x-w/2,y-w/2,w,w);
      portrait(src,x,y-w*.46+4*Math.sin(t*2),w*1.35);
      c.restore();
    }
    function cursor(x,y) {
      c.save(); c.globalAlpha=.56+.43*Math.sin(5*t);
      halo(x,y,53,'#ffdf8fa6');
      c.fillStyle=gold; c.fillRect(x,y-22,5,44); c.restore();
    }
    const bg=c.createLinearGradient(0,0,0,H);
    ['#03091f','#13275b','#0c1536','#030819'].forEach((col,i)=>bg.addColorStop(i/3,col));
    c.fillStyle=bg; c.fillRect(0,0,1080,H);
    halo(700+90*Math.sin(t*.4),841,770,'#536ece65');
    for(let i=1;i<=310;i++){
      const x=i*751%1081, y=(i*i*31%1987)-t*1.3;
      const r=.55+(i%7)*.28+.46*Math.sin(t*2+i);
      spark(x,y,r,i%5?'#c2ddffb5':gold);
      if(i%19===0) halo(x,y,r*10,'#a4d5ff96');
    }
    function label(v,y) {type(v,540,y,34,muted,830,450);}
    function bubble(v,y,right,k) {
      if(k<=0)return;
      c.save(); c.globalAlpha=k;
      y+=26*(1-k);
      const w=Math.min(712,118+v.length*48),x=right?905-w:175;
      pane(x,y-57,w,114,right?'#4168bd':'#fff1d9',right?[42,42,9,42]:[42,42,42,9]);
      type(v,x+w/2,y,46,right?frost:'#302642',w-56,550);
      c.restore();
    }
    if(poster||layout==='midnight_hook'){
      halo(540,472,289,'#87cfff44');
      type('03:00',540,447,194,frost,820,300);
      type(title,540,649,77,frost);
      type(sub,540,756,82,gold);
      pane(111,899,858,402,'#c1dbff16',58);
      face(s.cast?.[0]?.src,250,1015,159);
      type('未发送  ·  草稿',566,1012,41,muted,488,500);
      pane(161,1123,759,127,'#060f2b99');
      type('睡了吗？我有点想说话。',511,1187,48,frost,629,500);
      cursor(805,1187);
    } else if(layout==='chat_exchange'){
      label(sub,359);
      type(title,540,466,72,frost);
      pane(107,579,866,712,'#abcaff17',60);
      face(s.src,243,710,194);
      type('正在对话',519,706,42,muted,340,500);
      spark(392,707,9,'#75f2d6');
      c.fillStyle='#bbd7ff38'; c.fillRect(163,832,755,2);
      const start=.09, delay=.3/(comp.sceneSeconds||5);
      if(p>=start+delay && p<.34) cursor(194,1064);
      lines.forEach((v,i)=>bubble(v,926+i*141,i%2===0,clamp((p-[start,.34,.63][i])*10)));
      if(lines.length===2 && p>.52) cursor(861,1208);
    } else if(layout==='comparison_night'){
      type(title,540,438,73,frost);
      for(let i=0;i<2;i++){
        const x=328+i*424;
        halo(x,868,356,i?'#ffba662f':'#5290ff26');
        pane(x-199,598,398,513,i?'#f6b56c22':'#b8d5ff17');
        type(i?'AI 对话':'朋友圈',x,691,46,i?gold:muted);
        type(i?'0.3 秒':'03:00',x,862,77,i?gold:frost,347);
        type(i?'光标亮了':'仅自己可见',x,1012,39,frost,323,500);
        if(i && p*(comp.sceneSeconds||5)>.3) cursor(x+100,1012);
      }
      type(sub,540,1230,48,gold,830,500);
    } else if(layout==='context_reset'){
      const tap=clamp((p-.33)*12), k=clamp((p-.36)/.61);
      type(title,540,402,70,frost);
      pane(329,516,422,111,tap?'#ffdfa5':'#ffffff22',56);
      type('新建对话  +',540,570,45,tap?'#172341':gold);
      if(tap>0&&tap<1){
        c.strokeStyle=gold; c.lineWidth=5;
        c.beginPath(); c.arc(668,570,115*tap,0,7); c.stroke();
      }
      lines.forEach((v,i)=>{
        const y=801+i*161;
        c.save(); c.globalAlpha=1-clamp(k*4);
        pane(166,y-61,748,122,'#839edc44');
        type(v,540,y,50,frost); c.restore();
        if(!k)return;
        // Each token breaks into a cluster, drifting outward and upward.
        Array.from(v).forEach((_,j)=>{
          for(let n=0;n<22;n++){
            const id=971*i+43*j+n, q=clamp(k*1.25-.21*(id%17)/16);
            const x=540+(j-(v.length-1)/2)*50+18*Math.cos(id)+q*514*Math.sin(id*13);
            const h=y+19*Math.sin(id*2)-q*(210+id*89%930);
            const r=clamp(k*12)*(1-.92*q)*(2+id%5);
            spark(x,h,r,gold);
            if(n%6===0)halo(x,h,r*6,'#ffad4577');
          }
        });
      });
      if(k>.58) type(sub,540,1060,64,gold);
    } else {
      const quote=layout==='starry_reflection';
      halo(540,741,348,'#ffc98622');
      const r=7+2*Math.sin(t*2);
      halo(540,676,86,'#ffce85aa'); spark(540,676,r,gold);
      c.fillStyle=gold; c.fillRect(539,625,2,101); c.fillRect(513,675,54,2);
      type(title,540,856,quote?75:67,frost);
      type(sub,540,997,quote?74:39,gold,850,quote?650:450);
    }
  }
  return {render};
})();
