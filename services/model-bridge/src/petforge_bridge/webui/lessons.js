import {btn,esc,options,conditions,ruleText} from './common.js';

export function teaching(lesson,s){
  if(!lesson)return '<small>尚未指定教导，瞌睡猫会自己选择技能。</small>';
  const owned=[...s.starter,...s.run.cards].map(c=>c.uid);
  return `<strong>${esc(lesson.name)} <small>v${lesson.version} · ${lesson.source==='manual'?'手动':'语句'}</small></strong>
  ${lesson.orders.map(o=>`<p>${conditions[o.when]} → ${esc(o.label)}${owned.includes(o.uid)?'':' <small>缺少对应版本</small>'}</p>`).join('')}
  <small>未命中时${({auto:'自主决定',basic:'普攻',wait:'留手'})[lesson.fallback]}</small>`;
}
export function lessonPanel(s,ui) {
  const p=ui.lessonPreview, current=s.lesson;
  const pool=[...s.starter,...s.run.cards.filter(c=>c.rule.scope==='battle')];
  const names=Object.fromEntries(pool.map((c,i)=>[c.uid,`${c.rule.name} · ${c.rule.element} #${i+1}`]));
  const manual=ui.manualTeacher, d=ui.lesson||{};
  const orders=d.orders||[{uid:'nap',when:'threat'}];
  return `<div class="stack">
    <div id="active-lesson" class="quote-box"><small>生效中的教导</small>${teaching(current,s)}</div>
    ${s.hero.lessons.length?`<div class="inline-title">
      <select id="saved-lesson" aria-label="已存教导">${options({'':'自由发挥',...Object.fromEntries(s.hero.lessons.map(l=>[l.uid,l.name+' v'+l.version]))},s.hero.active_lesson||'')}</select>
      ${btn('select-lesson','切换','small-btn')}${btn('edit-lesson','修改','small-btn')}</div>`:''}
    ${p?`<div id="lesson-preview" class="quote-box"><small>预览 · 还没有生效</small>
      ${teaching(p,s)}<div class="row">${btn('revise-lesson','返回修改','quiet')}${btn('save-lesson','保存教导','primary')}</div></div>`:`
    <div class="segments">${btn('sentence','说一句话',!manual?'active':'')}${btn('order','手动排序',manual?'active':'')}</div>
    <label>教导名称<input id="lesson-name" maxlength="24" value="${esc(d.name||'我的战术')}"></label>
    ${manual?`<div class="builder"><small>按从上到下的顺序执行第一条合法指令。</small>
      ${orders.map((o,i)=>`<div class="effect-row"><select data-condition="${i}" aria-label="条件 ${i+1}">${options(conditions,o.when)}</select>
        <select data-order="${i}" aria-label="招式 ${i+1}">${options(names,o.uid)}</select>
        ${btn('drop-row','−','quiet',`data-id="${i}" ${orders.length<=1?'disabled':''}`)}</div>`).join('')}
      ${btn('add-row','＋ 增加一条','small-btn',orders.length>=5?'disabled':'')}</div>`:
      `<label>给瞌睡猫的指令<textarea id="phrase" rows="2" maxlength="160" placeholder="开场就赖床；敌人重击时用铁壁">${esc(d.phrase)}</textarea></label>
      <small>本机识别有限句式，写「条件＋招名」，用分号分开。同名招式请切换手动排序。教导不能添加效果。</small>
      <div class="row wrap">${['开场就赖床','对手重击时用铁壁','醒来时用飞扑'].map(text=>btn('example',text,'small-btn')).join('')}</div>`}
    <label>没有条件命中时<select id="fallback">${options({auto:'自由发挥 · 保留教导指定的牌',basic:'只用普攻',wait:'留手 · 等待触发'},d.fallback)}</select></label>
    <div class="quote-foot"><small>免费编辑 · 不消耗种子</small>${btn('test-lesson','预览教导','primary')}</div>`}
  </div>`;
}
export function lessonInput(){
  const value=id=>document.getElementById(id)?.value||'';
  const orders=[...document.querySelectorAll('[data-order]')].map((v,i)=>({
    uid:v.value,when:document.querySelector(`[data-condition="${i}"]`).value
  }));
  return {name:value('lesson-name'),phrase:value('phrase'),fallback:value('fallback'),...(orders.length?{orders}:{})};
}
