const app = document.getElementById('app');

const ASPECT = 414.23 / 1134.69; // setup-pose bounds from the skeleton
const GAP = 14;
const EDGE = 8;
const MIN_W = 85;
const MAX_W = 760;
const HEIGHT_RATIO = 1.5;
const BELOW_FOLD = 0.06;

let host = null;
let player = null;
let loaded = false;
let failed = false;
let watchedFrame = null;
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
  const feetY = r.bottom + r.height * 0.07;
  const maxH = (feetY - 24) / (1 - BELOW_FOLD);
  w = Math.min(w, maxH * ASPECT);
  const h = w / ASPECT;
  const top = feetY - h * (1 - BELOW_FOLD);
  const left = EDGE + Math.max(0, (free - w) * 0.22) + Math.min(44, r.width * 0.08);
  return { left, top, w, h };
}

function feetFraction() {
  try {
    const vp = player && player.currentViewport;
    const anim = player && player.calculateAnimationViewport('animation');
    if (!vp || !anim || !vp.height) return null;
    return (vp.y + vp.height - anim.y) / vp.height;
  } catch (e) { return null; }
}

function place() {
  if (!host) return;
  const m = measure();
  if (!m) {
    host.classList.remove('show');
    return;
  }
  const r0 = app.getBoundingClientRect();
  let top = m.top;
  const frac = feetFraction();
  const fr = app.querySelector('.frame');
  if (frac && fr) {
    const fb = fr.getBoundingClientRect();
    const plankY = fb.bottom + fb.height * 0.01;
    top = plankY - frac * m.h - r0.top;
  }
  const css = {
    left: `${m.left - r0.left}px`,
    top: `${top}px`,
    width: `${m.w}px`,
    height: `${m.h}px`,
  };
  for (const k in css) if (host.style[k] !== css[k]) host.style[k] = css[k];
  if (loaded) host.classList.add('show');
}


function lockViewport() {
  // one fixed viewport = union of all animation bounds + pad → static camera,
  // nothing ever clips, no zoom transitions
  try {
    const names = ['animation'];
    let x0 = 1e9, y0 = 1e9, x1 = -1e9, y1 = -1e9;
    for (const n of names) {
      const v = player.calculateAnimationViewport(n);
      if (!isNaN(v.x)) {
        x0 = Math.min(x0, v.x); y0 = Math.min(y0, v.y);
        x1 = Math.max(x1, v.x + v.width); y1 = Math.max(y1, v.y + v.height);
      }
    }
    let w = x1 - x0, h = y1 - y0;
    // viewport previously spanned union of animation+cheer+groove (~1.28x taller).
    // grow the rect ~1.25x to restore the same on-screen size now that only
    // the idle clip remains.
    const cx = (x0 + x1) / 2, cy = (y0 + y1) / 2;
    w *= 2.15; h *= 2.2;
    x0 = cx - w / 2; y0 = cy - h / 2;
    const vp = {
      x: x0 - w * 0.22, y: y0 - h * 0.24,
      width: w * 1.44, height: h * 1.3,
      padLeft: 0, padRight: 0, padTop: 0, padBottom: 0,
    };
    player.previousViewport = vp;
    player.currentViewport = vp;
  } catch (e) {}
}

function mount() {
  if (host || failed || reducedMotion() || typeof spine === 'undefined') return;
  if (!measure()) return;
  host = document.createElement('div');
  host.id = 'baba';
  host.setAttribute('aria-hidden', 'true');
  app.append(host);
  place();
  try {
    player = new spine.SpinePlayer(host, {
      jsonUrl: './design/baba/baba.json',
      atlasUrl: './design/baba/baba.atlas',
      animation: 'animation',
      showControls: false,
      alpha: true,
      backgroundColor: '#00000000',
      premultipliedAlpha: true,
      error: () => { failed = true; host.remove(); host = null; player = null; },
      success: () => {
        loaded = true;
        window.__baba = { player, measure, feetFraction: () => feetFraction() };
        lockViewport();
        place();
      },
    });
  } catch (e) {
    failed = true;
    host.remove();
    host = null;
    player = null;
  }
}

let scheduled = false;
const schedule = () => {
  if (scheduled) return;
  scheduled = true;
  queueMicrotask(() => {
    scheduled = false;
    if (host && !host.isConnected) { host = null; loaded = false; player = null; }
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
