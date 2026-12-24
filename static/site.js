
const $=id=>document.getElementById(id), names={maxsim:'ColBERTv2',tuned:'Tuned hybrid',count:'Count cosine',tfidf:'TF-IDF cosine',bm25:'BM25',colbert:'BM25 → ColBERTv2',splade:'SPLADE',rrf:'BM25 + SPLADE',hybrid:'Fusion → ColBERTv2',lookup:'Exact RFC lookup'}
function el(parent,tag,text,cls=''){let n=document.createElement(tag);n.textContent=text;n.className=cls;parent.append(n);return n}
function link(parent,text,href){let a=el(parent,'a',text);a.href=href;return a}
function queryLink(parent,text){let a=link(parent,text,'?q='+encodeURIComponent(text));a.onclick=e=>{e.preventDefault();$('q').value=text;$('current').checked=false;$('since').value='';$('status').value='';run()}}

function show(d,i,settings){
 let a=el($('results'),'article',''),head=el(a,'div','','sub')
 a.style.animationDelay=Math.min(i*45,230)+'ms'
 const save=el(a,'button','','save')
 save.innerHTML='<svg><use href="#bookmark"/></svg>'
 save.dataset.id=d.id
 save.onclick=()=>toggleSave(d)
 styleSave(save)
 el(head,'span',(i+1)+'  /  '+d.id,'tag');el(head,'span','   ·   '+d.year+'   ·   '+d.status)
 if(d.replaced.length){let w=el(a,'span','Obsoleted by ','warn');for(let id of d.replaced)queryLink(w,id+' ')}
 let url='https://www.rfc-editor.org/rfc/'+d.id.toLowerCase()+'.html'
 link(el(a,'h2',''),d.title+' ↗',url)
 if(d.section!='Abstract')el(a,'strong',d.section)
 let p=el(a,'p',''),words=new Set($('q').value.toLowerCase().match(/\w+/g)||[])
 for(let s of d.body.split(/(\w+)/))if(words.has(s.toLowerCase()))el(p,'mark',s);else p.append(s)
 for(let [key,label] of [['updated_by','Updated by'],['updates','Updates']])if(d[key].length){let r=el(a,'p',label+' ','sub');for(let id of d[key])queryLink(r,id+' ')}
 let box=el(a,'details','');el(box,'summary','Why this result?   ·   '+d.score.toFixed(4))
 if(!Object.keys(d.evidence).length)el(box,'p','Exact RFC number match.')
 for(let [m,e] of Object.entries(d.evidence)){
 el(box,'p',names[m]+'   ·   '+(e.rank?'rank '+e.rank:'outside pool')+'   ·   '+e.score.toFixed(4),'sub')
 for(let [term,v] of e.terms)el(box,'code',term+' +'+v.toFixed(4))
 }
 if(settings&&d.evidence.maxsim)el(box,'p','Weighted ranks · SPLADE '+settings.splade_weight+' · BM25 '+(1-settings.splade_weight)+' · final ColBERT rank weight '+settings.late_weight+' · offset '+settings.offset,'sub')
 else if(Object.keys(d.evidence).length>1)el(box,'p','Fusion adds 1 / (60 + rank) for each list containing this passage.','sub')
 if(d.alignments.length){el(box,'p','MaxSim · strongest document token per query token. Special and mask tokens contribute to the total but are hidden.','sub');for(let [q,t,v] of d.alignments)el(box,'code',q+' → '+t+' '+v.toFixed(3))}
}
let seq=0,blob
async function run(){
 if(!$('q').value.trim()){$('q').focus();return}
 hideComparison()
 $('notice').classList.add('busy')
 $('currentMethod').textContent=names[$('method').value]+' ⌄'
 document.body.classList.add('searching');$('workspace').hidden=false
 $('depth').disabled=$('method').value==='tuned'
 $('hint').textContent=$('depth').disabled?'Development-selected fusion weights and a fixed depth of 20 candidates.':'Select a method to compare rankings. Expand a result to inspect its score.'
 if($('depth').disabled)$('depth').value='20'
 let id=++seq, params=new URLSearchParams()
 for(let key of ['q','status','since','method','depth'])if($(key).value)params.set(key,$(key).value)
 if($('current').checked)params.set('current','true')
 history.replaceState(null,'','?'+params);
 activeParams=new URLSearchParams(params)
 if(!privateMode)write('recent',[params.get('q'),...read('recent').filter(t=>t!==params.get('q'))].slice(0,12))
 window.scrollTo({top:0,behavior:'instant'});$('notice').textContent='Searching…';$('results').replaceChildren()
 try{let res=await fetch('/api/search?'+params),data=await res.json();if(id!==seq)return
 if(!res.ok)throw Error(typeof data.detail=='string'?data.detail:'Check your query and filters.')
 lastHits=data.hits
 $('notice').classList.remove('busy')
 $('compare').disabled=!data.hits.length||data.method==='lookup'
 $('notice').textContent=names[data.method]+'   ·   '+data.hits.length+' shown   ·   '+data.ms+' ms'
 if(blob)URL.revokeObjectURL(blob)
 blob=URL.createObjectURL(new Blob([JSON.stringify({query:Object.fromEntries(params),...data},null,2)],{type:'application/json'}))
 link($('notice'),'Export JSON ↓',blob).download='protoseek.json'
 data.hits.forEach((hit,i)=>show(hit,i,data.settings));if(!data.hits.length)el($('results'),'p','No matches. Try fewer filters or a different phrase.')
 }catch(e){if(id===seq){$('notice').classList.remove('busy');$('notice').textContent=e.message}}
}
document.querySelector('form').onsubmit=e=>{e.preventDefault();run()}
const info=fetch('/api/info').then(r=>r.json()).then(data=>{
 $('corpus').textContent=data.documents.toLocaleString('en-US')+' RFCs'
 $('mode').textContent=data.mode==='full'?'Full text':'RFC catalog'
 available=data.methods

 for(let m of data.methods)$('method').add(new Option(names[m],m))
 for(let s of data.statuses)$('status').add(new Option(s,s))
 let p=new URLSearchParams(location.search)
 $('method').value=data.methods.includes(p.get('method'))?p.get('method'):(data.methods.includes('hybrid')?'hybrid':'bm25')
 $('q').value=p.get('q')||'';$('current').checked=p.get('current')=='true'
 for(let k of ['since','status','depth'])if(p.has(k))$(k).value=p.get(k)
 $('hint').textContent=data.methods.includes('hybrid')?'Fusion combines BM25 and SPLADE. ColBERTv2 reranks the candidate pool.':'Neural methods appear when their local models and indexes are ready.'
 defaultMethod=$('method').value
 reflect()
 if($('q').value)run()
})
const delay=matchMedia('(prefers-reduced-motion: reduce)').matches?0:720
function reveal(){$('loader').classList.add('finished');document.body.classList.add('ready')}
Promise.all([info,new Promise(r=>setTimeout(r,delay))]).then(reveal).catch(()=>{$('corpus').textContent='Index unavailable · reload to reconnect';reveal()})
setTimeout(reveal,4500)
fetch('/static/results.json').then(r=>r.json()).then(data=>{
 for(const [name,row] of Object.entries(data.methods).sort((a,b)=>b[1].ndcg10-a[1].ndcg10)){
 const line=el($('chart'),'div','','metric');el(line,'span',names[name]);el(line,'i','').style.width=row.ndcg10*100+'%';el(line,'span',row.ndcg10.toFixed(4))
 }
})

