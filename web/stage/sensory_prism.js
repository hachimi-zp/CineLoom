// A beam becomes a coastline, then a navigable gallery.
window.CineSensoryPrism = (() => {
  const ink = '#113957', coral = '#df593e';
  const colors = ['#007d99','#6359bb','#dc5244','#99701b'];
  function render(c, comp, t, p, get) {
    const s = comp.prism_stage, {type, portrait, polygon} = CineCore.portraitTools(c,get);
    const H = c.canvas.height, beat = t * (comp.bpm || 130.01) / 60;
    const pulse = Math.exp(-5 * (beat % 1)), a = t*.55;
    function wash(y,h,...stops) {
      const g = c.createLinearGradient(0,y,0,y+h);
      stops.forEach((v,i)=>g.addColorStop(i/(stops.length-1),v));
      return g;
    }
    function disk(x,y,r,color) {
      c.fillStyle=color;
      c.beginPath(); c.arc(x,y,r,0,Math.PI*2); c.fill();
    }
    c.fillStyle=wash(0,H,'#97deef','#fffef8','#fff3d9','#ffb89c');
    c.fillRect(0,0,1080,H);
    for(let j=-4;j<8;j++) {
      const x=j*207+60*Math.sin(a);
      polygon('#ffffff55',x,0,x+92,0,x-640,1700,x-720,1700);
    }
    for(let j=0;j<6;j++) {
      c.beginPath(); c.roundRect(35+j*14,190+j*17,1010-j*28,1550-j*34,510);
      c.strokeStyle='#ffffff96'; c.lineWidth=3; c.stroke();
    }
    function crystal(x,y,r) {
      const u=x+r*.27*Math.sin(a), v=y+r*.47;
      polygon(wash(y-r,2*r,'#fff','#6fcff7','#176ac4'),x,y-r,x-r,y+r*.7,u,v);
      polygon(wash(y-r,2*r,'#ffe393','#ff987f','#c6b2ff'),x,y-r,x+r,y+r*.7,u,v);
      polygon('#526cb9',x-r,y+r*.7,x+r,y+r*.7,x,y+r);
      polygon('#fff9',x,y-r,x+r*.24,y-r*.12,u,v);
      polygon('#ffffffb0',x-r,y+r*.7,u,v,x+r,y+r*.7,x,y+r*.82);
    }
    function coast(z) {
      c.fillStyle=wash(600,620,'#51c3ee','#fff7bd','#36b2c8','#075c99');
      c.fillRect(0,520,1080,800);
      disk(374,855-z*45,88,'#fffadd');
      polygon('#158998',0,906,175,820,250,874,322,890,564,910);
      polygon('#ffe3ac',0,991,260,1025,120,1080,1080,1180,1080,1360,0,1360);
      for(let j=0;j<52;j++) {
        const k=(j*.397+z*.32)%1;
        c.fillStyle='#ffffffaa';
        c.fillRect(540+480*Math.sin(j*35+a*.2),917+260*k*k,8+90*k,1+4*k);
      }
      if (s.enter) for(let i=0;i<6;i++) {
        c.fillStyle='#cd9666';
        c.beginPath(); c.ellipse(395+i*48,1147+i*15+z*24,9+i,15+i,.6,0,7); c.fill();
      }
    }
    const poster=s.layout==='prism_poster';
    if(s.layout==='prism_hook'||poster) {
      type('光 谱 展 厅     /     01 — 04',540,351,29,ink);
      type(s.title,540,463,90,ink);
      type(s.sub,540,567,46,ink,858,500);
      polygon('#fff',0,812,545,840,545,882,0,905);
      type('文字',206,859,45,ink);
      ['图像','声音','视频','世界'].forEach((v,i)=>{
        const y=693+i*111+9*Math.sin(a*4+i);
        polygon(colors[i]+'55',546,860,1080,y+(i-1.5)*38-42,1080,y+(i-1.5)*38+42);
        type(v,887,y,39,colors[i]);
      });
      crystal(515,853,211+pulse*12);
      (s.cast||[]).forEach(({src},i)=>{
        const x=231+i*206,y=(poster?1090:1110)+Math.abs(i-1.5)*34;
        c.save(); c.beginPath(); c.roundRect(x-100,y,200,395,100);
        c.fillStyle='#fff9'; c.fill(); c.clip();
        portrait(src,x,y+15+Math.sin(t*3+i)*6,345);
        c.restore();
      });
    } else if(s.layout==='sense_unlock') {
      const n=Number(s.sense), hue=colors[n-1];
      type('0'+n+'   /   '+s.year,540,372,54,hue);
      type(s.title,540,499,96,ink);
      c.save(); c.beginPath(); c.roundRect(108,612,864,645,64); c.clip();
      c.fillStyle='#ffffffce'; c.fillRect(100,600,900,680);
      if(n===1) {
        const tokens=['带','我','去','看','海','。'];
        for(let i=0;i<24;i++) {
          const x=182+i%4*114,y=694+Math.floor(i/4)*99;
          c.fillStyle=i===Math.floor(24*p)?hue:'#d6f4f6';
          c.beginPath(); c.roundRect(x-51,y-40,102,82,18); c.fill();
          type(tokens[i%6],x,y,45,i===Math.floor(24*p)?'#fff':ink);
        }
      } else if(n===3) {
        for(let j=0;j<60;j++){
          const h=16+Math.abs(Math.sin(6*t+j*.15)*Math.sin(j*.61))*(150+90*pulse);
          c.fillStyle=colors[Math.floor(j/15)];
          c.fillRect(142+9*j,925-h,6,h*2);
        }
      } else {
        coast(p);
        if(n===2) for(let j=0;j<1500;j++) {
          if ((Math.sin(j*537.4)*.5+.5) < p*1.45) continue;
          c.fillStyle=['#fff','#58caf7','#fa9794','#5b73cb'][j%4];
          c.fillRect(105+j%44*20,610+Math.floor(j/44)*20,21,21);
        }
        if(n===4) for(let i=0;i<4;i++){
          const k=(i+p)/4;
          c.strokeStyle='#fff9'; c.lineWidth=3+6*k;
          c.strokeRect(394-410*k,830-300*k,90+820*k,120+600*k);
        }
      }
      portrait(s.src,805,658+Math.sin(t*2)*9,537);
      c.restore();
      type(s.sub,540,1361,46,ink,862,650);
    } else if(s.layout==='fusion_orbit') {
      type(s.title,540,427,77,ink);
      c.save(); c.beginPath(); c.arc(540,924,245+(s.enter?p*157:0),0,7); c.clip();
      coast(p); c.restore();
      if(!s.enter) crystal(540,919,147+pulse*17);
      ['文字','画面','声浪','物理规律'].forEach((label,i)=>{
        const b=t*1.85+i*Math.PI/2, r=318-135*p+(s.enter?157*p:0);
        const x=540+r*Math.cos(b),y=920+r*Math.sin(b);
        c.beginPath(); c.arc(540,920,r,b-.95,b); c.strokeStyle=colors[i]; c.lineWidth=5; c.stroke();
        disk(x,y,79,'#fff'); type(label,x,y,37,colors[i],139);
      });
      type(s.sub,540,1398,45,ink);
    } else {
      crystal(540,687,118+10*pulse);
      type(s.title,540,943,68,ink);
      type(s.sub,540,1060,39,coral);
    }
  }
  return {render};
})();
