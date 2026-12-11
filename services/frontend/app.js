/* BasisPulse AI frontend — PHOSPHOR-styled SAP operations dashboard */

import * as THREE from 'three';
import { GLTFLoader } from 'three/addons/loaders/GLTFLoader.js';
import { MeshoptDecoder } from 'three/addons/decoders/MeshoptDecoder.js';
import { RoomEnvironment } from 'three/addons/environments/RoomEnvironment.js';

gsap.registerPlugin(ScrollTrigger, ScrambleTextPlugin);

/* ---------- config ---------- */
const API = '/api/v1';
let token = null;
let userRole = null;
let userName = null;

/* ---------- tokens ---------- */
const setVH=()=>document.documentElement.style.setProperty('--vh',`${window.innerHeight*0.01}px`);
setVH(); window.addEventListener('resize',setVH);

const $=s=>document.querySelector(s);
const $$=s=>Array.from(document.querySelectorAll(s));
const isTouch=()=>window.matchMedia('(pointer:coarse)').matches||window.innerWidth<991;
const reduced=window.matchMedia('(prefers-reduced-motion: reduce)').matches;

/* ---------- auth helpers ---------- */
function setAuth(t,r,u){token=t;userRole=r;userName=u;localStorage.setItem('bp_token',t);localStorage.setItem('bp_role',r);localStorage.setItem('bp_user',u);updateNavUser();}
function clearAuth(){token=null;userRole=null;userName=null;localStorage.clear();updateNavUser();route('#/login');}
function authHeaders(){return token?{Authorization:`Bearer ${token}`}:{};}
function updateNavUser(){
  const el=$('#nav-user');
  if(token){el.innerHTML=`${userName.toUpperCase()} (${userRole.toUpperCase()}) →`;el.dataset.cursorBubbleText=`SIGN OUT (${userRole})`;}else{el.innerHTML='SIGN IN →';el.dataset.cursorBubbleText='SIGN IN';}
  $$('.c',el).forEach(c=>{c.textContent=c.dataset.o;c.style.opacity=1;});
}

/* ---------- API ---------- */
async function api(path,opts={}){
  const res=await fetch(`${API}${path}`,{...opts,headers:{'Content-Type':'application/json',...authHeaders(),...(opts.headers||{})}});
  if(res.status===401){clearAuth();return null;}
  try{return await res.json();}catch(e){return res.text();}
}

/* ---------- text split + scramble ---------- */
function splitText(el){
  const html=el.innerHTML;el.innerHTML='';const frag=document.createDocumentFragment();
  const tokens=html.split(/(<br\s*\/?>|<svg[^>]*>.*?<\/svg>|<[^>]+>)/gi);
  tokens.forEach(t=>{
    if(!t)return;
    if(/^<br\s*\/?>$/i.test(t)){frag.appendChild(document.createElement('br'));return;}
    if(/^<svg/i.test(t)&&/<\/svg>$/i.test(t)){const dv=document.createElement('div');dv.innerHTML=t;frag.appendChild(dv.firstChild);return;}
    if(/^<[^>]+>$/.test(t)){const dv=document.createElement('div');dv.innerHTML=t;frag.appendChild(dv.firstChild);return;}
    const ws=t.split('').map(ch=>{const sp=document.createElement('span');sp.className='c';sp.textContent=ch;sp.dataset.o=ch;return sp;});
    const w=document.createElement('span');w.className='w';w.style.whiteSpace='nowrap';w.style.display='inline-block';ws.forEach(c=>w.appendChild(c));frag.appendChild(w);
  });
  el.appendChild(frag);return el;
}
function decode(el,stagger,duration=0.3,speed=0,revealDelay=0.2,chars='01'){
  const cs=$$('.c',el);gsap.set(cs,{opacity:1,stagger:stagger});
  gsap.to(cs,{duration,stagger,scrambleText:{text:'{original}',speed,chars,tweenLength:false,revealDelay}});
}
function decodeNow(el){$$('.c',el).forEach(c=>{c.textContent=c.dataset.o;c.style.opacity=1;});}
$$('[data-decode]').forEach(el=>{splitText(el);el.dataset.split='1';});
$$('[data-hover-scramble]').forEach(el=>{splitText(el);el.dataset.split='1';});
$$('[data-hover-scramble]').forEach(el=>{
  el.addEventListener('mouseenter',()=>{
    const cs=$$('.c',el);cs.forEach((c,i)=>setTimeout(()=>{
      gsap.to(c,{duration:0.3,scrambleText:{text:c.dataset.o,speed:0,chars:'01',tweenLength:false,revealDelay:0.2}});
    },20*i));
  });
});

/* ---------- cursor bubble ---------- */
const cursor=$('#cursor');let mx=0,my=0,cx=0,cy=0;
window.addEventListener('mousemove',e=>{mx=e.clientX;my=e.clientY;});
function lerpCursor(){cx+=(mx-cx)*0.15;cy+=(my-cy)*0.15;cursor.style.left=cx+18+'px';cursor.style.top=cy+18+'px';requestAnimationFrame(lerpCursor);}
lerpCursor();
function showBubble(text){if(document.body.classList.contains('no-bubble'))return;cursor.classList.add('show');cursor.querySelector(':scope > span:not(.dot)')?.remove();const t=document.createElement('span');t.textContent=text;cursor.insertBefore(t,dot);gsap.to($$('.c',cursor),{duration:0.8,delay:0.4,speed:0.8,scrambleText:{text:'{original}',chars:'01'}});}
function hideBubble(){cursor.classList.remove('show');}
$$('[data-cursor-bubble-text]').forEach(el=>{el.addEventListener('mouseenter',()=>showBubble(el.dataset.cursorBubbleText));el.addEventListener('mouseleave',hideBubble);});

