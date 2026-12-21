import {btn,esc,icon,element,firstEffect,symbols,ruleText,options,modalTitle,sources,kinds} from './common.js';

const arenaNames=['星落林地','薄荷湖畔','月隐山门','落日神殿'];
const events={dream_heal:'安睡回复',sleep_guard:'入睡护盾',break:'护盾破裂',dodge:'闪避',
  defense:'防御',speed:'速度',focus:'暴击提升',damage:'受到伤害',hit:'技能伤害',cast:'出牌',guard:'获得护盾',absorb:'护盾吸收',
  basic:'普攻',control:'指挥',move:'敌人行动',heal:'回复',armed:'规则生效',burn:'灼烧',burn_hit:'灼烧伤害',
  regen:'能量回复',guide:'新手提示',rest:'睡眠中',wait:'留手',sleep:'入睡',wake:'苏醒',reflect:'反伤',
  result:'胜负',evade:'躲避',cost:'支付生命',stopped:'无法行动',stun:'晕眩',dream_hit:'蓄梦反击',
  break_back:'破盾反击',wake_hit:'惊醒',wake_guard:'苏醒护盾',echo_guard:'反伤回盾',combo:'奇效',stop:'终止',
  teach:'教导',skip:'留手',attribute:'属性加成',relic:'遗物',energy:'能量',attack:'攻击'};
const bar=(n,max)=>Math.min(100,Math.round(n*100/max));
const eventName=e=>events[e.kind]||'技能效果';
export const eventText=e=>esc(kinds[e.text]||({crit:'暴击',health:'最大生命',start_guard:'初始护盾',attack:'攻击',defense:'防御'})[e.text]||e.text);
export function describe(e) {
  const val=e.before!=null?`${e.before} → ${e.after}`:e.amount?String(e.amount):'';
  return `${esc(e.source)} · ${eventName(e)} ${val}`;
}
const chainKinds=['break_back','echo_guard','dream_hit','wake_hit','dream_heal','wake_guard','reflect'];
function chain(b,ui){
  if(ui.pick)return '';
  const steps=b.events.filter(e=>e.step===b.step&&chainKinds.includes(e.kind)&&e.amount);
  if(!steps.length)return '';
  const current=steps.at(-1),labels=steps.slice(-2).map(e=>eventName(e)+' '+e.amount);
  return btn('event',icon('star')+labels.join(' → '),'chain',`data-seq="${current.seq}"`);
}
function activeRules(b){
  if(!b.active.length)return '';
  return `<div class="live-rules">${b.active.map(p=>{
    const e=b.events.findLast(row=>row.uid===p.uid&&row.kind==='armed'&&row.text===p.kind);
    return btn('event',icon(symbols[p.kind])+esc(kinds[p.kind]),'active-tag',
      `data-seq="${e?.seq||0}" title="${esc(p.name)} · 点开查看触发来源"`);
  }).join('')}</div>`;
}
function identity(b,right){
  const unit=right?b.foe:b.pet;
  const hp=bar(unit.hp,unit.max_hp);
  return `<div class="unit ${right?'rival':''}">
    <div class="fighter-name">${element(unit.element)}<h2>${esc(unit.name)}</h2>
    <strong id="${right?'enemy':'player'}-hp">${unit.hp} <small>/ ${unit.max_hp}</small></strong></div>
    <div class="hp-track" aria-label="剩余生命 ${unit.hp}"><div style="width:${hp}%"></div></div>
  </div>`;
}
function status(b,target) {
  const unit=b[target],isPet=target==='pet';
  const fields=isPet?[['guard','盾',unit.guard],['sleep','睡眠',b.asleep],['dodge','闪避',b.dodge]]:
    [['burn','灼烧',b.burn_ticks],['stun','晕眩',b.stun]];
  return fields.filter(a=>a[2]).map(([k,v,n])=>{
    const seq=b.events.findLast(e=>(e.kind===k||k==='guard'&&e.kind.includes('guard'))&&e.target===target)?.seq;
    return btn('event',`${icon(symbols[k])} ${v} ${n}`,'status-tag',`data-seq="${seq||0}"`);
  }).join('');
}

