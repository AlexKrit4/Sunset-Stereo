const app = document.getElementById('app');

const ASPECT = 414.23 / 1134.69; // preserve the original character's layout footprint
const GAP = 14;
const EDGE = 8;
const MIN_W = 85;
const MAX_W = 760;
const HEIGHT_RATIO = 1.5;
const BELOW_FOLD = 0.06;
const IDLE = 'animation';

let host = null;
let player = null;
let loaded = false;
let failed = false;
let watchedFrame = null;
let idleBounds = null;
let lastWinVoiceAt = 0;
let bigWinIntroUntil = 0;
const winVoiceUrl = new URL('../../assets/cute-girl-win-1797869443175.mp3', import.meta.url).href;
const winVoices = [];
let winVoiceIndex = 0;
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
    const anim = idleBounds;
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
    const names = [IDLE, 'win-nod', 'win-cheer'];
    let x0 = 1e9, y0 = 1e9, x1 = -1e9, y1 = -1e9;
    for (const n of names) {
      const v = player.calculateAnimationViewport(n);
      if (n === IDLE) idleBounds = v;
      if (!isNaN(v.x)) {
        x0 = Math.min(x0, v.x); y0 = Math.min(y0, v.y);
        x1 = Math.max(x1, v.x + v.width); y1 = Math.max(y1, v.y + v.height);
      }
    }
    let w = x1 - x0, h = y1 - y0;
    const cx = idleBounds.x + idleBounds.width / 2;
    const cy = idleBounds.y + idleBounds.height / 2;
    w = Math.max(idleBounds.width * 2.36, w * 1.08);
    h = Math.max(idleBounds.height * 2.2, h);
    x0 = cx - w / 2; y0 = cy - h / 2;
    const vp = {
      x: x0 - w * 0.22, y: y0 - h * 0.24,
      width: w * 1.44, height: h * 1.3,
      padLeft: 0, padRight: 0, padTop: 0, padBottom: 0,
    };
    player.previousViewport = vp;
    player.currentViewport = vp;
    player.animationState.setAnimation(0, IDLE, true);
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
      jsonUrl: new URL('./stereo-girl-v10.json', import.meta.url).href,
      atlasUrl: new URL('./stereo-girl-v10.atlas', import.meta.url).href,
      animation: IDLE,
      showControls: false,
      alpha: true,
      backgroundColor: '#00000000',
      premultipliedAlpha: true,
      error: () => { failed = true; host.remove(); host = null; player = null; },
      success: () => {
        loaded = true;
        window.__baba = { player, measure, feetFraction: () => feetFraction() };
        lockViewport();
        player.animationState.data.defaultMix = .18;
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

function playWinVoice() {
  if (window.__sunsetMusic?.isMuted?.()) return;
  const now = performance.now();
  if (now - lastWinVoiceAt < 220) return;
  lastWinVoiceAt = now;
  if (!winVoices.length) {
    for (let i = 0; i < 3; i += 1) {
      const audio = new Audio(winVoiceUrl);
      audio.preload = 'auto';
      audio.volume = 0.6;
      winVoices.push(audio);
    }
  }
  const audio = winVoices[winVoiceIndex++ % winVoices.length];
  try { audio.currentTime = 0; } catch (e) {}
  audio.play().catch(() => {});
}

function showGirlReaction(big) {
  if (!loaded || !host?.classList.contains('show') || reducedMotion() || document.hidden) return;
  const state = player.animationState;
  state.setAnimation(0, big ? 'win-cheer' : 'win-nod', false);
  state.addAnimation(0, IDLE, true, 0);
  playWinVoice();
}

app.addEventListener('stereo:bigwin-intro', () => {
  bigWinIntroUntil = performance.now() + 6000;
  showGirlReaction(false);
});

app.addEventListener('stereo:win', ({ detail }) => {
  if (detail.big) {
    bigWinIntroUntil = 0;
    showGirlReaction(true);
    return;
  }
  if (performance.now() < bigWinIntroUntil) return;
  showGirlReaction(false);
});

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
