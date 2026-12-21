const audioUrls = {
  award: new URL('../assets/bonus-trigger-1797862947356.mp3', import.meta.url).href,
  complete: new URL('./bonus-complete.wav', import.meta.url).href,
};
const artUrls = {
  award: new URL('../assets/sunset-D_Z0Clex.png', import.meta.url).href,
  complete: new URL('../assets/vinyl-DQgjB_oS.png', import.meta.url).href,
};
const russian = (new URLSearchParams(location.search).get('lang') || 'en').toLowerCase().startsWith('ru');
const copy = russian ? {
  award: 'БОНУС ПОЛУЧЕН', complete: 'БОНУС ЗАВЕРШЁН', total: 'ОБЩИЙ ВЫИГРЫШ',
  start: 'НАЧАТЬ', continue: 'ПРОДОЛЖИТЬ', skip: 'ПОКАЗАТЬ ИТОГ',
  spins: 'БЕСПЛАТНЫХ ВРАЩЕНИЙ', plays: 'ДОПОЛНИТЕЛЬНЫХ ХОДОВ',
  hold: 'Выигрышные символы остаются для респина.',
  wild: 'Вайлд на каждом вращении. Выигрышные символы остаются для респина.',
  played: 'Сыграно вращений', socialPlayed: 'Сыграно ходов', result: 'РЕЗУЛЬТАТ БОНУСА',
} : {
  award: 'BONUS AWARDED', complete: 'BONUS COMPLETE', total: 'TOTAL WIN',
  start: 'START', continue: 'CONTINUE', skip: 'SHOW TOTAL',
  spins: 'FREE SPINS', plays: 'EXTRA PLAYS',
  hold: 'Winning symbols hold for a respin.',
  wild: 'A Wild on every spin. Winning symbols hold for a respin.',
  played: 'Spins played', socialPlayed: 'Plays completed', result: 'BONUS RESULT',
};

export async function showBonusScene(options) {
  const award = options.type === 'award';
  const reducedMotion = matchMedia('(prefers-reduced-motion: reduce)').matches;
  const previousFocus = document.activeElement;
  const dialog = document.createElement('dialog');
  dialog.className = `bonus-scene bonus-scene--${options.type}`;
  dialog.setAttribute('aria-labelledby', 'bonus-scene-title');
  dialog.setAttribute('aria-describedby', 'bonus-scene-detail bonus-scene-accessible');
  dialog.innerHTML = `<div class="bonus-scene__rays" aria-hidden="true"></div>
    <div class="bonus-scene__content">
      <img class="bonus-scene__symbol" alt="" />
      <p class="bonus-scene__feature">GOLDEN HOUR</p>
      <h2 id="bonus-scene-title" class="bonus-scene__title"></h2>
      <p class="bonus-scene__result-label"></p>
      <div class="bonus-scene__value" aria-hidden="true"></div>
      <p class="bonus-scene__value-label"></p>
      <p id="bonus-scene-detail" class="bonus-scene__detail"></p>
      <p id="bonus-scene-accessible" class="bonus-scene__accessible sr-only"></p>
      <button class="bonus-scene__continue" type="button"></button>
    </div>`;
  const select = selector => dialog.querySelector(selector);
  const value = select('.bonus-scene__value');
  const button = select('button');
  const amount = options.amount || 0;
  const duration = !award && amount > 0 && !reducedMotion ? 2100 : 0;
  const valueLabel = select('.bonus-scene__value-label');
  select('img').src = artUrls[options.type];
  select('h2').textContent = award ? copy.award : copy.complete;
  select('.bonus-scene__result-label').textContent = award ? '' : options.social ? copy.result : copy.total;
  select('.bonus-scene__detail').textContent = award
    ? options.wild ? copy.wild : copy.hold
    : `${options.social ? copy.socialPlayed : copy.played}: ${options.spins}`;
  if (award && options.social) select('.bonus-scene__detail').textContent = russian
    ? 'Выигрышные символы остаются для повторного хода.'
    : 'Winning symbols hold for an extra play.';
  valueLabel.textContent = award ? options.social ? copy.plays : copy.spins
    : options.bet > 0 ? `${(amount / options.bet).toLocaleString(russian ? 'ru-RU' : 'en-US', {maximumFractionDigits: 2})}×` : '';
  value.style.setProperty('--digits', String(options.formatMoney(amount).length));
  value.textContent = award ? String(options.spins) : options.formatMoney(duration ? 0 : amount);
  select('.bonus-scene__accessible').textContent = award
    ? `${options.spins} ${options.social ? copy.plays : copy.spins}` : options.formatMoney(amount);
  if (!award && amount === 0) dialog.classList.add('bonus-scene--zero');
  const sound = new Audio(audioUrls[options.type]);
  sound.preload = 'auto';
  sound.volume = !award && amount === 0 ? 0.3 : 0.65;
  let frame = 0;
  let unlockTimer;
  let closing = false;
  let counting = duration > 0;
  let resolveScene;
  const completed = new Promise(resolve => { resolveScene = resolve; });
  const startedAt = performance.now();
  const setButton = () => { button.textContent = counting ? copy.skip : award ? copy.start : copy.continue; };
  const finishCount = () => {
    cancelAnimationFrame(frame);
    counting = false;
    value.textContent = options.formatMoney(amount);
    value.classList.add('is-final');
    setButton();
  };
  const count = now => {
    const progress = Math.min(1, (now - startedAt) / duration);
    value.textContent = options.formatMoney(Math.round(amount * (1 - (1 - progress) ** 3)));
    if (progress < 1) frame = requestAnimationFrame(count);
    else finishCount();
  };
  const advance = () => {
    if (closing || button.disabled) return;
    if (counting) {
      finishCount();
      return;
    }
    closing = true;
    button.disabled = true;
    sound.pause();
    dialog.classList.add('is-leaving');
    setTimeout(resolveScene, reducedMotion ? 0 : 220);
  };
  const keydown = event => {
    if (event.key === 'Tab') return;
    event.stopImmediatePropagation();
    if (['Enter', ' ', 'Escape'].includes(event.key)) {
      event.preventDefault();
      if (!event.repeat && !(event.key === ' ' && options.disableSpacebar)) advance();
    }
  };
  const visibility = () => {
    if (document.hidden) sound.pause();
    else if (!closing && !options.muted && !sound.ended) sound.play().catch(() => {});
  };
  const pagehide = () => resolveScene();
  button.disabled = true;
  setButton();
  button.addEventListener('click', advance);
  dialog.addEventListener('cancel', event => { event.preventDefault(); advance(); });
  options.pauseMusic();
  try {
    document.body.append(dialog);
    dialog.showModal();
    window.addEventListener('keydown', keydown, true);
    window.addEventListener('pagehide', pagehide, {once: true});
    document.addEventListener('visibilitychange', visibility);
    if (!options.muted && !document.hidden) sound.play().catch(() => {});
    unlockTimer = setTimeout(() => {
      button.disabled = false;
      button.focus({preventScroll: true});
    }, 600);
    if (counting) frame = requestAnimationFrame(count);
    await completed;
  } finally {
    clearTimeout(unlockTimer);
    cancelAnimationFrame(frame);
    sound.pause();
    sound.removeAttribute('src');
    sound.load();
    window.removeEventListener('keydown', keydown, true);
    window.removeEventListener('pagehide', pagehide);
    document.removeEventListener('visibilitychange', visibility);
    if (dialog.open) dialog.close();
    dialog.remove();
    options.resumeMusic();
    if (previousFocus?.isConnected && !previousFocus.disabled) previousFocus.focus({preventScroll: true});
  }
}
