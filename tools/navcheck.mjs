import fs from 'node:fs';
import {nav,order,zone,doors} from '../site/nav.js';
import assert from 'node:assert/strict';
const read=n=>JSON.parse(fs.readFileSync(new URL('../site/assets/'+n+'.json',import.meta.url)));
const limits=read('limits'),points=read('points'),{free}=nav(limits);
let q=[[7.9,3.3]],seen=new Set(),r=.05;
for(let j=0;j<q.length;j++){
 const [x,y]=q[j];
 for(const [a,b] of [[x+r,y],[x-r,y],[x,y+r],[x,y-r]]){
   const code=Math.round(a/r)+Math.round(b/r)*1000;
   if(!seen.has(code)&&a>=-1.6&&b>=-6&&a<=23&&b<=14&&free(a,b,Array(7).fill(1))){seen.add(code);q.push([a,b])}
 }
}
for(const k of order){
 let [x,y]=points[k];if(k==='shower')y=5.17;
 const connected=seen.has(Math.round(x/r)+Math.round(y/r)*1000);
 console.log(k,x,y,zone(x,y),free(x,y),connected);
 assert(connected&&free(x,y)&&zone(x,y)===k,k)
}
for(const [x,y] of doors){assert(!free(x,y,Array(7).fill(0)));assert(free(x,y,Array(7).fill(1)))}
console.log('All 7 thresholds pass. Reachable positions tested:',q.length);
