import {at,brush,tile,gold,milk,teal} from './pixel.js';
import {landscape} from './landscape.js';
import {cat} from './cat.js';
import {enemy} from './enemies.js';

const cache=new Map();
const reduceMotion=matchMedia('(prefers-reduced-motion: reduce)');
let stage, world, lastFrame=0;

function effect(c,x,y,kind,progress,dir) {
  const {r,line,star}=brush(c);
  const color=kind==='heal'?teal:kind==='guard'?'#65daff':gold;
  const radius=8+progress*37;
  for(let i=0;i<13;i++){
    const a=i*2.4, xx=x+Math.cos(a)*radius, yy=y+Math.sin(a)*radius-progress*7;
    if(i%3)r(xx,yy,2,2,color);else star(xx,yy,milk,progress<.3?3:1);
  }
  if(progress<.42&&kind==='damage'){
    for(let j=0;j<4;j++)line(x-15*dir+j,y+15,x+18*dir,y-15+j,milk,2);
  }
}

function shield(c,x,y,t) {
  const {r,star}=brush(c);
  for(let i=0;i<128;i++){
    const a=i*Math.PI/64;
    const u=x+Math.cos(a)*40,v=y+Math.sin(a)*39;
    r(u,v,2,1,i%3?'#63e8ffb0':'#b6fff3');
    if(i%32===Math.floor(t*10)%32)star(u,v,milk);
  }
}

// 角色先在原始网格上画完，再做最近邻放大，避免轮廓落在半像素上。
const spriteSheet=tile(128,96);
function sprite(c,x,y,scale,draw) {
  const context=spriteSheet.getContext('2d');
  context.clearRect(0,0,128,96);
  at(context,64,88,()=>draw(context));
  c.drawImage(spriteSheet,Math.round(x-64*scale),Math.round(y-88*scale),
              Math.round(128*scale),Math.round(96*scale));
}

function actors(c,b,id,t,motion,width,y) {
  const {oval,star}=brush(c);
  const boss=id==='fox'||id==='lord';
  const size=width>500?1.40:width>360?1.22:1.1;
  const x1=Math.round(width*.245),x2=Math.round(width*.755);
  const p=Math.min(1,motion.age/(motion.ttl||1)),heroHit=motion.pet&&p<.65;
  const recoil=p<.65?Math.sin(12*p)*4:0;
  const charge=Math.sin(Math.min(1,p*2)*Math.PI)*Math.min(44,width/7);
  oval(x1,y,Math.round(36*size),6,'#1617349c');oval(x2,y,Math.round(33*size),6,'#1617349c');
  const lunge=motion.attack&&p<.5?charge:0;
  const leap=motion.attack&&p<.5?-charge*.3:0;
  const evadeShift=motion.dodge&&p<.6?Math.sin(Math.min(1,p*1.6)*Math.PI)*16:0;
  const x=x1+lunge-(heroHit?recoil:0)+evadeShift;
  const u=x2-(motion.move?charge:0)+(motion.foe?recoil:0);
  if(b.pet.guard>0)at(c,x,y-31*size,()=>shield(c,0,0,t),size);
  if(!b.pet.hp)c.globalAlpha=.55;
  sprite(c,x,y+leap,size,s=>cat(s,t,{hit:heroHit,sleep:Boolean(b.asleep)||!b.pet.hp,angry:lunge>2}));
  c.globalAlpha=b.foe.hp?1:.42;
  sprite(c,u,y,boss?size*1.06:size,s=>enemy(s,id,t,motion.foe&&p<.5,b.intent.threat));
  c.globalAlpha=1;
  if(p>.22&&p<.95){
    const f=(p-.22)/.73;
    if(motion.pet)effect(c,x1,y-28,'damage',f,-1);
    if(motion.foe)effect(c,x2,y-28,'damage',f,1);
    if(motion.heal)effect(c,x1,y-28,'heal',f,-1);
    if(motion.guard)effect(c,x1,y-28,'guard',f,-1);
  }
  if(b.burn_ticks)star(x2+13,y-53,'#ff9954',3);
}

