import {at,brush,ink,gold,milk,teal} from './pixel.js';

function eyes(c,y,gap,angry,hit) {
  const {r,line,oval}=brush(c);
  for(const side of [-1,1]){
    const x=gap*side-2;
    if(hit) {
      line(x-3*side,y-3,x+2*side,y,ink,2);
      line(x+2*side,y,x-3*side,y+3,ink,2);
    } else {
      oval(x,y,3,5,ink);
      r(x-2,y-3,2,3,milk);
      r(x-1,y+2,3,2,angry?'#ff874f':'#8374ab');
      if(angry)line(x-3*side,y-3,x+3*side,y-7,ink,2);
    }
  }
}

function sprout(c,t,hit) {
  const {r,line,poly,oval,dot,star}=brush(c);
  const bob=Math.round(Math.sin(t*3)*1.6);
  for(const x of [-9,9]){
    oval(x,-4,8,5,ink);
    oval(x,-4,6,3,'#906957');
    oval(x-1,-5,5,2,'#ffb568');
  }
  oval(0,-16,19,14,ink);
  oval(0,-16,17,12,'#d49b78');
  oval(-1,-16,15,11,milk);
  r(-12,-23,26,3,'#edbc8a');
  eyes(c,-16,7,false,hit);
  r(-4,-12,4,2,'#883c4b');r(-3,-10,2,1,'#fa8a85');
  r(-14,-12,5,2,'#ffa48a');r(8,-12,5,2,'#ffa48a');
  for(const s of [-1,1]){
    const x=s*17,y=-11+s*bob;
    oval(x,y,5,5,ink); oval(x,y,3,3,'#ffde95');
  }
  at(c,0,bob,()=>{
    // 蘑菇帽的暗面、菌褶和高光。
    oval(0,-28,29,8,ink); oval(0,-28,27,6,'#8b4146');
    for(let i=-20;i<=20;i+=5)line(i,-26,i+Math.sign(i)*3,-23,'#ffad79',2);
    oval(0,-36,25,16,ink);oval(0,-31,30,9,ink);
    oval(0,-36,23,14,'#ac3b54');oval(0,-32,28,8,'#c1394c');
    oval(-2,-38,20,12,'#f65443');oval(-4,-34,22,8,'#f65443');
    oval(-4,-40,15,8,'#ff7947');
    for(const [x,y,a] of [[-14,-39,5],[4,-41,6],[19,-33,4],[-1,-30,3],[-23,-31,2]]){
      oval(x,y+1,a,a-1,'#e05237'); oval(x,y,a,a-1,'#ffdf9a');
      oval(x-1,y-1,a-2,Math.max(0,a-3),milk);
    }
    poly([[2,-49],[-11,-53],[-14,-61],[-3,-60],[3,-55],[9,-62],[18,-63],[14,-53]],ink);
    poly([[2,-50],[-8,-54],[-11,-59],[-4,-58],[3,-53],[10,-60],[15,-61],[12,-55]],'#4fc07d');
    line(6,-54,12,-59,'#e0f77c',2);r(-7,-57,4,2,'#bcf476');
    star(-20,-44,'#fff4a0',2);
    dot(11,-31,1,'#ffbb64');
  });
}

function crab(c,t,hit,hot) {
  const {r,oval,line,poly}=brush(c);
  const red='#f46143', dark='#9b3341';
  for(const side of [-1,1]){
    for(let k=0;k<3;k++){
      const x=side*(12+9*k);
      line(x,-13,x+side*3,-4,ink,6);line(x+2,-12,x+side*3+1,-4,red,3);
      r(x,-3,7,3,ink);
    }
  }
  oval(0,-19,27,16,ink);oval(0,-19,25,14,dark);oval(0,-15,20,7,'#f4734c');
  poly([[-27,-21],[-21,-39],[-13,-40],[-5,-50],[12,-48],[24,-33],[28,-19]],ink);
  poly([[-24,-23],[-19,-37],[-10,-38],[-4,-47],[11,-45],[21,-32],[25,-22]],'#554465');
  poly([[-22,-26],[-19,-36],[-9,-36],[-4,-45],[9,-44],[0,-36],[-6,-26]],'#a197b8');
  poly([[4,-33],[11,-42],[19,-32],[10,-35],[14,-25]],'#716292');
  line(-3,-45,6,-44,'#edd1b2',2);eyes(c,-20,10,true,hit);
  for(const side of [-1,1]){
    at(c,side*29,-20+Math.round(Math.sin(t*3+side))-(hot?9:0),()=>{
      oval(1,0,13,11,ink);oval(1,0,11,9,dark);oval(3,-2,9,7,red);
      poly([[-10,-4],[-16,-15],[-8,-27],[-4,-15],[1,-12],[10,-21],[14,-9],[8,1]],ink);
      poly([[-8,-6],[-13,-15],[-9,-22],[-6,-13],[2,-9],[9,-17],[11,-9],[6,-2]],red);
      line(-11,-16,-8,-9,'#ffba68',2);
    },1,side>0);
  }
}

