// Runs only in the private bake tab. Compile absolute clocks to GPU instances,
// never rasterize a movie frame here. The normal stage and its hash are untouched.
async function bakeAtlas(schedule, limit, density) {
  'use strict';
  const A=window.CineSpatialAtlas, C=window.CineCore, D=window.CineDirection;
  const {width:W,height:H,scenes,post_fx}=window.__CINELOOM_CONFIG;
  const pages=[], cache=new Map(), palettes=[], ends=[];
  const screen=-1e6, measure=document.createElement('canvas').getContext('2d');
  const image=src=>window.__gpuImages.get(src);
  const shelves=[], bottoms=[];
  function canvas(w,h) {
    const c=document.createElement('canvas');
    c.width=w; c.height=h;
    return c;
  }
  // A two-pixel transparent gutter isolates bilinear footprints at page edges.
  function sprite(key,w,h,draw,scale=2) {
    if(cache.has(key)) return cache.get(key);
    if(!(w>0 && h>0)) throw Error('无效纹理 '+key);
    scale=Math.min(scale,(limit-4)/w,(limit-4)/h);
    const cw=Math.ceil(w*scale), ch=Math.ceil(h*scale);
    let row;
    for(const candidate of shelves) {
      if(candidate.x+cw+2<=limit && candidate.h>=ch && (!row || candidate.h<row.h)) row=candidate;
    }
    if(!row || row.h>ch*1.7) {
      let i=bottoms.findIndex(y=>y+ch+2<=limit);
      if(i<0 && !row) {
        if((pages.length+1)*limit*limit>128*1024*1024) throw Error('图集超过显存预算');
        i=pages.length;
        pages.push(canvas(limit,limit));
        bottoms.push(2);
      }
      if(i>=0) {
        row={i,x:2,y:bottoms[i],h:ch};
        shelves.push(row);
        bottoms[i]+=ch+4;
      }
    }
    const {x:cursor,y:shelf,i}=row;
    const page=pages[i].getContext('2d',{willReadFrequently:true});
    page.save();
    page.beginPath(); page.rect(cursor,shelf,cw,ch); page.clip();
    page.translate(cursor,shelf); page.scale(cw/w,ch/h);
    draw(page);
    page.restore();
    const value=[cursor,shelf,cw,ch,i];
    cache.set(key,value);
    row.x+=cw+4;
    return value;
  }
  const colors=new Map();
  function rgb(col) {
    if(!colors.has(col)) {
      if(col==='white') return [1,1,1];
      if(!/^#[0-9a-f]{6}$/i.test(col)) throw Error('未适配颜色 '+col);
      colors.set(col,[1,3,5].map(i=>parseInt(col.slice(i,i+2),16)/255));
    }
    return colors.get(col);
  }
  // Float32 instance layout shared with atlas_gpu.py. Plane basis, depth/alpha,
  // texture rectangle or solid color, page/shape parameters, rounded clip.
  let data=new Float32Array(1<<18), pos=0, clip=[0,0,0,0];
  function quad(x,y,dx,dy,ex,ey,z,alpha,r,p=0,q=0,b=0) {
    if(alpha<=0) return;
    if(pos+20>data.length) {
      if(data.length>=1<<25) throw Error('图谱指令超过内存预算');
      const next=new Float32Array(data.length*2); next.set(data); data=next;
    }
    data.set([x,y,dx,dy,ex,ey,z,alpha,r[0],r[1],r[2],r[3],r[4],p,q,b,
              clip[0],clip[1],clip[2],clip[3]],pos);
    pos+=20;
  }
  function plane(tex,x,y,w,h,z,alpha,angle=0) {
    const c=Math.cos(angle),s=Math.sin(angle);
    quad(x-w*c/2+h*s/2,y-w*s/2-h*c/2,w*c,w*s,-h*s,h*c,z,alpha,tex);
  }

  // The verified folio templates use this small Canvas subset. Record glyph runs
  // once and keep all time-varying hands, counters and diagram geometry live.
  // Any new unsupported primitive throws during compilation, before encoding.
  function folio(n,t,x,y,z,scale,alpha) {
    let ox=x, oy=y, a=scale, b=0, path, first=true;
    const stack=[];
    const draw=(u,v,w,h,r,angle=0,p=0,q=0,extra=0)=>{
      const c=Math.cos(angle),s=Math.sin(angle), i=a*c-b*s,j=b*c+a*s;
      quad(ox+a*u-b*v-i*w/2+j*h/2,oy+b*u+a*v-j*w/2-i*h/2,
           i*w,j*w,-j*h,i*h,z,ctx.globalAlpha*alpha,r,p,q,extra);
    };
    const ctx={
      globalAlpha:1,
      save(){ stack.push([ox,oy,a,b,this.globalAlpha]); },
      restore(){ [ox,oy,a,b,this.globalAlpha]=stack.pop(); },
      translate(u,v){ ox+=a*u-b*v; oy+=b*u+a*v; },
      rotate(theta){ const c=Math.cos(theta),s=Math.sin(theta); [a,b]=[a*c-b*s,b*c+a*s]; },
      scale(s,v){ if(s!==v) throw Error('非等比缩放'); a*=s; b*=s; },
      beginPath(){path=[];},
      roundRect(...args){ path=args; },
      arc(u,v,r,start,end){ path=[u,v,r,r,0,start,end]; },
      ellipse(...args){ path=args; },
      moveTo(u,v){ path=[u,v]; },
      lineTo(u,v){ path.push(u,v); },
      fill(){
        const [u,v,w,h,r]=path;
        if(first) { first=false; return; } // baked into the clipped paper below
        if(path.length===7) {
          if(w>0) draw(u,v,2*w,2*h,[...rgb(this.fillStyle),0,-1],0,w*Math.hypot(a,b));
        } else draw(u+w/2,v+h/2,w,h,[...rgb(this.fillStyle),0,-1],0,r*Math.hypot(a,b));
      },
      stroke(){
        const [u,v,i,j,rot,start,end]=path;
        if(path.length===4) {
          const len=Math.hypot(i-u,j-v);
          if(len>0) draw((u+i)/2,(v+j)/2,len,this.lineWidth,[...rgb(this.strokeStyle),0,-1],Math.atan2(j-v,i-u));
        } else if(end>start) {
          const l=this.lineWidth;
          draw(u,v,2*i+l,2*j+l,[...rgb(this.strokeStyle),0,-2],rot,l*Math.hypot(a,b),start,end-start);
        }
      },
      fillText(text,u,v,max) {
        const font=this.font, color=this.fillStyle, align=this.textAlign;
        const height=Math.ceil(parseFloat(font.split(' ')[1])*1.55);
        const run=(str,mid,width)=>{
          const key=[font,color,str,width].join('|');
          const boxWidth=Math.ceil(width)+12;
          const r=sprite(key,boxWidth,height,c=>{
            c.font=font; c.textBaseline='middle'; c.textAlign='center'; c.fillStyle=color;
            c.fillText(str,boxWidth/2,height/2,width+.001);
          },2);
          draw(mid,v,boxWidth,height,r);
        };
        measure.font=font;
        const natural=measure.measureText(text).width, width=Math.min(max,natural);
        const mid=u+(align==='left'?width/2:align==='right'?-width/2:0);
        if(/^(\$|前 )\d/.test(text)) {
          let offset=mid-width/2;
          for(const ch of text) {
            const advance=measure.measureText(ch).width*width/natural;
            if(ch!==' ') run(ch,offset+advance/2,advance);
            offset+=advance;
          }
        } else run(text,mid,width);
      }
    };
    clip=[x+n.w*scale/2,y+n.h*scale/2,n.w*scale/2,n.h*scale/2];
    window.CineReloj(ctx,A.stepState(n,t),n.w,n.h,t);
    clip=[0,0,0,0];
  }

  function card(n,t,palette,key) {
    const u=n.present?1:C.applyEase((t-n.enter)/.48,'0/100');
    if(u<=.01) return;
    const scale=.88+.12*u, z=(n.wz||0)+(1-u)*65;
    const w=n.w+44,h=n.h+44;
    const steps=n.folio?[]:(n.steps||[]);
    const count=steps.filter(k=>k.start<=t).length;
    const active=steps[count-1];
    const paper=(filled)=>{
      const id=n.folio?'paper/'+[n.w,n.h,n.folio==='both',n.winner,n.color].join('/'):key+'/'+count+'/'+filled;
      return sprite(id+JSON.stringify(palette),w,h,c=>{
        const node=n.folio?{...n,folio:null,blank:true,bg:n.folio==='both'?'#152333':'#fffefa'}:
          {...n,steps:steps.slice(0,count)};
        const time=active?(filled?active.end:active.start):t;
        const tex=A.renderCardTexture(node,palette,image,1,0,time,density).canvas;
        c.drawImage(tex,0,0,w,h);
        if(n.folio) {
          // The first opaque folio rectangle covers the inner half of the outline.
          c.beginPath(); c.roundRect(22,22,n.w,n.h,20);
          c.fillStyle=node.bg; c.fill();
        }
      },n.folio?1:density);
    };
    if(active && t<active.end) {
      // The changing part of a standard step is a left-to-right highlight.
      const v=(t-active.start)/(active.end-active.start), split=(43+(n.w-42)*v*v*(3-2*v))/w;
      for(const [lo,hi,filled] of [[0,split,true],[split,1,false]]) {
        const r=paper(filled).slice();
        r[0]+=r[2]*lo; r[2]*=hi-lo;
        quad(n.wx+(lo-.5)*w*scale,n.wy-h*scale/2,(hi-lo)*w*scale,0,0,h*scale,z,u,r);
      }
    } else plane(paper(true),n.wx,n.wy,w*scale,h*scale,z,u);
    if(n.folio) folio(n,t,n.wx-n.w*scale/2,n.wy-n.h*scale/2,z,scale,u);
  }

  const blank=canvas(1,1);
  function standee(atlas,n,t,project,palette,key,markers) {
    const [x,y,,q]=project(n.wx,n.wy);
    if(Math.abs(x-W/2)>W/2+(n.w+n.h)*q) return;
    const ps=A.standeeState(atlas,n,t), enter=n.present?1:C.applyEase((t-n.enter)/.52,'0/100');
    const alpha=ps.alpha*enter, sc=q*(.86+.14*enter), base=y+(1-enter)*45*q;
    if(alpha<=.01) return;
    if(palette.studio) {
      const tex=sprite('foot',192,192,c=>{
        c.filter='blur(11px)'; c.fillStyle='#111A25'; c.beginPath(); c.roundRect(32,32,128,128,12); c.fill();
      },1);
      const h=n.h*.38;
      for(const [dx,dy,w,d,o] of [[h*.16,h*.12,n.w*.83+h*.37,38+h*.32,.14],[2,3,n.w*.83+14,49,.31]]) {
        const i=n.wx+dx,j=n.wy+dy,p=project(i,j),a=project(i+1,j),b=project(i,j+1);
        const ax=(a[0]-p[0])*1.5*w, ay=(a[1]-p[1])*1.5*w;
        const bx=(b[0]-p[0])*1.5*d, by=(b[1]-p[1])*1.5*d;
        quad(p[0]-(ax+bx)/2,p[1]-(ay+by)/2,ax,ay,bx,by,screen,o*alpha,tex);
      }
    }
    const pedestal=sprite(key+'/base/'+ps.role,n.w+16,112,c=>{
      A.drawStandee(c,()=>[n.w/2+8,72,0,1],n,1,0,()=>blank,{...palette,studio:false},null,atlas,
                    {...ps,alpha:1,enabled:true,dx:0,dy:0,rot:0,scale:1});
    });
    plane(pedestal,x,base-16*sc,(n.w+16)*sc,112*sc,screen,alpha);
    const img=image(ps.src)||image(n.src);
    if(!img) throw Error('缺少立牌 '+n.src);
    const h=n.h-42,w=h*img.width/img.height;
    const tex=sprite(key+'/'+ps.src,w+64,h+64,c=>{
      c.shadowColor='rgba(20,22,26,.18)'; c.shadowBlur=24; c.shadowOffsetX=c.shadowOffsetY=11;
      c.drawImage(img,32,32,w,h);
    },1.8);
    const size=sc*ps.scale*(ps.enabled?1:1+Math.sin(t*2.4+n.wx*.01)*3/h);
    plane(tex,x+ps.dx*sc+Math.sin(ps.rot)*h*size/2,base+(ps.dy-42)*sc-Math.cos(ps.rot)*h*size/2,
          (w+64)*size,(h+64)*size,screen,alpha,ps.rot);
    if(ps.markerP>.02) markers.push([n,ps,key]);
  }
  function marker(n,ps,key,project,palette,boxes) {
    // Let the stage choose the actual collision-free anchor and symbol size.
    let point;
    const probe={globalAlpha:1,save(){},restore(){},translate(x,y){point=[x,y];}};
    const stop={};
    probe.scale=()=>{throw stop;};
    const paint=(c,state)=>A.drawStandeeCallout(c,project,n,state,W,H,palette,boxes,null);
    try { paint(probe,ps); } catch(e) { if(e!==stop) throw e; }
    if(!point) return;
    const q=project(n.wx,n.wy)[3], size=C.clamp(Math.round(52*C.clamp(q*1.15,.75,1.18)),42,64);
    const tex=sprite(key+'/'+ps.marker+'/'+size,100,100,c=>{
      c.translate(50-point[0],50-point[1]);
      paint(c,{...ps,alpha:1,markerP:1});
    },1);
    const w=100*(.72+.28*ps.markerP);
    plane(tex,...point,w,w,screen,ps.alpha*ps.markerP);
  }
  function prop(tr,t,project) {
    const [x,y,z,angle,alpha]=D.pose(tr,t);
    if(alpha<=.01) return;
    const [u,v,,q]=project(x,y,z),[gx,gy,,gq]=project(x,y), a=angle*Math.PI/180;
    const fg=tr.layer==='foreground', par=fg?(tr.parallax??1.22):1;
    const s=q*(fg?.88+.16*alpha:.76+.24*alpha);
    const shadow=sprite('shadow',324,44,c=>{
      c.fillStyle='#14212B'; c.beginPath(); c.roundRect(2,2,320,40,6); c.fill();
    });
    const ss=gq*(1+Math.max(0,z)*.0012);
    plane(shadow,gx,gy,324*ss,44*ss,screen,alpha*Math.max(.08,.24-Math.max(0,z)*.00075),a);
    const tex=sprite('ruler/'+tr.color,416,132,c=>{
      D.prop(c,(i,j,h)=>h?[208,66,0,1]:[-900,-900,0,1],
             {...tr,layer:'midground',initial:[0,0,70,0,1],keys:[]},0,null,W,H);
    },1);
    plane(tex,W/2+(u-W/2)*par,H/2+(v-H/2)*par,416*s,132*s,screen,alpha,a);
  }

  for(const sc of scenes) {
    const atlas=sc.composition.atlas_stage;
    const p={mobile:H>W,...(A.THEMES[atlas.theme]||A.THEMES.atlas_light),
             ...atlas.colors,studio:atlas.finish==='studio'};
    palettes.push(p);
  }
  for(const [index,t,fi,cam] of schedule) {
    const comp=scenes[index].composition, atlas=comp.atlas_stage, palette=palettes[index];
    const project=A.makeProjector(cam,W,H), markers=[], boxes=[];
    const nodes=atlas.nodes.filter(n=>t>=n.enter && !(t>=n.leave));
    const depth=n=>project(n.wx,n.wy,n.wz||0)[2];
    nodes.sort((a,b)=>depth(a)-depth(b));
    for(const n of nodes) {
      if(n.kind!=='card') continue;
      const pts=[[-1,-1],[-1,1],[1,-1],[1,1]].map(([a,b])=>
        project(n.wx+a*n.w/2,n.wy+b*n.h/2,(n.wz||0)+(n.present?0:65*(1-C.applyEase((t-n.enter)/.48,'0/100')))));
      const rect=D.bounds(n.id,pts);
      boxes.push(rect);
      if(rect.r<-90 || rect.l>W+90 || rect.b<-90 || rect.t>H+90) continue;
      card(n,t,palette,index+'/'+n.id);
    }
    for(const n of nodes) if(n.kind==='character_standee')
      standee(atlas,n,t,project,palette,index+'/'+n.id,markers);
    const tracks=atlas.prop_tracks||[];
    for(const tr of tracks) if(tr.layer!=='foreground') prop(tr,t,project);
    for(const args of markers) marker(...args,project,palette,boxes);
    for(const tr of tracks) if(tr.layer==='foreground') prop(tr,t,project);
    const grain=comp.post_fx===false||post_fx===false?0:comp.post_fx?.grain??post_fx?.grain??.028;
    if(grain>.002) {
      const r=sprite('grain',512,288,c=>c.drawImage(C.getGrainTile(),0,0),1);
      plane(r,W/2+(fi*29)%48-24,H/2+(fi*43)%48-24,W*(fi&1?-1.1:1.1),H*(fi&2?-1.1:1.1),screen,grain*1.35);
    }
    ends.push(pos/20);
  }
  // A single binary display list instead of thousands of CDP frame exchanges.
  const bytes=new Blob([data.subarray(0,pos)]).stream().pipeThrough(new CompressionStream('deflate'));
  const blob=await new Response(bytes).blob();
  const binary=await new Promise((resolve,reject)=>{
    const reader=new FileReader();
    reader.onload=()=>resolve(reader.result.split(',')[1]);
    reader.onerror=reject;
    reader.readAsDataURL(blob);
  });
  window.__gpuPages=pages;
  return {binary,palettes,ends,count:pages.length};
}
