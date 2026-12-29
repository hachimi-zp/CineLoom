// A sampling experiment. All poses and capsule positions are seekable, including subframes.
window.CineTemperature = (() => {
  'use strict';
  const C = window.CineCore, tau = Math.PI * 2;
  const ink='#191c20', paper='#fffefa', teal='#087c65', coral='#d74d35', lilac='#7459b8';
  const colors=[teal,coral,lilac], tints=['#a7e4cb','#ffb292','#d3c1ff'], animals=['猫','狗','鸟'];
  const ease=(u,s='80/80')=>C.applyEase(C.clamp(u,0,1),s);
  function distribution(values,T) {
    const weights=values.map(p=>p**(1/T)), sum=weights.reduce((a,b)=>a+b,0);
    return weights.map(w=>w/sum);
  }
  // The handoff clock spans the cut. Both scenes evaluate the very same camera pose at zero.
  const travels=[
    {out:'odds',into:'machine',before:.56,after:1.04},
    {out:'machine',into:'dial',before:.37,after:.91}
  ];
  function travel(layout,age,duration){
    for(const {out,into,before,after} of travels){
      const offset=layout===out ? age-duration : layout===into ? age : Infinity;
      if(offset>=-before && offset<=after)return {into,phase:(offset+before)/(before+after)};
    }
    return null;
  }
  function camera(layout,age,duration,vertical){
    const leg=travel(layout,age,duration);
    const change=leg?ease(leg.phase,'66/66'):0;
    const dock=leg?.into==='machine'?change:layout==='odds'?0:1;
    const dial=leg?.into==='dial'?change:['dial','cool','hot'].includes(layout)?1:0;
    const orbit=Math.sin(change*Math.PI);
    const wide=dock-dial;
    const tilt=wide*.27+orbit*.69;
    const yaw=vertical?-.075*orbit:wide*.044+orbit*(dial>0?-.24:.24);
    const scale=(vertical?1.02:1.18)-wide*(vertical?.23:.22)-orbit*.24-dial*.1;
    // Board coordinates: X across the desk, Z along it, H above it.
    const centerX=vertical?0:-dock*254;
    const centerZ=vertical?-dock*303:0;
    const project=(x,z,h=0)=>{
      const dx=x-centerX,dz=z-centerZ;
      const lateral=dx*Math.cos(yaw)-dz*Math.sin(yaw);
      const depth=dz*Math.cos(yaw)+dx*Math.sin(yaw);
      const k=scale*3300/Math.max(900,3300-depth*Math.sin(tilt)-h*Math.cos(tilt));
      return [k*lateral,k*(depth*Math.cos(tilt)-h*Math.sin(tilt))-(vertical?42*dock:0),k];
    };
    return {project,tilt,dial,dock,orbit};
  }
  function probe({layout,beat},a,duration=Infinity) {
    const leg=travel(layout,a,duration);
    if(leg)return ['66/66',leg.phase];
    const windows={
      fork:[[0,.95],[1.02,.54],[beat-.2,.58]],window:[[0,.68],[beat,1.55]],
      guess:[[0,.72],[beat,.58]],odds:[[0,1.35],[beat-.15,.58],[beat+.88,.58],[beat+1.87,.58]],
      machine:[[.7,1.55,'50/80'],[beat-.14,1.2,'55/55'],[beat+1.05,.4],[beat+1.45,.64]],
      dial:[[1.45,.62],[beat-.25,.72]],cool:[[.42,1.54],[beat,.63],[duration-.74,.74]],
      hot:[[.17,1.49],[beat,.63],[duration-.74,.74]],append:[[0,1.06],[beat-.52,1.55]],
      stories:[[0,.96],[beat-.2,1.31]],mistake:[[0,1.22],[beat-.4,.7],[beat+.5,1.2]],end:[[0,1.04]]
    };
    for (const [start,span,curve='80/80'] of windows[layout]||[]) {
      if(a>=start && a<start+span) return [curve,(a-start)/span];
    }
    return [null,1];
  }
  let defocused;
  function render(c,comp,t,p,image) {
    const S=comp.temperature_stage, shot=S.layout, b=S.beat, a=p*comp.sceneSeconds;
    const W=c.canvas.width,H=c.canvas.height,V=H>W;
    const E=(start,span=.55,s)=>ease((a-start)/span,s);
    const group=(x,y,k,r,draw,alpha=1)=>{
      if(k<=0 || alpha<=0) return;
      c.save(); c.translate(x,y); c.scale(k,k); c.rotate(r); c.globalAlpha*=alpha; draw(); c.restore();
    };
    function paint(fill,stroke=ink,w=3) {
      if(fill){ c.fillStyle=fill;c.fill(); }
      if(stroke){ c.strokeStyle=stroke;c.lineWidth=w;c.stroke(); }
    }
    function box(x,y,w,h,fill=paper,r=14,stroke=ink,lw=3){
      c.beginPath();c.roundRect(x,y,w,h,r);paint(fill,stroke,lw);
    }
    function oval(x,y,rx,ry,fill,stroke=ink,w=3,angle=0){
      c.beginPath();c.ellipse(x,y,rx,ry,angle,0,tau);paint(fill,stroke,w);
    }
    function path(d,fill=null,stroke=ink,w=3){
      const q=new Path2D(d);
      if(fill){c.fillStyle=fill;c.fill(q);}
      if(stroke){c.strokeStyle=stroke;c.lineWidth=w;c.stroke(q);}
    }
    function txt(s,x,y,size,color=ink,align='center',max=1400,weight=800,mono=false){
      c.font=weight+' '+size+'px '+(mono?'Menlo,Consolas,':'"Helvetica Neue",Arial,')+'"PingFang SC","Microsoft YaHei",sans-serif';
      c.fillStyle=color;c.textBaseline='middle';c.textAlign=align;c.fillText(s,x,y,max);
    }
    function plate(x,y,w,h,r=19){
      box(x+3,y+13,w,h,'#26221b12',r,null);
      box(x,y+7,w,h,'#d6d3c9',r,ink,2.5); box(x,y,w,h,paper,r);
    }
    function chip(s,x,y,w,color=ink,size=22){
      box(x-w/2,y-21,w,42,color,9,null);txt(s,x,y+1,size,paper,'center',w-16,800,true);
    }
    function star(x,y,k,col=ink){
      group(x,y,k*(1+.12*Math.sin(4*t+x)),.1,()=>path('M0 -27 Q3 -2 22 0 Q3 2 0 27 Q-3 2 -22 0 Q-3 -2 0 -27',col,null));
    }
    function pet(i,x,y,k,rot=0,sleep=false){
      group(x,y,k,rot,()=>{
        if(!i) {
          path('M-58 7 L-55 -46 Q-53 -57 -43 -51 L-17 -32 Q0 -36 17 -32 L43 -51 Q53 -57 55 -46 L58 7 C59 62 -59 62 -58 7Z',tints[0],ink,4);
          path('M-10 -32 L-8 -20 M0 -33 L0 -17 M10 -32 L8 -20',null,teal,4);
        } else if(i===1){
          oval(0,0,54,46,'#ffe6c6',ink,4);
          for(const j of [-1,1]) oval(49*j,-9,18,36,'#ee8f68',ink,4,-j*.42);
          oval(0,16,24,18,paper,null);
        } else {
          path('M-14 -32 Q-45 -61 -7 -47 Q25 -64 8 -30',tints[2],ink,4);
          oval(0,4,50,45,tints[2],ink,4);
        }
        for(const j of [-1,1]){
          oval(34*j,13,8,4,'#fa9180',null);
          if(sleep) group(j*21,0,1,0,()=>path('M-7 0 Q0 6 7 0',null,ink,4));
          else oval(21*j,0,4.5,6.5,ink,null);
          if(!i)group(j*51,12,1,0,()=>path('M-10 -3 L10 -5 M-10 4 L10 8',null,ink,2.8));
        }
        if(i===2)path('M-12 12 L0 4 L12 12 L0 20Z','#ffbf42');
        else {
          oval(0,9,i?8:5,i?5:3.5,ink,null);
          if(sleep)oval(0,25,9,10+3*Math.sin(a*6),coral);
          else path('M-11 16 Q-5 24 0 14 Q5 24 11 16');
        }
      });
    }
    function presenter(i,x,y,h){
      const actor=S.cast?.[i], im=actor && image(actor.src);
      if(!im)return;
      group(x,y,h/620,0,()=>{
        oval(0,7,218,27,'#15151319',null);
        const height=640+4*Math.sin(t*3+i);
        c.drawImage(im,-height/3,-height,2*height/3,height);
        plate(-150,-32,300,52,12);
        oval(-103,-6,8,8,i?lilac:coral,null);
        txt(actor.title,10,-5,23,ink,'center',190,800,true);
      });
    }
    function link(x1,y1,x2,y2,color=ink,u=1){
      c.save();c.beginPath();c.moveTo(x1,y1);
      const m=(x1+x2)/2;
      c.bezierCurveTo(m,y1,m,y2,x2,y2);
      c.strokeStyle=color;c.lineWidth=3;c.stroke();
      const v=1-u;
      oval(v*v*v*x1+3*v*u*m+u*u*u*x2,y1*v*v*(1+2*u)+y2*u*u*(1+2*v),7,7,color,paper,2);
      c.restore();
    }
    // Gradual falloff and a faint drafting grid. No texture flicker between subframes.
    const bg=c.createRadialGradient(W*.49,H*.43,50,W*.49,H*.45,Math.max(W,H)*.69);
    bg.addColorStop(0,'#fffef9');bg.addColorStop(1,'#e6e4dc');
    c.fillStyle=bg;c.fillRect(0,0,W,H);
    c.lineCap=c.lineJoin='round';
    const unit=V?W/1080:W/1600;
    c.translate(W/2,V?H*.423:H*.466);c.scale(unit,unit);
    const duration=comp.sceneSeconds;
    const lab=['odds','machine','dial','cool','hot'].includes(shot);
    const cam=lab?camera(shot,a,duration,V):null;
    function grid(project,alpha){
      c.save();c.globalAlpha*=alpha;
      for(let j=-40;j<=40;j++){
        c.beginPath();
        for(const axis of [0,1]){
          const pos=d=>axis?project(j*64,d):project(d,j*64);
          c.moveTo(...pos(-2420).slice(0,2));c.lineTo(...pos(2420).slice(0,2));
        }
        paint(null,j%5?'#656c6940':'#656c6975',1);
      }
      c.restore();
    }
    grid(lab?cam.project:(x,y)=>[x+.06*y,y-.06*x],lab?.26+.39*cam.orbit:.29);
    function arrive(u,x=0,y=0){
      c.translate(x*(1-u),y*(1-u));
      c.globalAlpha*=u;
    }
    if(shot==='fork'){
      const settle=E(0,.94,'55/85');
      group(0,V?-43:0,(V?.96:1.02)+.24*(1-settle),0,()=>{
        const rise=E(.05,.73);
        group(0,-182*rise,1.23-.23*rise,0,()=>{
          plate(-307,-58,614,116);
          txt('窗台上，来了一只',-264,0,51,ink,'left');
          box(174,-36,94,72,'#e6f4ef',12,null);
          txt('?',221,0,52,teal);
        });
        for(let i=0;i<2;i++){
          const x=i?172:-172, u=E(.31+.22*i,.48,'33/100');
          const turn=E(i?b-.2:1.02,.54,'60/60');
          group(0,0,1,0,()=>{
            link(0,-124,x,-23,colors[i],u);
            group(x,101+95*(1-u),1,0,()=>{
              c.scale(.025+.975*Math.abs(Math.cos(turn*Math.PI)),1);
              plate(-130,-123,260,246);
              chip('第'+(i?'二':'一')+'次',0,-116,124,colors[i],24);
              if(turn<.5)txt('?',0,7,94);
              else {pet(i,0,-15,1.22);txt(animals[i],0,77,40,colors[i]);}
            });
          },u);
        }
      });
      for(let i=0;i<2;i++){
        const u=E(.18+.33*i,.54,'33/100');
        group(0,0,1,0,()=>{
          arrive(u,(i?1:-1)*184,54);
          presenter(i,(i?1:-1)*(V?161:533),V?480:262,V?285:563);
        });
      }
      if(a>b)group(0,0,1,0,()=>{star(333,-87,.85,teal);star(-338,174,.7,coral);},E(b,.34));
    }
    if(shot==='window' || shot==='guess'){
      const guess=shot==='guess', reveal=guess?E(0,.56,'0/100'):0;
      const land=guess?1:E(0,.68,'33/100');
      group(V?0:-344,V?-173:0,(V?.94:1.01)+.04*(guess?1:p),-.072*(1-land),()=>{
        arrive(land,-210,35);
        plate(-244,-236,488,474,125);
        box(-223,-215,446,423,'#d5eae6',110);
        c.save();c.clip();
        oval(110,-113,58,58,'#ffbd66',null);
        for(let j=0;j<3;j++){
          const x=(j-1)*182-20*Math.sin(.85*t+j);
          box(x-65,-140+57*j,130,19,paper,12,null);
          oval(x-8,-144+57*j,32,20,paper,null);
        }
        for(let j=0;j<12;j++){
          const h=46+Math.cos(j*5)*45;
          box(-240+j*45,97-h,47,120+h,'#95bdb9',1,null);
        }
        box(-9,-218,18,399,paper,1);box(-225,-53,450,16,paper,1);
        c.restore();
        box(-274,158,548,36,paper,8);
        for(let j=-1;j<=1;j++){
          oval(-159+j*28,62+Math.abs(j)*18,15,48,j===1?'#83c7a8':teal,ink,3,j*.65+.06*Math.sin(3*t+j));
        }
        path('M-201 102 H-119 L-131 158 H-189Z','#f68e63');box(-206,96,92,15,'#ffac86',4);
        group(57,154,reveal,0,()=>{
          path('M42 -9 Q118 1 115 -65',null,ink,25);path('M42 -9 Q118 1 115 -65',null,tints[0],18);
          oval(0,-23,68,28,tints[0]);pet(0,0,-75,1.27,.065*Math.sin(t*3));
        });
        if(!guess) txt('?',62,80+6*Math.sin(4*t),125,ink);
      });
      group(V?0:310,V?240:0,V?.96:1.08,0,()=>{
        if(!guess)arrive(E(.12,.56,'33/100'),124,0);
        chip(guess?'01    /    预测':'填空题',-191,-95,168,teal,24);
        const words='窗台上，来了一只', count=guess?8:Math.max(0,Math.min(8,Math.floor((a-b+.16)*6)));
        txt(words.slice(0,count),-278,0,56,ink,'left');
        if(guess) group(226,0,reveal,0,()=>{box(-49,-46,98,92,tints[0]);txt('猫',0,0,61);});
        else if(count<8 || Math.sin(t*10)>0) box(-275+56*count,-31,5,61,teal,1,null);
        if(guess) group(-14,109,1,-.042,()=>{
          arrive(E(b,.58,'33/100'),0,32);
          box(-264,-38,503,76,null,9,teal,3);
          txt('最可能  ≠  一定会选',-15,0,41,teal);
        });
        else path('M-274 67 H275',null,ink,2);
      });
    }
    function drawMachine(u,drop,reveal){
      oval(0,277,238,19,'#10171a15',null);
      box(-210,75,420,199,teal,36);
      box(-177,157,170,93,ink,30);
      oval(101,204,52,52,paper);
      group(101,204,1,u*tau,()=>box(-40,-11,80,22,coral,8));
      oval(0,-58,204,204,'#e1f3ef',ink,5);
      // Hexagonal packing rotates as a single drum. The lowermost dog exits into the tray.
      const slots=[[-49,-110],[49,-110],[-98,-25],[0,-25],[98,-25],[-147,60],[-49,60],[49,60],[147,60],[0,145]];
      const order=[0,1,0,2,0,0,0,1,0,1];
      group(0,-58,1,u*tau,()=>{
        slots.forEach(([x,y],j)=>{
          if(j===9 && drop>0)return;
          // Load the six cats, three dogs and one bird on the three audible beats.
          const fill=shot==='odds'?0:shot==='machine'?E(.66+order[j]*.42+(9-j)*.026,.41,'55/70'):1;
          const yFall=y-104*(1-fill)+6*Math.sin(2*Math.PI*fill);
          group(x+43*(1-fill),yFall,fill,-u*tau-.5*(1-fill),()=>{
            oval(0,0,43,43,paper);pet(order[j],0,0,.56);
          });
        });
      });
      path('M-175 -88 Q-162 -176 -81 -215',null,'#ffffffcc',13);
      box(-154,-289,308,47,teal,18);txt('S A M P L E',0,-264,23,paper);
      box(-214,114,428,31,paper,9);
      if(drop>0 && !reveal)group(-92*drop,87+117*drop,1,drop*tau,()=>{
        oval(0,0,43,43,paper);pet(1,0,0,.56);
      });
    }
    if(lab){
      const first=shot==='odds', spinning=shot==='machine', intro=shot==='dial', hot=shot==='hot';
      const {project,dock,dial,tilt,orbit}=cam;
      const T=hot?.5+1.5*E(.17,1.49):shot==='cool'?1-.5*E(.42,1.54):1;
      const probs=distribution([.6,.3,.1],T);
      const focus=hot||shot==='cool'?E(b,.63,'33/100')*(1-E(duration-.74,.74)):0;
      const station=V?[0,-619]:[-725,0];
      const [mx,my,mk]=project(...station);
      const [cx,cy,ck]=project(0,0);
      // Receding annotations on the desk share the same vanishing point as the grid.
      function onDesk(x,z,draw){
        const [px,py]=project(x,z),[rx,ry]=project(x+1,z),[dx,dy]=project(x,z+1);
        c.save();c.transform(rx-px,ry-py,dx-px,dy-py,px,py);draw();c.restore();
      }
      if(orbit>0)group(0,0,1,0,()=>{
        onDesk(0,0,()=>{
          c.setLineDash([10,8]);
          box(-424,-289,848,578,null,20,'#59645d',2);
          c.setLineDash([]);
          txt('01   /   候选词元',-421,329,27,ink,'left',360,800,true);
        });
        onDesk(...station,()=>{
          box(-327,-322,654,644,null,21,teal,3);
          txt('02   /   随机采样',-325,364,27,teal,'left',360,800,true);
        });
        if(!V)for(const [x,z,num,label] of [[-725,-739,'03','温度'],[0,-739,'04','下一步'],[-725,724,'00','提示词']]){
          onDesk(x,z,()=>{
            plate(-310,-188,620,376);
            txt(num,-260,-113,38,teal,'left');
            txt(label,-260,14,69,ink,'left');
            path('M-255 107 H236',null,teal,5);
          });
        }
      },orbit);
      if(!V && dock>.1)group(0,0,1,0,()=>{
        link(cx-375*ck,cy,mx+202*mk,my,teal,spinning?E(1.02,.92):.98);
      },dock);
      const rise=first?E(0,.68,'33/100'):1;
      group(cx,cy+42*(1-rise),ck*(1+.044*focus),-.087*orbit,()=>{
        c.scale(1,Math.cos(tilt*.74));
        plate(-385,-246,770,492);
        txt('下一个字的概率',-335,-183,40,ink,'left');
        chip('示例 · 假设一字一个词元',209,-183,298,ink,21);
        path('M-385 -128 H385',null,ink,2);
        probs.forEach((q,i)=>{
          const y=i*111-59, highlight=focus && (hot?2:0)===i;
          const u=first?E(b-.15+[0,1.03,2.02][i],.58,'50/84'):1;
          group(0,y,1,0,()=>{
            if(first)arrive(E(.22+i*.23,.5,'33/100'),57,0);
            if(highlight)group(0,0,1,0,()=>{
              box(-370,-48,740,96,null,12,colors[i],3);
              chip(hot?'10% → 19.3%':'60% → 78.3%',154,-47,190,colors[i],21);
            },focus);
            pet(i,-309,0,.56);txt(animals[i],-235,0,37);
            box(-181,-22,386,44,'#efeee9',5,null);
            if(u>0){
              const w=386*q*u;
              box(-181,-22,w,44,colors[i],3,null);
              if(w>8)path('M'+(w-181)+' -22 l6 -5 v44 l-6 5Z',ink,null);
            }
            txt(u>.015?(100*q*u).toFixed(1)+'%':'—',343,0,37,colors[i],'right',130,850,true);
          },highlight?1:1-focus*.44);
        });
      },rise);
      const crank=spinning?E(b-.14,1.2,'55/55'):0;
      const drop=spinning?E(b+1.05,.4,'33/100'):intro?1:0;
      const reveal=spinning?E(b+1.45,.64,'50/82')*(1-E(duration-.47,.47,'62/52')):0;
      const hinge=ease((dock-.1)/.65,'33/100')*(1-ease(dial/.46,'55/80'));
      group(mx,my,mk,0,()=>{
        c.scale(1,Math.cos(tilt*.62+(1-hinge)*(1.53-tilt*.62)));
        drawMachine(crank,drop,reveal);
      },hinge);
      const turn=ease((dial-.28)/.72,'45/80');
      if(turn>0)group(mx,my,mk*(V?.97:1.07),.15*(1-turn),()=>{
        c.scale(1,.37+.63*turn);
        const angle=(T-.5)*Math.PI-Math.PI*.75;
        txt('温度',0,-212,49);
        oval(0,9,157,157,'#c1c6bc');oval(0,0,157,157,paper);
        oval(0,0,118,118,'#f4f4ee',ink,2);
        for(let j=0;j<=30;j++)group(0,0,1,(j-15)*Math.PI/20,()=>{
          path('M0 -145 V'+(j%5?-137:-125),null,j<=Math.round(20*(T-.5))?teal:ink,j%5?2:4);
        });
        group(0,0,1,angle,()=>path('M-10 -104 L0 -135 L10 -104Z',coral,coral));
        txt('T',0,-44,27,teal);txt(T.toFixed(2),0,11,56,ink,'center',198,850,true);
        txt('低',-44,79,18);txt('高',44,79,18);
        group(0,215,1,0,()=>{
          if(intro)arrive(E(1.45,.62,'33/100'),0,34);
          group(0,-22*focus,1,0,()=>txt('分数 ÷ 温度 → 换算概率',0,0,30,teal),1-focus);
          group(0,22*(1-focus),1,0,()=>txt(hot?'冷门选项机会更多':'热门选项优势更大',0,0,30,hot?lilac:teal),focus);
        });
      },turn);
      if(reveal>0){
        // Rebuild from this subframe only. Never blur text, or sample the previous frame.
        defocused ||= document.createElement('canvas');
        if(defocused.width!==Math.floor(W/5) || defocused.height!==Math.floor(H/5)){
          defocused.width=W/5;defocused.height=H/5;
        }
        const small=defocused.getContext('2d');
        // Blur samples beyond the canvas are transparent. Opaque padding keeps edge
        // pixels independent of the last frame rendered by this worker.
        small.filter='none';
        small.fillStyle='#eae9e2';
        small.fillRect(0,0,defocused.width,defocused.height);
        small.imageSmoothingQuality='high';
        small.filter='blur(2.4px)';
        small.drawImage(c.canvas,0,0,defocused.width,defocused.height);
        c.save();c.resetTransform();c.imageSmoothingEnabled=true;c.globalAlpha=.98*reveal;c.drawImage(defocused,0,0,W,H);c.restore();
        const x=(mx-92*mk)*(1-reveal),y=(my+204*mk)*(1-reveal)-118*Math.sin(Math.PI*reveal);
        group(x,y,1,0,()=>{
          group(0,0,reveal,-.1*(1-reveal),()=>{
            plate(-303,-201,606,402);
            chip('抽样结果',0,-192,164);
            star(177,-89,.94,coral);star(-160,20,.66);
            txt('抽到了狗',0,86,61);
            txt('这一次的概率   30%',0,154,31,coral);
          });
          group(0,-58*reveal,1+1.71*reveal,-.18*Math.sin(reveal*Math.PI),()=>{
            oval(0,0,43,43,'#fff1e5');pet(1,0,0,.56);
          });
        });
      }
    }
    if(shot==='append'||shot==='stories'){
      const story=shot==='stories', pull=story?1:E(b-.6,1.5);
      const dog=story?1:E(.09,.86);
      const follow=story?E(b-.2,1.1,'50/65'):0;
      // The camera backs off the dog token to reveal the alternate context on the same sheet.
      const zoom=V?.95:1.16-.19*pull;
      group(V?0:168-153*pull,V?0:-45+45*pull,zoom,V?0:-.17+.17*pull,()=>{
        if(!V)c.transform(1,.29*(1-pull),-.21*(1-pull),.67+.33*pull,0,0);
        const branches=[-1,1];
        const x0=V?0:-468, y0=V?-351:0;
        const x1=V?-270:-44, x2=V?147:387;
        for(const j of branches){
          const y=j*137;
          if(j<0&&!pull)continue;
          group(0,0,1,0,()=>{
            const col=j<0?teal:coral;
            if(V)path('M-128 -289 H-408 V'+y+' H-353',null,col,4);
            else link(x0+190,y0,x1-83+328*(1-dog),y-176*(1-dog),col,(t*.72+.1)%1);
            group(0,0,1,0,()=>link(x1+83,y,x2-235,y,col,(t*.72+.55)%1),V?dog:pull);
            const travel=j<0?0:1-dog;
            group(x1+(V?270:328)*travel,y-(V?257:176)*travel,1+.26*travel,-.34*travel,()=>{
              plate(-83,-95,166,190);pet(j<0?0:1,0,-23,.91,0,story&&j<0);
              txt(j<0?'猫':'狗',0,54,45,col);
            });
            const show=j<0?E(.14,.68,'40/65'):follow;
            group(x2,y,V||story?1:E(1.98,.85),0,()=>{
              plate(-235,-78,470,156);
              const result=j<0?'打了个哈欠':'叼走了我的拖鞋';
              if(story&&show>.03){
                txt(result.slice(0,Math.ceil(result.length*show)),0,0,48,ink,'center',414);
                if(j<0)txt('z Z',-310,-109+4*Math.sin(t*5),34,teal);
                else group(185,-86,show*.93,-.35-.7*(1-show),()=>{
                  box(-67,-24,134,48,'#ffc65c',24);box(-67,-26,70,52,'#fb886f',21);
                  path('M-42 -8 V8 M-28 -8 V8');
                });
              }else txt('下一步  …',0,0,40,'#696b68');
            });
          },j<0?pull:1);
        }
        plate(x0-190,y0-62,380,124);txt('窗台上，来了一只',x0,y0,38);
        chip('上文',x0-123,y0-64,102);
        if(!V) {
          group(0,-286,1,0,()=>txt('同一个开头，两条故事线',0,0,43),pull);
          if(!story) group(-376,-139,1,0,()=>txt('这次抽中了「狗」',0,0,45,coral),1-pull);
        }
      });
    }
    if(shot==='mistake'){
      const q=E(b-.4,.7), temp=1-.5*E(b+.5,1.2);
      group(V?0:-196,V?-115:0,V?.97:1.08,0,()=>{
        arrive(E(0,.6,'0/100'),-156,18);
        plate(-397,-229,794,458);
        chip('假设模型给出的概率',-224,-175,277);
        txt('T = '+temp.toFixed(2),342,-175,33,ink,'right',200,800,true);
        txt('7 × 8 = ?',0,-84,69);
        const probs=distribution([.6,.4],temp);
        for(let i=0;i<2;i++){
          const y=33+i*107, col=q>.38?(i?teal:coral):ink;
          txt(i?'56':'54',-302,y,48,col);
          box(-222,y-20,365,40,'#e9e9e6',6,null);
          box(-222,y-20,365*probs[i]*E(.36+i*.18,.68,'55/80'),40,col,6,null);
          txt((100*probs[i]).toFixed(1)+'%',286,y,34,col,'right',134,800,true);
          if(q) group(335,y,q,-.13,()=>path(i?'M-16 1 L-4 13 L18 -13':'M-13 -13 L13 13 M13 -13 L-13 13',null,col,7));
        }
      });
      if(V)txt('选得更集中，就更准吗？',0,268,59);
      else group(0,0,1,0,()=>{arrive(E(.21,.58,'33/100'),151,16);presenter(0,478,279,605);});
    }
    if(shot==='end'){
      const u=E(.37,.51,'55/80');
      if(!V)for(let i=0;i<2;i++)group(0,0,1,0,()=>{
        arrive(E(.04+.28*i,.56,'0/100'),i?184:-184,24);
        presenter(i,i?544:-544,254,508);
      });
      else {presenter(0,-161,-122,373);presenter(1,161,-122,373);}
      group(0,V?157:0,(V?1:1.01)+.035*p,-.032,()=>{
        arrive(E(0,.43,'0/100'),0,177);
        plate(-370,-206,740,394);
        chip('温度  /  TEMPERATURE',0,-206,321,teal);
        txt('更稳定',-178,-35,81);txt('更准确',178,-35,81);
        group(0,-35,1+.9*(1-u),-.1,()=>txt('≠',0,0,78,coral),u);
        txt('调低温度，不能保证答对。',0,96,39,teal);
      });
      txt('关注我  ·  下一幕继续',0,V?431:283,26);
    }
    // Fixed typography sits outside the traveling camera.
    if(!V){
      const chapters=[
        ['同一句话，两个答案','fork'],
        ['下一个字怎么选','window','guess'],
        ['随机采样','odds','machine'],
        ['温度改变了什么','dial','cool','hot'],
        ['故事从这里分岔','append','stories'],
        ['稳定性与准确性','mistake','end']
      ];
      const index=chapters.findIndex(row=>row.includes(shot));
      if(index>=0){
        if(lab && cam.orbit>0)group(0,0,1,0,()=>box(-744,-382,275,55,'#f6f5f1',12,null),cam.orbit);
        box(-730,-372,7,35,teal,1,null);
        txt(chapters[index][0],-702,-353,32,ink,'left');
        txt('0'+(index+1)+'   /   06',732,-352,21,teal,'right',200,800,true);
      }
    }
    const caption=S.captions[a>=b?S.captions.length-1:0].replace(/[。，]$/,'');
    const fs=V?46:34, cw=V?888:935,cy=V?613:347;
    box(-cw/2,cy-34,cw,68,'#17181d',10,null);
    txt(caption,0,cy+1,fs,paper,'center',cw-37);
  }
  return {render,probe,camera,distribution,moving:(s,a,d)=>!!probe(s,a,d)[0]};
})();
