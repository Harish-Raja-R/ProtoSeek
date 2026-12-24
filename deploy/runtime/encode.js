const ort=require('onnxruntime-node'),fs=require('node:fs'),path=require('node:path')
const vocab=fs.readFileSync(path.join(__dirname,'vocab.txt'),'utf8').trimEnd().split(/\r?\n/)
const ids=new Map(vocab.map((v,i)=>[v,i]))
const kind=path.basename(__filename,'.js')
let ready
function pieces(q){
 const parts=q.normalize('NFD').toLowerCase().replace(/\p{Mn}/gu,'').match(/[\p{L}\p{N}]+|[^\s\p{C}]/gu)||[]
 return parts.flatMap(word=>{
   if(word.length>100)return [100]
   let result=[]
   for(let start=0;start<word.length;){
     let end=word.length,id
     while(end>start){
       id=ids.get((start?'##':'')+word.slice(start,end))
       if(id!==undefined)break
       end--
     }
     if(end===start)return [100]
     result.push(id);start=end
   }
   return result
 })
}
exports.handler=async event=>{
 const q=event.queryStringParameters?.q
 if(!q||q.length>512)return {statusCode:400,body:'Invalid query'}
 const col=kind==='colbert',n=col?32:64
 const tokens=[101,...(col?[1]:[]),...pieces(q).slice(0,col?29:62),102]
 const tensor=list=>new ort.Tensor('int64',BigInt64Array.from(list,BigInt),[1,n])
 const input=tensor([...tokens,...Array(n-tokens.length).fill(col?103:0)])
 const mask=tensor(Array.from({length:n},(_,i)=>+(i<tokens.length)))
 ready??=ort.InferenceSession.create(path.join(__dirname,'query.onnx'),{intraOpNumThreads:1,interOpNumThreads:1,graphOptimizationLevel:'basic'})
 const out=(await (await ready).run({ids:input,mask})).output.data
 const body=col?{tokens:tokens.map(i=>vocab[i]),vec:Buffer.from(out.buffer,out.byteOffset,out.byteLength).toString('base64')}:{terms:[]}
 if(!col)out.forEach((v,i)=>{if(v>0)body.terms.push([i,v])})
 return {statusCode:200,headers:{'Content-Type':'application/json','Cache-Control':'no-store'},body:JSON.stringify(body)}
}
