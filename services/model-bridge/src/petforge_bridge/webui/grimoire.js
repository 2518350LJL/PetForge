import {btn,esc,icon,element,modalTitle,kinds,ruleText,sources,sign} from './common.js';
import {describe,eventText} from './battle.js';
import {teaching} from './lessons.js';

export function badges(s,keys) {
  return keys.map(key=>`<div class="badge">
     <span class="medal">${icon('star')}</span><div><b>${s.badges[key].name}</b>
     <small>${s.badges[key].description}</small></div>
     ${s.hero.discoveries[key]?btn('trace','追溯','small-btn',`data-id="${key}"`):''}
   </div>`).join('');
}

export function trace(s,k) {
  const events=s.hero.discoveries[k],fav=s.hero.favorites.includes(k);
  return modalTitle(s.badges[k].name,s.badges[k].description)+`<div class="modal-body">
  ${events.map(e=>`<div class="quote-box"><b>第 ${e.turn} 回合 · #${e.seq}</b><span>${describe(e)}</span>
   <small>${eventText(e)}</small></div>`).join('')}
   ${btn('favorite',fav?'已收藏':'收藏奇效','primary',`data-id="${k}" ${fav?'disabled':''}`)}
   ${btn('library','返回图鉴','quiet')}</div>`;
}

function book(s) {
  const camp=s.run.phase==='camp';
  const cardList=[...s.library].reverse().map(item=>{
    const c=item.card,r=c.rule,bound=s.hero.signatures.includes(c.uid);
    const blocked=item.lost_in===s.progress.run_id;
    const material=item.parents.map(id=>s.library.find(x=>x.card.uid===id)?.card.rule.name||'').join(' ＋ ');
    return `<div class="entry">
     <small>${sources[c.source]} · Lv.${item.level} · #${c.uid.slice(0,5)}
     ${item.failed?' · 失败品':''}${item.lost_in?' · 遗失配方':''}${bound?' · 本命':''}</small>
     <h3>${element(r.element)} ${esc(r.name)}</h3><p>${ruleText(r)}</p>
     ${material?`<small>来自 ${esc(material)}</small>`:''}
     ${blocked?'<p class="sun">撤销当局只可查阅，下局可以复刻。</p>':''}
     ${camp&&!blocked?`<div class="row wrap">
     ${btn('copy','复刻 · 3 铸料','small-btn',`data-id="${c.uid}"`)}
     ${item.lost_in?'':btn('bind',bound?'取消本命':'绑定本命','small-btn',`data-id="${c.uid}"`)}</div>`:''}
    </div>`;
  });
  return `<p class="muted">本命 ${s.hero.signatures.length} / ${s.bond_slots} · 复刻指定版本，不消耗种子。复刻或绑定本次融合的产物将结束撤销机会。</p>
  <div class="entries">${cardList.join('')||'<div class="empty">首战结束后，在营地创造你的第一招。</div>'}</div>`;
}

const labels={confirmed:'已确认',cancelled:'已取消',locked:'未解锁',requested:'已请求',preview:'已预览',amended:'已改价'};
function past(s) {
  const ideas=s.hero.ideas.map((d,i)=>`<div class="entry">
    <b>草稿 · ${esc(d.quote.rule.name)}</b>
    <span>${ruleText(d.quote.rule)}</span>
    <small>${d.missing.map(k=>kinds[k]+'　'+(s.unlocks[k]?'还差 '+s.unlocks[k]+' 星':'已解锁')).join(' · ')}</small>
    ${s.run.phase==='camp'&&d.missing.every(k=>!s.unlocks[k])?btn('retry-idea','重新铸造','small-btn',`data-id="${i}"`):''}
    </div>`);
  const records=[...s.history].reverse().map(h=>`<div class="entry">
    <b>${esc(h.name||h.quote?.rule.name||'给我整个活儿')} · ${esc(labels[h.status]||h.status)}</b>
    <small>${sources[h.source]} ${esc(h.model)} · ${new Date(h.at).toLocaleString('zh-CN',{hour12:false})}</small>
    ${h.intent?`<span>原意　${esc(h.intent)}</span>`:''}
    ${h.quote?`<span>${ruleText(h.quote.rule)} · ${h.quote.price} 铸料</span>`:''}
    ${h.notes.map(n=>`<small class="sun">${esc(n)}</small>`).join('')}</div>`);
  return `<h3>创意草稿</h3>${ideas.join('')||'<small>尚未解锁的创意会留在这里。</small>'}
    <h3>最近的铸造记录</h3>${records.join('')||'<small>还没有创作。</small>'}`;
}

