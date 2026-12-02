{
const D = __DATA__;
const EMP = D.emp, Q = D.q, R = D.res, A = D.arch || {}, CON = A.con || {}, ART = CON.articulo || {secciones:[]}, ANT = CON.antecedentes || [];
const RS = "dashboard_recursos/";
const C = {e:0,a:1,t:2,roe:3,mar:4,rot:5,mul:6,apa:7,dfa:8,psc:9,pa:10,act:11};
const GCOL = {"Cobre":"#f2a46b","Oro":"#ffd36e","Polimetálica":"#a98bff","Estaño y hierro":"#6cc6ff"};
const YEARS = [...new Set(Q.map(r=>r[C.a]))].sort((a,b)=>a-b), Y0 = YEARS[0], Y1 = YEARS[YEARS.length-1];
const $ = id => document.getElementById(id);
const esc = s => String(s??"").replace(/[&<>"']/g, c => ({"&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;","'":"&#39;"}[c]));
const fin = x => x!==null && x!==undefined && isFinite(x);
const med = a => { const v=a.filter(fin).sort((x,y)=>x-y); if(!v.length) return null; const m=v.length>>1; return v.length%2?v[m]:(v[m-1]+v[m])/2; };
const mean = a => { const v=a.filter(fin); return v.length? v.reduce((s,x)=>s+x,0)/v.length : null; };
const f = (x,d=1) => !fin(x) ? "–" : (Math.abs(x)<1e-9?0:x).toLocaleString("es-PE",{minimumFractionDigits:d,maximumFractionDigits:d});
const sg = (x,d=1) => !fin(x) ? "–" : (x>0?"+":"")+f(x,d);
const clamp = (v,a,b) => Math.max(a,Math.min(b,v));
const lerp = (a,b,t) => a+(b-a)*t;
const ease = t => 1-Math.pow(1-t,3);
const REDUCED = matchMedia("(prefers-reduced-motion: reduce)").matches;
const kb = v => v>=1024? f(v/1024,1)+" MB" : f(v,0)+" KB";
document.querySelectorAll("[data-pdf]").forEach(a=>{ const u=(A.pdf||{})[a.dataset.pdf]; if(u) a.href=u; else a.style.display="none"; });
document.querySelectorAll('a[href="__REPO__"]').forEach(a=>a.href=D.repo);

// ---------- agregados por empresa y año ----------
const BY = {}; // BY[e][y] = filas
Q.forEach(r=>{ ((BY[r[C.e]]=BY[r[C.e]]||{})[r[C.a]]=BY[r[C.e]][r[C.a]]||[]).push(r); });
const anual = (e,k,y,fn=med) => { if(e<0){ const rs=Q.filter(r=>r[C.a]===y); return fn(rs.map(r=>r[k])); } const rs=(BY[e]||{})[y]; return rs? fn(rs.map(r=>r[k])) : null; };
const serie = (e,k,fn=med) => YEARS.map(y=>[y, anual(e,k,y,fn)]);
const statE = e => { const rs=Q.filter(r=>e<0||r[C.e]===e); return {roe:med(rs.map(r=>r[C.roe])), mar:med(rs.map(r=>r[C.mar])), rot:med(rs.map(r=>r[C.rot])), mul:med(rs.map(r=>r[C.mul])), apa:med(rs.map(r=>r[C.apa])), dfa:mean(rs.map(r=>r[C.dfa])), psc:mean(rs.map(r=>r[C.psc])), pa:mean(rs.map(r=>r[C.pa])), act:mean(rs.map(r=>r[C.act])), n:rs.length}; };
const ST = EMP.map((_,i)=>statE(i)), PANEL = statE(-1);
const lastRoe = e => { const rs=Q.filter(r=>r[C.e]===e && fin(r[C.roe])).sort((a,b)=>(a[C.a]*4+a[C.t])-(b[C.a]*4+b[C.t])); return med(rs.slice(-8).map(r=>r[C.roe])); };
const betaCu = e => { const m=(R.metal||{})[EMP[e].grupo]; return m&&fin(m.cobre_b)? m.cobre_b : R.base.ln_cobre.b; };

// ---------- animación de números ----------
function countUp(el, to, dec=0, suf="", dur=1400){
  if(REDUCED){ el.textContent=f(to,dec)+suf; return; }
  const t0=performance.now(); const step=t=>{ const k=Math.min(1,(t-t0)/dur); el.textContent=f(to*ease(k),dec)+suf; if(k<1) requestAnimationFrame(step); }; requestAnimationFrame(step);
}

// ---------- gráfico de líneas SVG que se dibuja ----------
function lines(el, series, o={}){
  const draw = (anim) => {
    const W=el.clientWidth, H=el.clientHeight; if(W<40) return;
    const m={l:o.l??44,r:o.r??58,t:14,b:26};
    const pts=series.flatMap(s=>s.d.filter(p=>fin(p[1])));
    if(!pts.length){ el.innerHTML='<svg><text x="10" y="20">Sin datos</text></svg>'; return; }
    const x0=Math.min(...pts.map(p=>p[0])), x1=Math.max(...pts.map(p=>p[0]));
    let lo=Math.min(...pts.map(p=>p[1]), o.zero?0:Infinity), hi=Math.max(...pts.map(p=>p[1])); if(hi===lo){hi+=1;lo-=1;}
    const pd=(hi-lo)*.08; lo-=pd; hi+=pd;
    const X=v=>m.l+(v-x0)/((x1-x0)||1)*(W-m.l-m.r), Y=v=>m.t+(hi-v)/(hi-lo)*(H-m.t-m.b);
    const raw=(hi-lo)/4, p10=10**Math.floor(Math.log10(raw)), n=raw/p10, step=(n<1.5?1:n<3?2:n<7?5:10)*p10;
    let g=`<defs><linearGradient id="lg${el.id}" x1="0" x2="1"><stop offset="0" stop-color="#a98bff"/><stop offset="1" stop-color="#ff6fae"/></linearGradient></defs>`;
    for(let v=Math.ceil(lo/step)*step; v<=hi; v+=step){ g+=`<line x1="${m.l}" x2="${W-m.r}" y1="${Y(v)}" y2="${Y(v)}" stroke="#2f2757"/><text x="${m.l-6}" y="${Y(v)+4}" text-anchor="end">${f(v,step<1?(step<.1?2:1):0)}</text>`; }
    if(lo<0&&hi>0) g+=`<line x1="${m.l}" x2="${W-m.r}" y1="${Y(0)}" y2="${Y(0)}" stroke="#7e74a8"/>`;
    const every = W<420? 10 : 5;
    for(let y=Math.ceil(x0); y<=x1; y++) if(y%every===0||y===x0||y===x1) if(!(y!==x0&&y!==x1&&(y-x0<3||x1-y<3))) g+=`<text x="${X(y)}" y="${H-6}" text-anchor="middle">${y}</text>`;
    if(o.vline) g+=`<line x1="${X(o.vline)}" x2="${X(o.vline)}" y1="${m.t}" y2="${H-m.b}" stroke="#6cc6ff" stroke-dasharray="3 4"/><text x="${X(o.vline)+5}" y="${m.t+10}" style="fill:#6cc6ff">${esc(o.vlab||"")}</text>`;
    (o.bands||[]).forEach(b=>{ const up=b.d.filter(p=>fin(p[1])&&fin(p[2])); if(up.length) g+=`<path d="M${up.map(p=>X(p[0])+","+Y(p[2])).join(" L")} L${up.slice().reverse().map(p=>X(p[0])+","+Y(p[1])).join(" L")}Z" fill="${b.c}" opacity="${b.o||.25}"/>`; });
    series.forEach((s,si)=>{
      const segs=[]; let cur=[]; s.d.forEach(p=>{ if(!fin(p[1])){ if(cur.length) segs.push(cur); cur=[]; } else cur.push(p); }); if(cur.length) segs.push(cur);
      segs.forEach(sgm=>{
        if(s.area){ const b=Y(clamp(0,lo,hi)); g+=`<path d="M${X(sgm[0][0])},${b} ${sgm.map(p=>`L${X(p[0])},${Y(p[1])}`).join(" ")} L${X(sgm[sgm.length-1][0])},${b}Z" fill="${s.c}" opacity=".13"/>`; }
        g+=`<path class="ln" d="${sgm.map((p,i)=>(i?"L":"M")+X(p[0]).toFixed(1)+","+Y(p[1]).toFixed(1)).join(" ")}" fill="none" stroke="${s.c==="grad"?`url(#lg${el.id})`:s.c}" stroke-width="${s.w||2}" stroke-linejoin="round" ${s.dash?`stroke-dasharray="${s.dash}"`:""}/>`;
      });
      const last=s.d.filter(p=>fin(p[1])).pop();
      if(last&&s.lab!==false) g+=`<circle cx="${X(last[0])}" cy="${Y(last[1])}" r="3.5" fill="${s.c==="grad"?"#ff6fae":s.c}"/><text x="${X(last[0])+7}" y="${Y(last[1])+4}" class="${s.main?"lab":""}">${f(last[1],o.dec??1)}</text>`;
    });
    g+=`<line class="hv" y1="${m.t}" y2="${H-m.b}" stroke="#fff" stroke-dasharray="2 3" opacity="0"/><g class="hvt"></g>`;
    el.innerHTML=`<svg>${g}</svg>`;
    if(anim && !REDUCED) el.querySelectorAll(".ln").forEach(p=>{ if(p.getAttribute("stroke-dasharray")) return; const L=p.getTotalLength(); p.style.strokeDasharray=L; p.style.strokeDashoffset=L; p.getBoundingClientRect(); p.style.transition="stroke-dashoffset 1.6s cubic-bezier(.3,.7,.2,1)"; p.style.strokeDashoffset=0; });
    const svg=el.firstChild, hv=svg.querySelector(".hv"), ht=svg.querySelector(".hvt");
    svg.onpointermove=ev=>{ const bx=svg.getBoundingClientRect(), yr=Math.round(x0+(ev.clientX-bx.left-m.l)/(W-m.l-m.r)*(x1-x0)); if(yr<x0||yr>x1) return; const xx=X(yr); hv.setAttribute("x1",xx); hv.setAttribute("x2",xx); hv.setAttribute("opacity",".5"); const vals=series.map(s=>{const p=s.d.find(p=>p[0]===yr); return p&&fin(p[1])?`${s.n}: ${f(p[1],o.dec??1)}`:null;}).filter(Boolean); const L=xx>W/2, a=L?"end":"start", tx=L?xx-8:xx+8; ht.innerHTML=`<text x="${tx}" y="${m.t+12}" text-anchor="${a}" class="lab">${yr}</text>`+vals.map((v,i)=>`<text x="${tx}" y="${m.t+28+i*15}" text-anchor="${a}">${esc(v)}</text>`).join(""); };
    svg.onpointerleave=()=>{ hv.setAttribute("opacity","0"); ht.innerHTML=""; };
  };
  el._draw=()=>draw(false); draw(true);
}

// ---------- visor de imágenes ----------
const LB={items:[],i:0}, lbEl=$("lb");
function lbShow(){ const it=LB.items[LB.i]; lbEl.querySelector("img").src=it.src; lbEl.querySelector(".cap").innerHTML=esc(it.cap||"")+(it.href?` · <a href="${it.href}" target="_blank" rel="noopener">abrir archivo ↗</a>`:"")+(LB.items.length>1?` · ${LB.i+1}/${LB.items.length}`:""); }
function lb(items,i){ if(!items.length) return; LB.items=items; LB.i=i||0; lbShow(); lbEl.classList.add("on"); }
lbEl.querySelector(".x").onclick=()=>lbEl.classList.remove("on");
lbEl.onclick=e=>{ if(e.target===lbEl) lbEl.classList.remove("on"); };
lbEl.querySelector(".pv").onclick=()=>{ LB.i=(LB.i-1+LB.items.length)%LB.items.length; lbShow(); };
lbEl.querySelector(".nx").onclick=()=>{ LB.i=(LB.i+1)%LB.items.length; lbShow(); };
const PDF = A.pdf || {posteres:[],en:[],es:[]};
const GAL = {
  articulo: () => (ART.paginas_img||[]).map((p,i)=>({src:RS+p, cap:`Artículo, página ${i+1}`, href:PDF.articulo})),
  beamer: () => (CON.beamer||[]).map(b=>({src:RS+b.img, cap:`Diapositiva ${b.n}: ${b.titulo}`, href:PDF.beamer})),
  poster: () => CON.poster_img? [{src:RS+CON.poster_img, cap:"Póster de la investigación", href:PDF.poster}] : [],
  posteres: () => ANT.map(p=>({src:RS+p.poster_img, cap:`Póster ${p.n}: ${p.titulo_es}`, href:PDF.posteres[p.n-1]})),
  figuras: () => (A.figuras||[]).map(x=>({src:x.f, cap:`${x.k}. ${x.t}`, href:x.svg||x.f}))
};
document.addEventListener("click",e=>{ const b=e.target.closest("[data-lbk]"); if(!b) return; e.preventDefault(); lb(GAL[b.dataset.lbk](), +b.dataset.i||0); });
const modal=$("modal");
const closeModal=()=>modal.classList.remove("on");
$("mX").onclick=closeModal; modal.onclick=e=>{ if(e.target===modal) closeModal(); };
document.addEventListener("keydown",e=>{ if(e.key==="Escape"){ lbEl.classList.remove("on"); closeModal(); } if(lbEl.classList.contains("on")){ if(e.key==="ArrowLeft") lbEl.querySelector(".pv").click(); if(e.key==="ArrowRight") lbEl.querySelector(".nx").click(); } });

// ================= navegación tipo presentación =================
const SCENES=[...document.querySelectorAll(".scene")];
$("dots").innerHTML=SCENES.map(s=>`<a href="#${s.id}" data-s="${s.id}"><span>${esc(s.dataset.t)}</span><i></i></a>`).join("");
let cur=0; const ENTER={}, LEAVE={};
function goTo(i){ i=clamp(i,0,SCENES.length-1); SCENES[i].scrollIntoView({behavior:REDUCED?"auto":"smooth"}); }
function sceneCheck(){ const vh=innerHeight; let best=-1, bestH=0;
  SCENES.forEach((s,k)=>{ const r=s.getBoundingClientRect(), vis=Math.max(0,Math.min(r.bottom,vh)-Math.max(r.top,0)), on=vis>0;
    s._vis=on;
    if(on&&(vis>=vh*.3||vis>=r.height*.35)){ if(!s.classList.contains("in")){ s.classList.add("in"); ENTER[s.id]&&ENTER[s.id](); } if(vis>bestH){ bestH=vis; best=k; } }
    else if(!on&&r.top>0&&s.classList.contains("in")) s.classList.remove("in"); });
  if(best>=0&&best!==cur){ cur=best; } if(best>=0){ $("prog").style.width=((cur+1)/SCENES.length*100)+"%"; document.querySelectorAll("#dots a").forEach(a=>a.classList.toggle("on",a.dataset.s===SCENES[cur].id)); } }
let scQ=0; const scQueue=()=>{ if(!scQ) scQ=requestAnimationFrame(()=>{ scQ=0; sceneCheck(); }); };
addEventListener("scroll",scQueue,{passive:true}); addEventListener("resize",scQueue); new ResizeObserver(scQueue).observe(document.body);
const io={observe(){}};
SCENES.forEach(s=>io.observe(s));
$("bPrev").onclick=()=>goTo(cur-1); $("bNext").onclick=()=>goTo(cur+1);
document.addEventListener("keydown",e=>{ if(/INPUT|SELECT|TEXTAREA/.test(document.activeElement.tagName)||modal.classList.contains("on")||lbEl.classList.contains("on")) return; if(e.key==="PageDown"||(e.key==="ArrowRight"&&PRES.on)){ e.preventDefault(); goTo(cur+1); } if(e.key==="PageUp"||(e.key==="ArrowLeft"&&PRES.on)){ e.preventDefault(); goTo(cur-1); } });
const PRES={on:false,timer:null};
function setPres(on){ PRES.on=on; $("bPres").classList.toggle("on",on); $("bPres").setAttribute("aria-pressed",on); $("bPres").textContent=on?"❚❚ Pausar":"▶ Presentar"; clearInterval(PRES.timer); if(on){ PRES.timer=setInterval(()=>{ if(cur>=SCENES.length-1) setPres(false); else goTo(cur+1); }, 11000); } }
$("bPres").onclick=()=>setPres(!PRES.on);
$("bStart").onclick=()=>{ setPres(true); goTo(1); };
["wheel","touchstart"].forEach(ev=>addEventListener(ev,()=>{ if(PRES.on){ clearInterval(PRES.timer); PRES.timer=setInterval(()=>{ if(cur>=SCENES.length-1) setPres(false); else goTo(cur+1); },11000); } },{passive:true}));
$("bFull").onclick=()=>{ try{ document.fullscreenElement? document.exitFullscreen() : document.documentElement.requestFullscreen(); }catch(e){} };

// ================= utilidades three.js =================
const HAS3D = (()=>{ try{ if(/[?&#]sin3d/.test(location.href)) return false; const c=document.createElement("canvas"); if(!(window.THREE && (c.getContext("webgl")||c.getContext("experimental-webgl")))) return false; const r=new THREE.WebGLRenderer({canvas:document.createElement("canvas")}); const ok=!!r.getContext(); r.dispose(); return ok; }catch(e){ return false; } })();
function makeStage(host, fov=45){
  const W=host.clientWidth||600, H=host.clientHeight||400;
  const renderer=new THREE.WebGLRenderer({antialias:true,alpha:true}); renderer.setPixelRatio(Math.min(2,devicePixelRatio)); renderer.setSize(W,H); host.prepend(renderer.domElement);
  const scene=new THREE.Scene(); const camera=new THREE.PerspectiveCamera(fov,W/H,.1,500);
  const st={renderer,scene,camera,host,tick:null};
  const ro=new ResizeObserver(()=>{ const w=host.clientWidth,h=host.clientHeight; if(w<20||h<20) return; renderer.setSize(w,h); camera.aspect=w/h; camera.updateProjectionMatrix(); }); ro.observe(host);
  const loop=t=>{ requestAnimationFrame(loop); const sc=host.closest(".scene"); if(sc&&!sc._vis) return; st.tick&&st.tick(t); renderer.render(scene,camera); };
  requestAnimationFrame(loop);
  return st;
}
const col3 = h => new THREE.Color(h);
function gradColor(t){ // 0 rosa → 0.5 lavanda → 1 cielo
  const a=col3("#ff6fae"), b=col3("#a98bff"), c=col3("#6cc6ff"); t=clamp(t,0,1);
  return t<.5? a.clone().lerp(b,t*2) : b.clone().lerp(c,(t-.5)*2);
}

// ================= 1 PORTADA: campo de partículas =================
(function(){
  const cv=$("cover3d"); if(!HAS3D) return;
  const host=cv.parentElement; cv.remove();
  const holder=document.createElement("div"); holder.id="cover3d"; host.prepend(holder);
  const S=makeStage(holder,55); S.camera.position.set(0,6,22); S.camera.lookAt(0,0,0);
  const NX=180, NZ=70, n=NX*NZ, pos=new Float32Array(n*3), colr=new Float32Array(n*3);
  for(let i=0;i<NX;i++) for(let j=0;j<NZ;j++){ const k=(i*NZ+j)*3; pos[k]=(i-NX/2)*.32; pos[k+2]=(j-NZ/2)*.32; const c=gradColor(i/NX); colr[k]=c.r; colr[k+1]=c.g; colr[k+2]=c.b; }
  const geo=new THREE.BufferGeometry(); geo.setAttribute("position",new THREE.BufferAttribute(pos,3)); geo.setAttribute("color",new THREE.BufferAttribute(colr,3));
  const mat=new THREE.PointsMaterial({size:.085,vertexColors:true,transparent:true,opacity:.9,blending:THREE.AdditiveBlending,depthWrite:false});
  const pts=new THREE.Points(geo,mat); pts.rotation.x=-.18; pts.position.set(4,-1,0); S.scene.add(pts);
  // esferas de alambre (relieve de datos)
  [[-9,4,-6,2.2,"#a98bff"],[12,5,-10,3,"#ff6fae"],[3,7,-14,1.6,"#6cc6ff"]].forEach(([x,y,z,r,c])=>{ const m=new THREE.Mesh(new THREE.IcosahedronGeometry(r,2),new THREE.MeshBasicMaterial({color:c,wireframe:true,transparent:true,opacity:.35})); m.position.set(x,y,z); m.userData.r=Math.random(); S.scene.add(m); });
  let mx=0,my=0; addEventListener("pointermove",e=>{ mx=e.clientX/innerWidth-.5; my=e.clientY/innerHeight-.5; });
  S.tick=t=>{ const tt=REDUCED?0:t*.0006; const p=geo.attributes.position.array;
    for(let i=0;i<NX;i++){ const x=(i-NX/2)*.32; for(let j=0;j<NZ;j++){ const z=(j-NZ/2)*.32, k=(i*NZ+j)*3; p[k+1]=Math.sin(x*.18+tt*1.7)*1.6+Math.cos(z*.35+tt)*.9+Math.sin((x+z)*.09-tt*.8)*1.2; } }
    geo.attributes.position.needsUpdate=true;
    S.scene.children.forEach(o=>{ if(o.isMesh){ o.rotation.y+=.002; o.rotation.x+=.001; } });
    S.camera.position.x+=(mx*4-S.camera.position.x)*.03; S.camera.position.y+=(6-my*3-S.camera.position.y)*.03; S.camera.lookAt(0,0,0); };
})();

// ================= 2 PREGUNTA =================
const preg = ART.pregunta || "¿En qué medida el apalancamiento financiero se relaciona con el ROE de las mineras peruanas una vez considerados el precio de los metales, el tipo de cambio y el tamaño de la empresa?";
$("quote").innerHTML = esc(preg).replace("el apalancamiento financiero","<em>el apalancamiento financiero</em>").replace(" ROE "," <em>ROE</em> ");
$("objetivo").textContent = ART.objetivo || "";
const pv = p => p<0.001? "p < 0,001" : "p = "+f(p,3);
const HYP=[
  ["H1","Más pasivo/patrimonio eleva el ROE (efecto palanca).",`β₁ = ${f(R.H1.b,3)}; ${pv(R.H1.p1)} unilateral. No aparece el efecto palanca.`,R.H1.decision],
  ["H2","Un precio del cobre más alto eleva el ROE.",`β₂ = ${f(R.H2.b,3)} por unidad de ln(cobre); ${pv(R.H2.p1)}.`,R.H2.decision],
  ["H3","El margen aporta más a la varianza del ROE que la rotación y el multiplicador.",`Ventaja de ${f(R.H3.dif_rot,1)} p.p. sobre la rotación; p bootstrap = ${f(R.H3.p,4)}.`,R.H3.decision],
  ["H4","El ROE pasado precede al endeudamiento (Granger).",`χ² = ${f(R.H4.chi2,2)}, ${pv(R.H4.p)}: más ROE precede a menos pasivo/patrimonio, por crecimiento del patrimonio.`,R.H4.decision]];
$("hyps").innerHTML=HYP.map(h=>`<button class="hyp" aria-label="${h[0]}"><div class="in"><div class="fa"><span class="h">${h[0]}</span><span class="t">${esc(h[1])}</span><span class="s">Toca para ver el resultado ↻</span></div><div class="fa bk"><span class="h">${h[0]}</span><span class="verd ${h[3]?"si":"no"}">${h[3]?"Se rechaza H0":"No se rechaza H0"}</span><span class="t" style="font-weight:500">${esc(h[2])}</span></div></div></button>`).join("");
document.querySelectorAll(".hyp").forEach(b=>b.onclick=()=>b.classList.toggle("flip"));
ENTER["s-pregunta"]=()=>{ if(REDUCED) return; document.querySelectorAll(".hyp").forEach((b,i)=>{ b.classList.remove("flip"); }); };

// ================= 3 CIFRAS =================
const SHM = R.shapley.find(s=>s.c==="Margen neto")||{v:0};
const STATS=[[17,0,"","mineras, 13 vigentes y 4 retiradas"],[1489,0,"","trimestres empresa-periodo"],[26,0,"","años, de 2000 a 2025"],[SHM.v,1," %","de la varianza del ROE la explica el margen"],[R.H2.b,2,"","β del cobre sobre el ROE (H2)"],[R.H1.b,2,"","β del pasivo/patrimonio (H1, no significativo)"]];
$("stats").innerHTML=STATS.map((s,i)=>`<div class="stat"><div class="v" data-i="${i}">0</div><div class="l">${esc(s[3])}</div></div>`).join("");
function ring(){
  const el=$("ring"), W=el.clientWidth, H=el.clientHeight, cx=W/2, cy=H/2, R0=Math.min(W,H)/2-14; if(W<40) return;
  const cols=["#ff6fae","#a98bff","#6cc6ff"]; let a=-Math.PI/2, g="";
  g+=`<circle cx="${cx}" cy="${cy}" r="${R0}" fill="none" stroke="#2f2757" stroke-width="16"/>`;
  R.shapley.forEach((s,i)=>{ const frac=Math.max(0,s.v)/100, a2=a+frac*Math.PI*2, L=frac*2*Math.PI*R0; g+=`<circle class="arc" cx="${cx}" cy="${cy}" r="${R0}" fill="none" stroke="${cols[i]}" stroke-width="16" stroke-dasharray="0 ${2*Math.PI*R0}" data-l="${L}" data-o="${-(a+Math.PI/2)*R0}" transform="rotate(-90 ${cx} ${cy})" style="transition:stroke-dasharray 1.4s ${i*.25}s cubic-bezier(.3,.7,.2,1)"/>`; a=a2; });
  for(let k=0;k<60;k++){ const t=k/60*Math.PI*2; g+=`<line x1="${cx+(R0-24)*Math.cos(t)}" y1="${cy+(R0-24)*Math.sin(t)}" x2="${cx+(R0-30)*Math.cos(t)}" y2="${cy+(R0-30)*Math.sin(t)}" stroke="#4a3f7d"/>`; }
  g+=`<text x="${cx}" y="${cy+4}" text-anchor="middle" style="font:600 ${Math.max(22,R0*.32)}px Unbounded;fill:#fff">${f(SHM.v,1)}%</text><text x="${cx}" y="${cy+R0*.32}" text-anchor="middle">margen neto</text>`;
  el.innerHTML=`<svg>${g}</svg>`;
  let off=0; el.querySelectorAll(".arc").forEach(c=>{ c.setAttribute("stroke-dashoffset",-off); off+=+c.dataset.l; });
  requestAnimationFrame(()=>requestAnimationFrame(()=>el.querySelectorAll(".arc").forEach(c=>c.setAttribute("stroke-dasharray",`${c.dataset.l} ${2*Math.PI*R0}`))));
}
$("ring")._draw=ring;
$("shapRows").innerHTML=R.shapley.map((s,i)=>`<div style="display:grid;grid-template-columns:100px minmax(0,1fr) 60px;gap:8px;align-items:center;font-size:13px;margin:8px 0"><span>${esc(s.c)}</span><span style="height:10px;border-radius:5px;background:#231c47;position:relative"><span class="shb" style="position:absolute;left:0;top:0;bottom:0;border-radius:5px;background:${["#ff6fae","#a98bff","#6cc6ff"][i]};width:0;transition:width 1.4s ${i*.2}s"></span></span><b style="text-align:right">${f(s.v,1)} %</b></div><div class="note" style="margin:-6px 0 6px 108px">IC 95 %: ${f(s.lo,1)} a ${f(s.hi,1)}</div>`).join("");
ENTER["s-cifras"]=()=>{ document.querySelectorAll("#stats .v").forEach(el=>{ const s=STATS[+el.dataset.i]; countUp(el,s[0],s[1],s[2]); }); ring(); setTimeout(()=>document.querySelectorAll(".shb").forEach((b,i)=>b.style.width=clamp(R.shapley[i].v,0,100)+"%"),60); };

// ================= 4 ATLAS SATELITAL =================
const AT={e:0,y:Y1,modo:"roe",playing:null};
function colorFirm(e,y){ if(AT.modo==="grupo") return GCOL[EMP[e].grupo]; const v= AT.modo==="apa"? anual(e,C.apa,y) : anual(e,C.roe,y); if(!fin(v)) return "#5d5680";
  if(AT.modo==="apa"){ const t=clamp(v/1.5,0,1); return "#"+gradColor(1-t).getHexString(); }
  if(v<0) return "#ff6b81"; const t=clamp(v/12,0,1); return "#"+col3("#6cc6ff").lerp(col3("#ff6fae"),t).getHexString(); }
const PERU=[[-81.33,-4.67],[-80.34,-3.39],[-80.1,-3.9],[-79.9,-4.4],[-79.4,-4.5],[-79.0,-5.0],[-78.6,-4.6],[-78.4,-3.6],[-78.0,-2.7],[-77.0,-2.6],[-76.6,-2.6],[-75.6,-1.6],[-75.2,-0.97],[-74.8,-0.4],[-75.2,-0.05],[-74.3,-0.6],[-73.6,-1.2],[-73.0,-1.6],[-72.2,-2.4],[-71.4,-2.2],[-70.6,-2.2],[-70.1,-2.7],[-70.6,-3.4],[-69.95,-4.22],[-70.6,-4.2],[-71.6,-4.5],[-72.4,-5.0],[-73.0,-5.8],[-73.2,-6.6],[-73.8,-7.4],[-74.0,-7.6],[-73.6,-8.4],[-73.2,-9.1],[-72.6,-9.5],[-72.2,-10.0],[-71.3,-9.98],[-70.6,-9.5],[-70.5,-11.0],[-69.6,-10.95],[-68.7,-12.5],[-68.95,-13.5],[-68.9,-14.3],[-69.3,-14.9],[-69.2,-15.4],[-69.0,-16.1],[-69.5,-17.0],[-69.5,-17.5],[-69.9,-18.2],[-70.4,-18.35],[-71.0,-17.9],[-71.4,-17.7],[-72.4,-16.95],[-73.5,-16.3],[-74.4,-15.8],[-75.2,-15.3],[-75.9,-14.6],[-76.3,-13.9],[-76.4,-13.2],[-76.8,-12.5],[-77.15,-12.05],[-77.6,-11.2],[-78.1,-10.3],[-78.6,-9.1],[-79.0,-8.2],[-79.4,-7.6],[-79.9,-6.9],[-80.9,-6.0],[-81.2,-5.3],[-81.1,-4.9]];
function PROJ(W,H,pad){ const lon0=-81.6,lon1=-68.5,lat0=0,lat1=-18.6,k=Math.cos(9.5*Math.PI/180); const sw=(lon1-lon0)*k, sh=lat0-lat1, sc=Math.min((W-2*pad)/sw,(H-2*pad)/sh), ox=(W-sw*sc)/2, oy=(H-sh*sc)/2; return (lon,lat)=>[+(ox+(lon-lon0)*k*sc).toFixed(1), +(oy+(lat0-lat)*sc).toFixed(1)]; }
let LMAP=null, LMARK=[];
function atlasInit(){
  const box=$("mapbox");
  const vecMode=()=>{ box.classList.add("vec"); $("mapNote").textContent="Vista vectorial: las imágenes satelitales se cargan al abrir el archivo local con internet. Ubicaciones aproximadas."; vec(); };
  if(!window.L){ vecMode(); return; }
  LMAP=L.map("mapa",{zoomControl:true,attributionControl:true,scrollWheelZoom:false}).setView([-10.5,-75.5],5);
  let ok=0, bad=0;
  const sat=L.tileLayer("https://server.arcgisonline.com/ArcGIS/rest/services/World_Imagery/MapServer/tile/{z}/{y}/{x}",{maxZoom:18,attribution:"Imágenes © Esri, Maxar, Earthstar Geographics"}).addTo(LMAP);
  L.tileLayer("https://server.arcgisonline.com/ArcGIS/rest/services/Reference/World_Boundaries_and_Places/MapServer/tile/{z}/{y}/{x}",{maxZoom:18,opacity:.8}).addTo(LMAP);
  sat.on("tileload",()=>ok++); sat.on("tileerror",()=>{ bad++; if(bad>3&&ok===0) vecMode(); });
  setTimeout(()=>{ if(ok===0) vecMode(); },5000);
  EMP.forEach((e,i)=>{ const mk=L.marker([e.lat,e.lon],{icon:L.divIcon({className:"",html:`<div class="pin" style="background:${colorFirm(i,AT.y)}"></div>`,iconSize:[22,22],iconAnchor:[11,11]})}).addTo(LMAP).bindTooltip(e.nombre); mk.on("click",()=>selFirm(i,true)); LMARK.push(mk); });
}
function paintMarks(){ LMARK.forEach((mk,i)=>{ const el=mk.getElement(); if(el){ const p=el.querySelector(".pin"); p.style.background=colorFirm(i,AT.y); p.classList.toggle("sel",i===AT.e); } }); if($("mapbox").classList.contains("vec")) vec(); }
function vec(){
  const el=$("mapaVec"), W=el.clientWidth, H=el.clientHeight; if(W<40) return; const P=PROJ(W,H,26);
  let g=`<defs><filter id="bl"><feGaussianBlur stdDeviation="6"/></filter><radialGradient id="land"><stop offset="0" stop-color="#2a2150"/><stop offset="1" stop-color="#18132f"/></radialGradient></defs><rect width="${W}" height="${H}" fill="#0b1020"/>`;
  for(let i=0;i<W;i+=24) g+=`<line x1="${i}" x2="${i}" y1="0" y2="${H}" stroke="#141a33"/>`;
  g+=`<path d="M${PERU.map(p=>P(p[0],p[1]).join(",")).join(" L")}Z" fill="url(#land)" stroke="#a98bff" stroke-width="1.2"/>`;
  EMP.forEach((e,i)=>{ const p=P(e.lon,e.lat), r=6+14*Math.sqrt((ST[i].act||0)/Math.max(...ST.map(s=>s.act||0))); g+=`<circle cx="${p[0]}" cy="${p[1]}" r="${r*1.9}" fill="${colorFirm(i,AT.y)}" opacity=".22" filter="url(#bl)" pointer-events="none"/><circle data-i="${i}" cx="${p[0]}" cy="${p[1]}" r="${r}" fill="${colorFirm(i,AT.y)}" fill-opacity=".85" stroke="${i===AT.e?"#fff":"#0d0a1c"}" stroke-width="${i===AT.e?3:1}" style="cursor:pointer"><title>${esc(e.nombre)}</title></circle>`; });
  const big=ST.map((s,i)=>[s.act||0,i]).sort((a,b)=>b[0]-a[0]).slice(0,5).map(p=>p[1]).filter(i=>i!==AT.e);
  [...big,AT.e].forEach(i=>{ const p=P(EMP[i].lon,EMP[i].lat), v=anual(i,C.roe,AT.y), sel=i===AT.e, tx=String(EMP[i].nombre).replace(/^(Sociedad Minera|Compañía Minera|Minera)\s+/i,"").toUpperCase()+(fin(v)?"  "+f(v,1)+"%":""), w=tx.length*7+14, lx=p[0]+14+w>W?p[0]-14-w:p[0]+14;
    g+=`<g style="font-family:var(--mono);font-size:11px"><rect x="${lx}" y="${p[1]-10}" width="${w}" height="20" rx="3" fill="rgba(13,10,28,.85)" stroke="${sel?"#ff6fae":"rgba(255,171,107,.45)"}"/><text x="${lx+7}" y="${p[1]+4}" style="fill:${sel?"#fff":"#ffd9bd"};font-weight:600">${esc(tx)}</text></g>`; });
  el.innerHTML=`<svg>${g}</svg>`; el.querySelectorAll("circle").forEach(c=>c.onclick=()=>selFirm(+c.dataset.i,false));
}
$("mapaVec")._draw=vec;
function spark(e){ const s=serie(e,C.roe).filter(p=>fin(p[1])); if(!s.length) return ""; const W=300,H=70, lo=Math.min(0,...s.map(p=>p[1])), hi=Math.max(...s.map(p=>p[1])); const X=y=>(y-Y0)/(Y1-Y0)*W, Yv=v=>H-4-(v-lo)/((hi-lo)||1)*(H-8);
  return `<svg viewBox="0 0 ${W} ${H}" style="width:100%;height:70px"><line x1="0" x2="${W}" y1="${Yv(0)}" y2="${Yv(0)}" stroke="#3a3168"/><path class="sp" d="${s.map((p,i)=>(i?"L":"M")+X(p[0]).toFixed(1)+","+Yv(p[1]).toFixed(1)).join(" ")}" fill="none" stroke="#ff6fae" stroke-width="2"/><line x1="${X(AT.y)}" x2="${X(AT.y)}" y1="0" y2="${H}" stroke="#6cc6ff" stroke-dasharray="2 3"/></svg>`; }
function firmCard(){
  const i=AT.e, e=EMP[i], s=ST[i], y=AT.y, roeY=anual(i,C.roe,y), apaY=anual(i,C.apa,y);
  const g=`https://www.google.com/maps/@${e.lat},${e.lon},13000m/data=!3m1!1e3`;
  $("firm").innerHTML=`<div class="kick" style="margin-bottom:4px">${esc(e.metal)} · ${esc(e.situacion)} en la SMV</div><h3>${esc(e.nombre)}</h3><div class="u">${esc(e.unidad)} · datos ${esc(e.periodo)}</div>
   <div class="kpis" style="margin-top:12px"><div class="kpi"><div class="l">ROE ${y}</div><div class="v" style="color:${fin(roeY)&&roeY<0?"var(--neg)":"#fff"}">${f(roeY)} %</div></div><div class="kpi"><div class="l">Pasivo/patrimonio ${y}</div><div class="v">${f(apaY,2)}×</div></div><div class="kpi"><div class="l">ROE mediano 2000–2025</div><div class="v">${f(s.roe)} %</div></div><div class="kpi"><div class="l">Activos promedio</div><div class="v">${f(s.act,0)}</div><div class="l">millones US$</div></div></div>
   <div class="note" style="margin-top:10px">ROE trimestral, mediana anual</div>${spark(i)}
   <div class="sat"><a class="lbtn pri" href="${g}" target="_blank" rel="noopener">Ver satélite en Google Maps ↗</a><button class="lbtn" id="zoomSat">Acercar en este mapa</button></div>
   <div class="row" style="margin-top:12px">${EMP.map((x,j)=>`<button class="chip ${j===i?"on":""}" data-fe="${j}" style="font-size:11px;padding:4px 9px;min-height:28px">${esc(x.nombre)}</button>`).join("")}</div>`;
  $("firm").querySelectorAll("[data-fe]").forEach(b=>b.onclick=()=>selFirm(+b.dataset.fe,true));
  $("zoomSat").onclick=()=>{ if(LMAP&&!$("mapbox").classList.contains("vec")) LMAP.flyTo([e.lat,e.lon],13,{duration:1.6}); };
}
function selFirm(i,fly){ AT.e=i; firmCard(); paintMarks(); if(fly&&LMAP&&!$("mapbox").classList.contains("vec")) LMAP.flyTo([EMP[i].lat,EMP[i].lon],9,{duration:1.4}); }
function setAtYear(y){ AT.y=y; $("atY").textContent=y; $("atYear").value=y; paintMarks(); firmCard(); }
$("atYear").oninput=e=>setAtYear(+e.target.value);
document.querySelectorAll("[data-mm]").forEach(b=>b.onclick=()=>{ AT.modo=b.dataset.mm; document.querySelectorAll("[data-mm]").forEach(x=>x.classList.toggle("on",x===b)); paintMarks(); });
$("atPlay").onclick=()=>{ if(AT.playing){ clearInterval(AT.playing); AT.playing=null; $("atPlay").textContent="▶"; return; } $("atPlay").textContent="❚❚"; let y=AT.y>=Y1?Y0:AT.y; AT.playing=setInterval(()=>{ setAtYear(y); y++; if(y>Y1){ clearInterval(AT.playing); AT.playing=null; $("atPlay").textContent="▶"; } },650); };
let atReady=false;
ENTER["s-atlas"]=()=>{ if(!atReady){ atReady=true; atlasInit(); setAtYear(Y1); } else if(LMAP) LMAP.invalidateSize(); };

// ================= 5 MONTAÑAS 3D =================
const NICK = n => String(n).replace(/^(Sociedad Minera|Compañía Minera|Compañía de Minas|Minera|Empresa Minera)\s+/i,"").replace(/\s+(S\.?A\.?A?\.?|Perú|Peru)$/i,"");
const MOK={roe:[C.roe,"ROE %",1,"%"],act:[C.act,"Activos (US$ mill.)",0,""],dfa:[C.dfa,"Deuda financiera / activos",1,"%"],mar:[C.mar,"Margen neto %",1,"%"]};
const MOS={k:"roe",y:Y1,play:null}; let MO=null;
const G3 = (lon,lat) => [ (lon+75)*1.55*Math.cos(10.5*Math.PI/180), -(lat+10.9)*1.55 ];
function moVal(i){ const [c]=MOK[MOS.k]; let v=anual(i,c,MOS.y, MOS.k==="act"||MOS.k==="dfa"?mean:med); if(MOS.k==="dfa"&&fin(v)) v*=100; return v; }
function moScale(){ const [c]=MOK[MOS.k]; const all=[]; EMP.forEach((_,i)=>YEARS.forEach(y=>{ let v=anual(i,c,y, MOS.k==="act"||MOS.k==="dfa"?mean:med); if(MOS.k==="dfa"&&fin(v)) v*=100; if(fin(v)) all.push(Math.abs(v)); })); all.sort((a,b)=>a-b); return all[Math.floor(all.length*.96)]||1; }
function moInit(){
  const host=$("mont");
  if(!HAS3D){ MO=mo2d(host); return; }
  const S=makeStage(host,40); const far=host.clientWidth<600?1.5:1; S.camera.position.set(3*far,17*far,19*far);
  const ctl=new THREE.OrbitControls(S.camera,S.renderer.domElement); ctl.enableDamping=true; ctl.autoRotate=!REDUCED; ctl.autoRotateSpeed=.55; ctl.maxPolarAngle=1.35; ctl.minDistance=10; ctl.maxDistance=70; ctl.target.set(0,2,0);
  S.renderer.domElement.addEventListener("pointerdown",()=>ctl.autoRotate=false);
  S.scene.add(new THREE.AmbientLight(0xffffff,.55)); const dl=new THREE.DirectionalLight(0xffffff,.85); dl.position.set(10,30,14); S.scene.add(dl); const pl=new THREE.PointLight(0xff6fae,.8,80); pl.position.set(-14,10,-10); S.scene.add(pl);
  const shape=new THREE.Shape(); PERU.forEach((p,i)=>{ const [x,z]=G3(p[0],p[1]); i?shape.lineTo(x,-z):shape.moveTo(x,-z); });
  const land=new THREE.Mesh(new THREE.ShapeGeometry(shape), new THREE.MeshStandardMaterial({color:0x2a2160,roughness:.9,metalness:.1,transparent:true,opacity:.95})); land.rotation.x=-Math.PI/2; S.scene.add(land);
  const pts=PERU.map(p=>{ const [x,z]=G3(p[0],p[1]); return new THREE.Vector3(x,.03,z); }); pts.push(pts[0].clone());
  S.scene.add(new THREE.Line(new THREE.BufferGeometry().setFromPoints(pts), new THREE.LineBasicMaterial({color:0xa98bff})));
  const grid=new THREE.GridHelper(70,35,0x3a2f70,0x1e1842); grid.position.y=-.02; S.scene.add(grid);
  // océano: puntos tenues
  const og=new THREE.BufferGeometry(), op=[]; for(let k=0;k<900;k++){ op.push((Math.random()-.5)*70,-.01,(Math.random()-.5)*70); } og.setAttribute("position",new THREE.Float32BufferAttribute(op,3));
  S.scene.add(new THREE.Points(og,new THREE.PointsMaterial({color:0x6cc6ff,size:.08,transparent:true,opacity:.5})));
  // arcos de luz hacia el Callao (estilo mapa de rutas)
  const [cx0,cz0]=G3(-77.15,-12.05), arcs=[];
  EMP.forEach((e,i)=>{ const [x,z]=G3(e.lon,e.lat), d=Math.hypot(x-cx0,z-cz0); if(d<.5) return; const cv=new THREE.QuadraticBezierCurve3(new THREE.Vector3(x,.05,z),new THREE.Vector3((x+cx0)/2,1.2+d*.45,(z+cz0)/2),new THREE.Vector3(cx0,.05,cz0));
    const pts=cv.getPoints(48), g=new THREE.BufferGeometry().setFromPoints(pts), cl=[]; pts.forEach((_,k)=>{ const c=new THREE.Color("#ff6fae").lerp(new THREE.Color("#ffab6b"),k/48); cl.push(c.r,c.g,c.b); }); g.setAttribute("color",new THREE.Float32BufferAttribute(cl,3));
    S.scene.add(new THREE.Line(g,new THREE.LineBasicMaterial({vertexColors:true,transparent:true,opacity:.55,blending:THREE.AdditiveBlending,depthWrite:false})));
    const sp=new THREE.Mesh(new THREE.SphereGeometry(.12,10,8),new THREE.MeshBasicMaterial({color:0xffe2b8,transparent:true,opacity:.95,blending:THREE.AdditiveBlending})); S.scene.add(sp); arcs.push({cv,sp,o:i/EMP.length}); });
  const port=new THREE.Mesh(new THREE.SphereGeometry(.35,16,12),new THREE.MeshBasicMaterial({color:0xffab6b})); port.position.set(cx0,.1,cz0); S.scene.add(port);
  const pl2=document.createElement("div"); pl2.className="lbl"; pl2.style.color="#ffab6b"; pl2.textContent="CALLAO"; host.appendChild(pl2);
  const box=new THREE.BoxGeometry(.85,1,.85); box.translate(0,.5,0);
  const cols=EMP.map((e,i)=>{ const m=new THREE.Mesh(box,new THREE.MeshStandardMaterial({color:col3(GCOL[e.grupo]),emissive:col3(GCOL[e.grupo]),emissiveIntensity:.25,roughness:.35,metalness:.3})); const [x,z]=G3(e.lon,e.lat); m.position.set(x,0,z); m.scale.y=.01; S.scene.add(m);
    const ring=new THREE.Mesh(new THREE.RingGeometry(.55,.75,24),new THREE.MeshBasicMaterial({color:col3(GCOL[e.grupo]),transparent:true,opacity:.6,side:THREE.DoubleSide})); ring.rotation.x=-Math.PI/2; ring.position.set(x,.04,z); S.scene.add(ring);
    const lb=document.createElement("div"); lb.className="lbl"; host.appendChild(lb); return {m,ring,lb,h:.01,to:.01,neg:false}; });
  const v3=new THREE.Vector3();
  S.tick=t=>{ ctl.update(); const W=host.clientWidth,H=host.clientHeight;
    arcs.forEach(a=>{ const k=((t/4200)+a.o)%1; a.sp.position.copy(a.cv.getPoint(k)); a.sp.scale.setScalar(.6+Math.sin(k*Math.PI)); });
    v3.set(cx0,.6,cz0).project(S.camera); pl2.style.left=((v3.x+1)/2*W)+"px"; pl2.style.top=((1-v3.y)/2*H)+"px";
    cols.forEach((c,i)=>{ c.h+= (c.to-c.h)*.08; c.m.scale.y=Math.max(.01,c.h); c.ring.scale.setScalar(1+.15*Math.sin(t/400+i));
      v3.set(c.m.position.x,c.h+.4,c.m.position.z).project(S.camera); const vis=v3.z<1; c.lb.style.display=vis?"block":"none"; c.lb.style.left=((v3.x+1)/2*W)+"px"; c.lb.style.top=((1-v3.y)/2*H)+"px"; }); };
  MO={S,cols};
}
function moUpdate(){
  $("montY").textContent=MOS.y; $("moYv").textContent=MOS.y; $("moYear").value=MOS.y;
  if(!MO) return; const sc=moScale(), [,lab,dec,suf]=MOK[MOS.k];
  const vals=EMP.map((_,i)=>moVal(i)); const rank=vals.map((v,i)=>[fin(v)?Math.abs(v):-1,i]).sort((a,b)=>b[0]-a[0]).map(p=>p[1]);
  MO.cols.forEach((c,i)=>{ const v=vals[i]; c.to= fin(v)? clamp(Math.abs(v)/sc,0,1.25)*11 : .01; const neg=fin(v)&&v<0;
    c.m.material.color.set(neg?"#ff6b81":GCOL[EMP[i].grupo]); c.m.material.emissive.set(neg?"#ff6b81":GCOL[EMP[i].grupo]); c.m.visible=fin(v); c.ring.material.opacity=fin(v)?.6:.15;
    const r=rank.indexOf(i); c.lb.style.opacity= !fin(v)||r>=7? 0 : 1; c.lb.style.fontSize="12px";
    c.lb.innerHTML= fin(v)? `${esc(NICK(EMP[i].nombre))} <span style="color:${neg?"#ff9aa8":"#ffd1e6"}">${f(v,dec)}${suf}</span>` : ""; });
}
document.querySelectorAll("[data-mi]").forEach(b=>b.onclick=()=>{ MOS.k=b.dataset.mi; document.querySelectorAll("[data-mi]").forEach(x=>x.classList.toggle("on",x===b)); moUpdate(); });
$("moYear").oninput=e=>{ MOS.y=+e.target.value; moUpdate(); };
function moStop(){ clearInterval(MOS.play); MOS.play=null; $("moPlay").textContent="▶"; }
$("moPlay").onclick=()=>{ if(MOS.play){ moStop(); return; } if(MOS.y>=Y1) MOS.y=Y0-1; $("moPlay").textContent="❚❚"; MOS.play=setInterval(()=>{ MOS.y++; if(MOS.y>=Y1){ MOS.y=Y1; moStop(); } moUpdate(); },850); };
let moReady=false;
ENTER["s-montanas"]=()=>{ if(!moReady){ moReady=true; moInit(); MOS.y=Y0; moUpdate(); setTimeout(()=>$("moPlay").click(),500); } };

// ================= 6 CARRERA DE BURBUJAS =================
const RA={t:Y0,play:null,last:0,el:null};
const RAD = EMP.map((_,i)=>{ const o={}; YEARS.forEach(y=>{ const x=anual(i,C.apa,y), v=anual(i,C.roe,y), a=anual(i,C.act,y,mean); if(fin(x)&&fin(v)) o[y]=[x,v,fin(a)?a:50]; }); return o; });
const RAX = (()=>{ const xs=[],ys=[],as=[]; RAD.forEach(o=>Object.values(o).forEach(p=>{xs.push(p[0]);ys.push(p[1]);as.push(p[2]);})); const q=(a,k)=>{const s=a.slice().sort((x,y)=>x-y); return s[Math.floor((s.length-1)*k)];}; return {x1:Math.min(3,q(xs,.97)), y0:Math.min(-10,q(ys,.02)), y1:q(ys,.98), a1:Math.max(...as)}; })();
$("raceLeg").innerHTML=Object.entries(GCOL).map(([g,c])=>`<span><i style="background:${c}"></i>${esc(g)}</span>`).join("");
function raBuild(){
  const el=$("race"), W=el.clientWidth, H=Math.max(380,el.clientHeight); if(W<60) return;
  const m={l:46,r:16,t:16,b:38}, X=v=>m.l+clamp(v,0,RAX.x1)/RAX.x1*(W-m.l-m.r), Y=v=>m.t+(RAX.y1-clamp(v,RAX.y0,RAX.y1))/(RAX.y1-RAX.y0)*(H-m.t-m.b);
  let g=`<text class="rwm" x="${W-m.r-8}" y="${H-m.b-14}" text-anchor="end" style="font:600 ${Math.min(120,W/5)}px Unbounded;fill:rgba(169,139,255,.14)">${Math.floor(RA.t)}</text>`;
  for(let v=Math.ceil(RAX.y0/10)*10; v<=RAX.y1; v+=10) g+=`<line x1="${m.l}" x2="${W-m.r}" y1="${Y(v)}" y2="${Y(v)}" stroke="${v===0?"#7e74a8":"#2f2757"}"/><text x="${m.l-6}" y="${Y(v)+4}" text-anchor="end">${v}</text>`;
  for(let v=0; v<=RAX.x1+1e-9; v+=.5) g+=`<line x1="${X(v)}" x2="${X(v)}" y1="${m.t}" y2="${H-m.b}" stroke="#211b44"/><text x="${X(v)}" y="${H-m.b+16}" text-anchor="middle">${f(v,1)}</text>`;
  g+=`<text x="${(W+m.l)/2}" y="${H-4}" text-anchor="middle">Pasivo / patrimonio (veces) →</text><text x="12" y="${m.t+4}" transform="rotate(-90 12 ${m.t+4})" text-anchor="end">ROE trimestral, % →</text>`;
  g+=`<defs><filter id="glw" x="-50%" y="-50%" width="200%" height="200%"><feGaussianBlur stdDeviation="4" result="b"/><feMerge><feMergeNode in="b"/><feMergeNode in="SourceGraphic"/></feMerge></filter></defs>`; g+=`<g class="bub" filter="url(#glw)">${EMP.map((e,i)=>`<g data-i="${i}"><circle fill="${GCOL[e.grupo]}" fill-opacity=".72" stroke="#fff" stroke-opacity=".6"/><text text-anchor="middle" style="font-weight:800;fill:#fff;paint-order:stroke;stroke:#0d0a1c;stroke-width:3px"></text></g>`).join("")}</g>`;
  el.innerHTML=`<svg style="height:${H}px">${g}</svg>`; RA.geo={X,Y,W,H}; raFrame();
  el.querySelectorAll(".bub g").forEach(n=>{ n.style.cursor="pointer"; n.onclick=()=>{ selFirm(+n.dataset.i,false); goTo(SCENES.findIndex(s=>s.id==="s-atlas")); }; });
}
function raAt(i,t){ const o=RAD[i], y0=Math.floor(t), y1=y0+1, k=t-y0, a=o[y0], b=o[y1]; if(a&&b) return [lerp(a[0],b[0],k),lerp(a[1],b[1],k),lerp(a[2],b[2],k),1]; if(a) return [...a,1-k]; if(b) return [...b,k]; return null; }
function raFrame(){
  const el=$("race"); if(!RA.geo) return; const {X,Y}=RA.geo, t=RA.t; const sz=EMP.map((_,i)=>raAt(i,t));
  const top=sz.map((p,i)=>[p?p[2]:-1,i]).sort((a,b)=>b[0]-a[0]).slice(0,6).map(p=>p[1]);
  el.querySelectorAll(".bub g").forEach(n=>{ const i=+n.dataset.i, p=sz[i], c=n.firstChild, tx=n.lastChild; if(!p){ n.style.opacity=0; return; }
    const r=5+Math.sqrt(p[2]/RAX.a1)*34; n.style.opacity=p[3]; c.setAttribute("cx",X(p[0])); c.setAttribute("cy",Y(p[1])); c.setAttribute("r",r); c.setAttribute("fill", p[1]<0?"#ff6b81":GCOL[EMP[i].grupo]);
    tx.setAttribute("x",X(p[0])); tx.setAttribute("y",Y(p[1])-r-4); tx.textContent= top.includes(i)? NICK(EMP[i].nombre) : ""; });
  el.querySelector(".rwm").textContent=Math.floor(t); $("raYear").value=t; raCu();
}
function raCu(){
  const el=$("raceCu"), W=el.clientWidth, H=Math.max(80,el.clientHeight); if(W<60) return; const mc=D.macro.filter(m=>fin(m[1])); const m={l:46,r:16,t:8,b:18};
  const lo=Math.min(...mc.map(p=>p[1])), hi=Math.max(...mc.map(p=>p[1])), X=y=>m.l+(y-Y0)/(Y1-Y0)*(W-m.l-m.r), Yv=v=>m.t+(hi-v)/(hi-lo)*(H-m.t-m.b);
  const t=clamp(RA.t,Y0,Y1), cu=(()=>{ const a=mc.find(p=>p[0]===Math.floor(t)), b=mc.find(p=>p[0]===Math.floor(t)+1); return a&&b? lerp(a[1],b[1],t-Math.floor(t)) : a? a[1] : null; })();
  const path=mc.map((p,i)=>(i?"L":"M")+X(p[0]).toFixed(1)+","+Yv(p[1]).toFixed(1)).join(" ");
  el.innerHTML=`<svg style="height:${H}px"><path d="${path} L${X(Y1)},${H-m.b} L${X(Y0)},${H-m.b}Z" fill="#f2a46b" opacity=".12"/><path d="${path}" fill="none" stroke="#f2a46b" stroke-width="2"/><line x1="${X(t)}" x2="${X(t)}" y1="${m.t}" y2="${H-m.b}" stroke="#fff" stroke-dasharray="2 3"/>${fin(cu)?`<circle cx="${X(t)}" cy="${Yv(cu)}" r="4" fill="#fff"/><text x="${X(t)+(X(t)>W*.7?-8:8)}" y="${Yv(cu)-6}" text-anchor="${X(t)>W*.7?"end":"start"}" class="lab">Cobre US$ ${f(cu,2)}/lb</text>`:""}<text x="${m.l-6}" y="${m.t+10}" text-anchor="end">${f(hi,1)}</text><text x="${m.l-6}" y="${H-m.b}" text-anchor="end">${f(lo,1)}</text><text x="${X(Y0)}" y="${H-3}">${Y0}</text><text x="${X(Y1)}" y="${H-3}" text-anchor="end">${Y1}</text></svg>`;
}
$("race")._draw=raBuild; $("raceCu")._draw=raCu;
function raStop(){ RA.play=null; $("raPlay").textContent="▶"; }
function raLoop(ts){ if(!RA.play) return; const dt=RA.last? (ts-RA.last)/1000 : 0; RA.last=ts; RA.t+=dt/1.05; if(RA.t>=Y1){ RA.t=Y1; raFrame(); raStop(); return; } raFrame(); requestAnimationFrame(raLoop); }
$("raPlay").onclick=()=>{ if(RA.play){ raStop(); return; } if(RA.t>=Y1) RA.t=Y0; RA.play=true; RA.last=0; $("raPlay").textContent="❚❚"; requestAnimationFrame(raLoop); };
$("raYear").oninput=e=>{ raStop(); RA.t=+e.target.value; raFrame(); };
let raReady=false;
ENTER["s-carrera"]=()=>{ if(!raReady){ raReady=true; raBuild(); } if(!REDUCED&&!RA.play){ RA.t=Y0; raFrame(); setTimeout(()=>{ if(!RA.play) $("raPlay").click(); },400); } else raFrame(); };

// ================= 7 DUPONT =================
const fillEmp = (sel,panel,def) => { sel.innerHTML=(panel?'<option value="-1">Panel completo (17 mineras)</option>':"")+EMP.map((e,i)=>`<option value="${i}">${esc(e.nombre)}</option>`).join(""); sel.value=def; };
fillEmp($("duEmp"),true,-1);
$("duFig").style.minHeight="0"; $("duFig").classList.remove("fig"); $("duFig").innerHTML=["Margen neto, %","Rotación trimestral (ventas / activos)","Multiplicador (activos / patrimonio)"].map((t,i)=>`<div class="note" style="margin-top:${i?8:4}px">${t}</div><div class="fig" id="duF${i+1}" style="min-height:100px"></div>`).join("");
function dupont(){
  const e=+$("duEmp").value, s=e<0?PANEL:ST[e], nm=e<0?"Panel":NICK(EMP[e].nombre);
  $("duEq").innerHTML=[["Margen neto",s.mar,1," %"],["×","",0,""],["Rotación trimestral",s.rot,3,""],["×","",0,""],["Multiplicador",s.mul,2,"×"],["=","",0,""],["ROE trimestral",s.roe,1," %"]].map(k=>k[0].length===1?`<div style="align-self:center;text-align:center;font:600 22px Unbounded;color:var(--pink)">${k[0]}</div>`:`<div class="kpi"><div class="l">${k[0]}</div><div class="v">${f(k[1],k[2])}${k[3]}</div><div class="l">mediana 2000–2025</div></div>`).join("");
  $("duEq").style.gridTemplateColumns="repeat(auto-fit,minmax(min(100%,90px),1fr))";
  $("duTit").textContent=`Factores DuPont de ${e<0?"todo el panel":nm}, mediana anual`;
  $("duLeg").innerHTML=`<span><i style="background:#ff6fae"></i>${esc(nm)}</span>`+(e>=0?`<span><i style="background:#6b6394"></i>Panel</span>`:"");
  const ser=(k,c)=>{ const a=[{n:nm,d:serie(e,k),c,w:2.4,main:true,area:true}]; if(e>=0) a.unshift({n:"Panel",d:serie(-1,k),c:"#6b6394",w:1.4,lab:false}); return a; };
  lines($("duF1"),ser(C.mar,"#ff6fae"),{dec:1,vlab:"pico 2011",vline:2011}); lines($("duF2"),ser(C.rot,"#a98bff"),{dec:3,vline:2011}); lines($("duF3"),ser(C.mul,"#6cc6ff"),{dec:2,vline:2011});
}
$("duEmp").onchange=dupont;
function episodes(anim){
  const E=R.episodios||[]; const el=$("episodes"); if(!E.length){ el.innerHTML='<p class="note">Sin episodios.</p>'; return; }
  el.innerHTML=E.map((ep,j)=>`<div style="margin-bottom:14px"><div class="row" style="justify-content:space-between"><b>${ep.ini} → ${ep.fin}</b><span class="note">${ep.empresas} empresas · ${ep.ini===2011?"del pico al valle del cobre":"recuperación del ciclo"}</span></div><div class="fig" id="wf${j}" style="min-height:180px"></div></div>`).join("");
  E.forEach((ep,j)=>{ const host=$("wf"+j); const draw=(k)=>{ const W=host.clientWidth,H=host.clientHeight; if(W<60) return;
    const steps=[["ROE "+ep.ini,ep.roe0,"tot"],["Margen",ep.margen],["Rotación",ep.rotacion],["Multiplicador",ep.multiplicador],["ROE "+ep.fin,ep.roe1,"tot"]];
    const hi=Math.max(ep.roe0,ep.roe1,ep.roe0+Math.max(0,ep.margen))*1.12, m={l:8,r:8,t:18,b:30}, bw=(W-m.l-m.r)/5, Y=v=>m.t+(hi-v)/hi*(H-m.t-m.b);
    let acc=0, g=""; steps.forEach((s,i)=>{ const kk=clamp(k*5-i*.6,0,1), x=m.l+i*bw+bw*.18, w=bw*.64; let a,b,c;
      if(s[2]){ a=0; b=s[1]*ease(kk); acc=s[1]; c=i?"#6cc6ff":"#a98bff"; } else { a=acc; b=acc+s[1]*ease(kk); acc+=s[1]; c=s[1]<0?"#ff6b81":"#6fe3c1"; }
      const y1=Y(Math.max(a,b)), y2=Y(Math.min(a,b));
      g+=`<rect x="${x}" y="${y1}" width="${w}" height="${Math.max(1,y2-y1)}" rx="4" fill="${c}"/>`;
      if(i<4) g+=`<line x1="${x+w}" x2="${x+bw}" y1="${Y(acc)}" y2="${Y(acc)}" stroke="#7e74a8" stroke-dasharray="2 2"/>`;
      g+=`<text x="${x+w/2}" y="${y1-5}" text-anchor="middle" class="lab" opacity="${kk}">${s[2]?f(s[1],1):sg(s[1],1)}</text><text x="${x+w/2}" y="${H-10}" text-anchor="middle" style="font-size:${bw<70?10:12}px">${s[0]}</text>`; });
    host.innerHTML=`<svg>${g}</svg>`; };
    host._draw=()=>draw(1);
    if(anim&&!REDUCED){ const t0=performance.now(); const st=t=>{ const k=Math.min(1,(t-t0)/1800); draw(k); if(k<1) requestAnimationFrame(st); }; requestAnimationFrame(st); } else draw(1); });
}
let duReady=false;
ENTER["s-dupont"]=()=>{ duReady=true; dupont(); episodes(true); };

// ================= 8 LABORATORIO 3D =================
const LB3={mar:18,rot:.14,apa:.56,tar:8,apaS:.56}; let LAB=null;
const roeOf=(m,r,a)=>m*r*(1+a);
const gcHex=t=>{ const st=[[255,111,174],[169,139,255],[108,198,255]], u=clamp(t,0,1)*2, i=Math.min(1,Math.floor(u)), k=u-i; return "rgb("+st[i].map((c,j)=>Math.round(lerp(c,st[i+1][j],k))).join(",")+")"; };
const P11=y=>({mar:anual(-1,C.mar,y),rot:anual(-1,C.rot,y),apa:anual(-1,C.apa,y)});
const LPRE=[["Panel 2000–2025",{mar:PANEL.mar,rot:PANEL.rot,apa:PANEL.apa}],["Pico 2011",P11(2011)],["Valle 2016",P11(2016)],["Cerro Verde",{mar:ST[0].mar,rot:ST[0].rot,apa:ST[0].apa}],["Más deuda (+1×)",null]];
$("labPre").innerHTML=LPRE.map((p,i)=>`<button class="chip" data-lp="${i}">${esc(p[0])}</button>`).join("");
$("labPre").querySelectorAll("button").forEach(b=>b.onclick=()=>{ const p=LPRE[+b.dataset.lp]; if(p[1]) Object.assign(LB3,{mar:clamp(+p[1].mar,-20,60),rot:clamp(+p[1].rot,.02,.4),apa:clamp(+p[1].apa,0,3)}); else LB3.apa=clamp(LB3.apa+1,0,3); $("labPre").querySelectorAll("button").forEach(x=>x.classList.toggle("on",x===b)); labSync(true); });
const MX=v=>(v+20)/80*20-10, RZ=v=>7-(v-.02)/.38*14, ZK=.22;
function labInit(){
  const host=$("lab3d"); if(!HAS3D){ LAB=lab2d(host); return; }
  const S=makeStage(host,42); const far=host.clientWidth<600?1.45:1; S.camera.position.set(-17*far,15*far,19*far);
  const ctl=new THREE.OrbitControls(S.camera,S.renderer.domElement); ctl.enableDamping=true; ctl.autoRotate=!REDUCED; ctl.autoRotateSpeed=.4; ctl.target.set(0,3,0); ctl.maxPolarAngle=1.45; ctl.minDistance=12; ctl.maxDistance=60;
  S.renderer.domElement.addEventListener("pointerdown",()=>ctl.autoRotate=false);
  const geo=new THREE.PlaneGeometry(20,14,48,34); geo.rotateX(-Math.PI/2); const n=geo.attributes.position.count; geo.setAttribute("color",new THREE.Float32BufferAttribute(new Float32Array(n*3),3));
  const surf=new THREE.Mesh(geo,new THREE.MeshBasicMaterial({vertexColors:true,side:THREE.DoubleSide,transparent:true,opacity:.82})); S.scene.add(surf);
  const wire=new THREE.Mesh(geo,new THREE.MeshBasicMaterial({color:0xffffff,wireframe:true,transparent:true,opacity:.08})); S.scene.add(wire);
  const grid=new THREE.GridHelper(20,10,0x3a2f70,0x241d4c); S.scene.add(grid);
  const zero=new THREE.Mesh(new THREE.PlaneGeometry(20,14),new THREE.MeshBasicMaterial({color:0xffffff,transparent:true,opacity:.04,side:THREE.DoubleSide})); zero.rotation.x=-Math.PI/2; S.scene.add(zero);
  const tar=new THREE.Mesh(new THREE.PlaneGeometry(20,14),new THREE.MeshBasicMaterial({color:0x6cc6ff,transparent:true,opacity:.16,side:THREE.DoubleSide,depthWrite:false})); tar.rotation.x=-Math.PI/2; S.scene.add(tar);
  const ball=new THREE.Mesh(new THREE.SphereGeometry(.42,24,18),new THREE.MeshBasicMaterial({color:0xff6fae})); S.scene.add(ball);
  const halo=new THREE.Mesh(new THREE.SphereGeometry(.8,24,18),new THREE.MeshBasicMaterial({color:0xff6fae,transparent:true,opacity:.25})); S.scene.add(halo);
  const stem=new THREE.Line(new THREE.BufferGeometry().setFromPoints([new THREE.Vector3(),new THREE.Vector3()]),new THREE.LineDashedMaterial({color:0xff6fae,dashSize:.3,gapSize:.2})); S.scene.add(stem);
  const L=(txt,x,y,z)=>{ const d=document.createElement("div"); d.className="lbl"; d.style.color="#cfc6f2"; d.textContent=txt; host.appendChild(d); return {d,p:new THREE.Vector3(x,y,z)}; };
  const labs=[L("Margen −20 %",-10,0,7.8),L("Margen 60 %",10,0,7.8),L("Rotación 0,02",11.5,0,7),L("Rotación 0,40",11.5,0,-7),L("ROE ↑",-10,9,-7)];
  const v3=new THREE.Vector3();
  S.tick=t=>{ ctl.update(); LB3.apaS+=(LB3.apa-LB3.apaS)*.1; if(Math.abs(LB3.apa-LB3.apaS)>1e-4||!LAB.built) labSurf(); halo.scale.setScalar(1+.25*Math.sin(t/300)); const W=host.clientWidth,H=host.clientHeight;
    LAB.ball.position.lerp(LAB.goal,.12); halo.position.copy(LAB.ball.position); const sp=stem.geometry.attributes.position; sp.setXYZ(0,LAB.ball.position.x,0,LAB.ball.position.z); sp.setXYZ(1,LAB.ball.position.x,LAB.ball.position.y,LAB.ball.position.z); sp.needsUpdate=true; stem.computeLineDistances();
    labs.forEach(l=>{ v3.copy(l.p).project(S.camera); l.d.style.left=((v3.x+1)/2*W)+"px"; l.d.style.top=((1-v3.y)/2*H)+"px"; l.d.style.display=v3.z<1?"block":"none"; }); };
  LAB={S,geo,tar,ball,goal:new THREE.Vector3(),built:false};
}
function labSurf(){ const g=LAB.geo, p=g.attributes.position, c=g.attributes.color, a=LB3.apaS; for(let i=0;i<p.count;i++){ const x=p.getX(i), z=p.getZ(i), m=(x+10)/20*80-20, r=.02+(7-z)/14*.38, v=roeOf(m,r,a); p.setY(i,clamp(v,-12,45)*ZK); const k=gradColor(clamp((v+5)/40,0,1)); if(v<0) k.set("#ff6b81"); c.setXYZ(i,k.r,k.g,k.b); } p.needsUpdate=true; c.needsUpdate=true; LAB.built=true; }
function gauge(v,tar){
  const el=$("lGauge"), W=el.clientWidth, H=Math.max(110,el.clientHeight); if(W<60) return; const cx=W/2, cy=H-12, R0=Math.min(W/2-20,H-24), lo=-10, hi=30;
  const A=x=>Math.PI*(1-(clamp(x,lo,hi)-lo)/(hi-lo)), P=(x,r)=>[cx+r*Math.cos(A(x)),cy-r*Math.sin(A(x))];
  let g=""; for(let x=lo;x<hi;x+=1){ const [x1,y1]=P(x,R0), [x2,y2]=P(x+1,R0); g+=`<path d="M${x1},${y1} A${R0},${R0} 0 0 1 ${x2},${y2}" stroke="${x<0?"#ff6b81":gcHex(x/30)}" stroke-width="12" fill="none"/>`; }
  [lo,0,10,20,hi].forEach(x=>{ const [tx,ty]=P(x,R0+14); g+=`<text x="${tx}" y="${ty+4}" text-anchor="middle">${x}</text>`; });
  const [mx,my]=P(tar,R0-14), [mx2,my2]=P(tar,R0+8); g+=`<line x1="${mx}" y1="${my}" x2="${mx2}" y2="${my2}" stroke="#6cc6ff" stroke-width="3"/>`;
  const deg=(1-(clamp(v,lo,hi)-lo)/(hi-lo))*180;
  el.innerHTML=`<svg style="height:${H}px">${g}<g style="transform-origin:${cx}px ${cy}px;transform:rotate(${-(180-(el._deg??deg))}deg);transition:transform .7s cubic-bezier(.3,1.4,.4,1)" class="nd"><line x1="${cx}" y1="${cy}" x2="${cx+R0-20}" y2="${cy}" stroke="#fff" stroke-width="3" stroke-linecap="round"/></g><circle cx="${cx}" cy="${cy}" r="6" fill="#ff6fae"/></svg>`;
  requestAnimationFrame(()=>{ const n=el.querySelector(".nd"); if(n) n.style.transform=`rotate(${-(180-deg)}deg)`; }); el._deg=deg; el._v=[v,tar];
}
$("lGauge")._draw=()=>{ const v=$("lGauge")._v; if(v) gauge(v[0],v[1]); };
function labSync(fromPreset){
  if(fromPreset){ $("lMar").value=LB3.mar; $("lRot").value=LB3.rot; $("lApa").value=LB3.apa; }
  LB3.mar=+$("lMar").value; LB3.rot=+$("lRot").value; LB3.apa=+$("lApa").value; LB3.tar=+$("lTar").value;
  $("lMarV").textContent=f(LB3.mar,1)+" %"; $("lRotV").textContent=f(LB3.rot,3); $("lApaV").textContent=f(LB3.apa,2)+"×  · multiplicador "+f(1+LB3.apa,2); $("lTarV").textContent=f(LB3.tar,1)+" %";
  const v=roeOf(LB3.mar,LB3.rot,LB3.apa); const el=$("lRoe"); el.textContent=f(v,1)+" %"; el.style.color=v<0?"var(--neg)":v>=LB3.tar?"var(--mint)":"#fff";
  const need=LB3.tar/(LB3.rot*(1+LB3.apa));
  $("lMsg").textContent= v>=LB3.tar? `Supera tu meta por ${f(v-LB3.tar,1)} p.p.` : `Faltan ${f(LB3.tar-v,1)} p.p.: con esta rotación y deuda necesitarías un margen de ${f(need,1)} %.`;
  gauge(v,LB3.tar);
  if(LAB){ LAB.goal.set(MX(LB3.mar), clamp(v,-12,45)*ZK+.45, RZ(LB3.rot)); LAB.tar.position.y=LB3.tar*ZK; }
}
["lMar","lRot","lApa","lTar"].forEach(id=>$(id).oninput=()=>{ $("labPre").querySelectorAll("button").forEach(x=>x.classList.remove("on")); labSync(false); });
let labReady=false;
ENTER["s-lab"]=()=>{ if(!labReady){ labReady=true; labInit(); Object.assign(LB3,{mar:clamp(PANEL.mar,-20,60),rot:clamp(PANEL.rot,.02,.4),apa:clamp(PANEL.apa,0,3)}); LB3.apaS=LB3.apa; labSync(true); if(LAB) LAB.ball.position.copy(LAB.goal); } };

// ================= 9 ESCENARIOS =================
const BB={cu:R.base.ln_cobre.b, apa:R.base.apalancamiento_w.b, act:R.base.ln_activos.b, fx:R.base.tipo_cambio.b};
fillEmp($("esEmp"),false,0);
const EPRE=[["Superciclo: cobre +40 %",{eCu:40,eApa:0,eAct:0,eFx:0}],["Crisis: cobre −35 %",{eCu:-35,eApa:0,eAct:0,eFx:.3}],["Más deuda: +1×",{eCu:0,eApa:1,eAct:0,eFx:0}],["Expansión: activos +30 %",{eCu:0,eApa:.4,eAct:30,eFx:0}],["Sin cambios",{eCu:0,eApa:0,eAct:0,eFx:0}]];
$("esPre").innerHTML=EPRE.map((p,i)=>`<button class="chip" data-ep="${i}">${esc(p[0])}</button>`).join("");
$("esPre").querySelectorAll("button").forEach(b=>b.onclick=()=>{ const p=EPRE[+b.dataset.ep][1]; Object.entries(p).forEach(([k,v])=>$(k).value=v); $("esPre").querySelectorAll("button").forEach(x=>x.classList.toggle("on",x===b)); escen(); });
function lastYear(e){ const ys=Object.keys(BY[e]||{}).map(Number); return Math.max(...ys); }
function escen(){
  const e=+$("esEmp").value, cu=+$("eCu").value, da=+$("eApa").value, ac=+$("eAct").value, fx=+$("eFx").value, bcu=betaCu(e);
  $("eCuV").textContent=sg(cu,0)+" %"; $("eApaV").textContent=sg(da,2)+"×"; $("eActV").textContent=sg(ac,0)+" %"; $("eFxV").textContent=sg(fx,2)+" S/";
  const parts=[["Cobre",bcu*Math.log(1+cu/100)],["Pasivo/patrimonio",BB.apa*da],["Activos",BB.act*Math.log(1+ac/100)],["Tipo de cambio",BB.fx*fx]], dR=parts.reduce((s,p)=>s+p[1],0), base=lastRoe(e), nw=base+dR;
  $("esK").innerHTML=[["ROE base",f(base,1)+" %","mediana de sus últimos 8 trimestres"],["Cambio",`<span style="color:${dR<0?"var(--neg)":"var(--mint)"}">${sg(dR,2)} p.p.</span>`,"suma de los aportes"],["ROE del escenario",`<span style="color:${nw<0?"var(--neg)":"#fff"}">${f(nw,1)} %</span>`,"trimestral"],["β del cobre usado",f(bcu,2),"grupo "+EMP[e].grupo]].map(k=>`<div class="kpi"><div class="l">${k[0]}</div><div class="v">${k[1]}</div><div class="l">${esc(k[2])}</div></div>`).join("");
  const mx=Math.max(1,...parts.map(p=>Math.abs(p[1])));
  if(!$("esC").children.length) $("esC").innerHTML=parts.map(p=>`<div class="r"><span>${p[0]}</span><div class="tr"><span></span></div><b class="n"></b></div>`).join("");
  [...$("esC").children].forEach((r,i)=>{ const v=parts[i][1], w=Math.abs(v)/mx*50, s=r.querySelector(".tr span"); s.style.left=(v<0?50-w:50)+"%"; s.style.width=w+"%"; s.style.background=v<0?"#ff6b81":"linear-gradient(90deg,#a98bff,#6fe3c1)"; r.querySelector(".n").textContent=sg(v,2); });
  const ly=lastYear(e), hist=serie(e,C.roe).filter(p=>p[0]<=ly), proj=[[ly,base]], flat=[[ly,base]];
  for(let y=ly+1;y<=2030;y++){ proj.push([y, base+dR*Math.min(1,(y-ly)/2)]); flat.push([y,base]); }
  $("esPT").textContent=`ROE de ${NICK(EMP[e].nombre)}: histórico y escenario ${ly+1}–2030`;
  lines($("esFig"),[{n:"Histórico",d:hist,c:"#a98bff",w:2,area:true,lab:false},{n:"Sin cambios",d:flat,c:"#6b6394",w:1.5,dash:"4 4",lab:false},{n:"Escenario",d:proj,c:"#ff6fae",w:3,main:true}],{dec:1,zero:true,vline:ly,vlab:ly<2025?`último dato ${ly} (retirada)`:"proyección →"});
}
["eCu","eApa","eAct","eFx"].forEach(id=>$(id).oninput=()=>{ $("esPre").querySelectorAll("button").forEach(x=>x.classList.remove("on")); escen(); }); $("esEmp").onchange=escen;
let esReady=false; ENTER["s-escenarios"]=()=>{ if(!esReady){ esReady=true; } escen(); };


// ================= cinta de cotizaciones (portada) =================
(()=>{ const it=EMP.map((e,i)=>{ const ly=lastYear(i), v=anual(i,C.roe,ly), p=anual(i,C.roe,ly-1), d=fin(v)&&fin(p)?v-p:null;
    return `<button data-tp="${i}" title="Ver ${esc(e.nombre)} en el atlas">${esc(NICK(e.nombre).toUpperCase())} <b>${f(v,1)} %</b>${fin(d)?`<span class="${d>=0?"up":"dn"}">${d>=0?"▲":"▼"} ${f(Math.abs(d),1)}</span>`:""}<span style="color:var(--mut)">${ly}</span></button>`; }).join("");
  const one=`<span class="tg">ROE TRIMESTRAL · MEDIANA ANUAL</span>${it}`; $("tape").firstChild.innerHTML=one+one;
  $("tape").querySelectorAll("[data-tp]").forEach(b=>b.onclick=()=>{ selFirm(+b.dataset.tp,false); goTo(SCENES.findIndex(s=>s.id==="s-atlas")); setTimeout(()=>selFirm(+b.dataset.tp,true),900); });
})();
// ================= 10 MONTE CARLO =================
const CUQ=(D.cuq||[]).filter(p=>fin(p[2])); // [año, trimestre, cobre, tc]
const cuRet=CUQ.slice(1).map((p,i)=>Math.log(p[2]/CUQ[i][2]));
const cuVol=(()=>{ const m=mean(cuRet)||0; return Math.sqrt(cuRet.reduce((s,x)=>s+(x-m)**2,0)/Math.max(1,cuRet.length-1))*2*100; })();
$("mVol").value=clamp(Math.round(cuVol),5,60);
fillEmp($("mcEmp"),false,0);
function mulberry(a){ return ()=>{ a|=0; a=a+0x6D2B79F5|0; let t=Math.imul(a^a>>>15,1|a); t=t+Math.imul(t^t>>>7,61|t)^t; return ((t^t>>>14)>>>0)/4294967296; }; }
const MC={};
function mcRun(){
  const vol=+$("mVol").value/100, dr=+$("mDr").value/100, N=+$("mN").value, seed=+$("mSeed").value, e=+$("mcEmp").value;
  $("mVolV").textContent=f(vol*100,0)+" %"+(Math.abs(vol*100-cuVol)<1?" (histórica)":""); $("mDrV").textContent=sg(dr*100,1)+" %"; $("mNV").textContent=f(N,0); $("mSeedV").textContent=seed;
  const rnd=mulberry(seed*7919), gs=()=>{ let u=0,v=0; while(!u) u=rnd(); while(!v) v=rnd(); return Math.sqrt(-2*Math.log(u))*Math.cos(2*Math.PI*v); };
  const S0=CUQ.length?CUQ[CUQ.length-1][2]:4, T=20, dt=.25, P=[];
  for(let n=0;n<N;n++){ const p=[S0]; let s=S0; for(let k=0;k<T;k++){ s*=Math.exp((dr-vol*vol/2)*dt+vol*Math.sqrt(dt)*gs()); p.push(s); } P.push(p); }
  const q=(a,k)=>{ const s=a.slice().sort((x,y)=>x-y); return s[Math.floor((s.length-1)*k)]; };
  const xs=[...Array(T+1)].map((_,k)=>2026+k*dt-dt), qs=xs.map((x,k)=>{ const col=P.map(p=>p[k]); return [q(col,.05),q(col,.25),q(col,.5),q(col,.75),q(col,.95)]; });
  const b=betaCu(e), base=lastRoe(e), roeT=P.map(p=>base+b*Math.log(p[T]/S0)), rq=xs.map((x,k)=>{ const col=P.map(p=>base+b*Math.log(p[k]/S0)); return [q(col,.05),q(col,.25),q(col,.5),q(col,.75),q(col,.95)]; });
  Object.assign(MC,{P,S0,xs,qs,roeT,rq,base,b,e});
  const pNeg=roeT.filter(v=>v<0).length/N*100, pUp=P.filter(p=>p[T]>S0).length/N*100;
  $("mcK").innerHTML=[["Cobre 2030, mediana","US$ "+f(qs[T][2],2)],["P(cobre sube)",f(pUp,0)+" %"],["ROE 2030, mediana",f(q(roeT,.5),1)+" %"],["P(ROE < 0)",f(pNeg,1)+" %"]].map(k=>`<div class="kpi"><div class="l">${k[0]}</div><div class="v">${k[1]}</div></div>`).join("");
  mcFan(true); mcHist(true);
  lines($("mcRoe"),[{n:"Mediana",d:xs.map((x,k)=>[x,rq[k][2]]),c:"#ff6fae",w:2.5,main:true},{n:"Base",d:xs.map(x=>[x,base]),c:"#6b6394",w:1.2,dash:"4 4",lab:false},{n:"P5",d:xs.map((x,k)=>[x,rq[k][0]]),c:"none",lab:false},{n:"P95",d:xs.map((x,k)=>[x,rq[k][4]]),c:"none",lab:false}],{dec:1,zero:true,bands:[{d:xs.map((x,k)=>[x,rq[k][0],rq[k][4]]),c:"#a98bff",o:.18},{d:xs.map((x,k)=>[x,rq[k][1],rq[k][3]]),c:"#ff6fae",o:.22}]});
  const V=R.mc_validacion||{};
  $("mcWarn").innerHTML=`<b>Léelo como ilustración, no como pronóstico.</b> Cada trayectoria es un movimiento browniano geométrico del cobre (trimestral, desde US$ ${f(S0,2)}/lb al cierre de ${CUQ.length?CUQ[CUQ.length-1][0]:2025}). El ROE implicado es el ROE base de ${esc(NICK(EMP[e].nombre))} (${f(base,1)} %) + β ${f(b,2)} × ln(cobre / cobre inicial); ignora deuda, tamaño y tipo de cambio. En la validación del artículo (tabla 25a) las bandas cubrieron el ${f(V.cob_cobre??100,0)} % del cobre observado pero solo el ${f(V.cob_roe??56.2,1)} % del ROE, por debajo del 80 % exigido, así que el modelo no se considera válido para proyectar el ROE.`;
}
function mcFan(anim){
  const el=$("mcFan"); if(!MC.P) return; const W=el.clientWidth, H=Math.max(260,el.clientHeight); if(W<60) return;
  const hist=CUQ.filter(p=>p[0]>=2016).map(p=>[p[0]+(p[1]-1)/4,p[2]]), m={l:44,r:58,t:14,b:26};
  const all=[...hist.map(p=>p[1]),...MC.qs.flatMap(r=>[r[0],r[4]])], lo=Math.min(...all)*.95, hi=Math.max(...all)*1.03, x0=hist.length?hist[0][0]:2016, x1=2030.75;
  const X=v=>m.l+(v-x0)/(x1-x0)*(W-m.l-m.r), Yv=v=>m.t+(hi-v)/(hi-lo)*(H-m.t-m.b);
  el.innerHTML=`<canvas width="${W*2}" height="${H*2}" style="width:${W}px;height:${H}px"></canvas>`; const cv=el.firstChild, g=cv.getContext("2d"); g.scale(2,2);
  const frame=k=>{ g.clearRect(0,0,W,H); g.font="11px Manrope,sans-serif"; g.fillStyle="#a9a1cc"; g.strokeStyle="#2f2757"; g.lineWidth=1;
    const gs_=(hi-lo)>6?1:.5; for(let v=Math.ceil(lo/gs_)*gs_;v<=hi;v+=gs_){ g.beginPath(); g.moveTo(m.l,Yv(v)); g.lineTo(W-m.r,Yv(v)); g.stroke(); g.textAlign="right"; g.fillText(f(v,1),m.l-6,Yv(v)+4); }
    g.textAlign="center"; for(let y=Math.ceil(x0);y<=2030;y+=2) g.fillText(y,X(y),H-8);
    g.strokeStyle="#6cc6ff"; g.setLineDash([3,4]); g.beginPath(); g.moveTo(X(2025.9),m.t); g.lineTo(X(2025.9),H-m.b); g.stroke(); g.setLineDash([]);
    const nk=Math.max(1,Math.round(k*(MC.xs.length-1)));
    const band=(a,b,c)=>{ g.fillStyle=c; g.beginPath(); for(let i=0;i<=nk;i++) g.lineTo(X(MC.xs[i]),Yv(MC.qs[i][a])); for(let i=nk;i>=0;i--) g.lineTo(X(MC.xs[i]),Yv(MC.qs[i][b])); g.closePath(); g.fill(); };
    band(0,4,"rgba(169,139,255,.18)"); band(1,3,"rgba(255,111,174,.22)");
    g.lineWidth=.7; MC.P.slice(0,60).forEach((p,j)=>{ g.strokeStyle=`hsla(${290+j%60},80%,75%,.22)`; g.beginPath(); for(let i=0;i<=nk;i++){ const xx=X(MC.xs[i]), yy=Yv(p[i]); i?g.lineTo(xx,yy):g.moveTo(xx,yy); } g.stroke(); });
    g.lineWidth=2.4; g.strokeStyle="#f2a46b"; g.beginPath(); hist.forEach((p,i)=>i?g.lineTo(X(p[0]),Yv(p[1])):g.moveTo(X(p[0]),Yv(p[1]))); g.stroke();
    g.strokeStyle="#ff6fae"; g.beginPath(); for(let i=0;i<=nk;i++){ const xx=X(MC.xs[i]), yy=Yv(MC.qs[i][2]); i?g.lineTo(xx,yy):g.moveTo(xx,yy); } g.stroke();
    if(k>=1){ g.fillStyle="#fff"; g.textAlign="left"; g.font="bold 12px Manrope,sans-serif"; g.fillText("US$ "+f(MC.qs[MC.qs.length-1][2],2),X(2030.75)+4,Yv(MC.qs[MC.qs.length-1][2])+4); g.font="11px Manrope,sans-serif"; g.fillStyle="#f2a46b"; g.fillText("histórico",X(x0)+4,m.t+10); }
  };
  if(anim&&!REDUCED){ const t0=performance.now(); const st=t=>{ const k=Math.min(1,(t-t0)/1600); frame(k); if(k<1) requestAnimationFrame(st); }; requestAnimationFrame(st); } else frame(1);
}
function mcHist(anim){
  const el=$("mcHist"); if(!MC.roeT) return; const W=el.clientWidth, H=Math.max(190,el.clientHeight); if(W<60) return; const v=MC.roeT.slice().sort((a,b)=>a-b);
  const lo=v[Math.floor(v.length*.01)], hi=v[Math.floor(v.length*.99)], nb=28, bw=(hi-lo)/nb||1, cnt=Array(nb).fill(0); v.forEach(x=>{ const i=Math.floor((x-lo)/bw); if(i>=0&&i<nb) cnt[i]++; });
  const mx=Math.max(...cnt), m={l:10,r:10,t:16,b:24}, X=x=>m.l+(x-lo)/(hi-lo)*(W-m.l-m.r), bh=c=>c/mx*(H-m.t-m.b);
  let g=cnt.map((c,i)=>{ const x=lo+i*bw; return `<rect class="hb" x="${X(x)+1}" width="${Math.max(1,X(x+bw)-X(x)-2)}" y="${H-m.b}" height="0" data-h="${bh(c)}" rx="2" fill="${x+bw/2<0?"#ff6b81":"#a98bff"}" style="transition:y .8s ${i*.025}s,height .8s ${i*.025}s"/>`; }).join("");
  if(lo<0&&hi>0) g+=`<line x1="${X(0)}" x2="${X(0)}" y1="${m.t-6}" y2="${H-m.b}" stroke="#fff" stroke-dasharray="2 3"/><text x="${X(0)+4}" y="${m.t}" class="lab">0 %</text>`;
  g+=`<text x="${m.l}" y="${H-6}">${f(lo,0)} %</text><text x="${W-m.r}" y="${H-6}" text-anchor="end">${f(hi,0)} %</text>`;
  el.innerHTML=`<svg style="height:${H}px">${g}</svg>`;
  const go=()=>el.querySelectorAll(".hb").forEach(r=>{ const h=+r.dataset.h; r.setAttribute("y",H-m.b-h); r.setAttribute("height",h); r.style.y=(H-m.b-h)+"px"; r.style.height=h+"px"; });
  if(anim&&!REDUCED) requestAnimationFrame(()=>requestAnimationFrame(go)); else { el.querySelectorAll(".hb").forEach(r=>r.style.transition="none"); go(); }
}
$("mcFan")._draw=()=>mcFan(false); $("mcHist")._draw=()=>mcHist(false);
["mVol","mDr","mN","mSeed"].forEach(id=>$(id).oninput=()=>{ clearTimeout(MC.tm); MC.tm=setTimeout(mcRun,120); }); $("mcEmp").onchange=mcRun; $("mGo").onclick=()=>{ $("mSeed").value=1+Math.floor(Math.random()*99); mcRun(); };
let mcReady=false; ENTER["s-proyeccion"]=()=>{ if(!mcReady){ mcReady=true; mcRun(); } else { mcFan(true); mcHist(true); } };

// ================= 11 PERFIL Y ESTRUCTURA =================
const RAX7=[["ROE","roe"],["Margen","mar"],["Rotación","rot"],["Multiplicador","mul"],["Pasivo/patr.","apa"],["Deuda fin.","dfa"],["Tamaño","act"]];
const rankN=(k,e)=>{ const v=ST.map(s=>s[k]).filter(fin).sort((a,b)=>a-b), x=ST[e][k]; if(!fin(x)||v.length<2) return .5; return v.indexOf(x)/(v.length-1); };
const PF={e:0,cur:RAX7.map(()=>.5)};
$("pfChips").innerHTML=EMP.map((e,i)=>`<button class="chip ${i===0?"on":""}" data-pf="${i}" style="font-size:12px">${esc(NICK(e.nombre))}</button>`).join("");
$("pfChips").querySelectorAll("button").forEach(b=>b.onclick=()=>pfSel(+b.dataset.pf));
function radarDraw(vals){
  const el=$("radar"), W=el.clientWidth, H=Math.max(340,el.clientHeight); if(W<60) return; const cx=W/2, cy=H/2+6, R0=Math.min(W/2-80,H/2-36), n=RAX7.length, P=(i,r)=>[cx+r*R0*Math.sin(i/n*2*Math.PI), cy-r*R0*Math.cos(i/n*2*Math.PI)];
  let g=""; [.25,.5,.75,1].forEach(r=>{ g+=`<polygon points="${RAX7.map((_,i)=>P(i,r).join(",")).join(" ")}" fill="none" stroke="${r===.5?"#6b6394":"#2f2757"}" ${r===.5?'stroke-dasharray="4 4"':""}/>`; });
  RAX7.forEach((a,i)=>{ const [x,y]=P(i,1), [lx,ly]=P(i,1.16); g+=`<line x1="${cx}" y1="${cy}" x2="${x}" y2="${y}" stroke="#2f2757"/><text x="${lx}" y="${ly+4}" text-anchor="${Math.abs(lx-cx)<8?"middle":lx>cx?"start":"end"}" class="lab">${a[0]}</text>`; });
  g+=`<polygon points="${vals.map((v,i)=>P(i,v).join(",")).join(" ")}" fill="url(#rg)" fill-opacity=".45" stroke="#ff6fae" stroke-width="2.4"/>`+vals.map((v,i)=>`<circle cx="${P(i,v)[0]}" cy="${P(i,v)[1]}" r="4" fill="#fff"/>`).join("");
  g+=`<text x="${cx+4}" y="${cy-R0*.5-4}" style="font-size:10px">panel</text>`;
  el.innerHTML=`<svg style="height:${H}px"><defs><radialGradient id="rg"><stop offset="0" stop-color="#a98bff"/><stop offset="1" stop-color="#ff6fae"/></radialGradient></defs>${g}</svg>`;
}
function pfSel(e){
  PF.e=e; $("pfChips").querySelectorAll("button").forEach(b=>b.classList.toggle("on",+b.dataset.pf===e)); const s=ST[e];
  $("pfT").innerHTML=`Radar DuPont · ${esc(EMP[e].nombre)} <span class="note" style="font-weight:400">ROE ${f(s.roe,1)} %, margen ${f(s.mar,1)} %, pasivo/patrimonio ${f(s.apa,2)}×</span>`;
  const to=RAX7.map(a=>rankN(a[1],e)), from=PF.cur.slice();
  if(REDUCED){ PF.cur=to; radarDraw(to); } else { const t0=performance.now(); const st=t=>{ const k=ease(Math.min(1,(t-t0)/700)); PF.cur=from.map((v,i)=>lerp(v,to[i],k)); radarDraw(PF.cur); if(k<1) requestAnimationFrame(st); }; requestAnimationFrame(st); }
  $("estr").querySelectorAll("[data-es]").forEach(r=>r.style.outline=+r.dataset.es===e?"1px solid var(--pink)":"none");
}
$("radar")._draw=()=>radarDraw(PF.cur);
function estr(){
  const d=EMP.map((e,i)=>{ const s=ST[i]; return {i,df:fin(s.dfa)?s.dfa*100:null,ps:fin(s.pa)&&fin(s.dfa)?(s.pa-s.dfa)*100:null,pt:fin(s.pa)?(1-s.pa)*100:null}; }).filter(p=>p.df!==null&&p.pt!==null).sort((a,b)=>b.df-a.df);
  $("estr").innerHTML=`<div class="legend" style="margin-bottom:8px"><span><i style="background:#ff6fae"></i>Deuda con costo</span><span><i style="background:#a98bff"></i>Pasivo sin costo</span><span><i style="background:#6fe3c1"></i>Patrimonio</span></div>`+d.map(p=>`<button data-es="${p.i}" style="display:grid;grid-template-columns:118px minmax(0,1fr);gap:8px;align-items:center;width:100%;background:none;border:0;border-radius:6px;padding:3px 2px;cursor:pointer;color:var(--ink);font-size:12px;text-align:left"><span style="overflow:hidden;text-overflow:ellipsis;white-space:nowrap">${esc(NICK(EMP[p.i].nombre))}</span><span style="display:flex;height:14px;border-radius:7px;overflow:hidden;background:#231c47"><i class="eb" data-w="${p.df}" style="background:#ff6fae;width:0;transition:width 1s" title="Deuda con costo ${f(p.df,1)} %"></i><i class="eb" data-w="${Math.max(0,p.ps)}" style="background:#a98bff;width:0;transition:width 1s .15s" title="Pasivo sin costo ${f(p.ps,1)} %"></i><i class="eb" data-w="${Math.max(0,p.pt)}" style="background:#6fe3c1;width:0;transition:width 1s .3s" title="Patrimonio ${f(p.pt,1)} %"></i></span></button>`).join("")+`<p class="note" style="margin-top:8px">Panel: la deuda financiera bajó de ${f(R.estructura.deuda_fin_ini,1)} % a ${f(R.estructura.deuda_fin_fin,1)} % de los activos entre 2000 y 2025.</p>`;
  $("estr").querySelectorAll("[data-es]").forEach(b=>b.onclick=()=>pfSel(+b.dataset.es));
  requestAnimationFrame(()=>requestAnimationFrame(()=>$("estr").querySelectorAll(".eb").forEach(i=>i.style.width=i.dataset.w+"%")));
}
let pfReady=false; ENTER["s-perfil"]=()=>{ if(!pfReady){ pfReady=true; } estr(); PF.cur=RAX7.map(()=>.5); pfSel(PF.e); };

// ================= 12 ANTECEDENTES =================
const AS={q:"",linea:""};
const norm=s=>String(s||"").toLowerCase().normalize("NFD").replace(/[̀-ͯ]/g,"");
const lineas_=[...new Set(ANT.map(p=>p.linea).filter(Boolean))];
function antecedentes(){
  const q=norm(AS.q).trim(), d=ANT.filter(p=>(!AS.linea||p.linea===AS.linea)&&(!q||q.split(/\s+/).every(w=>norm([p.titulo_es,p.titulo_en,p.autores,p.revista,p.metodo,p.contexto,p.linea,p.apa].join(" ")).includes(w))));
  $("antN").textContent=`${d.length} de ${ANT.length} estudios`;
  $("antL").innerHTML=[["","Todas las líneas"],...lineas_.map(l=>[l,l])].map(([v,t])=>`<button class="chip ${AS.linea===v?"on":""}" data-l="${esc(v)}">${esc(t)}</button>`).join("");
  $("antL").querySelectorAll("button").forEach(b=>b.onclick=()=>{ AS.linea=b.dataset.l; antecedentes(); });
  $("antG").innerHTML=d.length? d.map(p=>`<button class="acard" data-an="${p.n}">${p.portada_img?`<img src="${RS}${p.portada_img}" alt="" loading="lazy">`:""}<div class="b"><div class="k">ANTECEDENTE ${p.n}${p.linea?` · ${esc(p.linea)}`:""}</div><h4>${esc(p.titulo_es)}</h4><div class="m">${esc(p.autores||p.credito||"")}${p.revista?` · <i>${esc(p.revista)}</i>`:""}</div></div></button>`).join("") : '<p class="note">Ningún estudio coincide con la búsqueda.</p>';
  $("antG").querySelectorAll("[data-an]").forEach(b=>b.onclick=()=>antModal(+b.dataset.an));
}
function antModal(n){
  const p=ANT.find(a=>a.n===n); if(!p) return; const i=n-1, ix=ANT.indexOf(p);
  $("mBody").innerHTML=`<div class="kick" style="color:var(--pink)">ANTECEDENTE ${p.n}${p.linea?` · ${esc(p.linea)}`:""}</div><h3 style="font-size:22px;margin:6px 0">${esc(p.titulo_es)}</h3><p class="note" style="margin:0 0 12px"><i>${esc(p.titulo_en)}</i></p>
   <div class="mgrid"><div><dl class="ficha">${[["Autores",p.autores],["Revista",p.revista],["Contexto y muestra",p.contexto],["Periodo",p.periodo],["Método",p.metodo],["Hallazgo",p.hallazgo],["Aporte a este estudio",p.aporte]].filter(x=>x[1]).map(x=>`<dt>${x[0]}</dt><dd>${esc(x[1])}</dd>`).join("")}</dl>
   ${(p.secciones||[]).length?`<details class="dd" style="margin-top:14px"><summary>El póster por secciones</summary><div class="psec">${p.secciones.map(s=>`<h5>${esc(s.n)} ${esc(s.t)}</h5><p>${esc(s.txt)}</p>`).join("")}</div></details>`:""}
   <div class="callout" style="margin-top:14px"><b>Referencia APA</b><p style="font-family:Manrope,sans-serif;font-size:14px">${esc(p.apa)}</p></div>
   <div class="row">${p.doi?`<a class="lbtn pri" href="https://doi.org/${esc(p.doi)}" target="_blank" rel="noopener">DOI ↗</a>`:""}${PDF.posteres[i]?`<a class="lbtn" href="${PDF.posteres[i]}" target="_blank">Póster PDF</a>`:""}${PDF.en[i]?`<a class="lbtn" href="${PDF.en[i]}" target="_blank">Artículo original</a>`:""}${PDF.es[i]?`<a class="lbtn" href="${PDF.es[i]}" target="_blank">Versión en español</a>`:""}</div></div>
   <div>${p.poster_img?`<img src="${RS}${p.poster_img}" alt="Póster ${p.n}" data-lbk="posteres" data-i="${ix}">`:""}${p.cifras?`<p class="note" style="margin-top:8px">${esc(p.cifras)}</p>`:""}</div></div>`;
  modal.classList.add("on");
}
$("antQ").oninput=e=>{ AS.q=e.target.value; antecedentes(); };
antecedentes();

// ================= 13 ARTÍCULO =================
const SECS=[{t:"Resumen",resumen:true}, ...(ART.abstract?[{t:"Abstract",abs:true}]:[]), ...(ART.secciones||[])];
function artSec(i){
  const s=SECS[i]; $("toc").querySelectorAll("button").forEach((b,j)=>b.classList.toggle("on",j===i)); let h="";
  if(s.resumen){ h=`<div class="callout"><b>Pregunta de investigación</b><p>${esc(ART.pregunta||preg)}</p></div>${ART.objetivo?`<div class="callout" style="border-color:var(--sky)"><b style="color:var(--sky)">Objetivo general</b><p>${esc(ART.objetivo)}</p></div>`:""}${(ART.especificos||[]).length?`<h3>Objetivos específicos</h3><ol style="margin:0 0 14px;padding-left:20px;color:#e3ddf6">${ART.especificos.map(o=>`<li style="margin-bottom:6px">${esc(o)}</li>`).join("")}</ol>`:""}<h3>Resumen</h3><p>${esc(ART.resumen||"")}</p>${(ART.palabras_clave||[]).length?`<div class="row">${ART.palabras_clave.map(k=>`<span class="chip">${esc(k)}</span>`).join("")}</div>`:""}${ART.jel?`<p class="note" style="margin-top:8px">Clasificación JEL: ${esc(ART.jel)}</p>`:""}`; }
  else if(s.abs) h=`<h3>Abstract</h3><p lang="en">${esc(ART.abstract)}</p>`;
  else h=`<h3 style="margin-top:0;font-size:22px;color:#fff">${esc(s.t)}</h3>`+(s.subs||[]).map(u=>(u.t?`<h3>${esc(u.t)}</h3>`:"")+(u.p||[]).map(x=>`<p>${esc(x)}</p>`).join("")).join("");
  $("artText").innerHTML=h; $("artText").scrollTop=0;
}
$("toc").innerHTML=SECS.map((s,i)=>`<button>${esc(s.t.replace(/^\d+\.?\s*/,""))}</button>`).join("");
$("toc").querySelectorAll("button").forEach((b,i)=>b.onclick=()=>artSec(i)); artSec(0);
$("pages").innerHTML=(ART.paginas_img||[]).map((p,i)=>`<button data-lbk="articulo" data-i="${i}"><img src="${RS}${p}" alt="Página ${i+1}" loading="lazy"><span>Página ${i+1}</span></button>`).join("");

// ================= 14 PRODUCTOS =================
$("slides").innerHTML=(CON.beamer||[]).map((b,i)=>`<button data-lbk="beamer" data-i="${i}"><img src="${RS}${b.img}" alt="Diapositiva ${b.n}" loading="lazy"><span><b>${String(b.n).padStart(2,"0")}</b> ${esc(b.titulo)}</span></button>`).join("");
const bmStep=d=>{ const s=$("slides"), it=s.children[0]; if(!it) return; s.scrollBy({left:d*(it.offsetWidth+10),behavior:REDUCED?"auto":"smooth"}); };
$("bmPrev").onclick=()=>bmStep(-1); $("bmNext").onclick=()=>bmStep(1);
$("slides").tabIndex=0; $("slides").onkeydown=e=>{ if(e.key==="ArrowLeft"){ e.preventDefault(); bmStep(-1); } if(e.key==="ArrowRight"){ e.preventDefault(); bmStep(1); } };
if(CON.poster_img) $("posterImg").src=RS+CON.poster_img;
$("posters").innerHTML=ANT.map((p,i)=>`<button data-lbk="posteres" data-i="${i}"><img src="${RS}${p.poster_img}" alt="Póster ${p.n}" loading="lazy"><span>${p.n}. ${esc((p.autores||"").replace(/\s*\(.*$/,""))}</span></button>`).join("");

// ================= 15 FIGURAS Y TABLAS =================
const FT={v:"f",t:0};
$("figs").innerHTML=(A.figuras||[]).map((x,i)=>`<div class="figc"><button data-lbk="figuras" data-i="${i}"><img src="${esc(x.f)}" alt="${esc(x.k)}" loading="lazy"></button><div class="tx"><b>${esc(x.k).toUpperCase()}</b><span>${esc(x.t)}</span><div class="row"><a class="lbtn" href="${esc(x.f)}" target="_blank">PNG</a>${x.svg?`<a class="lbtn" href="${esc(x.svg)}" target="_blank">SVG</a>`:""}</div></div></div>`).join("");
function tabla(){
  const T=A.tablas||[]; $("tlist").innerHTML=T.map((t,i)=>`<button data-i="${i}" class="${i===FT.t?"on":""}"><small>${esc(t.k)}</small>${esc(t.t)}</button>`).join("");
  $("tlist").querySelectorAll("button").forEach(b=>b.onclick=()=>{ FT.t=+b.dataset.i; tabla(); if(innerWidth<900) $("tT").scrollIntoView({behavior:"smooth",block:"start"}); });
  const t=T[FT.t]; if(!t) return; $("tK").textContent=t.k.toUpperCase(); $("tT").textContent=t.t;
  $("tLinks").innerHTML=`<a class="lbtn" href="${esc(t.csv)}" target="_blank">CSV</a>${t.tex?`<a class="lbtn" href="${esc(t.tex)}" target="_blank">TEX</a>`:""}`;
  const num=v=>/^-?[\d.,]+(e-?\d+)?$/i.test(v);
  $("tBody").innerHTML=`<table><thead><tr>${t.cols.map(c=>`<th>${esc(c)}</th>`).join("")}</tr></thead><tbody>${t.rows.map(r=>`<tr>${r.map(v=>`<td class="${num(v)?"n":""}">${esc(v)}</td>`).join("")}</tr>`).join("")}</tbody></table><p class="note" style="margin-top:8px">${t.rows.length} filas · ${t.cols.length} columnas · salidas/${esc(decodeURIComponent(t.csv.split("/").pop()))}</p>`;
}
document.querySelectorAll("[data-ft]").forEach(b=>b.onclick=()=>{ FT.v=b.dataset.ft; document.querySelectorAll("[data-ft]").forEach(x=>x.classList.toggle("on",x===b)); $("vF").hidden=FT.v!=="f"; $("vT").hidden=FT.v!=="t"; if(FT.v==="t") tabla(); });

// ================= 16 CÓDIGO =================
const PASOS={
  "01_extraccion_api.py":["Extracción por API","BCRPData (cobre, oro y tipo de cambio) y Yahoo Finance (9 acciones).","datos_crudos/api_*.csv y .json"],
  "02_scraping_web.py":["Descarga de la SMV","Estados financieros trimestrales de 17 mineras, vigentes y retiradas; guarda cada página HTML.","datos_crudos/smv_html/"],
  "03_limpieza_datos.py":["Limpieza y panel","Une las fuentes, homologa cuentas pre y post NIIF, calcula DuPont y marca la calidad.","datos_procesados/datos_procesados_2024200493L.csv"],
  "04_analisis.py":["Análisis econométrico","Descriptivos, Shapley, efectos fijos con Driscoll-Kraay, Granger, robustez y Monte Carlo.","salidas/tabla01–28, figura01–15"],
  "05_dashboard.py":["Dashboard de consulta","El panel por pestañas con mapa, evolución, DuPont y estructura.","salidas/dashboard_apalancamiento.html"],
  "06_recursos_dashboard.py":["Recursos de las carpetas 1 y 2","Lee los PDF y los zips Typst: textos, miniaturas y LEEME.","salidas/dashboard_recursos/"],
  "07_presentacion.py":["Esta presentación","Une todo en una presentación interactiva con 3D, atlas satelital, simuladores y proyección.","salidas/Dashboard - Nils Georgia Chavez Vilchez.html"]
};
$("steps").innerHTML=(A.scripts||[]).filter(s=>PASOS[s.f]).map(s=>{ const p=PASOS[s.f]; return `<div class="step"><div class="n">${s.f.slice(0,2)}</div><h4>${esc(p[0])}</h4><p>${esc(p[1])}</p><p style="margin-top:6px">→ <code>${esc(p[2])}</code></p><a class="lbtn" ${s.u?`href="${s.u}" target="_blank"`:""} style="margin-top:10px">${esc(s.f)} · ${s.lineas} líneas</a></div>`; }).join("");
(()=>{ const T=A.tablas||[], tf=T.find(t=>/tabla26/.test(t.id)), ta=T.find(t=>/tabla05/.test(t.id));
  $("fuentes").innerHTML=tf? tf.rows.map(r=>`<div style="padding:10px 0;border-bottom:1px solid var(--line)"><b>${esc(r[0])}</b> <span class="ltag">${esc(r[1])}</span><div style="font-size:13px;margin-top:4px">${esc(r[2])}</div><div class="note">${esc(r[4]||"")}${r[5]?` · consulta: ${esc(r[5])}`:""}</div><a href="${esc(r[3])}" target="_blank" rel="noopener" style="font-size:12px;color:var(--sky);overflow-wrap:anywhere">${esc(r[3])}</a></div>`).join("") : "";
  $("audit").innerHTML=ta? `<table><tbody>${ta.rows.map(r=>`<tr><td>${esc(r[0])}</td><td class="n">${esc(r[1])}</td></tr>`).join("")}</tbody></table>` : "";
  const Z=CON.fuentes_typst||[], prin=Z.filter(z=>!/^Poster \d/.test(z.nombre)), post=Z.filter(z=>/^Poster \d/.test(z.nombre));
  const desc={"Articulo":"Plantilla elspub (Elsevier): main.typ arma el texto; cifras.typ y tablas.typ traen los números de la carpeta N.º 3.","Beamer":"Tema sleiden para Typst, diez diapositivas.","Póster":"Póster A0 listo para compilar en typst.app."};
  $("zips").innerHTML=prin.map(z=>`<div style="padding:10px 0;border-bottom:1px solid var(--line)"><div class="row" style="justify-content:space-between"><b>${esc(z.nombre==="Articulo"?"Artículo":z.nombre)}.zip</b><span class="note">${z.archivos} archivos · ${kb(z.kb)}</span></div><p class="note" style="margin:4px 0 6px">${esc(desc[z.nombre]||"")}</p><div class="row">${z.url?`<a class="lbtn pri" href="${z.url}">Descargar zip</a>`:""}</div>${z.leeme_html?`<details class="dd" style="margin-top:8px"><summary>LEEME</summary><div class="doc">${z.leeme_html}</div></details>`:""}${z.lista&&z.lista.length?`<details class="dd" style="margin-top:8px"><summary>Archivos del zip</summary><ul class="flist">${z.lista.map(n=>`<li><span>${esc(n.replace(/^[^/]*\//,""))}</span></li>`).join("")}</ul></details>`:""}</div>`).join("")
    +(post.length?`<details class="dd" style="margin-top:10px"><summary>${post.length} zips de los pósteres de antecedentes · ${kb(post.reduce((s,z)=>s+z.kb,0))}</summary><ul class="flist">${post.map(z=>{ const n=+z.nombre.replace(/\D/g,""), p=ANT.find(a=>a.n===n); return `<li><a ${z.url?`href="${z.url}"`:""}>${esc(z.nombre)}${p?` · ${esc((p.autores||"").replace(/\s*\(.*$/,""))}`:""}</a><span>${kb(z.kb)}</span></li>`; }).join("")}</ul></details>`:"");
  const DOCS=A.docs||{}; $("docReadme").innerHTML=DOCS["README.md"]||""; $("docDicc").innerHTML=DOCS["diccionario_variables.md"]||"";
  const inv=CON.inventario||[];
  $("inv").innerHTML=inv.map(c=>{ const gr={}; c.archivos.forEach(a=>{ const k=a.r.includes("/")?a.r.split("/")[0]:"(raíz)"; (gr[k]=gr[k]||[]).push(a); }); const tot=c.archivos.reduce((s,a)=>s+a.kb,0);
    return `<div class="panel"><div class="kick" style="margin:0">${esc(c.carpeta.split(" - ")[0])}</div><h3>${esc(c.carpeta.replace(/^Nº \d+ /,"").replace(/ - .*$/,""))}</h3><div class="big" style="font-size:34px;margin:6px 0">${c.archivos.length+(c.html_smv||0)}</div><div class="note">archivos · ${kb(tot)}${c.html_smv?` · incluye ${c.html_smv} páginas HTML de la SMV`:""}</div>`+Object.entries(gr).map(([g,as])=>`<details class="dd" style="margin-top:8px"><summary>${esc(g.replace(/ - Nils Georgia Chavez Vilchez$/,""))} (${as.length})</summary><ul class="flist">${as.map(a=>`<li><a ${a.u?`href="${a.u}" target="_blank"`:`title="No incluido en el sitio web"`}>${esc(a.r.slice(g==="(raíz)"?0:g.length+1).replace(/ - Nils Georgia Chavez Vilchez/g,""))}</a><span>${kb(a.kb)}</span></li>`).join("")}</ul></details>`).join("")+`</div>`; }).join("");
})();

// ================= 17 CIERRE =================
const CONC=[[SHM.v,1," %","de la varianza del ROE la explica el margen neto: la rentabilidad se gana en la operación (H3)"],[R.H2.b,2,"","puntos de ROE por cada unidad de ln(cobre): el ciclo del metal domina (H2, p < 0,001)"],[R.H1.b,2,"","β del pasivo/patrimonio: más deuda no eleva el ROE (H1, p = "+f(R.H1.p2,2)+")"],[R.H4.p*100,3," %","valor p de Granger ROE → deuda: las ganancias se usan para desendeudarse (H4)"]];
$("concl").innerHTML=CONC.map((s,i)=>`<div class="stat"><div class="v" data-i="${i}">0</div><div class="l">${esc(s[3])}</div></div>`).join("");
ENTER["s-cierre"]=()=>document.querySelectorAll("#concl .v").forEach(el=>{ const s=CONC[+el.dataset.i]; countUp(el,s[0],s[1],s[2]); });

// ================= redibujo al cambiar tamaño =================
const RO=new ResizeObserver(es=>es.forEach(en=>{ const el=en.target; clearTimeout(el._rt); el._rt=setTimeout(()=>el._draw&&el._draw(),120); }));
document.querySelectorAll(".fig,#mapaVec").forEach(el=>RO.observe(el));

// ================= RESPALDO SIN WebGL: motor 3D liviano en canvas 2D =================
function view2d(host,o){
  const cv=document.createElement("canvas"); cv.className="v2d"; cv.style.cssText="position:absolute;inset:0;width:100%;height:100%;display:block;touch-action:pan-y;cursor:grab"; host.prepend(cv);
  const st={cv,g:cv.getContext("2d"),yaw:o.yaw||0,pitch:o.pitch||.9,dist:o.dist||30,auto:!REDUCED&&o.auto!==false,tx:0,ty:o.ty||0,tz:0,W:1,H:1,draw:null};
  const size=()=>{ const d=Math.min(2,devicePixelRatio||1); st.W=Math.max(1,host.clientWidth); st.H=Math.max(1,host.clientHeight); cv.width=st.W*d; cv.height=st.H*d; st.g.setTransform(d,0,0,d,0,0); };
  size(); new ResizeObserver(size).observe(host);
  if(o.interact!==false){ let dr=null;
    cv.addEventListener("pointerdown",e=>{ dr=[e.clientX,e.clientY,st.yaw,st.pitch]; st.auto=false; cv.setPointerCapture(e.pointerId); cv.style.cursor="grabbing"; });
    cv.addEventListener("pointermove",e=>{ if(!dr) return; st.yaw=dr[2]+(e.clientX-dr[0])*.008; st.pitch=clamp(dr[3]+(e.clientY-dr[1])*.006,.2,1.45); });
    const up=()=>{ dr=null; cv.style.cursor="grab"; }; cv.addEventListener("pointerup",up); cv.addEventListener("pointercancel",up);
    cv.addEventListener("wheel",e=>{ e.preventDefault(); st.dist=clamp(st.dist*(1+Math.sign(e.deltaY)*.08),o.min||10,o.max||80); },{passive:false}); }
  st.p=(x,y,z)=>{ x-=st.tx; y-=st.ty; z-=st.tz; const cy=Math.cos(st.yaw), sy=Math.sin(st.yaw), x1=x*cy-z*sy, z1=x*sy+z*cy, cp=Math.cos(st.pitch), sp=Math.sin(st.pitch);
    const yc=y*cp-z1*sp, dep=st.dist-(y*sp+z1*cp), k=st.H*1.2/Math.max(.5,dep); return [st.W/2+x1*k, st.H/2-yc*k, dep]; };
  const loop=t=>{ requestAnimationFrame(loop); const sc=host.closest(".scene"); if(sc&&!sc._vis) return; if(st.auto) st.yaw+=o.spin||.0025; st.g.clearRect(0,0,st.W,st.H); st.draw&&st.draw(t); };
  requestAnimationFrame(loop); return st;
}
const shade=(hex,k)=>{ const m=/^#?([\da-f]{2})([\da-f]{2})([\da-f]{2})$/i.exec(hex); if(!m) return hex; return "rgb("+[1,2,3].map(i=>Math.round(clamp(parseInt(m[i],16)*k,0,255))).join(",")+")"; };
function poly(g,pts,fill,stroke,lw){ g.beginPath(); pts.forEach((p,i)=>i?g.lineTo(p[0],p[1]):g.moveTo(p[0],p[1])); g.closePath(); if(fill){ g.fillStyle=fill; g.fill(); } if(stroke){ g.strokeStyle=stroke; g.lineWidth=lw||1; g.stroke(); } }

// --- Montañas en 2D ---
function mo2d(host){
  const V=view2d(host,{yaw:.15,pitch:.95,dist:host.clientWidth<600?44:32,min:14,max:80,ty:1.5});
  const [cx0,cz0]=G3(-77.15,-12.05);
  const cols=EMP.map((e,i)=>{ const [x,z]=G3(e.lon,e.lat), lb=document.createElement("div"); lb.className="lbl"; host.appendChild(lb);
    const c={x,z,lb,h:.01,to:.01,col:GCOL[e.grupo],vis:true,o:i/EMP.length}; c.m={material:{color:{set:v=>c.col=v},emissive:{set(){}}},set visible(v){c.vis=v;},get visible(){return c.vis;}}; c.ring={material:{opacity:.6}}; return c; });
  const pl=document.createElement("div"); pl.className="lbl"; pl.style.color="#ffab6b"; pl.textContent="CALLAO"; host.appendChild(pl);
  const peru=PERU.map(p=>G3(p[0],p[1]));
  V.draw=t=>{ const g=V.g, P=V.p;
    g.lineWidth=1; g.strokeStyle="rgba(58,47,112,.55)"; for(let v=-30;v<=30;v+=3){ let a=P(v,0,-30),b=P(v,0,30); g.beginPath(); g.moveTo(a[0],a[1]); g.lineTo(b[0],b[1]); g.stroke(); a=P(-30,0,v); b=P(30,0,v); g.beginPath(); g.moveTo(a[0],a[1]); g.lineTo(b[0],b[1]); g.stroke(); }
    poly(g,peru.map(p=>P(p[0],0,p[1])),"rgba(42,33,96,.95)","#a98bff",1.4);
    g.globalCompositeOperation="lighter";
    cols.forEach(c=>{ const d=Math.hypot(c.x-cx0,c.z-cz0); if(d<.5) return; const mx=(c.x+cx0)/2, mz=(c.z+cz0)/2, my=1.2+d*.45; const B=k=>[(1-k)*(1-k)*c.x+2*(1-k)*k*mx+k*k*cx0, 2*(1-k)*k*my, (1-k)*(1-k)*c.z+2*(1-k)*k*mz+k*k*cz0];
      const gr=g.createLinearGradient(...P(...B(0)).slice(0,2),...P(...B(1)).slice(0,2)); gr.addColorStop(0,"rgba(255,111,174,.6)"); gr.addColorStop(1,"rgba(255,171,107,.6)");
      g.beginPath(); for(let k=0;k<=24;k++){ const q=P(...B(k/24)); k?g.lineTo(q[0],q[1]):g.moveTo(q[0],q[1]); } g.strokeStyle=gr; g.lineWidth=1.2; g.stroke();
      const kk=((t/4200)+c.o)%1, q=P(...B(kk)); g.fillStyle="rgba(255,226,184,.95)"; g.beginPath(); g.arc(q[0],q[1],2+2.5*Math.sin(kk*Math.PI),0,7); g.fill(); });
    g.globalCompositeOperation="source-over";
    const pp=P(cx0,0,cz0); g.fillStyle="#ffab6b"; g.beginPath(); g.arc(pp[0],pp[1],5,0,7); g.fill(); const pq=P(cx0,.6,cz0); pl.style.left=pq[0]+"px"; pl.style.top=pq[1]+"px";
    const s=.42, ord=cols.map(c=>{ c.h+=(c.to-c.h)*.08; return [P(c.x,0,c.z)[2],c]; }).sort((a,b)=>b[0]-a[0]);
    ord.forEach(([,c])=>{ const r=P(c.x,.02,c.z), pulse=1+.15*Math.sin(t/400+c.o*20); g.strokeStyle=c.col; g.globalAlpha=c.vis?.6:.15; g.lineWidth=2; g.beginPath(); for(let k=0;k<=20;k++){ const a=k/20*Math.PI*2, q=P(c.x+Math.cos(a)*.65*pulse,.02,c.z+Math.sin(a)*.65*pulse); k?g.lineTo(q[0],q[1]):g.moveTo(q[0],q[1]); } g.stroke(); g.globalAlpha=1;
      if(c.vis){ const h=Math.max(.01,c.h), cn=[[-s,-s],[s,-s],[s,s],[-s,s]].map(([dx,dz])=>[c.x+dx,c.z+dz]);
        const sides=[0,1,2,3].map(k=>{ const a=cn[k], b=cn[(k+1)%4], q=[P(a[0],0,a[1]),P(b[0],0,b[1]),P(b[0],h,b[1]),P(a[0],h,a[1])]; return [q.reduce((s,p)=>s+p[2],0)/4,q,k]; }).sort((a,b)=>b[0]-a[0]);
        sides.forEach(([,q,k])=>poly(g,q,shade(c.col.startsWith("#")?c.col:"#a98bff",k%2?.62:.8),"rgba(255,255,255,.08)"));
        poly(g,cn.map(a=>P(a[0],h,a[1])),c.col,"rgba(255,255,255,.35)"); }
      const q=P(c.x,c.h+.4,c.z); c.lb.style.left=q[0]+"px"; c.lb.style.top=q[1]+"px"; });
  };
  return {cols};
}

// --- Laboratorio DuPont en 2D ---
function lab2d(host){
  const V=view2d(host,{yaw:-.75,pitch:.62,dist:host.clientWidth<600?40:30,min:14,max:70,ty:3});
  const NX=30, NZ=20, goal={x:0,y:0,z:0,set(x,y,z){this.x=x;this.y=y;this.z=z;}}, cur={x:0,y:0,z:0};
  const L={goal,tar:{position:{y:0}},ball:{position:{copy(v){cur.x=v.x;cur.y=v.y;cur.z=v.z;}}}};
  V.draw=t=>{ const g=V.g, P=V.p; LB3.apaS+=(LB3.apa-LB3.apaS)*.1; const a=LB3.apaS;
    g.strokeStyle="rgba(58,47,112,.7)"; g.lineWidth=1; for(let v=-10;v<=10;v+=2){ let p=P(v,0,-7),q=P(v,0,7); g.beginPath(); g.moveTo(p[0],p[1]); g.lineTo(q[0],q[1]); g.stroke(); }
    for(let v=-7;v<=7;v+=2){ const p=P(-10,0,v),q=P(10,0,v); g.beginPath(); g.moveTo(p[0],p[1]); g.lineTo(q[0],q[1]); g.stroke(); }
    const Y=(x,z)=>{ const m=(x+10)/20*80-20, r=.02+(7-z)/14*.38, v=roeOf(m,r,a); return [clamp(v,-12,45)*ZK,v]; };
    const quads=[]; for(let i=0;i<NX;i++) for(let j=0;j<NZ;j++){ const x0=-10+i*20/NX, x1=x0+20/NX, z0=-7+j*14/NZ, z1=z0+14/NZ, c=[[x0,z0],[x1,z0],[x1,z1],[x0,z1]].map(([x,z])=>{ const [y]=Y(x,z); return P(x,y,z); }), v=Y((x0+x1)/2,(z0+z1)/2)[1];
      quads.push([(c[0][2]+c[1][2]+c[2][2]+c[3][2])/4,c,v]); }
    quads.sort((p,q)=>q[0]-p[0]).forEach(([,c,v])=>{ g.globalAlpha=.9; poly(g,c,v<0?"#ff6b81":gcHex(clamp((v+5)/40,0,1)),"rgba(255,255,255,.09)",.6); }); g.globalAlpha=1;
    const ty=L.tar.position.y; g.globalAlpha=.18; poly(g,[[-10,-7],[10,-7],[10,7],[-10,7]].map(([x,z])=>P(x,ty,z)),"#6cc6ff","#6cc6ff"); g.globalAlpha=1;
    cur.x+=(goal.x-cur.x)*.12; cur.y+=(goal.y-cur.y)*.12; cur.z+=(goal.z-cur.z)*.12;
    const b0=P(cur.x,0,cur.z), b=P(cur.x,cur.y,cur.z); g.setLineDash([4,4]); g.strokeStyle="#ff6fae"; g.beginPath(); g.moveTo(b0[0],b0[1]); g.lineTo(b[0],b[1]); g.stroke(); g.setLineDash([]);
    const r=Math.max(4,V.H*1.2*.42/b[2]); g.fillStyle="rgba(255,111,174,.25)"; g.beginPath(); g.arc(b[0],b[1],r*(1.9+.4*Math.sin(t/300)),0,7); g.fill(); g.fillStyle="#ff6fae"; g.beginPath(); g.arc(b[0],b[1],r,0,7); g.fill();
    g.font="600 11px "+getComputedStyle(document.body).getPropertyValue("--mono"); g.fillStyle="#cfc6f2"; g.textAlign="center";
    [["Margen −20 %",-10,0,7.8],["Margen 60 %",10,0,7.8],["Rotación 0,02",11.5,0,7],["Rotación 0,40",11.5,0,-7],["ROE ↑",-10,9,-7]].forEach(([s,x,y,z])=>{ const q=P(x,y,z); g.fillText(s,q[0],q[1]); });
  };
  return L;
}

// --- Portada en 2D ---
function cover2d(){
  const cv=$("cover3d"); if(!cv||!cv.getContext) return; const g=cv.getContext("2d"); let W=1,H=1,mx=0,my=0;
  const size=()=>{ const d=Math.min(2,devicePixelRatio||1); W=cv.clientWidth||innerWidth; H=cv.clientHeight||innerHeight; cv.width=W*d; cv.height=H*d; g.setTransform(d,0,0,d,0,0); }; size(); addEventListener("resize",size);
  addEventListener("pointermove",e=>{ mx=e.clientX/innerWidth-.5; my=e.clientY/innerHeight-.5; });
  const NX=120, NZ=46, cols=[...Array(NX)].map((_,i)=>gcHex(i/NX)); const sph=[[-9,4,-6,2.2,"169,139,255"],[12,5,-10,3,"255,111,174"],[3,7,-14,1.6,"108,198,255"]];
  const P=(x,y,z,yaw,cy)=>{ const c=Math.cos(yaw), s=Math.sin(yaw), x1=x*c-z*s, z1=x*s+z*c, dep=22-z1, k=H*1.05/Math.max(1,dep); return [W/2+x1*k, H*.55-(y-cy)*k, k]; };
  const loop=t=>{ requestAnimationFrame(loop); const sc=cv.closest(".scene"); if(sc&&!sc._vis) return; const tt=REDUCED?0:t*.0006, yaw=mx*.2, cy=1+my*2; g.clearRect(0,0,W,H);
    g.globalCompositeOperation="lighter";
    sph.forEach(([x,y,z,r,c],n)=>{ const p=P(x,y,z,yaw,cy), R=r*p[2]; g.strokeStyle=`rgba(${c},.35)`; g.lineWidth=1; for(let k=0;k<5;k++){ const a=tt*.8+n+k*Math.PI/5; g.beginPath(); g.ellipse(p[0],p[1],Math.abs(R*Math.cos(a)),R,0,0,7); g.stroke(); g.beginPath(); g.ellipse(p[0],p[1],R,Math.abs(R*Math.sin(a+.6)),0,0,7); g.stroke(); } });
    for(let i=0;i<NX;i++){ const x=(i-NX/2)*.48+4; g.fillStyle=cols[i]; for(let j=0;j<NZ;j++){ const z=(j-NZ/2)*.48, y=Math.sin(x*.18+tt*1.7)*1.6+Math.cos(z*.35+tt)*.9+Math.sin((x+z)*.09-tt*.8)*1.2-1-z*.18, p=P(x,y,z,yaw,cy), s=Math.max(.8,p[2]*.07); if(p[0]<-4||p[0]>W+4) continue; g.globalAlpha=.5; g.fillRect(p[0],p[1],s,s); } }
    g.globalAlpha=1; g.globalCompositeOperation="source-over"; };
  requestAnimationFrame(loop);
}
if(!HAS3D) cover2d();


// ================= ajuste de cifras grandes al ancho de su tarjeta =================
const FITSEL=".stat .v,.kpi .v,.big,#lRoe";
function fitOne(el){ el.style.fontSize=""; let fs=parseFloat(getComputedStyle(el).fontSize), n=0; while(el.scrollWidth>el.clientWidth+1&&fs>11&&n<40){ fs-=1; el.style.fontSize=fs+"px"; n++; } }
let fitQ=0; const fitAll=()=>{ if(fitQ) return; fitQ=requestAnimationFrame(()=>{ fitQ=0; document.querySelectorAll(FITSEL).forEach(el=>{ if(el.offsetParent) fitOne(el); }); }); };
new MutationObserver(fitAll).observe(document.body,{subtree:true,childList:true,characterData:true});
addEventListener("resize",fitAll); document.fonts&&document.fonts.ready.then(fitAll); fitAll();

scQueue();

// ================= pulido: número de escena, luz del cursor y brillo de tarjetas =================
SCENES.forEach(s=>{ const w=s.querySelector(":scope>.wrap"), b=s.querySelector(".kick b"); if(w&&b) w.dataset.n=b.textContent.trim(); });
(()=>{ const gl=document.createElement("div"); gl.id="glow"; document.body.appendChild(gl); let q=0,x=0,y=0;
  addEventListener("pointermove",e=>{ x=e.clientX; y=e.clientY; document.body.classList.add("mv"); if(!q) q=requestAnimationFrame(()=>{ q=0; gl.style.transform=`translate3d(${x}px,${y}px,0)`; }); },{passive:true});
  document.addEventListener("pointerleave",()=>document.body.classList.remove("mv"));
  document.addEventListener("pointermove",e=>{ const c=e.target.closest&&e.target.closest(".stat,.panel,.step"); if(!c) return; const r=c.getBoundingClientRect(); c.style.setProperty("--mx",(e.clientX-r.left)+"px"); c.style.setProperty("--my",(e.clientY-r.top)+"px"); },{passive:true}); })();

}