/* ---------- nav ---------- */
const menu=$('#menu');let menuOpen=false;
function toggleMenu(){menuOpen=!menuOpen;let dd=$('.dropdown');if(!dd){dd=document.createElement('div');dd.className='dropdown';dd.innerHTML='<a href="#/overview">/ OVERVIEW <span>00</span></a><a href="#/incidents">/ INCIDENTS <span>01</span></a><a href="#/runbooks">/ RUNBOOKS <span>02</span></a>'+(token&&userRole!=='VIEWER'?'<a href="#/demo">/ DEMO LAB <span>03</span></a>':'')+(token&&userRole==='ADMIN'?'<a href="#/audit">/ AUDIT TRAIL <span>04</span></a>':'')+'<a href="#/login" id="nav-signout">/ SIGN OUT <span>05</span></a>';menu.appendChild(dd);}else{dd.innerHTML='<a href="#/overview">/ OVERVIEW <span>00</span></a><a href="#/incidents">/ INCIDENTS <span>01</span></a><a href="#/runbooks">/ RUNBOOKS <span>02</span></a>'+(token&&userRole!=='VIEWER'?'<a href="#/demo">/ DEMO LAB <span>03</span></a>':'')+(token&&userRole==='ADMIN'?'<a href="#/audit">/ AUDIT TRAIL <span>04</span></a>':'')+'<a href="#/login" id="nav-signout">/ SIGN OUT <span>05</span></a>';}
  if(menuOpen){dd.style.display='flex';const cs=$$('.dropdown a .c',dd);gsap.set(cs,{opacity:0});gsap.to(cs,{duration:0.3,delay:0.4,stagger:0.02,scrambleText:{text:'{original}',chars:'01',revealDelay:0.15}});}else dd.style.display='none';
  $$('.dropdown a').forEach(a=>a.addEventListener('click',()=>{menuOpen=false;dd.style.display='none';}));}
menu.addEventListener('click',toggleMenu);
document.addEventListener('keydown',e=>{if(e.key==='Escape'&&menuOpen){menuOpen=false;$('.dropdown').style.display='none';}});

/* ---------- lenis + scrolltrigger ---------- */
let lenis;
function initLenis(stopped){lenis=new Lenis({duration:1,lerp:0.1,gestureOrientation:'vertical',smoothTouch:false,smoothWheel:true});if(stopped)lenis.stop();gsap.ticker.add(t=>lenis.raf(t*1000));gsap.ticker.lagSmoothing(0);lenis.on('scroll',()=>ScrollTrigger.update());ScrollTrigger.refresh();}
initLenis(true);

/* ---------- loader ---------- */
const loader=$('#loader'),lword=$('#lword'),segs=$$('.lseg');
const tl=gsap.timeline();
tl.to('#loader .lblock',{opacity:1,duration:0.5});
tl.fromTo(lword,{innerText:0},{innerText:100,duration:2.2,delay:0.3,snap:{innerText:1}});
segs.forEach((s,i)=>gsap.set(s,{opacity:1,delay:0.6+i*0.075}));
tl.to(lword,{duration:0.8,delay:1.6,scrambleText:{text:'Booting SAP ops ...',speed:0.8,chars:'01',tweenLength:false}});
tl.to('#loader .lblock',{scale:0.5,duration:1.4,ease:'power4.in',delay:2.6});
tl.to(loader,{opacity:0,autoAlpha:0,duration:0.8,ease:'power2.inOut',delay:3.0,onComplete:()=>{
  loader.style.display='none';lenis.scrollTo(0,{duration:0});lenis.start();enterPage();
}});

/* ---------- enter page ---------- */
function enterPage(){
  const staggers={headline:0.075,logo:0.04,menu:0.04,buttons:0.03,small:0.0125};
  const dec=[$('.nav-brand'),$('.nav-tag'),$('#menu .nav-word'),$('#nav-user'),$('#corner'),$('h1 .line')];
  dec.forEach((el,i)=>{const s=i<2?staggers.logo:i===2?staggers.menu:i===3?staggers.buttons:i===4?staggers.small:staggers.headline;gsap.delayedCall(3.5,()=>decode(el,s));});
  const boot=$('#boot');const lines=['> basispulse ai online...','> loading sap ops knowledge...','> ready.'];let li=0,ci=0,gen=0;
  function type(){gen++;boot.textContent='';ci=0;function tick(){if(gen!==gen)return;if(ci<lines[li].length){boot.textContent+=lines[li][ci];ci++;setTimeout(tick,34);}else{li++;if(li<lines.length){setTimeout(tick,260);}else{boot.textContent+=' <span style="color:#ff7a2a">_</span>';setTimeout(blink,1000);}}}tick();}
  function blink(){const cur=boot.querySelector('span');if(cur){cur.style.opacity=cur.style.opacity==='0'?'1':'0';setTimeout(blink,500);}}
  setTimeout(type,3500);
  const click=$('#click');let entered=false;
  function enter(){if(entered)return;entered=true;diveIn();}
  click.addEventListener('click',enter);window.addEventListener('keydown',e=>{if(e.key==='Enter'||e.key===' ')enter();});
  setTimeout(()=>{if(!entered)enter();},4300);
  let wl=false;window.addEventListener('wheel',e=>{if(entered||wl)return;if(e.deltaY<0)return;wl=true;enter();setTimeout(()=>wl=false,1500);},{passive:true});
}

