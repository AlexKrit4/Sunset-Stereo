const motion = matchMedia('(prefers-reduced-motion: reduce)');
const scene = document.createElement('div');
scene.className = 'beach-motion';
scene.setAttribute('aria-hidden', 'true');
const foreground = document.createElement('div');
foreground.className = 'beach-foreground';
foreground.setAttribute('aria-hidden', 'true');
let requested = false;

// Tempo and phase are measured from the supplied audio loops.
// Base pulses once every two 98 BPM beats, bonus once per 108.135 BPM beat.
const beatTracks = {
  base: { rate: 98 / 60 / 2, offset: 0.014 },
  bonus: { rate: 108.1352 / 60, offset: 0.0947 },
};
let speakers = [];
let beatRaf = 0;
let lastPulse = -1;

function setPulse(pulse) {
  const value = Math.round(Math.max(0, Math.min(1, pulse)) * 1000) / 1000;
  if (value === lastPulse) return;
  lastPulse = value;
  for (const speaker of speakers) speaker.style.setProperty('--pulse', value);
}

function beatTick() {
  beatRaf = requestAnimationFrame(beatTick);
  const music = window.__sunsetMusic;
  const audio = music?.getActiveAudio?.();
  const config = beatTracks[music?.getTrack?.()];
  const time = audio?.currentTime;
  if (!audio || !config || !Number.isFinite(time) || audio.paused || audio.readyState < 2 || music.isMuted?.() || music.isSuspended?.() || (music.getVolume?.() ?? 0) <= 0.001) {
    setPulse(0);
    return;
  }
  const beat = (time - config.offset) * config.rate;
  const phase = beat - Math.floor(beat);
  setPulse(Math.pow(1 - phase, 2.2));
}

function startBeatSync() {
  if (beatRaf || motion.matches || !speakers.length) return;
  lastPulse = -1;
  setPulse(0);
  beatRaf = requestAnimationFrame(beatTick);
}

function stopBeatSync() {
  if (beatRaf) cancelAnimationFrame(beatRaf);
  beatRaf = 0;
  setPulse(0);
}

const asset = name => new URL(`./${name}?v=13`, import.meta.url);

function image(name, className) {
  const sprite = new Image();
  sprite.alt = '';
  sprite.className = className;
  sprite.src = asset(name);
  return sprite;
}

async function mount() {
  if (requested || motion.matches) return;
  requested = true;
  try {
    const response = await fetch(asset('beach-layers.json'));
    if (!response.ok) return;
    const { size: [width, height], layers } = await response.json();
    const art = document.createElement('div');
    art.className = 'beach-art';
    art.style.setProperty('--art-ratio', width / height);
    const foregroundArt = document.createElement('div');
    foregroundArt.className = 'beach-art';
    foregroundArt.style.setProperty('--art-ratio', width / height);
    const plate = image('beach-plate.webp', 'beach-plate');
    art.append(plate);
    for (const [name, [x, y, w, h, px, py]] of Object.entries(layers)) {
      const sprite = image(`${name}.png`, `beach-layer ${name}`);
      sprite.style.left = `${x / width * 100}%`;
      sprite.style.top = `${y / height * 100}%`;
      sprite.style.width = `${w / width * 100}%`;
      sprite.style.height = `${h / height * 100}%`;
      if (px !== undefined) sprite.style.transformOrigin = `${px / w * 100}% ${py / h * 100}%`;
      (name === 'palm-west' || name === 'palm-west-joint' ? foregroundArt : art).append(sprite);
    }
    await Promise.all([...art.children, ...foregroundArt.children].map(sprite => sprite.decode()));
    scene.append(art);
    document.body.prepend(scene);
    foreground.append(foregroundArt);
    document.body.append(foreground);
    speakers = [...art.querySelectorAll('.beach-layer[class*="speaker-"]')];
    lastPulse = -1;
    setPulse(0);
    startBeatSync();
  } catch {
    // Leave the still background in place if an asset cannot be loaded.
  }
}

document.addEventListener('visibilitychange', () => {
  if (document.hidden) setPulse(0);
});
motion.addEventListener('change', () => {
  if (motion.matches) stopBeatSync();
  else {
    mount();
    startBeatSync();
  }
});
mount();
