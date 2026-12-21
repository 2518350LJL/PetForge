import {playOpening} from './opening.js';
import {mark,showScene} from './scene.js';
import {btn,esc,icon,pack} from './common.js';
import {board,controls,logView,visibleCards} from './battle.js';
import {camp,campAction,collection,restoreControls,trackInput,updateCamp} from './workshop.js';

const root=document.querySelector('#game'), dialog=document.querySelector('#dialog');
let state,nonce,timer,noticeTimer,busy=false,epoch=0,voice;
const ui={
  paused:false,speed:1,pick:null,preview:null,hits:[],dense:false,warn:false,warning:'',
  sound:localStorage.getItem('pf-audio')!=='off'
};
function notice(text) {
  const target=document.getElementById('toast');
  if(dialog.open){
    const message=dialog.querySelector('.inline-error')||document.createElement('div');
    message.className='inline-error';message.textContent=text;
    dialog.querySelector('.modal-head')?.after(message);
    return;
  }
  target.textContent=text;target.hidden=false;
  clearTimeout(noticeTimer);
  noticeTimer=setTimeout(()=>{target.hidden=true;},3400);
}
function chime(hz=520,length=.08,type='triangle',level=.06){
  if(!ui.sound||!voice)return;
  const wave=voice.createOscillator(),amp=voice.createGain(),now=voice.currentTime;
  wave.type=type;wave.frequency.setValueAtTime(hz,now);
  amp.gain.setValueAtTime(level,now);amp.gain.exponentialRampToValueAtTime(.0001,now+length);
  wave.connect(amp);amp.connect(voice.destination);wave.start();wave.stop(now+length);
}
function home(){
  return `<section class="home">
   <canvas class="panorama" data-kind="home" aria-label="夜色里的瞌睡猫"></canvas>
   <div class="home-shade"></div>
   <div class="home-top"><span>${icon('moon')} 雾隐山道</span>${soundButton()}</div>
   <div class="title-area">
    <h1 aria-label="PetForge 铸梦奇谭"><canvas id="logo" width="156" height="38"></canvas>
    <span class="subtitle">${icon('star')} 铸梦奇谭 ${icon('star')}</span></h1>
    <p>起个招名，教会瞌睡猫。<br>去试试这招能打到第几关。</p>
    ${restoreControls(state)}<div class="main-choices">
      ${btn('start',icon('play')+'开始冒险','primary hero-btn','aria-label="开始冒险"')}
      ${btn('library',icon('book')+'我的图鉴','ghost hero-btn')}
    </div>
   </div>
   <div class="home-bottom"><span>${icon('seed')} 单人冒险　·　四场战斗</span>
   <span>本机存档 <i class="led"></i></span></div>
  </section>`;
}
function soundButton(){
  const title=ui.sound?'关闭音效':'开启音效';
  return btn('sound',icon(ui.sound?'sound':'mute'),'icon-btn',`title="${title}" aria-label="${title}"`);
}
function header(s){
  const n=s.run.cleared,phase=s.run.phase;
  const trail=Array.from({length:s.run.length},(_,i)=>`<i class="${i<n?'done':i===n?'here':''}">${i===s.run.length-1?icon('fire'):i+1}</i>`).join('');
  return `<header class="topbar">
   <div class="brand">${icon('cat')}<span>Pet<b>Forge</b></span></div>
   <div class="journey"><strong>${phase==='camp'?'营地':phase==='end'?'结算':'第 '+(n+1)+' 战'}</strong>${trail}</div>
   <div class="utilities">${pack(s)}${btn('library',icon('book'),'icon-btn','aria-label="图鉴" title="图鉴"')}${soundButton()}</div>
  </header>`;
}

function render() {
  if(!state)return;
  const r=state.run;
  root.setAttribute('aria-busy','false');
  if(state.damaged){
    root.innerHTML=`<div class="load-error"><h2>档案需要恢复</h2><p>${esc(state.damaged)}</p>
      ${btn('recover','保留原件并恢复','primary')}</div>`;return;
  }
  root.className=r.phase==='ready'?'start-page':'';
  root.innerHTML=r.phase==='ready'?home():`<div class="shell">
       ${header(state)}${r.phase==='battle'?board(state,ui):camp(state,ui)}</div>`;
  const logo=root.querySelector('#logo');
  if(logo)mark(logo);
  showScene(root.querySelector('canvas[data-kind]'),state,ui.hits,ui.paused,ui.speed);
  ui.hits=[];
  updateCamp(state,ui);
}

