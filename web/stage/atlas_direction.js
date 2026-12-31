// V13. Every pose is a function of the film clock, including the frame before a cut.
window.CineDirection = (() => {
  'use strict';
  const C=window.CineCore, rad=Math.PI/180;
  function pose(track,t) {
    let a=track.initial;
    for(const k of track.keys) {
      if(t<k.start) break;
      if(t>=k.end){
        a=k.pass_only ? [k.dest[0], k.dest[1], k.dest[2], k.dest[3], 0] : k.dest;
        continue;
      }
      const rawU=(t-k.start)/(k.end-k.start);
      const u=C.applyEase(rawU,k.ease);
      const b=k.dest, arc=Math.sin(Math.PI*u);
      const out=a.map((v,i)=>v+(b[i]-v)*u);
      out[1]+=arc*k.arc; out[2]+=arc*k.lift;
      if (k.pass_only) {
        // Near-camera passing prop appears smoothly ONLY during movement, vanishing cleanly on hold.
        out[4]=Math.pow(Math.max(0, Math.sin(Math.PI*rawU)), 0.72);
      }
      return out;
    }
    return a;
  }
  function path(g,pts,fill,stroke,width=3){
    g.beginPath();pts.forEach(([x,y],i)=>i?g.lineTo(x,y):g.moveTo(x,y));g.closePath();
    if(fill){g.fillStyle=fill;g.fill();}
    if(stroke){g.lineWidth=width;g.strokeStyle=stroke;g.stroke();}
  }
  function box(g,x,y,w,h,r,fill,stroke){
    g.beginPath();g.roundRect(x,y,w,h,r);g.fillStyle=fill;g.fill();
    if(stroke){g.strokeStyle=stroke;g.lineWidth=5;g.stroke();}
  }
  const bounds=(id,pts)=>({id,l:Math.min(...pts.map(p=>p[0])),r:Math.max(...pts.map(p=>p[0])),
                              t:Math.min(...pts.map(p=>p[1])),b:Math.max(...pts.map(p=>p[1]))});
  function prop(g,project,track,t,ink,W,H) {
    const [x,y,z,angle,alpha]=pose(track,t);
    if(alpha<=0.01) return;
    const isFg=track.layer==='foreground';
    const parallax=track.parallax ?? (isFg ? 1.22 : 1.0);
    const [rawU,rawV,,q]=project(x,y,z);
    const [gx,gy,,gq]=project(x,y,0);
    const vw=W || g.canvas?.width || 1920, vh=H || g.canvas?.height || 1080;
    const u=isFg ? (vw*0.5 + (rawU - vw*0.5)*parallax) : rawU;
    const v=isFg ? (vh*0.5 + (rawV - vh*0.5)*parallax) : rawV;
    const s=q*(isFg ? (0.88 + 0.16*alpha) : (.76+.24*alpha));
    const plane=track.kind==='plane', ruler=track.kind==='ruler', clip=track.kind==='clip', a=angle*rad;

    // Grounded contact shadow following the prop's exact floor projection (x, y, 0), softened by elevation z.
    const elev=Math.max(0, z);
    const shAlpha=alpha * Math.max(0.08, 0.24 - elev*0.00075);
    const shScale=gq * (1 + elev*0.0012);
    g.save();
    g.translate(gx, gy);
    g.rotate(a);
    g.scale(shScale, shScale);
    g.fillStyle=`rgba(20, 33, 43, ${shAlpha.toFixed(3)})`;
    g.beginPath();
    if (plane) g.ellipse(0, 0, 56, 22, 0, 0, Math.PI*2);
    else if (ruler) g.roundRect(-160, -20, 320, 40, 6);
    else if (clip) g.ellipse(0, 0, 26, 12, 0, 0, Math.PI*2);
    else g.roundRect(10, -10, 265, 20, 8);
    g.fill();
    g.restore();

    g.save();g.globalAlpha*=alpha;g.translate(u,v);g.rotate(a);g.scale(s,s);
    g.shadowColor='#14212B35';g.shadowBlur=6+Math.abs(z)*.06;g.shadowOffsetY=4+Math.abs(z)*.12;
    if(plane) window.CineJourney.plane(g,0,0,.94,0);
    else if(ruler) {
      // Crisp wooden/acrylic studio drafting ruler edge for brief foreground parallax sweep
      box(g,-170,-22,340,44,6,'#F7F3E8','#2A343D');
      g.shadowColor='transparent';
      g.fillStyle=track.color || '#C45027';
      g.fillRect(-168,-20,336,6);
      g.strokeStyle='#2A343D99';g.lineWidth=2;
      for(let tx=-150;tx<=150;tx+=15){
        const tall=tx%45===0;
        g.beginPath();g.moveTo(tx,-14);g.lineTo(tx,tall?4:-3);g.stroke();
      }
    } else if(clip) {
      // Minimalist metallic paperclip prop
      g.strokeStyle=track.color || '#475569';g.lineWidth=5;g.lineCap='round';
      g.beginPath();g.roundRect(-34,-12,68,24,12);g.stroke();
      g.shadowColor='transparent';
      g.lineWidth=3.5;
      g.beginPath();g.roundRect(-22,-6,46,12,6);g.stroke();
    } else {
      path(g,[[0,0],[45,-13],[270,-13],[270,13],[45,13]],'#F2C487','#45291E');
      g.shadowColor='transparent';
      path(g,[[0,0],[17,-5],[17,5]],track.color);
      box(g,45,-13,219,26,2,track.color);
      box(g,45,-10,192,5,2,'#FFFFFF75');box(g,45,6,192,6,2,'#500C1460');
      box(g,237,-13,22,26,2,'#DBAF62');box(g,239,-9,17,5,2,'#FFF2CE');
      box(g,259,-13,26,26,5,'#282F36');
    }
    if(ink){
      const pts=plane?[[-62,-33],[62,-33],[62,33],[-62,33]]:
        ruler?[[-170,-22],[170,-22],[170,22],[-170,22]]:
        clip?[[-34,-12],[34,-12],[34,12],[-34,12]]:
        [[0,0],[45,-13],[285,-13],[285,13],[45,13]];
      const polygon=pts.map(([i,j])=>[u+s*(i*Math.cos(a)-j*Math.sin(a)),v+s*(i*Math.sin(a)+j*Math.cos(a))]);
      ink.push({...bounds(track.id,polygon),polygon,layer:track.layer||'midground'});
    }
    g.restore();
  }

  // Split speech panels. A single transform carries the printed frame, portrait and bubble.
  function panel(g,p,t,W,H,image,ink) {
    if(t<p.start||t>=p.end) return;
    const art=image(p.src);if(!art)return;
    const center=p.slot==='center', right=p.slot==='right', sign=right?1:-1;
    const tall=H>W, w=center?1600:800,h=735;
    const s=Math.min(W*.925/1600,H*.73/h);
    const head=Math.min(1,(t-p.start)/.32),tail=Math.min(1,(p.end-t)/.24);
    const show=C.applyEase(head,'18/92')*C.applyEase(tail,'16/86');
    const cx=W/2+(center?0:sign*414*s)+(1-show)*sign*w*s*.38;
    const cy=H*(tall?.46:.472), a=(p.tilt??(right?1.6:-1.6))*rad;
    if(ink&&show>.45)ink.push({id:p.slot,l:cx-w*s/2,r:cx+w*s/2,t:cy-h*s/2,b:cy+h*s/2,panel:true});
    const color=p.color||'#006D5C', dark='#132F35', cream='#FFFDF4';
    g.save();g.translate(cx,cy);g.rotate(a);g.scale(s,s);g.globalAlpha*=show;
    g.translate(-w/2,-h/2);
    const rim=[[35,0],[w,0],[w-35,h],[0,h]];
    g.save();g.translate(9,13);path(g,rim,dark);g.restore();
    g.save();path(g,rim,p.paper||'#FDE1B7');g.clip();
    // Offset dots, cut-paper sunburst and ruled baseline.
    g.fillStyle=color+'38';
    for(let i=0;i<w;i+=16)for(let j=0;j<h;j+=16){
      g.beginPath();g.arc(i+(j%32?8:0),j,1.3+2*j/h,0,Math.PI*2);g.fill();
    }
    const px=center?400:(right?539:265),py=355;
    g.save();g.translate(px,py);g.rotate(.025*(t-p.start));
    for(let j=0;j<39;j++){
      g.rotate(Math.PI*2/39);
      path(g,[[140+(j%5)*35,0],[1600,-47],[1600,32]],j%3?'#FFFFFF8A':color+'41');
    }
    g.restore();
    const age=t-p.start, hit=Math.exp(-age*4)*Math.sin(age*15);
    const action=p.action||'nod';
    const zoom=.938+.035*age/(p.end-p.start)+(action==='shock'?hit*.09:.035*hit);
    g.save();g.translate(px,786+(action==='bounce'?-Math.abs(Math.sin(age*4))*27:0));
    g.rotate((action==='lean'?.08*Math.sin(age*2):action==='shock'?-.12*hit:action==='nod'?.026*Math.sin(age*5):0));
    g.scale(zoom,zoom);
    const ih=756,iw=ih*art.width/art.height;
    g.shadowColor=dark+'60';g.shadowOffsetX=9;g.shadowOffsetY=7;
    g.drawImage(art,-iw/2,-ih,iw,ih);g.restore();
    g.save();g.translate(center?113:Math.max(44,px-142),h-125);g.rotate(-.043);
    box(g,0,0,295,70,6,dark);g.fillStyle=cream;g.font='900 36px sans-serif';g.textAlign='center';
    g.fillText(p.name||'AI',147,48,246);g.restore();
    const bx=center?670:(right?61:414), by=center?138:85,bw=center?857:325;
    const rows=p.line.split('|'),sz=center?86:46,bh=rows.length*(sz+16)+90;
    g.save();g.translate(bx+bw/2,by+bh/2);const pop=1+hit*.13;
    g.scale(pop,pop);g.rotate(.031);g.translate(-bw/2,-bh/2);
    box(g,0,0,bw,bh,40,cream,dark);
    const tx=right&&!center?bw-86:90;
    path(g,[[tx-32,bh-1],[tx+(right&&!center?69:-66),bh+65],[tx+30,bh-1]],cream,dark,5);
    g.fillStyle=cream;g.fillRect(tx-34,bh-6,67,7);
    g.textBaseline='middle';g.textAlign='center';
    rows.forEach((r,i)=>{
      g.fillStyle=i===rows.length-1?color:dark;g.font='950 '+sz+'px "PingFang SC","Microsoft YaHei",sans-serif';
      g.fillText(r,bw/2,bh/2+(i-(rows.length-1)/2)*(sz+16),bw-54);
    });g.restore();
    if(p.badge){
      g.save();g.translate(center?1175:w/2,center?548:520);g.rotate(-.09);
      box(g,-174,-53,348,106,12,color,dark);
      g.font='900 58px sans-serif';g.textAlign='center';g.fillStyle=cream;g.fillText(p.badge,0,20,295);
      g.restore();
    }
    g.restore();path(g,rim,null,dark,8);g.restore();
  }

  function intersects(a,b){
    if(Math.min(a.r,b.r)-Math.max(a.l,b.l)<=3 || Math.min(a.b,b.b)-Math.max(a.t,b.t)<=3)return false;
    const poly=a.polygon||b.polygon, box=a.polygon?b:a;
    if(!poly)return true;
    // Separating axes of the rotated pencil and an axis-aligned glyph box.
    const rect=[[box.l,box.t],[box.l,box.b],[box.r,box.t],[box.r,box.b]];
    return poly.every(([x,y],i)=>{
      const [u,v]=poly[(i+1)%poly.length];
      const dot=([a,b])=>(v-y)*a-(u-x)*b;
      const A=poly.map(dot), B=rect.map(dot);
      return Math.max(...A)>=Math.min(...B)&&Math.max(...B)>=Math.min(...A);
    });
  }
  function collisions(letters,objects,W,H,caption){
    const hits=new Set(),screen={l:0,r:W,t:0,b:H};
    for(const text of letters){
      if(!intersects(text,screen))continue;
      if(caption&&intersects(text,caption))hits.add('字幕覆盖 '+text.id);
      for(const ob of objects){
        if(ob.id===text.id||ob.order<text.order||ob.panel||!intersects(ob,screen))continue;
        if(intersects(text,ob))hits.add(ob.id+' 覆盖 '+text.id);
      }
    }
    if(caption)for(const ob of objects)if(intersects(ob,caption))hits.add('字幕覆盖 '+ob.id);
    return [...hits];
  }
  return {pose,prop,panel,bounds,collisions};
})();
