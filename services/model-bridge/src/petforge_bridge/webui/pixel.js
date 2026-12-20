// 只在整数像素上绘制，避免高分屏和缩放模糊轮廓。
export const ink = '#211930';
export const gold = '#ffd669';
export const milk = '#fff4c9';
export const teal = '#66e7d9';
export function random(seed) {
  let n = seed >>> 0;
  return () => {
    n = (Math.imul(n,1664525) + 1013904223) >>> 0;
    return n / 4294967296;
  };
}

export function brush(c) {
  const r = (x,y,w,h,color) => {
    c.fillStyle=color;
    c.fillRect(Math.round(x),Math.round(y),Math.round(w),Math.round(h));
  };
  function oval(x,y,a,b,color) {
    for(let j=-b;j<=b;j++){
      const i=Math.round(a*Math.sqrt(1-j*j/((b+.38)**2)));
      r(x-i,y+j,i*2+1,1,color);
    }
  }
  function poly(points,color) {
    const yy=points.map(p=>p[1]);
    for(let y=Math.min(...yy);y<Math.max(...yy);y++){
      const xx=[];
      for(let i=0;i<points.length;i++){
        const [x1,y1]=points[i], [x2,y2]=points[(i+1)%points.length];
        if((y1<=y && y2>y)||(y2<=y && y1>y)){
          xx.push(x1+(x2-x1)*(y-y1)/(y2-y1));
        }
      }
      xx.sort((a,b)=>a-b);
      for(let i=0;i<xx.length;i+=2) r(xx[i],y,Math.max(1,xx[i+1]-xx[i]),1,color);
    }
  }
  function line(x,y,u,v,color,w=1){
    const n=Math.max(Math.abs(u-x),Math.abs(v-y),1);
    for(let i=0;i<=n;i++) r(x+(u-x)*i/n,y+(v-y)*i/n,w,w,color);
  }
  function star(x,y,color,size=2){
    r(x-size,y,size*2+1,1,color);
    r(x,y-size,1,size*2+1,color);
    if(size>=3) r(x-1,y-1,3,3,color);
    r(x,y,1,1,milk);
  }
  function dot(x,y,radius,color){
    oval(x,y,radius,radius,color);
  }
  return {r,oval,poly,line,star,dot};
}

export function at(c,x,y,draw,scale=1,flip=false) {
  c.save();
  c.translate(Math.round(x),Math.round(y));
  c.scale(flip?-scale:scale,scale);
  draw();
  c.restore();
}

export function tile(w,h) {
  const s=document.createElement('canvas');
  s.width=w; s.height=h;
  return s;
}
