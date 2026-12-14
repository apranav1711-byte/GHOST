const reduceMotion = window.matchMedia('(prefers-reduced-motion: reduce)');
let paused = reduceMotion.matches;
const toggle = document.querySelector('#motion-toggle');
function updateMotionButton() { toggle.textContent = paused ? 'Resume motion' : 'Pause motion'; toggle.setAttribute('aria-pressed', String(paused)); }
updateMotionButton();
toggle.addEventListener('click', () => { paused = !paused; updateMotionButton(); });
reduceMotion.addEventListener('change', () => { paused = reduceMotion.matches; updateMotionButton(); });

const canvas = document.querySelector('#orb');
const ctx = canvas.getContext('2d');
let size = 650, pointer = 0, rotation = 0, lastTime = 0;
const particles = Array.from({length: 1600}, (_, i) => { const y = 1 - (i / 1599) * 2; const r = Math.sqrt(1 - y * y); const angle = i * Math.PI * (3 - Math.sqrt(5)); return {x: Math.cos(angle) * r, y, z: Math.sin(angle) * r, radius: i % 9 === 0 ? 1.3 : .65}; });
function resize() { size = canvas.clientWidth; const dpr = Math.min(window.devicePixelRatio || 1, 2); canvas.width = size * dpr; canvas.height = size * dpr; ctx.setTransform(dpr, 0, 0, dpr, 0, 0); }
resize(); window.addEventListener('resize', resize);
window.addEventListener('pointermove', e => { pointer = (e.clientX / window.innerWidth - .5) * .25; }, {passive:true});
let orbVisible = true;
new IntersectionObserver(entries => { orbVisible = entries[0].isIntersecting; }).observe(canvas);
function draw(time) {
  requestAnimationFrame(draw);
  if (!orbVisible || document.hidden || time - lastTime < 32) return;
  const delta = Math.min(time - lastTime, 60); lastTime = time;
  if (!paused) rotation += delta * .00007;
  ctx.clearRect(0, 0, size, size);
  const angle = rotation + (paused ? 0 : pointer), co = Math.cos(angle), si = Math.sin(angle), rad = size * .355;
  ctx.save(); ctx.translate(size / 2, size / 2); ctx.rotate(-.35);
  for(let ring=0;ring<7;ring++) {
    const phase=angle*.5+ring*.43;
    ctx.beginPath(); ctx.ellipse(0,0,rad*(1+ring*.018),rad*(.17+Math.abs(Math.sin(phase))*.46),phase,0,Math.PI*2);
    ctx.strokeStyle=`rgba(${ring%2?'232,185,162':'175,151,245'},${.045+ring*.008})`;ctx.lineWidth=.8;ctx.stroke();
  }
  ctx.restore();
  for (const p of particles) {
    const x = p.x * co - p.z * si, z = p.x * si + p.z * co;
    const perspective = 1 + z * .12;
    const px = size / 2 + x * rad * perspective, py = size / 2 + p.y * rad * perspective;
    const alpha = .15 + ((z + 1) / 2) * .65;
    ctx.fillStyle = p.y < -.35 ? `rgba(255,203,177,${alpha})` : `rgba(185,160,255,${alpha})`;
    ctx.beginPath(); ctx.arc(px, py, p.radius * size / 650, 0, Math.PI * 2); ctx.fill();
  }
  const glow = ctx.createRadialGradient(size*.33,size*.29,0,size*.33,size*.29,size*.24); glow.addColorStop(0,'rgba(255,190,155,.12)');glow.addColorStop(1,'rgba(255,190,155,0)');ctx.fillStyle=glow;ctx.fillRect(0,0,size,size);
}
requestAnimationFrame(draw);

