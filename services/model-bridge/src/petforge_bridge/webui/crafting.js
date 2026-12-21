import {btn,esc,icon,element,options,ruleText} from './common.js';
import {quoteBox} from './forge.js';

const methods={evolve:'进化',focus:'定向融合',regular:'常规融合',chaos:'混沌融合'};
const hints={evolve:'消耗一张技能。从精炼与共鸣中选一个新版本。',focus:'保留主材的首个效果，融合副材的首个效果。',regular:'以两张卡为材料，挑选三种后代之一。',chaos:'投入两张卡，确认后才揭晓结果。约三分之一会成为特别的失败品。'};
export function craft(s,ui){
  const r=s.run,j=s.job, mode=j?.mode||ui.process||'evolve';
  const usable=r.cards.filter(c=>!r.carried.includes(c.uid));
  const select=(i)=>`<label>${i?'副材':'主材'}
    <select id="mat${i}">${options(Object.fromEntries(usable.map((c,k)=>[c.uid,`${c.rule.name} · ${c.rule.element} #${k+1}`])),ui.materials?.[i]||usable[i]?.uid)}</select></label>`;
  if(j){
    const names=j.materials.map(id=>r.cards.find(c=>c.uid===id)?.rule.name);
    return `<div class="stack"><h3>${methods[mode]} · ${esc(names.join(' ＋ '))}</h3>
     <p class="sun">确认时消耗以上材料与 ${j.price} 铸料。</p>
     ${mode==='chaos'?`<div id="risk" class="risk">未知产物 · 有 34% 的机会产生合法失败品，依然会消耗材料。${r.hourglasses?'参战或再次加工前，可消耗 1 个沙漏恢复材料，铸料不退。':'当前没有沙漏，无法反悔。'}</div>
      ${btn('commit','接受风险并融合','primary','data-id="0"')}`:
     j.choices.map((q,i)=>`<div class="option">${quoteBox(q)}${btn('commit',mode==='evolve'?'进化为此版本':'选择此结果','primary full',`data-id="${i}"`)}</div>`).join('')}
     ${btn('discard','取消加工','ghost')}</div>`;
  }
  const product=s.latest&&!s.latest.blocked?s.latest.product:ui.output;
  const out=s.library.find(v=>v.card.uid===product);
  const undo=out&&s.latest?.product===out.card.uid&&!s.latest.blocked;
  const need=mode==='evolve'?1:2;
  return `<div class="stack">
  ${out?`<div class="quote-box" id="outcome">
    <small>${out.failed?'混沌失败品 · 已入册':'加工成品 · 已入册'}</small>
    <h3>${element(out.card.rule.element)} ${esc(out.card.rule.name)}　Lv.${out.level}</h3>
    <p>${ruleText(out.card.rule)}</p>${undo?btn('undo',icon('clock')+'使用时光沙漏','small-btn','aria-label="使用时光沙漏"'):''}
    </div>`:''}
    <label>加工方式<select id="process">${options(methods,mode)}</select></label><p class="muted">${hints[mode]}</p>
    ${usable.length>=need?`<div class="columns">${select(0)}${need===2?select(1):''}</div>
      <div class="quote-foot"><small>预览免费 · 确认需 ${({evolve:3,focus:4,regular:3,chaos:2})[mode]} 铸料</small>${btn('plan','查看方案','primary')}</div>`:
      `<div class="empty">还需要 ${need-usable.length} 张本局技能，本命带入的牌不会被当作素材。</div>${btn('new','去铸造','ghost')}`}
    <small>只有最近一次融合可以撤销。产物参战、复刻、绑定或再次加工后，沙漏就无法回退。进化不能撤销。</small>
  </div>`;
}
