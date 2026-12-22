const app = document.getElementById('app');
const wordmark = new URL('./cartoon/wordmark.svg', import.meta.url).href;
const assetUrl = (name) => new URL(`../assets/${name}`, import.meta.url).href;

const SYMBOL_ART = {
  high1: assetUrl('vinyl-DQgjB_oS.png'),
  high2: assetUrl('headphones-W6-hKTbZ.png'),
  high3: assetUrl('cassette-cx8qz6DQ.png'),
  high4: assetUrl('microphone-ZGAoF5Xh.png'),
  high5: assetUrl('amp-DlKY0_qD.png'),
  low1: assetUrl('speaker-DWevKkL4.png'),
  low2: assetUrl('note-CTbKnVSe.png'),
  low3: assetUrl('equalizer-Dx-SxeWk.png'),
  low4: assetUrl('palm-v2-B8Qm2X7a.png'),
  low5: assetUrl('cocktail-CA922gNp.png'),
  scatter: assetUrl('scatter-sunset-B8Qm2X7a.png'),
  wild: assetUrl('wild-hibiscus-BETYazB9.png'),
};

const PAY_SYMBOLS = [
  ['high1', {6: '20×', 5: '6×', 4: '3×', 3: '0.9×'}],
  ['high2', {6: '10×', 5: '3.2×', 4: '0.6×', 3: '0.4×'}],
  ['high3', {6: '4.8×', 5: '1.6×', 4: '0.5×', 3: '0.3×'}],
  ['high4', {6: '4×', 5: '1.2×', 4: '0.5×', 3: '0.3×'}],
  ['high5', {6: '3.2×', 5: '0.9×', 4: '0.4×', 3: '0.3×'}],
  ['low1', {6: '2.8×', 5: '0.8×', 4: '0.4×', 3: '0.2×'}],
  ['low2', {6: '2.8×', 5: '0.7×', 4: '0.4×', 3: '0.2×'}],
  ['low3', {6: '2×', 5: '0.7×', 4: '0.3×', 3: '0.2×'}],
  ['low4', {6: '2×', 5: '0.6×', 4: '0.3×', 3: '0.2×'}],
  ['low5', {6: '1.4×', 5: '0.5×', 4: '0.2×', 3: '0.2×'}],
];

const ICONS = {
  clock: '<svg viewBox="0 0 48 48" aria-hidden="true"><circle cx="24" cy="24" r="17" fill="none" stroke="currentColor" stroke-width="4"/><path d="M24 13v12l8 5" fill="none" stroke="currentColor" stroke-width="4" stroke-linecap="round" stroke-linejoin="round"/><path d="M24 7v3M41 24h-3M24 41v-3M7 24h3" stroke="currentColor" stroke-width="3" stroke-linecap="round"/></svg>',
  info: '<svg viewBox="0 0 48 48" aria-hidden="true"><circle cx="24" cy="24" r="18" fill="none" stroke="currentColor" stroke-width="4"/><circle cx="24" cy="15" r="2.6" fill="currentColor"/><path d="M24 21v14" stroke="currentColor" stroke-width="4" stroke-linecap="round"/></svg>',
  gear: '<svg viewBox="0 0 48 48" aria-hidden="true"><path d="M20.5 7h7l1 4.2 3.4 1.4 3.8-2 4.9 4.9-2 3.8 1.4 3.4 4.2 1v7l-4.2 1-1.4 3.4 2 3.8-4.9 4.9-3.8-2-3.4 1.4-1 4.2h-7l-1-4.2-3.4-1.4-3.8 2-4.9-4.9 2-3.8-1.4-3.4-4.2-1v-7l4.2-1 1.4-3.4-2-3.8 4.9-4.9 3.8 2 3.4-1.4 1-4.2Z" fill="none" stroke="currentColor" stroke-width="3" stroke-linejoin="round"/><circle cx="24" cy="24" r="6" fill="none" stroke="currentColor" stroke-width="3"/></svg>',
  close: '<svg viewBox="0 0 48 48" aria-hidden="true"><path d="M12 12l24 24M36 12L12 36" stroke="currentColor" stroke-width="5" stroke-linecap="round"/></svg>',
};

function setAttr(node, name, value) {
  if (node && node.getAttribute(name) !== value) node.setAttribute(name, value);
}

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

function payCard(key, pays) {
  const rows = ['6', '5', '4', '3']
    .map((n) => `<span>${n}</span><strong>${pays[Number(n)]}</strong>`)
    .join('');
  return `<div class="stereo-pay-card"><div class="stereo-pay-art"><img alt="" src="${SYMBOL_ART[key]}"/></div><div class="stereo-pay-rows">${rows}</div></div>`;
}

