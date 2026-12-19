const header = document.querySelector('.header');
const menu = document.querySelector('#menu');
const hero = document.querySelector('.hero');
const character = document.querySelector('.character');
const toggle = document.querySelector('#motion');
const reduced = matchMedia('(prefers-reduced-motion: reduce)');
let paused = false;

function setMenu(open) {
  header.classList.toggle('expanded', open);
  menu.setAttribute('aria-expanded', String(open));
}
menu.addEventListener('click', event => {
  const opening = !header.classList.contains('expanded');
  setMenu(opening);
  if (opening && event.detail === 0) header.querySelector('nav a').focus();
});
document.addEventListener('click', event => {
  if (!menu.contains(event.target)) setMenu(false);
});
document.addEventListener('keydown', event => {
  if (event.key === 'Escape' && header.classList.contains('expanded')) {
    setMenu(false);
    menu.focus();
  }
});
header.addEventListener('focusout', event => {
  if (!header.contains(event.relatedTarget)) setMenu(false);
});

function onScroll() {
  header.classList.toggle('compact', scrollY > 44);
  const distance = Math.max(1, document.documentElement.scrollHeight - innerHeight);
  header.style.setProperty('--progress', Math.min(1, Math.max(0, scrollY / distance)));
  if (!paused && !reduced.matches) {
    hero.style.setProperty('--scroll', Math.min(1, Math.max(0, scrollY / hero.offsetHeight)));
  }
}
window.addEventListener('scroll', onScroll, { passive: true });
window.addEventListener('resize', onScroll);
onScroll();

function followPointer(x, y) {
  character.style.setProperty('--x', x + 'px');
  character.style.setProperty('--y', y + 'px');
}
hero.addEventListener('pointermove', event => {
  if (paused || reduced.matches || event.pointerType !== 'mouse') return;
  const box = hero.getBoundingClientRect();
  followPointer((event.clientX / box.width - .5) * 30, ((event.clientY - box.top) / box.height - .5) * 22);
});
hero.addEventListener('pointerleave', () => followPointer(0, 0));
function setMotion() {
  hero.classList.toggle('motion-off', paused);
  document.querySelector('#motion-label').textContent = paused ? 'Resume motion' : 'Pause motion';
  toggle.querySelector('use').setAttribute('href', paused ? '#play' : '#pause');
  if (paused || reduced.matches) {
    followPointer(0, 0);
    hero.style.setProperty('--scroll', 0);
  } else onScroll();
}
reduced.addEventListener('change', setMotion);
toggle.addEventListener('click', () => {
  paused = !paused;
  setMotion();
});

const dialog = document.querySelector('#player');
const iframe = dialog.querySelector('iframe');
const statusText = dialog.querySelector('#status');
const close = document.querySelector('#close');
const titles = new Map(Array.from(document.querySelectorAll('.clip'), clip => [
  clip.dataset.demo, clip.textContent.trim()
]));
function openDemo(name) {
  const title = titles.get(name);
  dialog.querySelector('h2').textContent = title;
  iframe.title = title + ' — 3D replay';
  statusText.hidden = false;
  statusText.textContent = 'Loading replay…';
  iframe.hidden = true;
  dialog.showModal();
  iframe.src = './demos/' + name + '.html';
}
iframe.addEventListener('load', () => {
  if (!dialog.open || !iframe.hasAttribute('src')) return;
  if (location.protocol !== 'file:' && !iframe.contentDocument?.querySelector('canvas')) {
    statusText.textContent = 'This replay could not load. Close it and try again.';
    return;
  }
  iframe.hidden = false;
  statusText.hidden = true;
});
document.querySelectorAll('[data-demo]').forEach(button => {
  button.addEventListener('click', () => openDemo(button.dataset.demo));
});
close.addEventListener('click', () => dialog.close());
dialog.addEventListener('click', event => {
  if (event.target === dialog) dialog.close();
});
dialog.addEventListener('close', () => {
  iframe.hidden = true;
  iframe.removeAttribute('src');
});
window.addEventListener('message', event => {
  if (event.source === iframe.contentWindow && event.data === 'ghost-close-demo') dialog.close();
});
