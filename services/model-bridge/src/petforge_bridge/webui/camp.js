import {btn,esc,icon,element,ruleText,kinds,sign} from './common.js';
import {cat} from './cat.js';
import {at,brush,tile} from './pixel.js';
import {forgePanel} from './forge.js';
import {lessonPanel} from './lessons.js';
import {craft} from './crafting.js';
import {badges} from './grimoire.js';

export function restoreControls(s){
  const ids=s.hero.signatures;
  if(!ids.length)return s.hero.adventures?`<span class="inherit">${s.run.ore} 铸料已结转 · 可在首战后复刻</span>`:'';
  return `<div class="carry"><b>带上本命 · 前 ${s.hero.free_signatures} 张免占槽</b>
    ${ids.map(id=>`<label class="check"><input type="checkbox" data-bond="${id}" checked>
      ${esc(s.library.find(v=>v.card.uid===id)?.card.rule.name)}</label>`).join('')}</div>`;
}

export function updateCamp(){
  const portrait=document.querySelector('.portrait');
  if(!portrait)return;
  const ctx=portrait.getContext('2d');
  ctx.imageSmoothingEnabled=false;
  const {r,star}=brush(ctx);
  for(let n=0;n<25;n++)r(n*13%100,n*49%86,1,1,'#a5afdf');
  star(17,29,'#ffdb7b',3);star(85,50,'#ffdb7b',2);
  at(ctx,54,72,()=>cat(ctx,1,{sleep:true}));
}
export function sigil(k){
  const key={alarm:'clock',guard:'shield',dream:'moon',sleep_guard:'moon',start_guard:'shield',
    break_back:'sword',echo_guard:'shield',wake_guard:'shield',wake_hit:'fire',wake_heal:'heart',
    attack:'paw',crit:'star',defense:'shield',health:'heart',regen_bonus:'bolt',hit_bonus:'fire'}[k]||'star';
  return `<span class="sigil t-${key}">${icon(key)}</span>`;
}

function reward(s){
  if(!s.run.offers.length)return '';
  return `<div class="rewards"><h3>选一件遗物 <small>本局生效 · 免费三选一</small></h3>
    <div class="loot">${s.run.offers.map(k=>{
      const item=s.relics[k];
      return btn('take-loot',`${sigil(item.kind)}<span>${item.name}<small>${item.description}</small></span>`,'loot-card',`data-loot="${k}"`);
    }).join('')}</div></div>`;
}
function bag(s){
  const p=s.progress, r=s.run;
  const deck=r.cards.map(c=>{
    const obj=s.library.find(b=>b.card.uid===(r.copies[c.uid]||c.uid));
    const bound=r.carried.includes(c.uid);
    const pin=c.uid===r.pinned;
    return `<div class="pack-item"><div class="inline-title"><b>${element(c.rule.element)} ${esc(c.rule.name)}</b>
    <small>${bound?'本命 · ':''}Lv.${obj?.level||1}</small></div>
    <p>${ruleText(c.rule)}</p>
    <div class="row">${c.rule.scope==='run'?'<small class="green">整局装备中</small>':
      btn('pin',pin?'★ 已常驻':'设为常驻',pin?'small-btn sun':'small-btn',`data-id="${c.uid}"`)}
      ${!bound?btn('release','分解','quiet',`data-id="${c.uid}"`):''}</div></div>`;
  }).join('');
  const items=r.relics.map(k=>`<small><b class="sun">${s.relics[k].name}</b> · ${s.relics[k].description}</small>`).join('');
  const remaining=Object.entries(s.unlocks).filter(([,n])=>n>0);
  return `<aside class="inventory pane">
    <div class="inline-title"><h3>本局构筑</h3><span class="green">${p.used} / ${p.capacity} 槽</span></div>
    ${deck||'<small>新技能会出现在这里。指定一张常驻，它就不用抽取。</small>'}
    <div class="subgroup"><strong>${icon('clock','sun')} 时光沙漏 × ${r.hourglasses}</strong>
    ${items}<small>${icon('cat')} 好梦回甘 · 每次苏醒恢复 3 点生命</small></div>
    <div class="subgroup"><b>${icon('star','sun')} 成长 · ${s.hero.xp} 星</b>
    <small>${remaining.length?`再得 ${remaining[0][1]} 星解锁「${kinds[remaining[0][0]]}」`:'本版原语已全部解锁'}</small>
    <small>${s.mods.map(m=>esc(m.name)+' → '+(kinds[m.kind]||'暴击')+sign(m.value)).join(' · ')}</small>
    ${btn('library','蓝图与本命','ghost')}</div>
  </aside>`;
}

