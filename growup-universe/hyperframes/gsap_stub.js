window.gsap={timeline(){const tw=[];const tl={
 to(o,v,p){tw.push({o,v,p,k:'to',from:Object.fromEntries(Object.keys(v).filter(k=>typeof v[k]==='number'&&k!=='duration').map(k=>[k,o[k]]))});return tl;},
 fromTo(sel,f,v,p){const el=document.querySelector(sel);tw.push({o:el.style,v,p,k:'ft',f});return tl;},
 seek(t){for(const w of tw){const d=w.v.duration||0;const q=d?Math.min(Math.max((t-w.p)/d,0),1):(t>=w.p?1:0);
   if(w.k==='to'){for(const k in w.from){w.o[k]=w.from[k]+(w.v[k]-w.from[k])*q;} if(w.v.onUpdate)w.v.onUpdate();}
   else{w.o.opacity=String(w.f.opacity+(w.v.opacity-w.f.opacity)*q);}} return tl;}};return tl;}};
