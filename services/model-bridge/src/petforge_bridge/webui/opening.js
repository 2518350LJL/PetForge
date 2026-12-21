// 题辞与游戏的时钟分离。结束前不会读取存档、启动自动回合或发出声音。
const marker = 'petforge.opening.v1';
const keys = new Set(['Escape', 'Enter', 'Space']);

function hasPlayed() {
  try {
    return sessionStorage.getItem(marker) === 'seen';
  } catch {
    return performance.getEntriesByType('navigation')[0]?.type === 'reload';
  }
}

export function playOpening() {
  const screen = document.querySelector('#opening');
  if (!screen || hasPlayed()) {
    screen?.remove();
    return Promise.resolve();
  }

  return new Promise(resolve => {
    const listeners = new AbortController();
    const options = {signal: listeners.signal, capture: true};
    const reduced = matchMedia('(prefers-reduced-motion: reduce)').matches;
    const timeout = window.setTimeout(finish, reduced ? 5100 : 6950);

    function finish() {
      window.clearTimeout(timeout);
      listeners.abort();
      try {
        sessionStorage.setItem(marker, 'seen');
      } catch {
        // 隐私模式下仍能离线游玩。
      }
      screen.remove();
      resolve();
    }

    screen.addEventListener('click', finish, options);
    window.addEventListener('keydown', event => {
      if (!keys.has(event.code) || event.repeat) return;
      event.preventDefault();
      event.stopImmediatePropagation();
      finish();
    }, options);
    screen.setAttribute('data-playing', '');
  });
}
