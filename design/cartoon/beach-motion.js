const motion = matchMedia('(prefers-reduced-motion: reduce)');
const scene = document.createElement('div');
scene.className = 'beach-motion';
scene.setAttribute('aria-hidden', 'true');
const foreground = document.createElement('div');
foreground.className = 'beach-foreground';
foreground.setAttribute('aria-hidden', 'true');
let requested = false;

const asset = name => new URL(`./${name}?v=11`, import.meta.url);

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
  } catch {
    // Leave the still background in place if an asset cannot be loaded.
  }
}

motion.addEventListener('change', mount);
mount();
