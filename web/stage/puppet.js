// Articulated cutouts. Coordinates are in the illustrator's reference space.
// Evaluate joint angles from the shot clock, never from the previous frame.
(function (global) {
  'use strict';
  const cache = new WeakMap();
  const tau = 2 * Math.PI;
  function compile(image, rig) {
    const key = cache.get(rig);
    if (key?.image === image) return key;
    const scale = image.naturalWidth / rig.width;
    const body = document.createElement('canvas');
    body.width = image.naturalWidth;
    body.height = image.naturalHeight;
    const base = body.getContext('2d');
    base.drawImage(image, 0, 0);
    base.scale(scale, scale);
    const pieces = {};
    // Cut front to back. Keep only a tight crop per joint.
    for (const part of rig.layers) {
      const [x,y,w,h] = part.box;
      const crop = document.createElement('canvas');
      crop.width = Math.ceil(w*scale);
      crop.height = Math.ceil(h*scale);
      const path = new Path2D(part.path);
      const c = crop.getContext('2d');
      c.scale(scale,scale);
      c.translate(-x,-y);
      c.clip(path);
      c.drawImage(body,0,0,rig.width,body.height/scale);
      pieces[part.id] = {...part, crop, x,y, w:crop.width/scale,h:crop.height/scale};
      base.globalCompositeOperation = 'destination-out';
      const removal = part.erase ? new Path2D(part.erase) : path;
      base.fill(removal);
      base.lineWidth = .55;
      base.stroke(removal);
    }
    const result = {image, pieces, body, scale};
    cache.set(rig,result);
    return result;
  }

  function rotatePoint(x,y,px,py,a) {
    const c = Math.cos(a), s = Math.sin(a);
    return [px + (x-px)*c - (y-py)*s, py + (x-px)*s + (y-py)*c];
  }

  // Three bones per wing, with a delayed wrist and two flexible ribs.
  // Build the membrane between the joints instead of stretching a texture.
  function wing(g, root, sign, span, phase, spread) {
    const [x,y] = root;
    const flap = Math.sin(phase);
    const lift = spread * .55 + .45;
    const reach = span * (.81 + .19*spread);
    const wrist = [reach*.35, -span*(.32 + .24*lift + .14*flap)];
    const tip = [reach*(.95 + .045*Math.cos(phase)),span*(.28-.34*spread-.33*Math.sin(phase-.62))];
    const rib = index => [reach*(.28+.34*index),span*(.21-.08*spread-.18*Math.sin(phase-.33*index))];
    const one=rib(0), two=rib(1);
    g.save();g.translate(x,y);g.scale(sign,1);
    const [wx,wy]=wrist, [tx,ty]=tip;
    const membrane = new Path2D();
    membrane.moveTo(0,-span*.12);
    membrane.quadraticCurveTo(wx*1.14,wy*.43,wx*.83,wy);
    membrane.bezierCurveTo(wx,wy-span*.08,tx*.96,wy*.83,tx,ty);
    const scallop=(from,to,bend)=>membrane.quadraticCurveTo((from[0]+to[0])/2,(from[1]+to[1])/2-bend*span,...to);
    scallop(tip,two,.32);scallop(two,one,.37);scallop(one,[0,span*.17],.27);
    membrane.closePath();
    g.fillStyle='#c9b3de';g.fill(membrane);
    g.clip(membrane);
    g.beginPath();g.moveTo(wx*.88,wy);g.quadraticCurveTo(wx*.85,wy*.3,...one);
    g.lineTo(0,span*.25);g.lineTo(0,wy);g.fillStyle='#e4daf4';g.fill();
    g.beginPath();g.moveTo(wx*.88,wy);g.quadraticCurveTo(two[0],wy*.35,...two);
    g.lineTo(tx,ty);g.lineTo(tx,wy);g.fillStyle='#d9c7eb';g.fill();
    g.lineWidth=span*.021;g.strokeStyle='#a18abe';
    for(const point of [one,two]){
      g.beginPath();g.moveTo(wx*.89,wy+.02*span);
      g.quadraticCurveTo(point[0]*.92,wy*.48,...point);g.stroke();
    }
    g.lineWidth=span*.048;g.strokeStyle='#f4ecff';g.stroke(membrane);
    g.restore();
  }

  // Damped response to a change in joint target. Time is normalized to the shot.
  function step(u, start, duration) {
    const q = Math.max(0,(u-start)/duration);
    return 1 - Math.exp(-5*q)*(Math.cos(5*q)+Math.sin(5*q));
  }
  function angles(action, p, t) {
    const wave = Math.sin(t*3.7), drift = Math.sin(t*2.9-.62);
    const a = {hair:.039*wave, hem:.038*drift, tail:.087*drift,
      fringe:.105*Math.sin(t*4.2-1), pendant:.125*Math.sin(t*4.5-.3),
      head:.026*wave, spread:.7, hand:0, basket:.083*Math.sin(t*3.4)};
    switch(action) {
      case 'offer': {
        const up = step(p,.06,.72);
        a.hand = .018-.29*up+.019*wave;
        a.head = .126*step(p,.09,.58)-.071*step(p,.63,.35);
        a.boot = -.04+.086*Math.sin(t*3.05);
        a.hair = .023+.055*wave;
        break;
      }
      case 'reach':
        a.hand = -.44+.57*step(p,.05,.66)-.105*step(p,.69,.32);
        a.head = .068-.14*step(p,.02,.56)+.041*wave;
        a.spread = .35+.63*step(p,.08,.68);
        a.basket += .072*Math.sin(p*tau-.6);
        break;
      case 'pick':
        a.hand = .054-.247*step(p,.13,.63)+.062*step(p,.63,.31);
        a.spread=.55;
        break;
      case 'victory':
        a.hand = -.49+.58*step(p,.015,.69)-.08*step(p,.69,.31);
        a.spread = .02+.97*step(p,0,.81);
        a.head = .059*step(p,.10,.65)-.032*wave;
        break;
      case 'present':
        a.hand = .17-.40*step(p,.05,.58)+.18*step(p,.55,.39);
        a.head = -.064+.125*step(p,.16,.61);
        a.spread=.76+.19*wave;
        break;
      case 'read':
        a.hand = -.09+.20*step(p,.3,.54);
        a.head = -.136*step(p,.32,.55);
        a.hair = .065*wave;
        break;
    }
    return a;
  }

  function draw(g, image, rig, t, p, left, top, width) {
    const {body,scale,pieces} = compile(image,rig);
    const a = angles(rig.action,p,t);
    const size = width/rig.width;
    g.save();g.translate(left,top);g.scale(size,size);
    if (rig.wings) {
      const {left:L,right:R,span,rate} = rig.wings;
      wing(g,L,-1,span,t*rate,a.spread);
      wing(g,R,1,span,t*rate+.12,a.spread);
    }
    const rotate = part => {
      const [x,y] = part.pivot;
      g.translate(x,y);g.rotate(a[part.id] || 0);g.translate(-x,-y);
    };
    function layer(id) {
      const part = pieces[id];
      g.save();
      if(part.parent) rotate(pieces[part.parent]);
      rotate(part);
      g.drawImage(part.crop,part.x,part.y,part.w,part.h);
      g.restore();
    }
    // Loose locks: the tip responds later than the root.
    for (const [sx,sy,ex,ey,w,color] of rig.locks || []) {
      const sign = Math.sign(ex-sx);
      const phase = t*3.7 + ey*.015;
      const midX = (sx+ex)*.5 + 13*Math.sin(phase);
      const tipX = ex + 23*Math.sin(phase-.81);
      const tipY = ey + 19*Math.sin(phase-1.12);
      g.fillStyle=color;
      g.beginPath();g.moveTo(sx,sy);
      g.bezierCurveTo(midX,sy+75,tipX+sign*80,tipY-96,tipX,tipY);
      g.bezierCurveTo(tipX+sign*(80+w*2),tipY-90,midX+w*sign,sy+60,sx,sy);
      g.fill();
    }
    for(const id of rig.back || []) layer(id);
    for (const [color,path] of rig.fill || []) {
      g.fillStyle=color;g.fill(new Path2D(path));
    }
    g.drawImage(body,0,0,rig.width,body.height/scale);
    for(const id of rig.front) layer(id);
    g.restore();
    if (rig.prop) {
      const [x,y]=rotatePoint(...rig.prop,...pieces.hand.pivot,a.hand);
      return [left+x*size, top+y*size];
    }
  }
  global.CinePuppet = {draw, angles, compile};
})(window);
