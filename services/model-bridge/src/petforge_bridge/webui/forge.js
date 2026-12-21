import {btn,icon,esc,element,kinds,sources,options,ruleText,conditions,modalTitle} from './common.js';

const elements=Object.fromEntries([...'金木水火土'].map(k=>[k,k+'系']));
const costs={limit:'每场限次',blood:'损失生命',energy:'提高能量'};
const routes={template:'灵感模板',manual:'手动拼装',external:'外接助手',cloud:'云端'};
const values={
  guard:10,hit:12,attack:3,defense:2,speed:3,focus:4,energy:2,heal:8,drain:7,
  double:5,burn:5,reflect:50,dream:200,stun:1,sleep:1,dodge:1,echo_guard:6,
  wake_hit:10,wake_guard:7,sleep_guard:7,break_back:10
};
function field(kind){
  if(['dodge','stun','sleep'].includes(kind))return 'turns';
  if(['dream','reflect'].includes(kind))return 'percent';
  return 'amount';
}

function sourcesRow(ui){
  return `<div class="segments">${Object.entries(routes).map(([k,v])=>
    btn('source',v,ui.source===k?'active':'',`data-id="${k}"`)).join('')}</div>`;
}

export function numbers(kind,i,previous){
  const units={turns:kind==='dodge'?'次':'轮',percent:'%',amount:'点'};
  return kind in values?`<input type="number" data-value="${i}" aria-label="效果 ${i+1} 数值" value="${previous??values[kind]}" min="1" max="9999"><em>${units[field(kind)]}</em>`:'<small>自动触发</small>';
}

function manual(s,d){
  const pool=Object.fromEntries(s.progress.opened.map(k=>[k,kinds[k]]));
  const effects=d.effects||[{kind:'guard'}];
  const locked=Object.keys(s.unlocks).filter(k=>s.unlocks[k]>0);
  return `<div class="builder">
    <div class="inline-title"><h3>组合效果</h3>${btn('add-effect','＋ 添加效果','small-btn',effects.length>=4?'disabled':'')}</div>
    ${effects.map((v,i)=>`<div class="effect-row">
      <select data-kind="${i}" aria-label="效果 ${i+1}">${options(pool,v.kind)}</select>
      <div class="number-slot">${numbers(v.kind,i,v[field(v.kind)])}</div>
      ${btn('remove-effect',icon('close'),'quiet',`aria-label="移除效果 ${i+1}" data-id="${i}" ${effects.length===1?'disabled':''}`)}
    </div>`).join('')}
    <div class="columns">
      <label>触发条件<select id="when">${options({'':'随时',...conditions},d.when)}</select></label>
      <label>施放代价<select id="fee">${options({'':'只付能量',once:'每战一次',twice:'每战两次',hp:'支付 20% 最大生命'},d.fee)}</select></label>
      <label>能量消耗<input id="energy" type="number" min="1" max="6" value="${d.energy||2}"></label>
    </div>
    <label class="check"><input id="whole-run" type="checkbox" ${d.whole?'checked':''}> 整局装备 · 只可选攻、防、速度、暴击</label>
    ${s.unlocks.dream>0?`<div class="idea"><small>想试试沉睡时攒伤、醒来时爆发？写好名字，先免费留个草稿。</small>${btn('idea','预存蓄梦','small-btn')}</div>`:''}
    ${locked.length?`<small>待解锁　${locked.map(k=>kinds[k]+'（还差 '+s.unlocks[k]+' 星）').join(' · ')}</small>`:''}
  </div>`;
}

export function modelLabel(s){
  const c=s.cloud||{};
  return `<div class="billing">
   <div class="inline-title"><b>${c.enabled?esc(c.model)+' · 已授权':'云端关闭'}</b>${btn('model','配置云端','small-btn')}</div>
   <small>本次授权已发 ${c.calls||0}/${c.limit||0} 次 · 进程已知用量 ${c.tokens||0} tokens · 未知 ${c.unknown||0} 次
   ${c.estimate_chars?' · 上次输入约 '+c.estimate_chars+' 字符':''}。实际金额以服务商账单为准。</small></div>`;
}