function frame(now) {
  requestAnimationFrame(frame);
  if(!stage||!stage.canvas.isConnected||document.hidden||now-lastFrame<48)return;
  const {canvas,hero,id,b,theme,motion}=stage;
  const rect=canvas.getBoundingClientRect();
  if(!rect.width||!rect.height)return;
  lastFrame=now;
  const ratio=rect.width/rect.height;
  const width=hero?Math.round(Math.max(225,Math.min(720,ratio*300))):
       Math.round(Math.max(277,Math.min(650,ratio*177)));
  const h=Math.round(width/ratio);
  const key=[width,h,theme,hero].join(':');
  if(!world||world.key!==key||canvas.width!==width||canvas.height!==h) {
    canvas.width=width;
    canvas.height=h;
    if(!cache.has(key)){
      if(cache.size>6)cache.delete(cache.keys().next().value);
      cache.set(key,landscape(width,h,theme,hero));
    }
    world={...cache.get(key),key};
  }
  const c=canvas.getContext('2d');
  c.imageSmoothingEnabled=false;
  c.drawImage(world.surface,0,0);
  if(stage.freezeAt!==null)now=Math.min(now,stage.freezeAt);
  const t=reduceMotion.matches?0:now/1000;
  const {r,oval,star}=brush(c);
  if(hero){
    const mobile=ratio<1;
    const x=width*(mobile?.5:.74),scale=width>405?2:1;
    oval(width*(mobile?.5:.74),world.base,42*scale,6*scale,'#15173691');
    sprite(c,x,world.base,mobile?1.56:scale,s=>cat(s,t,{sleep:t%11<8}));
  }else{
    actors(c,b,id,t,{...motion,age:reduceMotion.matches?3000:now-motion.start},width,world.base);
  }
  for(let i=0;i<33;i++){
    const x=(i*117+6*Math.cos(i+t*.6)+width)%width;
    const y=h*.66+Math.sin(i*43+t*.56)*h*.24-i%11;
    if(i%6===1 && Math.sin(i+t*2)>.4)star(x,y,gold,1);
    else r(x,y,1,1,i%2?'#fff6bc':'#82fff0');
  }

}
requestAnimationFrame(frame);

let lastMotion={start:0,ttl:1};
export function showScene(canvas,state,events=[],paused=false,speed=1){
  if(!canvas){stage=null;return;}
  const hero=canvas.dataset.kind==='home';
  const b=state.battle;
  const seen=(k)=>events.some(e=>k.includes(e.kind));
  if(events.length){
    lastMotion={start:performance.now(),ttl:Math.max(200,690/speed),
      pet:events.some(e=>e.kind==='damage'&&e.amount>0),
      foe:seen(['hit','reflect','basic','burn_hit','wake_hit','dream_hit','break_back']),
      heal:seen(['heal','dream_heal']),guard:seen(['guard','echo_guard','wake_guard','sleep_guard','absorb']),
      attack:seen(['hit','basic','reflect','break_back','wake_hit','dream_hit']),
      move:seen(['move']),dodge:seen(['evade','dodge'])};
  }
  const theme=hero?0:b?.pet.hp<=b?.pet.max_hp*.3?2:[0,1,0,2][state.run.cleared]||0;
  const freezeAt=paused&&!hero
    ? (events.length ? lastMotion.start+lastMotion.ttl : stage?.freezeAt??performance.now())
    : null;
  stage={canvas,hero,b,id:state.enemy,theme,motion:lastMotion,freezeAt};
}

// 原创字标，以像素点阵构建多层描边和高光。
const letters={
 P:['111110','110011','110011','111110','110000','110000','110000'],
 e:['00000','00000','01110','11001','11111','11000','01111'],
 t:['0100','1100','1111','1100','1100','1100','0111'],
 F:['111111','110000','110000','111110','110000','110000','110000'],
 o:['00000','00000','01110','11011','11011','11011','01110'],
 r:['00000','00000','11011','11100','11000','11000','11000'],
 g:['00000','00000','01111','11011','11011','11011','01111','00011','11110']
};
export function mark(canvas){
  const c=canvas.getContext('2d');
  const {r,star}=brush(c);
  const bits=[];
  let x=6;
  [...'PetForge'].forEach((char,index)=>{
    const rows=letters[char];
    rows.forEach((line,y)=>[...line].forEach((v,k)=>{
      if(v==='1')bits.push([x+k*3,5+y*3,index<3]);
    }));
    x+=rows[0].length*3+3;
  });
  for(const [a,b] of bits)r(a-3,b-1,9,11,'#1a1636');
  for(const [a,b,w] of bits)r(a,b,3,6,w?'#ad7553':'#af3c31');
  for(const [a,b,w] of bits)r(a,b,3,3,w?(b<15?'#fffbe5':'#ffe5ac'):(b<15?'#ffde69':'#ffa13f'));
  star(x-3,4,'#ffcd51',3);star(2,24,milk,1);
}
