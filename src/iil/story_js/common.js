/* Shared helpers for every illustrated panel. D holds the data passed in from Python. */
const NS = "http://www.w3.org/2000/svg";
function el(t, a, p) { const e = document.createElementNS(NS, t); for (const k in a) e.setAttribute(k, a[k]); if (p) p.appendChild(e); return e; }
const mname = m => new Date(m + "-01T00:00:00").toLocaleString("en-GB", { month: "long", year: "numeric" });
const pct = (v, d = 2) => (v == null || isNaN(v)) ? "–" : v.toFixed(d) + "%";
const sgn = (v, d = 1) => (v > 0 ? "+" : "") + v.toFixed(d);
const rupees = v => "₹" + Math.round(v).toLocaleString("en-IN");
function svgPt(svg, ev) { const p = svg.createSVGPoint(); const t = ev.touches ? ev.touches[0] : ev; p.x = t.clientX; p.y = t.clientY; return p.matrixTransform(svg.getScreenCTM().inverse()); }
function showPop(pop, stage, svg, x, y, html, corner) {
  pop.innerHTML = html;
  if (corner) { pop.style.left = corner === "right" ? "auto" : "0px"; pop.style.right = corner === "right" ? "0px" : "auto"; pop.style.top = "0px"; pop.classList.add("show"); return; }
  pop.style.right = "auto";
  const r = svg.getBoundingClientRect(), sc = r.width / svg.viewBox.baseVal.width;
  let left = x * sc + 18, top = y * sc - 20;
  if (left + 300 > r.width) left = x * sc - 308;
  top = Math.max(0, Math.min(top, r.height - 170));
  pop.style.left = left + "px"; pop.style.top = top + "px"; pop.classList.add("show");
}
function hidePop(pop) { pop.classList.remove("show"); }
function person(p,fx,fy,lean,hx,hy,air){const g=el('g',{},p);const a=lean*Math.PI/180;
 const up=(d)=>[fx+Math.sin(a)*d, fy-Math.cos(a)*d];
 const [hipx,hipy]=up(46),[shx,shy]=up(88),[nx,ny]=up(96),[hdx,hdy]=up(110);
 const side=(x,y,d)=>[x+Math.cos(a)*d, y+Math.sin(a)*d];
 // legs (trousers) with a knee bend toward the pull
 const dir=Math.sign(hx-fx)||1, bend=air?0:10*dir;
 const k1=[(hipx+fx-12)/2+bend,(hipy+fy)/2], k2=[(hipx+fx+12)/2+bend*0.6,(hipy+fy)/2];
 const f1=air?[hipx-12,hipy+44]:[fx-12,fy], f2=air?[hipx+8,hipy+42]:[fx+12,fy];
 [[k1,f1,-6],[k2,f2,6]].forEach(([k,f,o])=>{el('path',{d:`M${hipx+o} ${hipy} L${k[0]} ${k[1]} L${f[0]} ${f[1]}`,stroke:'#1B1B1B','stroke-width':11,'stroke-linecap':'round','stroke-linejoin':'round',fill:'none'},g);
   el('ellipse',{cx:f[0]+5*dir,cy:f[1]+2,rx:10,ry:4.5,fill:'#1B1B1B'},g)});
 // jacket
 const [a1x,a1y]=side(shx,shy,-17),[a2x,a2y]=side(shx,shy,17),[b1x,b1y]=side(hipx,hipy,-14),[b2x,b2y]=side(hipx,hipy,14);
 el('path',{d:`M${a1x} ${a1y} L${a2x} ${a2y} L${b2x} ${b2y} L${b1x} ${b1y} Z`,fill:'#1B1B1B'},g);
 // shirt V and red tie
 const [v1x,v1y]=side(shx,shy,-6),[v2x,v2y]=side(shx,shy,6),[vbx,vby]=up(66);
 el('path',{d:`M${v1x} ${v1y} L${v2x} ${v2y} L${vbx} ${vby} Z`,fill:'#FFFFFF'},g);
 const [t1x,t1y]=up(84),[t2x,t2y]=up(68);el('line',{x1:t1x,y1:t1y,x2:t2x,y2:t2y,stroke:'#BC002D','stroke-width':4,'stroke-linecap':'round'},g);
 // arms reaching to the rope
 const L=Math.hypot(hx-shx,hy-shy)||1, reach=Math.min(40,L), hxp=shx+(hx-shx)/L*reach, hyp=shy+(hy-shy)/L*reach;
 [[-5,0],[5,4]].forEach(([o,dd])=>{const [sx,sy]=side(shx,shy,o);el('line',{x1:sx,y1:sy,x2:hxp+dd,y2:hyp+dd*0.5,stroke:'#1B1B1B','stroke-width':9,'stroke-linecap':'round'},g)});
 el('circle',{cx:hxp+2,cy:hyp+2,r:5,fill:'#E2B48C'},g);
 // neck + head (skin), hair
 el('line',{x1:nx,y1:ny,x2:shx,y2:shy,stroke:'#E2B48C','stroke-width':7},g);
 el('circle',{cx:hdx,cy:hdy,r:12,fill:'#E2B48C'},g);
 el('path',{d:`M${hdx-12} ${hdy-2} A12 12 0 0 1 ${hdx+12} ${hdy-2} L${hdx+9} ${hdy-7} L${hdx-9} ${hdy-6}Z`,fill:'#1B1B1B',transform:`rotate(${lean} ${hdx} ${hdy})`},g);
 return [hxp+2,hyp+2]}

/* fill slider tick labels passed from Python: D.ticks = {elementId: [labels]} */
if (typeof D !== "undefined" && D.ticks) for (const id in D.ticks) { const e = document.getElementById(id); if (e) e.innerHTML = D.ticks[id].map(t => `<span>${t}</span>`).join(""); }
/* shorthands used by the ride, needle and reins panels */
const S = D.S || [], ST = D.ST || [], YA = D.YA || [], EV = D.EV || {};
const MXm = Object.fromEntries((D.MX || []).map(r => [r[0], r])), YXm = Object.fromEntries((D.YX || []).map(r => [r[0], r])), YFm = Object.fromEntries((D.YF || []).map(r => [r[0], r]));
