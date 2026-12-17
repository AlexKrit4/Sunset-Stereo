const app = document.getElementById('app');

const ASPECT = 506 / 1524; // cropped artwork footprint
const GAP = 14;
const EDGE = 8;
const MIN_W = 85;
const MAX_W = 760;
const HEIGHT_RATIO = 1.5;
const SRC = new URL('./stereo-girl-v9.png', import.meta.url).href;

let host = null;
let img = null;
let loaded = false;
let failed = false;
let watchedFrame = null;
let winTimer = 0;
const frameWatcher = new ResizeObserver(place);

const reducedMotion = () => matchMedia('(prefers-reduced-motion: reduce)').matches;

function measure() {
  if (innerWidth < 560 || innerHeight < 300) return null;
  if (app.querySelector('.boot, .intro')) return null;
  const f = app.querySelector('.frame');
  if (!f) return null;
  const r = f.getBoundingClientRect();
  const free = r.left - GAP - EDGE + r.width * 0.45; // allow her to overlap the frame's left edge
  if (free < MIN_W || !r.width) return null;
  let w = Math.min(r.height * HEIGHT_RATIO * ASPECT, MAX_W, free);
  // feet stand on the wooden plank below the frame
  const plankY = r.bottom + r.height * 0.01;
  const maxH = plankY - 24;
  w = Math.min(w, maxH * ASPECT);
  const h = w / ASPECT;
  const top = plankY - h;
  const left = EDGE + Math.max(0, (free - w) * 0.22) + Math.min(44, r.width * 0.08);
  return { left, top, w, h };
}

function place() {
  if (!host) return;
  const m = measure();
  if (!m) {
    host.classList.remove('show');
    return;
  }
  const r0 = app.getBoundingClientRect();
  const css = {
    left: `${m.left - r0.left}px`,
    top: `${m.top - r0.top}px`,
    width: `${m.w}px`,
    height: `${m.h}px`,
  };
  for (const k in css) if (host.style[k] !== css[k]) host.style[k] = css[k];
  if (loaded) host.classList.add('show');
}

function mount() {
  if (host || failed || reducedMotion()) return;
  if (!measure()) return;
  host = document.createElement('div');
  host.id = 'baba';
  host.setAttribute('aria-hidden', 'true');
  img = new Image();
  img.alt = '';
  img.decoding = 'async';
  img.src = SRC;
  img.addEventListener('load', () => {
    loaded = true;
    window.__baba = { measure, feetFraction: () => 1 };
    place();
  });
  img.addEventListener('error', () => {
    failed = true;
    host?.remove();
    host = null;
    img = null;
  });
  host.append(img);
  app.append(host);
  place();
}

app.addEventListener('stereo:win', ({ detail }) => {
  if (!loaded || !host?.classList.contains('show') || reducedMotion() || document.hidden) return;
  host.classList.remove('win', 'win-big');
  void host.offsetWidth;
  host.classList.add(detail.big ? 'win-big' : 'win');
  clearTimeout(winTimer);
  winTimer = setTimeout(() => host.classList.remove('win', 'win-big'), detail.big ? 950 : 700);
});

let scheduled = false;
const schedule = () => {
  if (scheduled) return;
  scheduled = true;
  queueMicrotask(() => {
    scheduled = false;
    if (host && !host.isConnected) { host = null; loaded = false; img = null; }
    if (!host && !failed) mount();
    place();
    const f = app.querySelector('.frame');
    if (f !== watchedFrame) {
      frameWatcher.disconnect();
      watchedFrame = f;
      if (f) frameWatcher.observe(f);
    }
  });
};

new MutationObserver(muts => {
  if (muts.some(m => !host || (m.target !== host && !host.contains(m.target)))) schedule();
}).observe(app, { childList: true, subtree: true, attributes: true, attributeFilter: ['class', 'style'] });
addEventListener('resize', schedule);
schedule();