function offline(s,d) {
  return `<label>配方<select id="recipe">${options({'auto':'看招名推荐一套配方',...Object.fromEntries(s.recipes.map((t,i)=>[i,t.name+' · '+ruleText(t)]))},d.recipe??'auto')}</select></label>
  <small>本机模板按关键词推荐，可自由改名和换元素。想捏细节，可以手动拼装。</small>`;
}

function pending(s){
  const w=s.run.wish;
  return `<div class="waiting"><div class="forge-spark">${icon('star')}</div>
    <h2>${w.source==='cloud'?'等待云端回应':'等助手把想法带回来'}</h2>
    <p>${esc(w.name)||'给我整个活儿'} · ${esc(w.intent)||'自由发挥'}</p>
    <small>可以先去看图鉴，候选会自动出现。${w.source==='cloud'?'取消不会撤回已经发出的请求。重启后如无回应，可取消再试。':'需要在已连接的 MCP 助手里发起造卡。助手的费用由宿主管理。'}</small>
    ${w.source==='cloud'?modelLabel(s):btn('mcp','如何连接助手','small-btn')}
    ${btn('cancel','取消请求','ghost')}</div>`;
}

export function quoteBox(q){
  return `<div class="quote-box">
    <div class="inline-title"><strong>${element(q.rule.element)} ${esc(q.rule.name)}</strong>
    <span>${q.rule.scope==='run'?'整局':icon('bolt')+q.rule.energy+' 能量'}</span></div>
    <p>${ruleText(q.rule)}</p>
    <small>威力 ${q.power}　/　可承受 ${q.budget} ${q.rare?' · 罕见':''}</small>
    ${q.notes.map(n=>`<small class="sun">${esc(n.replace(/^[a-z_]+/,k=>kinds[k]||k))}</small>`).join('')}
  </div>`;
}

function proposal(s){
  const d=s.run.draft, w=s.run.wish,q=d.quote;
  const lock=d.missing.map(k=>kinds[k]+'还差 '+s.unlocks[k]+' 星');
  const rawMismatch=d.raw.effects.some(e=>e.kind==='sleep_guard')&&!d.raw.effects.some(e=>e.kind==='sleep');
  return `<div id="proposal" class="stack">
    <div class="inline-title"><h3>确认你的新招</h3><small>${sources[d.source]} ${esc(d.model)}</small></div>
    <p class="intent-copy">${esc(d.name)||'给我整个活儿'}${d.intent?' · '+esc(d.intent):''}</p>
    ${quoteBox(q)}
    ${rawMismatch?'<p class="sun">这条规则只在入睡时加盾，需要搭配其他入睡牌。</p>':''}
    ${lock.length?`<p class="sun">${lock.join('，')}。已存入图鉴的创意草稿，解锁后可再铸造。</p>`:''}
    <div class="columns"><label>元素<select id="new-element">${options(elements,q.rule.element)}</select></label>
    <label>强招取舍<select id="new-cost">${options(costs,w.concession)}</select></label>
    ${btn('negotiate','重新估价','ghost')}</div>
    <div class="row wrap">${btn('cancel','放弃','quiet')}
    ${d.source==='manual'?'':btn('reroll','重抽 · 1 铸料','small-btn')}
    ${btn('edit-draft','改一改','small-btn')}</div>
    <div class="quote-foot"><small>确认消耗 1 种子 · ${q.price} 铸料</small>${btn('confirm','确认铸造','primary',lock.length?'disabled':'')}</div>
    ${d.source==='cloud'?modelLabel(s):''}</div>`;
}

