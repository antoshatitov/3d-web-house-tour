import {order,doors,walls,zone,outside,height,nav} from './nav.js';
import {World} from './world.js';
const $=q=>document.querySelector(q);
const icons={
 walk:'<circle cx="14" cy="4" r="2"/><path d="m6 13 1-4 5-2 4 5 4 1m-8-6-2 7 5 3 1 5m-6-8-2 5-4 3"/>',
 pano:'<path d="M22 18Q12 14 2 18V6q10 4 20 0zM8 3h8m-8 18h8"/><path d="m10 11-2 1 2 1m4-2 2 1-2 1"/>',
 sun:'<path d="M2 17h20M6 20h12M6 14a6 6 0 0 1 12 0M12 2v3M2 6l2 2m18-2-2 2M1 13h2m18 0h2"/>',
 day:'<circle cx="12" cy="12" r="5"/><path d="M12 1v2m0 18v2M1 12h2m18 0h2M4 4l2 2m12 12 2 2M4 20l2-2M18 6l2-2"/>',
 moon:'<path d="M21 13A9 9 0 1 1 11 3a7 7 0 0 0 10 10ZM18 3v5m-2.5-2.5h5"/>',
 am:'<path d="M2 18h20m-16 3h12M6 15a6 6 0 0 1 12 0M12 6V1m-2 2 2-2 2 2M4 7l2 2m14-2-2 2M2 14h1m18 0h1"/>',
 down:'<path d="m6 9 6 6 6-6"/>',left:'<path d="m15 6-6 6 6 6"/>',right:'<path d="m9 6 6 6-6 6"/>',open:'<path d="M5 19 19 5M7 5h12v12"/>',
 close:'<path d="m5 5 14 14m0-14L5 19"/>',check:'<path d="m4 12 5 5L20 6"/>',
 help:'<circle cx="12" cy="12" r="9"/><path d="M9 9a3 3 0 0 1 6 0c0 3-3 2-3 5m0 3h.01"/>',
 expand:'<path d="M3 9V3h6m6 0h6v6M3 15v6h6m6 0h6v-6"/>',
 shrink:'<path d="M9 3v6H3m12-6v6h6M9 21v-6H3m12 6v-6h6"/>',
 grid:'<rect x="4" y="4" width="6" height="6" rx="1"/><rect x="14" y="4" width="6" height="6" rx="1"/><rect x="4" y="14" width="6" height="6" rx="1"/><rect x="14" y="14" width="6" height="6" rx="1"/>',
 mouse:'<rect x="5" y="2" width="14" height="20" rx="7"/><path d="M12 6v4"/>'
}
const icon=k=>'<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.7" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">'+icons[k]+'</svg>';
document.querySelectorAll('[data-icon]').forEach(n=>n.insertAdjacentHTML('afterbegin',icon(n.dataset.icon)));
const modes={am:['Утро','am'],day:['Солнечный день','day'],gold:['Золотой час','sun'],night:['Ночь','moon']};
const touch=matchMedia('(pointer:coarse), (max-width:600px)').matches;
const modal=$('dialog'),canvas=$('#view'),stick=$('#stick'),lightmenu=$('#lightmenu');
const keys=new Set(),angles=doors.map(()=>0),rads=Math.PI/180;
const state={room:'living',pano:false,mode:'gold',yaw:0,pitch:0,zoom:1};
let points,world,limits,safe,resume,scheduled=false,active=false,busy=false,stickX=0,stickY=0,last=0;
let moving=0,total=0,hintTimeout,statusTimeout,stickPointer,doorHold=Array(7).fill(0);
const pad=i=>String(i).padStart(2,'0');
const step=n=>order[(order.indexOf(state.room)+n+12)%12];
const clamp=(v,l,h)=>Math.max(l,Math.min(v,h));
const data=async u=>(await fetch('assets/'+u+'.json')).json();
function announce(str,delay=0){
 clearTimeout(statusTimeout);$('#status').hidden=!str;$('#status').textContent=str;
 if(delay)statusTimeout=setTimeout(()=>announce(''),delay);
}
function hint(){
 clearTimeout(hintTimeout);
 $('#hint').innerHTML=icon(touch?'walk':'mouse')+(state.pano?'Осмотр на 360° · Выбирайте точки на плане':touch?'Джойстик для движения · Свайп для обзора':'W A S D для движения · Потяните мышью для обзора');
 $('#hint').classList.remove('off');
 hintTimeout=setTimeout(()=>$('#hint').classList.add('off'),5200);
}
function resetInput(){
 keys.clear();stickX=stickY=0;stickPointer=null;stick.firstElementChild.style.transform='';
}
function candidates(id){
 return {hall:['bath','shower','garage','sand','sage','living'],living:['hall','clay'],dining:['clay','hall'],sand:['hall'],clay:['living'],sage:['hall'],front:['hall','living','bath'],garden:['sand','sage','clay'],deck:['living']}[id]||['hall']
}
function request(id){
 return world.load(id).catch(e=>{console.warn(e);announce('Не удалось загрузить часть дома. Проверьте соединение.',3500)})
}
function prefetch(){
 if(state.pano)return;
 const room=state.room;
 if(!world.rooms.has('plants'))request('plants');
 if(outside(room))for(const id of candidates(room))request(id);
 if(room==='hall')request('living');
 if(room==='dining')request('clay');
}
function sync(){
 const id=state.room,num=order.indexOf(id)+1;
 $('#title').textContent=points[id][5];$('#counter').textContent=pad(num);
 $('.rail div').style.width=num/12*100+'%';
 document.title=points[id][5];
 const strip=$('#strip');strip.replaceChildren();
 const count=innerWidth<=700?3:5;
 const start=clamp(num-1-Math.floor(count/2),0,12-count);
 for(const k of order.slice(start,start+count)){
    const b=document.createElement('button');b.title=points[k][5];b.setAttribute('aria-label',b.title);
    b.style.backgroundImage='url("assets/preview/'+k+'.webp")';
    b.setAttribute('aria-current',k===id);b.onclick=()=>jump(k);strip.append(b)
 }
 $('#walk').setAttribute('aria-pressed',!state.pano);$('#pano').setAttribute('aria-pressed',state.pano);
 document.body.classList.toggle('photo',state.pano);
 $('#light').innerHTML=icon(modes[state.mode][1])+'<span>'+modes[state.mode][0]+'</span><i>'+icon('down')+'</i>';
 lightmenu.replaceChildren();
 for(const [key,[name,sym]] of Object.entries(modes)){
   const btn=document.createElement('button');btn.setAttribute('aria-pressed',key===state.mode);
   btn.innerHTML=icon(sym)+name+(key===state.mode?icon('check'):'');
   btn.onclick=()=>{lightToggle(false);if(key!==state.mode)jump(state.room,state.pano,key,true)};
   lightmenu.append(btn);
 }
 $('#mini').innerHTML=mapSVG(false);marker()
}
function place(id){
 let [x,y,h,yaw,pitch]=points[id];
 if(id==='shower')y=5.17;
 Object.assign(state,{x,y,h,yaw,pitch,room:id,zoom:1});
}
async function jump(id,pano=state.pano,mode=state.mode,stay=false){
 if(busy)return;
 modal.close();resetInput();busy=true;
 const changed=state.pano!==pano;
 let loading=setTimeout(()=>announce(pano?'Загружаем панораму…':'Загружаем '+(mode!==state.mode?'освещение…':'комнату…')),220);
 try{
  if(pano)await world.panorama(mode,id);
  else await Promise.all([world.light(mode),world.prepare(id)]);
  if(changed&&pano&&active){
    const {x,y,h,room,yaw,pitch}=state;
    resume={x,y,h,room};
    place(id);Object.assign(state,{yaw,pitch});
  }else if(changed&&!pano&&resume?.room===id){
    Object.assign(state,resume);resume=null;
  }else if(!stay){place(id);resume=null}
  state.mode=mode;state.pano=pano;
  sync();active=true;wake();announce('');
  if(changed)hint();
  setTimeout(prefetch,400)
 }catch(e){
  console.error(e);announce('Не удалось загрузить ракурс. Попробуйте ещё раз.',3000);
  if(!active)throw e
 }finally{busy=false;clearTimeout(loading)}
}
function marker(){
 const p=$('#mini .pointer');if(!p)return;
 p.setAttribute('transform','translate('+state.x+' '+(9.73-state.y)+') rotate('+state.yaw+') scale('+(outside(state.room)?1.8:1)+')');
}
function mapSVG(big){
 const fill={hall:[4.6,2.5,4.7,3.3],living:[9.3,.4,6.6,5.4],dining:[9.3,.4,6.6,5.4],sand:[4.6,5.8,3.7,3.5],sage:[8.3,5.8,3.8,3.5],clay:[12.1,5.8,3.8,3.5],garage:[.3,.4,4.1,9],bath:[4.6,.4,2.5,2.1],shower:[4.6,3.8,2.5,1.9]};
 const rect=([x,y,w,h],f)=>'<rect x="'+x+'" y="'+(9.73-y-h)+'" width="'+w+'" height="'+h+'" fill="'+f+'"/>';
 const yard=!big&&outside(state.room);
 let markup='<svg viewBox="'+(big?'-1 -3 22 15.9':yard?'-6 -11 40 28':'-.22 -.2 16.7 11.7')+'">';
 if(yard)markup+='<polygon fill="#88977744" stroke="#f9f3e7aa" stroke-width=".2" points="'+limits.bounds.map(([x,y])=>x+','+(9.73-y)).join(' ')+'"/>';
 markup+=rect([.05,.1,16,9.5],'#ffffff11');
 if(fill[state.room])markup+=rect(fill[state.room],'#f4c38e55');
 if(big||yard)markup+=rect([16.25,1.7,3.27,4.88],'#eec8a32e');
 for(const [x,y,x1,y1] of limits.boxes)if(x1-x>.35&&y1-y>.33)markup+=rect([x,y,x1-x,y1-y],'#ffffff12');
 for(const [x,y,x1,y1] of walls)markup+=rect([x,y,x1-x,y1-y],'#f9f3e7d4');
 if(!big)markup+='<g class="pointer"><path fill="#f3c58a60" d="M0 0 -1.5 -1.8 Q0 -2.7 1.5 -1.8Z"/><circle r=".47" fill="#f3ad60" stroke="white" stroke-width=".14"/></g>';
 else order.forEach((k,i)=>{
  let [x,y]=points[k];
  if(k==='front'){x=8;y=-2.05}if(k==='garden'){x=13;y=11.2}
  const hot=k===state.room;
  markup+='<g data-id="'+k+'" transform="translate('+x+' '+(9.73-y)+')"><title>'+points[k][5]+'</title><circle r=".54" fill="'+(hot?'#ffbd77':'#e3dbcd')+'"/><text font-size=".46" font-weight="600" pointer-events="none" text-anchor="middle" fill="#27251f" y=".16">'+pad(i+1)+'</text></g>';
 });
 return markup+'</svg>'
}
function show(type){
 resetInput();lightToggle(false);
 const p=$('#panel');p.className=type;
 $('#head h2').textContent={plan:'План дома',grid:'Все ракурсы',help:'Управление'}[type];
 const list=order.map((k,i)=>'<button data-id="'+k+'" aria-current="'+(state.room===k)+'">'+(type==='grid'?'<img alt="" src="assets/preview/'+k+'.webp">':'<b>'+pad(i+1)+'</b>')+points[k][5]+'</button>').join('');
 if(type==='help')p.innerHTML=[
 [touch?'Свайп':'Мышь','Потяните изображение, чтобы осмотреться.'],
 [touch?'Джойстик':'W A S D','В режиме прогулки двигайтесь в любую сторону. Двери открываются при приближении.'],
 [touch?'Стрелки':'← и →','Перейдите к соседнему ракурсу. Нажмите на план, чтобы выбрать комнату.'],
 ['Панорама','Посмотрите круговой рендер с ближайшей точки. Для приближения используйте '+(touch?'два пальца.':'колесо мыши.')],
 ['Свет','Значок солнца или луны переключает время суток.']
 ].map(([k,t])=>'<p><b>'+k+'</b><span>'+t+'</span></p>').join('');
 else p.innerHTML=type==='plan'?mapSVG(true)+'<div>'+list+'</div>':list;
 p.querySelectorAll('[data-id]').forEach(n=>n.onclick=()=>jump(n.dataset.id));
 modal.showModal();
}
function lightToggle(on){lightmenu.hidden=!on;$('#light').setAttribute('aria-expanded',on)}
function bind(){
 $('#light').onclick=()=>lightToggle(lightmenu.hidden);
 document.addEventListener('pointerdown',e=>{if(!e.target.closest('#lightmenu,#light'))lightToggle(false)});
 $('#walk').onclick=()=>{if(state.pano)jump(state.room,false,state.mode,true)};
 $('#pano').onclick=()=>{if(!state.pano)jump(state.room,true,state.mode,false)};
 $('#prev').onclick=()=>jump(step(-1));$('#next').onclick=()=>jump(step(1));
 $('#map').onclick=()=>show('plan');$('#grid').onclick=()=>show('grid');$('#help').onclick=()=>show('help');
 $('#head button').onclick=()=>modal.close();
 modal.onclick=e=>{if(e.target===modal){const r=modal.getBoundingClientRect();if(e.clientX<r.left||e.clientX>r.right||e.clientY<r.top||e.clientY>r.bottom)modal.close()}};
 if(!document.fullscreenEnabled)$('#full').style.display='none';
 $('#full').onclick=async()=>{try{if(document.fullscreenElement)await document.exitFullscreen();else await document.documentElement.requestFullscreen()}catch{announce('Полный экран недоступен',2000)}};
 document.onfullscreenchange=()=>{$('#full').innerHTML=icon(document.fullscreenElement?'shrink':'expand');$('#full').title=document.fullscreenElement?'Свернуть':'На весь экран'};
 window.addEventListener('resize',()=>{world.resize();sync();wake()});
 window.addEventListener('blur',resetInput);
 window.addEventListener('keydown',e=>{
   if(e.key==='Escape')lightToggle(false);
   if(modal.open||busy||e.ctrlKey||e.altKey||e.metaKey)return;
   if(e.code==='ArrowRight'||e.code==='ArrowLeft'){if(!e.repeat)jump(step(e.code==='ArrowRight'?1:-1));return}
   if(e.code==='KeyM')show('plan');
   if(state.pano)return;
   if(/^Key[WASD]$|^Shift|^Arrow(Up|Down)$/.test(e.code)){keys.add(e.code);wake();$('#hint').classList.add('off');e.preventDefault()}
 });
 window.addEventListener('keyup',e=>keys.delete(e.code));
 const pointers=new Map();
 function distance(){const [a,b]=pointers.values();return Math.hypot(a[0]-b[0],a[1]-b[1])}
 canvas.onpointerdown=e=>{
   if(e.button!==0||busy)return;
   canvas.setPointerCapture(e.pointerId);pointers.set(e.pointerId,[e.clientX,e.clientY]);$('#hint').classList.add('off')
 };
 canvas.onpointermove=e=>{
   const p=pointers.get(e.pointerId);
   if(!p||busy)return;
   const d=pointers.size===2?distance():0;
   const dy=e.clientY-p[1],dx=e.clientX-p[0];pointers.set(e.pointerId,[e.clientX,e.clientY]);
   if(d>0)state.zoom=clamp(state.zoom*distance()/d,.86,2.4);
   else{
     const f=(touch?.19:.136)/state.zoom;
     state.yaw-=dx*f;state.pitch=clamp(state.pitch+dy*f,-86,86)
   }
   wake();
 };
 canvas.onpointerup=canvas.onlostpointercapture=canvas.onpointercancel=e=>pointers.delete(e.pointerId);
 canvas.onwheel=e=>{e.preventDefault();state.zoom=clamp(state.zoom*Math.exp(-e.deltaY*.0012),.86,2.4);wake()};
 stick.onpointerdown=e=>{stickPointer=e.pointerId;stick.setPointerCapture(e.pointerId);stick.onpointermove(e)};
 stick.onpointermove=e=>{
   if(e.pointerId!==stickPointer)return;
   const b=stick.getBoundingClientRect(),x=e.clientX-b.x-b.width/2,y=e.clientY-b.y-b.height/2;
   const s=Math.max(1,Math.hypot(x,y)/32);
   stickX=x/s/32;stickY=-y/s/32;
   stick.firstElementChild.style.transform='translate('+x/s+'px,'+y/s+'px)';wake();
 };
 stick.onpointerup=stick.onlostpointercapture=stick.onpointercancel=resetInput;
}
function wake(){if(active&&!scheduled){scheduled=true;requestAnimationFrame(frame)}}
function frame(t){
 scheduled=false;
 if(busy||document.hidden){last=0;return}
 const dt=clamp((t-last)/1000,.002,.055);
 let again=false;
 if(!state.pano){
  doors.forEach(([a,b,vertical,width,angle,id],i)=>{
    const longitudinal=vertical?Math.abs(state.x-a):Math.abs(state.y-b);
    const across=vertical?Math.abs(state.y-b):Math.abs(state.x-a);
    const nearDoor=longitudinal<1.46&&across<width*.5+.32;
    if(longitudinal<2.1&&across<width*.5+.53){
       const target=id==='front'?'roof':id;
       if(!world.loading.has(target))request(target);
    }
    if(nearDoor)doorHold[i]=t+720;
    const goal=t<doorHold[i]&&world.rooms.has(id==='front'?'roof':id)?1:0;
    if(angles[i]!==goal){angles[i]=clamp(angles[i]+(goal?1:-1)*dt*2.15,0,1);again=true}
    if(doorHold[i]>t&&!nearDoor)again=true;
  });
  const a=state.yaw*rads;
  let f=stickY+(keys.has('KeyW')||keys.has('ArrowUp')?1:0)-(keys.has('KeyS')||keys.has('ArrowDown')?1:0);
  let right=stickX+Number(keys.has('KeyD'))-Number(keys.has('KeyA'));
  if(f||right){
   const amount=(keys.has('ShiftLeft')?3.5:outside(state.room)?2.4:1.55)*dt/Math.max(1,Math.hypot(f,right));
   const dx=(f*Math.sin(a)+right*Math.cos(a))*amount,dy=(f*Math.cos(a)-right*Math.sin(a))*amount;
   for(let i=0;i<3;i++){
     if(safe.free(state.x+dx/3,state.y,angles))state.x+=dx/3;
     if(safe.free(state.x,state.y+dy/3,angles))state.y+=dy/3;
   }
   const id=zone(state.x,state.y);
   if(id!==state.room){state.room=id;sync();prefetch()}
   again=true
  }
  const goal=height(state.x,state.y)+1.56;
  if(Math.abs(state.h-goal)>.002){state.h+=(goal-state.h)*Math.min(1,dt*11);again=true}
 }
 marker();
 world.draw(state,angles);
 if(last&&t-last<100&&t-last>3){
    total+=t-last;moving++;
    if(moving===48){
      const ms=total/moving,q=world.quality;
      world.quality=clamp(q*(ms>32?.83:ms<19?1.09:1),.68,touch?1.45:1.75);
      if(world.quality!==q){world.resize();again=true}
      moving=total=0
    }
 }
 last=t;if(again)wake();
}
async function main(){
 [points,limits]=await Promise.all([data('points'),data('limits')]);
 safe=nav(limits);world=new World(canvas,wake);
 const params=new URLSearchParams(location.search);
 const id=order.includes(params.get('room'))?params.get('room'):'living';
 const mode=Object.hasOwn(modes,params.get('light'))?params.get('light'):'gold';
 await jump(id,params.has('pano'),mode);
 bind();document.addEventListener('visibilitychange',()=>{resetInput();wake()});
 document.body.classList.add('ready');hint();
 if(params.has("bench"))(await import("./benchmark.js")).test(world,points,state,angles);
}
main().catch(e=>{console.error(e);$('#start small').textContent='Не удалось открыть тур. '+e.message});
