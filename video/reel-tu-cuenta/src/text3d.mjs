// Convierte textos en mallas 3D con bisel (Inter) -> ../build/text3d.json
import fs from 'fs'; import * as T from 'three'; import opentype from 'opentype.js'; import {SVGLoader} from 'three/addons/loaders/SVGLoader.js';
const F='/usr/share/fonts/opentype/inter/'; const load=n=>{const b=fs.readFileSync(F+n);return opentype.parse(b.buffer.slice(b.byteOffset,b.byteOffset+b.length))};
const fonts={xb:load('InterDisplay-ExtraBold.otf'),sb:load('InterDisplay-SemiBold.otf')};
const items=[['mi','MI CUENTA','sb',.06,.10,.012],['tu','TU CUENTA','sb',.06,.10,.012],['mill','$1.000.000','xb',-.02,.16,.014],['n1','$1.','xb',-.02,.24,.016],['n2','000.','xb',-.02,.24,.016],['n3','000','xb',-.02,.24,.016]];
const out={};
for(const [id,s,f,ls,depth,bev] of items){const font=fonts[f];let x=0;const pos=[],nor=[];
 const gl=font.stringToGlyphs(s);gl.forEach((g,i)=>{const p=g.getPath(x,0,1);const sp=new T.ShapePath();
  for(const c of p.commands){if(c.type==='M')sp.moveTo(c.x,-c.y);else if(c.type==='L')sp.lineTo(c.x,-c.y);else if(c.type==='C')sp.bezierCurveTo(c.x1,-c.y1,c.x2,-c.y2,c.x,-c.y);else if(c.type==='Q')sp.quadraticCurveTo(c.x1,-c.y1,c.x,-c.y)}
  sp.userData={style:{fillRule:'nonzero'}};
  if(p.commands.length){const e=new T.ExtrudeGeometry(SVGLoader.createShapes(sp),{depth,bevelEnabled:true,bevelThickness:bev,bevelSize:bev*.8,bevelOffset:-bev*.8,bevelSegments:4,curveSegments:14});const ge=e.index?e.toNonIndexed():e;ge.computeVertexNormals();pos.push(...ge.attributes.position.array);nor.push(...ge.attributes.normal.array)}
  x+=g.advanceWidth/font.unitsPerEm+ls+(i<gl.length-1?font.getKerningValue(g,gl[i+1])/font.unitsPerEm:0);});
 out[id]={w:x-ls,p:pos.map(v=>+v.toFixed(5)),n:nor.map(v=>+v.toFixed(4))};console.log(id,(x-ls).toFixed(3),pos.length/9)}
fs.writeFileSync('../build/text3d.json',JSON.stringify(out));
