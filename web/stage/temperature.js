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
  // Main camera or object motion windows, in local seconds.
  function probe({layout,beat},a) {
    const windows={
      fork:[[0,.55],[beat-.25,.65]], window:[[0,.65],[beat,.65]],
      guess:[[0,.64],[beat,.5]], odds:[[0,.56],[beat-.3,.7],[beat+.75,.7],[beat+1.8,.7]],
      machine:[[0,.65],[beat-.15,1.2],[beat+1.05,.65]], dial:[[0,.85],[beat-.4,.9]],
      cool:[[.38,1.72],[beat,.9],[4.82,.96]], hot:[[.15,1.65],[beat,.9],[4,.96]], append:[[0,1],[beat-.6,1.5]],
      stories:[[0,.7],[beat-.4,.92]], mistake:[[0,.7],[beat-.4,.7],[beat+.5,1.2]], end:[[0,.65]]
    };
    for (const [start,span] of windows[layout]||[]) {
      if(a>=start && a<start+span) return ['80/80',(a-start)/span];
    }
    return [null,1];
  }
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
    group(0,0,1,-.065+.012*Math.sin(t*.5),()=>{
      c.beginPath();
      for(let j=-24;j<=24;j++){
        const x=j*56-24*Math.sin(t*.55);
        c.moveTo(x,-1400);c.lineTo(x,1400);c.moveTo(-1400,j*56);c.lineTo(1400,j*56);
      }
      paint(null,'#54503c0c',1);
    });
    if(shot==='fork'){
      const flip=E(b-.31,.62);
      group(0,V?-28:0,(V?.96:1.08)+.035*p,0,()=>{
        txt('同一句话，两个答案',0,-236,65);
        box(-290,-149,580,103);txt('窗台上，来了一只',0,-96,47);
        for(let i=0;i<2;i++){
          const x=i?178:-178, u=i?flip:E(.18,.6);
          path('M0 -46 V-25 Q0 -4 '+(x/2)+' -4 H'+x+' V45',null,colors[i],4);
          group(x,139+(1-u)*22,1+.08*Math.sin(u*Math.PI),i?.046:-.05,()=>{
            plate(-128,-100,256,190);
            if(u<.48) txt('?',0,-8,90);
            else {pet(i,0,-17,1.1);txt(animals[i],0,54,36,colors[i]);}
            chip('0'+(i+1),-93,-96,68,colors[i]);
          });
        }
      });
      if(!V){presenter(0,-537,301,600);presenter(1,537,301+(1-flip)*65,600);}
      else {presenter(0,-156,483,288);presenter(1,156,483,288);}
      star(350,-164,.86,teal);star(-350,184,.72,coral);
    }
    if(shot==='window' || shot==='guess'){
      const guess=shot==='guess', reveal=guess?E(0,.56,'0/100'):0;
      group(V?0:-344,V?-173:0,(V?.98:1.08)+p*.035,0,()=>{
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
        if(!guess) txt('?',62,80,125,ink);
      });
      group(V?0:310,V?240:0,V?.96:1.08,0,()=>{
        chip(guess?'01    /    预测':'填空题',-191,-95,168,teal,24);
        const words='窗台上，来了一只', count=guess?8:Math.max(0,Math.min(8,Math.floor((a-b+.16)*6)));
        txt(words.slice(0,count),-278,0,56,ink,'left');
        if(guess) {box(177,-46,98,92,tints[0]);txt('猫',226,0,61);}
        else box(-275+56*count,-31,5,61,teal,1,null);
        if(guess) txt('最可能  ≠  一定会选',-275,104,43,teal,'left',540);
        else path('M-274 67 H275',null,ink,2);
      });
    }
    if(['odds','dial','cool','hot'].includes(shot)){
      const first=shot==='odds', intro=shot==='dial', hot=shot==='hot';
      const T=first||intro?1:hot?.5+1.5*E(.15,1.65):1-.5*E(.38,1.72);
      const probs=distribution([.6,.3,.1],T);
      const open=intro?E(b-.4,.9):1;
      const focus=first||intro?0:E(b,.9)*(1-E(comp.sceneSeconds-1,.96));
      const left=first||V?0:275+170*(1-open);
      // Tilt and dolly into the selected row without detaching its number from its bar.
      c.save();
      if(!V){
        c.translate(-138*focus,(hot?-42:-18)*focus);
        c.transform(1+.155*focus,-.04*focus,.045*focus,1+.155*focus,0,0);
      }
      group(left,first?0:V?222+164*(1-open):0,(V?1:1.1)+(first?.14:0),first?-.042+.045*p:0,()=>{
        group(0,0,intro?ease((open-.42)/.58,'33/100'):1,0,()=>{
          plate(-385,-246,770,492);
          txt(first?'下一个字，选谁？':'下一个字的概率',-335,-183,40,ink,'left');
          if(first) chip('示例 · 假设一字一个词元',208,-183,296,ink,21);
          else chip('示例数据',276,-183,137,ink,22);
          path('M-385 -128 H385',null,ink,2);
          probs.forEach((q,i)=>{
            const u=first?E(b-.3+1.05*i,.7):1;
            const y=i*111-59;
            if(focus && (hot?2:0)===i){
              group(0,y,1,0,()=>{
                box(-370,-48,740,96,null,12,colors[i],3);
                chip(hot?'10% → 19.3%':'60% → 78.3%',154,-47,190,colors[i],21);
              },focus);
            }
            pet(i,-309,y,.56); txt(animals[i],-235,y,37);
            box(-181,y-22,386,44,'#eeece5',5,null);
            if(u>0)box(-181,y-22,386*q*u,44,colors[i],5,null);
            txt(u>.01?(100*q).toFixed(first?0:1)+'%':'—',343,y,37,colors[i],'right',130,850,true);
          });
        });
      });
      c.restore();
      if(!first)group(V?0:-452*open-65*focus,V?-249*open:-14*(1-open),(V?1.15:1.26)-open*(V?.23:.05)-.23*focus,0,()=>{
        const angle=(T-.5)/1.5*Math.PI*1.5-Math.PI*.75;
        txt('温度',0,-212,49);
        oval(0,0,154,154,paper);oval(0,0,119,119,'#efede7',ink,2);
        for(let j=0;j<=30;j++)group(0,0,1,(j-15)*Math.PI/20,()=>{
          path('M0 -144 V'+(j%5?-137:-126),null,j<=Math.round(20*(T-.5))?teal:ink,j%5?2:4);
        });
        group(0,0,1,angle,()=>path('M-10 -104 L0 -135 L10 -104Z',coral,coral));
        txt('T',0,-44,28,teal);txt(T.toFixed(2),0,11,56,ink,'center',199,850,true);
        txt('低',-44,79,18);txt('高',44,79,18);
        txt(intro?'分数 ÷ 温度 → 换算概率':hot?'冷门选项机会更多':'热门选项优势更大',0,213,30,hot?lilac:teal);
      });
    }
    if(shot==='machine'){
      const u=E(b-.15,1.2,'55/55'), drop=E(b+1.05,.65,'33/100');
      group(V?0:-326,V?-110:0,V?.96:1.12,0,()=>{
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
            group(x,y,1,-u*tau,()=>{
              oval(0,0,43,43,paper);pet(order[j],0,0,.56);
            });
          });
        });
        path('M-175 -88 Q-162 -176 -81 -215',null,'#ffffffcc',13);
        box(-154,-289,308,47,teal,18);txt('S A M P L E',0,-264,23,paper);
        box(-214,114,428,31,paper,9);
        if(drop>0)group(-92*drop,87+117*drop,1,drop*tau,()=>{
          oval(0,0,43,43,paper);pet(1,0,0,.56);
        });
      });
      group(V?0:300,V?309:0,V?.83:1,0,()=>{
        if(!V) presenter(1,236,298,529);
        group(V?0:-112,V?0:-62,1,0,()=>{
          plate(-190,-150,380,300);chip('随机采样',0,-148,166);
          if(drop<.28){
            for(let i=0;i<3;i++){
              pet(i,-112,79*i-77,.58);
              txt('× '+[6,3,1][i],4,79*i-77,40);
              oval(117,79*i-77,10,10,colors[i],null);
            }
          }else{
            pet(1,0,-30,1.6,-.1+Math.sin(5*a)*.06);
            txt('抽到了狗',0,88,45,coral);
            star(131,-77,1,coral);star(-123,21,.74);
          }
        });
      });
    }
    if(shot==='append'||shot==='stories'){
      const story=shot==='stories', pull=story?1:E(b-.6,1.5);
      const dog=story?1:E(.09,.86);
      const follow=story?E(b-.4,.92):0;
      // The camera backs off the dog token to reveal the alternate context on the same sheet.
      const zoom=V?.95:1.29-.29*pull;
      group(V?0:168-153*pull,V?0:-111+111*pull,zoom,V?0:-.12+.13*pull,()=>{
        if(!V)c.transform(1,.12*(1-pull),-.24*(1-pull),.71+.29*pull,0,0);
        const branches=[-1,1];
        const x0=V?0:-468, y0=V?-351:0;
        const x1=V?-270:-44, x2=V?147:387;
        for(const j of branches){
          const y=j*155;
          if(j<0&&!pull)continue;
          group(0,0,1,0,()=>{
            const col=j<0?teal:coral;
            if(V)path('M-128 -289 H-408 V'+y+' H-353',null,col,4);
            else link(x0+190,y0,x1-83,y,col,(t*.72+.1)%1);
            group(0,0,1,0,()=>link(x1+83,y,x2-235,y,col,(t*.72+.55)%1),V?1:pull);
            group(x1,y,j<0?1:.73+.27*dog,0,()=>{
              plate(-83,-95,166,190);pet(j<0?0:1,0,-23,.91,0,story&&j<0);
              txt(j<0?'猫':'狗',0,54,45,col);
            });
            const show=j<0?E(0,.65):follow;
            group(x2,y,V||story?1:E(1.98,.85),0,()=>{
              plate(-235,-78,470,156);
              const result=j<0?'打了个哈欠':'叼走了我的拖鞋';
              if(story&&show>.03){
                txt(result.slice(0,Math.ceil(result.length*show)),0,0,48,ink,'center',414);
                if(j<0)txt('z Z',-306,-109,34,teal);
                else group(185,-86,.93,-.35,()=>{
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
          group(0,-308,1,0,()=>txt(story?'同一个开头，两条故事线':'把抽到的字接回上文',0,0,46),pull);
          if(!story) group(-330,-97,1,0,()=>txt('这次抽中了「狗」',0,0,45,coral),1-pull);
        }
      });
    }
    if(shot==='mistake'){
      const q=E(b-.4,.7), temp=1-.5*E(b+.5,1.2);
      group(V?0:-196,V?-115:0,V?.97:1.12,0,()=>{
        plate(-397,-229,794,458);
        chip('假设模型给出的概率',-224,-175,277);
        txt('T = '+temp.toFixed(2),342,-175,33,ink,'right',200,800,true);
        txt('7 × 8 = ?',0,-84,69);
        const probs=distribution([.6,.4],temp);
        for(let i=0;i<2;i++){
          const y=33+i*107, col=q>.38?(i?teal:coral):ink;
          txt(i?'56':'54',-302,y,48,col);
          box(-222,y-20,365,40,'#e9e9e6',6,null);
          box(-222,y-20,365*probs[i],40,col,6,null);
          txt((100*probs[i]).toFixed(1)+'%',286,y,34,col,'right',134,800,true);
          if(q) group(335,y,q,-.13,()=>path(i?'M-16 1 L-4 13 L18 -13':'M-13 -13 L13 13 M13 -13 L-13 13',null,col,7));
        }
      });
      if(V)txt('选得更集中，就更准吗？',0,268,59);
      else presenter(0,478,300,614);
    }
    if(shot==='end'){
      const u=E(0,.65);
      if(!V){presenter(0,-540,290,535);presenter(1,540,290,535);}
      else {presenter(0,-161,-122,373);presenter(1,161,-122,373);}
      group(0,V?157:0,(V?1:1.03)+.035*p,-.032,()=>{
        plate(-370,-206,740,394);
        chip('温度  /  TEMPERATURE',0,-206,321,teal);
        txt('更稳定    更准确',0,-35,83);
        group(0,-35,1+.9*(1-u),-.1,()=>txt('≠',0,0,78,coral),u);
        txt('调低温度，不能保证答对。',0,96,39,teal);
      });
      txt('关注我  ·  下一幕继续',0,V?431:283,26);
    }
    const caption=S.captions[a>=b?S.captions.length-1:0].replace(/[。，]$/,'');
    const fs=V?46:38, cw=Math.min(V?888:1320,fs*caption.length+48),cy=V?613:343;
    box(-cw/2,cy-36,cw,72,'#161719',10,null);
    txt(caption,0,cy+1,fs,paper,'center',cw-37);
  }
  return {render,probe,distribution,moving:(s,a)=>!!probe(s,a)[0]};
})();