/* ---------- dive / return ---------- */
const hero=$('#hero'),dive=$('#dive'),shade=$('#shade'),diveVid=$('#dive-video'),retVid=$('#return-video'),loopVid=$('#hero video');
let diving=false,returned=false;
function diveIn(){
  if(diving)return;diving=true;$('#click').remove();hideBubble();document.body.classList.add('no-bubble');
  const about=$('#about');if(about){$$('.c',about).forEach(c=>c.style.opacity=0);}
  dive.style.opacity='1';dive.style.pointerEvents='auto';shade.style.opacity='1';
  diveVid.currentTime=0;diveVid.play().catch(()=>{});retVid.style.display='none';
  gsap.to(dive,{opacity:1,duration:0.45,ease:'sine.inOut'});
  gsap.to(shade,{opacity:0,duration:1.8,delay:0.35,ease:'sine.inOut'});
  gsap.to(boot,{opacity:0,duration:0.35});
  gsap.to('#hl1',{xPercent:-100,duration:1.5,ease:'power4.in'});
  gsap.to('#hl2',{xPercent:100,duration:1.5,ease:'power4.in'});
  gsap.to([$('#corner'),$('#hair'),$('#skip')],{autoAlpha:0,duration:1.5,ease:'power4.in'});
  gsap.to(cursor,{scale:0.8,opacity:0.4,duration:0.5,ease:'power4.inOut'});
  setTimeout(()=>{loopVid.style.display='none';loopVid.pause();},(diveVid.duration-0.4)*1000);
  setTimeout(()=>{
    const about=$('#about');if(about){decode(about,0.015,0.15,0,0.15);}
    gsap.to(hero,{opacity:0,duration:2,ease:'linear',delay:0.5,onComplete:()=>{hero.remove();lenis.start();}});
  },(diveVid.duration-1.0)*1000);
  diveVid.addEventListener('timeupdate',()=>{if(diveVid.currentTime>3.2&&!window.__bpf){window.__bpf=true;const about=$('#about');if(about){decodeNow(about);}gsap.to(hero,{opacity:0,duration:0.8,ease:'power2.inOut',onComplete:()=>{hero.remove();lenis.start();}});}});
}
function returnHero(){
  if(!diving||returned)return;returned=true;
  lenis.stop();lenis.scrollTo(0,{duration:0});
  const nh=document.createElement('div');nh.className='home-header';nh.id='hero';
  nh.innerHTML=`<div class="loop-wrap"><video muted loop playsinline autoplay preload="auto" poster="https://images.higgs.ai/?default=1&output=webp&url=https%3A%2F%2Fd8j0ntlcm91z4.cloudfront.net%2Fuser_38xzZboKViGWJOttwIXH07lWA1P%2Fhf_20261204_052643_7d69d62b-d00e-4d3d-b505-11c8a6880ff8.png&w=1920&q=85" src="https://d8j0ntlcm91z4.cloudfront.net/user_38xzZboKViGWJOttwIXH07lWA1P/hf_20261204_052837_d9e45929-36e7-4080-b7ae-1d6e0b3612fc.mp4"></video><div class="grain"></div></div><div class="click-layer" id="click" data-cursor-bubble-text="CLICK TO ENTER"></div><h1><span class="line" id="hl1">MONITOR</span><span class="line" id="hl2">RECOVER</span></h1><div class="corner" id="corner">AI-POWERED SAP OPERATIONS<br>SHORT DUMPS · BACKGROUND JOBS ·<br>RFC QUEUES · HANA MEMORY · RCA<br>ENTIRELY ON A LAPTOP.</div><div class="skip" id="skip">SKIP INTRO <svg width="16" height="16" viewBox="0 0 16 16" fill="none" stroke="currentColor" stroke-width="1.5" stroke-linecap="square"><path d="M2 8h11M9 4l4 4-4 4"/></svg></div><div class="hair" id="hair"></div><div class="dive-wrap" id="dive"><div class="shade" id="shade"></div><video muted playsinline preload="auto" src="https://d8j0ntlcm91z4.cloudfront.net/user_38xzZboKViGWJOttwIXH07lWA1P/hf_20261204_052900_326755b7-0208-470f-a280-cf6feb400b92.mp4" id="dive-video"></video><video muted playsinline preload="auto" src="https://d2ol7oe51mr4n9.cloudfront.net/user_38xzZboKViGWJOttwIXH07lWA1P/84e0f229-61cf-4457-a722-5f6e53f55f9d.mp4" id="return-video"></video></div>`;
  document.body.prepend(nh);
  const lv=nh.querySelector('#hero video');lv.currentTime=0;lv.pause();
  gsap.set(nh,{opacity:0});gsap.to(nh,{opacity:1,duration:0.5,ease:'sine.inOut'});
  gsap.set('#hl1',{xPercent:-100});gsap.set('#hl2',{xPercent:100});
  gsap.to([$('#corner'),$('#hair'),$('#skip')],{autoAlpha:0,duration:0});gsap.set(boot,{opacity:0});
  const dw=nh.querySelector('#dive'),rv=nh.querySelector('#return-video'),sv=nh.querySelector('#shade');
  dw.style.opacity='1';rv.style.display='block';sv.style.opacity='0';
  const dur=rv.duration||6.16;const rd=(dur-1.0)/1.4;
  rv.currentTime=1.0;rv.playbackRate=1.4;rv.play().catch(()=>{});
  gsap.to(sv,{opacity:1,duration:1.6,delay:rd-1.7,ease:'sine.inOut'});
  gsap.delayedCall(rd-0.55,()=>{
    lv.play().catch(()=>{});
    gsap.to('#hl1',{xPercent:0,duration:1.5,ease:'power4.out'});
    gsap.to('#hl2',{xPercent:0,duration:1.5,ease:'power4.out'});
    gsap.to([$('#corner'),$('#skip'),$('#hair')],{autoAlpha:1,duration:0.8});
    decode($('#corner'),0.0125);
    boot.textContent='';const lines=['> basispulse ai online...','> loading sap ops knowledge...','> ready.'];let li=0,ci=0;function tick(){if(li>=lines.length){boot.innerHTML+=' <span style="color:#ff7a2a">_</span>';return;}if(ci<lines[li].length){boot.textContent+=lines[li][ci];ci++;setTimeout(tick,34);}else{li++;ci=0;setTimeout(tick,260);}}tick();
    gsap.to(boot,{opacity:1,duration:0.5});
    const cl=document.createElement('div');cl.className='click-layer';cl.id='click';cl.dataset.cursorBubbleText='CLICK TO ENTER';nh.appendChild(cl);cl.addEventListener('click',()=>diveIn());
  });
  gsap.to(dw,{opacity:0,duration:0.45,delay:rd-0.45,ease:'sine.inOut'});
  diving=false;returned=false;
}
window.addEventListener('wheel',e=>{if(!diving||returned)return;if(lenis.scroll.y<5&&e.deltaY<0)returnHero();});
window.addEventListener('keydown',e=>{if(!diving||returned)return;if(e.key==='ArrowUp'||e.key==='PageUp'||e.key==='Home'){if(lenis.scroll.y<5)returnHero();}});
$('.nav-brand').addEventListener('click',e=>{e.preventDefault();lenis.scrollTo(0,{duration:1,onComplete:()=>{if(diving)returnHero();}});});
$('#skip').addEventListener('click',e=>{e.preventDefault();if(hero)hero.remove();gsap.to([$('#corner'),$('#hair'),$('#skip')],{autoAlpha:0,duration:1,ease:'power4.inOut'});const about=$('#about');if(about){$$('.c',about).forEach(c=>c.style.opacity=1);decodeNow(about);}gsap.to(about,{opacity:1,duration:1,ease:'power4.inOut'});setTimeout(()=>{if(hero)hero.remove();lenis.start();},1000);});

