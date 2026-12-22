// 客户端事件时间线：只负责把服务端已结算的真实事件按顺序演出来，绝不改结算。
// 这里的 before/after 全部来自服务端事件；算错也只影响画面，不影响存档。

const FIELD = {
  cast: 'energy', regen: 'energy', energy: 'energy',
  cost: 'hp', damage: 'hp', hit: 'hp', heal: 'hp', dream_heal: 'hp',
  reflect: 'hp', burn_hit: 'hp', dream_hit: 'hp', wake_hit: 'hp', break_back: 'hp',
  guard: 'guard', absorb: 'guard', wake_guard: 'guard', echo_guard: 'guard', sleep_guard: 'guard',
  attack: 'attack', defense: 'defense', speed: 'speed', focus: 'crit'
};

const HIT = new Set(['damage', 'hit', 'reflect', 'burn_hit', 'dream_hit', 'wake_hit', 'break_back']);
const COUNTER = new Set(['reflect', 'break_back', 'wake_hit', 'dream_hit']);
const GUARD_UP = new Set(['guard', 'wake_guard', 'echo_guard', 'sleep_guard']);

// 每个事件的一帧：从结算前快照开始，按事件里的 before/after 顺序推进。
export function displayFrames(before, events) {
  let b = structuredClone(before);
  const frames = [];
  for (const e of events) {
    if (e.before !== null && e.before !== undefined && e.after !== null && e.after !== undefined) {
      const field = FIELD[e.kind];
      if (field && (e.target === 'pet' || e.target === 'foe')) {
        b[e.target] = { ...b[e.target], [field]: e.after };
      }
    }
    if (e.kind === 'break' && e.target === 'pet') b.pet = { ...b.pet, guard: 0 };
    if (e.kind === 'sleep') b = { ...b, asleep: e.amount || 1 };
    if (e.kind === 'wake') b = { ...b, asleep: 0 };
    if (e.kind === 'dodge') b = { ...b, dodge: e.amount || 1 };
    if (e.kind === 'evade') b = { ...b, dodge: Math.max(0, (b.dodge || 0) - 1) };
    if (e.kind === 'stun') b = { ...b, stun: e.amount || 1 };
    if (e.kind === 'burn') b = { ...b, burn_ticks: 2 };
    frames.push(structuredClone(b));
  }
  return frames;
}

export function popFor(e) {
  if (HIT.has(e.kind) && e.amount) {
    return { text: '−' + e.amount, cls: 'damage-pop' + (COUNTER.has(e.kind) ? ' counter-pop' : ''), target: e.target };
  }
  if (GUARD_UP.has(e.kind) && e.amount) return { text: '护盾 +' + e.amount, cls: 'guard-pop', target: 'pet' };
  if (e.kind === 'absorb' && e.amount) return { text: '护盾 −' + e.amount, cls: 'guard-pop', target: 'pet' };
  if (['heal', 'dream_heal'].includes(e.kind) && e.amount) return { text: '+' + e.amount, cls: 'heal-pop', target: 'pet' };
  if (['evade', 'dodge'].includes(e.kind)) return { text: '闪避', cls: 'evade-pop', target: 'pet' };
  if (e.kind === 'break') return { text: '护盾破裂', cls: 'guard-pop', target: 'pet' };
  if (e.kind === 'sleep') return { text: '入睡', cls: 'status-pop', target: 'pet' };
  if (e.kind === 'wake') return { text: '苏醒', cls: 'status-pop', target: 'pet' };
  return null;
}

export function beatMs(e) {
  return ({ cast: 180, move: 280, hit: 300, damage: 300, guard: 260, absorb: 260, heal: 260, result: 420 })[e.kind] || 220;
}

export function tone(e) {
  if (HIT.has(e.kind) || e.kind === 'damage') return [105, 0.18, 'square', 0.025];
  if (['guard', 'wake_guard', 'echo_guard', 'sleep_guard', 'absorb'].includes(e.kind)) return [520, 0.12, 'triangle', 0.04];
  if (['heal', 'dream_heal'].includes(e.kind)) return [680, 0.12, 'triangle', 0.035];
  if (['evade', 'dodge'].includes(e.kind)) return [880, 0.08, 'triangle', 0.03];
  if (e.kind === 'move') return [255, 0.18, 'square', 0.025];
  if (e.kind === 'sleep') return [220, 0.3, 'sine', 0.03];
  if (e.kind === 'wake') return [620, 0.2, 'triangle', 0.035];
  if (e.kind === 'cast') return [410, 0.06, 'triangle', 0.025];
  return null;
}
