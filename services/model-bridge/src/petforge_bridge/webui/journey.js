import {btn,icon,esc,modalTitle} from './common.js';

export function homeActions(s,ui) {
  const level=s.expedition.levels[ui.mode]||s.expedition.levels.normal;
  const seed=ui.code||'随机种子';
  return `<div class="main-choices">
    ${btn('setup',icon('gear')+esc(level.title)+'　·　'+esc(seed)+'　›','route-button','aria-label="难度与种子"')}
    ${btn('start',icon('play')+'开始冒险','primary hero-btn','aria-label="开始冒险"')}
    <div class="secondary-actions">
     ${btn('tutorial',icon('paw')+'新手演练','ghost','aria-label="新手演练"')}
     ${btn('library',icon('book')+'图鉴','ghost','aria-label="我的图鉴"')}
    </div>
  </div>`;
}

export function brand(s) {
  const trial=s.practice;
  const label=trial?'退出演练':'冒险菜单';
  return btn(trial?'leave':'menu',
    trial?icon('close')+'退出演练':icon('cat')+'<span>Pet<b>Forge</b></span>'+icon('gear','menu-toggle'),
    trial?'exit-trial':'brand',`title="${label}" aria-label="${label}"`);
}

export function badge(s){
  const {levels,difficulty}=s.expedition;
  return btn('menu',icon('fire')+levels[difficulty].title,'mode-chip '+difficulty,
     `aria-label="查看冒险种子" title="查看种子 · ${esc(s.expedition.code)}"`);
}

export function menu(s) {
  const {levels,difficulty,code}=s.expedition;
  return modalTitle(s.practice?'独立演练':'本次冒险',levels[difficulty].title+' · '+levels[difficulty].hint)+`
    <div class="modal-body">
      <label>冒险种子 · 含难度<div class="inline-title"><code class="challenge-value">${esc(code)}</code><input id="challenge-code" value="${esc(code)}" readonly>
        ${btn('copy-code','复制','primary')}</div></label>
      <small>同版本会重现相同的路线和随机序列。你的成长、带入本命、选择和模型候选仍会影响战局。</small>
      ${s.practice?'<p class="sun">这场演练不写入主档，退出或刷新即结束。</p>':`
        ${btn('sandbox','输入种子试一局','primary')}
        ${btn('tutorial',icon('paw')+'新手演练','ghost','aria-label="新手演练"')}
        <small>演练从空白构筑开始。你的对局暂时停下，回到主档后再继续。</small>`}
      <div class="help-copy">
        <b>怎么操作</b>
        <p>点卡牌暂停并预览，确认后才扣能量。数字 1～4 选牌，空格切换暂停。</p>
        <p>敌人头顶是下一招。看到重击标记，先用盾或闪避。想留牌，暂停后打开出牌设置。</p>
        <p>战后先选遗物，再铸造、教导或试着改一条规则。技能种子用来造卡，冒险种子用来重现路线。</p>
      </div>
      ${btn('close','返回','quiet')}
    </div>`;
}

export function setup(s,ui,trial=false){
  const {levels,previous}=s.expedition;
  const mode=trial?s.expedition.difficulty:ui.mode;
  const value=trial?s.expedition.code:ui.code;
  const list=Object.entries(levels).map(([k,v],i)=>btn('difficulty',
    `<span class="rank">${icon('fire').repeat(i+1)}</span><strong>${v.title}</strong><small>${v.hint}</small>`,
    'difficulty '+k,`data-difficulty="${k}" data-tag="${v.tag}" aria-pressed="${k===mode}"`)).join('');
  return modalTitle(trial?'种子演练':'难度与种子',trial?'临时试局，不读写主档，刷新即退出。':'首战用于熟悉操作。从第二战开始生效，本局不能中途改变。')+`
  <div class="modal-body" id="setup" data-practice="${trial}">
    <div class="difficulty-list">${list}</div>
    <div class="tuning"></div>
    <label>冒险种子 · 可留空随机
      <div class="inline-title"><input id="route-code" type="text" maxlength="40" spellcheck="false" autocomplete="off" value="${esc(value)}" placeholder="例如 22、MOON 或 PF1-H-22">
      ${btn('clear-code','随机','small-btn')}</div></label>
    ${previous&&!trial?btn('previous-code','填入上局种子 · '+esc(previous),'small-btn'):''}
    <small>分享码会自动选中原难度。种子固定遭遇、遗物和同条件的随机结果，无法复制别人的存档或真实 AI 回复。</small>
    ${trial?'':`<label class="check"><input id="guide-toggle" type="checkbox" ${ui.wantGuide?'checked':''}> 开局带我学会第一招</label>`}
    ${btn('apply-setup',trial?'进入演练':'保存设置','primary full')}
  </div>`;
}

export function setLevel(s,level){
  const panel=document.querySelector('#setup');
  if(!panel)return;
  const v=s.expedition.levels[level];
  if(!v)return;
  for(const b of panel.querySelectorAll('[data-difficulty]'))b.setAttribute('aria-pressed',String(b.dataset.difficulty===level));
  panel.querySelector('.tuning').textContent=`敌方生命 ${v.hp}%　攻击 ${v.force}%　${v.fury?'第 '+v.fury+' 回合起每轮 +'+v.ramp+' 攻击':'无持续加压'}`;
}
export function matchCode(s,field){
  const result=Object.entries(s.expedition.levels).find(([,level])=>
    field.value.trim().toUpperCase().startsWith(s.expedition.version+'-'+level.tag+'-'));
  if(result)setLevel(s,result[0]);
}

export function readSetup(s){
  const panel=document.querySelector('#setup');
  const mode=panel.querySelector('[aria-pressed="true"]').dataset.difficulty;
  let code=document.querySelector('#route-code').value.normalize('NFKC').trim().toUpperCase();
  if(/^PF\d+-/.test(code)){
    const prefix=s.expedition.version+'-'+s.expedition.levels[mode].tag+'-';
    if(!code.startsWith(prefix))throw new Error('这个分享码的版本或难度无法识别');
    code=code.slice(prefix.length);
    if(!code||/^PF\d+-/.test(code))throw new Error('分享码缺少有效的种子');
  }
  if(code&&(!/^[A-Z0-9一-鿿][A-Z0-9一-鿿-]{0,23}$/.test(code)||code.endsWith('-')))
    throw new Error('请输入 1～24 位中文、字母或数字，中间可带短横线');
  if(/^\d+$/.test(code)&&Number(code)>4294967295)throw new Error('数字种子最大为 4294967295');
  return {difficulty:mode,code};
}

export async function copyCode(){
  const input=document.querySelector('#challenge-code');
  input.select();
  try{
    await navigator.clipboard.writeText(input.value);
    document.querySelector('[data-action=copy-code]').textContent='已复制';
  }catch{
    document.querySelector('[data-action=copy-code]').textContent='按 Ctrl+C';
  }
}