function buildRulesMarkup() {
  const high = PAY_SYMBOLS.slice(0, 5).map(([key, pays]) => payCard(key, pays)).join('');
  const low = PAY_SYMBOLS.slice(5, 10).map(([key, pays]) => payCard(key, pays)).join('');
  const cost = (mult) => `${mult}× (${formatBetCost(mult)})`;
  return `
    <div class="stereo-rules-head">
      <h2 class="stereo-rules-title">Pay table</h2>
      <span class="stereo-rules-badge">SUNSET STEREO</span>
    </div>
    <div class="stereo-rules-divider"></div>
    <div class="stereo-rules-scroll">
      <section class="stereo-rules-page" data-stereo-page="pays">
        <div class="stereo-rules-payout-title">Payout</div>
        <div class="stereo-pay-grid stereo-pay-grid-high">${high}</div>
        <div class="stereo-pay-grid stereo-pay-grid-low">${low}</div>
        <div class="stereo-pay-special">
          <div class="stereo-pay-special-item">
            <img alt="" src="${SYMBOL_ART.scatter}"/>
            <div>
              <h4>Scatter · Sun</h4>
              <p>In the base game Scatters land on reels 2–5. Three or more Scatters start 10 extra plays. Four Scatters add a Wild on a random cell before each extra play.</p>
            </div>
          </div>
          <div class="stereo-pay-special-item">
            <img alt="" src="${SYMBOL_ART.wild}"/>
            <div>
              <h4>Wild</h4>
              <p>Wild substitutes for winning symbols and stays locked while that extra play holds and respins. Wild does not substitute for Scatter.</p>
            </div>
          </div>
        </div>
        <p class="stereo-rules-note">Wins pay left to right on 6×4 ways. Three or more matching symbols from the leftmost reel are required. Payouts are multiplied by the selected stake.</p>
      </section>
      <section class="stereo-rules-page" data-stereo-page="bonus" hidden>
        <div class="stereo-info-feature">
          <div class="stereo-info-feature-art"><img class="stereo-scatter-hero" alt="" src="${SYMBOL_ART.scatter}"/></div>
          <div class="stereo-info-feature-copy">
            <h3>Bonus spins</h3>
            <p>Three or more Scatter symbols trigger 10 extra plays. During extra plays, winning symbols are held and the remaining cells respin until no new winning symbols are built.</p>
            <ul>
              <li><strong>3 Scatters</strong> — 10 extra plays.</li>
              <li><strong>4 Scatters</strong> — 10 extra plays with 1 Wild placed on a random cell before each extra play.</li>
              <li><strong>5 Scatters</strong> — 10 extra plays with 2 Wilds placed before each extra play.</li>
              <li><strong>6 Scatters</strong> — 10 extra plays with 3 Wilds placed before each extra play.</li>
            </ul>
            <p>Wilds substitute for winning symbols and stay locked while that extra play holds and respins.</p>
          </div>
        </div>
        <div class="stereo-info-feature">
          <div class="stereo-info-feature-art">
            <img class="stereo-wild-hero" alt="" src="${SYMBOL_ART.wild}"/>
            <img class="stereo-scatter-small" alt="" src="${SYMBOL_ART.scatter}"/>
          </div>
          <div class="stereo-info-feature-copy">
            <h3>Feature shop</h3>
            <p>The Bonus button opens the feature shop. All paid bonuses start 10 extra plays and keep the same hold-and-respin mechanic.</p>
            <ul>
              <li><strong>Sun on reel 2</strong> — ${cost(1.5)} per spin. Keeps a sun locked on reel 2 until switched off.</li>
              <li><strong>Super Ante</strong> — ${cost(10)} per spin. Guarantees 2 Scatters on reels 2–5; extra Scatters can land on any reel.</li>
              <li><strong>3 Scatters</strong> — ${cost(95)}. 10 extra plays, no extra Wilds.</li>
              <li><strong>4 Scatters</strong> — ${cost(225)}. 10 extra plays with 1 Wild per extra play.</li>
              <li><strong>5 Scatters</strong> — ${cost(500)}. 10 extra plays with 2 Wilds per extra play.</li>
              <li><strong>6 Scatters</strong> — ${cost(1000)}. 10 extra plays with 3 Wilds per extra play.</li>
              <li><strong>Mystery Bonus</strong> — ${cost(240)}. Random bonus: 3 Scatters 50%, 4 Scatters 30%, 5 Scatters 15%, 6 Scatters 5%.</li>
            </ul>
            <p>Only one modifier can be active at a time. While a modifier is active, the other modifier and bonus-buy buttons are disabled until it is turned off.</p>
          </div>
        </div>
      </section>
      <section class="stereo-rules-page" data-stereo-page="rules" hidden>
        <div class="stereo-info-feature">
          <div class="stereo-info-feature-art"><img class="stereo-scatter-hero" alt="" src="${SYMBOL_ART.scatter}"/></div>
          <div class="stereo-info-feature-copy">
            <h3>Ways wins</h3>
            <p>Sunset Stereo is a 6×4 left-to-right ways game. Three or more matching symbols from the leftmost reel pay. Wild substitutes for winning symbols. Scatter symbols pay no direct prize.</p>
            <h3>Hold &amp; respin</h3>
            <p>During extra plays, winning symbols are held while unlocked cells respin. The respin cycle continues until no new winning symbols are built, then the round settles. Base game plus extra plays is one round.</p>
            <h3>Controls</h3>
            <p>Spin / Play starts a round. Fast play shortens reel stops and round timing. Autoplay asks how many rounds to run; while it is running the main button shows the remaining rounds and stops autoplay when pressed. Spacebar also starts a round unless the operator disables it. + / – change the play amount using levels from the game server. Play amount and the feature shop stay locked while autoplay is running.</p>
            <h3>Game information</h3>
            <p>RTP 96.4%. Max win 15,000× of the play amount. All bet modes share the same 96.4% RTP.</p>
            <p class="stereo-rules-fine">Malfunction voids all wins and plays. A consistent internet connection is required. In the event of a disconnection, reload the game to finish any uncompleted rounds. The expected return is calculated over many plays. The game display is not representative of any physical device and is for illustrative purposes only. Winnings are settled according to the amount received from the Remote Game Server and not from events within the web browser. TM and © 2026 Engine.</p>
          </div>
        </div>
      </section>
    </div>
    <nav class="stereo-rules-rail" aria-label="Game information">
      <button type="button" class="active" data-stereo-tab="pays" aria-label="Pay table" aria-pressed="true">${ICONS.clock}</button>
      <button type="button" data-stereo-tab="bonus" aria-label="Bonuses and features" aria-pressed="false">${ICONS.info}</button>
      <button type="button" data-stereo-tab="rules" aria-label="Rules" aria-pressed="false">${ICONS.gear}</button>
      <span class="stereo-rules-rail-sep" aria-hidden="true"></span>
      <button type="button" class="stereo-rules-close" data-stereo-close aria-label="Close">${ICONS.close}</button>
    </nav>`;
}

