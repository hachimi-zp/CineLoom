// Original three-part teaching model. Units are arbitrary, not to scale.
import {Scene,Group,Mesh,MeshStandardMaterial,BoxGeometry,CylinderGeometry} from 'three';
import {GLTFExporter} from 'three/addons/exporters/GLTFExporter.js';
import {writeFileSync} from 'node:fs';
globalThis.FileReader=class {
  readAsArrayBuffer(blob){blob.arrayBuffer().then(data=>{this.result=data;this.onloadend()})}
};
const scene=new Scene(), cube=new BoxGeometry(), disc=new CylinderGeometry(.5,.5,1,12);
const ink=0x173c42, teal=0x0f8579, gold=0xffb650, white=0xe2ebe7, dark=0x092931;
function group(name,level){
  const g=new Group();g.name=name;g.userData.explode=level;scene.add(g);return g;
}
const mats=new Map();
function add(g,x,y,z,w,h,d,color,geo=cube){
  if(!mats.has(color))mats.set(color,new MeshStandardMaterial({color,roughness:.42,metalness:.28}));
  const m=new Mesh(geo,mats.get(color));m.scale.set(w,h,d);m.position.set(x,y,z);g.add(m);return m;
}
const board=group('board',-1),chip=group('core',0),sink=group('cooler',1);
add(board,0,0,0,4,.13,2.8,ink);
add(board,0,.08,0,3.94,.055,2.74,teal);
for(let i=0;i<23;i++)add(board,i*.15-1.67,.12,1.31,.098,.023,.17,gold);
for(const sign of [-1,1]){
  for(let i=0;i<4;i++){
    add(board,sign*1.56,.17,-.9+i*.57,.54,.11,.41,dark);
    add(board,sign*1.58,.234,-.9+i*.57,.29,.03,.033,white);
  }
  for(let i=0;i<9;i++)add(board,sign*.76,.122,-1+i*.24,1,.024,.025,gold);
  for(const z of [-1.23,1.23])add(board,sign*1.88,.13,z,.14,.05,.14,gold,disc);
}
add(chip,0,.25,0,2.28,.2,1.98,dark);
add(chip,0,.36,0,2.1,.05,1.85,gold);
add(chip,0,.425,0,2,.09,1.77,ink);
for(let i=0;i<6;i++)for(let j=0;j<5;j++)add(chip,(i-2.5)*.304,.49,(j-2)*.32,.27,.05,.28,(i+j)%4?0x66dfc5:0xffc875);
add(sink,0,.589,0,2.74,.14,2.26,white);
for(let i=0;i<15;i++)add(sink,(i-7)*.18,.846,0,.09,.43,2.21,i%4?0xb5ced0:0x80a3a6);
add(sink,0,1.09,0,1.23,.08,.92,dark);
for(let i=0;i<3;i++)add(sink,(i-1)*.25,1.145,0,.135,.04,.49,gold).rotation.y=.35;
writeFileSync(process.argv[2],Buffer.from(await new GLTFExporter().parseAsync(scene,{binary:true})));
