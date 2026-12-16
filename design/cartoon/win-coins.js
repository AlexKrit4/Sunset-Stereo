const stages = ['BIG', 'SUPER', 'MEGA', 'EPIC', 'SUNSET'];
const desktop = [
  { burst: 12, stream: 5, interval: 600 },
  { burst: 26, stream: 10, interval: 520 },
  { burst: 52, stream: 19, interval: 450 },
  { burst: 96, stream: 32, interval: 390 },
  { burst: 156, stream: 48, interval: 320 },
];
const mobile = [
  { burst: 8, stream: 3, interval: 600 },
  { burst: 17, stream: 6, interval: 520 },
  { burst: 31, stream: 10, interval: 450 },
  { burst: 52, stream: 16, interval: 390 },
  { burst: 78, stream: 24, interval: 320 },
];
const DESKTOP_LIMIT = 240;
const MOBILE_LIMIT = 112;
const desktopStageLimits = [22, 48, 88, 132, 220];
const mobileStageLimits = [14, 28, 45, 66, 92];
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
  let dpr = 1;
  let compact = false;
  const coins = Array.from({ length: DESKTOP_LIMIT }, () => ({}));
  let count = 0;

  function reset() {
    cancelAnimationFrame(raf);
    raf = 0;
    phase = -1;
    count = 0;
    canvas?.remove();
    scene = canvas = context = null;
  }

  function resize() {
    if (!scene || !context) return;
    width = scene.clientWidth;
    height = scene.clientHeight;
    compact = width < 680;
    count = Math.min(count, compact ? MOBILE_LIMIT : DESKTOP_LIMIT);
    dpr = Math.min(devicePixelRatio || 1, 1.5);
    canvas.width = width * dpr;
    canvas.height = height * dpr;
    context.setTransform(dpr, 0, 0, dpr, 0, 0);
  }

  function toss(amount, now, finale = false) {
    const level = Math.min(phase, stages.length - 1);
    const limit = finale ? (compact ? MOBILE_LIMIT : DESKTOP_LIMIT)
      : (compact ? mobileStageLimits : desktopStageLimits)[level];
    for (let i = 0; i < amount && count < limit; i++) {
      const coin = coins[count++];
      const depth = Math.random();
      const direction = Math.random() > .5 ? 1 : -1;
      coin.time = now + Math.random() * (330 + level * 45);
      coin.x = .5 + (Math.random() - .5) * (.34 + level * .13);
      coin.vx = direction * (.065 + Math.random() * .23);
      coin.vy = 1.02 + Math.random() * (.89 + level * .055) + level * .06;
      coin.size = (compact ? 17 : 26) + depth * (compact ? 23 : 36);
      coin.opacity = .58 + depth * .42;
      coin.spin = (21 + Math.random() * 30) * direction;
      coin.frame = Math.random() * frames;
      coin.tilt = (Math.random() - .5) * 1.5;
      coin.roll = (Math.random() - .5) * 3;
    }
  }

  function draw(now) {
    raf = 0;
    if (!scene?.isConnected || motion.matches || document.hidden) {
      reset();
      return;
    }
    context.setTransform(dpr, 0, 0, dpr, 0, 0);
    context.clearRect(0, 0, width, height);
    if (phase >= 0 && phase < stages.length && now >= next) {
      const { stream, interval } = (compact ? mobile : desktop)[phase];
      toss(stream, now);
      next = now + interval;
    }
    for (let i = count - 1; i >= 0; i--) {
      const coin = coins[i];
      const t = (now - coin.time) / 1000;
      if (t < 0) continue;
      const y = 1.06 - coin.vy * t + .93 * t * t;
      if (t > .25 && y > 1.13) {
        coins[i] = coins[--count];
        coins[count] = coin;
        continue;
      }
      const x = coin.x + coin.vx * t;
      if (x * width < -coin.size || x * width > width + coin.size || y * height < -coin.size || y * height > height + coin.size) continue;
      const frame = ((Math.floor(coin.frame + t * coin.spin) % frames) + frames) % frames;
      const angle = coin.tilt + coin.roll * t;
      const cos = Math.cos(angle) * dpr;
      const sin = Math.sin(angle) * dpr;
      context.setTransform(cos, sin, -sin, cos, x * width * dpr, y * height * dpr);
      context.globalAlpha = coin.opacity;
      context.drawImage(atlas, frame % 6 * tile, Math.floor(frame / 6) * tile, tile, tile,
        -coin.size / 2, -coin.size / 2, coin.size, coin.size);
    }
    if (count || phase < stages.length) raf = requestAnimationFrame(draw);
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
    const settings = (compact ? mobile : desktop)[stage];
    if (settings) {
      toss(settings.burst, now);
      next = now + settings.interval;
    } else {
      toss(compact ? 24 : 44, now, true);
    }
    if (!raf) raf = requestAnimationFrame(draw);
  }

  addEventListener('resize', resize);
  addEventListener('pagehide', reset);
  document.addEventListener('visibilitychange', () => { if (document.hidden) reset(); });
  atlas.addEventListener('load', schedule);
  motion.addEventListener('change', () => { if (motion.matches) reset(); else schedule(); });
  return update;
}
