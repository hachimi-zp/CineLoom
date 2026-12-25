// Flat illustration layouts. Every pose, light and particle is sampled at absolute
// time so a seek, a snapshot and a worker starting mid-shot give the same frame.
(function (global) {
  'use strict';
  const C = global.CineCore;
  const serif = '"Songti SC","Noto Serif CJK SC","STSong",Georgia,serif';
  const cream = '#fff1cd', gold = '#ecb968';
  const rand = i => Math.abs(Math.sin(i * 814.29 + 8.1) * 9123.53) % 1;

  function pulse(t) {
    const {beats, bpm} = global.__CINELOOM_CONFIG;
    if (!beats?.length) return bpm > 0 ? Math.exp(-10 * (t % (60 / bpm))) : 0;
    let lo = 0, hi = beats.length;
    while (lo < hi) {
      const mid = (lo + hi) >> 1;
      if (beats[mid] <= t) lo = mid + 1;
      else hi = mid;
    }
    const elapsed = t - beats[lo - 1];
    return lo ? Math.exp(-10 * elapsed) : 0;
  }

  function render(g, comp, t, p, getImage) {
    const cfg = comp.print_stage, W = C.W, H = C.H, tall = H > W;
    const hit = pulse(t), enter = C.easeOut(Math.min(1, p * 4));
    const images = (comp.assets || []).map(a => getImage(a.src));
    const polygon = (color, pts) => {
      g.beginPath();
      for (const [x,y] of pts) g.lineTo(x,y);
      g.closePath();
      if (color) { g.fillStyle = color; g.fill(); }
    };
    function wash(c1, c2, from = 0) {
      const grad = g.createLinearGradient(0, H * from, 0, H);
      grad.addColorStop(0,c1); grad.addColorStop(1,c2);
      g.fillStyle = grad; g.fillRect(0, H * from, W, H);
    }
    function glow(x,y,r,color) {
      const grad = g.createRadialGradient(x,y,0,x,y,r);
      grad.addColorStop(0,color); grad.addColorStop(1,color.slice(0,7)+'00');
      g.fillStyle = grad; g.fillRect(x-r,y-r,2*r,2*r);
    }
    function type(str,x,y,size,color = cream,tracking = 0) {
      if (!str) return;
      g.save(); g.textAlign='center'; g.textBaseline='middle';
      g.fillStyle=color; g.font='700 '+size+'px '+serif;
      g.letterSpacing=tracking+'px'; g.shadowColor='#100f1ad9'; g.shadowBlur=10;
      g.fillText(str,x,y,W*.91); g.restore();
    }
    function star(x,y,r) {
      g.fillStyle=cream; g.save(); g.translate(x,y); g.beginPath(); g.moveTo(0,-r);
      for(let j=0;j<4;j++) {g.quadraticCurveTo(.08*r,-.09*r,.8*r,0);g.rotate(Math.PI/2);}
      g.fill(); g.restore();
    }
    function stars(n) {
      g.save();
      for(let i=1;i<=n;i++) {
        const x=rand(i)*W, y=(rand(9*i+2)*H-t*(3+i%8)+H*4)%H;
        g.globalAlpha=.58+.37*Math.sin(i*8+t*3);
        if (i%9===0) star(x,y,7+rand(i+8)*15);
        else {g.fillStyle=cream;g.beginPath();g.arc(x,y,.7+rand(i+7)*2,0,7);g.fill();}
      }
      g.restore();
    }
    function rays(x,y,color) {
      g.save(); g.translate(x,y);g.rotate(.11*t);g.globalAlpha=.11+.055*hit;
      for(let i=0;i<13;i++) {
        polygon(color,[[0,0],[2400,-210],[2400,310]]);
        g.rotate(2*Math.PI/13);
      }
      g.restore();
    }
    function clouds(base) {
      ['#827373','#494558','#2c2a42','#16192e'].forEach((color,j)=>{
        const y=base+48*j; g.fillStyle=color; g.beginPath(); g.moveTo(-300,H+210);
        for(let i=-2;i<16;i++) {
          const x=i*178-44*j+26*Math.sin(t*.32+j), h=y+72*Math.sin(x/W*Math.PI);
          g.quadraticCurveTo(x+80,h-98*rand(i+j*16),x+178,h);
        }
        g.lineTo(W+250,H+200);g.fill();
      });
    }
    // A tapered bough with offset forks, pointed leaves and independently lit fruit.
    function limb(x,y,len,angle,w,depth,seed,fruit) {
      g.save();g.translate(x,y);g.rotate(angle);
      const bend=len*(rand(seed)-.5)*.44;
      g.fillStyle=depth>1?'#d89b52':'#efc276';g.beginPath();
      g.moveTo(0,-w*.5);g.quadraticCurveTo(len*.4,bend-w*.37,len,-w*.22);
      g.lineTo(len,w*.22);g.quadraticCurveTo(len*.4,bend+w*.37,0,w*.5);g.fill();
      if (depth) {
        for(const sign of [-1,1]) {
          const i=seed*3+sign;
          limb(len-2,0,len*(.59+rand(i)*.24),sign*(.24+rand(i+11)*.62),w*.53,depth-1,i,fruit);
        }
      } else {
        for(const sign of [-1,1]) {
          g.save();g.translate(len*.73,0);g.rotate(sign*.75+.07*Math.sin(t*3+seed));
          g.beginPath();g.moveTo(0,0);g.quadraticCurveTo(29,-29,73,2);g.quadraticCurveTo(42,28,0,0);g.fill();g.restore();
        }
        if(fruit && rand(seed)>.6) {
          g.fillStyle='#ffd46d';g.beginPath();g.arc(len,0,24,0,7);g.fill();
        }
      }
      g.restore();
    }
    // Anchor on a point of the artwork, e.g. the fruit in the hand. Only
    // uniform camera scaling is used so anatomy stays unchanged.
    function pose(i,x,y,h,ax=.5,ay=0) {
      const img=images[i];
      if (!img) return;
      const w=h*img.naturalWidth/img.naturalHeight;
      const rig = comp.assets[i].puppet;
      if (rig && global.CinePuppet) {
        return global.CinePuppet.draw(g,img,rig,t,p,x-w*ax,y-h*ay,w);
      }
      g.drawImage(img,x-w*ax,y-h*ay,w,h);
    }
    function poster() {
      wash('#0d172c','#39253a');
      polygon('#1d3338',[[0,0],[925,0],[0,645]]);
      polygon('#211e32',[[W,574],[W,H],[0,H]]);
      glow(520,905,650,'#e9814938');
      stars(156);
      clouds(1220);
      // A thin orbit frames the silhouette. Keep the upper third for the title.
      g.lineWidth=1.5;
      for (const radius of [392,419]) {
        g.strokeStyle='#eabb7766';
        g.beginPath();g.arc(520,898,radius,0,Math.PI*2);g.stroke();
      }
      glow(540,232,580,'#101427dc');
      limb(-145,866,206,-.79,48,3,9,false);
      limb(-141,1201,365,-.31,102,3,21,false);
      star(924,787,37);
      star(862,606,15);
      star(137,1068,22);
      pose(0,495,448,1042);
      glow(686,875,207,'#ffe296c9');glow(686,875,70,'#fffffff9');
      star(716,850,28);
      type(cfg.eyebrow,540,111,42,gold,6);
      type(cfg.title,540,241,133,cream,11);
      type(cfg.english,540,362,33,gold,13);
      for (const x of [154,926]) {
        g.fillStyle=gold;g.fillRect(x-64,361,128,1.5);
        star(x,362,15);
      }
    }

    function title() {
      wash('#0e1a2a','#332339');
      polygon('#243239',[[-50,0],[W*.78,0],[0,H*.69]]);
      polygon('#221e2e',[[W,H*.31],[W,H],[0,H]]);
      stars(156); clouds(H*(tall?.88:.80));
      const h=(tall?1160:998)*(1+.04*p), x=W*(tall?.46:.26), y=H-h+18;
      if (tall) limb(-150,y+115,198,-.68,60,3,9,false);
      else limb(-92,y+115,299,-.78,79,4,11,false);
      limb(-85,y+.62*h,300,-.07,76,3,2,false);
      glow(x,y+.43*h,611,'#e9995226');
      const [orb,oy] = pose(0,x,y,h) || [x+.183*h,y+.41*h];
      glow(orb,oy,180+hit*55,'#ffe296bc');glow(orb,oy,68,'#fffffff9');
      star(orb+27,oy-20,21+hit*10);
      const cx=W*(tall?.5:.675), cy=H*(tall?.214:.465)+14*(1-enter);
      if(tall) {glow(cx,cy,693,"#101427dd");}
      g.save();g.globalAlpha=.86+.14*enter;
      type(cfg.eyebrow,cx,cy-151,42,gold,5);
      type(cfg.title,cx,cy,tall?116:129,cream,9);
      type(cfg.english,cx,cy+113,31,gold,9);
      type(cfg.formula,cx,cy+207,40,cream,2);
      star(cx+W*(tall?.39:.232),cy-87,22+12*hit);
      g.restore();
    }
    function orchard() {
      wash('#21182d','#552d32');
      polygon('#173033',[[W,0],[W,H],[0,H]]);
      stars(67);
      const x=W*(tall?.22:.40), y=H*(tall?.74:1.04);
      g.save();g.translate(x,y);g.scale(1+p*.075,1+p*.075);
      polygon('#d5994e',[[-410,170],[-220,-126],[-80,-462],[-135,-1110],[28,-960],[52,-690],[270,-1060],[157,-643],[78,-395],[191,-92],[382,161]]);
      polygon('#744538',[[-241,28],[-84,-193],[-26,-526],[-28,-171]]);
      polygon('#efb65b',[[45,71],[58,-388],[103,-104],[201,77]]);
      for(let i=0;i<5;i++) limb(0,-375-120*i,325,i%2?-.65:-2.65,105-i*8,4,7+i,true);
      g.restore();
      const h=tall?1295:1104, px=W*(tall?.64:.69), py=H*(tall?.17:.045)+27*(1-enter);
      const [fx,fy] = pose(0,px,py,h) || [px-.149*h,py+.05*h];
      glow(fx,fy,127+hit*45,'#ffe897ac');
      const tags=tall?[[.2,.22],[.28,.34],[.23,.46]]:[[.14,.21],[.32,.36],[.47,.155]];
      (cfg.tags||[]).slice(0,3).forEach((str,i)=>{
        const a=C.easeOut(C.clamp((p-.02-i*.226)*7,0,1)); if(!a)return;
        g.save();g.translate(tags[i][0]*W,tags[i][1]*H+20*(1-a));g.globalAlpha=a;
        g.fillStyle=cream;g.beginPath();g.roundRect(-108,-30,216,60,31);g.fill();
        g.font='700 32px '+serif;g.fillStyle='#482a27';g.textAlign='center';g.textBaseline='middle';g.fillText(str,0,0);g.restore();
      });
    }
    function harvest(macro) {
      wash(macro?'#25162b':'#261e47',macro?'#783435':'#65588f');
      if(macro) {
        polygon('#a94939',[[0,H*.59],[W,0],[W,H*.21],[0,H]]);
        limb(-90,H*.32,350,-.45,66,3,24,false);
        const x=W*(tall && comp.assets[0].puppet ? .485 : (tall?.41:.43)),y=H*(tall?.39:.43)+96*(1-enter)-45*p;
        const [fx,fy] = pose(0,x,y,(tall?2960:2550)*(1+.054*p),.267,.169) || [x,y];
        glow(fx,fy,373+hit*52,'#ffdc7977');star(fx-107,fy-100,52+hit*29);
        type(cfg.title,x+(tall?277:361),y-(tall?300:119)-111*p,142,gold);
      } else {
        rays(W*.5,H*.43,'#ead6ff');stars(64);
        const portraitRig = tall && comp.assets[0].puppet;
        const h=(portraitRig ? 1170 : (tall?1360:1000))*(1+.065*p);
        const x=portraitRig ? W*(.808-.104*C.easeOut(Math.min(1,p*2.8))) : W*(tall?.57:.5);
        const y=H-h+8+62*(1-enter);
        const [fx,fy] = pose(0,x,y,h) || [x-.466*h,y+.17*h];
        glow(fx,fy,194+hit*57,'#ffdc829c');
        if(tall) type(cfg.title,W*.5,H*.17,80);
      }
    }
    function split() {
      const a=tall?[0,H*.60]:[W*.295,H], b=tall?[W,H*.40]:[W*.704,0];
      wash('#331d22','#914225');rays(W*.8,H*.74,'#f7ab54');stars(70);
      const h=tall?888:974;
      const rightX = tall ? .54 : (cfg.right_x ?? .70);
      pose(1,W*rightX+55*(1-enter),H+28,h*(1+.038*p),.64,1);
      g.save();
      polygon(null,[[0,0],[b[0],0],b,a,[0,a[1]]]);g.clip();
      wash('#272040','#615590');rays(W*.2,H*.3,'#beb6ff');stars(76);
      const palm = comp.assets[0].puppet
        ? pose(0,W*(tall?.407:.146)-55*(1-enter),tall?115:82,(tall?1060:1020)*(1+.04*p))
        : pose(0,W*(tall?.48:.247)-55*(1-enter),tall?115:46,(tall?1090:1100)*(1+.04*p));
      if (palm) {
        const v = C.easeOut(C.clamp((p-.095)*4,0,1));
        const [px,py]=palm;
        glow(px,py,98,'#ffdf9860');
        star(px,py, v*(26+hit*8));
        star(px-30,py-27, v*8);
      }
      g.restore();
      g.strokeStyle=cream;g.lineWidth=8;g.beginPath();g.moveTo(...a);g.lineTo(...b);g.stroke();
      wash('#14112000','#110c1cd9',.69);
      const names=cfg.names||[], lines=cfg.lines||[];
      type(names[0],W*.09,85,38,'#ede4ff',3);
      type(names[1],W*(tall ? .87 : (cfg.right_label_x ?? .87)),H*(tall?.57:.10),38,'#ffc185',3);
      for(let i=0;i<2;i++) {
        g.save();g.globalAlpha=C.clamp((p-.045-i*.33)*8,0,1);
        const x=tall?W*.5:W*(i?.74:.207), y=tall?H*(i?.849:.411):H*.851;
        g.fillStyle='#100f1be0';g.fillRect(x-253,y-48,506,96);
        type(lines[i],x,y,52,i?'#ffd78c':cream);g.restore();
      }
      if (cfg.fade && p>.83) {g.fillStyle='rgba(8,9,15,'+C.clamp((p-.83)/.15,0,1)+')';g.fillRect(0,0,W,H);}
    }
    switch(cfg.layout) {
      case 'poster': poster(); break;
      case 'title': title(); break;
      case 'orchard': orchard(); break;
      case 'macro': harvest(true); break;
      case 'victory': harvest(false); break;
      case 'split': split(); break;
    }
  }
  global.CinePrint = {render, pulse};
})(window);
