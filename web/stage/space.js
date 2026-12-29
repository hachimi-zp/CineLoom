// All transforms are absolute functions of the master clock, including cut boundaries.
window.CineSpace = (() => {
  'use strict';
  const {Vector3:V, PerspectiveCamera, GLTFLoader, Box3, Color, DirectionalLight} = Space3D;
  const ink='#103c40', mint='#00a78b', amber='#ffae46', paper='#fffdf7';
  const clamp=x=>Math.min(1,Math.max(0,x)), rad=Math.PI/180;
  const smooth=x=>clamp(x)**2*(3-2*clamp(x));
  const spring=x=>1-Math.exp(-7*Math.max(0,x))*Math.cos(10*Math.max(0,x));
  function pose(keys,t) {
    const j=keys.findIndex(k=>k.t>t);
    if(j<=0)return j===0?keys[0]:keys.at(-1);
    const a=keys[j-1],b=keys[j],p=(t-a.t)/(b.t-a.t);
    const u=b.ease ? CineCore.applyEase(p,b.ease) : smooth(p), v=1-u;
    const result={};
    for(const k of ['x','z','yaw','tilt','zoom'])result[k]=a[k]*v+b[k]*u;
    if(b.via)for(const [i,k] of ['x','z'].entries())
      result[k]=v**3*a[k]+3*v*v*u*b.via[i]+3*v*u*u*b.via[i+2]+u**3*b[k];
    return result;
  }
  function path(c,points,fill,stroke,lw=2) {
    c.beginPath();for(const [x,y] of points)c.lineTo(x,y);
    if(fill){c.closePath();c.fillStyle=fill;c.fill();}
    if(stroke){c.strokeStyle=stroke;c.lineWidth=lw;c.stroke();}
  }
  function box(c,x,y,w,h,color,r=8,border){
    c.beginPath();c.roundRect(x,y,w,h,r);c.fillStyle=color;c.fill();
    if(border){c.lineWidth=2;c.strokeStyle=border;c.stroke();}
  }
  function text(c,s,x,y,size,width,color=ink,weight=800){
    c.save();c.translate(x,y);
    c.fillStyle=color;c.textBaseline='middle';c.textAlign='center';
    c.font=weight+' '+size+'px "Helvetica Neue","PingFang SC","Microsoft YaHei",sans-serif';
    c.scale(Math.min(1,width/Math.max(1,c.measureText(s).width)),1);c.fillText(s,0,0);c.restore();
  }
  function shadow(c,x,y,w,h){
    c.save();c.translate(x,y);c.scale(w,h);
    const g=c.createRadialGradient(0,0,0,0,0,1);
    g.addColorStop(0,'#07303268');g.addColorStop(1,'#07303200');
    c.fillStyle=g;c.fillRect(-1,-1,2,2);c.restore();
  }
  function reveal(c,s,x,y,size,width,t){
    const a=s.match(/[A-Za-z]+|./gu)||[];
    const units=ch=>ch.length>1?ch.length*.69:1;
    const total=a.reduce((v,ch)=>v+units(ch),0);
    const step=Math.min(size*1.05,width/total);
    let left=x-step*total/2;
    a.forEach((ch,i)=>{
      const u=clamp((t-.045*i)/.45);
      c.save();c.globalAlpha=u;
      text(c,ch,left+step*units(ch)/2+(i%2?32:-32)*(1-u),y+33*(1-spring(u)),size,step*units(ch));
      left+=step*units(ch);
      c.restore();
    });
  }
  // Use the standard glTF scene graph and a small CPU painter so snapshots work with --disable-gpu.
  async function load(uri) {
    const bytes=Uint8Array.from(atob(uri.split(',')[1]),ch=>ch.charCodeAt(0));
    const loader=new GLTFLoader();
    loader.manager=new Space3D.LoadingManager();
    loader.manager.setURLModifier(url=>{
      if(!url.startsWith('blob:')&&!url.startsWith('data:'))throw Error('Embedded GLB resources only');
      return url;
    });
    const {scene}=await loader.parseAsync(bytes.buffer,'');
    const bounds=new Box3().setFromObject(scene), extent=bounds.getSize(new V()), center=bounds.getCenter(new V());
    const scale=527/Math.max(extent.x,extent.y,extent.z);
    const meshes=[];
    scene.traverse(o=>{
      if(!o.isMesh)return;
      const geo=o.geometry,pos=geo.attributes.position;
      const points=Array.from({length:pos.count},(_,i)=>new V().fromBufferAttribute(pos,i).applyMatrix4(o.matrixWorld).sub(center));
      let part=o;while(part.parent && part.parent!==scene)part=part.parent;
      const layer=part.userData.explode??(scene.children.indexOf(part)-(scene.children.length-1)/2);
      meshes.push({points,layer,indices:geo.index?.array||points.map((_,i)=>i),mat:o.material});
    });
    return {meshes,scale};
  }
  // Interpolate post-projection depth at pixel centres. Sorting by triangle
  // centroid alone makes the PCB cut through its chips at oblique angles.
  function raster(c,faces){
    let x0=c.canvas.width,y0=c.canvas.height,x1=0,y1=0;
    for(const f of faces)for(const [x,y] of f.tri){
      x0=Math.min(x0,x);y0=Math.min(y0,y);x1=Math.max(x1,x);y1=Math.max(y1,y);
    }
    x0=Math.max(0,Math.floor(x0));y0=Math.max(0,Math.floor(y0));
    const ss=2,w=(Math.min(Math.ceil(x1),c.canvas.width)-x0)*ss;
    const h=(Math.min(Math.ceil(y1),c.canvas.height)-y0)*ss;
    if(w<=0||h<=0)return;
    const canvas=document.createElement('canvas');canvas.width=w;canvas.height=h;
    const buf=canvas.getContext('2d'),data=buf.createImageData(w,h);
    const pix=new Uint32Array(data.data.buffer),z=new Float64Array(w*h).fill(1);
    for(const f of faces){
      const [[ax,ay,az],[bx,by,bz],[cx,cy,cz]]=f.tri.map(([x,y,d])=>[(x-x0)*ss-.5,(y-y0)*ss-.5,d]);
      const dx=bx-ax,dy=by-ay,ex=cx-ax,ey=cy-ay,det=dx*ey-dy*ex;
      if(Math.abs(det)<1e-8)continue;
      const left=Math.max(0,Math.ceil(Math.min(ax,bx,cx))),right=Math.min(w-1,Math.floor(Math.max(ax,bx,cx)));
      const top=Math.max(0,Math.ceil(Math.min(ay,by,cy))),bottom=Math.min(h-1,Math.floor(Math.max(ay,by,cy)));
      const rgb=f.color,rgba=0xff000000 | ((rgb&255)<<16) | (rgb&0xff00) | (rgb>>16);
      for(let y=top;y<=bottom;y++)for(let x=left;x<=right;x++){
        const u=((x-ax)*ey-(y-ay)*ex)/det,v=(dx*(y-ay)-dy*(x-ax))/det;
        if(u<-.00001||v<-.00001||u+v>1.00001)continue;
        const d=az+(bz-az)*u+(cz-az)*v,j=y*w+x;
        if(d<z[j]){z[j]=d;pix[j]=rgba;}
      }
    }
    buf.putImageData(data,0,0);c.drawImage(canvas,x0,y0,w/ss,h/ss);
  }
  function solid(c,P,eye,n,model,t){
    if(!model)return;
    const k=(smooth((t-n.open)/1.05)-smooth((t-n.close)/.84))*(n.spread??1);
    const angle=(t-n.at)*(n.spin??.23)-.75, axis=new V(0,1,0);
    const sun=new DirectionalLight('#fff9ef',1);sun.position.set(-.5,1,.46).normalize();
    const faces=[];
    for(const {points,indices,layer,mat} of model.meshes){
      const pts=points.map(p=>p.clone().multiplyScalar(model.scale).applyAxisAngle(axis,angle)
        .add(new V(n.x,98+layer*k*142,n.z)));
      const screen=pts.map(p=>P(p.x,p.z,p.y));
      for(let i=0;i<indices.length;i+=3){
        const a=indices[i],b=indices[i+1],d=indices[i+2];
        const normal=pts[b].clone().sub(pts[a]).cross(pts[d].clone().sub(pts[a])).normalize();
        const view=eye.clone().sub(pts[a]).normalize();
        if(normal.dot(view)<=0)continue;
        const diffuse=.43+.76*Math.max(0,normal.dot(sun.position));
        const spec=Math.pow(Math.max(0,normal.dot(view.add(sun.position).normalize())),12+45*(1-mat.roughness));
        const color=new Color().copy(mat.color).multiplyScalar(diffuse).addScalar(spec*(.04+.24*mat.metalness));
        const tri=[screen[a],screen[b],screen[d]];
        faces.push({tri,color:color.getHex()});
      }
    }
    raster(c,faces);
  }
  function cards(c,n,t){
    n.items.forEach((label,i)=>{
      const u=spring((t-i*.15)/.82),flip=smooth((t-.18*i)/.51);
      if(u<=0)return;
      c.save();c.translate((i-1)*218*u,10+(1-u)*130);c.rotate((i-1)*(.14-.10*u));
      c.scale(Math.max(.015,Math.abs(Math.cos(Math.PI*flip))),1);
      box(c,-95,-136,204,298,'#10282928',20);
      box(c,-102,-145,204,298,paper,20,ink);
      c.save();c.beginPath();c.roundRect(-88,-131,176,194,12);c.clip();
      box(c,-88,-131,176,194,['#ffd687','#9de5d5','#99cfd8'][i]);
      c.fillStyle=paper;c.beginPath();c.arc(26,-78,35,0,Math.PI*2);c.fill();
      path(c,[[-95,65],[-95,-12],[-44,-61],[21,9],[88,-32],[88,70]],mint);
      path(c,[[-95,65],[-95,44],[-17,-5],[14,18],[58,-23],[92,36],[92,70]],ink);
      if(i)for(let j=-8;j<=8;j++){
        const q=j*(i===2?23:13);
        path(c,[[q,-132],[q,65]],null,'#ffffff85',i===2?3:1);
        path(c,[[-90,q-32],[90,q-32]],null,'#ffffff85',i===2?3:1);
      }
      c.restore();text(c,label,0,107,36,175);c.restore();
    });
  }
  function tree(c,n,t){

    box(c,-118,-163,236,87,ink,14);
    text(c,n.root||n.label,0,-119,37,203,paper);
    n.items.forEach((s,i)=>{
      const x=(i-1.5)*162, a=clamp((t-i*.115)/.62);
      c.save();c.setLineDash([500*a,510]);
      c.beginPath();c.moveTo(0,-76);c.bezierCurveTo(0,33,x,-51,x,63);
      c.lineWidth=5;c.strokeStyle=mint;c.stroke();c.restore();
      if(a>=.85){
        let q=((t-i*.12)%1+1)%1;
        c.fillStyle=amber;c.beginPath();c.arc(x*smooth(q),-76+139*q,8,0,Math.PI*2);c.fill();
      }
      const r=spring((t-.4-i*.115)/.72);
      if(r>0){
        c.save();c.translate(x,107);c.scale(r,r);
        box(c,-74,-47,148,94,i===0?mint:paper,14,ink);text(c,s,0,0,33,136,i?ink:paper);c.restore();
      }
    });
  }
  function bars(c,n,P,t){
    const project=(x,z,h)=>P(n.x+x,n.z+z,h);
    n.values.forEach((value,i)=>{
      const x=(i-1)*210, h=255*value/Math.max(...n.values)*smooth((t-i*.19)/.9);
      const a=[[-67,-48],[67,-48],[67,48],[-67,48]];
      const row=y=>a.map(([dx,z])=>project(x+dx,z+57,y));
      const base=row(0),top=row(h);
      const col=[['#24565a',ink],['#56d6bc','#008b78'],['#ffd081','#e99025']][i];
      for(let j of [0,1,3,2]){
        const k=(j+1)%4;
        path(c,[base[j],base[k],top[k],top[j]],j===2?col[1]:ink);
      }
      path(c,top,col[0],ink,1.4);
      const [tx,ty]=project(x,57,h),[bx,by]=project(x,190,0);
      const size=Math.abs(top[0][0]-top[1][0]);
      text(c,String(value),tx,ty,size*.32,size*.8,i?ink:paper);
      text(c,n.items[i],bx,by,size*.26,size*1.35);
    });
  }
  // Floor anchors are projected in world space. Artwork stays legible as the camera pitches.
  function stands(c,n,P,dt,images){
    const count=n.images.length;
    n.images.forEach((src,i)=>{
      const img=images.get(src), xx=n.x+(i-(count-1)/2)*(count===3?247:365);
      const [x,y]=P(xx,n.z+94), [r,s]=P(xx+1,n.z+94);
      const k=Math.hypot(r-x,s-y)*(count===3?.69:1);
      const accent=['#bd501d','#6950b6','#247983'][i];
      const u=clamp((dt-i*.32)/.65);
      if(!img?.naturalWidth||!u)return;
      c.save();c.translate(x,y);c.rotate(Math.atan2(s-y,r-x));c.scale(k,k);
      c.globalAlpha=clamp(u*4);
      c.setLineDash([7,6]);
      box(c,-167,-70,334,195,paper,17,accent);c.setLineDash([]);
      shadow(c,0,46,166,52);
      box(c,-147,-6,294,57,'#c3c6ba',13,ink);
      box(c,-147,-14,294,55,paper,13,ink);
      c.save();c.scale(.9+.1*spring(u),spring(u));
      const bg=c.createLinearGradient(-130,-305,124,-8);
      bg.addColorStop(0,['#ffcea2','#bdb0ff','#a4e4f2'][i]);bg.addColorStop(1,paper);
      box(c,-137,-316,274,318,bg,14);
      c.clip();
      for(let j=0;j<16;j++){
        const a=j*Math.PI/8;
        path(c,[[0,-130],[440*Math.cos(a),-130+440*Math.sin(a)],
          [440*Math.cos(a+.16),-130+440*Math.sin(a+.16)]],'#ffffff59');
      }
      c.drawImage(img,-176,-355,352,528);
      c.restore();
      c.save();c.scale(.9+.1*spring(u),spring(u));
      c.beginPath();c.roundRect(-137,-316,274,318,14);c.strokeStyle=ink;c.lineWidth=6;c.stroke();
      c.restore();
      box(c,-89,12,34,17,accent,6);
      text(c,'0'+(i+1),-72,21,13,30,paper);
      text(c,n.items[i].toUpperCase(),24,21,19,136);
      text(c,n.items[i],0,85,38,267,accent);
      c.restore();
    });
  }
  function render(c,cfg,stage,t,p,model,portraits){
    const w=c.canvas.width,h=c.canvas.height,wide=w>h,unit=Math.min(w,h);
    const cam=pose(cfg.keys,t),dist=1460/cam.zoom;
    const yaw=rad*cam.yaw,tilt=rad*cam.tilt;
    const camera=new PerspectiveCamera(2*Math.atan(h/(2*1460))/rad,w/h,1,30000);
    camera.position.set(cam.x+dist*Math.sin(yaw)*Math.sin(tilt),dist*Math.cos(tilt),cam.z+dist*Math.cos(yaw)*Math.sin(tilt));
    camera.up.set(-Math.sin(yaw),0,-Math.cos(yaw));
    camera.lookAt(cam.x,0,cam.z);camera.updateMatrixWorld();
    const P=(x,z,y=0)=>{
      const q=new V(x,y,z).project(camera);
      return [(q.x+1)*w/2,(1-q.y)*h/2+(wide?34:0),q.z];
    };
    c.save();c.lineJoin='round';c.lineCap='round';
    c.fillStyle='#f1f2eb';c.fillRect(0,0,w,h);
    const grid=80;
    const x0=Math.floor(cam.x/grid)*grid,z0=Math.floor(cam.z/grid)*grid;
    for(let i=-30;i<=30;i++)for(const horiz of [true,false]){
      const proj=j=>horiz?P(x0+j*grid,z0+i*grid):P(x0+i*grid,z0+j*grid);
      let last;
      for(let j=-30;j<=30;j++){
        const a=proj(j);
        if(a[2]<1&&last?.[2]<1)path(c,[last,a],null,'#baccc47d',1);
        last=a;
      }
    }
    const byId=new Map(cfg.nodes.map(n=>[n.id,n]));
    for(const [a,b,at] of cfg.links){
      const A=byId.get(a),B=byId.get(b),u=clamp((t-at)/1.3);
      let prev;
      for(let i=0;i<=60;i++){
        const f=i/60;
        const v=P(A.x+(B.x-A.x)*f,A.z+(B.z-A.z)*f);
        if(i && v[2]<1 && prev[2]<1)path(c,[prev,v],null,f<=u?mint:'#98afa9',f<=u?7:2);
        prev=v;
      }
    }
    const nodes=cfg.nodes.map(n=>({n,q:P(n.x,n.z)})).sort((a,b)=>b.q[2]-a.q[2]);
    for(const {n,q:[x,y,d]} of nodes){
      if(d>=1||x<-850||x>w+850||y<-820||y>h+820)continue;
      const size=1460*((1-d)*29999/60000+1/30000);
      const dt=t-n.at;
      const corners=[[-402,-295],[402,-295],[402,295],[-402,295]];
      const points=offset=>corners.map(([a,b])=>P(n.x+a,n.z+b,offset));
      c.save();
      const depth=clamp((Math.hypot(n.x-cam.x,n.z-cam.z)-330)/700)*smooth((cam.zoom-.45)/.47);
      const main=c;
      if(depth>.05){
        const layer=document.createElement('canvas');
        layer.width=w;layer.height=h;c=layer.getContext('2d');
        c.lineCap='round';c.lineJoin='round';
      }
      path(c,points(-15),'#9cafaa',ink,2);
      path(c,points(0),paper,ink,3*size);
      if(n.kind!=='model' && n.kind!=='portraits'){
        const [lx,ly]=P(n.x,n.z-225);
        c.save();c.translate(lx,ly);c.scale(size,size);
        box(c,-166,-30,332,60,ink,30);
        text(c,n.label,0,0,32,296,paper);c.restore();
      }
      if(n.kind==='portraits'){
        stands(c,n,P,dt,portraits);
      }else if(dt>=0){
        shadow(c,x,y+size*112,size*327,size*93);
        if(n.kind==='model')solid(c,P,camera.position,n,model,t);
        else if(n.kind==='bars')bars(c,n,P,dt);
        else{
          c.save();c.translate(x,y+size*12);c.scale(size,size);c.rotate(.18*yaw);

          if(n.kind==='cards')cards(c,n,dt);else tree(c,n,dt);
          c.restore();
        }
      }else text(c,n.label,x,y,size*63,size*590);
      if(c!==main){
        main.globalAlpha=1-.74*depth;
        main.filter='blur('+(depth*5).toFixed(2)+'px)';
        main.drawImage(c.canvas,0,0);c=main;
      }
      c.restore();
    }
    // Screen-space typography stays readable through perspective changes.
    const top=wide?107:454,bottom=wide?974:1402;
    const veil=c.createLinearGradient(0,0,0,h);
    for(const [v,a] of [[0,1],[wide?.13:.25,.97],[wide?.23:.33,0],[wide?.76:.66,0],[wide?.88:.725,.97],[1,1]])
      veil.addColorStop(v,'rgba(241,242,235,'+a+')');
    c.fillStyle=veil;c.fillRect(0,0,w,h);
    box(c,w/2-48,top-(wide?76:121),96,10,mint,5);
    reveal(c,stage.title,w/2,top,wide?68:81,870,p+.12);
    const bw=Math.min(wide?1350:880,stage.line.length*(wide?48:45)+84);
    box(c,(w-bw)/2,bottom-49,bw,98,ink,23);
    text(c,stage.line,w/2,bottom,wide?46:45,bw-58,paper);
    c.restore();
  }
  function moving(space,t,fps) {
    const a=pose(space.keys,t-.5/fps), b=pose(space.keys,t+.5/fps);
    const pixels=Math.hypot(a.x-b.x,a.z-b.z)*a.zoom + 900*Math.abs(b.zoom-a.zoom)
        + 8*(Math.abs(b.yaw-a.yaw)+Math.abs(b.tilt-a.tilt));
    return pixels>1 || space.nodes.some(n => (t>=n.at && t<n.at+1.2) ||
      (n.kind==='model' && t>=n.open && t<n.close+.9));
  }
  return {pose,render,load,moving};
})();
