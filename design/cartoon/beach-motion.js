const names = ['beach-motion', 'cloud-west', 'cloud-east', 'cloud-edge-west', 'cloud-edge-east', 'frond-west', 'frond-east'];
const scene = document.createElement('div');
scene.className = 'beach-motion';
scene.setAttribute('aria-hidden', 'true');
const art = document.createElement('div');
art.className = 'beach-art';
scene.append(art);

const motion = matchMedia('(prefers-reduced-motion: reduce)');
let requested = false;

async function mount() {
  if (requested || motion.matches) return;
  requested = true;
  try {
    const layers = await Promise.all(names.map(async name => {
      const image = new Image();
      image.alt = '';
      image.className = name;
      image.src = new URL(`./${name}.webp`, import.meta.url).href;
      await image.decode();
      return image;
    }));
    art.append(...layers);
    document.body.prepend(scene);
  } catch {
    // Keep the original CSS background if an animated asset fails to load.
  }
}

motion.addEventListener('change', mount);
mount();
