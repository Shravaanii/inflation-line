/* Next stop: the last three years and the next twelve months. */
(function () {
  const svg = document.getElementById('fsvg'), pop = document.getElementById('fPop'), stage = document.getElementById('fStage');
  const A = D.hist, F = D.fc, W = 1160, H = 380, x0 = 40, x1 = 1000, N = A.length + F.length;
  const all = A.map(r => r[1]).concat(F.map(r => r[2]), F.map(r => r[3]));
  const lo = Math.floor(Math.min(...all, 1)), hi = Math.ceil(Math.max(...all, 8));
  const x = i => x0 + i * (x1 - x0) / (N - 1), y = v => H - 40 - (v - lo) / (hi - lo) * (H - 80);
  el('rect', { x: 0, y: y(6), width: W, height: y(2) - y(6), fill: '#2F7D4F', opacity: .06 }, svg);
  el('line', { x1: 0, x2: x1, y1: y(4), y2: y(4), stroke: '#2F7D4F', 'stroke-dasharray': '6 6' }, svg);
  el('text', { x: 4, y: y(4) + 16, fill: '#2F7D4F', 'font-size': 12, 'font-weight': 700 }, svg).textContent = 'RBI TARGET 4%';
  const xs = A.length - 1;
  el('line', { x1: x(xs), x2: x(xs), y1: 10, y2: H - 30, stroke: '#1B1B1B', 'stroke-dasharray': '4 4' }, svg);
  el('text', { x: x(xs) + 8, y: 22, 'font-size': 12, 'font-weight': 700, fill: '#5E5850' }, svg).textContent = 'FORECAST →';
  const band = F.map((r, i) => x(A.length + i) + ',' + y(r[3])).concat(F.map((r, i) => x(A.length + i) + ',' + y(r[2])).reverse());
  el('polygon', { points: [x(xs) + ',' + y(A[xs][1])].concat(band).join(' '), fill: '#2F7D4F', opacity: .14 }, svg);
  el('polyline', { points: A.map((r, i) => x(i) + ',' + y(r[1])).join(' '), fill: 'none', stroke: '#BC002D', 'stroke-width': 6, 'stroke-linejoin': 'round' }, svg);
  el('polyline', { points: [x(xs) + ',' + y(A[xs][1])].concat(F.map((r, i) => x(A.length + i) + ',' + y(r[1]))).join(' '), fill: 'none', stroke: '#2F7D4F', 'stroke-width': 5, 'stroke-dasharray': '10 8' }, svg);
  // the signpost at the end of the line
  const last = F[F.length - 1], sx = x(N - 1), sy = y(last[1]);
  el('line', { x1: sx + 60, y1: sy - 10, x2: sx + 60, y2: H - 30, stroke: '#1B1B1B', 'stroke-width': 5 }, svg);
  el('rect', { x: sx + 8, y: sy - 74, width: 140, height: 66, rx: 6, fill: '#1B1B1B' }, svg);
  el('text', { x: sx + 78, y: sy - 52, 'text-anchor': 'middle', 'font-size': 11, 'font-weight': 700, fill: '#F2C230', 'letter-spacing': 2 }, svg).textContent = 'NEXT STOP';
  el('text', { x: sx + 78, y: sy - 22, 'text-anchor': 'middle', 'font-size': 26, 'font-weight': 900, 'font-family': 'Noto Serif Display', fill: '#fff' }, svg).textContent = pct(last[1]);
  el('circle', { cx: sx, cy: sy, r: 8, fill: '#F2C230', stroke: '#1B1B1B', 'stroke-width': 3 }, svg);
  const guide = el('line', { y1: 10, y2: H - 30, stroke: '#1B1B1B', 'stroke-dasharray': '3 4', opacity: 0 }, svg);
  const hit = el('rect', { x: 0, y: 0, width: x1 + 10, height: H, fill: 'transparent' }, svg);
  hit.addEventListener('pointermove', ev => { const p = svgPt(svg, ev); const i = Math.max(0, Math.min(N - 1, Math.round((p.x - x0) / (x1 - x0) * (N - 1))));
    guide.setAttribute('x1', x(i)); guide.setAttribute('x2', x(i)); guide.setAttribute('opacity', 1);
    if (i < A.length) { const r = A[i]; showPop(pop, stage, svg, x(i), y(r[1]), `<div class="k">${mname(r[0])} · actual</div><div class="v">${pct(r[1])}</div><div class="r">Food <b>${pct(r[2])}</b> · Core <b>${pct(r[3])}</b></div>`); }
    else { const r = F[i - A.length]; showPop(pop, stage, svg, x(i), y(r[1]), `<div class="k">${mname(r[0])} · forecast</div><div class="v">${pct(r[1])}</div>
      <div class="r">Likely between <b>${pct(r[2])}</b> and <b>${pct(r[3])}</b> (80% range).</div><div class="r">A year earlier it was <b>${pct(r[4])}</b>${Math.abs(r[1] - r[4]) > 1.5 ? ': the change is mostly the comparison with that month (base effect).' : '.'}</div>`); } });
  hit.addEventListener('pointerleave', () => { hidePop(pop); guide.setAttribute('opacity', 0); });
  const cards = document.getElementById('fcards');
  F.forEach((r, i) => { const d = document.createElement('div'); d.className = 'fc'; const now = A[A.length - 1][1];
    d.innerHTML = `<div class="m">${mname(r[0]).replace(' ', '<br>')}</div><div class="v">${r[1].toFixed(1)}%</div><div class="d ${r[1] > now ? 'up' : 'dn'}">${r[1] > now ? '▲' : '▼'} vs now</div>`;
    d.addEventListener('pointerenter', () => { const xi = A.length + i; guide.setAttribute('x1', x(xi)); guide.setAttribute('x2', x(xi)); guide.setAttribute('opacity', 1);
      showPop(pop, stage, svg, x(xi), y(r[1]), `<div class="k">${mname(r[0])} · forecast</div><div class="v">${pct(r[1])}</div><div class="r">Likely between <b>${pct(r[2])}</b> and <b>${pct(r[3])}</b>.</div>`); });
    d.addEventListener('pointerleave', () => { hidePop(pop); guide.setAttribute('opacity', 0); });
    cards.appendChild(d); });
})();
