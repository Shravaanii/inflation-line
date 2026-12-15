/* ---------- home illustration people ---------- */
(function(){const g=document.getElementById('homePeople'),r=document.getElementById('homeRopes');if(!g)return;const tx=398,ty=88;
 [[95,420,-30,false],[215,420,-22,false],[488,330,30,true]].forEach(([fx,fy,l,air])=>{const [hx,hy]=person(g,fx,fy,l,tx,ty,air);
  el('path',{d:`M${hx} ${hy} Q${(hx+tx)/2} ${Math.max(hy,ty)+40} ${tx} ${ty}`},r)})})();
