const glyphs={
  cat:'M2 2h2v2h2v1h4V4h2V2h2v5h1v5h-2v2H3v-2H1V7h1zM4 8v2h2V8zm6 0v2h2V8zM7 11v1h2v-1z',
  paw:'M2 5h2v4H1V6h1zm3-3h2v4H4V3h1zm5 0h2v4H9V3h1zm3 3h2v4h-3V6h1zM6 7h4v2h2v2h1v3H9v-1H7v1H3v-3h1V9h2z',
  shield:'M7 1h2v1h3v1h3v6h-1v2h-2v2h-2v1H9v1H7v-1H6v-1H4v-2H2V9H1V3h3V2h3zM3 5v4h1v1h1v1h1v1h2V4H6v1z',
  moon:'M6 1h3v1H7v3H6v3h2v2h4V9h2V7h1v4h-2v2h-2v1H5v-1H3v-2H1V5h2V3h3zM12 1h1v2h2v1h-2v2h-1V4h-2V3h2z',
  fire:'M7 1h2v2h2v2h1v3h1V6h1v2h1v4h-2v2H4v-1H2V9h1V7h2V5h1V3h1zM6 12h1v1h3v-3H9V8H8v2H6z',
  star:'M7 0h2v3h1v2h2v1h3v3h-3v1h-2v2H9v3H7v-3H6v-2H4V9H1V6h3V5h2V3h1z',
  seed:'M7 6H4V5H2V3H1V1h4v1h2v2h1v1h1V3h2V2h4v2h-1v2h-3v1H9v1h2v1h1v4h-2v2H6v-1H4v-2H3v-2h2V8h2zM5 10v2h2v-2z',
  crystal:'M6 1h4v2h2v2h2v6h-2v2h-2v2H6v-2H4v-2H2V5h2V3h2zM4 6v4h2V6h2V4H6v2z',
  play:'M4 1h2v1h2v2h2v1h2v2h2v2h-2v2h-2v1H8v2H6v1H4z',
  pause:'M3 2h4v12H3zm6 0h4v12H9z',
  arrow:'M2 7h8V5H8V3h3v2h2v2h2v2h-2v2h-2v2H8v-2h2V9H2z',
  book:'M1 2h6v1h2V2h6v11H9v1H7v-1H1zm2 2v7h4V5H6V4zm7 0v1H9v6h4V4z',
  log:'M2 2h12v10H5v2H3v-2H2zm2 3v1h8V5zm0 3v1h6V8z',
  heart:'M2 3h1V2h4v2h2V2h4v1h2v6h-2v2h-2v2H9v2H7v-2H5v-2H3V9H1V3z',
  sound:'M1 6h3V4h2V2h2v12H6v-2H4v-2H1zm9-1h2v6h-2zm3-2h1v2h1v6h-1v2h-1z',
  mute:'M1 6h3V4h2V2h2v12H6v-2H4v-2H1zm9-1h2v2h1V5h2v2h-1v2h1v2h-2V9h-1v2h-2V9h1V7h-1z',
  close:'M2 2h3v2h2v2h2V4h2V2h3v3h-2v2h-2v2h2v2h2v3h-3v-2H9v-2H7v2H5v2H2v-3h2V9h2V7H4V5H2z',
  gear:'M6 1h4v2h2V2h2v3h-1v2h2v3h-2v2h1v2h-3v-1H9v2H6v-2H4v1H2v-3h1V9H1V6h2V4H2V2h3v1h1zM6 6v4h4V6z',
  bolt:'M8 1h5L9 6h4L5 16l1-7H3z',
  lock:'M6 1h4v1h2v5h2v7H2V7h2V2h2zm0 2v4h4V3zm1 6v3h2V9z',
  clock:'M2 1h12v2h-1v3h-2v4h2v3h1v2H2v-2h1v-3h2V6H3V3H2zm3 2v2h2v2h2V5h2V3zm0 10h6v-2H9V9H7v2H5z',
  sword:'M11 1h4v4L8 12l2 2-1 1-4-3-3 3-1-1 3-4-3-3 2-2 2 2z',
  pin:'M6 2h8v2h-1v4h1v2H9v1H7v2H5v2H2v-2h1v-2h2V9h1V7H4V5h2z',
  plus:'M7 2h2v5h5v2H9v5H7V9H2V7h5z'
};
export const esc=x=>String(x??'').replace(/[&<>"']/g,s=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[s]));
export const icon=(key,cl='')=>`<svg aria-hidden="true" viewBox="0 0 16 16" class="px ${cl}" shape-rendering="crispEdges"><path fill="currentColor" fill-rule="evenodd" d="${glyphs[key]||glyphs.star}"/></svg>`;
export const btn=(op,label,cl='',args='')=>`<button type="button" class="${cl}" data-action="${op}" ${args}>${label}</button>`;
export const element=s=>`<i class="element" data-element="${s}">${s}</i>`;
export const sources={base:'基础',manual:'手动',template:'模板',external:'外接助手',cloud:'内置云端',copy:'复刻',evolve:'进化',fusion:'融合'};
export const costNames={uses:'每场限用',blood:'支付生命',when:'触发条件'};
export const conditions={threat:'对手重击',low:'生命 ≤ 30%',full:'对手满血',shielded:'持有护盾',asleep:'睡眠中',awake:'清醒时',woke:'刚苏醒',third:'每三回合',opening:'开场',always:'随时'};
export const kinds={hit:'伤害',double:'连击',drain:'吸血',heal:'回复',attack:'攻击',defense:'防御',speed:'速度',focus:'暴击',guard:'护盾',energy:'能量',sleep:'入睡',dodge:'闪避',stun:'击晕',wake:'唤醒',burn:'灼烧',reflect:'反伤',dream:'蓄梦',echo_guard:'回盾',break_back:'破盾反击',wake_hit:'惊醒',wake_guard:'苏醒护盾',sleep_guard:'睡眠护盾',alarm:'闹钟'};
export const symbols={attack:'sword',hit:'paw',double:'paw',guard:'shield',sleep:'moon',defense:'shield',reflect:'shield',break_back:'shield',dream:'moon',burn:'fire',heal:'heart',drain:'heart',wake_guard:'shield',energy:'bolt',dodge:'star',stun:'bolt',wake_hit:'fire',alarm:'clock'};
export const firstEffect=c=>c.rule.effects.some(e=>e.kind==='sleep')?'sleep':c.rule.effects[0].kind;
export const sign=n=>n>0?'+'+n:String(n);
export function effectText(e) {
  const n=e.amount??e.turns??e.percent;
  return ({
    hit:`造成 ${n} 点基础伤害`,double:`连续 2 击，每击 ${n} 点`,drain:`造成 ${n} 伤害，吸取一半`,
    sleep:`睡过 ${n} 次敌方行动`,guard:`获得 ${n} 点护盾`,heal:`回复 ${n} 点生命`,
    burn:`灼烧 2 回合，每次 ${n} 点`,wake:'立即唤醒',alarm:'入睡时立刻苏醒',
    dream:`苏醒反击睡中实伤的 ${n}%，无伤时回血`,reflect:`下次实伤反弹 ${n}%`,
    wake_hit:`醒来时造成 ${n} 伤害`,wake_guard:`醒来时获得 ${n} 护盾`,
    sleep_guard:`入睡时获得 ${n} 护盾`,echo_guard:`反伤后获得 ${n} 护盾`,
    break_back:`破盾时反击 ${n} 点`,dodge:`闪避 ${n} 次攻击`,stun:`眩晕 ${n} 回合`
  })[e.kind]||`${kinds[e.kind]} +${n}${e.kind==='focus'?'%':''}`;
}
export function fee(x){
  return x.kind==='uses'?`每战限 ${x.count} 次`:x.kind==='blood'?`消耗 ${x.percent}% 最大生命`:conditions[x.condition];
}
export function ruleText(rule){
  return [rule.scope==='run'?'整局生效':'',...rule.effects.map(effectText),...rule.constraints.map(fee)].filter(Boolean).join(' · ');
}
export function options(rows,current){
  return Object.entries(rows).map(([k,v])=>`<option value="${esc(k)}" ${String(current)===k?'selected':''}>${esc(v)}</option>`).join('');
}
export function pack(s){
  const r=s.run;
  return `<div class="wallet"><span title="铸料，用于铸造与强化">${icon('crystal','sun')}<b>${r.ore}</b><em>铸料</em></span><span title="用于创造新技能的种子">${icon('seed','green')}<b>${r.seeds}</b><em>种子</em></span></div>`;
}
export function modalTitle(title,sub=''){
  return `<div class="modal-head"><div><h2>${title}</h2>${sub?`<small>${sub}</small>`:''}</div>${btn('close',icon('close'),'icon-btn','aria-label="关闭"')}</div>`;
}