let privateMode=false,activeParams,lastHits=[],available=[],defaultMethod,compareId=0
function read(key,fallback=[]){try{return JSON.parse(localStorage.getItem('ps.'+key))??fallback}catch{return fallback}}
function write(key,val){try{localStorage.setItem('ps.'+key,JSON.stringify(val))}catch{privateMode=true}}
const drawer=$('drawer')
function go(q){drawer.close();$('q').value=q;$('status').value='';$('current').checked=false;$('since').value='';run()}
function styleSave(btn){
 const yes=read('saved').some(item=>item.id===btn.dataset.id)
 btn.classList.toggle('selected',yes)
 btn.title=(yes?'Remove ':'Save ')+btn.dataset.id
 btn.setAttribute('aria-label',btn.title)
 btn.setAttribute('aria-pressed',yes)
}
function refreshSaved(){
 $('count').textContent=read('saved').length||''
 document.querySelectorAll('.save').forEach(styleSave)
}
function toggleSave(d){
 let items=read('saved')
 write('saved',items.some(x=>x.id===d.id)?items.filter(x=>x.id!==d.id):[{id:d.id,title:d.title},...items])
 refreshSaved()
}
function list(panel){
 let saved=panel==='saved',target=$(panel),items=read(panel)
 target.replaceChildren()
 if(!items.length)el(target,'p',saved?'Bookmark an RFC from the search results to keep it here.':'Searches from this browser will appear here.')
 for(let item of items){
 const row=el(target,'div','','row'),t=saved?item.id:item
 el(row,'button',saved?t+' · '+item.title:t).onclick=()=>go(t)
 const remove=el(row,'button','×')
 remove.setAttribute('aria-label','Remove '+t)
 remove.onclick=()=>{if(saved)toggleSave(item);else write(panel,items.filter(x=>x!==item));list(panel)}
 }
 if(!saved&&items.length)el(target,'button','Clear history','pill').onclick=()=>{write(panel,[]);list(panel)}
}
function reflect(){
 let tuned=$('method').value==='tuned'
 $('depth').disabled=tuned
 if(tuned)$('depth').value='20'
 $('hint').textContent=tuned?'Tuned on 735 development queries. Uses a fixed pool of 20 candidates.':'Candidate depth controls how many matches enter the ranking stage.'
 $('filters').classList.toggle('on',!!($('since').value||$('status').value||$('current').checked||$('method').value!==defaultMethod||$('depth').value!=='50'))
}
let draft
const fields=['status','since','depth','method','current']
function openPanel(key){
 $('panelName').textContent={saved:'Saved RFCs',options:'Search settings',recent:'Recent searches',research:'Retrieval research'}[key]
 for(let id of ['saved','options','recent','research'])$(id).hidden=key!==id
 if(key==='options'){draft=fields.map(x=>x==='current'?$(x).checked:$(x).value);reflect()}
 if(['saved','recent'].includes(key))list(key)
 drawer.showModal()
}
drawer.addEventListener('close',()=>{
 if(draft){fields.forEach((id,i)=>{if(id==='current')$(id).checked=draft[i];else $(id).value=draft[i]});draft=null;reflect()}
})
$('close').onclick=()=>drawer.close()
drawer.onclick=e=>{if(e.target===drawer&&e.clientX<drawer.getBoundingClientRect().left)drawer.close()}
document.querySelectorAll('[data-open]').forEach(b=>b.onclick=()=>openPanel(b.dataset.open))
document.querySelectorAll('[data-search]').forEach(b=>{b.title=b.dataset.search;b.onclick=()=>go(b.dataset.search)})
$('method').onchange=reflect
$('reset').onclick=()=>{$('method').value=available.includes('hybrid')?'hybrid':'bm25';$('current').checked=false;$('status').value='';$('since').value='';$('depth').value='50';reflect()}
$('apply').onclick=()=>{
 if(!$('since').reportValidity())return
 draft=null;drawer.close();reflect()
 if($('q').value.trim())run();else $('q').focus()
}
$('home').onclick=$('back').onclick=()=>{
 ++seq;history.replaceState(null,'','/');document.body.classList.remove('searching');$('workspace').hidden=true;$('q').value='';hideComparison();window.scrollTo(0,0)
}
const topics=[['QUIC','TLS 1.3','DNS over HTTPS','IPv6'],['HTTP/3','BGP','TCP congestion','SMTP'],['WebSocket','DNSSEC','DHCP','OAuth 2.0'],['NTP','IPv6 routing','SIP','HTTP caching']]
let page=0
function suggestions(){
 $('examples').querySelectorAll('a').forEach(x=>x.remove())
 topics[page].forEach(t=>queryLink($('examples'),t))
 page=(page+1)%topics.length
}
$('shuffle').onclick=suggestions
suggestions();refreshSaved()
function theme(dark){document.documentElement.classList.toggle('dark',dark);$('theme').textContent=dark?'☼':'◐';write('dark',dark)}
theme(read('dark',false))
$('theme').onclick=()=>theme(!document.documentElement.classList.contains('dark'))
$('visual').onclick=()=>{
 $('sky').hidden=!$('sky').hidden;$('field').hidden=!$('sky').hidden
 $('visual').textContent=$('sky').hidden?'Signal view ⇄':'Orbit view ⇄'
}
$('scene').onpointermove=e=>{
 if(document.body.classList.contains('paused'))return
 let r=$('scene').getBoundingClientRect()
 $('sky').style.setProperty('--x',((e.clientX-r.left)/r.width-.5)*17+'deg')
 $('sky').style.setProperty('--y',(.5-(e.clientY-r.top)/r.height)*13+'deg')
}
document.addEventListener('keydown',e=>{
 if(drawer.open||e.target.matches('input,select,textarea'))return
 if(e.key==='/'||((e.metaKey||e.ctrlKey)&&e.key==='k')){e.preventDefault();$('q').focus();$('q').select()}
})
function hideComparison(){
 compareId++;$('comparison').hidden=true;$('compare').textContent='Compare rankings';$('compare').disabled=true
}
$('compare').onclick=()=>{
 if(!$('comparison').hidden){hideComparison();$('compare').disabled=false;return}
 let root=$('comparison'),main=activeParams.get('method')
 $('compare').textContent='Close comparison'
 root.hidden=false;root.replaceChildren()
 el(root,'strong',names[main]+' compared with')
 let select=el(root,'select','');select.setAttribute('aria-label','Comparison method')
 available.filter(m=>m!==main).forEach(m=>select.add(new Option(names[m],m)))
 select.value=main==='bm25'?'tfidf':'bm25'
 const out=el(root,'div','')
 select.onchange=async()=>{
 let id=++compareId,params=new URLSearchParams(activeParams)
 params.set('method',select.value);out.textContent='Comparing…'
 try{
 let res=await fetch('/api/search?'+params),data=await res.json()
 if(id!==compareId)return
 if(!res.ok)throw Error('Comparison failed')
 out.replaceChildren()
 const all=new Map([...lastHits,...data.hits].map(h=>[h.id,h]))
 el(out,'p',(lastHits.length+data.hits.length-all.size)+' RFCs in both lists. A dash means the document did not appear in that list.','sub')
 let head=el(out,'div','','score');el(head,'span','Document').style.flex=1;el(head,'b','Base');el(head,'b','Other')
 for(let [id,d] of all){
 const row=el(out,'div','','score')
 link(row,id+' · '+d.title,'https://www.rfc-editor.org/rfc/'+id.toLowerCase()+'.html')
 for(let hits of [lastHits,data.hits])el(row,'b',String(hits.findIndex(h=>h.id===id)+1||'—'))
 }
 }catch(e){if(id===compareId)out.textContent=e.message}
 }
 select.onchange()
}
