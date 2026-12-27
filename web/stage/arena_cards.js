/* Gilded arena. All motion is sampled from the supplied playhead. */
(function (global) {
  'use strict';
  const gold = '#F5D076', ivory = '#FFF6DC', ink = '#100D20', tau = 2 * Math.PI;
  const houses = [
    ['GPT', '全能魔导', '#B997FF', gold],
    ['Claude', '代码架构', '#FF9E57', '#FFD599'],
    ['Gemini', '百万多模态', '#5DF2FF', '#B58BFF'],
    ['DeepSeek', '开源推理', '#4DA6FF', '#99F0FF']
  ];
  const ease = u => 1 - (1 - Math.min(1, Math.max(0, u))) ** 3;
  function pulse(t, bpm = 124) {
    const beat = t * bpm / 60;
    return Math.exp(-5 * (beat - Math.floor(beat)));
  }

  function drawHighlightedLine(ctx, text, x, y, size, maxWidth, highlight = gold,
                               color = ivory, family = '"Microsoft YaHei",sans-serif') {
    const parts = String(text ?? '').split(/【([^】]*)】/g);
    ctx.save();
    ctx.textAlign = 'left';
    ctx.textBaseline = 'middle';
    const measure = () => parts.reduce((sum, s) => sum + ctx.measureText(s).width, 0);
    ctx.font = 'bold ' + size + 'px ' + family;
    size *= Math.min(1, maxWidth / Math.max(1, measure()));
    ctx.font = 'bold ' + size + 'px ' + family;
    x -= measure() / 2;
    parts.forEach((s, i) => {
      ctx.fillStyle = i % 2 ? highlight : color;
      if (s) ctx.fillText(s, x, y);
      x += ctx.measureText(s).width;
    });
    ctx.restore();
  }

  function render(ctx, comp, t, p, getImage) {
    const s = comp.arena_stage;
    const {width: W, height: H} = ctx.canvas;
    const poster = s.layout === 'arena_poster', wide = W >= H && !poster;
    // Logical boards fit uniformly inside their respective delivery rectangles.
    const w = poster ? 1080 : wide ? 1760 : 900, h = poster ? 1440 : wide ? 960 : 1180;
    const scale = poster || wide ? Math.min(W/w, H/h) : Math.min(.84*W/w, .625*H/h);
    const mid = w/2, bpm = +s.bpm || +comp.bpm || 124;
    const kick = pulse(t, bpm), beat = t*bpm/60;
    const serif = 'Georgia,"SimSun",serif';
    const line = (...args) => drawHighlightedLine(ctx, ...args);
    function gradient(x,y,X,Y,...colors) {
      const g = ctx.createLinearGradient(x,y,X,Y);
      colors.forEach((c,i) => g.addColorStop(i/(colors.length-1),c));
      return g;
    }
    function paint(fill, stroke, width = 2) {
      if (fill) { ctx.fillStyle = fill; ctx.fill(); }
      if (stroke) { ctx.strokeStyle = stroke; ctx.lineWidth = width; ctx.stroke(); }
    }
    function disc(x,y,r,fill,stroke,width) {
      ctx.beginPath(); ctx.arc(x,y,r,0,tau); paint(fill,stroke,width);
    }
    function halo(x,y,r,color) {
      const g = ctx.createRadialGradient(x,y,0,x,y,r);
      g.addColorStop(0,color); g.addColorStop(1,'transparent');
      disc(x,y,r,g);
    }
    function polygon(points,fill,stroke,width,closed=true) {
      ctx.beginPath();
      for (const [x,y] of points) ctx.lineTo(x,y);
      if (closed) ctx.closePath();
      paint(fill,stroke,width);
    }
    function frame(x,y,a,b,d,fill,stroke,width) {
      const X=x+a, Y=y+b;
      polygon([[x+d,y],[X-d,y],[X,y+d],[X,Y-d],[X-d,Y],[x+d,Y],[x,Y-d],[x,y+d]],fill,stroke,width);
    }
    function star(x,y,r,c) {
      polygon(Array.from({length:16},(_,i)=>{
        const a=i*tau/16, l=r*(i%2 ? .21 : i%4 ? .54 : 1);
        return [x+Math.cos(a)*l,y+Math.sin(a)*l];
      }),c);
    }
    function seal(x,y,r,c,houseIndex=0) {
      halo(x,y,r*2,c+'55');
      disc(x,y,r,ink,c,2);
      disc(x,y,r*.82,null,c+'77',1);
      ctx.save();
      ctx.translate(x,y);
      const unit = r*(.7+.09*kick);
      ctx.scale(unit,unit);
      if (houseIndex === 1) {
        // A stepped arch, a cut prism and an alchemical vessel.
        polygon([[-.68,.6],[-.68,-.3],[0,-.84],[.68,-.3],[.68,.6]],null,c,.15,false);
        polygon([[-.32,.6],[-.32,-.12],[0,-.39],[.32,-.12],[.32,.6]],null,c,.12,false);
      } else if (houseIndex === 2) {
        polygon([[0,-.9],[.72,0],[0,.9],[-.72,0]],null,c,.14);
        polygon([[0,-.9],[.3,0],[0,.9],[-.3,0]],c);
      } else if (houseIndex === 3) {
        polygon([[-.21,-.78],[-.21,-.23],[-.74,.62],[.74,.62],[.21,-.23],[.21,-.78]],null,c,.14);
        polygon([[-.52,.22],[.52,.22],[.72,.62],[-.72,.62]],c);
      } else star(0,0,1,c);
      ctx.restore();
    }
    function pill(x,y,a,b,text,c,solid=false) {
      ctx.beginPath(); ctx.roundRect(x-a/2,y-b/2,a,b,b/2);
      paint(solid ? gradient(x,y-b/2,x,y+b/2,ivory,c) : ink,c,2);
      line(text,x,y,b*.56,a-b*.6,c,solid ? ink : c);
    }
    function house(item,i) {
      const found=houses.find(([name])=>name===(item.name || item.winner));
      const [name,tag,base,foil]=found || houses[i];
      const color=/^#[a-f\d]{6}$/i.test(item.accent) ? item.accent : base;
      return {name:item.name || name,tag:item.class_tag || tag,color,foil};
    }
    function portrait(item,x,y,a,b,avatar=false) {
      const img=item.src && getImage(item.src);
      if (!img) return;
      const ratio=(img.naturalWidth || img.width)/(img.naturalHeight || img.height);
      if (!Number.isFinite(ratio) || !ratio) return;
      // Top anchor preserves the crown. Avatars zoom into the upper body.
      const height=avatar ? b*(ratio>1 ? 1.42 : 2.6) :
        ratio>1 ? Math.max(b,a/ratio) : Math.min(b*.99,a/ratio);
      // Keep the fade anchored to the visible base even for oversized art.
      const width=height*ratio, top=y-(avatar ? height*.035 : 0);
      ctx.drawImage(img,x+(a-width)/2,top,width,height);
      if (!avatar) {
        const end=Math.min(top+height,y+b);
        ctx.fillStyle=gradient(0,end-b*.29,0,end,'#100D2000',ink);
        ctx.fillRect(x,end-b*.29,a,y+b-end+b*.29+1);
      }
    }
    function card(item,i,x,y,a,b,hero=false) {
      const {name,tag,color,foil}=house(item,i);
      const rim=gradient(x,y,x+a,y+b,foil,ivory,color,'#655332',gold);
      frame(x,y,a,b,28,ink,rim,4);
      ctx.save(); ctx.clip();
      halo(x+a*.5,y+b*.39,a*.72,color+'AA');
      for(let j=0;j<4;j++) disc(x+a/2,y+b*.48,a*(.27+j*.058),null,foil+'66',1.5);
      const foot=hero ? 0 : Math.min(b*.24,104);
      portrait(item,x,y,a,b-foot*.55);
      const u=((beat/4+i*.23)%1)*2-.5, k=x+a*u;
      ctx.globalCompositeOperation='screen';
      ctx.globalAlpha=.32+.28*kick;
      ctx.fillStyle=gradient(k-a*.25,y,k+a*.25,y+b*.085,'transparent',color+'44','#FFFFFF77',foil+'55','transparent');
      ctx.fillRect(x,y,a,b);
      ctx.restore();
      frame(x+9,y+9,a-18,b-18,23,null,foil+'88',1.5);
      seal(x+45,y+45,31,foil,Math.max(0,houses.findIndex(h=>h[0]===name)));
      star(x+a-24,y+23,17+kick*6,ivory);
      if (!hero) {
        const cy=y+b-foot*.61;
        frame(x+16,cy-foot*.52,a-32,foot,18,gradient(x,cy,x+a,cy,ink,'#272038',ink),rim);
        line(name,x+a/2,cy-foot*.18,foot*.51,a-64,gold,ivory,serif);
        line(tag,x+a/2,cy+foot*.22,foot*.32,a-66,gold,color);
      }
    }
    function gallery() {
      for(let i=0;i<4;i++) {
        const item=s.cast?.[i] || {};
        if (poster) card(item,i,38+i%2*512,i<2 ? 34 : 800,492,502);
        else if (wide) card(item,i,16+i*438,301,414,630);
        else card(item,i,10+i%2*448,270+Math.floor(i/2)*456,432,436);
      }
      if (poster) {
        frame(18,555,1044,225,50,ink,gold,3);
        seal(mid,555,36,gold);
        line(s.title || '35 秒选对 AI',mid,646,94,920,gold,gradient(0,598,0,696,ivory,gold,'#B88739'));
        line(s.headline || s.sub || '【四大模型】六维能力图鉴',mid,733,47,910);
        pill(mid,1370,610,80,s.badge || '建议收藏 · 精准选型',gold);
      } else {
        line(s.eyebrow || '2026 AI TIER GUIDE // 35 秒精准选型',mid,31,30,w-60,gold,gold);
        line(s.title || '四大顶流 AI',mid,wide?124:113,wide?113:96,w-48);
        line(s.headline || '到底【怎么选】不踩坑？',mid,wide?232:210,wide?72:65,w-54);
      }
    }
    function radar(x,y,r,c) {
      const stats=Array.from({length:6},(_,i)=>s.stats?.[i] || {});
      const point=(i,d)=>[x+Math.sin(i*tau/6)*d,y-Math.cos(i*tau/6)*d];
      const growth=ease((p-.08)/.4);
      halo(x,y,r*1.54,c+'35');
      for(let j=1;j<=5;j++) polygon(stats.map((_,i)=>point(i,r*j/5)),null,j===5?gold+'BB':ivory+'45');
      stats.forEach((_,i)=>polygon([[x,y],point(i,r)],null,ivory+'55',1.5,false));
      const values=stats.map(st=>Math.min(100,Math.max(0,+st.value || 0)));
      const nodes=values.map((v,i)=>point(i,v*r*growth/100));
      ctx.save();
      ctx.shadowBlur=14+kick*9; ctx.shadowColor=c;
      polygon(nodes,gradient(x,y-r,x,y+r,c+'AA',c+'36'),c,5);
      nodes.forEach(([X,Y])=>disc(X,Y,7,ivory,c,3));
      ctx.restore();
      stats.forEach((st,i)=>{
        const [X,Y]=point(i,r);
        const side=i%3!==0;
        const dx=side ? (i<3?1:-1)*118 : 0;
        const dy=side ? 0 : i===0 ? -43 : 43;
        line((st.label || '')+' 【'+values[i]+'】',X+dx,Y+dy,wide?41:38,side?202:320,c);
      });
    }
    function hero() {
      const {name,color,tag}=house(s,0);
      const cx=wide?1270:205;
      card(s,0,wide?30:408,14,wide?735:478,wide?925:508,true);
      line(s.rank || 'CLASS 01 / 04',cx,wide?54:88,wide?34:29,wide?800:360,gold,gold,serif);
      line(name,cx,wide?137:197,wide?104:89,wide?780:370,gold,ivory,serif);
      line(s.class_title || tag,cx,wide?214:296,wide?46:43,wide?760:360,gold,color);
      if(s.avoid_tag) pill(cx,wide?288:412,wide?320:286,56,s.avoid_tag,color);
      radar(wide?cx:mid,wide?584:798,wide?174:190,color);
      const y=wide?898:1115, x=wide?cx:mid, a=wide?920:878;
      frame(x-a/2,y-51,a,102,26,gradient(x-a/2,y,x+a/2,y,ink,color+'35',ink),gold);
      line(s.best_for,x,y,48,a-66,gold);
    }
    function matrix() {
      line(s.headline || '【一句话选型】直接抄作业',mid,wide?63:76,wide?82:72,w-50);
      pill(mid,wide?154:184,510,58,s.sub || '1 秒对号入座 · 建议收藏',gold);
      (s.rows || []).slice(0,4).forEach((row,i)=>{
        const u=ease((p-.05-.1*i)/.2);
        if (!u) return;
        const {color,name}=house(row,i);
        const a=wide?1520:868, b=wide?161:206;
        const x=mid-a/2, y=(wide?294:346)+i*(wide?185:233);
        ctx.save();
        ctx.translate(0,(1-u)*21);
        ctx.globalAlpha*=u;
        frame(x,y-b/2,a,b,27,gradient(x,y,x+a,y,color+'41',ink,'#201B30'),color,2);
        const r=wide?65:72;
        ctx.save();
        disc(x+100,y,r,ink,color,4); ctx.clip();
        portrait(row,x+100-r,y-r,r*2,r*2,true);
        ctx.restore();
        const end=x+a-(wide?370:262), start=x+190;
        line(row.need,(start+end)/2,y,wide?55:43,end-start-15,color);
        const px=x+a-(wide?185:137);
        pill(px,y-(row.badge?20:0),wide?310:222,77,row.winner || name,color,true);
        if(row.badge) line(row.badge,px,y+50,29,218,gold,color);
        ctx.restore();
      });
    }
    function outro() {
      const y=h/2;
      seal(mid,y-194,94,gold);
      line(s.title || '关注我 · 下一幕继续',mid,y,84,w-76);
      line(s.sub || 'AI 实战选型与原理',mid,y+100,45,w-100,gold,gold);
      (s.credits || []).slice(0,2).forEach((credit,i)=>line(credit,mid,y+234+i*50,29,w-100,gold,'#D7CCE5'));
    }

    ctx.save();
    ctx.fillStyle=gradient(0,0,W,H,'#090812','#161228','#090812');
    ctx.fillRect(0,0,W,H);
    ctx.translate(W/2,poster || wide ? H/2 : H*.4675);
    ctx.scale(scale,scale);
    halo(0,0,840,'#55328A55');
    ctx.save();
    ctx.rotate(t*.028);
    for(let j=0;j<90;j++) {
      ctx.rotate(tau/90);
      polygon([[0,450],[0,1180]],null,'#E8C56E12',1,false);
      if(j%5===0) star(0,704,9,gold+'88');
    }
    for(const r of [475,486,674,683,725,884]) disc(0,0,r,null,'#E8C56E33',2);
    ctx.restore();
    for(let j=0;j<66;j++) {
      const x=(j*617)%2039-1020, y=1030-(j*373+t*(8+j%13))%2060;
      star(x,y,2+j%7,gold+'70');
    }
    ctx.translate(-mid,-h/2);
    if (s.layout==='hero_card') hero();
    else if (s.layout==='quick_matrix') matrix();
    else if (s.layout==='arena_outro') outro();
    else gallery();
    ctx.restore();
  }

  global.CineArenaCards = { render, pulse, drawHighlightedLine };
})(window);
