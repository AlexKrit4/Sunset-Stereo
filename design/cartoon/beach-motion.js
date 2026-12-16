const motion = matchMedia('(prefers-reduced-motion: reduce)');
const scene = document.createElement('div');
scene.className = 'beach-motion';
scene.setAttribute('aria-hidden', 'true');
let requested = false;

const asset = name => new URL(`./${name}?v=2`, import.meta.url);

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
    const plate = image('beach-plate.webp', 'beach-plate');
    art.append(plate);
    for (const [name, [x, y, w, h, px, py]] of Object.entries(layers)) {
      const sprite = image(`${name}.png`, `beach-layer ${name}`);
      sprite.style.left = `${x / width * 100}%`;
      sprite.style.top = `${y / height * 100}%`;
      sprite.style.width = `${w / width * 100}%`;
      sprite.style.height = `${h / height * 100}%`;
      if (px !== undefined) sprite.style.transformOrigin = `${px / w * 100}% ${py / h * 100}%`;
      art.append(sprite);
    }
    await Promise.all([...art.children].map(sprite => sprite.decode()));
    scene.append(art);
    document.body.prepend(scene);
  } catch {
    // Leave the original background in place if an asset cannot be loaded.
  }
}

motion.addEventListener('change', mount);
mount();