function growth(s){
  const h=s.hero;
  return `<div class="quote-box">
    <h2>瞌睡猫 · ${esc(h.personality)}</h2>
    <p>冒险 ${h.adventures} 次 · 获胜 ${h.wins} 场 · 累计 ${h.xp} 星</p>
    <p>好梦回甘　每次苏醒回复 3 点生命</p>
    <small>本命位 ${s.bond_slots} / 3 · 前 ${h.free_signatures} 张免持有槽 · 自创容量 ${s.progress.capacity} / 9</small>
    <small>本命位在 ${s.rules.bondAt.join('、')} 星开放。${s.rules.freeAt.join('、')} 星依次减免本命占用。收集发现扩充自创容量。</small>
    </div><h3>创作能力 · 已开放 ${s.progress.opened.length} 种</h3>
    <p>${s.progress.opened.map(k=>kinds[k]).join(' · ')}</p>
    <small>${Object.entries(s.unlocks).filter(([,n])=>n>0).map(([k,n])=>kinds[k]+' 还差 '+n+' 星').join(' · ')||'本版能力全部解锁'}</small>
    <h3>记住的教导</h3>${h.lessons.map(l=>`<div class="entry">${teaching(l,s)}<small>${esc(h.phrases[l.uid])}</small></div>`).join('')||'<small>在营地教它第一句。</small>'}
    <h3>最近的战斗</h3><p>${[...h.memory].reverse().map(esc).join('　·　')||'从星落林地出发吧。'}</p>`;
}

export function collection(s,tab='book') {
  const slots={book:'技能蓝图',past:'创意与历史',badges:'奇效与成就',cat:'瞌睡猫'};
  const h=s.hero;
  const tabs=Object.entries(slots).map(([k,v])=>btn('book-tab',v,k===tab?'active':'',`data-id="${k}"`)).join('');
  const discoveries=`<h3>已发现 ${h.achievements.length} / ${s.badge_count} · 已收藏 ${h.favorites.length}</h3>
    ${badges(s,h.achievements)}${h.achievements.length<s.badge_count?'<small>更多奇效还藏在战斗中。试试只靠睡觉获胜。</small>':''}`;
  return modalTitle('我的图鉴')+`<div class="modal-body"><div class="segments">${tabs}</div>
    ${tab==='past'?past(s):tab==='cat'?growth(s):tab==='badges'?discoveries:book(s)}</div>`;
}

export function playback(b,ui){
  clearInterval(ui.playback);
  ui.playbackIndex=0;
  ui.playbackPaused=false;
  function update(){
    const panel=document.getElementById('playback');
    if(!panel){clearInterval(ui.playback);return;}
    if(ui.playbackIndex>=b.events.length){clearInterval(ui.playback);return;}
    const e=b.events[ui.playbackIndex++];
    panel.innerHTML=`<small>回合 ${e.turn}　${ui.playbackIndex} / ${b.events.length}</small>
    <h2>${describe(e)}</h2><p>${eventText(e)}</p>
    <div class="meter"><i style="width:${ui.playbackIndex/b.events.length*100}%"></i></div>`;
  }
  ui.playback=setInterval(()=>{if(!ui.playbackPaused)update();},610);
  return modalTitle('回放过程',esc(b.foe.name)+' · 重播记录，不重算胜负')+
    `<div class="modal-body"><div id="playback" class="quote-box"><small>从第 1 回合开始…</small></div>
     <div class="row">${btn('playback-toggle','暂停回放','small-btn')}${btn('event','返回记录','ghost')}</div>
     <small id="playback-state">只读回放，不改动存档。</small></div>`;
}
