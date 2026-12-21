const app = document.getElementById('app');
const wordmark = new URL('./cartoon/wordmark.svg', import.meta.url).href;

function parkIntroLogo() {
  const logo = app.querySelector('.intro > .logo');
  const target = app.querySelector('#slotLogo');
  if (!logo || !target) return;
  const rect = target.getBoundingClientRect();
  if (!rect.width) return;
  logo.style.transform = 'none';
  logo.style.left = `${rect.left}px`;
  logo.style.top = `${rect.top}px`;
  logo.style.width = `${rect.width}px`;
  logo.style.height = `${rect.height}px`;
}


function formatBetCost(cost) {
  const ui = window.__stereoUi;
  if (!ui) return `${cost}×`;
  try {
    return ui.format(Math.round(ui.getBet() * cost));
  } catch {
    return `${cost}×`;
  }
}

function syncSuperAnte() {
  const ui = window.__stereoUi;
  const button = app.querySelector('#superAnteBtn');
  if (!ui || !button) return;
  const active = !!ui.getSuperAnte();
  const busy = !!ui.isBusy();
  if (button.classList.contains('on') !== active) button.classList.toggle('on', active);
  if (button.getAttribute('aria-pressed') !== String(active)) button.setAttribute('aria-pressed', String(active));
  if (button.disabled !== busy) button.disabled = busy;
  const meta = button.querySelector('.super-ante-meta');
  const text = active ? 'ACTIVE · ×10' : '×10 · 2 SUNS';
  if (meta && meta.textContent !== text) meta.textContent = text;
}

function ensureSuperAnte() {
  const dock = app.querySelector('.dock');
  const ui = window.__stereoUi;
  if (!dock || !ui) return;
  let button = dock.querySelector('#superAnteBtn');
  if (!button) {
    button = document.createElement('button');
    button.id = 'superAnteBtn';
    button.type = 'button';
    button.className = 'super-ante-toggle';
    button.setAttribute('aria-label', 'Super Ante. Costs 10 times the stake. Guarantees two scatters on reels 2 to 5. RTP 96.4 percent.');
    button.innerHTML = '<span class="super-ante-title">SUPER ANTE</span><span class="super-ante-meta">×10 · 2 SUNS</span>';
    button.addEventListener('click', () => {
      const api = window.__stereoUi;
      if (!api || api.isBusy()) return;
      api.setSuperAnte(!api.getSuperAnte());
      syncSuperAnte();
    });
    dock.appendChild(button);
  }
  syncSuperAnte();
}

