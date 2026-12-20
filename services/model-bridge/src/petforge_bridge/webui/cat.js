import {at,brush,ink,gold,milk,teal} from './pixel.js';

const ginger='#ff9944', sun='#ffc665', toast='#b74736', flame='#ed6931';
const cream='#fff0c8', shade='#eda876', scarf='#168c91', shadow='#20536b';

function tail(c,swish) {
  const {oval,r,line}=brush(c);
  const points=[[-13,-8,7],[-21,-8,7],[-27,-11,7],[-31,-16,7],[-32,-22,7],
    [-31+swish,-27,7],[-27+swish,-30,7],[-23+swish,-29,6]];
  for(const [x,y,a] of points) oval(x,y,a+2,a+2,ink);
  for(const [x,y,a] of points) oval(x,y,a,a,toast);
  for(const [x,y,a] of points) oval(x-1,y-1,a-1,a-1,ginger);
  line(-37,-16,-28,-19,flame,3);
  line(-37,-24,-28,-21,flame,3);
  oval(-26+swish,-30,7,6,shade);
  oval(-25+swish,-31,6,5,cream);
  r(-35+swish,-30,3,4,sun);
  r(-32+swish,-33,3,3,sun);
}

function body(c,step,asleep) {
  const {oval,r,poly,line}=brush(c);
  oval(-2,-10,19,11,ink);
  oval(-2,-10,17,9,ginger);
  oval(2,-9,10,7,cream);
  for(const x of [-14,0,14]) {
    const y=x===0?-3-step:-4+step;
    oval(x,y,7,5,ink);
    oval(x,y-1,5,4,shade);
    oval(x,y-1,5,3,cream);
    r(x+1,y,1,2,shade); r(x+4,y,1,2,shade);
  }
  // 飘带与铃铛随呼吸独立摆动。
  poly([[-8,-19],[-23,-19+step],[-35,-13-step],[-29,-12],[-31,-7],[-15,-10],[0,-15]],ink);
  poly([[-8,-17],[-22,-17+step],[-30,-14-step],[-25,-13],[-28,-10],[-13,-12]],scarf);
  line(-25,-15+step,-16,-17,teal,2);
  oval(2,-15,19,7,ink); oval(2,-16,17,6,shadow);
  oval(2,-17,16,5,scarf); line(-10,-15,2,-13,teal,2);
  const x=asleep?9:5;
  oval(x,-10,5,5,ink); oval(x,-10,4,4,'#d98026');
  oval(x,-11,4,3,gold);
  r(x-2,-13,3,2,milk); r(x-1,-9,3,1,toast); r(x,-8,1,2,toast);
}

function ear(c) {
  const {poly,line}=brush(c);
  poly([[-1,3],[1,-13],[3,-16],[6,-16],[17,-5],[16,4]],ink);
  poly([[1,2],[3,-12],[5,-14],[15,-4],[13,4]],ginger);
  poly([[4,1],[5,-10],[13,-2],[8,4]],toast);
  poly([[5,1],[6,-8],[12,-1],[9,3]],'#ff9890');
  line(3,-9,5,-13,sun);
}

function face(c,sleep,hit,angry) {
  const {r,oval,line,poly,dot}=brush(c);
  at(c,-21,-11,()=>ear(c));
  at(c,21,-11,()=>ear(c),1,true);
  oval(0,-2,23,16,ink);
  oval(0,2,24,12,ink);
  oval(0,1,22,12,shade);
  oval(0,-3,21,13,ginger);
  oval(-3,-6,16,9,sun);
  oval(-3,-5,18,8,ginger);
  // 三根额纹、两片奶油色脸颊和不对称耳尖。
  poly([[-10,-14],[-6,-15],[-4,-9]],flame);
  poly([[-3,-16],[2,-16],[0,-8]],flame);
  poly([[5,-15],[9,-14],[6,-9]],flame);
  oval(11,-3,9,10,cream);
  oval(2,5,17,8,cream);
  oval(-12,4,10,6,cream);
  r(-20,-4,6,2,flame);r(-21,-1,5,2,flame);
  r(-22,2,5,2,shade);r(18,0,4,2,shade);
  for(const x of [-6,12]){
    if(sleep||hit){
      line(x-4,-2,x-2,0,ink,2); r(x-2,0,5,2,ink);
      line(x+2,0,x+3,-2,ink,2);
    }else{
      oval(x,-2,3,4,ink);r(x-1,-5,2,2,'#fffbea');
      r(x,-1,2,2,angry?gold:'#618899');
      if(angry) line(x-4,-7,x+3,-5,ink,2);
    }
    r(x-4,4,6,2,'#ff9a87'); r(x-3,3,4,1,'#ff9a87');
  }
  r(2,2,4,2,'#6d3543');r(3,4,2,1,ink);
  r(1,5,2,1,ink);r(5,5,2,1,ink);
  r(-1,4,2,1,ink);r(7,4,2,1,ink);
  if(angry){oval(4,6,3,2,ink);r(2,6,5,2,'#fc7971');}
  line(-23,2,-17,3,ink);line(-23,7,-16,6,ink);
  line(20,3,25,2,ink);line(20,6,25,7,ink);
  if(hit) dot(-18,6,1,'#8ce5ff');
}

export function cat(c,t,{sleep=false,hit=false,angry=false}={}) {
  const {r,star}=brush(c);
  const breath=Math.round(Math.sin(t*2.7)), swish=Math.round(Math.sin(t*3)*2);
  tail(c,swish);
  body(c,angry?2:breath,sleep);
  at(c,3+(angry?4:0),-29+breath+(sleep?5:0),()=>face(c,sleep||t%4<.13,hit,angry));
  if(sleep){
    for(let i=0;i<3;i++){
      const x=26+i*6,y=-51-i*7+Math.round(1.6*Math.sin(t*2+i));
      r(x,y,5+i,1,'#ffe2a0');r(x,y+5,5+i,1,'#ffe2a0');
      for(let j=1;j<=4;j++)r(x+4-j,y+j,2,1,'#fff4da');
    }
  }
  if(angry)star(6,-11,milk,3);
}
