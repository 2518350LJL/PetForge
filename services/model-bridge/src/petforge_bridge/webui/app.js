import {brand,badge,homeActions,copyCode,setup,menu,matchCode,readSetup,setLevel} from './journey.js';
import {lesson,focusGuide,coach} from './guide.js';
import {displayFrames,popFor,beatMs,tone} from './timeline.js';
import {playOpening} from './opening.js';
import {mark,showScene} from './scene.js';
import {btn,esc,icon,pack} from './common.js';
import {board,controls,logView,visibleCards} from './battle.js';
import {camp,campAction,collection,restoreControls,trackInput,updateCamp} from './workshop.js';

const root=document.querySelector('#game'), dialog=document.querySelector('#dialog');
let state,nonce,timer,noticeTimer,busy=false,epoch=0,voice;
const ui={
  mode:"normal",code:"",wantGuide:true,guiding:false,freePlay:false,
  paused:false,speed:1,pick:null,preview:null,hits:[],pops:[],viewBattle:null,dense:false,warn:false,warning:'',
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
    ${restoreControls(state)}${homeActions(state,ui)}
   </div>
   <div class="home-bottom"><span>${icon('seed')} 单人冒险　·　四场战斗</span>
   <span>本机存档 <i class="led"></i></span></div>
  </section>`;
}
function soundButton(){
  const title=ui.sound?'关闭音效':'开启音效';
  return btn('sound',icon(ui.sound?'sound':'mute'),'icon-btn',`title="${title}" aria-label="${title}"`);
}
function rWallet(s){return s.run.phase==='camp'?pack(s):'';}
function header(s){
  const n=s.run.cleared,phase=s.run.phase;
  const trail=Array.from({length:s.run.length},(_,i)=>`<i class="${i<n?'done':i===n?'here':''}">${i===s.run.length-1?icon('fire'):i+1}</i>`).join('');
  return `<header class="topbar">
   ${brand(s)}
   <div class="journey"><strong>${phase==='camp'?'营地':phase==='end'?'结算':'第 '+(n+1)+' 战'}</strong>${trail}</div>
   <div class="utilities">${badge(s)}${rWallet(s)}${btn('library',icon('book'),'icon-btn','aria-label="图鉴" title="图鉴"')}${soundButton()}</div>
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
  const view=ui.viewBattle?{...state,battle:ui.viewBattle}:state;
  root.innerHTML=r.phase==='ready'?home():`<div class="shell">
       ${header(state)}${r.phase==='battle'?board(view,ui):camp(state,ui)}</div>`;
  const logo=root.querySelector('#logo');
  if(logo)mark(logo);
  showScene(root.querySelector('canvas[data-kind]'),view,ui.hits,ui.paused,ui.speed);
  ui.hits=[];
  updateCamp(state,ui);
  const help=coach(state,ui);
  if(help)root.querySelector('.shell')?.insertAdjacentHTML('beforeend',help);
  focusGuide(state,ui);
}

function resetPick(){
  ui.pick=null;ui.preview=null;epoch++;
}

function schedule(){
  clearTimeout(timer);
  if(!state?.battle||busy||dialog.open||state.run.phase!=='battle'||ui.paused||state.battle.winner)return;
  const guide=lesson(state,ui);
  if(guide&&guide.phase!=='observe')return;
  const b=state.battle;
  if(ui.warn&&b.danger&&ui.warning!==state.run.cleared+'-'+b.step){
    ui.warning=state.run.cleared+'-'+b.step;ui.paused=true;render();notice('重击预警 · 已为你暂停');return;
  }
  timer=setTimeout(()=>send('act',{uid:'auto'}), (b.actor==='pet'?(b.step?2650:4800):1350)/ui.speed);
}
async function rpc(action,data={},key=crypto.randomUUID()){
  const response=await fetch('/api/act',{method:'POST',headers:{'Content-Type':'application/json','X-Forge':nonce,...practiceHeader()}, 
    body:JSON.stringify({action,key,data,revision:state.revision||0})});
  const result=await response.json();
  if(!response.ok)throw new Error(result.error||'操作没有完成');
  return result;
}

function practiceHeader(){return state?.practice?{'X-Practice':state.practice}:{};}
async function reload(main=false){
  const response=await fetch('/api/state',{headers:main?{}:practiceHeader()});
  const next=await response.json();
  if(next.error)throw new Error(next.error);
  if(!state){
    ui.wantGuide=!next.hero?.adventures&&new URLSearchParams(location.search).get('guide')!=='off';
    ui.mode=next.expedition?.previous?next.expedition.difficulty:'normal';
  }
  nonce=next.nonce;state=next;
  render();schedule();
}
const wait=ms=>new Promise(resolve=>setTimeout(resolve,ms));