function skill(c,b,i,selected,dense){
  const k=firstEffect(c),a=c.uid===b.pinned;
  const color=['sleep','dream','wake','stun','dodge'].includes(k)?'violet':
    ['guard','heal','defense','reflect','break_back','echo_guard','drain'].includes(k)?'aqua':'coral';
  const hint=c.reason||c.restricted||(a?'常驻':'手牌');
  const locked=b.control.locked.includes(c.uid);
  return `<button class="skill ${color} ${c.reason?'unusable':''} ${selected?'picked':''}" data-card="${c.uid}" type="button" title="${esc(ruleText(c.rule))}">
    <div class="skill-head"><span class="skill-icon">${icon(symbols[k])}</span>
    <div class="skill-name">${esc(c.rule.name)}</div><b class="mana-cost">${icon('bolt')}${c.rule.energy}</b></div>
    <div class="card-line">${ruleText(c.rule)}</div>
    <div class="skill-base"><span>${locked?icon('lock'):a?icon('pin'):''} ${esc(hint)}</span>
    <span>${element(c.rule.element)}<kbd>${i+1}</kbd></span></div>
  </button>`;
}

function previewPanel(b,ui){
  const c=b.cards.find(c=>c.uid===ui.pick);
  const p=ui.preview;
  if(!c)return '';
  const vals=[p?.damage?`对手 −${p.damage} 生命`:'',p?.guard?`护盾 +${p.guard}`:'',
    p?.hp?`生命 ${p.hp>0?'+':''}${p.hp}`:'',p?`能量 ${b.pet.energy} → ${p.energy}`:''].filter(Boolean);
  return `<div id="preview" class="inset"><div class="preview-main">
  <b>${esc(c.rule.name)} <small>${sources[c.source]} · ${c.rule.element} · ${c.rule.energy} 能量</small></b>
  <span>${ruleText(c.rule)}</span><strong>${esc(c.reason)||(p?'本次行动　'+vals.join('  /  '):'推演中…')}</strong>
  </div><div class="row">${btn('cancel-preview','取消预览','quiet')}
  ${btn('use','打出此牌','primary',!p||c.reason?'disabled':'')}</div></div>`;
}
export function visibleCards(b){
  return b.cards.filter(c=>c.uid===b.pinned||b.hand.includes(c.uid))
    .sort((a,c)=>Number(c.uid===b.pinned)-Number(a.uid===b.pinned));
}

export function board(s,ui){
  const b=s.battle,r=s.run,over=b.actor==='end',won=b.winner==='pet',foe=b.actor==='foe';
  const choices=visibleCards(b),limit=b.control.reserve;
  const total=Array.from({length:10},(_,i)=>`<i class="${i<b.pet.energy?'lit':''} ${i<limit?'kept':''}"></i>`).join('');
  const last=b.events.findLast(e=>!['regen','move','guide'].includes(e.kind));
  const eventInfo=last?describe(last):'轮到你了 · 点选一张牌查看效果';
  const hits=ui.hits.filter(e=>e.amount&&['damage','hit','basic','reflect','burn_hit','dream_hit','wake_hit','break_back'].includes(e.kind));
  const hint=b.actor==='foe'?'敌方行动中，下一手可干预':b.control.takeover?'接管中 · 由你决定下一手':
    ui.paused?'指挥中 · 选择技能查看预览':b.control.mode==='manual'?'普通攻击 · 技能交给你':'自动战斗中';
  const mana=`<div class="mana">${icon('bolt')} <b>${b.pet.energy}<small> / 10</small></b><div>${total}</div>${limit?`<span>预留 ${limit}</span>`:''}</div>`;
  const resume=ui.paused?'继续':'暂停';
  const actions=`<div class="play-controls">${ui.paused?btn('single','下一步','small-btn'):''}${btn('speed',`${ui.speed}×`,'speed','aria-label="切换倍速"')}
     ${btn('pause',icon(ui.paused?'play':'pause')+resume,'primary',`aria-label="${resume}"`)}</div>`;
  const threat=`<div class="intent ${b.intent.threat?'danger':''}">${icon('sword')} ${esc(b.intent.name)}
    <b>${b.stun?'眩晕':'−'+b.incoming+(b.intent.hits>1?' × '+b.intent.hits:'')}</b></div>`;
  return `<div class="arena ${ui.dense?'dense':''}">
    <div class="hud">${identity(b,false)}
      <div class="round"><small>回 合</small><b>${String(b.turn).padStart(2,'0')}</b></div>${identity(b,true)}</div>
    <section class="stage">
      <canvas data-kind="arena" aria-label="${esc(b.pet.name)} 对战 ${esc(b.foe.name)}"></canvas>
      <div class="place">${arenaNames[Math.min(r.cleared,3)]}</div>
      <div class="status left">${status(b,'pet')}</div>
      <div class="status right">${!over?threat:''}${status(b,'foe')}</div>
      ${hits.map((hit,i)=>btn('event','−'+hit.amount,`damage-pop ${hit.target}`,
        `data-seq="${hit.seq}" style="--slot:${i%3};animation-delay:${i*.12/ui.speed}s"`)).join('')}
      ${chain(b,ui)}${!ui.pick&&!over?activeRules(b):''}
      ${ui.pick?previewPanel(b,ui):''}
      ${over?`<div class="battle-result"><b>${won?'战斗胜利':'惜败'}</b>
      ${btn('collect',won&&r.cleared+1<r.length?'前往营地':'查看结算','primary')}</div>`:''}
    </section>
    <div class="control-strip">${mana}<span class="hint">${over?esc(b.events.at(-1).text):hint}</span>${!over?actions:''}</div>
    <div class="tray">
      <div class="tray-title"><span>${icon('paw')} 战斗技能</span><div class="row">
      ${!over?btn('basic','普攻','small-btn',foe?'disabled':'')+btn('wait','留手','small-btn',foe?'disabled':'')+btn('take',b.control.takeover?'交还':'接管','small-btn')+btn('control',icon('gear')+'出牌设置','small-btn','aria-label="出牌设置"'):''}
      </div></div>
      <div class="cards">${choices.map((c,i)=>skill(c,b,i,ui.pick===c.uid,ui.dense)).join('')}</div>
      <div class="footline">${btn('event',eventInfo,'news',`data-seq="${last?.seq||1}"`)}
       <div class="row">${btn('density',ui.dense?'标准':'精简','quiet')}${btn('log',icon('log')+'战报','quiet','aria-label="战报"')}</div></div>
    </div>
  </div>`;
}