function ensureExtraBuyCards() {
  const shop = app.querySelector('.shop');
  if (!shop) return;
  const ui = window.__stereoUi;
  if (!ui) return;
  const old = shop.querySelector('#buyBonus5Card');
  if (old) {
    const prices = {
      'buyBonus5Price': formatBetCost(500),
      'buyBonus6Price': formatBetCost(1000),
      'buyMysteryPrice': formatBetCost(240)
    };
    for (const [id, value] of Object.entries(prices)) {
      const node = shop.querySelector(`#${id}`);
      if (node && node.textContent !== value) node.textContent = value;
    }
    return;
  }
  const grid = shop.querySelector('.grid');
  if (!grid) return;
  const scatterSrc = shop.querySelector('#buyBonusCard .art img')?.src || '';
  const wildSrc = shop.querySelector('#buyWildBonusCard .art img.wild')?.src || '';
  const scatterImgs = (count) => Array.from({length: count}, () => `<img alt="" class="svelte-1k9i1gj" src="${scatterSrc}"/>`).join('');
  const wildImgs = (count) => Array.from({length: count}, () => `<img alt="" class="svelte-1k9i1gj wild" src="${wildSrc}"/>`).join('');
  const extra = document.createElement('div');
  extra.className = 'grid svelte-1k9i1gj stereo-extra-grid';
  extra.innerHTML = `
    <article id="buyBonus5Card" class="card svelte-1k9i1gj">
      <div class="art bonus svelte-1k9i1gj stereo-art-many">${scatterImgs(5)}${wildImgs(2)}</div>
      <div class="body svelte-1k9i1gj">
        <p class="stereo-card-tag svelte-1k9i1gj">5 SCATTERS</p>
        <h3 class="svelte-1k9i1gj">Wild ×2 Bonus</h3>
        <p class="stereo-card-copy svelte-1k9i1gj">2 Wilds before every extra play</p>
        <p id="buyBonus5Price" class="price svelte-1k9i1gj">${formatBetCost(500)}</p>
        <button id="buyBonus5Btn" class="purchase svelte-1k9i1gj" type="button">Buy 5 Scatters</button>
      </div>
    </article>
    <article id="buyBonus6Card" class="card svelte-1k9i1gj">
      <div class="art wildbonus svelte-1k9i1gj stereo-art-many">${scatterImgs(6)}${wildImgs(3)}</div>
      <div class="body svelte-1k9i1gj">
        <p class="stereo-card-tag svelte-1k9i1gj">6 SCATTERS</p>
        <h3 class="svelte-1k9i1gj">Wild ×3 Bonus</h3>
        <p class="stereo-card-copy svelte-1k9i1gj">3 Wilds before every extra play</p>
        <p id="buyBonus6Price" class="price svelte-1k9i1gj">${formatBetCost(1000)}</p>
        <button id="buyBonus6Btn" class="purchase svelte-1k9i1gj" type="button">Buy 6 Scatters</button>
      </div>
    </article>
    <article id="buyMysteryCard" class="card svelte-1k9i1gj">
      <div class="art wildbonus svelte-1k9i1gj stereo-art-many">${scatterImgs(4)}<span class="mystery-mark">?</span></div>
      <div class="body svelte-1k9i1gj">
        <p class="stereo-card-tag svelte-1k9i1gj">MYSTERY BONUS</p>
        <h3 class="svelte-1k9i1gj">Random bonus</h3>
        <p class="stereo-card-copy mystery-odds svelte-1k9i1gj"><span>3 scatters — 50%</span><span>4 scatters — 30%</span><span>5 scatters — 15%</span><span>6 scatters — 5%</span></p>
        <p id="buyMysteryPrice" class="price svelte-1k9i1gj">${formatBetCost(240)}</p>
        <button id="buyMysteryBtn" class="purchase svelte-1k9i1gj" type="button">Buy Mystery</button>
      </div>
    </article>
  `;
  grid.after(extra);
  extra.querySelector('#buyBonus5Btn')?.addEventListener('click', () => window.__stereoUi?.buy('bonus5'));
  extra.querySelector('#buyBonus6Btn')?.addEventListener('click', () => window.__stereoUi?.buy('bonus6'));
  extra.querySelector('#buyMysteryBtn')?.addEventListener('click', () => window.__stereoUi?.buy('mystery'));
}

function enhance() {
  for (const image of app.querySelectorAll('#slotLogo, .intro > .logo')) {
    if (image.src !== wordmark) image.src = wordmark;
  }
  parkIntroLogo();
  const bonus = app.querySelector('#bonusBtn');
  if (bonus) {
    let label = bonus.querySelector('.slot-buy-label');
    if (!label) {
      label = document.createElement('span');
      label.className = 'slot-buy-label';
      label.setAttribute('aria-hidden', 'true');
      bonus.append(label);
    }
    const action = bonus.getAttribute('aria-label') || 'Buy';
    const text = /^(buy|get)$/i.test(action) ? `${action}\nBONUS` : action;
    if (label.textContent !== text) label.textContent = text;
  }
  ensureSuperAnte();
  ensureExtraBuyCards();
  for (const button of app.querySelectorAll('button[aria-label]')) {
    const label = button.getAttribute('aria-label');
    if (button.title !== label) button.title = label;
  }
}

let scheduled = false;
const options = {childList: true, subtree: true, attributes: true, attributeFilter: ['src', 'aria-label']};
const observer = new MutationObserver(() => {
  if (scheduled) return;
  scheduled = true;
  queueMicrotask(() => {
    scheduled = false;
    observer.disconnect();
    enhance();
    observer.observe(app, options);
  });
});
enhance();
observer.observe(app, options);
addEventListener('resize', parkIntroLogo);
addEventListener('stereo-superante-changed', syncSuperAnte);
