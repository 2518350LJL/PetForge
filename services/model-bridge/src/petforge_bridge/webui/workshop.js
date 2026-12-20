import {btn,esc,modalTitle,ruleText} from './common.js';
export function camp(s){
  if(s.run.phase==='end')return `<div class="inset"><h2>${s.battle.winner==='pet'?'通关':'旅途结束'}</h2>${btn('log','查看战报')}</div>`;
  const d=s.run.draft;
  return `<div class="inset"><h2>营地</h2><p>${s.next.name} · ${s.next.element}</p>
  ${d?`<b>${esc(d.name)}</b> ${ruleText(d.quote.rule)} ${btn('confirm','确认铸造','primary')} ${btn('cancel','取消')}`:
    `<label>招名<input maxlength="24" id="name"></label>${s.recipes.map((t,i)=>btn('template',esc(t.name),'',`data-id="${i}"`)).join('')}${btn('start','下一战','primary')}`}</div>`;
}
export function collection(s){
  return modalTitle('我的图鉴')+'<div class="modal-body">'+(s.library.map(x=>`<p>${esc(x.card.rule.name)} · ${ruleText(x.card.rule)}</p>`).join('')||'初战胜利后，试着创造你的第一招。')+'</div>';
}
export async function campAction({button,state,send}){
  const op=button.dataset.action;
  if(op==='template')return send(op,{index:Number(button.dataset.id),name:document.querySelector('#name').value});
  if(op==='confirm'||op==='cancel')return send(op,{token:state.run.draft.token});
}