export function forgePanel(s,ui){
  if(s.run.draft)return proposal(s);
  if(s.run.wish)return pending(s);
  const d=ui.form||{},kind=ui.source||'template',own=kind==='manual';
  const ai=kind==='external'||kind==='cloud';
  const aiHelp=kind==='cloud'?modelLabel(s):kind==='external'?
    `<div class="inline-title"><small>只把当前愿望交给你连接的 MCP 助手。费用由宿主管理。</small>${btn('mcp','连接说明','small-btn')}</div>`:'';
  const unable=!s.run.seeds||s.progress.used>=s.progress.capacity;
  return `<div class="stack">
     ${sourcesRow(ui)}
     <div class="creation">
       <label>给这招起个名字<input autocomplete="off" id="forge-name" maxlength="24" placeholder="比如，天塌了也是我的被子" value="${esc(d.name)}"></label>
       <label>元素<select id="forge-element">${options(own?elements:{'':'自动',...elements},d.element||(own?'水':''))}</select></label>
     </div>
     ${own?manual(s,d):`<label>补一句想法（选填）<textarea rows="2" maxlength="320" id="intent" placeholder="只写招名也可以。比如，吃到重击时反弹一半。">${esc(d.intent)}</textarea></label>`}
     ${kind==='template'?offline(s,d):aiHelp}
     ${ai?'<small>只发送本次招名、想法和可用规则。服务费用独立于铸料，取消后可能已经计费。</small>':''}
     ${unable?`<p class="sun">${s.run.seeds?'持有槽已满，可以先融合或分解。':'本次种子用完了，下一战胜利后再试。'}</p>`:''}
     <div class="quote-foot">${own?'<small>手动拼装不调用模型</small>':btn('invite',icon('star')+'给我整个活儿','quiet',unable?'disabled':'')}
     ${btn('forge',kind==='external'?'发给助手':kind==='cloud'?'请求云端候选':'生成预览','primary',unable?'disabled':'')}</div>
   </div>`;
}
const val=id=>document.getElementById(id)?.value||'';
export function getForm(){
  const effects=[...document.querySelectorAll('[data-kind]')].map((el,i)=>{
    const key=el.value,n=document.querySelector(`[data-value="${i}"]`);
    return n?{kind:key,[field(key)]:Number(n.value)}:{kind:key};
  });
  return {name:val('forge-name'),intent:val('intent'),element:val('forge-element'),
    recipe:val('recipe'),effects:effects.length?effects:undefined,when:val('when'),
    fee:val('fee'),energy:Number(val('energy')),whole:document.querySelector('#whole-run')?.checked||false};
}
export function asForm(draft){
  const q=draft.quote.rule;
  const uses=q.constraints.find(c=>c.kind==='uses');
  return {name:q.name,element:q.element,energy:q.energy,effects:q.effects,
    when:q.constraints.find(c=>c.kind==='when')?.condition||'',
    fee:uses?(uses.count===1?'once':'twice'):q.constraints.some(c=>c.kind==='blood')?'hp':'',
    whole:q.scope==='run'};
}
export function buildInput(ui,invited){
  const d=getForm(),source=ui.source||'template';
  const data={name:d.name.trim(),intent:d.intent,source,invited,element:d.element||null};
  if(!data.name&&!invited)throw new Error('先给这招起个名字');
  if(source==='manual'){
    const constraints=[];
    if(d.when)constraints.push({kind:'when',condition:d.when});
    if(d.fee)constraints.push(d.fee==='hp'?{kind:'blood',percent:20}:{kind:'uses',count:d.fee==='once'?1:2});
    data.manual={name:data.name,element:d.element,energy:d.energy,scope:d.whole?'run':'battle',effects:d.effects,constraints};
  }
  if(source==='template'&&d.recipe!=='auto'&&!invited)data.index=Number(d.recipe);
  return data;
}

export function cloudForm(s){
  return modalTitle('模型设置','可选 · 不连接也能玩完整四战')+`<div class="modal-body">
    <p>使用你信任的 OpenAI 兼容服务。游戏只在你提交创作时发送愿望和规则。密钥仅保存在本机服务内存，关闭服务后清除。</p>
    ${s.cloud.enabled?btn('offline','关闭云端并清除密钥','ghost'):''}
    <label>服务根地址<input id="endpoint" type="url" autocomplete="off" placeholder="https://服务域名/v1"></label>
    <label>模型名<input id="model-id" autocomplete="off" placeholder="填写服务商提供的模型标识"></label>
    <label>密钥<input id="secret" type="password" autocomplete="new-password"></label>
    <label>本次授权最多请求次数（1–50）<input id="quota" type="number" min="1" max="50" value="3"></label>
    <label class="check"><input id="consent" type="checkbox">我已核对服务地址并同意按服务商规则付费</label>
    <small>重新授权会开始新的次数预算，取消不能退回已产生的服务费用。</small>
    ${btn('configure','启用本次授权','primary')}</div>`;
}