export function endPanel(s){
  const r=s.run, victory=s.battle.winner==='pet',h=s.hero;
  return `<div class="settled pane"><div class="finish-head"><canvas class="portrait" width="104" height="84"></canvas>
    <div><small>${victory?'雾隐山道 · 四战通关':'山道暂歇 · 下次再来'}</small>
    <h2>${victory?'小猫凯旋':'瞌睡猫需要睡一觉'}</h2>
    <p>${r.reports?.length||s.reports.length} 场战斗　·　${r.stars.reduce((v,a)=>v+a,0)} 颗星　·　累计 ${h.xp} 星</p></div></div>
    <div class="summaries">${s.reports.map((q,i)=>btn('recap',`<span>第 ${i+1} 战　${esc(q.name)}</span>
       <small>${q.turn} 回合 · 余 ${q.hp} 生命</small><b>${q.winner==='pet'?'★'.repeat(r.stars[i]):'战败'} ›</b>`,'summary',`data-index="${i}"`)).join('')}</div>
    ${badges(s,r.earned)}<div class="quote-box"><b>下一局带走 ${h.carry} 铸料</b>
     <small>余 ${r.balance} × ${s.rules.carry}% 向下取整，最多 ${s.rules.cap}。临时卡、战斗状态、种子与本局道具已清除。</small>
     <p>蓝图 ${s.library.length} · 发现 ${h.achievements.length} · 教导 ${h.lessons.length} · 本命 ${h.signatures.length}。成长和记忆会留下来。</p>
     ${btn('library','查看图鉴','small-btn')}</div>
    ${btn('restart',icon('play')+'再来一局','primary','aria-label="再来一局"')}</div>`;
}

export function camp(s,ui){
  const r=s.run,n=r.cleared;
  if(r.phase==='end')return endPanel(s);
  const tab=s.job?'craft':ui.tab||'forge';
  const tabs=[['forge','铸造','star'],['lesson','教导','book'],['craft','进化与融合','fire']];
  return `<section class="camp">
    <div class="camp-banner pane">
      <canvas class="portrait" width="104" height="84"></canvas>
      <div class="result-copy"><small>${esc(s.battle.foe.name)} · ${s.battle.turn} 回合</small>
      <h2>第 ${n} 战告捷　<span>${'★'.repeat(r.stars.at(-1))}</span></h2>
      <div class="row">${btn('recap','复盘本战 ›','quiet',`data-index="${n-1}"`)}
      <small>${r.unlocked_now.map(k=>'已解锁 '+kinds[k]).join(' · ')}</small></div></div>
      <div class="destination"><small>${n===3?'决战':'下一战'}</small>
        <b>${element(s.next.element)} ${esc(s.next.name)}</b></div>
      <div class="camp-actions">${btn('lab',icon('fire')+'规则实验','small-btn')}${btn('depart',`下一战 ${icon('arrow')}`,'primary','aria-label="下一战"')}</div>
    </div>
    ${r.tutorial&&n===1?'<p class="guide">拿到第一颗种子了！给招式起名，确认后就能在下一战试用。金克木、木克土、土克水、水克火、火克金。</p>':''}
    ${r.earned.length?`<div class="awards">${badges(s,r.earned)}</div>`:''}
    ${reward(s)}
    <div class="work-grid">
      <section class="pane bench">
       <div class="tabbar">${tabs.map(([k,v,i])=>btn('tab',icon(i)+v,k===tab?'active':'',`data-id="${k}" aria-label="${v}"`)).join('')}</div>
       <div class="work-body">${tab==='craft'?craft(s,ui):tab==='lesson'?lessonPanel(s,ui):forgePanel(s,ui)}</div>
      </section>
      ${bag(s)}
    </div></section>`;
}