/* ---------- 3D computer ---------- */
function init3D(){
  const canvas=document.createElement('canvas');canvas.id='scene3d';const cont=document.createElement('div');cont.className='card';cont.style.width='100%';cont.appendChild(canvas);
  const target=$('#page-overview .card');if(target)target.parentNode.insertBefore(cont,target.nextSibling);
  const renderer=new THREE.WebGLRenderer({canvas,antialias:true,alpha:true});
  renderer.setPixelRatio(Math.min(window.devicePixelRatio,2));renderer.outputColorSpace=THREE.SRGBColorSpace;renderer.toneMapping=THREE.ACESFilmicToneMapping;renderer.toneMappingExposure=1.05;
  const pmrem=new THREE.PMREMGenerator(renderer);const env=pmrem.fromScene(new RoomEnvironment(),0.55).texture;
  const scene=new THREE.Scene();scene.environment=env;
  const key=new THREE.DirectionalLight(0xffe1c4,2.4);key.position.set(-1.6,2.4,2.2);
  const rim=new THREE.DirectionalLight(0xff8a3d,2.2);rim.position.set(2.2,1.2,-1.8);
  const fill=new THREE.DirectionalLight(0xff9d5c,0.6);fill.position.set(1.5,-0.4,2);
  const amb=new THREE.AmbientLight(0x6b3a20,0.6);scene.add(key,rim,fill,amb);
  const cam=new THREE.PerspectiveCamera(26,canvas.clientWidth/canvas.clientHeight,0.1,100);cam.position.set(0,1.04,3.05);cam.lookAt(0,-0.03,0);
  const pc=new THREE.Group();pc.rotationOrder='YXZ';const raw=new THREE.Group();raw.position.set(0.004,-0.2985,-0.045);pc.add(raw);scene.add(pc);
  let screenTex,screenMat,screenPlane,screenLight,screenCanvas,screenCtx;
  let floppy,floppyCur={x:0.205,y:0.054,z:0.43},floppyIns=0;
  let coin,coinCurY=0,coinProg=0;
  let cur={x:-0.78,z:0.16,s:0.94,y:0};let t=0;
  const l3=new GLTFLoader();l3.setMeshoptDecoder(MeshoptDecoder);
  l3.load('https://cdn.jsdelivr.net/gh/MahumSamar/crt-dive-studio-model@v1/pc.glb',gltf=>{
    raw.add(gltf.scene);buildScreen(raw);buildFloppy(raw);buildSlot(raw);buildCoin(raw);
  },undefined,err=>{console.warn('GLB fallback',err);buildFallback(raw);});
  function buildScreen(p){screenCanvas=document.createElement('canvas');screenCanvas.width=640;screenCanvas.height=400;screenCtx=screenCanvas.getContext('2d');screenTex=new THREE.CanvasTexture(screenCanvas);screenTex.colorSpace=THREE.SRGBColorSpace;screenTex.anisotropy=4;screenMat=new THREE.MeshBasicMaterial({map:screenTex,transparent:true,toneMapped:false});screenPlane=new THREE.Mesh(new THREE.PlaneGeometry(0.43,0.252,24,16),screenMat);screenPlane.rotation.x=-0.199;const v0=-0.01;const pos=screenPlane.geometry.attributes.position;for(let i=0;i<pos.count;i++){const x=pos.getX(i),y=pos.getY(i);const u=(x+0.215)/0.43,v=(y+0.126)/0.252+v0;pos.setZ(i,0.0958-0.66*u*u-0.87*(v+0.028)*(v+0.028)+0.0035);}pos.needsUpdate=true;screenLight=new THREE.PointLight(0xff6a1a,0.45,1.4,1.6);screenLight.position.set(0,0,0.35);p.add(screenPlane);p.add(screenLight);let mode='load',glitch=1;function draw(){const c=screenCtx,w=640,h=400;c.save();c.clearRect(0,0,w,h);c.beginPath();c.roundRect(6,6,w-12,h-12,46);c.clip();const g=c.createRadialGradient(w/2,h*0.45,0,w/2,h*0.45,w*0.9);g.addColorStop(0,'#4a1a06');g.addColorStop(1,'#120400');c.fillStyle=g;c.fillRect(0,0,w,h);c.fillStyle='#ffb36b';c.shadowColor='#ff5a10';c.shadowBlur=14;const now=performance.now()/1000;if(mode==='load'){c.font='700 42px Sometype Mono,monospace';c.fillText('> LOAD WORLD',104,140);c.fillText('> READY',104,200);c.fillStyle='rgba(255,138,61,0.9)';c.fillRect(106,220,24,8);c.fillStyle='rgba(255,138,61,0.7)';c.font='500 20px Sometype Mono,monospace';c.globalAlpha=0.7;c.fillText('DSK SAP_01  64K OK',106,318);c.globalAlpha=1;}else if(mode==='logo'){c.font='700 82px Sometype Mono,monospace';c.textAlign='center';c.fillText('BASISPULSE',w/2,205);c.textAlign='start';c.font='500 22px Sometype Mono,monospace';c.globalAlpha=0.75;c.fillText('SAP OPS  v1.0',w/2,252);c.globalAlpha=1;c.fillStyle='#ff8a3d';for(let i=0;i<4;i++){c.save();c.translate(w/2-44+i*30,300);c.transform(1,-0.5,0,1,0,0);c.fillRect(0,0,22,26);c.restore();}}else if(mode==='coin'){for(let i=0;i<22;i++){const d=(i/21)*2-1;const hh=(1-d*d)*(9+3*Math.sin(9*now+1.7*i)+2*Math.sin(13.3*now+0.6*i));c.fillStyle=i%3===0?'#ffd27a':i%3===1?'#ff8a3d':'#d8380c';c.fillRect(16+i*28,390-hh,22,hh);}c.fillStyle='#c2500e';c.beginPath();c.arc(w/2,260,24,0,Math.PI*2);c.fill();c.fillStyle='#ffb347';c.beginPath();c.arc(w/2,260,18,0,Math.PI*2);c.fill();c.fillStyle='#fff0c9';c.fillRect(w/2-4,248,8,4);c.fillStyle='#c2500e';c.font='500 14px Sometype Mono';c.fillText('P',w/2-3,264);c.fillStyle='#ffb36b';c.font='700 26px Sometype Mono';c.fillText('1UP  CREDIT 01',w/2-70,352);}c.strokeStyle='rgba(0,0,0,0.35)';c.lineWidth=1;const off=(now*30)%4;for(let y=off;y<h;y+=4){c.beginPath();c.moveTo(0,y);c.lineTo(w,y);c.stroke();}const vg=c.createRadialGradient(w/2,h/2,0,w/2,h/2,w);vg.addColorStop(0,'rgba(0,0,0,0)');vg.addColorStop(1,'rgba(0,0,0,0.6)');c.fillStyle=vg;c.fillRect(0,0,w,h);c.restore();screenTex.needsUpdate=true;if(glitch>0){for(let i=0;i<10;i++){c.fillStyle='#ff8a3d';c.fillRect(Math.random()*w,Math.random()*h,Math.random()*60,2);}glitch*=0.9;}}setInterval(()=>{if(screenTex)draw();},1000/24);}
  function buildFloppy(p){const geo=new THREE.BoxGeometry(0.112,0.0045,0.116);const mat=new THREE.MeshStandardMaterial({color:0x1c1a19,roughness:0.55,metalness:0.2});floppy=new THREE.Mesh(geo,mat);const lc=document.createElement('canvas');lc.width=256;lc.height=64;const lcctx=lc.getContext('2d');lcctx.fillStyle='#ff8a3d';lcctx.fillRect(0,0,256,64);lcctx.fillStyle='#fff';lcctx.font='bold 18px monospace';lcctx.fillText('BASISPULSE',16,26);lcctx.fillText('SAP_01',16,46);lcctx.fillText('64K  OPEN',160,46);const ltex=new THREE.CanvasTexture(lc);const lmat=new THREE.MeshBasicMaterial({map:ltex});const lbl=new THREE.Mesh(new THREE.PlaneGeometry(0.1,0.025),lmat);lbl.position.set(0,0.00226,0);lbl.rotation.x=-Math.PI/2;floppy.add(lbl);floppy.visible=false;p.add(floppy);}
  function buildSlot(p){const bz=new THREE.Mesh(new THREE.BoxGeometry(0.11,0.004,0.03),new THREE.MeshStandardMaterial({color:0x8d877f}));const sl=new THREE.Mesh(new THREE.BoxGeometry(0.092,0.005,0.011),new THREE.MeshStandardMaterial({color:0x000000}));sl.position.y=0.0025;bz.add(sl);p.add(bz);bz.position.set(-0.02,0,-0.12);}
  function buildCoin(p){const geo=new THREE.CylinderGeometry(0.042,0.042,0.008,32);const mat=new THREE.MeshStandardMaterial({color:0xffd700,metalness:1,roughness:0.28,emissive:0x3a1200});coin=new THREE.Mesh(geo,mat);coin.rotation.z=Math.PI/2;coin.visible=false;p.add(coin);}
  function buildFallback(p){const box=new THREE.Mesh(new THREE.BoxGeometry(0.4,0.4,0.4),new THREE.MeshStandardMaterial({color:0xe0c8a8}));p.add(box);}
  function clamp01(v){return Math.max(0,Math.min(1,v));}
  function damp(cur,t,k){return cur+(t-cur)*k;}
  function animate(){t+=0.016;if(pc){const k=1-Math.pow(1-0.085,1/16.7);const offer=$('#offer');const P=offer?-(offer.getBoundingClientRect().top)/window.innerHeight:0;if(P<1){cur.x=damp(cur.x,-0.78,k);cur.z=damp(cur.z,0.16,k);cur.s=damp(cur.s,0.94,k);cur.y=damp(cur.y,0,k);}else if(P<2){cur.x=damp(cur.x,-0.55+(P-1)*0.55,k);cur.z=damp(cur.z,0.20-(P-1)*0.04,k);cur.s=damp(cur.s,0.94+(P-1)*0.06,k);cur.y=damp(cur.y,0,k);}else if(P<3){cur.x=damp(cur.x,0.38-(P-2)*0.6,k);cur.z=damp(cur.z,0.12+(P-2)*0.3,k);cur.s=damp(cur.s,1,k);cur.y=damp(cur.y,0,k);}else if(P<4.6){cur.x=damp(cur.x,-0.22-(P-3)*0.83,k);cur.z=damp(cur.z,0.42-(P-3)*0.24,k);cur.y=damp(cur.y,-0.02+(P-3)*0.22,k);}else{cur.x=damp(cur.x,-1.05,k);cur.z=damp(cur.z,0.18,k);cur.y=damp(cur.y,0.20,k);cur.s=damp(cur.s,0.96,k);}pc.rotation.x=cur.z;pc.rotation.y=cur.x;pc.scale.set(cur.s,cur.s,cur.s);pc.position.y=cur.y;if(!reduced){pc.position.y+=0.012*Math.sin(1.4*t);pc.rotation.z=0.012*Math.sin(0.9*t);}if(floppy){const prog=P>0.55?clamp01((P-0.55)/0.45):0;floppyIns=damp(floppyIns,prog,k*1.3);const hf=1-clamp01(2*floppyIns);floppy.visible=floppyIns<0.999;floppy.position.set(0.205,0.054+0.13*hf+0.008*Math.sin(2*t)*hf,0.43+0.058+0.16*hf-0.136*floppyIns);floppy.rotation.set(0.55*hf,-0.35*hf,0.12*hf);}if(coin){if(P>2.35&&P<3)coinProg=damp(coinProg,Math.pow(clamp01((P-2.35)/0.65),2),k*1.3);coin.visible=coinProg<0.999;coin.position.set(-0.02,0.30*(1-coinProg),-0.12);coin.rotation.z=6*(1-coinProg);}if(screenLight)screenLight.intensity=0.45+0.1*Math.sin(7*t);}renderer.render(scene,cam);requestAnimationFrame(animate);}requestAnimationFrame(animate);window.addEventListener('resize',()=>{cam.aspect=canvas.clientWidth/canvas.clientHeight;cam.updateProjectionMatrix();renderer.setSize(canvas.clientWidth,canvas.clientHeight);});new IntersectionObserver(es=>{}).observe(document.body);}