function closeNativeRules() {
  const scrim = app.querySelector('.scrim.svelte-g0n9on');
  const button = scrim?.querySelector('.sheet button');
  if (button) button.click();
}

function setRulesTab(overlay, tab) {
  overlay.querySelectorAll('[data-stereo-tab]').forEach((button) => {
    const active = button.dataset.stereoTab === tab;
    if (button.classList.contains('active') !== active) button.classList.toggle('active', active);
    setAttr(button, 'aria-pressed', String(active));
  });
  overlay.querySelectorAll('[data-stereo-page]').forEach((page) => {
    const active = page.dataset.stereoPage === tab;
    if (page.hidden !== !active) page.hidden = !active;
  });
  const title = overlay.querySelector('.stereo-rules-title');
  if (title) {
    const next = tab === 'pays' ? 'Pay table' : tab === 'bonus' ? 'Bonuses' : 'Rules';
    if (title.textContent !== next) title.textContent = next;
  }
  const head = overlay.querySelector('.stereo-rules-head');
  if (head) head.classList.toggle('center', tab !== 'pays');
  overlay.querySelector('.stereo-rules-scroll')?.scrollTo({top: 0});
}

function ensureRulesOverlay() {
  const scrim = app.querySelector('.scrim.svelte-g0n9on');
  if (!scrim) return;
  if (!scrim.classList.contains('stereo-rules-scrim')) scrim.classList.add('stereo-rules-scrim');
  if (scrim.querySelector('.stereo-rules')) return;
  const overlay = document.createElement('div');
  overlay.className = 'stereo-rules';
  overlay.setAttribute('role', 'dialog');
  overlay.setAttribute('aria-modal', 'true');
  overlay.setAttribute('aria-label', 'Sunset Stereo rules and pay table');
  overlay.innerHTML = buildRulesMarkup();
  overlay.addEventListener('click', (event) => {
    const tabButton = event.target.closest('[data-stereo-tab]');
    if (tabButton) {
      setRulesTab(overlay, tabButton.dataset.stereoTab);
      return;
    }
    if (event.target.closest('[data-stereo-close]')) closeNativeRules();
  });
  scrim.appendChild(overlay);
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

function isScatterAnteActive() {
  return !!app.querySelector('#buyReel2Card.live') || !!app.querySelector('#buyReel2Btn.on');
}

function modifierActive() {
  const ui = window.__stereoUi;
  return !!ui && (!!ui.getSuperAnte() || isScatterAnteActive());
}

function applyCardLock(card, button, locked, busy, custom) {
  if (!card || !button) return;
  if (card.inert !== locked) card.inert = locked;
  if (card.classList.contains('stereo-locked') !== locked) card.classList.toggle('stereo-locked', locked);
  if (custom) {
    const shouldDisable = locked || busy;
    if (button.disabled !== shouldDisable) button.disabled = shouldDisable;
    setAttr(button, 'aria-disabled', shouldDisable ? 'true' : 'false');
  } else {
    setAttr(button, 'aria-disabled', locked || button.disabled ? 'true' : 'false');
  }
}

function syncShopLock() {
  const ui = window.__stereoUi;
  const shop = app.querySelector('.shop');
  if (!ui || !shop) return;
  const busy = !!ui.isBusy();
  const superActive = !!ui.getSuperAnte();
  const scatterActive = isScatterAnteActive();
  const modifierLocked = superActive || scatterActive;
  applyCardLock(shop.querySelector('#buyReel2Card'), shop.querySelector('#buyReel2Btn'), superActive, busy, false);
  applyCardLock(shop.querySelector('#buyBonusCard'), shop.querySelector('#buyScatterBtn'), modifierLocked, busy, false);
  applyCardLock(shop.querySelector('#buyWildBonusCard'), shop.querySelector('#buyWildBonusBtn'), modifierLocked, busy, false);
  applyCardLock(shop.querySelector('#buySuperAnteCard'), shop.querySelector('#buySuperAnteBtn'), scatterActive, busy, true);
  applyCardLock(shop.querySelector('#buyBonus5Card'), shop.querySelector('#buyBonus5Btn'), modifierLocked, busy, true);
  applyCardLock(shop.querySelector('#buyBonus6Card'), shop.querySelector('#buyBonus6Btn'), modifierLocked, busy, true);
  applyCardLock(shop.querySelector('#buyMysteryCard'), shop.querySelector('#buyMysteryBtn'), modifierLocked, busy, true);
}

function syncSuperAnteCard() {
  const ui = window.__stereoUi;
  const card = app.querySelector('#buySuperAnteCard');
  const button = app.querySelector('#buySuperAnteBtn');
  if (!ui || !card || !button) return;
  const active = !!ui.getSuperAnte();
  if (card.classList.contains('live') !== active) card.classList.toggle('live', active);
  if (button.classList.contains('on') !== active) button.classList.toggle('on', active);
  setAttr(button, 'aria-pressed', String(active));
  const label = active ? 'Active' : 'Activate';
  if (button.textContent !== label) button.textContent = label;
  syncShopLock();
}

function requestBuy(mode, title, text) {
  const ui = window.__stereoUi;
  if (!ui || ui.isBusy() || modifierActive()) return;
  openStereoConfirm({
    title,
    text,
    onConfirm: () => {
      if (!modifierActive()) ui.buy(mode);
    },
  });
}

function requestSuperAnte() {
  const ui = window.__stereoUi;
  if (!ui || ui.isBusy()) return;
  if (ui.getSuperAnte()) {
    ui.setSuperAnte(false);
    syncSuperAnteCard();
    return;
  }
  if (isScatterAnteActive()) return;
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
  ensureRulesOverlay();
  syncShopLock();
  for (const button of app.querySelectorAll('button[aria-label]')) {
    const label = button.getAttribute('aria-label');
    if (button.title !== label) button.title = label;
  }
}

let scheduled = false;
const options = {childList: true, subtree: true, attributes: true, attributeFilter: ['src', 'aria-label', 'disabled']};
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

app.addEventListener('click', (event) => {
  const shop = app.querySelector('.shop');
  if (!shop || !shop.contains(event.target)) return;
  if (event.target.closest('.stereo-locked')) {
    event.preventDefault();
    event.stopImmediatePropagation();
  }
}, true);

let shopSyncTimer = 0;
function scheduleShopSync() {
  if (shopSyncTimer) return;
  shopSyncTimer = setTimeout(() => {
    shopSyncTimer = 0;
    syncSuperAnteCard();
    syncShopLock();
  }, 0);
}

enhance();
observer.observe(app, options);
addEventListener('resize', parkIntroLogo);
addEventListener('click', scheduleShopSync, true);
addEventListener('stereo-superante-changed', () => {
  syncSuperAnteCard();
  syncShopLock();
});
addEventListener('keydown', (event) => {
  if (event.key !== 'Escape') return;
  if (document.querySelector('.stereo-confirm-scrim')) {
    closeStereoConfirm();
    return;
  }
  if (document.querySelector('.stereo-rules')) closeNativeRules();
});
