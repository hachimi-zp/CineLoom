// Illustrated paper abstract: two annotated excerpts flank a coordinate diagram.
// The lens redraws the same excerpt at a larger scale to keep lettering sharp.
window.CineStudySheet = function(c, sheet, width, height, t) {
  const ink='#152333', green='#007e70', red='#df482e';
  const smooth=(delay,duration)=>{
    const p=Math.max(0,Math.min(1,(t-sheet.start-delay)/duration));
    return p*p*(3-2*p);
  };
  c.save();
  c.scale(width/900,height/1420);
  function line(x,y,x2,y2,color,weight=2) {
    c.strokeStyle=color;c.lineWidth=weight;
    c.beginPath();c.moveTo(x,y);c.lineTo(x2,y2);c.stroke();
  }
  function label(text,x,y,size,max,color=ink,face='Microsoft YaHei') {
    c.fillStyle=color;c.font='bold '+size+'px "'+face+'","Microsoft YaHei",sans-serif';
    c.textAlign='center';c.textBaseline='middle';c.fillText(text,x,y,max);
  }
  function excerpt(x,y,formula,caption,delay) {
    const zoom=smooth(delay,.36), mark=smooth(delay+.17,.4);
    c.save();c.translate(x,y);c.scale(1+.29*zoom,1+.29*zoom);
    c.fillStyle='#fffef7';c.strokeStyle='#a5bcba';c.lineWidth=2;
    c.beginPath();c.roundRect(-130,-87,260,174,8);c.fill();c.stroke();
    line(-112,-13,112,-13,'#d2dcd9');
    label(caption,0,-49,35,226,green);
    label(formula,0,32,49,216,ink,'Georgia');
    c.beginPath();c.ellipse(0,30,118,44,-.055,-.6,-.6+mark*6.5);
    c.strokeStyle=red;c.lineWidth=4;c.stroke();
    c.restore();
  }
  label(sheet.title,450,188,66,800,green);
  label(sheet.subject,450,328,94,800);
  c.fillStyle=green;c.beginPath();c.roundRect(46,428,808,122,12);c.fill();
  label(sheet.question,450,485,79,774,'white');
  for(let x=90;x<=810;x+=60)line(x,617,x,1217,'#dce5e9');
  for(let y=617;y<=1217;y+=60)line(90,y,810,y,'#dce5e9');
  line(62,1217,838,1217,ink,4);
  const axis=90+720*sheet.x;
  line(axis,601,axis,1217,green,7);
  for(let i=0;i<9;i++) {
    const p=smooth(.21*i,.31);
    for(const [radius,color] of [[22,ink],[9,'white']]) {
      c.fillStyle=color;c.beginPath();c.arc(axis,1170-i*64,radius*p,0,Math.PI*2);c.fill();
    }
  }
  excerpt(221,831,sheet.formula,sheet.condition,.31);
  excerpt(679,986,sheet.value,sheet.coordinate,1.65);
  label('0',90,1260,42,76);label('1',810,1260,42,76);
  label(String(sheet.x),axis,1260,51,180,green);
  label(sheet.axis,450,1340,42,736);
  c.restore();
};

// A scan fills the card. Rectangles use card pixels, independent of scan DPI.
// Fade each lens back into a permanent red pen mark before reading the next row.
window.CinePaperMarks = function(c,n,img,t) {
  if(!img)return;
  c.drawImage(img,0,0,n.w,n.h);
  const smooth=p=>p*p*(3-2*p);
  const sx=img.width/n.w,sy=img.height/n.h;
  for(const [index,cue] of n.paper_marks.entries()) {
    if(t<cue.start)break;
    const p=Math.min(1,(t-cue.start)/(cue.end-cue.start));
    const [x,y,w,h]=cue.rect;
    const zoom=smooth(Math.min(1,p/.22,(1-p)/.22));
    const z=1+zoom*(Math.min(2,n.w/w,n.h/h)-1);
    const dw=w*z,dh=h*z;
    const dx=Math.max(0,Math.min(n.w-dw,x+(w-dw)/2));
    const dy=Math.max(0,Math.min(n.h-dh,y+(h-dh)/2));
    c.save();
    if(zoom>0) {
      c.shadowBlur=16*zoom;c.shadowColor='#11263866';
      c.drawImage(img,x*sx,y*sy,w*sx,h*sy,dx,dy,dw,dh);
      c.shadowBlur=0;
    }
    const mark=smooth(Math.max(0,Math.min(1,(p-.2)/.36)));
    if(cue.mark_style) {
      // Keep the original local rect (and seed) through the whole lens move.
      c.translate(dx,dy);
      c.scale(z,z);
      c.translate(-x,-y);
      window.CineInkMarks.stroke(c,n,index,{...cue,type:cue.mark_style},mark);
      c.restore();
      continue;
    }
    c.beginPath();c.ellipse(dx+dw/2,dy+dh/2,dw*.49,dh*.47,0,-.25,-.25+mark*6.43);
    c.lineWidth=Math.max(2,n.w*.005);c.strokeStyle='#df482e';c.stroke();
    c.restore();
  }
};
