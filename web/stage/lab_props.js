// V12 desk props. Work in a local 640 × 360 model space, never advance a simulation.
window.CineLab = (() => {
  'use strict';
  const {clamp,lerp}=window.CineCore;
  const material=(top,front,side)=>({top,front,back:side,right:side,left:side,brushed:true,edge:'#10273839'});
  const porcelain=material('#FFFDF7','#EDECE5','#BAC8CF');
  const graphite=material('#47596C','#243345','#152635');
  const jade=material('#63E9BD','#198F7D','#13695F');
  const orange=material('#FFCA81','#F07339','#AD3D1F');
  const blue=material('#92C6FF','#477FC9','#255593');
  const brass=material('#FDE5A6','#CA9134','#895D31');
  const colors=[jade,blue,brass,orange,porcelain];
  const ease=u=>{u=clamp(u,0,1);return u*u*(3-2*u);};

  function draw(g,proj,n,t,entrance,D) {
    const scale=Math.min(n.w/640,n.h/360);
    const P=(x,y,z=0)=>proj(n.wx+x*scale,n.wy+y*scale,n.wz+z*scale);
    const u=clamp((t-n.enter)/n.duration,0,1);
    const at=(start,width)=>ease((u-start)/width);
    const s=P(0,0)[3]*scale;
    const block=(x,y,z,w,d,h,c)=>D.drawBox3D(g,P,x-w/2,y-d/2,z,w,d,h,c);
    const dot=(p,r,color)=>{
      g.fillStyle=color;g.beginPath();g.arc(p[0],p[1],r*s,0,Math.PI*2);g.fill();
    };
    const link=(a,b,width,color)=>{
      g.strokeStyle=color;g.lineCap='round';g.lineWidth=width*s;
      g.beginPath();g.moveTo(...a.slice(0,2));g.lineTo(...b.slice(0,2));g.stroke();
    };
    const print=(msg,x,y,z,size,ink='#14283A')=>{
      const a=P(x,y,z),b=P(x+2,y,z);
      g.save();g.translate(a[0],a[1]);g.rotate(Math.atan2(b[1]-a[1],b[0]-a[0]));
      g.textAlign='center';g.textBaseline='middle';g.fillStyle=ink;
      g.font='800 '+size*scale*a[3]+'px "Microsoft YaHei",sans-serif';g.fillText(msg,0,0);
      g.restore();
    };
    g.save();g.globalAlpha*=entrance;
    D.foot(g,proj,n.wx,n.wy,600*scale,217*scale,150*scale,.85);
    block(0,0,0,624,244,19,graphite);
    block(0,0,19,620,240,7,porcelain);
    // Machined front rail and index marks.
    for(let j=0;j<19;j++)block(-270+j*30,106,26,2,j%3?8:15,1,graphite);
    switch(n.prop) {
      case 'tokens': {
        const words=(n.words||['月','亮','替','我','抱','你']).slice(0,6);
        words.forEach((word,i)=>{
          const f=at(.055*i,.38),x=(i-(words.length-1)/2)*93;
          const z=36+135*(1-f)+20*Math.sin(f*Math.PI);
          block(x,0,26,84,86,8,graphite);
          block(x,0,z,78,78,37,i%2?jade:porcelain);
          print(word,x,0,z+38,32);
          if(f>.96)dot(P(x,62,30),4,'#0DA782');
        });
        break;
      }
      case 'library':
        for(const x of [-265,265])block(x,0,26,18,130,230,graphite);
        for(let row=0;row<2;row++) {
          const z=row*114+26;
          block(0,0,z,542,132,10,graphite);
          for(let i=0;i<16;i++) {
            const f=at(row*.32+i*.019,.2);
            if(!f)continue;
            const x=(i-7.5)*31,h=(73+((i*7+row*3)%5)*6)*f;
            const y=i===11 && row===1?55*at(.68,.22):0;
            block(x,y,z+10,28,98,h,colors[(i*3+row)%5]);
            if(h>34)for(const dz of [17,23])block(x,y+50,z+dz,21,2,2,porcelain);
          }
        }
        block(0,0,253,550,136,12,graphite);break;
      case 'puzzle': {
        for(let i=0;i<3;i++) {
          const gap=i===1?1-at(.15,.36)+.68*at(.62,.31):0;
          const x=(i-1)*151,z=27+gap*176,c=i===1?orange:jade;
          block(x,0,z,146,128,42,c);
          if(i<2)block(x+81,0,z,27,40,42,c);
          print(['证据','猜测','结论'][i],x,0,z+44,23,'#112738');
        }
        const v=at(.5,.13);
        if(v>0) for(const dir of [-1,1])link(P(-19*v,80,101-dir*26*v),P(19*v,80,101+dir*26*v),8,'#EF4425');
        break;
      }
      case 'distill':
        for(let i=0;i<5;i++)for(let j=0;j<5;j++)
          block(-255+i*42,0,26+j*43,39,104,40,j===4?blue:graphite);
        for(let i=0;i<9;i++) {
          const f=at(.025+i*.055,.44),x=lerp(-105,134+i%3*48,f);
          const z=lerp(184,27+Math.floor(i/3)*49,f)+112*Math.sin(f*Math.PI);
          block(x,0,z,44,54,45,i%3===0?brass:jade);
        }
        break;
      case 'multimodal': {
        block(-182,0,28,169,72,132,graphite);block(-208,0,160,66,57,19,graphite);
        const lens=P(-184,43,102);
        for(const [r,c] of [[44,'#94A6B3'],[39,'#09182C'],[29,'#255781'],[21,'#0B2840']])dot(lens,r,c);
        dot(P(-193,44,117),7,'#A0EAF2');
        dot(P(-123,43,140),6,'#FF734E');
        block(0,0,26,92,72,10,graphite);block(0,0,36,12,17,69,graphite);
        block(0,0,96,56,42,100,jade);
        for(let i=0;i<6;i++)block(0,22,115+i*12,39,2,4,graphite);
        for(let j=0;j<11;j++) {
          const h=15+at(.13,.32)*(38+62*Math.sin(j*2+u*17)**2);
          block(100+j*16,0,99-h/2,11,14,h,j%3?blue:orange);
        }
        break;
      }
      case 'agent': {
        block(-184,0,26,125,117,36,graphite);
        const pickup=at(.08,.19),travel=at(.28,.44),release=at(.76,.18);
        const x=lerp(8,217,travel),z=32+116*Math.sin(travel*Math.PI);
        const a=P(-184,0,66), b=P(-173+travel*122,0,272), c=P(x,0,z+126);
        for(const [l,r] of [[a,b],[b,c]]) {
          link(l,r,42,'#1E3143');link(l,r,32,'#F9A34A');
          link(l,r,6,'#FFCF85');
        }
        for(const p of [a,b,c]){dot(p,25,'#243348');dot(p,15,'#DBE4E5');dot(p,7,'#3A5163');}
        block(x,0,z,69,68,68,jade);
        for(const dir of [-1,1]){
          const d=dir*(43+24*(1-pickup+release));
          link(P(x,0,z+109),P(x+d,0,z+83),13,'#1D3143');
          link(P(x+d,0,z+83),P(x+d,0,z+36),13,'#1D3143');
        }
        break;
      }
      case 'reasoning':
        for(let level=1;level<=3;level++)for(let i=0;i<2**level;i++) {
          const f=at((level-1)*.19,.25);
          const x=(i+.5)*548/2**level-274;
          const px=(Math.floor(i/2)+.5)*548/2**(level-1)-274;
          const p=P(px,0,40+(level-1)*85),q=P(lerp(px,x,f),0,40+(level-1+f)*85);
          const on=i===(5>>(3-level)) && u>.53+.1*level;
          if(f>0){link(p,q,on?9:4,on?'#00D49C':'#99BCD7');dot(q,15,'#183750');dot(q,11,on?'#06E6AC':'#E3F6FF');}
        }
        dot(P(0,0,40),15,'#EC713B');break;
    }
    g.restore();
  }
  return {draw};
})();
