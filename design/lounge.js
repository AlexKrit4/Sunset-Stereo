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

let pendingConfirm = null;

function closeStereoConfirm() {
  pendingConfirm = null;
  document.querySelector('.stereo-confirm-scrim')?.remove();
}

function openStereoConfirm({ title, text, onConfirm }) {
  closeStereoConfirm();
  pendingConfirm = onConfirm;
  const scrim = document.createElement('div');
  scrim.className = 'confirm-scrim svelte-1k9i1gj stereo-confirm-scrim';
  scrim.setAttribute('role', 'presentation');
  scrim.innerHTML = `
    <div class="confirm svelte-1k9i1gj" role="dialog" aria-label="Confirm buy" aria-modal="true">
      <h2 class="svelte-1k9i1gj"></h2>
      <p class="svelte-1k9i1gj"></p>
      <div class="actions svelte-1k9i1gj">
        <button class="ghost svelte-1k9i1gj stereo-confirm-cancel" type="button">Cancel</button>
        <button class="go svelte-1k9i1gj stereo-confirm-ok" type="button">Confirm</button>
      </div>
    </div>`;
  scrim.querySelector('h2').textContent = title;
  scrim.querySelector('p').textContent = text;
  scrim.addEventListener('click', (event) => {
    if (event.target === scrim) closeStereoConfirm();
  });
  scrim.querySelector('.stereo-confirm-cancel')?.addEventListener('click', closeStereoConfirm);
  scrim.querySelector('.stereo-confirm-ok')?.addEventListener('click', () => {
    const callback = pendingConfirm;
    closeStereoConfirm();
    callback?.();
  });
  document.body.appendChild(scrim);
}

function syncSuperAnteCard() {
  const ui = window.__stereoUi;
  const card = app.querySelector('#buySuperAnteCard');
  const button = app.querySelector('#buySuperAnteBtn');
  if (!ui || !card || !button) return;
  const active = !!ui.getSuperAnte();
  const busy = !!ui.isBusy();
  if (card.classList.contains('live') !== active) card.classList.toggle('live', active);
  if (button.classList.contains('on') !== active) button.classList.toggle('on', active);
  if (button.getAttribute('aria-pressed') !== String(active)) button.setAttribute('aria-pressed', String(active));
  if (button.disabled !== busy) button.disabled = busy;
  const label = active ? 'Active' : 'Activate';
  if (button.textContent !== label) button.textContent = label;
}

function requestBuy(mode, title, text) {
  const ui = window.__stereoUi;
  if (!ui || ui.isBusy()) return;
  openStereoConfirm({ title, text, onConfirm: () => ui.buy(mode) });
}

function requestSuperAnte() {
  const ui = window.__stereoUi;
  if (!ui || ui.isBusy()) return;
  if (ui.getSuperAnte()) {
    ui.setSuperAnte(false);
    syncSuperAnteCard();
    return;
  }
  const price = formatBetCost(10);
  openStereoConfirm({
    title: 'Activate Super Ante?',
    text: `Super Ante costs 10× the stake (${price}) on every spin and guarantees 2 suns on reels 2–5.`,
    onConfirm: () => {
      ui.setSuperAnte(true);
      syncSuperAnteCard();
    },
  });
}

