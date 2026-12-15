/* The shocks: every unusual monthly price move, on a timeline. */
(function () {
  const svg = document.getElementById('ssvg'), pop = document.getElementById('sPop'), stage = document.getElementById('sStage');
  const A = D.an, cats = D.cats, W = 1160, L = 236, R = 1140, top = 20, rowH = 24, H = top + cats.length * rowH + 40;
  svg.setAttribute('viewBox', `0 0 ${W} ${H}`);
  const t0 = new Date(D.start + '-01').getTime(), t1 = new Date(D.end + '-01').getTime();
  const x = m => L + (new Date(m + '-01').getTime() - t0) / (t1 - t0) * (R - L);
  cats.forEach((c, i) => { const y = top + i * rowH + rowH / 2;
    el('line', { x1: L, x2: R, y1: y, y2: y, stroke: '#E5DED2' }, svg);
    el('text', { x: L - 10, y: y + 4, 'text-anchor': 'end', 'font-size': 12, fill: '#5E5850' }, svg).textContent = c; });
  for (let yr = +D.start.slice(0, 4) + 1; yr <= +D.end.slice(0, 4); yr++) { const xx = x(yr + '-01');
    el('line', { x1: xx, x2: xx, y1: top - 6, y2: top + cats.length * rowH, stroke: '#E5DED2', 'stroke-dasharray': '3 4' }, svg);
    el('text', { x: xx, y: top + cats.length * rowH + 18, 'text-anchor': 'middle', 'font-size': 12, fill: '#5E5850' }, svg).textContent = yr; }
  const dots = [];
  A.forEach((a, k) => { const [m, name, mom, usual, z] = a, i = cats.indexOf(name); if (i < 0) return;
    const c = el('circle', { cx: x(m), cy: top + i * rowH + rowH / 2, r: Math.min(14, 4 + Math.abs(z) * 0.9),
      fill: z > 0 ? '#BC002D' : '#2B6CB0', 'fill-opacity': .78, stroke: '#1B1B1B', 'stroke-width': 1.5, style: 'cursor:pointer' }, svg);
    const html = `<div class="k">${name} · ${mname(m)}</div><div class="v">${sgn(mom)}%</div>
      <div class="r">Prices ${mom > 0 ? 'jumped' : 'fell'} <b>${Math.abs(mom).toFixed(1)}%</b> in one month.</div>
      <div class="r">A normal ${mname(m).split(' ')[0]} move is <b>${sgn(usual)}%</b>.</div>
      <div class="r">That is <b>${Math.abs(z).toFixed(1)}</b> robust standard deviations from usual${a[5] ? '. ' + a[5] : '.'}</div>`;
    c.addEventListener('pointerenter', () => { c.setAttribute('stroke-width', 3.5); showPop(pop, stage, svg, +c.getAttribute('cx'), +c.getAttribute('cy'), html); });
    c.addEventListener('pointerleave', () => { c.setAttribute('stroke-width', 1.5); hidePop(pop); });
    dots.push([k, c, html]); });
  // price tags for the biggest recent shocks
  const tags = document.getElementById('stags');
  D.top.forEach(k => { const a = A[k]; const d = document.createElement('div'); d.className = 'ptag ' + (a[4] > 0 ? 'up' : 'down');
    d.innerHTML = `<i></i><div class="m">${mname(a[0])}</div><div class="n">${a[1]}</div><div class="v">${sgn(a[2])}%</div><div class="u">usual ${sgn(a[3])}%</div>`;
    const dot = dots.find(t => t[0] === k);
    d.addEventListener('pointerenter', () => { if (dot) { dot[1].setAttribute('stroke-width', 4); showPop(pop, stage, svg, +dot[1].getAttribute('cx'), +dot[1].getAttribute('cy'), dot[2]); } });
    d.addEventListener('pointerleave', () => { if (dot) { dot[1].setAttribute('stroke-width', 1.5); hidePop(pop); } });
    tags.appendChild(d); });
})();
