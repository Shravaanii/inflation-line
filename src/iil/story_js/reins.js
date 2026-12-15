/* ---------- reins: slider + draggable arrow head ---------- */
(function(){const svg=document.getElementById('horse'),pop=document.getElementById('hPop'),stage=document.getElementById('hStage');
 for(let i=0;i<=600;i+=40){el('line',{x1:i,y1:0,x2:i,y2:400,stroke:'#E5DED2'},svg)}for(let j=0;j<=400;j+=40){el('line',{x1:0,y1:j,x2:600,y2:j,stroke:'#E5DED2'},svg)}
 el('line',{x1:0,y1:400,x2:600,y2:400,stroke:'#1B1B1B','stroke-width':3},svg);
 const body=el('path',{fill:'none',stroke:'#BC002D','stroke-width':24,'stroke-linejoin':'miter'},svg);
 const legs=el('g',{stroke:'#BC002D','stroke-width':11,'stroke-linecap':'round',fill:'none'},svg);
 const head=el('polygon',{fill:'#BC002D',class:'grab'},svg);
 const word=el('text',{'font-family':'Inter','font-weight':700,'font-size':14,'letter-spacing':3,fill:'#FAF7F2','text-anchor':'middle',dy:5},svg);word.textContent='INFLATION';
 const ropes=el('g',{stroke:'#8A6A3B','stroke-width':2.6,fill:'none'},svg);const ppl=el('g',{},svg);
 const sl=document.getElementById('rs');sl.max=YA.length-1;sl.value=YA.length-3;
 const geom=h=>({nx:300,ny:300,tipX:340+h*20,tipY:372-h*32});
 function draw(v){const h=Math.max(0,Math.min(10,v)),{nx,ny,tipX,tipY}=geom(h);
  body.setAttribute('d',`M150 360 L190 338 L220 352 L255 322 L280 334 L${nx} ${ny} Q ${nx+(tipX-nx)*0.35} ${ny-20} ${tipX} ${tipY}`);
  const a=Math.atan2(tipY-ny,tipX-nx),ux=Math.cos(a),uy=Math.sin(a);
  head.setAttribute('points',`${tipX+ux*38},${tipY+uy*38} ${tipX-uy*28},${tipY+ux*28} ${tipX+uy*28},${tipY-ux*28}`);
  word.setAttribute('transform',`translate(${(nx+tipX)/2+ux*10} ${(ny+tipY)/2+uy*10-14}) rotate(${a*57.3})`);
  legs.innerHTML='';const kick=h>6?1:0.45;
  el('path',{d:`M${tipX-ux*40} ${tipY-uy*40+10} l${38*kick} 10 l${16*kick} ${-18*kick}`},legs);
  el('path',{d:`M${tipX-ux*70} ${tipY-uy*70+14} l${34*kick} 18 l${20*kick} -8`},legs);
  ropes.innerHTML='';ppl.innerHTML='';const hot=v>6;
  const P=[[75,400,hot?-32:-18,false],[160,400,hot?-26:-14,false],[hot?520:525,hot?300:400,hot?30:-8,hot]];
  P.forEach(([fx,fy,lean,air])=>{const [hx,hy]=person(ppl,fx,fy,lean,tipX,tipY,air);el('path',{d:`M${hx} ${hy} Q${(hx+tipX)/2} ${Math.max(hy,tipY)+20} ${tipX} ${tipY}`},ropes)});
  return [tipX,tipY]}
 function fromYear(){const [yr,v]=YA[sl.value];draw(v);
  document.getElementById('rv').innerHTML=v.toFixed(2)+'<small>%</small>';document.getElementById('ry').textContent=yr.includes('*')?yr.replace('*','')+' · average so far':yr+' · yearly average';
  document.getElementById('rsay').textContent=v>6?'Bucking: above the 6% limit, one of them is pulled off the ground.':v>4?'Restless: above target, but under control.':'Trotting calmly: at or below the 4% target.';
  const y=yr.replace('*',''), tx=YXm[y], f=YFm[y], ev=EV[yr]; const [px,py]=geom(Math.min(10,v)).tipX?[geom(v).tipX,geom(v).tipY]:[0,0];
  showPop(pop,stage,svg,px,py,`<div class="k">${yr.includes('*')?yr.replace('*','')+' · so far':yr}</div><div class="v">${v.toFixed(2)}%</div>
   ${f?`<div class="r">Food <b>${f[1]}%</b>${f[2]!=null?` · Core <b>${f[2]}%</b>`:''}</div>`:''}
   ${tx?`<div class="r">Biggest riser: <b>${tx[1]}</b> (+${tx[2]}%)</div>`:''}
   ${ev?`<div class="r">${ev}</div>`:''}`,'left')}
 sl.oninput=fromYear;fromYear();
 let drag=false;
 function dragTo(ev){const p=svgPt(svg,ev);const v=Math.max(0,Math.min(10,(372-p.y)/32));const [tx,ty]=draw(v);
  const yrs=YA.filter(d=>!d[0].includes('*')&&d[1]>=v).map(d=>d[0]);
  document.getElementById('rv').innerHTML=v.toFixed(2)+'<small>%</small>';document.getElementById('ry').textContent='your pull';
  showPop(pop,stage,svg,tx,ty,`<div class="k">Pulled to ${v.toFixed(1)}%</div><div class="v">${yrs.length} <small style="font-size:15px">years</small></div>
   <div class="r">${yrs.length?`Years that averaged ${v.toFixed(1)}% or more: <b>${yrs.join(', ')}</b>.`:'No year since 2014 averaged this high.'}</div>
   <div class="r">${v>6?'Above 6%: the RBI would be under pressure to raise interest rates.':v<4?'Below the 4% target: room for cheaper loans.':'Between 4% and 6%: tolerable, but above target.'}</div>`,'left')}
 head.addEventListener('pointerdown',ev=>{drag=true;svg.setPointerCapture(ev.pointerId);dragTo(ev)});
 svg.addEventListener('pointermove',ev=>{if(drag)dragTo(ev)});svg.addEventListener('pointerup',()=>{drag=false;setTimeout(fromYear,2600)});
})();