export function controls(b,ui){
  return modalTitle('出牌设置','只限制自动施放，手动仍可使用已锁定的牌。')+`<div class="modal-body">
    <label>宠物出牌方式<select id="mode">${options({auto:'自动 · 按教导与局面选择',manual:'手动 · 只保留普攻和被动',allow:'只用授权牌'},b.control.mode)}</select></label>
    <label>保留给你的能量<input type="number" min="0" max="10" id="reserve" value="${b.control.reserve}"></label>
    <div class="perm"><strong>技能</strong><b>授权</b><b>锁定</b>
    ${b.cards.map(c=>`<span>${esc(c.rule.name)}</span>
    <input type="checkbox" aria-label="授权 ${esc(c.rule.name)}" data-permit="${c.uid}" ${b.control.allowed.includes(c.uid)?'checked':''}>
    <input type="checkbox" aria-label="锁定 ${esc(c.rule.name)}" data-lock="${c.uid}" ${b.control.locked.includes(c.uid)?'checked':''}>`).join('')}</div>
    <label class="check"><input type="checkbox" id="warn" ${ui.warn?'checked':''}> 对手预告重击时暂停</label>
    ${btn('save-control','保存设置','primary full')}</div>`;
}

export function logView(b,seq=0){
  const chosen=b.events.find(e=>e.seq===seq);
  const proof=chosen?`<div class="proof"><h3>#${chosen.seq}　${describe(chosen)}</h3>
     <p>${eventText(chosen)}　${chosen.target==='pet'?'我方':chosen.target==='foe'?'对手':'战场'} · 规则 v${chosen.version}</p>
     ${chosen.cause?btn('event','追溯前因 · #'+chosen.cause,'quiet',`data-seq="${chosen.cause}"`):''}</div>`:'';
  return modalTitle('战斗记录',`第 ${b.turn} 回合 · ${b.events.length} 条记录`)+`<div class="modal-body">${proof}<div class="row">${btn('replay',icon('play')+'回放过程','small-btn','aria-label="回放过程"')}<small>只读回放，不会重算。</small></div>
   <div class="loglist">${[...b.events].reverse().map(e=>btn('event',
     `<i>#${e.seq}</i><span>${describe(e)}<small>${eventText(e)}</small></span><b>${e.turn} 回合</b>`,
     e.seq===seq?'selected':'',`data-seq="${e.seq}"`)).join('')}</div></div>`;
}
