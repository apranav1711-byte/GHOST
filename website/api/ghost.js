const {put,get,list}=require('@vercel/blob');
const {randomBytes,createHash}=require('node:crypto');
const id=()=>randomBytes(8).toString('hex');
const hash=x=>createHash('sha256').update(x).digest('hex');
const check=(v,msg,status=400)=>{if(!v)throw Object.assign(new Error(msg),{status})};
const save=(key,o,opts={})=>put(key,JSON.stringify(o),{access:'private',contentType:'application/json',allowOverwrite:true,...opts});
async function read(key){
 const r=await get(key,{access:'private',useCache:false});
 if(!r)return null;
 return new Response(r.stream).json()
}
const clean=({owner,...item})=>item;
module.exports=async(req,res)=>{
 res.setHeader('Cache-Control','private, no-store');
 if(req.headers.origin==='https://appassets.androidplatform.net'){
  res.setHeader('Access-Control-Allow-Origin',req.headers.origin);
  res.setHeader('Access-Control-Allow-Headers','Content-Type, Authorization');
  res.setHeader('Access-Control-Allow-Methods','GET,POST,OPTIONS');
 }
 if(req.method==='OPTIONS')return res.status(204).end();
 const route=String(req.query.route||''),token=(req.headers.authorization||'').replace(/^Bearer /,''),post=req.method==='POST';
 const body=req.body||{}, owner=hash(token), ok=o=>res.status(200).json(o);
 try{
  if(route==='health')return ok({name:'Ghost Studio',version:3});
  if(route==='monitor')check(token&&token===process.env.GHOST_ADMIN,'Invalid operator key',403);
  if(route==='profile'&&post){
   if(/^[a-f0-9]{64}$/.test(body.code)){
    const existing=await read('users/'+hash(body.code));check(existing,'Invalid workspace key',403);
    return ok({name:existing.name,token:body.code})
   }
   check(body.code&&body.code===process.env.GHOST_CREATOR,'Check your creator invite code.',403);
   const name=String(body.name||'').trim();check(name.length>=2&&name.length<=60,'Enter a name.');
   const key=randomBytes(32).toString('hex');
   await save('users/'+hash(key),{name});return ok({name,token:key})
  }
  if(['lessons','mine','monitor'].includes(route)&&!post){
   if(route==='mine')check(token&&await read('users/'+owner),'Sign in again.',403);
   const files=await list({prefix:'jobs/',limit:1000});
   const items=[];
   for(let i=0;i<files.blobs.length;i+=10){
    const rows=await Promise.all(files.blobs.slice(i,i+10).map(x=>read(x.pathname)));
    for(const r of rows)if(r&&(route==='monitor'||(route==='mine'?r.owner===owner:r.status==='published')))items.push(clean(r));
   }
   return ok(items.sort((a,b)=>b.updated-a.updated))
  }
  if(route==='lessons'&&post){
   const user=token&&await read('users/'+owner);check(user,'Creator access required',403);
   const title=String(body.title||'').trim(),youtube=String(body.youtube||'').trim();
   check(title.length>=3&&title.length<=100,'Check the lesson title.');
   check(!youtube||/^https:\/\/(?:www\.)?(?:youtube\.com\/watch\?v=|youtu\.be\/)[\w-]{11}(?:[?&][^\s]*)?$/.test(youtube),'Use a YouTube watch link.');
   const row={id:id(),owner,title,youtube,description:String(body.description||'').slice(0,2000),category:String(body.category||'Other').slice(0,40),author:user.name,status:'draft',updated:Date.now()};
   await save('jobs/'+row.id,row);return ok(clean(row))
  }
  const m=/^lesson\/([a-f0-9]{16})(?:\/(start|progress|finish|fail|publish|data|example))?$/.exec(route);
  check(m,'Unknown action',404);
  const key='jobs/'+m[1],row=await read(key),act=m[2];
  check(row&&(row.status==='published'||row.owner===owner),'Lesson unavailable',404);
  if(!post&&!act)return ok(clean(row));
  if(!post&&act==='data'){
   check(['ready','published'].includes(row.status)&&row.parts,'No replay',404);
   const n=Number(req.query.n);check(Number.isInteger(n)&&n>=0&&n<row.parts,'Invalid part');
   return ok(await read('clips/'+row.id+'/'+row.run+'/'+n))
  }
  check(post&&row.owner===owner&&row.status!=='published','Creator access required',403);
  if(act==='start'||act==='example'){
   check(['draft','failed','processing'].includes(row.status),'Already ready',409);
   if(act==='example'){
    check(['soldering','packing','kitchen'].includes(body.sample),'Invalid sample');
    row.example=body.sample;row.status='ready';row.stage='';row.error=''
   }else Object.assign(row,{run:id(),status:'processing',stage:'Preparing video',parts:0,error:''});
  }else if(act==='publish'){
   check(row.status==='ready','Preview your replay first');row.status='published'
  }else{
   check(row.status==='processing'&&row.run===body.run,'Job expired',409);
   if(act==='progress'){
    check(row.parts<16&&typeof body.part==='string'&&body.part.length<=3000000,'Invalid replay chunk');
    await save('clips/'+row.id+'/'+row.run+'/'+row.parts,{part:body.part});row.parts++;
    row.stage='Saving replay · '+row.parts+' parts'
   }else if(act==='finish'){
    check(row.parts>0&&row.parts===body.parts,'Incomplete replay');row.status='ready';row.stage=''
   }else if(act==='fail'){
    row.status='failed';row.error=String(body.error||'Processing failed').slice(0,280);row.stage=''
   }else throw new Error('Unknown operation')
  }
  row.updated=Date.now();await save(key,row);return ok(clean(row))
 }catch(e){console.error(route,e.status||500,e.name);res.status(e.status||500).json({detail:e.status?e.message:'Storage unavailable. Please retry.'})}
}
