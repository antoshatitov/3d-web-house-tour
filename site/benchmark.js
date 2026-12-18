// Optional local performance check. No network reporting.
import {order} from './nav.js';
export async function test(world,points,state,angles){
 const out=document.createElement('pre');
 out.style='position:fixed;top:17%;left:5%;padding:16px;background:#121615e6;color:#e4ffec;font-size:12px;max-width:90vw;white-space:pre-wrap;z-index:9';
 document.body.append(out);
 const canvas=world.renderer.domElement;
 const status=t=>out.textContent+=t+'\n';
 status('WebGL 2 · '+canvas.width+' × '+canvas.height);
 const raf=()=>new Promise(resolve=>requestAnimationFrame(resolve));
 const s={...state};
 for(const id of ['living','garden','sand']){
   await world.prepare(id);
   const [x,y,h,yaw,pitch]=points[id];
   Object.assign(s,{x,y,h,yaw,pitch,room:id});
   const frames=[];
   let last=0;
   for(let j=0;j<120;j++){
     const now=await raf();
     if(j>=20)frames.push(now-last);
     last=now;s.yaw=yaw+28*Math.sin(j/31);
     world.draw(s,angles);
   }
   const avg=frames.reduce((x,y)=>x+y,0)/frames.length;
   const {triangles,calls}=world.renderer.info.render;
   status(id+' · '+(1000/avg).toFixed(1)+' fps · p95 '+frames.sort((a,b)=>a-b)[94].toFixed(1)+' ms · '+triangles+' △ · '+calls+' calls')
 }
 for (const id of order){
   const [x,y,h,yaw,pitch]=points[id];
   Object.assign(s,{x,y,h,yaw,pitch,room:id});await world.prepare(id);
   world.draw(s,angles);await raf()
 }
 world.draw(state,angles);status('Готово · 12 / 12')
}
