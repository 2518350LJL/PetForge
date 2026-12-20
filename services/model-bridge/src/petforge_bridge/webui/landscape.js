import {at,brush,gold,milk,random,tile} from './pixel.js';

// 同一条山道的三种光照。天色只影响画面，结算不依赖渲染。
const skies=[
  ['#182151','#424690','#b276ae','#ffbb8c','#79629c','#494684','#293364','#182548','#11203a','#386278','#87d6ac'],
  ['#124670','#338bbc','#8ce0d5','#ffe5a4','#73abb9','#558e9e','#306679','#214768','#1b3451','#409995','#bded81'],
  ['#5b275e','#a73c68','#fa6859','#ffbf6b','#c2545e','#843550','#562d54','#392745','#231c39','#994d58','#f7a865']
];

function ridge(c,w,h,level,amp,color,light,rnd,near) {
  const {r,line}=brush(c);
  let lastY=level;
  const span=near?19:36;
  for(let x=-span;x<w+span;x+=span){
    const top=Math.round(level-amp*(rnd()-.32));
    for(let k=0;k<span;k++){
      const y=Math.round(lastY+(top-lastY)*k/span+rnd()*3);
      r(x+k,y,1,h-y,color);
      if(top>lastY && rnd()<.6)r(x+k,y,1,1+rnd()*4,light);
      if(near&&rnd()<.43){
        const m=Math.ceil(4+rnd()*14);
        line(x+k,y-m,x+k,y,color);
        for(let j=0;j<m;j+=3)r(x+k-j/5,y-m+j,1+j/2.5,3,color);
      }
    }
    lastY=top;
  }
}

function moon(c,x,y,a,theme){
  const {r,dot,oval,star}=brush(c);
  const glow=c.createRadialGradient(x,y,a*.8,x,y,a*2);
  glow.addColorStop(0,'#fff5b36b');glow.addColorStop(1,'#ffe3b000');
  r(x-2*a,y-2*a,a*4,a*4,glow);
  dot(x,y,a+2,'#ffe9b154');dot(x,y,a,'#ffdf98');dot(x,y-1,a-2,'#fff0b7');
  if(theme!==1) {
    for(const [dx,dy,size] of [[-.42,-.45,.2],[.51,.29,.24],[.26,.54,.12],[-.54,-.1,.08]]){
      dot(x+dx*a,y+dy*a,Math.round(a*size),'#ffe6a4');
    }
  }
  oval(x-a*.8,y+a*.3,Math.round(a*.58),1,'#ffe09c');
  star(x+a+7,y-5,milk,2);
}

function clouds(c,w,h,rnd,theme){
  const {r,oval}=brush(c);
  const base=theme===1?'#fff2cb':'#ffc5b7', light=theme===1?'#ffffe4':'#fedab5';
  for(let n=0;n<12;n++){
    const x=Math.round(rnd()*w),y=Math.round(h*(.23+rnd()*.37));
    const width=12+Math.round(rnd()*31);
    c.globalAlpha=theme===1?.81:.45;
    for(let k=0;k<4;k++){
      const dx=x+Math.floor(rnd()*width),dh=Math.ceil(rnd()*5);
      oval(dx,y-dh,13,dh+1,base);
      r(dx-3,y-2*dh,8,1,light);
    }
    r(x-width*.6,y,width*1.9,2,base);
    r(x+width,y+4,width*.85,1,light);
  }
  c.globalAlpha=1;
}

function pagoda(c,x,y,n,color) {
  const {poly,r,line}=brush(c);
  at(c,x,y,()=>{
    r(-6,-n*9,12,n*9+3,color);
    for(let i=0;i<n;i++){
      const w=15-i*2;
      const j=-i*9;
      for(let k=-4;k<=4;k+=4)r(k,j-5,2,4,'#ffb16b');
      poly([[-w,j-10],[-w+4,j-8],[-3,j-13],[3,j-13],[w-4,j-8],[w,j-10],[w-3,j-5],[-w+3,j-5]],color);
      line(-w+4,j-8,-3,j-13,'#c17c96');
      r(1-w,j-5,2,2,'#ffe3a3');
    }
    r(0,-n*9-10,1,13,color);
  });
}

