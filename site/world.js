import * as T from 'three';
import {GLTFLoader} from './vendor/loaders/GLTFLoader.js';
import {KTX2Loader} from './vendor/loaders/KTX2Loader.js';
import {MeshoptDecoder} from './vendor/libs/meshopt_decoder.module.js';
import {outside,doors} from './nav.js';

const rad=Math.PI/180;
const sun={
 gold:[12.5,69,[1,.64,.34],[.39,.51,.73],1.00],
 day:[47,22,[1,.96,.93],[.44,.63,.94],.86],
 am:[19,155,[1,.80,.61],[.51,.63,.93],1],
 night:[1.2,-46,[.004,.012,.030],[.045,.079,.157],1.07]
}
const vertex=`
varying vec3 wp, wn, albedo;
varying vec2 chart;
void main(){
 vec4 local=vec4(position,1.);
 vec3 n=normal;
 #ifdef USE_INSTANCING
 local=instanceMatrix*local;
 n=mat3(instanceMatrix)*n;
 #endif
 wn=normalize(mat3(modelMatrix)*n);
 wp=(modelMatrix*local).xyz;
 chart=uv; albedo=color.rgb;
 gl_Position=projectionMatrix*viewMatrix*vec4(wp,1.);
}`;
const common=`
const float pi=3.14159265;
vec2 envuv(vec3 d){return vec2(.5+atan(d.x,-d.z)/(2.*pi),.5+asin(clamp(d.y,-1.,1.))/pi);}
`;
const fragment=common+`
uniform sampler2D lightmap, skyTex, insideTex, bathTex, hallTex, grain;
uniform vec3 sun, warmth, fill;
uniform float style, ev, exterior, night, isDoor;
varying vec3 wp, wn, albedo;
varying vec2 chart;
float noise2(vec2 xy){return texture2D(grain,xy/256.).r;}
vec3 tone(vec3 x){
 // Neutral photographic curve with a warm shoulder for sunlit plaster.
 x=max(x,vec3(0.));
 vec3 a=x*(2.51*x+.03)/(x*(2.43*x+.59)+.14);
 return mix(a,vec3(dot(a,vec3(.21,.72,.07))),.075);
}
void main(){
 vec3 n=normalize(wn); if(!gl_FrontFacing)n=-n;
 vec3 v=normalize(cameraPosition-wp), refl=reflect(-v,n);
 float fr=pow(1.-clamp(dot(n,v),0.,1.),4.);
 float sunlit=max(0.,dot(sun,n));
 vec3 amb=fill*(.45+.22*n.y)+warmth*sunlit*1.1;
 vec3 diff=exterior>.5 ? amb : mix(vec3(.32,.204,.124),vec3(.46,.395,.34),max(0.,n.y));
 float alpha=1.;
 vec3 base=albedo;
 vec3 A=abs(n);
 vec2 p=A.y>max(A.x,A.z)?wp.xz:vec2(A.x>A.z?wp.z:wp.x,wp.y);
 vec3 rw=texture2D(insideTex,envuv(refl)).rgb;
 vec3 rs=texture2D(skyTex,envuv(refl)).rgb;
 vec3 env=mix(rw,rs,exterior);
 bool baked=chart.x>.0001 && chart.y<.99999;
 if(baked){
   vec3 lm=texture2D(lightmap,chart).rgb;
   // Smooth compression blocks on plaster without blurring the cast shadow edges.
   if(style==5.||style==0.){
     vec2 offset=vec2(1.58/3072.,0.);
     vec3 nearLight=(texture2D(lightmap,chart+offset).rgb+texture2D(lightmap,chart-offset).rgb+
       texture2D(lightmap,chart+offset.yx).rgb+texture2D(lightmap,chart-offset.yx).rgb)*.25;
     lm=mix(lm,nearLight,.69*(1.-smoothstep(.032,.114,length(nearLight-lm))));
   }
   diff=max((exp2(7.*lm)-1.)/16.,vec3(.006,.005,.004));
 }
 if(night>.5&&style==5.&&(wp.z>-.12||wp.z< -9.60||wp.x<.1||wp.x>16.12))diff+=vec3(.014,.023,.042);
 if(isDoor>.5)diff=mix(vec3(.32,.215,.14),amb,exterior);
 float ng=noise2(p*175.)-.5;
 float ns=noise2(p*18.)-.5;
 float nn=noise2(p*540.)-.5;
 float gloss=.025;
 if(style==1. || style==2.){
    vec2 pl=style==1.?p:p.yx;
    pl.y+=.004*sin(pl.x*5.)+.007*sin(pl.x*2.7+pl.y*8.);
    float ring=noise2(pl*vec2(4.,105.))-.5;
    float pores=noise2(pl*vec2(16.,450.))-.5;
    base*=1.+.26*ring+.15*pores+.075*ng+.085*ns;
    gloss=.052;
 }else if(style==3.||style==12.){
    base*=1.+.27*ng+.14*nn;gloss=.009;
    diff=max(diff,vec3(.113,.072,.045));
    if(style==12.&&wp.y>.012){
       float edge=wp.x>15.34?A.x:A.z;
       float lit=(.36+.44*edge)*(.68+.32*smoothstep(0.,2.8,wp.y));
       diff=mix(vec3(.94,.74,.54)*lit*(1.-.52*night),clamp(diff,0.,1.2),.065);
    }
 }
 else if(style==4.){base*=1.+.09*ng+.05*ns+.11*nn+.085*sin(p.y*8.+ns*1.5);gloss=.048;}
 else if(style==5.){base*=1.+.045*ng+.022*ns+.035*nn;gloss=.007;}
 else if(style==6.){base*=1.+.55*ng+.51*nn+.32*ns+.19*(noise2(p*2.)-.5);gloss=0.;}
 else if(style==7.){gloss=.22;}
 else if(style==8.){gloss=0.;diff=vec3(3.1,2.1,1.15);}
 else if(style==9.){alpha=.16+.55*fr;}
 else if(style==11.){
    diff=fill*.58+warmth*(.23+.82*abs(dot(n,sun)))*(.47+.46*smoothstep(.15,2.5,wp.y));gloss=.006;
 }
 vec3 rgb=base*diff;
 float spec=pow(max(0.,dot(refl,sun)),style==7.?52.:20.);
 rgb+=gloss*(.20+fr*1.4)*env*env*(.2+min(1.,length(diff)));
 rgb+=gloss*spec*warmth*(exterior+.05);
 if(style==10.){
   vec3 localized=wp.z> -2.57?texture2D(bathTex,envuv(refl)).rgb:texture2D(hallTex,envuv(refl)).rgb;
   rgb=localized*localized*.7;
 }
 if(style==9.)rgb=mix(rw*rw,rs*rs,.59)*.91+vec3(.012,.025,.037);
 rgb=tone(rgb*ev*mix(.89,1.,exterior));
 gl_FragColor=vec4(rgb,alpha);
 #include <colorspace_fragment>
}`;
const codes={board:1,oak:2,cloth:3,stone:4,lime:5,lawn:6,metal:7,emit:8,glass:9,mirror:10,leaf:11,curtain:12,solid:0};
function noise(){
 let seed=137;
 const data=Uint8Array.from({length:65536},()=>((seed=Math.imul(seed,1664525)+1013904223>>>0)>>>24));
 const tex=new T.DataTexture(data,256,256,T.RedFormat);
 tex.generateMipmaps=true;tex.minFilter=T.LinearMipmapLinearFilter;tex.magFilter=T.LinearFilter;
 tex.wrapS=tex.wrapT=T.RepeatWrapping;tex.needsUpdate=true;return tex;
}
const isMobile=matchMedia('(pointer:coarse)').matches;
export class World{
 constructor(canvas,wake){
 this.wake=wake;
 this.renderer=new T.WebGLRenderer({canvas,antialias:!isMobile,powerPreference:'high-performance',alpha:false});
 this.quality=isMobile?1.35:1.55;
 this.camera=new T.PerspectiveCamera(67,1,.031,170);
 this.resize();
 this.gltf=new GLTFLoader().setMeshoptDecoder(MeshoptDecoder);
 this.kt=new KTX2Loader().setTranscoderPath('./vendor/libs/basis/').setWorkerLimit(1).detectSupport(this.renderer);
 this.tex=new T.TextureLoader();
 this.scene=new T.Scene();this.pano=new T.Scene();
 this.rooms=new Map();this.loading=new Map();this.mat=new Map();
 this.pivots=doors.map(()=>[]);this.vegetation=[];
 this.u={grain:{value:noise()},sun:{value:new T.Vector3()},warmth:{value:new T.Color()},fill:{value:new T.Color()},ev:{value:1},night:{value:0},skyTex:{value:null},bathTex:{value:null},hallTex:{value:null},insideTex:{value:null},lightmap:{value:null}};
 this.pTex={value:null};
 const vs='varying vec3 ray;void main(){ray=position;gl_Position=projectionMatrix*vec4(mat3(viewMatrix)*position,1.);}';
 const sphere=new T.SphereGeometry(110,48,30);
 const sky=new T.Mesh(sphere,new T.ShaderMaterial({vertexShader:vs,uniforms:this.u,side:T.BackSide,depthWrite:false,fragmentShader:common+`
 uniform sampler2D skyTex;
 varying vec3 ray;
 void main(){
   // Reproject the distant grove on a 34 m sphere and the meadow on a plane.
   vec3 d=normalize(ray);
   vec3 origin=cameraPosition-vec3(12.,1.36,-6.);
   float b=dot(origin,d);
   float farHit=sqrt(max(0.,b*b+1156.-dot(origin,origin)))-b;
   float ground=(cameraPosition.y+.461)/max(.0001,-d.y);
   vec3 hit=origin+d*min(ground,farHit);
   vec3 look=normalize(mix(normalize(hit),d,smoothstep(.33,.86,d.y)));
   vec3 c=texture2D(skyTex,envuv(look)).rgb;
   gl_FragColor=vec4(c,1.);
 }`}));
 sky.renderOrder=-10;sky.frustumCulled=false;this.scene.add(sky);
 const pano=new T.Mesh(sphere,new T.ShaderMaterial({vertexShader:vs,uniforms:{picture:this.pTex},side:T.BackSide,fragmentShader:common+`
 uniform sampler2D picture;varying vec3 ray;
 void main(){gl_FragColor=texture2D(picture,envuv(normalize(ray)));}`}));
 pano.frustumCulled=false;this.pano.add(pano);
 }
 resize(){
 const w=innerWidth,h=innerHeight;
 this.renderer.setPixelRatio(Math.min(devicePixelRatio*this.quality, this.quality,Math.sqrt(2950000/(w*h))));
 this.renderer.setSize(w,h,false);
 this.camera.aspect=w/h;
 this.camera.fov=w<h?82:Math.min(76,2*Math.atan(Math.tan(49*rad)*h/w)/rad);
 this.camera.updateProjectionMatrix()
 }
 shader(kind,ext,door){
 const id=kind+'-'+ext+'-'+door;
 if(!this.mat.has(id))this.mat.set(id,new T.ShaderMaterial({
  uniforms:{...this.u,style:{value:codes[kind]||0},exterior:{value:+ext},isDoor:{value:+door}},
  vertexShader:vertex,fragmentShader:fragment,side:T.DoubleSide,vertexColors:true,
  depthWrite:kind!='glass',transparent:kind=='glass',forceSinglePass:true
 }));
 return this.mat.get(id);
 }
 load(id){
 if(!this.loading.has(id)){
 const loading=this.gltf.loadAsync('./assets/models/'+id+'.glb').then(({scene})=>{
   const ext=['plants','yard','roof'].includes(id);
   scene.traverse(o=>{
     if(!o.isMesh)return;
     const kind=o.name==="base-cloth"?"curtain":o.material.name.slice(4),door=o.name.startsWith('door');
     const geom=o.geometry;
     if(!geom.attributes.uv)geom.setAttribute('uv',new T.BufferAttribute(new Float32Array(2*geom.attributes.position.count),2));
     o.material=this.shader(kind,ext,door);
     if(door)this.pivots[Number(o.name[4])-1].push(o);
     if(o.isInstancedMesh){
        const full=o.instanceMatrix.array.slice();
        const pack={full,o,near:0};
        this.vegetation.push(pack);
        // Keep a second lower-density drawing for distant planting.
        if(geom.index){
          const far=geom.clone(),idx=geom.index.array,coarse=[];
          for(let j=0;j<idx.length;j+=6)coarse.push(idx[j],idx[j+1],idx[j+2]);
          far.setIndex(coarse);
          pack.far=new T.InstancedMesh(far,o.material,o.count);pack.far.frustumCulled=false;
        }
        o.frustumCulled=false;
     }
   });
   if(id==='plants')for(const v of this.vegetation)if(v.far)scene.add(v.far);
   this.scene.add(scene);this.rooms.set(id,scene);this.wake();return scene
 }).catch(e=>{this.loading.delete(id);throw e});
 this.loading.set(id,loading)
 }
 return this.loading.get(id);
 }
 async prepare(id){
 const ins=!outside(id),target=id=='dining'?'living':id;
 const set=['base','yard',...(ins?['hall',target]:['roof','plants','hall'])];
 if(target=='hall'||!ins)set.push('living');
 await Promise.all(set.map(k=>this.load(k)));
 }
 async light(which){
 if(this.current===which)return;
 const token=this.lightToken=Symbol();
 const fallback=async()=>{
   const t=await this.tex.loadAsync('./assets/light/'+which+'.webp');
   t.flipY=false;t.generateMipmaps=false;t.minFilter=T.LinearFilter;return t
 };
 const env=id=>this.tex.loadAsync('./assets/pano/'+which+'-'+id+'-env.webp');
 const [map,sky,room,bath,hall]=await Promise.all([
   new URLSearchParams(location.search).has('webp')?fallback():this.kt.loadAsync('./assets/light/'+which+'.ktx2').catch(fallback),
   env('front'),env('living'),env('bath'),env('hall')]);
 if(this.lightToken!==token){for(const t of [map,sky,room,bath,hall])t.dispose();return}
 for(const t of [sky,room,bath,hall]){
   t.wrapS=T.RepeatWrapping;t.generateMipmaps=false;t.minFilter=T.LinearFilter;t.needsUpdate=true
 }
 map.colorSpace=T.NoColorSpace;map.minFilter=T.LinearFilter;map.magFilter=T.LinearFilter;map.needsUpdate=true;
 const u=this.u;
 for(const [k,v] of [['skyTex',sky],['hallTex',hall],['bathTex',bath],['insideTex',room],['lightmap',map]]){u[k].value?.dispose();u[k].value=v}
 const [h,z,w,f,e]=sun[which];
 u.sun.value.set(Math.sin(z*rad)*Math.cos(h*rad),Math.sin(h*rad),Math.cos(z*rad)*Math.cos(h*rad));
 u.warmth.value.fromArray(w);u.fill.value.fromArray(f);u.ev.value=e;u.night.value=+(which==='night');
 this.current=which;this.wake()
 }
 async panorama(which,id){
 const key=which+'-'+id;
 if(this.photo===key)return;
 const token=this.photoToken=Symbol();
 const t=await this.tex.loadAsync('./assets/pano/'+key+'.webp');
 if(this.photoToken!==token){t.dispose();return}
 t.wrapS=T.RepeatWrapping;t.generateMipmaps=false;t.minFilter=T.LinearFilter;
 this.pTex.value?.dispose();this.pTex.value=t;this.photo=key;this.wake()
 }
 visibility(z,x,y,angles){
   const out=outside(z);
   const visible=new Set(['base','yard','plants','hall',z]);
   if(out)visible.add('roof');
   if(z==='shower'||z==='garage')visible.delete('plants');
   if(out||['hall','living','dining','clay'].includes(z))visible.add('living');
   if(z==='hall'||out||z==='living'||z==='dining'){
     doors.forEach((v,i)=>{if(angles[i]>.02||out&&v[5]!=='front'&&(y>9||v[5]==='bath'&&y<0))visible.add(v[5])});
   }
   for(const [key,room] of this.rooms)room.visible=visible.has(key);
   for(let i=0;i<angles.length;i++)for(const mesh of this.pivots[i])mesh.rotation.y=angles[i]*doors[i][4]*rad;
   if(!this.center||this.wasOutside!==out||Math.hypot(x-this.center[0],y-this.center[1])>.8||!this.hasGarden&&this.vegetation.length){
    this.hasGarden=!!this.vegetation.length;this.center=[x,y];this.wasOutside=out;
    const radius=out?(isMobile?9:14):6;
    for(const {full,o,far} of this.vegetation){
       let a=0,b=0;
       for(let j=0;j<full.length;j+=16){
         const dist=Math.hypot(full[j+12]-x,full[j+14]+y);
         if(dist>(out?42:25))continue;
         if(far&&dist>radius)far.instanceMatrix.array.set(full.subarray(j,j+16),16*b++);
         else o.instanceMatrix.array.set(full.subarray(j,j+16),16*a++);
       }
       o.count=a;o.instanceMatrix.needsUpdate=true;
       if(far){far.count=b;far.instanceMatrix.needsUpdate=true}
    }
   }
 }
 draw(state,angles){
  const {x,y,h,yaw,pitch,pano,zoom,room}=state;
  const cam=this.camera;
  cam.position.set(x,h,-y);cam.rotation.set(pitch*rad,-yaw*rad,0,'YXZ');
  if(cam.zoom!==zoom){cam.zoom=zoom;cam.updateProjectionMatrix()}
  if(!pano)this.visibility(room,x,y,angles);
  this.renderer.render(pano?this.pano:this.scene,cam)
 }
}