function paintHud(b){
  for(const [id,target] of [['player-hp','pet'],['enemy-hp','foe']]){
    const el=document.getElementById(id);if(!el)continue;
    const u=b[target];
    el.innerHTML=`${u.hp} <small>/ ${u.max_hp}</small>`;
    const track=el.closest('.unit')?.querySelector('.hp-track');
    if(track){
      track.setAttribute('aria-label',`剩余生命 ${u.hp}`);
      const bar=track.querySelector('div');if(bar)bar.style.width=Math.min(100,Math.round(u.hp*100/u.max_hp))+'%';
    }
  }
  const mb=document.querySelector('.mana b');
  if(mb)mb.innerHTML=`${b.pet.energy}<small> / 10</small>`;
}

// 把一次真实结算的事件逐条演出：血条、数字、音效、动作同一个节拍。
// 只改 ui.viewBattle 这个展示快照；state 始终是服务端的最终状态。
async function playTimeline(events,beforeBattle){
  const frames=displayFrames(beforeBattle,events);
  let t=0;const plan=[];const pops=[];
  for(const e of events){
    t+=Math.max(35,beatMs(e)/ui.speed);
    plan.push({e,at:t});
    const p=popFor(e);
    if(p)pops.push({...p,seq:e.seq,delay:t/1000});
  }
  ui.viewBattle=structuredClone(beforeBattle);
  ui.pops=pops;
  render();
  let last=0;
  for(let i=0;i<plan.length;i++){
    const step=plan[i];
    await wait(Math.max(0,step.at-last));last=step.at;
    if(!ui.viewBattle)return;
    ui.viewBattle=frames[i];
    paintHud(frames[i]);
    const view={...state,battle:frames[i]};
    showScene(root.querySelector('canvas[data-kind]'),view,[step.e],ui.paused,ui.speed);
    const snd=tone(step.e);if(snd)chime(...snd);
  }
  await wait(Math.max(180,680/ui.speed));
  ui.viewBattle=null;ui.pops=[];
  render();
}

