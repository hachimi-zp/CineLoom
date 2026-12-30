// Portrait profiles use a 512-unit artboard. No state depends on playback order.
window.CinePortrait = (() => {
  'use strict';
  const part = (id, pivot, box, path, erase) => ({id,pivot,box,path,erase});
  const profiles = {
    claude_casual_coat: {
      width:512, skin:'#fcdac4', mouth:[289,241,-.25],
      layers:[
        part('other',[378,331],[306,296,133,298],
          'M356 310Q382 296 407 337L433 466L421 575L362 579L358 469L337 427Z',
          'M377 338L401 350L428 470L412 561L370 560L363 473L347 429Z'),
        part('hand',[174,450],[103,231,110,261],
          'M106 236H167L170 274L182 266L191 266L186 288L183 313L186 324L197 366L205 392L191 458L166 483L132 448L128 378L145 328L140 303L132 295L106 275Z',
          'M106 236H167L170 274L182 266L191 266L186 288L183 313L184 323L192 368L185 397L141 418L130 379L146 329L140 303L132 295L106 275Z'),
        part('pendant',[354,164],[344,160,29,119],
          'M350 164L359 164L366 273H347Z'),
        part('head',[297,265],[158,60,257,233],
          'M159 69H414V281L380 282L340 241L320 247L294 269L253 250L217 258L189 245L160 238Z',
          'M159 69H414V280L391 279L338 224L293 263L237 230L201 229L169 247Z'),
        part('hair',[195,259],[20,222,242,420],
          'M21 229L222 226L257 290L196 304L180 334L133 380L136 442L161 493L207 508L143 640H20Z',
          'M21 241L207 232L216 275L171 322L125 383L133 442L176 515L136 640H20Z'),
        part('fringe',[366,252],[329,211,158,434],
          'M335 215L484 228V639H425L396 509L404 426L390 323L344 294Z',
          'M353 235H486V639H441L409 500L410 415L399 325L364 291Z'),
        part('hem',[293,500],[112,486,162,275],
          'M223 492L266 498L248 752H114Z','M229 506L247 513L210 752H114Z')
      ],
      fill:[['#c76538','M217 197L337 182L373 312L270 310L196 297 Q189 285 204 240Z M146 328Q186 302 202 283L199 373L141 408Z'],
            ['#e68552','M91 345Q172 297 196 247Q193 262 202 279Q169 333 131 348Q142 319 91 345Z M90 313Q154 290 174 278Q151 297 90 313Z'],
            ['#f9d5b7','M271 228H317V282H280Z'],['#d39a70','M164 348L196 328L191 445L159 428Z']],
      back:['hair','fringe','hem'], front:['other','head','pendant','hand']
    },
    gemini_casual_wave: {
      width:512, skin:'#fce0d6', mouth:[263,270,-.23],
      layers:[
        part('other',[149,460],[108,313,128,194],
          'M112 456L161 392L179 375L201 326L226 321L232 347L207 390L184 452L178 482L141 502Z',
          'M119 456L169 400L186 374L204 329L224 324L229 346L203 390L171 475L140 496Z'),
        part('hand',[362,379],[333,245,100,150],
          'M347 330L353 319L350 245H432V321L389 330L394 369L385 379L349 372Z',
          'M348 331L354 320L352 249H432V318L387 329L389 366L384 373L354 369Z'),
        part('head',[260,302],[130,73,250,252],
          'M136 76H369L377 191L349 249L325 255L307 276L266 299L229 288L206 267L165 275L137 238Z',
          'M138 76H367L375 190L346 240L307 252L262 291L225 275L203 248L162 262L143 233Z'),
        part('hair',[331,236],[306,208,185,348],
          'M338 212L385 236L490 276V552L344 545L340 518L366 455L382 414L396 364L389 331L355 307Z',
          'M346 229L388 250L490 300V552L350 542L391 438L409 362L393 322L369 299Z'),
        part('fringe',[171,251],[16,245,184,326],
          'M15 251H183L171 310L127 392L109 491L166 528L168 566H16Z',
          'M16 253H177L146 308L112 399L99 495L155 541L166 565H16Z'),
        part('pendant',[268,346],[247,339,37,43],'M250 352L267 343L281 357L266 375L251 363Z')
      ],
      fill:[['#9577cb','M160 201L331 196L360 269L367 334L307 297L183 322Z'],
            ['#f8d7cf','M245 266L292 252L291 308L250 315Z'],
            ['#9478ce','M362 309L400 321L405 370L367 372Z']],
      back:['hair','fringe'],front:['other','head','pendant','hand']
    },
    gpt_school_smile: {
      width:512, skin:'#f9e4e3', mouth:[205,233,.20],
      layers:[
        part('other',[270,339],[227,300,121,294],
          'M242 321Q283 294 301 351L338 510L334 583L279 588L248 445Z',
          'M253 338Q280 321 295 357L332 513L326 577L286 581L257 445Z'),
        part('pendant',[297,199],[285,192,24,54],'M294 198H301L305 243H288Z'),
        part('head',[224,248],[125,22,230,250],
          'M129 24H351L342 216L314 215L307 239L260 231L223 249L199 258L170 231L131 201Z',
          'M129 24H351L342 211L310 205L299 228L258 223L202 250L158 213Z'),
        part('hair',[322,243],[288,178,220,456],
          'M312 182L506 219V634H352L314 516L346 431L343 340L301 284Z',
          'M346 218H506V634H369L333 509L354 404L348 331L318 273Z'),
        part('hand',[114,493],[12,301,137,214],
          'M14 305L115 315L125 420L142 485L95 510L69 479L79 375Z',
          'M14 305L112 317L120 421L102 488L71 471L79 375Z')
      ],
      fill:[['#c7b9da','M173 181L293 166L347 300L315 375L241 260L173 212Z'],
            ['#ffe3cf','M205 229H244L232 268L224 275Z'],['#bbb9ca','M103 389L126 384L136 483L92 486Z']],
      back:['hair'], front:['other','head','pendant','hand']
    }
  };
  const clamp=x=>Math.min(1,Math.max(0,x));
  const ellipse=(g,x,y,a,b,col)=>{
    g.fillStyle=col;g.beginPath();g.ellipse(x,y,a,b,0,0,Math.PI*2);g.fill();
  };
  function infer(line) {
    if (/[？?]/.test(line)) return 'curious';
    if (/[！!]|竟然|居然/.test(line)) return 'surprised';
    if (/因为|原来|所以|明白/.test(line)) return 'smile';
    return 'talk';
  }
  function state(stage, index, t, p, duration) {
    const member=stage.cast[index], speaking=index===Number(stage.speaker||0);
    const cues=(stage.cues || []).filter(c=>c.at<=p);
    const cue=cues.at(-1);
    const mood=speaking ? cue?.emotion||stage.emotion||infer(stage.line) : member.reaction||'listen';
    const phase=t+index*.73;
    const elapsed=p*duration, envelope=stage.levels;
    const j=elapsed*30, k=Math.floor(j);
    const volume=envelope?.length ? ((envelope[k]||0)*(1-j+k)+(envelope[k+1]||0)*(j-k))/100 :
      (p<.06 || p>.91 ? 0 : .12+.75*Math.abs(Math.sin(elapsed*15+.35*Math.sin(t*10))));
    // A slightly longer exhale and a soft wrist stop keep idle loops unobtrusive.
    const breath=Math.sin(phase*2.15-.23*Math.sin(phase*2.15));
    const wave=Math.sin(Math.PI*p)**2;
    const gesture=speaking ? cue?.gesture||stage.gesture : member.gesture;
    const beat=Math.sin(Math.PI*clamp((elapsed-.1)/.65));
    const tiltFor=m=>m==='curious' ? -.108 : m==='surprised' ? .10 : .025;
    const from=tiltFor(speaking ? cues.at(-2)?.emotion||stage.emotion||infer(stage.line) : mood);
    const blend=cue?.at ? clamp((p-cue.at)*duration/.26) : 1;
    const tilt=from+(tiltFor(mood)-from)*blend*blend*(3-2*blend);
    const headAt=u=>tilt*Math.sin(Math.PI*clamp(u/duration))+.022*Math.sin(phase*2.7+3*(u-elapsed))+
      (gesture==='nod' ? .085*Math.sin(10*u)*Math.exp(-1.7*u) : 0);
    const head=headAt(elapsed);
    const sway=(lag,amp)=>amp*Math.sin(phase*2.4-lag)+.48*headAt(elapsed-lag*.18);
    return {mood,open:speaking ? clamp(volume) : 0,
      lift:3.5*breath+(mood==='surprised'?15*beat:0),
      head, hair:sway(.9,.033), fringe:sway(1.3,.024),
      pendant:headAt(elapsed-.13)-head+.092*Math.sin(phase*4.3-.6),
      hem:.018*Math.sin(phase*2.6-1.1),
      hand:.012*breath+(gesture==='wave' ? .12*Math.sin(8*elapsed)*wave : .043*beat)};
  }
  // Eyes stay baked into the original head artwork. Only animate the mouth.
  function drawMouth(g,rig,a) {
    const happy=a.mood==='smile', surprise=a.mood==='surprised';
    if (rig === profiles.gemini_casual_wave && a.open < .05) return;
    const [x,y,r]=rig.mouth;
    g.save();g.translate(x,y);g.rotate(r);
    if (rig === profiles.gemini_casual_wave) ellipse(g,0,0,15,13,rig.skin);
    else ellipse(g,0,.5,12.6,6,rig.skin);
    const w=surprise?5:happy?10:8, h=11*a.open, curl=surprise?0:1.9;
    g.lineWidth=.87;g.strokeStyle='#a8544c';g.fillStyle='#9a4546';g.beginPath();
    g.moveTo(-w,0);g.quadraticCurveTo(0,curl-h*.38,w,0);
    g.quadraticCurveTo(0,curl+h*1.4,-w,0);g.fill();g.stroke();
    if(h>2){g.clip();ellipse(g,0,h*.65,w*.8,h*.37,'#f49386');}
    g.restore();
  }
  function draw(g,img,member,a) {
    const id=member.src.split('/').pop().replace(/\.png$/,'');
    const key=member.profile||id;
    const rig=Object.hasOwn(profiles,key) && profiles[key];
    g.save();g.translate(256,760);g.scale(1,1+a.lift/760);g.translate(-256,-760);
    if(!rig){g.drawImage(img,0,0,512,768);g.restore();return;}
    const {pieces,body}=CinePuppet.compile(img,rig);
    function rotate(id){
      const [x,y]=pieces[id].pivot;
      g.translate(x,y);g.rotate(a[id]||0);g.translate(-x,-y);
    }
    function layer(id){
      const c=pieces[id];g.save();
      if(id==='pendant')rotate('head');
      rotate(id);g.drawImage(c.crop,c.x,c.y,c.w,c.h);
      if(id==='head')drawMouth(g,rig,a);
      g.restore();
    }
    rig.back.forEach(layer);
    for(const [color,path] of rig.fill){g.fillStyle=color;g.fill(new Path2D(path));}
    g.drawImage(body,0,0,512,768);
    rig.front.forEach(layer);g.restore();
  }
  return {profiles,state,draw,infer};
})();