function resetPick(){
  ui.pick=null;ui.preview=null;epoch++;
}

function schedule(){
  clearTimeout(timer);
  if(!state?.battle||busy||dialog.open||state.run.phase!=='battle'||ui.paused||state.battle.winner)return;
  const b=state.battle;
  if(ui.warn&&b.danger&&ui.warning!==state.run.cleared+'-'+b.step){
    ui.warning=state.run.cleared+'-'+b.step;ui.paused=true;render();notice('重击预警 · 已为你暂停');return;
  }
  timer=setTimeout(()=>send('act',{uid:'auto'}), (b.actor==='pet'?(b.step?2650:4800):1350)/ui.speed);
}
async function rpc(action,data={},key=crypto.randomUUID()){
  const response=await fetch('/api/act',{method:'POST',headers:{'Content-Type':'application/json','X-Forge':nonce},
    body:JSON.stringify({action,key,data,revision:state.revision||0})});
  const result=await response.json();
  if(!response.ok)throw new Error(result.error||'操作没有完成');
  return result;
}

async function reload(){
  const response=await fetch('/api/state');
  const next=await response.json();
  if(next.error)throw new Error(next.error);
  nonce=next.nonce;state=next;
  render();schedule();
}
async function send(op,data={},key){
  if(busy)return false;
  busy=true;root.inert=true;if(dialog.open)dialog.inert=true;
  clearTimeout(timer);resetPick();
  try{
    const before=state;
    const next=await rpc(op,data,key);
    state=next;
    if(op==='collect'||op==='restart'||op==='start'){
      document.getElementById('toast').hidden=true;
      Object.assign(ui,{tab:'forge',source:'template',form:{},process:'evolve',output:null,
        lessonPreview:null,review:null,historyIndex:0,materials:[]});
      window.scrollTo(0,0);
    }
    if(op==='start'){ui.paused=false;ui.warning='';chime(720,.33);}
    if(op==='act'){
      ui.hits=next.battle.events.slice(before.battle.events.length);
      if(next.battle.winner)chime(next.battle.winner==='pet'?930:164,.65);
      else chime(next.battle.actor==='pet'?105:255,.18,'square',.025);
    }
    render();
    return state;
  }catch(error){
    ui.paused=true;
    notice(error.message);
    try{await reload();}catch{notice('和本机服务断开了，请检查启动窗口');}
    return false;
  }finally{
    busy=false;root.inert=false;dialog.inert=false;schedule();
  }
}
function modal(html,large=false){
  clearTimeout(timer);
  dialog.className=large?'large':'';
  dialog.innerHTML=html;
  if(!dialog.open)dialog.showModal();
  dialog.scrollTop=0;
}
function close(){
  if(dialog.open)dialog.close();
}

async function selectCard(uid){
  clearTimeout(timer);ui.paused=true;
  resetPick();
  const id=epoch;
  const card=state.battle.cards.find(c=>c.uid===uid);
  ui.pick=uid;render();
  if(card?.reason)return;
  try{
    const response=await rpc('preview',{uid});
    if(id===epoch){ui.preview=response.preview;render();}
  }catch(error){
    if(id===epoch){notice(error.message);resetPick();render();}
  }
}

