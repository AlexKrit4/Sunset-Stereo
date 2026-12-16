// Decoration only: native game controls, amounts and round logic stay in the game.
import { coinFountain } from './win-coins.js?v=1';

const root = document.documentElement;
root.classList.add('cartoon-ui');
const app = document.getElementById('app');
const reduceMotion = matchMedia('(prefers-reduced-motion: reduce)');
const logo = new URL('./wordmark.svg', import.meta.url).href;
const updateCoins = coinFountain(schedule);
const image = name => new URL(`../../assets/${name}`, import.meta.url).href;
const ambience = document.createElement('div');
ambience.className = 'cartoon-ambience';
ambience.setAttribute('aria-hidden', 'true');
ambience.innerHTML = '<i></i><i></i><i></i><i></i>';
document.body.prepend(ambience);
const effects = document.createElement('div');
effects.className = 'cartoon-effects';
effects.setAttribute('aria-hidden', 'true');
document.body.append(effects);

let lastWin = false;
let lastBigWin = null;
let lastBurstAt = 0;
let lastBoot = null;
let lastFrame = null;
let raf = 0;
const timers = new Set();
const cleanups = new WeakMap();

function clearAfter(callback, delay) {
  const id = setTimeout(() => {
    timers.delete(id);
    callback();
  }, delay);
  timers.add(id);
  return id;
}

function transientClass(element, name, duration) {
  if (!element || reduceMotion.matches || document.hidden) return;
  const prior = cleanups.get(element);
  if (prior) {
    clearTimeout(prior);
    timers.delete(prior);
  }
  element.classList.remove(name);
  // Restart only on a real game event, never on each value counter update.
  void element.offsetWidth;
  element.classList.add(name);
  cleanups.set(element, clearAfter(() => element.classList.remove(name), duration));
}

function burst(frame, featured = false) {
  if (!frame || reduceMotion.matches || document.hidden || performance.now() - lastBurstAt < 650) return;
  lastBurstAt = performance.now();
  const r = frame.getBoundingClientRect();
  const colors = ['#ffe59a', '#ff9dcc', '#a4f5d6', '#fff3d3'];
  effects.replaceChildren();
  for (let i = 0; i < (featured ? 18 : 12); i++) {
    const right = i % 2;
    const spark = document.createElement('i');
    spark.className = 'cartoon-spark';
    const originX = right ? r.right - 12 : r.left + 12;
    const originY = r.top + r.height * (.15 + (i % 5) * .14);
    spark.style.cssText = `left:${originX}px;top:${originY}px;--dx:${(right ? 1 : -1) * (20 + i % 4 * 14)}px;--dy:${-25 - i % 6 * 12}px;--size:${7 + i % 4 * 3}px;--spark-color:${colors[i % colors.length]};animation-delay:${i % 3 * 45}ms`;
    effects.append(spark);
  }
  clearAfter(() => effects.replaceChildren(), 1200);
}

function mountFrame(frame) {
  if (!frame || frame === lastFrame) return;
  lastFrame = frame;
  if (frame.querySelector('.cartoon-trim')) return;
  const trim = document.createElement('div');
  trim.className = 'cartoon-trim';
  trim.setAttribute('aria-hidden', 'true');
  trim.innerHTML = '<i class="cartoon-bolt"></i>'.repeat(4) +
    `<div class="cartoon-lights">${Array.from({length: 10}, (_, i) => `<i style="--i:${i}"></i>`).join('')}</div>`;
  frame.append(trim);
}

function mountBoot(boot) {
  if (!boot || boot === lastBoot) return;
  lastBoot = boot;
  const preview = boot.querySelector('.preview');
  if (preview) {
    preview.src = logo;
    preview.alt = 'Sunset Stereo';
  }
  const card = boot.querySelector('.card');
  if (!card || card.querySelector('.cartoon-boot-icons')) return;
  const icons = document.createElement('div');
  icons.className = 'cartoon-boot-icons';
  icons.setAttribute('aria-hidden', 'true');
  for (const name of ['cassette-cx8qz6DQ.png', 'vinyl-DQgjB_oS.png', 'wild-hibiscus-BETYazB9.png']) {
    const icon = new Image();
    icon.src = image(name);
    icon.alt = '';
    icons.append(icon);
  }
  preview?.after(icons);
  const track = document.createElement('div');
  track.className = 'cartoon-loading-track';
  track.setAttribute('aria-hidden', 'true');
  icons.after(track);
  const studio = new Image();
  studio.className = 'cartoon-studio';
  studio.src = new URL('../../big-fathers-logo.png', import.meta.url).href;
  studio.alt = 'Big Fathers';
  card.append(studio);
}

function update() {
  raf = 0;
  const boot = app.querySelector('.boot');
  const intro = app.querySelector('.intro');
  mountBoot(boot);
  const pct = boot?.querySelector('.pct');
  const track = boot?.querySelector('.cartoon-loading-track');
  if (pct && track) {
    const progress = Number.parseFloat(pct.textContent);
    track.style.setProperty('--load-progress', `${Number.isFinite(progress) ? Math.max(0, Math.min(100, progress)) : 0}%`);
  }
  const frame = app.querySelector('.frame');
  mountFrame(frame);
  const spin = app.querySelector('#spinBtn');
  const busy = !boot && !intro && !!spin?.disabled;
  const phase = boot ? 'loading' : intro ? 'intro' : busy ? 'spinning' : 'ready';
  if (root.dataset.playPhase !== phase) root.dataset.playPhase = phase;
  const win = app.querySelector('.dock .win');
  const bigWin = app.querySelector('[data-bigwin="1"]');
  updateCoins(bigWin);
  const lit = win?.getAttribute('data-win-lit') === '1';
  if (lit && !lastWin && !boot && !intro) {
    transientClass(frame, 'stereo-win', 900);
    transientClass(win, 'stereo-pop', 650);
    burst(frame, !!app.querySelector('.cabinet.feature'));
    if (!bigWin) app.dispatchEvent(new CustomEvent('stereo:win', { detail: { big: false } }));
  }
  if (bigWin && bigWin !== lastBigWin) {
    app.dispatchEvent(new CustomEvent('stereo:win', { detail: { big: true } }));
  }
  lastBigWin = bigWin;
  lastWin = lit;
}

function schedule() {
  if (!raf) raf = requestAnimationFrame(update);
}
const observer = new MutationObserver(schedule);
observer.observe(app, {
  childList: true,
  subtree: true,
  characterData: true,
  attributes: true,
  attributeFilter: ['class', 'disabled', 'data-win-lit', 'data-bigwin-left', 'data-bigwin-explode'],
});
document.addEventListener('visibilitychange', () => {
  root.dataset.pageHidden = String(document.hidden);
  if (document.hidden) effects.replaceChildren();
  else schedule();
});
reduceMotion.addEventListener('change', () => effects.replaceChildren());
addEventListener('pagehide', () => {
  effects.replaceChildren();
  app.querySelectorAll('.stereo-win,.stereo-pop').forEach(el => {
    el.classList.remove('stereo-win', 'stereo-pop');
  });
  for (const id of timers) clearTimeout(id);
  timers.clear();
  if (raf) cancelAnimationFrame(raf);
  raf = 0;
});
addEventListener('pageshow', schedule);
schedule();
