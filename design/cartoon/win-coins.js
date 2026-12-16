const stages = ['BIG', 'SUPER', 'MEGA', 'EPIC', 'SUNSET'];
const tile = 96;
const frames = 24;
const motion = matchMedia('(prefers-reduced-motion: reduce)');
const atlas = new Image();
atlas.src = new URL('./sunset-coins.webp', import.meta.url).href;

export function coinFountain(schedule) {
  let scene = null;
  let phase = -1;
  let raf = 0;
  let next = 0;
  let canvas;
  let context;
  let width = 0;
  let height = 0;
  let compact = false;
  const coins = [];

  function reset() {
    cancelAnimationFrame(raf);
    raf = 0;
    phase = -1;
    coins.length = 0;
    canvas?.remove();
    scene = canvas = context = null;
  }

  function resize() {
    if (!scene || !context) return;
    width = scene.clientWidth;
    height = scene.clientHeight;
    compact = width < 680;
    const dpr = Math.min(devicePixelRatio || 1, 1.5);
    canvas.width = width * dpr;
    canvas.height = height * dpr;
    context.setTransform(dpr, 0, 0, dpr, 0, 0);
  }

  function toss(count, now) {
    const limit = compact ? 38 : 70;
    for (let i = 0; i < count && coins.length < limit; i++) {
      const depth = Math.random();
      const right = Math.random() > .5;
      const spread = (right ? 1 : -1) * (.07 + Math.random() * .23);
      coins.push({
        time: now + Math.random() * 330,
        x: (right ? .60 : .40) + (Math.random() - .5) * .18,
        vx: spread,
        vy: 1.02 + Math.random() * .91 + phase * .045,
        size: (compact ? 20 : 29) + depth * (compact ? 27 : 36),
        opacity: .58 + depth * .42,
        spin: (21 + Math.random() * 30) * (right ? 1 : -1),
        frame: Math.random() * frames,
        tilt: (Math.random() - .5) * 1.5,
        roll: (Math.random() - .5) * 3,
      });
    }
  }

  function draw(now) {
    raf = 0;
    if (!scene?.isConnected || motion.matches || document.hidden) {
      reset();
      return;
    }
    context.clearRect(0, 0, width, height);
    if (phase >= 0 && phase < stages.length && now >= next) {
      toss((compact ? 4 : 7) + phase, now);
      next = now + 590 - phase * 55;
    }
    for (let i = coins.length - 1; i >= 0; i--) {
      const coin = coins[i];
      const t = (now - coin.time) / 1000;
      if (t < 0) continue;
      const y = 1.06 - coin.vy * t + .93 * t * t;
      if (t > .25 && y > 1.13) {
        coins.splice(i, 1);
        continue;
      }
      const x = coin.x + coin.vx * t;
      const frame = ((Math.floor(coin.frame + t * coin.spin) % frames) + frames) % frames;
      context.save();
      context.translate(x * width, y * height);
      context.rotate(coin.tilt + coin.roll * t);
      context.globalAlpha = coin.opacity;
      context.drawImage(atlas, frame % 6 * tile, Math.floor(frame / 6) * tile, tile, tile,
        -coin.size / 2, -coin.size / 2, coin.size, coin.size);
      context.restore();
    }
    if (coins.length || phase < stages.length) raf = requestAnimationFrame(draw);
  }

  function update(dialog) {
    const title = dialog?.getAttribute('data-bigwin-left');
    const stage = dialog?.getAttribute('data-bigwin-explode') === '1' ? stages.length : stages.indexOf(title);
    if (!dialog || motion.matches || document.hidden) {
      if (scene) reset();
      return;
    }
    if (stage < 0 || !atlas.complete || !atlas.naturalWidth || (scene === dialog && phase === stage)) return;
    if (scene !== dialog) {
      reset();
      scene = dialog;
      canvas = document.createElement('canvas');
      canvas.className = 'stereo-coins';
      canvas.setAttribute('aria-hidden', 'true');
      context = canvas.getContext('2d');
      if (!context) { reset(); return; }
      scene.prepend(canvas);
      resize();
    }
    phase = stage;
    const now = performance.now();
    toss((compact ? 11 : 17) + phase * 3, now);
    next = now + 720;
    if (!raf) raf = requestAnimationFrame(draw);
  }

  addEventListener('resize', resize);
  addEventListener('pagehide', reset);
  document.addEventListener('visibilitychange', () => { if (document.hidden) reset(); });
  atlas.addEventListener('load', schedule);
  motion.addEventListener('change', () => { if (motion.matches) reset(); else schedule(); });
  return update;
}
