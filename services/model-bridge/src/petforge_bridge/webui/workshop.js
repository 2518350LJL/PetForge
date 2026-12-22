import {btn,esc,icon,modalTitle,ruleText} from './common.js';
import {getForm,asForm,numbers,buildInput,cloudForm} from './forge.js';
import {lessonInput} from './lessons.js';
import {trace,playback,collection} from './grimoire.js';

export {camp,restoreControls,updateCamp} from './camp.js';
export {collection} from './grimoire.js';

const el=id=>document.getElementById(id);
const val=id=>el(id)?.value||'';

export function trackInput(input,s,ui,render,typing=false){
  if(input.closest('dialog')||s?.run?.phase!=='camp')return;
  if(input.dataset.kind!==undefined&&!typing){
    const row=input.closest('.effect-row');
    row.querySelector('.number-slot').innerHTML=numbers(input.value,Number(input.dataset.kind));
  }
  if(el('forge-name'))ui.form=getForm();
  if(el('lesson-name'))ui.lesson=lessonInput();
  if(input.id==='process'&&!typing){
    ui.process=input.value;ui.materials=[];render();
  }
  if(input.id==='mat0'||input.id==='mat1')ui.materials=[val('mat0'),val('mat1')];
}

function confirmBox(title,text,action,label,extra=''){
  return modalTitle(title)+`<div class="modal-body"><p>${text}</p>
    <div class="row">${btn('close','返回','ghost')}${btn(action,label,'primary',extra)}</div></div>`;
}
function mcp(){
  return modalTitle('连接外接助手')+`<div class="modal-body">
    <p>在支持 MCP 的宿主中配置本机 stdio 服务。工作目录选 PetForge 根目录，使用以下相对命令和参数。</p>
    <code>.venv/Scripts/python.exe -I -B -m petforge_bridge.mcp_server</code>
    <p>在这里选择「发给助手」，再请助手读取 current_wish 并通过 offer_skill 交回一份候选。请勿把密钥填在愿望里。</p>
    <small>只共享你这次的愿望与解锁范围。宿主管理推理费用，铸造仍由你确认。</small>
    ${btn('close','知道了','primary')}</div>`;
}

