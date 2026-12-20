const publicOrigin='https://ghost-threesix.vercel.app';
function online(){return server===publicOrigin}
function sendJob(id,action,body={}){
 return api('/api/lesson/'+id+'/'+action,{method:'POST',body:JSON.stringify(body),headers:{'Content-Type':'application/json'}})
}
async function cloudViewer(item){
 const frame=$('#player iframe');
 frame.removeAttribute('srcdoc');
 frame.removeAttribute('src');
 $('#player-title').textContent='Loading replay…';
 try{
  const parts=[];
  for(let i=0;i<item.parts;i++){
   const r=await api('/api/lesson/'+item.id+'/data?n='+i);
   parts.push(r.part);
  }
  const clip=JSON.parse(parts.join(''));
  if(!clip.independent||!Array.isArray(clip.frames))throw Error('Invalid replay');
  const template=await (await fetch('viewer.txt')).text();
  if(activeLesson!==item||!$('#player').open)return;
  frame.setAttribute('sandbox','allow-scripts');
  frame.srcdoc=template.replace('__CLIP__',()=>JSON.stringify(clip).replaceAll('<','\\u003c'));
  $('#player-title').textContent=item.title;
 }catch(e){$('#player-title').textContent=e.message}
}
function cloudUpload(id){
 content.innerHTML='<a class="back" href="#studio">‹ Workspace</a><section class="form-panel"><h1>Build your replay</h1><p>Choose 1–3 short recordings of the same action. Start each at the same moment. Ghost estimates depth separately for each view on this device. Keep this tab open.</p><form id="online-form"><label>Camera recordings<input type="file" multiple accept="video/*" required></label><label>Preview length<select><option value="3">3 seconds</option><option value="6">6 seconds</option><option value="10">10 seconds</option></select></label><p class="note">The first run loads a 50 MB model. Only the silent replay is uploaded. Publishing makes the replay public.</p><p role="status" id="build-state"></p><button class="primary">Generate 3D replay</button></form><button class="secondary" id="example">Use soldering example</button><p class="error" id="job-error"></p></section>';
 const state=$('#build-state'),error=$('#job-error');
 $('#example').onclick=async()=>{try{await sendJob(id,'example',{sample:'soldering'});location.hash='lesson/'+id}catch(e){error.textContent=e.message}};
 $('#online-form').onsubmit=async e=>{
  e.preventDefault();
  const files=Array.from(e.target.querySelector('input').files);
  if(files.length>3){error.textContent='Choose up to three clips.';return}
  e.submitter.disabled=true;$('#example').disabled=true;error.textContent='';
  let run;
  try{
   state.textContent='Opening workspace…';
   run=(await sendJob(id,'start')).run;
   const replay=await infer(files,+e.target.querySelector('select').value,msg=>state.textContent=msg);
   const parts=[],serialized=JSON.stringify(replay);
   for(let k=0;k<serialized.length;k+=2400000)parts.push(serialized.slice(k,k+2400000));
   for(let i=0;i<parts.length;i++){
    state.textContent='Saving preview '+(i+1)+' of '+parts.length;
    await sendJob(id,'progress',{run,part:parts[i]});
   }
   await sendJob(id,'finish',{run,parts:parts.length});location.hash='lesson/'+id;
  }catch(ex){
   state.textContent='';error.textContent=ex.message;
   if(run)await sendJob(id,'fail',{run,error:ex.message}).catch(()=>{});
   e.submitter.disabled=false;$('#example').disabled=false
  }
 };
}
async function infer(files,duration,report){
 const urls=files.map(f=>URL.createObjectURL(f));
 let model;
 function wait(v,event,action){
  return new Promise((done,fail)=>{
   const t=setTimeout(()=>fail(Error('Video decoding timed out. Try an H.264 MP4.')),15000);
   v['on'+event]=()=>{clearTimeout(t);done()};
   v.onerror=()=>{clearTimeout(t);fail(Error('Cannot decode this recording. Try an H.264 MP4.'))};
   action()
  })
 }
 try{
  const videos=await Promise.all(urls.map(async url=>{
   const v=document.createElement('video');v.muted=true;v.playsInline=true;v.preload='auto';
   await wait(v,'loadeddata',()=>v.src=url);return v
  }));
  const aspect=videos[0].videoWidth/videos[0].videoHeight;
  if(videos.some(v=>Math.abs(v.videoWidth/v.videoHeight-aspect)>.03))throw Error('Use the same orientation and aspect ratio on all phones.');
  const length=Math.min(duration,...videos.map(v=>v.duration));
  if(!(length>.3))throw Error('Choose a longer recording.');
  report('Loading Depth Anything V2…');
  const root=publicOrigin+'/runtime/';
  const ort=await import(root+'ort.wasm.bundle.min.mjs');
  ort.env.wasm.numThreads=1;ort.env.wasm.wasmPaths=root;
  const weights=await fetch(root+'depth-small.onnx');
  if(!weights.ok)throw Error('Depth model unavailable');
  model=await ort.InferenceSession.create(new Uint8Array(await weights.arrayBuffer()),{executionProviders:['wasm']});
  const w=2*Math.round(320*Math.min(1,aspect)),h=2*Math.round(320/Math.max(1,aspect)),dw=w/2,dh=h/2;
  const mw=aspect>1?252:168,mh=aspect>1?168:252,N=mw*mh;
  const canvas=(width,height)=>{const c=document.createElement('canvas');c.width=width;c.height=height;return c};
  const rgb=canvas(w,h),net=canvas(mw,mh),small=canvas(dw,dh),map=canvas(dw*videos.length,dh);
  const input=net.getContext('2d',{willReadFrequently:true}),g=small.getContext('2d',{willReadFrequently:true}),depth=map.getContext('2d');
  const count=Math.ceil(length*8),frames=[];
  for(let i=0;i<count;i++){
   const src=[];
   for(const [eye,v] of videos.entries()){
    report('Building frame '+(i+1)+' of '+count+' · Camera '+('ABC'[eye]));
    if(i)await wait(v,'seeked',()=>v.currentTime=i/8);
    rgb.getContext('2d').drawImage(v,0,0,w,h);
    src.push(rgb.toDataURL('image/jpeg',.9).split(',')[1]);
    input.drawImage(rgb,0,0,mw,mh);
    const pixels=input.getImageData(0,0,mw,mh),values=new Float32Array(3*N);
    for(let k=0;k<3;k++)for(let j=0;j<N;j++)values[k*N+j]=(pixels.data[j*4+k]/255-[.485,.456,.406][k])/[.229,.224,.225][k];
    const output=await model.run({pixel_values:new ort.Tensor('float32',values,[1,3,mh,mw])});
    const z=output[model.outputNames[0]].data;
    if(z.length!==N||!Number.isFinite(z[0]))throw Error('Unexpected depth output.');
    const sorted=z.slice().sort(),low=sorted[Math.floor(N*.025)],span=Math.max(.001,sorted[Math.floor(N*.975)]-low);
    for(let j=0;j<N;j++)pixels.data[4*j]=pixels.data[4*j+1]=pixels.data[4*j+2]=255*(z[j]-low)/span;
    input.putImageData(pixels,0,0);g.drawImage(net,0,0,dw,dh);
    const packed=g.getImageData(0,0,dw,dh);
    for(let k=0;k<packed.data.length;k+=4){
     const code=Math.round(1024*(.86+.28*packed.data[k]/255));
     packed.data[k]=code&255;packed.data[k+1]=code>>8;packed.data[k+2]=255;packed.data[k+3]=255;
    }
    depth.putImageData(packed,eye*dw,0)
   }
   frames.push({src,ms:i*125,depth:map.toDataURL().split(',')[1]})
  }
  const f=w*.86,view={center:[0,0,0],ray:[[1/f,0,-dw/f],[0,1/f,-dh/f],[0,0,1]],projection:[[f,0,dw,0],[0,f,dh,0],[0,0,1,0]]};
  return {independent:true,views:videos.map(()=>view),size:[w,h],depthSize:[dw,dh],supported:count,pivot:0,minimum:0,frames}
 }finally{urls.forEach(u=>URL.revokeObjectURL(u));if(model)await model.release()}
}
