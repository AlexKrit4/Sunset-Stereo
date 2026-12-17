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
