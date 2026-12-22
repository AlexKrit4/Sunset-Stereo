// Decoration only: native game controls, amounts and round logic stay in the game.
import { coinFountain } from './win-coins.js?v=4';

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

function mountBoot(boot) {
  if (!boot || boot === lastBoot) return;
  lastBoot = boot;
  const preview = boot.querySelector('.preview');
  if (preview) {
    preview.src = logo;
    preview.alt = 'Sunset Stereo';
  }
  const card = boot.querySelector('.card');
  if (!card || card.querySelector('.cartoon-loading-track')) return;
  const track = document.createElement('div');
  track.className = 'cartoon-loading-track';
  track.setAttribute('aria-hidden', 'true');
  preview?.after(track);
  const studio = new Image();
  studio.className = 'cartoon-studio';
  studio.src = new URL('../../big-fathers-logo.png', import.meta.url).href;
  studio.alt = 'Big Fathers';
  card.append(studio);
}

const VOLUME_ROWS = [
  { key: 'music', label: 'Music', aria: 'Music volume', fallback: 34 },
  { key: 'sound', label: 'Sounds', aria: 'Sound volume', fallback: 100 },
];

function mountVolumeSliders() {
  const tray = app.querySelector('.dock .tray');
  if (!tray) return;
  const levels = window.__sunsetAudioLevels;
  for (const rowDef of VOLUME_ROWS) {
    let row = tray.querySelector('.music-volume[data-channel="' + rowDef.key + '"]');
    if (!row) {
      row = document.createElement('label');
      row.className = 'music-volume';
      row.dataset.channel = rowDef.key;
      row.innerHTML = '<span class="music-volume-label">' + rowDef.label + '</span><span class="music-volume-value">' + rowDef.fallback + '%</span><input type="range" min="0" max="100" step="1" value="' + rowDef.fallback + '" aria-label="' + rowDef.aria + '">';
      tray.append(row);
      const input = row.querySelector('input');
      const value = row.querySelector('.music-volume-value');
      input.addEventListener('input', () => {
        const pct = Math.min(100, Math.max(0, Number(input.value) || 0));
        value.textContent = pct + '%';
        const api = window.__sunsetAudioLevels;
        if (!api) return;
        if (rowDef.key === 'music') api.setMusicVolume(pct / 100);
        else api.setSoundVolume(pct / 100);
      });
    }
    const input = row.querySelector('input');
    const value = row.querySelector('.music-volume-value');
    if (!levels || !input || !value) continue;
    const level = rowDef.key === 'music' ? levels.getMusicVolume() : levels.getSoundVolume();
    const pct = Math.round(level * 100);
    if (document.activeElement !== input && Number(input.value) !== pct) input.value = String(pct);
    const text = pct + '%';
    if (value.textContent !== text) value.textContent = text;
  }
}

function update() {
  raf = 0;
  const boot = app.querySelector('.boot');
  const intro = app.querySelector('.intro');
  mountBoot(boot);
  mountVolumeSliders();
  const pct = boot?.querySelector('.pct');
  const track = boot?.querySelector('.cartoon-loading-track');
  if (pct && track) {
    const progress = Number.parseFloat(pct.textContent);
    track.style.setProperty('--load-progress', `${Number.isFinite(progress) ? Math.max(0, Math.min(100, progress)) : 0}%`);
  }
  const frame = app.querySelector('.frame');
  const spin = app.querySelector('#spinBtn');
  const busy = !boot && !intro && !!spin?.disabled;
  const phase = boot ? 'loading' : intro ? 'intro' : busy ? 'spinning' : 'ready';
  if (root.dataset.playPhase !== phase) root.dataset.playPhase = phase;
  const feature = !!app.querySelector('.cabinet.feature');
  if (root.classList.contains('stereo-feature') !== feature) root.classList.toggle('stereo-feature', feature);
  const win = app.querySelector('.dock .win');
  const bigWin = app.querySelector('[data-bigwin="1"]');
  updateCoins(bigWin);
  const lit = win?.getAttribute('data-win-lit') === '1';
  if (lit && !lastWin && !boot && !intro) {
    transientClass(frame, 'stereo-win', 900);
    transientClass(win, 'stereo-pop', 650);
    burst(frame, feature);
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