async function send(op,data={},key){
  if(busy)return false;
  busy=true;root.inert=true;if(dialog.open)dialog.inert=true;
  clearTimeout(timer);resetPick();
  try{
    const before=state;
    const next=await rpc(op,data,key);
    if(op==='leave'){
      close();ui.guiding=false;ui.paused=true;ui.freePlay=false;ui.tab='forge';ui.form={};
      await reload(true);return state;
    }
    state=next;
    if(op==='practice'){
      close();ui.tab='forge';ui.form={};ui.paused=false;ui.freePlay=false;ui.warning='';
    }
    if(op==='start'&&before.run.phase==='ready'){
      ui.guiding=ui.wantGuide;ui.freePlay=false;
    }
    if(op==='restart'){
      ui.guiding=false;ui.wantGuide=false;ui.code='';ui.mode=state.expedition.difficulty;
    }
    if(op==='collect'||op==='restart'||op==='start'){
      document.getElementById('toast').hidden=true;
      Object.assign(ui,{tab:'forge',source:'template',form:{},process:'evolve',output:null,
        lessonPreview:null,review:null,historyIndex:0,materials:[]});
      window.scrollTo(0,0);
    }
    if(op==='start'){ui.paused=false;ui.warning='';chime(720,.33);}
    if(op==='act'){
      if(ui.guiding&&next.run.cleared===1&&next.battle.used[next.run.pinned]){
        ui.guiding=false;
        notice('学会了！下次可在营地教它自己出招。');
      }
      if(before.battle&&next.battle){
        const events=next.battle.events.slice(before.battle.events.length);
        if(events.length)await playTimeline(events,before.battle);
      }
      if(next.battle.winner)chime(next.battle.winner==='pet'?930:164,.65);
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
  const guide=lesson(state,ui);
  if(guide&&guide.uid!==uid){notice('跟随亮起的提示，或点「跳过引导」自由出牌');return;}
  clearTimeout(timer);ui.paused=true;
  resetPick();
  const id=epoch;
  const card=state.battle.cards.find(c=>c.uid===uid);
  if(!card)return;
  ui.pick=uid;render();
  if(card?.reason)return;
  try{
    const response=await rpc('preview',{uid});
    if(id===epoch){ui.preview=response.preview;render();}
  }catch(error){
    if(id===epoch){notice(error.message);resetPick();render();}
  }
}

function labModal(s){
  const lab=s.lab||{};
  const rows=Object.entries(lab).map(([k,v])=>{
    const label=k==='break'?'破盾反击':'苏醒反击';
    const out=v.outcomes||{};
    return `<button type="button" class="lab-option" data-action="lab-preview" data-trigger="${k}" aria-label="${k==='break'?'破盾':'苏醒'}">
      <b>${label}</b><small>花费 ${v.cost} 铸料 · 下一战生效 · 破盾 ${out.break??v.damage} 点／苏醒 ${out.wake??v.damage} 点</small></button>`;
  }).join('');
  return `<div class="modal-head"><div><h2>规则实验</h2><small>只改下一战，花铸料；不写入主档之外</small></div>${btn('close',icon('close'),'icon-btn','aria-label="关闭"')}</div>
    <div class="modal-body"><p class="muted">选一条触发条件，先看真实结算器的预演，再决定是否激活。</p>
    ${rows}<div id="lab-result" class="lab-result">先选一条规则查看预演。</div>
    <div class="row">${btn('lab-activate','激活规则','primary')}${btn('close','返回','quiet')}</div></div>`;
}
let labTrigger=null;

async function activate(button){
  const action=button.dataset.action, b=state?.battle;
  if(busy||!state)return;
  if(!voice&&window.AudioContext&&ui.sound)voice=new AudioContext();
  if(voice?.state==='suspended')voice.resume();
  if(action!=='sound')chime();
  if(button.dataset.card)return selectCard(button.dataset.card);
  switch(action){
    case 'reload':return location.reload();
    case 'menu':return modal(menu(state));
    case 'setup':case 'sandbox':{
      const trial=action==='sandbox';
      modal(setup(state,ui,trial));
      return setLevel(state,trial?state.expedition.difficulty:ui.mode);
    }
    case 'copy-code':return copyCode();
    case 'clear-code':document.getElementById('route-code').value='';return;
    case 'previous-code':{
      const field=document.getElementById('route-code');
      field.value=state.expedition.previous;return matchCode(state,field);
    }
    case 'difficulty':{
      const field=document.getElementById('route-code');
      field.value=field.value.replace(/^PF1-[CSHN]-/i,'');
      return setLevel(state,button.dataset.difficulty);
    }
    case 'apply-setup':{
      const settings=readSetup(state);
      if(document.getElementById('setup').dataset.practice==='true'){
        ui.guiding=false;
        return send('practice',settings);
      }
      ui.mode=settings.difficulty;ui.code=settings.code;
      ui.wantGuide=document.getElementById('guide-toggle').checked;
      close();break;
    }
    case 'tutorial':
      ui.guiding=true;
      return send('practice',{code:'PF1-C-22'});
    case 'leave':return send('leave');
    case 'guide-auto':ui.freePlay=true;ui.paused=false;break;
    case 'guide-skip':
      ui.guiding=false;ui.paused=false;resetPick();break;
    case 'start':{
      const carry=[...document.querySelectorAll('[data-bond]:checked')].map(x=>x.dataset.bond);
      return send('start',{carry,difficulty:ui.mode,code:ui.code});
    }
    case 'single':return send('act',{uid:'auto'});
    case 'recover':case 'collect':case 'restart':return send(action);
    case 'pause':resetPick();ui.paused=!ui.paused;break;
    case 'speed':ui.speed=ui.speed===1?2:ui.speed===2?4:1;break;
    case 'sound':
      ui.sound=!ui.sound;localStorage.setItem('pf-audio',ui.sound?'on':'off');
      if(ui.sound)chime(650);
      break;
    case 'use':
      if(ui.preview){
        if(lesson(state,ui))ui.paused=false;
        return send('act',{uid:ui.pick});
      }return;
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
    case 'lab':return modal(labModal(state));
    case 'lab-preview':{
      labTrigger=button.dataset.trigger;
      const v=state.lab?.[labTrigger];
      const out=v?.outcomes||{};
      const text=labTrigger==='break'?`破盾反击：破盾时打 ${out.break??v?.damage} 点，花 ${v?.cost} 铸料。`:`苏醒反击：苏醒时打 ${out.wake??v?.damage} 点，花 ${v?.cost} 铸料。`;
      const el=document.querySelector('#lab-result');if(el)el.textContent=text;
      return;
    }
    case 'lab-activate':{
      if(!labTrigger)return notice('请先选一条规则');
      const ok=await send('inscribe',{trigger:labTrigger});
      if(ok){close();notice('规则已激活，下一战生效。');}
      return;
    }
    default:return campAction({button,state,send,modal,close,notice,reload,rpc,render,ui});
  }
  render();schedule();
}

dialog.addEventListener('close',()=>{ui.review=null;clearInterval(ui.playback);schedule();});
dialog.addEventListener('click',e=>{if(e.target===dialog&&e.clientX<dialog.getBoundingClientRect().x)close();});
document.addEventListener('change',event=>trackInput(event.target,state,ui,render));
document.addEventListener('input',event=>{
  if(event.target.id==='route-code')matchCode(state,event.target);
  trackInput(event.target,state,ui,render,true);
});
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
  if(busy||!state?.run?.wish||state.run.draft||document.hidden||state.practice)return;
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