export async function campAction(ctx){
  const {button,state:s,send,modal,close,notice,rpc,render,ui}=ctx;
  const action=button.dataset.action,id=button.dataset.id;
  const r=s.run,token=r.draft?.token||r.wish?.token;
  const swap=patch=>{Object.assign(ui,patch);render();};
  const actClose=async(op,data={})=>{
    const after=await send(op,data);
    if(after)close();
    return after;
  };
  switch(action){
    case 'tab':{
      if(s.job&&id!=='craft')return notice('请先确认或取消当前加工');
      swap({tab:id,lessonPreview:null});return;
    }
    case 'new':return swap({tab:'forge'});
    case 'source':return swap({source:id});
    case 'idea':{
      const form=getForm(),name=form.name.trim()||'起床气';
      return send('forge',{source:'manual',name,intent:'醒来时反弹睡眠期间实伤的两倍，无伤时回血',
        manual:{name,energy:3,element:form.element||'水',effects:[{kind:'dream',percent:200}]}});
    }
    case 'take-loot':return send('take',{uid:button.dataset.loot});
    case 'depart':{
      if(r.wish||s.job)return notice('请先完成或取消当前铸造');
      if(r.offers.length)return modal(confirmBox('还有遗物可选','现在出发会放弃本次免费遗物。','skip-loot','直接出发'));
      return send('start');
    }
    case 'skip-loot':return actClose('start');
    case 'mcp':return modal(mcp());
    case 'model':return modal(cloudForm(s));
    case 'configure':{
      const settings={endpoint:val('endpoint').trim(),key:val('secret').trim(),limit:Number(val('quota')),
        consent:el('consent').checked,model:val('model-id').trim()};
      el('secret').value='';
      if(await actClose('configure',settings))notice('本次授权已启用，尚未发出模型请求');
      return;
    }
    case 'offline':return actClose('offline');
    case 'add-effect':case 'remove-effect':{
      const form=getForm();
      const available=s.progress.opened.find(k=>!form.effects.some(e=>e.kind===k));
      const effects=action==='add-effect'?[...form.effects,{kind:available}]:form.effects.filter((_,i)=>i!==Number(id));
      return swap({form:{...form,effects}});
    }
    case 'invite':case 'forge':{
      if(ui.source==='cloud'&&(!s.cloud.enabled||s.cloud.calls>=s.cloud.limit))return modal(cloudForm(s));
      const data=buildInput(ui,action==='invite');
      if(await send('forge',data))document.getElementById('proposal')?.scrollIntoView({block:'nearest'});
      return;
    }
    case 'cancel':return send('cancel',{token});
    case 'edit-draft':{
      const form=asForm(r.draft);
      if(await send('cancel',{token}))swap({source:'manual',form});
      return;
    }
    case 'retry-idea':{
      if(r.wish||s.job)return notice('请先处理当前铸造');
      close();
      const idea=s.hero.ideas[Number(id)];
      return swap({tab:'forge',source:'manual',form:asForm(idea)});
    }
    case 'reroll':return modal(confirmBox('保留原意再试一次','获得新候选时扣 1 铸料。若选择了外部模型，还可能产生新的服务费用。','reroll-yes','确认重抽'));
    case 'reroll-yes':return actClose('reroll',{token});
    case 'negotiate':return send('negotiate',{token,cost:val('new-cost'),element:val('new-element')});
    case 'confirm':{
      const next=await send('confirm',{token});
      if(next){
        swap({form:{},source:'template'});
        notice(next.run.cards.at(-1).rule.scope==='run'?'整局加成已装备':'已加入本局并设为常驻');
      }
      return;
    }
    case 'sentence':case 'order':return swap({manualTeacher:action==='order',lessonPreview:null});
    case 'example':el('phrase').value=button.textContent;ui.lesson=lessonInput();return;
    case 'add-row':case 'drop-row':{
      const lesson=lessonInput();
      const orders=action==='add-row'?[...lesson.orders,{uid:'wall',when:'low'}]:
        lesson.orders.filter((_,i)=>i!==Number(id));
      return swap({lesson:{...lesson,orders}});
    }
    case 'edit-lesson':{
      const lesson=s.hero.lessons.find(x=>x.uid===val('saved-lesson'));
      if(!lesson)return notice('先选择已保存的教导');
      const orders=lesson.orders.map(({uid,when})=>({uid,when}));
      return swap({manualTeacher:true,lesson:{name:lesson.name,orders,fallback:lesson.fallback},lessonPreview:null});
    }
    case 'test-lesson':{
      const lesson=lessonInput();
      const result=await rpc('test_lesson',lesson);
      return swap({lesson,lessonPreview:result.lesson});
    }
    case 'revise-lesson':return swap({lessonPreview:null});
    case 'save-lesson':
      if(await send('teach',ui.lesson)){swap({lessonPreview:null});notice('教导已经生效，下一战看看它怎么做');}
      return;
    case 'select-lesson':return send('select_lesson',{uid:val('saved-lesson')||null});
    case 'plan':{
      const mode=val('process'),materials=mode==='evolve'?[val('mat0')]:[val('mat0'),val('mat1')];
      return send('plan',{mode,materials});
    }
    case 'commit':{
      const after=await send('commit',{token:s.job.token,choice:Number(id),accept:s.job.mode==='chaos'});
      if(after){
        const out=after.library.at(-1);
        swap({tab:'craft',output:out.card.uid,materials:[]});
        notice(out.failed?'失败品已收进图鉴。也许下一次醒来，它会有用。':'铸造完成');
      }
      return;
    }
    case 'discard':return send('discard',{token:s.job.token});
    case 'undo':return modal(confirmBox('撤销最近一次融合','恢复融合前的材料，收回成品。铸料不退，图鉴与成就保留。此配方本局不能复刻。','undo-yes','消耗 1 个沙漏'));
    case 'undo-yes':
      if(await actClose('undo',{uid:s.latest.product})){swap({output:null});notice('材料已恢复，遗失配方已收录');}
      return;
    case 'pin':return send('pin',{uid:r.pinned===id?null:id});
    case 'release':return modal(confirmBox('分解本局技能','移除这张牌的占用和属性，回收 1 铸料。蓝图保留，产物分解后不能撤销融合。','release-yes','分解这张牌',`data-id="${id}"`));
    case 'release-yes':return actClose('release',{uid:id});
    case 'copy':{
      if(await actClose('copy',{uid:id}))notice('按指定版本复刻完成，已支付 3 铸料');
      return;
    }
    case 'bind':{
      const after=await send('bind',{uid:id});
      if(after)modal(collection(after),true);
      return;
    }
    case 'book-tab':return modal(collection(s,id),true);
    case 'trace':return modal(trace(s,id));
    case 'favorite':{
      const next=await send('favorite',{uid:id});
      if(next)modal(trace(next,id));
      return;
    }
    case 'replay':return modal(playback(ui.review||s.battle,ui));
    case 'playback-toggle':{
      ui.playbackPaused=!ui.playbackPaused;
      button.textContent=ui.playbackPaused?'继续回放':'暂停回放';
      const state=document.getElementById('playback-state');
      if(state)state.textContent=ui.playbackPaused?'已暂停。':'只读回放，不改动存档。';
      return;
    }
  }
}
