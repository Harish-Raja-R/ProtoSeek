const fs=require('node:fs'),path=require('node:path')
const file=n=>path.join(__dirname,n)
const str=n=>fs.readFileSync(file(n),'utf8').trimEnd()
const docs=str('docs.jsonl').split('\n').map(line=>JSON.parse(line))
const words=JSON.parse(str('terms.json')),lex=new Map(words.map((w,i)=>[w,i]))
const vocab=str('vocab.txt').split(/\r?\n/)
const tuning=JSON.parse(str('selected.json'))
const arrays=new Map()
function load(name,T){
 if(!arrays.has(name)){
  const buf=fs.readFileSync(file(name))
  arrays.set(name,new T(buf.buffer,buf.byteOffset,buf.length/T.BYTES_PER_ELEMENT))
 }
 return arrays.get(name)
}
const methods=['count','tfidf','bm25','splade','rrf','colbert','hybrid','tuned']
async function encode(name,q){
 if(process.env.LOCAL_RUN)return JSON.parse((await require('./'+name+'/'+name+'.js').handler({queryStringParameters:{q}})).body)
 const origin=process.env.DEPLOY_URL||process.env.URL
 const res=await fetch(origin+'/.netlify/functions/'+name+'?'+new URLSearchParams({q}),{signal:AbortSignal.timeout(24000)})
 if(!res.ok)throw Error(name+' unavailable '+res.status)
 return res.json()
}
function queryTerms(name,q){
 const counts=new Map(),idf=load('idf',Float32Array)
 for(const word of q.toLowerCase().match(/[\p{L}\p{N}_]+/gu)||[]){
  const i=lex.get(word)
  if(i!==undefined)counts.set(i,(counts.get(i)||0)+1)
 }
 const x=[...counts].map(([i,n])=>[i,n*(name==='tfidf'?idf[i]:1)])
 const len=Math.hypot(...x.map(a=>a[1]))||1
 if(name!=='bm25')x.forEach(a=>a[1]/=len)
 return x
}
function stage(name,terms,allowed,depth){
 const ptr=load(name+'.ptr',Int32Array),ids=load(name+'.ids',Uint16Array),vals=load(name+'.values',Float32Array)
 const scores=new Float64Array(docs.length),labels=name==='splade'?vocab:words
 for(const [term,w] of terms)for(let i=ptr[term];i<ptr[term+1];i++)scores[ids[i]]+=w*vals[i]
 const order=allowed.filter(i=>scores[i]>0).sort((a,b)=>scores[b]-scores[a]).slice(0,depth)
 function evidence(i){
  const pairs=[]
  for(const [term,w] of terms){
   let lo=ptr[term],hi=ptr[term+1]
   while(lo<hi){const mid=(lo+hi)>>1;if(ids[mid]<i)lo=mid+1;else hi=mid}
   if(lo<ptr[term+1]&&ids[lo]===i)pairs.push([labels[term],vals[lo]*w])
  }
  return {terms:pairs.sort((a,b)=>b[1]-a[1]).slice(0,10),score:scores[i],rank:order.indexOf(i)+1||null}
 }
 return {name,scores,order,evidence}
}
function maxsim(order,query){
 const vec=load('vectors',Int8Array),offset=load('offset',Int32Array),tokens=load('tokens',Uint16Array)
 const buf=Buffer.from(query.vec,'base64'),q=new Float32Array(buf.buffer,buf.byteOffset,4096)
 const scores={},align={}
 for(const i of order){
  let total=0,details=[]
  for(let j=0;j<32;j++){
   let best=-Infinity,win=0
   for(let r=offset[i];r<offset[i+1];r++){
    let dot=0
    for(let k=0;k<128;k++)dot+=q[j*128+k]*vec[r*128+k]
    if(dot>best){best=dot;win=r}
   }
   total+=best/255
   if(j>=2&&j<query.tokens.length-1)details.push([query.tokens[j],vocab[tokens[win]],best/255])
  }
  scores[i]=total;align[i]=details
 }
 return {scores,align}
}
function reply(data,statusCode=200){
 return {statusCode,headers:{'content-type':'application/json; charset=utf-8','cache-control':'no-store'},body:JSON.stringify(data)}
}
exports.handler=async e=>{
 const start=performance.now(),p=e.queryStringParameters||{},q=(p.q||'').trim(),method=p.method||'bm25'
 const settings=method==='tuned'?tuning:null,k=Number(p.k||10),depth=Math.max(k,settings?.depth||Number(p.depth||50))
 if(!q||q.length>512||!methods.includes(method)||!Number.isInteger(k)||k<1||k>50||!Number.isInteger(depth)||depth<10||depth>200)return reply({detail:'Check query and search options.'},400)
 const allowed=docs.map((_,i)=>i).filter(i=>docs[i].year>=Number(p.since||0)&&(!p.status||docs[i].status===p.status)&&(!['true','1'].includes(p.current)||!docs[i].replaced.length))
 const exact=q.match(/^(?:rfc[ -]*)?0*(\d+)$/i)
 if(exact)return reply({method:'lookup',ms:performance.now()-start,hits:allowed.filter(i=>docs[i].id==='RFC'+exact[1]).map(i=>({...docs[i],score:1,evidence:{},alignments:[]}))})
 const fusion=['rrf','hybrid','tuned'].includes(method),late=['colbert','hybrid','tuned'].includes(method)
 try{
  const [sp,col]=await Promise.all([fusion||method==='splade'?encode('splade',q):null,late?encode('colbert',q):null])
  const stages=[]
  if(method!=='splade'){const m=fusion||late?'bm25':method;stages.push(stage(m,queryTerms(m,q),allowed,depth))}
  if(sp)stages.push(stage('splade',sp.terms,allowed,depth))
  let {order,scores}=stages[0],align={},rerank,lateOrder
  const c=settings?.offset||60
  if(fusion){
   const fused=new Map()
   for(const s of stages)s.order.forEach((i,r)=>{
    const w=!settings?1:s.name==='splade'?settings.splade_weight:1-settings.splade_weight
    fused.set(i,(fused.get(i)||0)+w/(c+r+1))
   })
   scores=Object.fromEntries(fused);order=[...fused.keys()].sort((a,b)=>scores[b]-scores[a]).slice(0,depth)
  }
  if(late&&order.length){
   rerank=maxsim(order,col);align=rerank.align
   lateOrder=[...order].sort((a,b)=>rerank.scores[b]-rerank.scores[a])
   if(settings){
    const w=settings.late_weight
    lateOrder.forEach((i,r)=>scores[i]=(1-w)*scores[i]+w/(c+r+1))
    order.sort((a,b)=>scores[b]-scores[a])
   }else{scores=rerank.scores;order=lateOrder}
  }
  const hits=order.slice(0,k).map(i=>{
   const evidence=Object.fromEntries(stages.map(s=>[s.name,s.evidence(i)]))
   if(settings)evidence.maxsim={terms:[],rank:lateOrder.indexOf(i)+1,score:rerank.scores[i]}
   return {...docs[i],score:scores[i],alignments:align[i]||[],evidence}
  })
  return reply({hits,method,settings,ms:Math.round((performance.now()-start)*100)/100})
 }catch(err){console.error(err.message);return reply({detail:'Neural encoder unavailable. Please retry or select BM25.'},503)}
}
