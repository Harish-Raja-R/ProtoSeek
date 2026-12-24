// Orthogonal moving frames around a parametric trefoil, projected through a perspective camera.
(()=>{
const canvas=document.getElementById('field'),ctx=canvas.getContext('2d'),button=document.getElementById('motion')
const tau=2*Math.PI,{sin,cos}=Math
let w,h,scale,clock=0,prev=0,paused=matchMedia('(prefers-reduced-motion: reduce)').matches,inView=true
let mx=0,my=0,dx=0,dy=0
const stars=Array.from({length:390},()=>[Math.random(),Math.random(),Math.random()])
const N=300
const frames=Array.from({length:N+1},(_,i)=>{
 const t=i*tau/N, x=sin(t)+2*sin(2*t),y=cos(t)-2*cos(2*t),z=-1.22*sin(3*t)
 let a=cos(t)+4*cos(2*t),b=-sin(t)+4*sin(2*t),c=-3.66*cos(3*t)
 let l=Math.hypot(a,b,c),d=Math.hypot(a,b)
 return [x,y,z,b/d,-a/d,0,c*a/(l*d),c*b/(l*d),-d/l]
})
function paint(){
 ctx.clearRect(0,0,w,h)
 const small=w<761,cx=w*.5,cy=h*.5
 const s=Math.min(h*.125,w*.104)
 const ax=.40+.18*sin(clock*.35)+dy*.3,ay=.32+.23*cos(clock*.25)+dx*.4,az=.12+clock*.058
 const u=cos(ax),v=sin(ax),r=cos(ay),p=sin(ay),a=cos(az),b=sin(az)
 function project(x,y,z){
  let y1=y*u-z*v,z1=y*v+z*u,x1=x*r+z1*p,z2=z1*r-x*p,k=12/(12-z2)
  return [cx+s*k*(x1*a-y1*b),cy+s*k*(x1*b+y1*a),z2]
 }
 ctx.globalCompositeOperation='source-over'
 for(let [x,y,l] of stars){
  if(!small&&x<.45)continue
  ctx.fillStyle='rgba(155,196,255,'+(.28+.24*sin(clock+l*40))+')'
  ctx.fillRect(x*w,y*h,1.6*l,1.6*l)
 }
 const glow=ctx.createRadialGradient(cx,cy,0,cx,cy,4.7*s)
 glow.addColorStop(0,'#153b8b59');glow.addColorStop(.59,'#34249030');glow.addColorStop(1,'#112b6900')
 ctx.fillStyle=glow;ctx.fillRect(0,0,w,h)
 ctx.globalCompositeOperation=document.documentElement.classList.contains('dark')?'lighter':'multiply'
 const count=small?55:88
 for(let j=0;j<count;j++){
  let f=j/count,phase=f*tau
  let grad=ctx.createLinearGradient(cx-s*2.5,cy-s*2,cx+s*2.2,cy+s*2.6)
  grad.addColorStop(0,'#67fada');grad.addColorStop(.28,'#36d6ff');grad.addColorStop(.58,'#4277ff');grad.addColorStop(.82,'#8059ff');grad.addColorStop(1,'#ea95ff')
  ctx.strokeStyle=grad;ctx.lineWidth=j%9===0?1.35:.77
  ctx.globalAlpha=.22+.17*(1+cos(phase*3+clock*.38))
  ctx.beginPath()
  for(let i=0;i<=N;i++){
   let g=frames[i],t=i*tau/N,rot=phase+2*t+.32*sin(3*t+clock*.6)+clock*.075
   let radius=.54+.11*cos(t*3+clock*.47)+.12*sin(phase*3+t*3)
   let A=cos(rot)*radius,B=sin(rot)*radius
   let [x,y]=project(g[0]+A*g[3]+B*g[6],g[1]+A*g[4]+B*g[7],g[2]+B*g[8])
   if(i===0)ctx.moveTo(x,y);else ctx.lineTo(x,y)
   if(j%8===0&&(i+Math.floor(clock*20)+j*9)%65===0){
    ctx.fillStyle='#9ceeff';ctx.fillRect(x-1,y-1,2,2)
   }
  }
  ctx.stroke()
 }
 ctx.globalAlpha=1
 for(let i=0;i<9;i++){
  const g=frames[Math.floor((clock*13+i*33)%N)]
  let [x,y,z]=project(...g.slice(0,3))
  ctx.shadowBlur=12;ctx.shadowColor='#61edff';ctx.fillStyle='#acfaff';ctx.beginPath();ctx.arc(x,y,1.9+z*.4,0,tau);ctx.fill()
 }
 ctx.shadowBlur=0
}
function resize(){
 w=canvas.clientWidth;h=canvas.clientHeight;if(!w||!h)return
 scale=Math.min(1.6,devicePixelRatio);canvas.width=w*scale;canvas.height=h*scale;ctx.setTransform(scale,0,0,scale,0,0);paint()
}
function frame(now){
 if(!canvas.hidden&&!paused&&inView&&now-prev>=33){
 clock+=Math.min(.06,(now-prev)/1000);prev=now;dx+=(mx-dx)*.08;dy+=(my-dy)*.08;paint()
 }
 requestAnimationFrame(frame)
}
function sync(){button.textContent=paused?'▷':'Ⅱ';button.setAttribute('aria-label',paused?'Play animation':'Pause animation');document.body.classList.toggle('paused',paused);const r=document.querySelector('.routes');if(paused)r.pauseAnimations();else r.unpauseAnimations()}
button.onclick=()=>{paused=!paused;sync()}
window.addEventListener('pointermove',e=>{mx=e.clientX/innerWidth-.5;my=e.clientY/innerHeight-.5},{passive:true})
new IntersectionObserver(([e])=>{inView=e.isIntersecting}).observe(canvas)
new ResizeObserver(resize).observe(canvas)
sync();resize();requestAnimationFrame(frame)
})()
