import {btn,icon,esc} from './common.js';

// 步骤来自真实对局进度。教学只控制等待和提示，不能替玩家确认或判胜。
export function lesson(s,ui) {
  if(!ui.guiding)return null;
  const b=s.battle,r=s.run;
  if(r.phase==='camp'&&r.cleared===1){
    if(r.offers.length)return {phase:'loot',num:3,text:'先挑一件遗物，效果会伴随本局。'};
    if(r.draft||r.wish)return {phase:'accept',num:3,text:'核对效果和代价，再确认铸造。若不合意，可以改一改。'};
    if(r.creations)return {phase:'depart',num:4,text:'新招已常驻。去下一战，亲手试试它！'};
    return {phase:'name',num:3,text:'给技能起个招名，比如「星落」。点生成预览，不花铸料。'};
  }
  if(!b||r.phase!=='battle'||b.winner)return null;
  if(r.cleared===1&&r.pinned){
    const c=b.cards.find(t=>t.uid===r.pinned);
    if(!c||b.used[r.pinned])return null;
    if(b.actor==='foe')return {phase:'observe',num:4,text:'对手更快，等它行动后就能试招。'};
    if(c.reason)return {phase:'auto',num:4,text:'新招暂时不能打。'+c.reason+'，先让猫行动。'};
    return {phase:'cast',num:4,uid:c.uid,text:'点「'+c.rule.name+'」试招。你刚刚造的牌就在这里。'};
  }
  if(r.cleared||ui.freePlay)return null;
  if(b.actor==='foe')return {phase:'observe',num:b.turn===1?1:2,text:'看对手的动作。每次双方都行动后，能量恢复 2 点。'};
  if(b.step===0)return {phase:'cast',uid:'pounce',num:1,text:'点「飞扑」看伤害预览，再打出它。瞌睡猫会等你。'};
  if(b.step<=2)return {phase:'cast',uid:'wall',num:2,text:'对手要重击了！点「铁壁」，用护盾挡住下一击。'};
  return {phase:'auto',num:2,text:'守住了！现在试试自动战斗。随时可以点牌或按空格暂停。'};
}

export function coach(s,ui){
  const help=lesson(s,ui);
  if(!help)return '';
  const message=ui.pick&&help.phase==='cast'?'现在只是预览。选择「打出此牌」才会消耗能量。':help.text;
  return `<aside id="coach" class="coach" data-topic="${help.phase}" role="status">
    <span class="lesson-index">${icon('paw')} ${help.num}/4</span>
    <b>${esc(message)}</b>
    ${help.phase==='auto'?btn('guide-auto','交给瞌睡猫','primary'):''}
    ${btn('guide-skip','跳过引导','quiet')}</aside>`;
}

export function focusGuide(s,ui){
  const help=lesson(s,ui);
  if(!help)return;
  const target={
    cast:ui.pick?'[data-action=use]':'[data-card="'+help.uid+'"]',
    loot:'.loot',name:'#forge-name',accept:'[data-action=confirm]',depart:'[data-action=depart]'
  }[help.phase];
  if(target)document.querySelector(target)?.classList.add('guided');
}