function fox(c,t,hit,boss) {
  const {oval,poly,line,r,star}=brush(c);
  for(let k=0;k<(boss?7:1);k++){
    const a=(k-2)*.32+.1*Math.sin(t*2+k);
    const x=27+Math.round(Math.cos(a)*15), y=-10-Math.round((Math.sin(a)+1)*26);
    poly([[8,-7],[x-20,y+9],[x-11,y+3],[x,y-8],[x+3,y+9],[x-5,y+21],[23,-4]],ink);
    poly([[11,-8],[x-16,y+11],[x-10,y+5],[x-2,y-3],[x,y+8],[x-8,y+19],[22,-6]],'#d34343');
    line(x-8,y+10,x-3,y+3,gold,3);
  }
  oval(4,-14,22,15,ink);oval(4,-15,20,12,'#ec7741');
  for(const side of [-1,1]){
    oval(side*10,-3,7,4,ink);oval(side*10,-4,5,2,milk);
  }
  at(c,-6,-27+Math.round(Math.sin(t*3)),()=>{
    for(const s of [-1,1]){
      poly([[0,-6],[s*21,-29],[s*23,3],[s*29,2],[s*16,13],[0,17]],ink);
      poly([[0,-3],[s*19,-23],[s*20,6],[s*24,5],[s*14,11],[0,15]],'#f6823a');
      poly([[s*10,-9],[s*17,-19],[s*17,-2]],'#993751');
    }
    oval(0,0,20,13,'#f6823a');oval(-1,7,15,7,milk);
    eyes(c,-1,9,true,hit);r(-6,5,5,2,ink);
    if(boss)star(0,-9,milk,3);
  });
}

function owl(c,t,hit,boss) {
  const {r,oval,line,poly,star}=brush(c);
  const trim=boss?'#f3a63f':'#868bc9';
  for(const s of [-1,1]){
    oval(s*8,-3,7,4,ink);r(s*8-4,-4,9,3,gold);
    oval(s*17,-16,10,14,ink);oval(s*17,-17,8,12,'#615485');
    line(s*21,-25,s*20,-14,trim,3);
  }
  oval(0,-18,17,16,ink);
  oval(0,-18,15,14,boss?'#783a4e':'#d7b891');
  for(let i=0;i<3;i++)r(-10,-8-4*i,20,2,trim);
  at(c,0,-31+Math.round(Math.sin(t*3)),()=>{
    oval(0,0,23,17,ink);oval(0,0,21,15,'#403861');
    for(const s of [-1,1]){
      oval(s*9,2,8,9,trim);oval(s*9,2,7,7,boss?'#8b3a47':milk);
      poly([[s*3,-7],[s*25,-24],[s*20,-2],[s*2,1]],ink);
      poly([[s*5,-7],[s*22,-19],[s*18,-4],[s*6,-1]],trim);
      line(s*9,-7,s*19,-15,milk,1);
    }
    eyes(c,3,9,true,hit);
    poly([[-4,6],[4,6],[0,12]],gold);
    star(0,-9,gold,3);
    if(boss){
      poly([[-4,-15],[-8,-30],[0,-37],[8,-30],[4,-15]],ink);
      poly([[-2,-15],[-5,-29],[0,-34],[5,-29],[2,-15]],gold);
      r(-19,-15,38,4,trim);r(-20,-14,40,1,milk);
    }
  });
}

function frog(c,t,hit) {
  const {oval,r,line}=brush(c);
  oval(0,-14,29,15,ink);oval(0,-15,27,13,'#349395');
  oval(-1,-12,18,11,'#8adfbd');
  at(c,-3,-25+Math.round(2*Math.sin(t*3)),()=>{
    for(const x of [-12,12]){
      oval(x,-7,11,12,ink);
      oval(x,-7,9,10,'#51c5b4');oval(x,-7,7,7,milk);
    }
    oval(0,3,21,10,'#52ceb9');
    eyes(c,-6,12,false,hit);r(-8,4,17,2,ink);
    line(-11,1,-8,4,ink,2);line(9,4,12,1,ink,2);
  });
  r(-8,-43,14,3,teal);
}

export function enemy(c,id,t,hit=false,hot=false) {
  if(id==='bud') return sprout(c,t,hit);
  if(id==='crab') return crab(c,t,hit,hot);
  if(id==='owl'||id==='lord') return owl(c,t,hit,id==='lord');
  if(id==='frog') return frog(c,t,hit);
  fox(c,t,hit,id==='fox');
}
