/* ---------- gauge: slider + draggable needle ---------- */
(function(){const svg=document.getElementById('gauge'),cx=330,cy=330,R=220,max=10,pop=document.getElementById('gPop'),stage=document.getElementById('gStage');
 const ang=v=>Math.PI*(1-Math.min(max,Math.max(0,v))/max), pt=(v,r)=>[cx+r*Math.cos(ang(v)),cy-r*Math.sin(ang(v))];
 function arc(a,b,col){const [x1,y1]=pt(a,R),[x2,y2]=pt(b,R),[x3,y3]=pt(b,R-70),[x4,y4]=pt(a,R-70);
  el('path',{d:`M${x1} ${y1} A${R} ${R} 0 0 1 ${x2} ${y2} L${x3} ${y3} A${R-70} ${R-70} 0 0 0 ${x4} ${y4}Z`,fill:col},svg)}
 arc(0,2,'#9CC3E6');arc(2,6,'#7FB58F');arc(6,10,'#E7907E');
 [['TOO LOW',1],['COMFORT',4.9],['TOO HOT',8.1]].forEach(([t,v])=>{const [tx,ty]=pt(v,R-35);el('text',{x:tx,y:ty+5,'text-anchor':'middle','font-weight':700,'font-size':13,'letter-spacing':2,fill:'#1B1B1B'},svg).textContent=t});
 [0,2,4,6,8,10].forEach(v=>{const [tx,ty]=pt(v,R+18);el('text',{x:tx,y:ty+4,'text-anchor':'middle','font-size':13,fill:'#5E5850'},svg).textContent=v+'%'});
 const [tx,ty]=pt(4,R+44);el('text',{x:tx,y:ty,'text-anchor':'middle','font-size':12,'font-weight':700,fill:'#2F7D4F','letter-spacing':1.5},svg).textContent='TARGET';
 el('line',{x1:20,y1:420,x2:600,y2:420,stroke:'#1B1B1B','stroke-width':3},svg);
 const rope=el('path',{fill:'none',stroke:'#8A6A3B','stroke-width':3},svg);
 const needle=el('line',{x1:cx,y1:cy,x2:cx,y2:cy-190,stroke:'#1B1B1B','stroke-width':10,'stroke-linecap':'round',class:'grab'},svg);
 const knob=el('circle',{r:13,fill:'#F2C230',stroke:'#1B1B1B','stroke-width':3,class:'grab'},svg);
 el('circle',{cx,cy,r:28,fill:'#BC002D'},svg);el('text',{x:cx,y:cy+9,'text-anchor':'middle','font-size':26,'font-weight':700,fill:'#fff'},svg).textContent='₹';
 const manLayer=el('g',{},svg);
 const sl=document.getElementById('ns'),pts=S.filter(d=>d[0]>='2015-01');sl.max=pts.length-1;sl.value=pts.length-1;
 function setNeedle(v){const [nx,ny]=pt(v,190);needle.setAttribute('x2',nx);needle.setAttribute('y2',ny);knob.setAttribute('cx',nx);knob.setAttribute('cy',ny);
  manLayer.innerHTML='';const lean=v>6?-30:(v>4?-18:-6);const [hx,hy]=person(manLayer,70,420,lean,nx,ny,false);
  rope.setAttribute('d',`M${hx} ${hy} Q${(hx+nx)/2} ${Math.max(hy,ny)+30} ${nx} ${ny}`);return [nx,ny]}
 function fromMonth(){const d=pts[sl.value],v=d[1];setNeedle(v);
  document.getElementById('nv').innerHTML=v.toFixed(2)+'<small>%</small>';document.getElementById('nm').textContent=mname(d[0]);
  const rp=D.REPO&&D.REPO[d[0]];
  document.getElementById('nsay').textContent=(v>6?`"It's running hot. Pull harder!" Above the 6% limit.`:v<2?`"Too cold now. Ease off." Below the 2% floor.`:v>4?`"Close, but still above 4." Inside the comfort zone.`:`"Right where we want it." At or below the 4% target.`)+(rp!=null?` The repo rate was ${rp.toFixed(2)}%.`:'')}
 sl.oninput=()=>{pop.classList.remove('show');fromMonth()};fromMonth();
 // drag the needle to any value: pop-up shows how often India was there
 let drag=false;
 function dragTo(ev){const p=svgPt(svg,ev);let a=Math.atan2(cy-p.y,p.x-cx);a=Math.max(0,Math.min(Math.PI,a));const v=+(max*(1-a/Math.PI)).toFixed(1);
  const [nx,ny]=setNeedle(v);const lo=v-0.5,hi=v+0.5, hits=S.filter(d=>d[1]>=lo&&d[1]<hi), above=S.filter(d=>d[1]>=v).length;
  const last=hits.length?hits[hits.length-1][0]:null;
  showPop(pop,stage,svg,nx,ny,`<div class="k">What if it read ${v.toFixed(1)}%?</div><div class="v">${hits.length} <small style="font-size:15px">months</small></div>
   <div class="r">India's inflation was within ±0.5 of ${v.toFixed(1)}% in <b>${hits.length}</b> of ${S.length} months.</div>
   <div class="r">It was at ${v.toFixed(1)}% or higher in <b>${Math.round(100*above/S.length)}%</b> of months.</div>
   ${last?`<div class="r">Last time here: <b>${mname(last)}</b>${MXm[last]?`, led by <b>${MXm[last][1]}</b>`:''}.</div>`:'<div class="r"><b>Never happened</b> in this data.</div>'}`,'left')}
 [needle,knob].forEach(n=>n.addEventListener('pointerdown',ev=>{drag=true;svg.setPointerCapture(ev.pointerId);dragTo(ev)}));
 svg.addEventListener('pointermove',ev=>{if(drag)dragTo(ev)});svg.addEventListener('pointerup',()=>{drag=false;setTimeout(()=>{pop.classList.remove('show');fromMonth()},2600)});
})();