init3D();

/* ---------- panels decode ---------- */
$$('#offer .panel').forEach(p=>ScrollTrigger.create({trigger:p,start:'0% 90%',once:true,onEnter:()=>decode(p,0.0125)}));

/* ---------- marquee ---------- */
const track=$('#track');const items='ST22 SHORT DUMPS / SM37 JOB FAILURES / SM58 RFC QUEUES / HANA MEMORY / DB CONNECTIVITY / SERVICE AVAILABILITY / PROMPT-INJECTION PROBE / SIMULATED_SAP_ERP_WORKLOAD / LOCAL-FIRST / NO CLOUD BILLS /';
function buildMarquee(){track.innerHTML='';const base=document.createElement('div');base.className='track';const content=items.split('/').filter(Boolean).map(it=>`<div class="item">${it.trim()}<span class="slash" style="opacity:.6">/</span></div>`).join('');base.innerHTML=content+content;track.appendChild(base.cloneNode(true));track.appendChild(base.cloneNode(true));}buildMarquee();let mDir=1,lastY=0;function updDir(){const y=window.scrollY;mDir=y>lastY?1:-1;lastY=y;}window.addEventListener('scroll',updDir);function animMarquee(){const copies=track.children;const cw=copies[0]?copies[0].offsetWidth:0;const ww=window.innerWidth;let mult=ww<=540?0.25:ww<=1024?0.5:1;let x=parseFloat(track.style.x||0);const dur=22*cw/ww*mult;x-=mDir*(cw/dur)*0.016;if(x<=-cw)x+=cw;if(x>=0)x-=cw;track.style.x=x;for(let c of copies)c.style.transform=`translateX(${x}px)`;requestAnimationFrame(animMarquee);}requestAnimationFrame(animMarquee);

