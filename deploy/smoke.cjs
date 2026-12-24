// Run from project root with node --preserve-symlinks deploy/smoke.cjs [production URL].
const assert = require('node:assert/strict')
const url = process.argv[2]
process.env.LOCAL_RUN = '1'
async function request(params){
 if(url){
   const res=await fetch(url+'/api/search?'+new URLSearchParams(params),{signal:AbortSignal.timeout(40000)})
   if(!res.ok)throw Error(res.status+' '+(await res.text()).slice(0,200))
   return res.json()
 }
 const res=await require('../data/web/test/search.js').handler({queryStringParameters:params})
 assert.equal(res.statusCode,200)
 return JSON.parse(res.body)
}
async function main(){
 const info=url?await (await fetch(url+'/api/info')).json():require('../data/web/dist/info.json')
 assert.equal(info.documents,9886)
 assert.equal(info.methods.length,8)
 const exact=await request({q:'RFC 793'})
 assert.deepEqual(exact.hits[0].replaced,['RFC9293'])
 assert.equal((await request({q:'RFC793',current:'true'})).hits.length,0)
 for(const method of info.methods){
   const result=await request({q:'QUIC streams',method})
   assert.equal(result.method,method)
   assert.equal(result.hits.length,10)
   assert.ok(result.hits.every(d=>Number.isFinite(d.score)))
   assert.ok(Object.keys(result.hits[0].evidence).length)
   if(['hybrid','colbert','tuned'].includes(method))assert.ok(result.hits[0].alignments.length)
   console.log(method,result.hits[0].id,result.ms+'ms')
 }
 const filtered=await request({q:'transport',current:'true',since:'2021',method:'tfidf',k:'5'})
 assert.equal(filtered.hits.length,5)
 assert.ok(filtered.hits.every(h=>h.year>=2021&&!h.replaced.length))
 console.log('Exact lookup, filters and eight search modes passed.')
}
main().catch(e=>{console.error(e.message);process.exitCode=1})