function tree(c,h,rnd,palette,flip) {
  const {r,oval,poly,line}=brush(c);
  const dark=palette[8], mid=palette[7], light=palette[6];
  const y=Math.round(h*.52);
  poly([[0,0],[33,0],[11,y-35],[30,y+17],[20,y+35],[35,h],[0,h]],dark);
  poly([[3,y-12],[40,24],[87,0],[101,0],[48,31],[12,y+4]],dark);
  poly([[9,33],[66,43],[101,31],[68,48],[9,44]],dark);
  for(let i=0;i<66;i++){
    const x=Math.round(rnd()*105),dy=Math.round(rnd()*(x<42?58:29));
    const a=5+Math.round(rnd()*12),b=4+Math.round(rnd()*8);
    oval(x,dy,a,b,mid);r(x-a+3,dy+b,8,1,light);
    oval(x-4,dy-4,a,b,dark);
    r(x+6,dy+5,4,2,mid);
  }
  for(let i=0;i<11;i++){
    const x=Math.floor(rnd()*110),len=Math.floor(29+rnd()*35);
    line(x,13,x+Math.round(Math.sin(i)*3),len,mid);
    for(let j=24;j<len;j+=5)r(x+(j%2?0:-3),j,4,3,j%3?mid:light);
  }
  for(const [x,height] of [[35,65],[77,40]]){
    if(!flip&&x>70)continue;
    line(x,12,x,height,dark);
    r(x-5,height-2,11,3,dark);r(x-4,height+10,9,2,dark);
    oval(x,height+5,5,6,'#e0584b');r(x-3,height,6,10,'#ff9a54');
    r(x-1,height+1,2,8,'#ffe48d');
    line(x,height+12,x,height+17,'#f96b53');
    r(x-2,height+17,5,3,'#c74a4b');
  }
}

function ground(c,w,h,base,palette,rnd){
  const {r,oval,line}=brush(c);
  const edge=palette[9], glow=palette[10], darkest=palette[8];
  r(0,base-12,w,h-base+12,edge);
  r(0,base-6,w,3,glow);
  r(0,base-2,w,5,palette[7]);
  // 平台断砖，随景深变化的草与碎光。
  for(let i=0;i<5;i++){
    const y=base-2+i*5;
    for(let x=-18;x<w;){
      const span=Math.round(11+rnd()*34);
      r(x,y,span-1,4,i<2?palette[6]:palette[7]);
      r(x+1,y,span-5,1,edge);
      if(rnd()>.55)r(x+3,y+2,5,1,edge);
      x+=span;
    }
  }
  r(0,base+18,w,h-base,darkest);
  for(let i=0;i<w*.6;i++){
    const x=rnd()*w,y=base-5+rnd()*18;
    r(x,y,Math.round(rnd()*6),1,rnd()>.78?glow:edge);
  }
  for(let i=0;i<w*.9;i++){
    const x=Math.floor(rnd()*w),front=rnd()>.52,side=(x<w*.14||x>w*.86);
    const y=base+(front?20:-6)+Math.round(rnd()*4);
    const len=Math.round(2+rnd()*(side?23:6));
    const green=front?darkest:edge;
    line(x,y,x-3,y-len,green,2);
    line(x,y,x+5,y-len*.6,green,2);
    if(!front||side)r(x-3,y-len,2,2,rnd()>.8?glow:palette[9]);
    if(rnd()<.08 && side){
      oval(x,y-len,3,2,'#ee8785');r(x-1,y-len-1,2,2,milk);
    }
  }
}

export function landscape(w,h,theme,hero) {
  const surface=tile(w,h),c=surface.getContext('2d');
  const {r,star,oval}=brush(c);
  const pal=skies[theme],rnd=random(117+theme);
  const horizon=Math.round(h*.68),base=Math.round(h*(hero?.84:.83));
  const sunX=Math.round(w*(hero?.72:.5)),sunY=Math.round(h*.27);
  const grad=c.createLinearGradient(0,0,0,horizon);
  for(let i=0;i<4;i++)grad.addColorStop(i/3,pal[i]);
  r(0,0,w,h,grad);
  for(let i=0;i<w/3;i++){
    const x=rnd()*w,y=rnd()*h*.5;
    if(i%9===1)star(x,y,milk,1);else r(x,y,1,1,'#fff0dcac');
  }
  moon(c,sunX,sunY,Math.round(Math.min(h*.175,w*.105)),theme);
  clouds(c,w,h,rnd,theme);
  ridge(c,w,h,horizon-11,40,pal[4],pal[3],rnd,false);
  ridge(c,w,h,horizon-2,24,pal[5],pal[4],rnd,false);
  pagoda(c,Math.round(w*.39),horizon,3,pal[6]);
  pagoda(c,Math.round(w*.82),horizon-7,2,pal[6]);
  ridge(c,w,h,horizon+3,17,pal[6],pal[5],rnd,true);
  r(0,horizon,w,base-horizon,pal[5]);
  for(let y=horizon;y<base;y++){
    const len=(y-horizon)*.7+rnd()*27;
    r(sunX-len/2+rnd()*8,y,len,1,y%3===2?pal[3]:pal[4]);
    for(let k=0;k<10;k++) r(rnd()*w,y,rnd()*22,1,pal[4]);
  }
  for(const flip of [false,true]){
    at(c,flip?w:0,0,()=>{
      tree(c,h,rnd,pal,flip);
      for(let i=0;i<45;i++){
        const x=rnd()*w*.21,y=base-14-rnd()*15;
        oval(x,y+Math.floor(x/8),12,10,pal[7]);
        r(x-3,y-9+Math.floor(x/8),10,1,pal[9]);
      }
    },1,flip);
  }
  ground(c,w,h,base,pal,rnd);
  return {surface,base};
}
