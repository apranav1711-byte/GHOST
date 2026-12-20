'use strict';
const $ = selector => document.querySelector(selector);
const samples = [
 {id:'demo-soldering',title:'Soldering a speaker',description:'Pause before the soldering tip touches the speaker. Rotate gently and compare both recorded camera views.',author:'Humyn Labs',category:'Electronics',sample:'soldering',status:'published',youtube:''},
 {id:'demo-packing',title:'Packing earphones',description:'Inspect the placement of the earphones in the tray from both cameras.',author:'Humyn Labs',category:'Making',sample:'packing',status:'published',youtube:''},
 {id:'demo-kitchen',title:'Slicing an onion',description:'Replay the hand movement slowly. Select Camera A or B to inspect the original recording.',author:'Humyn Labs',category:'Cooking',sample:'kitchen',status:'published',youtube:''}
];
// Keep hash navigation in the packaged document despite the shared web base URL.
document.addEventListener('click',event=>{
 const link=event.target.closest('a[href^="#"]');
 if(link){event.preventDefault();location.hash=link.getAttribute('href');}
});
const content = $('#content');
let server = location.origin===publicOrigin?publicOrigin:localStorage.getItem('ghost-server') || (location.hostname==='appassets.androidplatform.net'?publicOrigin:'');
let catalog = [...samples];
let activeLesson = null;
let renderVersion = 0;
let poll;
let toastTimer;
const escape = value => String(value ?? '').replace(/[&<>"']/g, char => ({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[char]));
function stored(key, fallback) {
 try { return JSON.parse(localStorage.getItem(key)) ?? fallback; } catch { return fallback; }
}
function profile() { return stored('ghost-profiles', {})[server]; }
function saved() { return stored('ghost-saved', []); }
function saveKey(lesson) { return lesson.sample ? lesson.id : server + '/' + lesson.id; }
function toast(text) {
 clearTimeout(toastTimer);
 $('#toast').textContent = text;
 $('#toast').classList.add('visible');
 toastTimer = setTimeout(() => $('#toast').classList.remove('visible'), 4000);
}
function validServer(value) {
 const url = new URL(value);
 if (!['http:','https:'].includes(url.protocol) || url.username || url.password) throw Error('Enter the HTTP address shown by Ghost on your laptop.');
 if (url.pathname !== '/' || url.search || url.hash) throw Error('Enter only the laptop address and port.');
 return url.origin;
}
async function api(path, options = {}) {
 if (!server) throw Error('Connect to your laptop first.');
 if(online()){
  path='/api/ghost?route='+path.slice(5).replace('?','&');
  if(options.body instanceof FormData)options={...options,body:JSON.stringify(Object.fromEntries(options.body)),headers:{'Content-Type':'application/json'}};
 }
 const controller = new AbortController();
 const timer = setTimeout(() => controller.abort(), 45000);
 try {
  const response = await fetch(server + path, {...options,signal:controller.signal,headers:{...(profile() ? {Authorization:'Bearer ' + profile().token} : {}),...options.headers}});
  let body;
  try {body = await response.json();} catch {throw Error('Ghost returned an unexpected response. Try again.');}
  if (!response.ok) throw Error(typeof body.detail === 'string' ? body.detail : 'Check your lesson details and try again.');
  return body;
 } catch(error) {
  if (error.name === 'AbortError' || error instanceof TypeError) throw Error('Cannot reach Ghost. Check your connection and retry.');
  throw error;
 } finally {clearTimeout(timer);}
}
function formData(values) {
 const data = new FormData();
 Object.entries(values).forEach(([key,value]) => data.append(key,value));
 return data;
}
function connectionState(ok) {
 $('#connection').classList.toggle('connected', ok);
 $('#connection-label').textContent = online()?(ok?'Online':'Check connection'):ok ? 'Laptop connected' : server ? 'Check connection' : 'Connect laptop';
}
function openSettings() {$('#server').value=server;$('#connect-error').textContent='';$('#settings').showModal();}
$('#connection').onclick=openSettings;
$('#connect-form').onsubmit=async event=>{
 event.preventDefault();
 const button=event.submitter||event.target.querySelector('[type=submit]');
 button.disabled=true;
 const before=server;
 try{
  server=validServer($('#server').value.trim());
  const status=await api('/api/health');
  if(status.name!=='Ghost Studio')throw Error('This address is not a Ghost server.');
  localStorage.setItem('ghost-server',server);
  connectionState(true);
  $('#settings').close();
  toast('Connected to '+new URL(server).host);
  render();
 }catch(error){server=before;$('#connect-error').textContent=error.message;}
 finally{button.disabled=false;}
};
$('#disconnect').onclick=()=>{
 server='';localStorage.removeItem('ghost-server');connectionState(false);$('#settings').close();render();
};
document.querySelectorAll('[data-close]').forEach(button=>button.onclick=()=>$('#'+button.dataset.close).close());
$('#profile-form').onsubmit=async event=>{
 event.preventDefault();event.submitter.disabled=true;
 try{
  if(!online()&&$('#creator-code'))$('#creator-code').parentElement.remove();
  const user=await api('/api/profile',{method:'POST',body:new FormData(event.target)});
  const profiles=stored('ghost-profiles',{});profiles[server]=user;
  localStorage.setItem('ghost-profiles',JSON.stringify(profiles));
  $('#profile').close();event.target.reset();render();
 }catch(error){$('#profile-error').textContent=error.message;}
 finally{event.submitter.disabled=false;}
};
function card(item) {
 return '<a class="card" href="#lesson/'+escape(item.id)+'">'+
 (item.sample?'<img class="thumbnail" src="../demos/'+item.sample+'.jpg" alt="">':'<div class="thumbnail generated"><img src="../assets/ghost.svg" width="50" style="width:50px" alt=""></div>')+
 '<h3>'+escape(item.title)+'</h3><p>'+escape(item.author||profile()?.name||'Professional')+'</p><span class="tag '+escape(item.status)+'">'+escape(item.sample?'Example replay':item.status)+'</span>'+
 (item.status==='failed'?'<p class="error" style="margin-top:10px">'+escape(item.error||'Open this lesson to check the recordings.')+'</p>':'')+'</a>';
}
function empty(title, message, action='') {return '<div class="empty"><h3>'+title+'</h3><p>'+message+'</p>'+action+'</div>';}
async function library(isSaved,version) {
 content.innerHTML=(isSaved?'<h1>Your saved lessons.</h1><p style="margin-top:12px">Pick up where you left off.</p>':'<section class="welcome"><div><h1>See it.<br>Try it.<br>Make it yours.</h1><p>Keep learning from your favourite creators. Take a closer look in Ghost.</p></div><img src="../assets/filmmaker.webp" alt=""></section>')+
 '<div class="section-heading"><h2>'+(isSaved?'Saved for later':'Explore in 3D')+'</h2><small>Pause. Rotate. Learn.</small></div>'+
 '<input class="search" id="search" aria-label="Search lessons" placeholder="Find a skill or a creator">'+
 '<div class="filters">'+['All','Electronics','Making','Cooking','Other'].map((name,index)=>'<button class="chip '+(index?'':'active')+'" data-category="'+name+'">'+name+'</button>').join('')+'</div><div id="library-status"></div><div class="cards" id="cards"></div>'+
 (!isSaved?'<form class="link-paste" id="open-link"><input aria-label="Ghost lesson link" placeholder="Paste a Ghost lesson link" required><button class="secondary">Open lesson</button></form>':'');
 let filter='All';
 function update() {
  const query=$('#search').value.toLowerCase();
  const items=catalog.filter(item=>(!isSaved||saved().includes(saveKey(item)))&&(filter==='All'||item.category===filter)&&(item.title+' '+item.author).toLowerCase().includes(query));
  $('#cards').innerHTML=items.map(card).join('');
  $('#library-status').innerHTML=items.length?'':empty(isSaved?'Save something worth practising.':'No matching lessons.','Open a lesson and tap Save, or try another search.');
 }
 catalog=[...samples];update();
 $('#search').oninput=update;
 document.querySelectorAll('[data-category]').forEach(button=>button.onclick=()=>{
  filter=button.dataset.category;
  document.querySelectorAll('[data-category]').forEach(b=>b.classList.toggle('active',b===button));update();
 });
 if(!isSaved)$('#open-link').onsubmit=event=>{
  event.preventDefault();
  try{
   const url=new URL(event.target.querySelector('input').value.trim());
   if(url.protocol==='ghost:')return receiveLesson({id:url.pathname.split('/').filter(Boolean)[0],server:url.searchParams.get('server')});
   const match=url.pathname.match(/^\/lesson\/([a-f0-9]{16}|demo-(?:kitchen|packing|soldering))$/);
   if(!match)throw Error();
   receiveLesson({id:match[1],server:url.origin});
  }catch{toast('Paste the Ghost lesson link from the video description.');}
 };
 if(server)try{
  const remote=await api('/api/lessons');
  if(version!==renderVersion)return;
  catalog=[...remote,...samples];connectionState(true);update();
 }catch(error){if(version===renderVersion){connectionState(false);$('#library-status').innerHTML='<p class="error">'+escape(error.message)+'</p>';}}
}
function shareURL(item) {return (item.sample?publicOrigin:server)+'/lesson/'+item.id;}
function openReplay(item) {
 activeLesson=item;
 $('#player-title').textContent=item.title;
 $('#player').showModal();
 const iframe=$('#player iframe');
 iframe.removeAttribute('sandbox');iframe.removeAttribute('srcdoc');
 if(online()&&!item.sample&&!item.example)return cloudViewer(item);
 const path=item.example?'../demos/'+item.example+'.html':item.sample?'../demos/'+item.sample+'.html':server+'/replay/'+item.id+(item.status==='published'?'':'?access='+encodeURIComponent(profile()?.token||''));
 $('#player iframe').src=path;
}
$('#player').addEventListener('close',()=>{$('#player iframe').removeAttribute('src');$('#player iframe').removeAttribute('srcdoc');});
window.addEventListener('message',event=>{
 if(event.source===$('#player iframe').contentWindow&&event.data==='ghost-close-demo')$('#player').close();
});
function share(item) {
 $('#share p').textContent=online()||item.sample?'Paste this link into your YouTube description. Anyone with the link can open it in Ghost or a browser.':'Share this lesson with learners on the same Wi-Fi.';
 activeLesson=item;$('#share-url').value=shareURL(item);$('#test-share').href=shareURL(item);$('#share').showModal();
}
async function copy(text) {
 try{await navigator.clipboard.writeText(text);}
 catch{
  const field=document.createElement('textarea');field.value=text;document.body.append(field);field.select();
  const ok=document.execCommand('copy');field.remove();if(!ok)throw Error('Select and copy the link above.');
 }
 toast('Link copied. Paste it into your YouTube description.');
}
$('#copy-share').onclick=()=>copy($('#share-url').value).catch(error=>toast(error.message));
$('#native-share').onclick=async()=>{
 const text='Explore this tutorial in 3D with Ghost. Join the same Wi-Fi as the creatorâ€™s laptop.\n'+$('#share-url').value;
 if(window.GhostNative)GhostNative.postMessage(JSON.stringify({action:'share',text}));
 else if(navigator.share)try{await navigator.share({title:activeLesson.title,text,url:$('#share-url').value});}catch{}
 else copy(text).catch(error=>toast(error.message));
};
async function lesson(id,version) {
 content.innerHTML='<p>Opening lessonâ€¦</p>';
 let item=samples.find(item=>item.id===id);
 if(!item)try{item=await api('/api/lesson/'+encodeURIComponent(id));}catch(error){
  if(version===renderVersion)content.innerHTML='<a class="back" href="#learn">â€¹ Back to lessons</a>'+empty('Lesson unavailable',escape(error.message),'<button class="primary" id="reconnect">Connect laptop</button>');
  $('#reconnect')?.addEventListener('click',openSettings);return;
 }
 if(version!==renderVersion)return;
 activeLesson=item;
 const draft=item.status!=='published';
 const own=!!profile();
 const link=!window.GhostNative&&location.hostname!=='appassets.androidplatform.net'&&item.status==='published'?'<div class="open-app"><div><strong>Continue in Ghost</strong><p>Open this lesson in your installed app.</p></div><a href="ghost://lesson/'+item.id+'?server='+encodeURIComponent(item.sample?'':server)+'">Open app</a></div>':'';
 content.innerHTML='<a class="back" href="'+(draft?'#studio':'#learn')+'">â€¹ Back</a>'+link+
 (item.sample?'<img class="lesson-cover" src="../demos/'+item.sample+'.jpg" alt="">':'')+
 '<div class="lesson-intro"><div><span class="tag">'+escape(item.category)+'</span><h1 style="margin-top:15px">'+escape(item.title)+'</h1><p class="author">By '+escape(item.author)+'</p><p class="description">'+escape(item.description)+'</p>'+
 (item.sample?'<p class="credit">Example footage adapted from <a href="https://huggingface.co/datasets/humyn-labs/APAC-Egocentric-Stereo-Labeled">Humyn Labs</a> under <a href="https://creativecommons.org/licenses/by/4.0/">CC BY 4.0</a>.</p>':'')+
 '</div><aside class="panel"><h3>'+(['published','ready'].includes(item.status)?'Take a closer look.':item.status==='failed'?'Check your recordings.':'Your replay is on its way.')+'</h3><p>'+(item.status==='failed'?'We could not build a reliable 3D replay. The feedback below explains what needs attention.':'Rotate between camera angles. Check the original views for fine details and hidden contacts.')+'</p><div class="buttons">'+
 (['published','ready'].includes(item.status)?'<button id="watch" class="primary">Open 3D replay</button>':'')+
 (item.youtube?'<a class="secondary" target="_blank" rel="noopener" href="'+escape(item.youtube)+'">Watch on YouTube â†—</a>':'')+
 (item.status==='published'?'<button id="save" class="secondary">'+(saved().includes(saveKey(item))?'Saved âœ“':'Save lesson')+'</button>':'')+
 (item.status==='published'?'<button class="secondary" id="share-lesson">Share lesson</button>':'')+
 (item.status==='ready'&&own?'<button class="secondary" id="publish">Publish lesson</button>':'')+
 '</div></aside></div><div id="job-status"></div>';
 $('#watch')?.addEventListener('click',()=>openReplay(item));
 $('#save')?.addEventListener('click',()=>{
  let items=saved();const key=saveKey(item);
  items=items.includes(key)?items.filter(i=>i!==key):[...items,key];
  localStorage.setItem('ghost-saved',JSON.stringify(items));$('#save').textContent=items.includes(key)?'Saved âœ“':'Save lesson';
 });
 $('#share-lesson')?.addEventListener('click',()=>share(item));
 $('#publish')?.addEventListener('click',async event=>{
  event.target.disabled=true;
  try{
   const published=await api('/api/lesson/'+id+'/publish',{method:'POST'});
   await render();share(published);
  }catch(error){toast(error.message);event.target.disabled=false;}
 });
 if(draft){
  $('#job-status').innerHTML='<div class="status-panel"><strong>'+escape({draft:'Add your replay',uploading:'Uploading clips',queued:'Waiting for the laptop',processing:'Building your 3D replay',failed:'Processing needs attention',ready:'Ready to publish'}[item.status]||item.status)+'</strong><p>'+escape(item.error||item.stage||(online()?(item.status==='ready'?'Preview your lesson before sharing it.':item.status==='draft'?'Choose a recording to start.':'Keep the creator tab open while Ghost builds your preview.'):'Processing runs on the laptop. You can leave this screen and return later.'))+'</p>'+
  (['queued','processing','uploading'].includes(item.status)?'<div class="progress"><span></span></div>':'')+
  (['draft','failed'].includes(item.status)||(online()&&item.status==='processing')?'<a href="#upload/'+id+'" class="primary" style="margin-top:15px">Add recording</a>':'')+'</div>';
  if(['processing','queued','uploading'].includes(item.status))poll=setTimeout(()=>render(),4000);
 }
}
async function studio(version) {
 if(!server){
  content.innerHTML='<section class="welcome"><div><h1>Your skill.<br>Their next step.</h1><p>Give your YouTube audience a closer look.</p></div><img src="../assets/filmmaker.webp" alt=""></section>'+
  empty('Connect your laptop to begin.','Your laptop processes the videos and shares lessons with learners on this Wi-Fi.','<button class="primary" id="studio-connect">Connect laptop</button>');
  $('#studio-connect').onclick=openSettings;return;
 }
 if(!profile()){
  if(online()&&!$('#creator-code')){
   $('#profile-form p').textContent='Enter an invite for a new workspace or your existing workspace key to sign in.';
   $('#profile-error').insertAdjacentHTML('beforebegin','<label>Creator invite<input required type="password" id="creator-code" name="code" autocomplete="off"></label>');
  }
  content.innerHTML=empty('Create your professional profile.','Publish a lesson, copy its link and add it to your YouTube description.','<button class="primary" id="create-profile">Create profile</button>');
  $('#create-profile').onclick=()=>{$('#profile-error').textContent='';$('#profile').showModal();};return;
 }
 content.innerHTML='<div class="profile-banner"><div><p>Professional workspace</p><h1>'+escape(profile().name)+'</h1><p>Create a 3D companion for your YouTube tutorials.</p></div><a class="primary" href="#create">New lesson</a></div><div id="mine"><p>Loading your lessonsâ€¦</p></div>';
 try{
  if(online()){
   const actions=document.createElement('div');actions.className='buttons';
   actions.innerHTML='<button class="secondary" id="copy-key">Copy private workspace key</button><button class="secondary" id="logout">Sign out</button>';
   $('#mine').before(actions);
   $('#copy-key').onclick=async()=>{try{await navigator.clipboard.writeText(profile().token);toast('Private key copied. Store it securely.')}catch{toast('Clipboard unavailable. Keep this browser signed in.')}};
   $('#logout').onclick=()=>{const profiles=stored('ghost-profiles',{});delete profiles[server];localStorage.setItem('ghost-profiles',JSON.stringify(profiles));render()};
  }
  const items=await api('/api/mine');if(version!==renderVersion)return;
  $('#mine').insertAdjacentHTML('beforebegin','<div class="summary">'+[['Lessons',items.length],['Published',items.filter(i=>i.status==='published').length],['In progress',items.filter(i=>['processing','queued','uploading'].includes(i.status)).length],['Failed',items.filter(i=>i.status==='failed').length]].map(([label,n])=>'<div>'+label+'<strong>'+n+'</strong></div>').join('')+'</div>');
  $('#mine').innerHTML=items.length?'<div class="cards">'+items.map(card).join('')+'</div>':empty('Your first lesson starts here.','Add a title and YouTube link, then upload your recordings or a Ghost replay.','<a href="#create" class="primary">Create a lesson</a>');
  if(items.some(i=>['processing','queued','uploading'].includes(i.status)))poll=setTimeout(render,5000);
 }catch(error){if(version===renderVersion)$('#mine').innerHTML='<p class="error">'+escape(error.message)+'</p>';}
}
function create() {
 if(!server||!profile()){location.hash='studio';return;}
 content.innerHTML='<a class="back" href="#studio">â€¹ Professional workspace</a><div class="form-panel"><h1>A new way into your tutorial.</h1><p>Your YouTube video tells the story. Ghost gives learners a closer look at the action.</p><form id="lesson-form">'+
 '<label>Lesson title<input name="title" required minlength="3" maxlength="100" placeholder="e.g. Build your first breadboard circuit"></label>'+
 '<label>YouTube video link<input name="youtube" type="url" placeholder="https://www.youtube.com/watch?v=â€¦" inputmode="url"></label><p class="note">Optional while preparing your submission. Add your own tutorialâ€™s link here.</p>'+
 '<label>What will learners practise?<textarea name="description" maxlength="2000" placeholder="Explain what to watch for and which movement to try."></textarea></label>'+
 '<label>Category<select name="category"><option>Electronics</option><option>Making</option><option>Cooking</option><option>Other</option></select></label>'+
 '<p class="error" id="create-error"></p><button class="primary" style="width:100%;margin-top:20px">Continue to recording</button></form></div>';
 $('#lesson-form').onsubmit=async event=>{
  event.preventDefault();event.submitter.disabled=true;
  try{const item=await api('/api/lessons',{method:'POST',body:new FormData(event.target)});location.hash='upload/'+item.id;}
  catch(error){$('#create-error').textContent=error.message;event.submitter.disabled=false;}
 };
}
function upload(id) {
 if(online()&&profile()&&/^[a-f0-9]{16}$/.test(id))return cloudUpload(id);
 if(!server||!profile()){location.hash='studio';return;}
 content.innerHTML='<a href="#lesson/'+escape(id)+'" class="back">â€¹ Lesson details</a><div class="form-panel"><h1>Bring the skill into 3D.</h1><p>Choose how to add your replay. Keep the laptop running until processing finishes.</p>'+
 '<label>Recording source<select id="upload-type"><option value="videos">Camera recordings</option><option value="replay">Existing Ghost replay file</option><option value="example">Use a submission example</option></select></label>'+
 '<form id="upload-form"><div id="upload-fields"></div><p class="error" id="upload-error"></p><p class="note" id="upload-status"></p><button class="primary" id="upload-button" style="width:100%;margin-top:22px">Send to laptop</button></form></div>';
 function fields() {
  const type=$('#upload-type').value;
  if(type==='example')$('#upload-fields').innerHTML='<label>Example<select name="sample"><option value="soldering">Soldering a speaker</option><option value="packing">Packing earphones</option><option value="kitchen">Slicing an onion</option></select></label><p class="note">This uses credited Humyn Labs footage so you can demonstrate the publishing flow.</p>';
  else if(type==='replay')$('#upload-fields').innerHTML='<label>Exported Ghost replay<input type="file" name="replay" accept=".html,text/html" required></label><p class="note">Choose the offline HTML exported by Ghost Studio on your laptop.</p>';
  else $('#upload-fields').innerHTML='<label>Processing<select id="camera-mode"><option value="automatic">Automatic Â· three videos</option><option value="phones">Advanced Â· calibrated phones</option><option value="rig">Advanced Â· rectified stereo pair</option></select></label>'+
   '<div id="auto-settings"><label>What did you record?<select name="scene"><option value="moving">A moving tutorial Â· three fixed phones</option><option value="static">A still scene Â· nothing changed between angles</option></select></label><p class="note">Upload the original videos. Ghost estimates the lenses and camera positions. Moving tutorials need overlapping recordings with shared sound for automatic timing. Still scenes produce one explorable 3D moment. This experimental mode checks the footage before reconstruction.</p></div>'+
   '<div id="multi-upload"><label>Choose your videos<input name="recordings" type="file" accept="video/*" multiple></label><p id="video-count" class="note">Select 3–12 videos together. Up to 440 MB each and 2 GB combined. Ghost evaluates the clips and reconstructs a supported three-view group; it does not fuse every upload.</p></div>'+
   ['A','B','C'].map((letter,index)=>'<fieldset><legend>Camera '+letter+(index===2?' (optional)':'')+'</legend><label>Video<input name="'+letter.toLowerCase()+'" type="file" accept="video/*" '+(index<2?'required':'')+'></label><div class="phone-settings"><label>Camera profile JSON<input class="profile-file" type="file" accept=".json,application/json"></label><label>Three flash start times, in seconds<input class="flash-times" placeholder="1.20, 5.80, 12.10"></label></div></fieldset>').join('')+
   '<details><summary>Replay options</summary><div class="row"><label><span id="start-label">Start within shared footage (seconds)</span><input name="start" type="number" min="0" step=".01" value="0" required></label><label>Replay duration (seconds)<input name="duration" type="number" min=".1" max="30" step=".1" value="10" required></label></div>'+
   '<label>Samples per second<select name="fps"><option>12</option><option>24</option><option>30</option></select></label>'+
   '<label id="refine-option" style="display:flex;align-items:center"><input style="width:auto" type="checkbox" name="refine" checked>Refine depth using the laptop GPU</label>'+
   '</details><p class="note" id="calibration-help">Camera profiles come from the laptop calibration tool. <a target="_blank" rel="noopener" href="https://github.com/apranav1711-byte/GHOST/blob/main/CAPTURE.md">Open capture guide â†—</a></p>';
  if(type==='videos'){$('#camera-mode').onchange=()=>{
   const rig=$('#camera-mode').value==='rig';
   const automatic=$('#camera-mode').value==='automatic';
   document.querySelectorAll('.phone-settings').forEach(el=>el.hidden=rig||automatic);
   $('#auto-settings').hidden=!automatic;$('#calibration-help').hidden=rig||automatic;
   $('#refine-option').hidden=automatic;
   $('#start-label').textContent=automatic?'Start within shared footage (seconds)':rig?'Start (seconds)':'Start after first flash (seconds)';
   $('#multi-upload').hidden=!automatic;
   document.querySelector('input[name=recordings]').required=automatic;
   document.querySelectorAll('fieldset').forEach((field,i)=>{field.hidden=automatic||(rig&&i===2);field.querySelector('input[type=file]').required=!automatic&&i<2;});
   document.querySelectorAll('fieldset legend')[2].textContent=automatic?'Camera C':'Camera C (optional)';
   document.querySelectorAll('fieldset')[2].hidden=rig||automatic;
   if(rig)document.querySelector('input[name=c]').value='';
  };$('#camera-mode').onchange();
  document.querySelector('input[name=recordings]').onchange=event=>{const files=[...event.target.files];$('#video-count').textContent=files.length+' videos · '+Math.round(files.reduce((sum,file)=>sum+file.size,0)/1024**2)+' MB. Ghost evaluates all uploads and uses a supported group of three.';};}
 }
 $('#upload-type').onchange=fields;fields();
 $('#upload-form').onsubmit=async event=>{
  event.preventDefault();
  const button=$('#upload-button');button.disabled=true;$('#upload-error').textContent='';
  try{
   const type=$('#upload-type').value;
   const data=new FormData(event.target);
   if(type==='videos'){
    const rig=$('#camera-mode').value==='rig';
    const automatic=$('#camera-mode').value==='automatic';
    if(automatic){
     const files=data.getAll('recordings').filter(file=>file?.size);
     if(files.length<3||files.length>12)throw Error('Choose 3–12 videos together.');
     if(files.some(file=>file.size>440*1024**2)||files.reduce((n,file)=>n+file.size,0)>2*1024**3)throw Error('Keep each video below 440 MB and the total below 2 GB.');
     for(const key of ['a','b','c'])data.delete(key);
     data.append('details',JSON.stringify({scene:data.get('scene'),start:Number(data.get('start')),duration:Number(data.get('duration')),fps:Number(data.get('fps'))}));
    }else{
    data.delete('recordings');
    const cameraFiles=['a','b','c'].map(k=>data.get(k)).filter(file=>file?.size);
    if(cameraFiles.length<2)throw Error('Choose both camera recordings.');
    if(automatic&&cameraFiles.length!==3)throw Error('Choose all three camera recordings.');
    if(!data.get('c')?.size)data.delete('c');
    const views=[];
    for(const field of [...document.querySelectorAll('fieldset')].slice(0,cameraFiles.length)){
     if(rig||automatic){views.push({});continue;}
     const file=field.querySelector('.profile-file').files[0];
     if(!file)throw Error('Choose a calibration profile for each camera.');
     const profile=JSON.parse(await file.text());
     const times=field.querySelector('.flash-times').value.split(',').map(s=>Number(s.trim()));
     if(times.length!==3||times.some(v=>!Number.isFinite(v)||v<0)||times[0]>=times[1]||times[1]>=times[2])throw Error('Enter three increasing flash times for each camera.');
     views.push({profile,times});
    }
    data.append('details',JSON.stringify({mode:automatic?'automatic':'calibrated',scene:data.get('scene'),views,aligned:rig,start:Number(data.get('start')),duration:Number(data.get('duration')),fps:Number(data.get('fps')),refine:data.has('refine')}));
    }
   }
   $('#upload-type').disabled=true;
   const endpoint=type==='videos'&&$('#camera-mode').value==='automatic'?'multi-videos':{videos:'videos',replay:'replay',example:'example'}[type];
   await sendUpload('/api/lesson/'+id+'/'+endpoint,data);
   toast(type==='videos'?'Clips sent. Your laptop is building the replay.':'Replay added. Preview it before publishing.');
   location.hash='lesson/'+id;
  }catch(error){$('#upload-error').textContent=error.message;button.disabled=false;$('#upload-type').disabled=false;}
 };
}
function sendUpload(path,data) {
 return new Promise((resolve,reject)=>{
  const xhr=new XMLHttpRequest();
  xhr.open('POST',server+path);
  xhr.setRequestHeader('Authorization','Bearer '+profile().token);
  xhr.timeout=30*60*1000;
  xhr.upload.onprogress=event=>{
   $('#upload-status').textContent=event.lengthComputable?'Uploading '+Math.round(event.loaded/event.total*100)+'% â€” keep this screen open.':'Uploading to your laptopâ€¦';
  };
  xhr.onload=()=>{
   let value;try{value=JSON.parse(xhr.responseText);}catch{reject(Error('Unexpected response from the laptop.'));return;}
   if(xhr.status>=200&&xhr.status<300)resolve(value);
   else reject(Error(typeof value.detail==='string'?value.detail:'The upload failed. Check your files.'));
  };
  xhr.onerror=()=>reject(Error('Upload interrupted. Check Wi-Fi, then reopen the lesson to see its status.'));
  xhr.ontimeout=()=>reject(Error('Upload timed out. Reopen the lesson to check its status.'));
  xhr.send(data);
 });
}
async function render() {
 clearTimeout(poll);
 const version=++renderVersion;
 const [route='learn',id]=location.hash.slice(1).split('/');
 document.querySelectorAll('[data-nav]').forEach(link=>link.classList.toggle('active',link.dataset.nav===route||(link.dataset.nav==='studio'&&['upload','create'].includes(route))));
 if(route==='learn'||!route)await library(false,version);
 else if(route==='saved')await library(true,version);
 else if(route==='studio')await studio(version);
 else if(route==='create')create();
 else if(route==='upload')upload(id);
 else if(route==='lesson')await lesson(id,version);
 else{location.hash='learn';return;}
}
window.receiveLesson=async({id,server:incoming})=>{
 if(!/^[a-zA-Z0-9-]{1,64}$/.test(id)){toast('Invalid lesson link.');return;}
 try{
  if(incoming&&!id.startsWith('demo-')){if(validServer(incoming)!==publicOrigin&&validServer(incoming)!==server)throw Error('Connect to this server in Settings first.');server=validServer(incoming);localStorage.setItem('ghost-server',server);}
  document.querySelectorAll('dialog[open]').forEach(dialog=>dialog.close());
  if(server)api('/api/health').then(()=>connectionState(true)).catch(()=>connectionState(false));
  if(location.hash==='#lesson/'+id)await render();else location.hash='lesson/'+id;
 }catch(error){toast(error.message);}
};
window.ghostBack=()=>{
 const opened=document.querySelector('dialog[open]');
 if(opened){opened.close();return true;}
 if(location.hash&&location.hash!=='#learn'){location.hash='learn';return true;}
 return false;
};
window.addEventListener('hashchange',()=>{window.scrollTo(0,0);render();});
const linked=location.pathname.match(/^\/lesson\/([a-f0-9]{16}|demo-(?:kitchen|packing|soldering))$/);
if(linked){if(location.port==='8188')server=location.origin;receiveLesson({id:linked[1],server:location.origin});}
else{
 if(!server&&location.port==='8188'){server=location.origin;localStorage.setItem('ghost-server',server);}
 render();
}
if(location.origin===publicOrigin){$('#connection').disabled=true;$('#connection').setAttribute('aria-label','Service status');}
if(server)api('/api/health').then(()=>connectionState(true)).catch(()=>connectionState(false));