/* ---------- flickity ---------- */
let flkty;function initFlickity(){flkty=new Flickity('#carousel',{watchCSS:true,contain:false,wrapAround:false,dragThreshold:10,pageDots:false,prevNextButtons:false,cellAlign:'center',selectedAttraction:0.015,friction:0.25,percentPosition:true,initialIndex:1});const car=$('#carousel');function tr(){const W=window.innerWidth;flkty.cells.forEach(cell=>{let x=flkty.x<0?cell.target-Math.abs(flkty.x):cell.target+flkty.x;const s=0.5+0.5*(1-Math.abs(x)/W);const r=-45+45*(1-Math.abs(x)/W);cell.element.style.transform=`scale(${Math.max(0.5,Math.min(1,s))}) perspective(${W}px) rotateY(${Math.max(-45,Math.min(45,r))}deg)`;});}flkty.on('scroll',tr);window.addEventListener('resize',tr);let wlLast=0,wlQ=0,wlLocked=false;car.addEventListener('wheel',e=>{e.preventDefault();if(wlLocked){wlQ=e.deltaY>0?1:-1;return;}const now=Date.now();if(now-wlLast<500){wlQ=e.deltaY>0?1:-1;return;}wlLast=now;wlLocked=true;const dir=e.deltaY>0?1:-1;flkty[dir>0?'next':'previous']();setTimeout(()=>{wlLocked=false;if(wlQ){const d=wlQ;wlQ=0;flkty[d>0?'next':'previous']();}},500);},{passive:false});car.addEventListener('click',e=>{const cell=e.target.closest('.cell');if(cell&&!cell.classList.contains('is-selected'))flkty.selectCell(flkty.cells.indexOf(cell));});}initFlickity();