function ensureExtraBuyCards() {
  const shop = app.querySelector('.shop');
  if (!shop) {
    closeStereoConfirm();
    return;
  }
  const ui = window.__stereoUi;
  if (!ui) return;
  let extra = shop.querySelector('.stereo-extra-grid');
  if (!extra) {
    const grid = shop.querySelector('.grid');
    if (!grid) return;
    const scatterSrc = shop.querySelector('#buyBonusCard .art img')?.src || '';
    const wildSrc = shop.querySelector('#buyWildBonusCard .art img.wild')?.src || '';
    const scatterImgs = (count) => Array.from({length: count}, () => `<img alt="" class="svelte-1k9i1gj" src="${scatterSrc}"/>`).join('');
    const wildImgs = (count) => Array.from({length: count}, () => `<img alt="" class="svelte-1k9i1gj wild" src="${wildSrc}"/>`).join('');
    extra = document.createElement('div');
    extra.className = 'grid svelte-1k9i1gj stereo-extra-grid';
    extra.innerHTML = `
      <article id="buySuperAnteCard" class="card svelte-1k9i1gj">
        <div class="art sun svelte-1k9i1gj stereo-art-ante">${scatterImgs(2)}<span class="super-ante-x">×10</span></div>
        <div class="body svelte-1k9i1gj">
          <p class="stereo-card-tag svelte-1k9i1gj">SCATTER MODIFIER</p>
          <h3 class="svelte-1k9i1gj">Super Ante</h3>
          <p class="stereo-card-copy svelte-1k9i1gj">2 suns on reels 2–5. Extra bet ×10.</p>
          <p id="buySuperAntePrice" class="price svelte-1k9i1gj">${formatBetCost(10)}</p>
          <button id="buySuperAnteBtn" class="activate svelte-1k9i1gj" type="button" aria-pressed="false">Activate</button>
        </div>
      </article>
      <article id="buyBonus5Card" class="card svelte-1k9i1gj">
        <div class="art bonus svelte-1k9i1gj stereo-art-many">${scatterImgs(5)}${wildImgs(2)}</div>
        <div class="body svelte-1k9i1gj">
          <p class="stereo-card-tag svelte-1k9i1gj">5 SCATTERS</p>
          <h3 class="svelte-1k9i1gj">Wild ×2 Bonus</h3>
          <p class="stereo-card-copy svelte-1k9i1gj">2 Wilds before every extra play</p>
          <p id="buyBonus5Price" class="price svelte-1k9i1gj">${formatBetCost(500)}</p>
          <button id="buyBonus5Btn" class="purchase svelte-1k9i1gj" type="button" aria-label="Buy 5 Scatters">Buy</button>
        </div>
      </article>
      <article id="buyBonus6Card" class="card svelte-1k9i1gj">
        <div class="art wildbonus svelte-1k9i1gj stereo-art-many">${scatterImgs(6)}${wildImgs(3)}</div>
        <div class="body svelte-1k9i1gj">
          <p class="stereo-card-tag svelte-1k9i1gj">6 SCATTERS</p>
          <h3 class="svelte-1k9i1gj">Wild ×3 Bonus</h3>
          <p class="stereo-card-copy svelte-1k9i1gj">3 Wilds before every extra play</p>
          <p id="buyBonus6Price" class="price svelte-1k9i1gj">${formatBetCost(1000)}</p>
          <button id="buyBonus6Btn" class="purchase svelte-1k9i1gj" type="button" aria-label="Buy 6 Scatters">Buy</button>
        </div>
      </article>
      <article id="buyMysteryCard" class="card svelte-1k9i1gj">
        <div class="art wildbonus svelte-1k9i1gj stereo-art-many">${scatterImgs(4)}<span class="mystery-mark">?</span></div>
        <div class="body svelte-1k9i1gj">
          <p class="stereo-card-tag svelte-1k9i1gj">MYSTERY BONUS</p>
          <h3 class="svelte-1k9i1gj">Random bonus</h3>
          <p class="stereo-card-copy mystery-odds svelte-1k9i1gj"><span>3 scatters — 50%</span><span>4 scatters — 30%</span><span>5 scatters — 15%</span><span>6 scatters — 5%</span></p>
          <p id="buyMysteryPrice" class="price svelte-1k9i1gj">${formatBetCost(240)}</p>
          <button id="buyMysteryBtn" class="purchase svelte-1k9i1gj" type="button" aria-label="Buy Mystery Bonus">Buy</button>
        </div>
      </article>
    `;
    grid.after(extra);
    extra.querySelector('#buySuperAnteBtn')?.addEventListener('click', requestSuperAnte);
    extra.querySelector('#buyBonus5Btn')?.addEventListener('click', () => requestBuy(
      'bonus5',
      'Buy 5 Scatters?',
      `5 Scatters costs 500× the stake (${formatBetCost(500)}) and starts 10 extra plays with 2 Wilds before every play.`,
    ));
    extra.querySelector('#buyBonus6Btn')?.addEventListener('click', () => requestBuy(
      'bonus6',
      'Buy 6 Scatters?',
      `6 Scatters costs 1000× the stake (${formatBetCost(1000)}) and starts 10 extra plays with 3 Wilds before every play.`,
    ));
    extra.querySelector('#buyMysteryBtn')?.addEventListener('click', () => requestBuy(
      'mystery',
      'Buy Mystery Bonus?',
      `Mystery Bonus costs 240× the stake (${formatBetCost(240)}) and starts a random bonus: 3 scatters 50%, 4 scatters 30%, 5 scatters 15%, 6 scatters 5%.`,
    ));
  }
  const prices = {
    'buySuperAntePrice': formatBetCost(10),
    'buyBonus5Price': formatBetCost(500),
    'buyBonus6Price': formatBetCost(1000),
    'buyMysteryPrice': formatBetCost(240),
  };
  for (const [id, value] of Object.entries(prices)) {
    const node = shop.querySelector(`#${id}`);
    if (node && node.textContent !== value) node.textContent = value;
  }
  syncSuperAnteCard();
}

function enhance() {
  app.querySelector('#superAnteBtn')?.remove();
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
addEventListener('stereo-superante-changed', syncSuperAnteCard);
addEventListener('keydown', (event) => {
  if (event.key === 'Escape' && document.querySelector('.stereo-confirm-scrim')) closeStereoConfirm();
});