async function activate(button){
  const action=button.dataset.action, b=state?.battle;
  if(busy||!state)return;
  if(!voice&&window.AudioContext&&ui.sound)voice=new AudioContext();
  if(voice?.state==='suspended')voice.resume();
  if(action!=='sound')chime();
  if(button.dataset.card)return selectCard(button.dataset.card);
  switch(action){
    case 'reload':return location.reload();
    case 'start':{
      if(state.run.phase==='ready'&&state.hero.signatures.length){
        return send('start',{carry:[...document.querySelectorAll('[data-bond]:checked')].map(x=>x.dataset.bond)});
      }
      return send('start');
    }
    case 'single':return send('act',{uid:'auto'});
    case 'recover':case 'collect':case 'restart':return send(action);
    case 'pause':resetPick();ui.paused=!ui.paused;break;
    case 'speed':ui.speed=ui.speed===1?2:ui.speed===2?4:1;break;
    case 'sound':
      ui.sound=!ui.sound;localStorage.setItem('pf-audio',ui.sound?'on':'off');
      if(ui.sound)chime(650);
      break;
    case 'use':if(ui.preview)return send('act',{uid:ui.pick});return;
    case 'basic':case 'wait':return send('act',{uid:action});
    case 'take':
      ui.paused=true;
      return send('control',{takeover:!b.control.takeover});
    case 'cancel-preview':resetPick();break;
    case 'density':ui.dense=!ui.dense;break;
    case 'control':return modal(controls(b,ui));
    case 'log':ui.review=null;return modal(logView(b));
    case 'event':return modal(logView(dialog.open&&ui.review?ui.review:b,Number(button.dataset.seq)));
    case 'recap':{
      const {report}=await rpc('report',{index:Number(button.dataset.index)});
      ui.review=report;
      return modal(logView(report));
    }
    case 'save-control':{
      const checked=attr=>[...dialog.querySelectorAll(`[data-${attr}]:checked`)].map(el=>el.dataset[attr]);
      const ok=await send('control',{mode:document.querySelector('#mode').value,
        locked:checked('lock'),allowed:checked('permit'),reserve:Number(document.querySelector('#reserve').value)});
      if(ok){
        ui.warn=document.querySelector('#warn').checked;
        close();
      }
      return;
    }
    case 'close':return close();
    case 'library':return modal(collection(state),true);
    default:return campAction({button,state,send,modal,close,notice,reload,rpc,render,ui});
  }
  render();schedule();
}

dialog.addEventListener('close',()=>{ui.review=null;clearInterval(ui.playback);schedule();});
dialog.addEventListener('click',e=>{if(e.target===dialog&&e.clientX<dialog.getBoundingClientRect().x)close();});
document.addEventListener('change',event=>trackInput(event.target,state,ui,render));
document.addEventListener('input',event=>trackInput(event.target,state,ui,render,true));
document.addEventListener('click',e=>{
  const button=e.target.closest('button');
  if(button&&!button.disabled)activate(button).catch(err=>notice(err.message));
});
document.addEventListener('keydown',e=>{
  if(dialog.open||state?.run?.phase!=='battle'||state.battle.winner||busy||e.repeat)return;
  if(e.code==='Space'){e.preventDefault();root.querySelector('[data-action=pause]')?.click();}
  if(e.key==='Escape'){resetPick();render();}
  if(/^[1-4]$/.test(e.key)){
    const c=visibleCards(state.battle)[Number(e.key)-1];
    if(c)selectCard(c.uid);
  }
});
document.addEventListener('visibilitychange',()=>{
  if(document.hidden&&state?.run?.phase==='battle'){
    ui.paused=true;clearTimeout(timer);render();
  }
});
setInterval(async()=>{
  if(busy||!state?.run?.wish||state.run.draft||document.hidden)return;
  try{
    const r=await fetch('/api/state');const updated=await r.json();
    if(!busy&&updated.revision>state.revision){
      state=updated;render();
      if(updated.run.draft)notice('候选已经出炉，回到铸造台查看');
      else notice(updated.history.at(-1)?.status||'请求已经结束');
    }
  }catch{ /* 自动恢复轮询，不对模型发起重试。 */ }
},1800);
playOpening().then(reload).catch(()=>{
  root.innerHTML='<div class="load-error">服务连接失败，请确认本机游戏已启动。<button>重新连接</button></div>';
  root.querySelector('button').onclick=()=>location.reload();
}).finally(()=>{
  document.body.classList.remove('opening');
  document.querySelector('meta[name="theme-color"]').content='#111224';
  root.hidden=false;
  root.classList.add('entering');
  root.addEventListener('animationend',event=>{
    if(event.target===root)root.classList.remove('entering');
  },{once:true});
});