/* ---------- routing ---------- */
function route(hash){
  $$('section[id^=page-]').forEach(s=>s.classList.add('hidden'));
  const id='page-'+(hash||'#/login').slice(2).replace(/\//g,'-');
  const pg=$(id);if(pg)pg.classList.remove('hidden');
  switch(hash){
    case '#/login':renderLogin();break;
    case '#/overview':renderOverview();break;
    case '#/incidents':renderIncidents();break;
    case '#/runbooks':renderRunbooks();break;
    case '#/audit':renderAudit();break;
    case '#/demo':renderDemo();break;
  }
  if(pg){const h2=pg.querySelector('h2');if(h2&&h2.dataset.decode){splitText(h2);decode(h2,0.06);}}
}
window.addEventListener('hashchange',()=>route(location.hash));
if(!location.hash)route('#/login');

/* ---------- login ---------- */
function renderLogin(){
  const form=$('#login-form');const err=$('#login-err');err.classList.add('hidden');
  form.onsubmit=async e=>{
    e.preventDefault();
    const res=await api('/auth/login',{method:'POST',body:JSON.stringify({username:$('#login-user').value,password:$('#login-pass').value})});
    if(res&&res.access_token){setAuth(res.access_token,res.role,res.username);route('#/overview');}else{err.classList.remove('hidden');}
  };
}

/* ---------- overview ---------- */
async function renderOverview(){
  const data=await api('/overview');if(!data)return;
  const grid=$('#metrics-grid');grid.innerHTML=`;
    <div class="metric"><div class="val">${data.totals.incidents}</div><div class="lbl">INCIDENTS</div></div>
    <div class="metric"><div class="val">${data.totals.open_incidents}</div><div class="lbl">OPEN INCIDENTS</div></div>
    <div class="metric"><div class="val">${data.totals.log_events}</div><div class="lbl">LOG EVENTS</div></div>
    <div class="metric"><div class="val">${data.totals.log_events_last_hour}</div><div class="lbl">EVENTS / HR</div></div>
    <div class="metric"><div class="val">${data.totals.runbooks}</div><div class="lbl">RUNBOOKS</div></div>
    <div class="metric"><div class="val">${data.ai_available?'OLLAMA':'DETERMINISTIC'}</div><div class="lbl">AI METHOD</div></div>
  `;
  const tbody=$('#overview-table tbody');tbody.innerHTML='';
  (data.recent_incidents||[]).forEach(i=>{
    const tr=document.createElement('tr');tr.innerHTML= `<td>${i.id}</td><td>${i.title}</td><td class="sev-"+i.severity.toLowerCase()>${i.severity}</td><td class="st-"+i.status.toLowerCase()>${i.status}</td><td>${i.authenticity}</td><td>${i.source_service||'-'}</td>`;tbody.appendChild(tr);
  });
}

/* ---------- incidents ---------- */
async function renderIncidents(){
  const data=await api('/incidents');if(!data)return;
  const tbody=$('#incidents-table tbody');tbody.innerHTML='';
  (data.items||[]).forEach(i=>{
    const tr=document.createElement('tr');tr.innerHTML= `<td>${i.id}</td><td>${i.title}</td><td class="sev-"+i.severity.toLowerCase()>${i.severity}</td><td class="st-"+i.status.toLowerCase()>${i.status}</td><td>${i.event_count}</td><td>${i.authenticity}</td><td><button class="btn-sm btn-ghost" onclick="openIncident('${i.id}')">OPEN</button></td>`;tbody.appendChild(tr);
  });
}
window.openIncident=async (id)=>{
  route('#/incident');const data=await api(`/incidents/${id}`);if(!data)return;
  $('#inc-detail-title').textContent=`INCIDENT ${data.id}`;splitText($('#inc-detail-title'));decode($('#inc-detail-title'),0.06);
  $('#inc-detail-meta').innerHTML=`SEVERITY ${data.severity} · STATUS ${data.status} · ${data.authenticity} · ${data.source_service||'-'} · ${data.transaction_code||'-'} · ${data.error_code||'-'}`;
  const rca=$('#rca-content');
  if(data.rca){rca.innerHTML=`<div style="margin-bottom:10px"><strong>METHOD:</strong> ${data.rca.inference_method}</div><div style="margin-bottom:10px"><strong>CLASSIFICATION:</strong> ${data.rca.classification}</div><div style="margin-bottom:10px"><strong>ROOT CAUSE:</strong> ${data.rca.root_cause_summary}</div><div style="margin-bottom:10px"><strong>CONFIDENCE:</strong> ${data.rca.confidence}</div><div><strong>STEPS:</strong> <ul>${(data.rca.troubleshooting_steps||[]).map(s=>`<li>${s}</li>`).join('')}</ul></div><div style="margin-top:10px"><strong>RECOMMENDED:</strong> ${data.rca.recommended_remediation||'none'}</div>`;}else{rca.textContent='No RCA yet. Click Analyze.';}
  const rem=$('#rem-actions');rem.innerHTML=`
    <button class="btn btn-sm" onclick="doRemedy('${id}','RECHECK_HEALTH')">RECHECK HEALTH</button>
    <button class="btn btn-sm" onclick="doRemedy('${id}','CLOSE_INCIDENT')">CLOSE INCIDENT</button>
    <button class="btn btn-sm" onclick="doRemedy('${id}','VERIFY_DB')">VERIFY DB</button>
    <button class="btn btn-sm" onclick="doRemedy('${id}','RESTART_SIMULATOR')">RESTART SIMULATOR</button>
    <button class="btn btn-sm" onclick="doRemedy('${id}','RESET_SIMULATOR')">RESET SIMULATOR</button>
    <div id="rem-result" style="margin-top:10px;font-size:var(--small)"></div>
  `;
  // analyze button
  const an=document.createElement('button');an.className='btn btn-sm';an.style.marginLeft='8px';an.textContent='ANALYZE (RCA)';an.onclick=async()=>{const r=await api(`/incidents/${id}/analyze`,{method:'POST'});if(r){alert('RCA: '+r.classification+' — '+r.root_cause_summary);renderIncident();}};rem.appendChild(an);
};
window.doRemedy=async(id,action)=>{
  if(!confirm(`Approve ${action}?`))return;const r=await api(`/incidents/${id}/remediate`,{method:'POST',body:JSON.stringify({action,approve:true})});if(r){$('#rem-result').textContent=`${action} → ${r.remediation.status} (${r.incident_status})`;renderIncidents();}
};

/* ---------- runbooks ---------- */
async function renderRunbooks(){const data=await api('/runbooks');if(!data)return;const el=$('#runbooks-list');el.innerHTML='';(data||[]).forEach(r=>{el.innerHTML+=`<div class="card"><div style="display:flex;justify-content:space-between"><strong>${r.code}</strong><span class="mono">${r.severity_hint||'-'}</span></div><div style="margin-top:6px">${r.title}</div><div style="margin-top:6px;color:var(--dim);font-size:var(--small)">${(r.steps||[]).slice(0,3).join(' → ')}</div></div>`;});}

/* ---------- audit ---------- */
async function renderAudit(){const data=await api('/audit');if(!data)return;const tbody=$('#audit-table tbody');tbody.innerHTML='';(data||[]).forEach(e=>{tbody.innerHTML+=`<tr><td>${new Date(e.at).toLocaleString()}</td><td>${e.actor}</td><td>${e.action}</td><td>${e.target||'-'}</td><td>${e.outcome||'-'}</td></tr>`;});}

/* ---------- demo ---------- */
async function renderDemo(){const data=await api('/demo/scenarios');if(!data)return;const el=$('#scenarios-list');el.innerHTML='';(data.scenarios||[]).forEach(s=>{el.innerHTML+=`<div class="card" style="margin-bottom:10px"><div style="display:flex;justify-content:space-between"><strong>${s.label}</strong><span class="mono">${s.authenticity}</span></div><button class="btn btn-sm" style="margin-top:8px" onclick="injectScenario('${s.id}')">INJECT</button></div>`;});$('#demo-reset').onclick=async()=>{const r=await api('/demo/reset',{method:'POST'});if(r)alert(r.detail||'Demo reset');};
}
window.injectScenario=async(sid)=>{const r=await api(`/demo/scenarios/${sid}`,{method:'POST'});if(r)alert('Injected: '+JSON.stringify(r));};

/* ---------- section reveal ---------- */
gsap.from('.credits h2 .c',{opacity:0,duration:0.6,stagger:0.06,scrollTrigger:{trigger:'#credits',start:'0% 85%',once:true}});

// restore auth on reload
const t=localStorage.getItem('bp_token');const r=localStorage.getItem('bp_role');const u=localStorage.getItem('bp_user');if(t&&r&&u){setAuth(t,r,u);if(!location.hash)route('#/overview');}
