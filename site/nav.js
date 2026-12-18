// Coordinates in metres as in the Blender survey. Three.js uses (x, height, -y).
export const order=['living','dining','hall','sand','sage','clay','bath','shower','garage','front','deck','garden'];
export const doors=[
 [7.93,.16,0,1,-88,'front'],[6.54,2.56,0,.70,90,'bath'],[4.445,3.204,1,1,90,'garage'],
 [6.55,5.82,0,.7,90,'shower'],[7.71,5.82,0,.9,-90,'sand'],[8.95,5.82,0,.9,90,'sage'],[14.94,5.83,0,.9,-90,'clay']
];
export const walls=[
 [0,0,7.43,.414],[8.43,0,16.254,.414],[0,.414,.39,9.73],[.39,9.314,16.25,9.73],[15.83,.414,16.25,9.314],
 [4.28,.414,4.61,2.704],[4.28,3.704,4.61,9.314],[4.61,.414,4.67,2.494],[6.99,.414,7.15,2.494],
 [4.61,2.494,6.19,2.634],[6.89,2.494,7.15,2.634],[4.61,3.764,7.16,3.904],[6.98,3.904,7.16,5.714],
 [9.19,.414,9.37,4.524],[4.61,5.714,6.2,5.934],[6.9,5.714,7.26,5.934],[8.16,5.714,8.5,5.934],
 [9.4,5.714,14.49,5.944],[15.39,5.714,15.83,5.944],[8.25,5.934,8.43,9.314],[12.09,5.934,12.22,9.314],
 [6.49,-1.50,6.89,0],[9.21,-1.5,9.61,0]
];
export function zone(x,y){
 if(x<0||x>16.25||y<0||y>9.73)return y<0?'front':(x>16&&y<8?'deck':'garden');
 if(x<4.445)return 'garage';
 if(y>5.825)return x<8.34?'sand':x<12.15?'sage':'clay';
 if(x<7.06&&y<2.564)return 'bath';
 if(x<7.06&&y>3.83)return 'shower';
 return x<9.3?'hall':x<12.92?'living':'dining';
}
export const outside=z=>['front','deck','garden'].includes(z);
export function height(x,y){
 if(x>=0&&x<16.25&&y>=.1&&y<9.73)return x<4.45?-.15:0;
 if(x>=6.49&&x<=9.62&&y<.1&&y>-1.9)return y>=-1.49?-.18:-.298;
 if(x>16.2&&x<20.2&&y>1&&y<7.26){
  let d=Math.max(0,x-19.52,1.7-y,y-6.58);
  return d<=0?-.066:d<=.34?-.183:-.30;
 }
 if(x>.93&&x<3.75&&y<0&&y>-1.78)return -.15+y*.15;
 return -.43;
}
export function nav(limits){
 const boxes=walls.concat(limits.boxes);
 const near=(x,y,n)=>Math.hypot(x-doors[n][0],y-doors[n][1]);
 function free(x,y,angles){
   const r=.145;
   if(!limits.bounds.every(([a,b],i)=>{
     const [c,d]=limits.bounds[(i+1)%limits.bounds.length];
     return (c-a)*(y-b)-(d-b)*(x-a)>.20*Math.hypot(c-a,d-b)
   }))return false;
   for(const [a,b,c,d] of boxes)if(x>a-r&&x<c+r&&y>b-r&&y<d+r)return false;
   for(const [a,b,r] of limits.trees)if((x-a)**2+(y-b)**2<(r+.15)**2)return false;
   if(angles)for(let i=0;i<7;i++){
     if(angles[i]>.95)continue;
     const [a,b,vert,w]=doors[i];
     if(Math.abs(x-a)<(vert?.2:w/2)&&Math.abs(y-b)<(vert?w/2:.2))return false;
   }
   return true
 }
 return {near,free}
}
