// All positions are functions of the absolute clock, including random-access renders.
window.CineSpatialBoard = (() => {
  'use strict';
  const C = window.CineCore, rad = Math.PI/180;
  const paper = {paper:'#F6F5F1', grid:'#E6E4DC', ink:'#181A1F', accent:'#1F8A70', warn:'#D94E3B'};
  const slate = {paper:'#EDF2F7', grid:'#DCE3EC', ink:'#182436', accent:'#3567B4', warn:'#BB4956'};
  const focus = k => [].concat(k.focus_node || []);
  const stand = n => n.kind === 'character_standee';
  function shot(b, k, W, H) {
    const ids = focus(k), list = b.nodes.filter(n=>ids.includes(n.id));
    const bounds = (axis,size,fn,sign) => fn(...list.map(n=>n[axis]+sign*n[size]/2));
    const l=bounds('wx','w',Math.min,-1), r=bounds('wx','w',Math.max,1);
    const u=bounds('wy','h',Math.min,-1), d=bounds('wy','h',Math.max,1);
    const portrait=H>W, tilt=(k.tilt_x_deg ?? 24)*rad, yaw=(k.yaw_deg ?? 0)*rad;
    const x=k.cam_x ?? (list.length?(l+r)/2:0), y=k.cam_y ?? (list.length?(u+d)/2:0);
    let z=k.zoom ?? 1;
    if (list.length) {
      const co=Math.abs(Math.cos(yaw)), si=Math.abs(Math.sin(yaw));
      const w=(r-l)*co+(d-u)*si, h=(d-u)*co+(r-l)*si;
      const fit=Math.min(W*(portrait?.75:.80)/w,H*(portrait?.49:.64)/h);
      z=portrait?Math.min(fit,fit*z):fit*z;
    }
    return {x,y,z,tilt,yaw};
  }
  function camera(b,t,W,H) {
    let a=shot(b,b.track[0],W,H);
    for (const k of b.track.slice(1)) {
      if (t<=k.start) break;
      const dest=shot(b,k,W,H);
      if (t>=k.end) { a=dest; continue; }
      const p=C.applyEase((t-k.start)/(k.end-k.start),k.ease || '80/80');
      for (const key in a) a[key]=C.lerp(a[key],dest[key],p);
      break;
    }
    return a;
  }
  function visibility(b,id,t) {
    if (!b.isolate) return 1;
    const amount=k=>!focus(k).length || focus(k).includes(id) ? 1 : 0;
    let previous=amount(b.track[0]);
    for(const k of b.track.slice(1)) {
      if(t<=k.start)break;
      if(t<k.end)return C.lerp(previous,amount(k),C.applyEase((t-k.start)/(k.end-k.start),k.ease || '80/80'));
      previous=amount(k);
    }
    return previous;
  }
  function moving(b,t) {
    return b.nodes.some(n=>n.motion_ease && t>=n.enter && b.focus_node?.includes(n.id)) || b.track.some(k=>k.start<t && t<k.end) ||
      b.nodes.some(n=>t>=n.enter && t<n.enter+.48);
  }
  function render(c,comp,t,p,image) {
    const b=comp.spatial_board, W=c.canvas.width,H=c.canvas.height;
    const vertical=H>W, poster=b.layout==='spatial_poster';
    const {paper:bg,grid,ink,accent:A,warn:R}={...(b.theme==='slate_lab'?slate:paper),...b.colors};
    const white='#fff', muted='#586763';
    function line(points,color,width=2) {
      c.beginPath();
      for(const pt of points)c.lineTo(...pt);
      c.strokeStyle=color;c.lineWidth=width;c.stroke();
    }
    function shape(x,y,w,h,fill,r=0,stroke=null,lw=2) {
      c.beginPath();c.roundRect(x,y,w,h,r);c.fillStyle=fill;c.fill();
      if(stroke){c.lineWidth=lw;c.strokeStyle=stroke;c.stroke();}
    }
    function text(s,x,y,size,color=ink,align='left',max=W,weight=750) {
      c.textBaseline='middle';c.textAlign=align;c.fillStyle=color;
      c.font=weight+' '+size+'px "Helvetica Neue","PingFang SC","Microsoft YaHei",sans-serif';
      c.fillText(s || '',x,y,max);
    }
    function portrait(n,w,h,accent) {
      const img=image(n.src);
      c.save();c.scale(1,.24);
      const shadow=c.createRadialGradient(0,-88,10,0,-88,w*.55);
      shadow.addColorStop(0,'rgba(30,29,19,.28)');shadow.addColorStop(1,'rgba(30,29,19,0)');
      shape(-w*.6,-w*.8,w*1.2,w*1.3,shadow);
      c.restore();
      c.save();
      c.scale(1,.15);c.beginPath();c.ellipse(0,0,w*.49,w*.21,0,0,Math.PI*2);
      c.fillStyle='rgba(40,36,24,.17)';c.fill();c.restore();
      shape(-w*.43,-56,w*.86,62,'#babcb8',22,ink,2);
      shape(-w*.43,-64,w*.86,56,white,20,ink,2);
      if(img) {
        const height=h-45+Math.sin(t*2+n.wx)*3;
        const width=height*img.width/img.height;
        c.save();c.transform(1,0,-.027,1,0,0);
        c.shadowColor='rgba(30,23,15,.18)';c.shadowBlur=13;c.shadowOffsetX=8;c.shadowOffsetY=7;
        c.drawImage(img,-width/2,-height-50,width,height);
        c.restore();
      }
      shape(-w*.36,-51,13,29,accent,6);
      text(n.title,0,-34,27,ink,'center',w*.62,850);
    }
    shape(0,0,W,H,bg);
    if(poster) {
      for(let i=0;i<H;i+=54){line([[i,0],[i,H]],grid);line([[0,i],[W,i]],grid);}
      const lines = String(b.title).split('\n');
      if (lines.length === 2) {
        text(lines[0],W/2,125,62,A,'center',925,900);
        text(lines[1],W/2,285,116,ink,'center',925,900);
      } else {
        text('MOTION    /    01',W/2,138,37,A,'center');
        text(b.title,W/2,298,116,ink,'center',925,900);
      }
      text(b.subtitle,W/2,441,50,A,'center',920);
      b.cast.slice(0,2).forEach((n,i)=>{
        c.save();c.translate(295+490*i,1300);portrait({...n,wx:i},480,760,i?A:R);c.restore();
      });
      return;
    }
    const cam=camera(b,t,W,H);
    const co=Math.cos(cam.yaw),si=Math.sin(cam.yaw),cs=Math.cos(cam.tilt),sn=Math.sin(cam.tilt);
    const focal=Math.max(W,H)*1.85, center=H*(vertical?.485:.525);
    function proj(x,y) {
      const dx=(x-cam.x)*cam.z,dy=(y-cam.y)*cam.z;
      const depth=dy*co+dx*si;
      const q=1/Math.max(.25,1-depth*sn/focal);
      return [W/2+(dx*co-dy*si)*q,center+depth*cs*q,cam.z*q];
    }
    // Project the lattice from world coordinates. Spacing doubles at distant zooms.
    const step=64*2**Math.round(Math.log2(64/(64*cam.z)));
    const ox=Math.floor(cam.x/step)*step,oy=Math.floor(cam.y/step)*step,range=step*36;
    for(let i=-36;i<=36;i++) {
      const x=ox+i*step,y=oy+i*step;
      line([proj(x,oy-range),proj(x,oy+range)],grid,1.4);
      line([proj(ox-range,y),proj(ox+range,y)],grid,1.4);
    }
    const byId=new Map(b.nodes.map(n=>[n.id,n]));
    c.save();
    if(vertical){c.beginPath();c.rect(W*.08,H*.155,W*.84,H*.625);c.clip();}
    for(const e of b.edges) {
      const a=byId.get(e.from),d=byId.get(e.to);
      if(t<Math.max(a.enter,d.enter,e.enter))continue;
      const [x,y]=proj(a.wx,a.wy),[X,Y]=proj(d.wx,d.wy);
      c.save();c.globalAlpha=Math.min(visibility(b,a.id,t),visibility(b,d.id,t));c.setLineDash([14,10]);c.lineDashOffset=-t*45;line([[x,y],[X,Y]],A,3);
      c.setLineDash([]);c.translate((x+X)/2,(y+Y)/2);c.rotate(Math.atan2(Y-y,X-x));
      line([[-9,-12],[4,0],[-9,12]],A,5);c.restore();
    }
    function panel(n,w,h,color) {
      shape(0,8,w,h,'#d5d7d3',22,ink);
      shape(0,0,w,h,white,22,ink,3);
      shape(25,25,105,35,color,17);
      text(n.tag || 'NOTE',77,43,19,white,'center',90);
      text(n.title,27,101,39,ink,'left',w-54,850);
      if(n.exposure) {
        const x=80+(w-170)*(.5-.5*Math.cos(Math.PI*t));
        for(let i=0;i<8;i++) {
          c.save();c.globalAlpha*=.04*(8-i);
          shape(x-16-i*8*Math.sin(Math.PI*t),h-78,40,40,color,10);
          c.restore();
        }
      }
      if(n.motion_ease) {
        const u=C.applyEase(1-Math.abs(t%2-1),n.motion_ease);
        line([[32,h-40],[w-32,h-40]],grid,7);
        shape(20+u*(w-64),h-52,24,24,color,12);
      }
      if(n.kind==='timeline_node'){
        for(let i=0;i<5;i++)shape(w-123+i*18,48-i*5,11,12+i*5,i===4?color:grid,4);
      }
      if(n.kind==='bar_3d') {
        const vals=n.values || [1,2,3], gap=(w-80)/vals.length;
        vals.forEach((v,i)=>{
          const x=40+gap*(i+.2),bw=gap*.56,y=h-64,dy=(h-245)*v/Math.max(1,...vals);
          shape(x,y-dy,bw,dy,i===vals.length-1?color:'#85b7ac');
          c.save();c.translate(x+bw,y-dy);c.transform(1,-.6,0,1,0,0);
          shape(0,0,20,dy,ink);c.restore();
          c.save();c.translate(x,y-dy);c.transform(1,0,-1.67,1,0,0);
          shape(0,-12,bw,12,'#bde6dc');c.restore();
          text(v+'×',x+bw/2,y-dy-38,30,ink,'center',gap);
          text(n.labels?.[i],x+bw/2,y+31,22,muted,'center',gap);
        });
      } else if(n.kind==='curve_plot') {
        const spec=n.ease || '80/80',u=((t-n.enter)%3)/3,span=w-94;
        const f=x=>C.applyEase(x,spec),v=x=>C.sampleCurveVelocity(spec,x);
        const peak=Math.max(...Array.from({length:121},(_,j)=>v(j/120)));
        const plot=(fn,base,col,label)=>{
          line([[52,base],[w-42,base]],grid,3);
          const point=x=>[52+span*x,base-fn(x)*(h-230)/2];
          line(Array.from({length:121},(_,j)=>point(j/120)),col,5);
          const [x,y]=point(u);shape(x-10,y-10,20,20,col,10);
          text(label,52,base+21,20,col);
        };
        plot(f,h/2+40,A,n.label_a || '位移   s(t)');plot(x=>v(x)/peak,h-45,R,n.label_b || '速度   v(t)');
        shape(52+span*f(u)-12,143,24,24,ink,6);
      } else {
        (n.items||[]).forEach((s,j)=>{
          const y=157+42*j;
          shape(29,y-6,12,12,color,6);
          text(s,57,y,25,muted,'left',w-84,550);
        });
      }
    }
    const boxes=[];
    for(const n of [...b.nodes].sort((a,d)=>a.wy-d.wy)) {
      const opacity=visibility(b,n.id,t);
      if(t<n.enter || opacity<=0)continue;
      const {w,h,wx,wy}=n,actor=stand(n),color=n.color || A;
      const [x,y,z]=proj(wx,wy),e=C.applyEase((t-n.enter)/.48,'0/100');
      if(Math.abs(x-W/2)>W/2+z*w || Math.abs(y-center)>H+z*h)continue;
      c.save();
      c.translate(x,y+(1-e)*z*55);c.globalAlpha=e*opacity;
      c.scale(z*(.86+.14*e),z*(.86+.14*e));
      // Bind the complete card to the projected tangent plane, with one entrance.
      if(!actor)c.transform(co,si*cs,-si,co*cs,0,0);
      c.translate(-w/2,-h/2);
      const matrix=c.getTransform();
      const pts=[[0,0],[w,0],[w,h],[0,h]].map(([x,y])=>matrix.transformPoint({x,y}));
      boxes.push({id:n.id,points:pts.map(q=>[q.x,q.y])});
      if(actor) {
        c.translate(w/2,h/2);c.scale(1,e);c.translate(0,h/2);portrait(n,w,h,color);
      } else {
        shape(-6,16,w+12,h,'rgba(44,43,33,.055)',28);
        shape(0,11,w,h,'rgba(44,43,33,.10)',23);
        panel(n,w,h,color);
      }
      c.restore();
    }
    c.restore();
    window.__spatialBounds=boxes;
    const left=vertical?W*.09:88,top=vertical?H*.18:76;
    shape(left-13,top-33,Math.min(W-left*2,72+46*(b.headline || '').length),66,bg,12);
    shape(left,top-21,12,42,A,5);
    text(b.headline,left+31,top,vertical?44:43,ink,'left',W-left*2-175,860);
    text(b.number,W-left,top,27,A,'right',140);
    const bottom=vertical?H*.747:H-75;
    const width=Math.min(W*.80,1120);
    let capText = b.caption || '';
    if (b.sync_subtitles) {
      const subs = window.__CINELOOM_CONFIG?.subtitles || [];
      const active = subs.find(s => t >= s.start - 0.05 && t <= s.end + 0.08);
      if (active) capText = active.plain || active.text || String(active.html || '').replace(/<[^>]+>/g, '') || capText;
    }
    shape((W-width)/2,bottom-42,width,84,ink,18);
    text(capText,W/2,bottom,vertical?34:38,white,'center',width-55,650);
    shape((W-width)/2+16,bottom+34,(width-32)*p,5,A,2);
  }
  return {render,camera,moving};
})();