const stages = [
  {title:'Make your<br>first move.',description:'An instructor demonstrates a simple assembly. The phone records the hand’s path and the position of each marked piece.',status:'Capturing a movement',detail:'Hand path → lesson file',check:'● Recording'},
  {title:'A new desk.<br>The same skill.',description:'Share the lesson. Point another phone at a matching mat, and the ghost hand lines up with the learner’s own workspace.',status:'Replaying from your side',detail:'Lesson file → your workbench',check:'◌ Ghost overlay'},
  {title:'Try. Adjust.<br>Make it yours.',description:'Follow the movement at your own pace. Turn a piece the wrong way, and GHOST is designed to show you how to put it right.',status:'Checking the placement',detail:'Position + rotation → next step',check:'✓ Placement matched'}
];
let active = 0;
const journey = document.querySelector('.journey');
const controls = [...document.querySelectorAll('[data-step]')];
function setStage(index) { active = index; const s = stages[index]; document.querySelector('#step-title').innerHTML = s.title; document.querySelector('#step-description').textContent = s.description; document.querySelector('#step-number').textContent = `0${index + 1} / 03`; document.querySelector('.bench-scene').dataset.stage = index; document.querySelector('#scene-status').textContent = s.status; document.querySelector('#scene-detail').textContent = s.detail; document.querySelector('#scene-check').textContent = s.check; controls.forEach((button,i) => { button.classList.toggle('active',i===index); button.setAttribute('aria-pressed',String(i===index)); }); }
let manualUntil = 0;
controls.forEach(button => button.addEventListener('click', () => { manualUntil = Date.now() + 1600; const index = Number(button.dataset.step); setStage(index); if(window.innerWidth > 650 && !reduceMotion.matches) { const top = journey.getBoundingClientRect().top + window.scrollY; window.scrollTo({top:top + index * (journey.offsetHeight - window.innerHeight) / 2,behavior:'smooth'}); } }));
let scrollPending = false;
function onScroll() { const total = document.documentElement.scrollHeight - window.innerHeight; document.querySelector('.page-progress').style.width = `${total > 0 ? window.scrollY / total * 100 : 0}%`; if (window.innerWidth > 650 && !reduceMotion.matches && Date.now() > manualUntil) { const rect = journey.getBoundingClientRect(); if(rect.top <= 50 && rect.bottom >= window.innerHeight - 50) { const p = Math.max(0, Math.min(1, -rect.top / (journey.offsetHeight - window.innerHeight))); const next = Math.min(2, Math.floor(p * 3)); if(next !== active) setStage(next); } } scrollPending=false; }
window.addEventListener('scroll', () => { if(!scrollPending){ scrollPending=true;requestAnimationFrame(onScroll); } }, {passive:true}); onScroll();

const dialog = document.querySelector('#film-dialog');
const video = dialog.querySelector('video');
document.querySelector('#play-film').addEventListener('click', () => { dialog.showModal(); video.play().catch(() => {}); });
document.querySelector('#close-film').addEventListener('click', () => dialog.close());
dialog.addEventListener('close', () => { video.pause(); });
const revealInput = document.querySelector('#ghost-reveal');
function updateReveal() {
  document.querySelector('.comparison').style.setProperty('--reveal',`${revealInput.value}%`);
  document.querySelector('#reveal-value').textContent=`${revealInput.value}%`;
  revealInput.setAttribute('aria-valuetext',`${revealInput.value} percent of the ghost guide visible`);
}
revealInput.addEventListener('input', updateReveal);
const comparison = document.querySelector('.comparison');
let revealDragging = false;
function dragReveal(event) {
  const bounds=comparison.getBoundingClientRect();
  revealInput.value=String(Math.round(Math.max(0,Math.min(100,(event.clientX-bounds.left)/bounds.width*100))));
  updateReveal();
}
comparison.addEventListener('pointerdown',event=>{revealDragging=true;comparison.setPointerCapture(event.pointerId);dragReveal(event);});
comparison.addEventListener('pointermove',event=>{if(revealDragging)dragReveal(event);});
comparison.addEventListener('pointerup',()=>{revealDragging=false;});
comparison.addEventListener('pointercancel',()=>{revealDragging=false;});
const nav = document.querySelector('.nav');
const hero = document.querySelector('.hero');
const apparition = document.querySelector('.apparition');
let heroTick = false;
function updateAtmosphere() {
  const progress=Math.min(1,window.scrollY/hero.offsetHeight);
  nav.classList.toggle('is-scrolled',window.scrollY>80);
  if(!reduceMotion.matches && innerWidth>650) {
    apparition.style.translate=`0 ${progress*80}px`;
    hero.querySelector('h1').style.transform=`translateY(${progress*45}px)`;
  } else {apparition.style.translate='';hero.querySelector('h1').style.transform='';}
  heroTick=false;
}
window.addEventListener('scroll',()=>{if(!heroTick){heroTick=true;requestAnimationFrame(updateAtmosphere);}},{passive:true});
updateAtmosphere();
dialog.addEventListener('click', e => { if(e.target === dialog) { const bounds = dialog.getBoundingClientRect(); if(e.clientX < bounds.left || e.clientX > bounds.right || e.clientY < bounds.top || e.clientY > bounds.bottom) dialog.close(); } });
