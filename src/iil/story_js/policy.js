/* The RBI's rope: repo rate (steps) vs inflation (line), every decision marked, real rate shaded. */
(function () {
  const svg = document.getElementById('psvg'), pop = document.getElementById('pPop'), stage = document.getElementById('pStage');
  const W = 1160, H = 360, x0 = 40, x1 = 1120;
  const R = S.map(d => [d[0], d[1], D.REPO[d[0]]]);
  const x = i => x0 + i * (x1 - x0) / (R.length - 1), y = v => H - 40 - (v - 0) / 10 * (H - 80);
  el('rect', { x: 0, y: y(6), width: W, height: y(2) - y(6), fill: '#2F7D4F', opacity: .06 }, svg);
  [0, 2, 4, 6, 8, 10].forEach(v => { el('line', { x1: x0, x2: x1, y1: y(v), y2: y(v), stroke: '#E5DED2' }, svg);
    el('text', { x: 6, y: y(v) + 4, 'font-size': 11, fill: '#5E5850' }, svg).textContent = v + '%'; });
  R.forEach((d, i) => { if (d[0].endsWith('-01')) el('text', { x: x(i), y: H - 12, 'text-anchor': 'middle', 'font-size': 11, fill: '#5E5850' }, svg).textContent = d[0].slice(0, 4); });
  // real rate shading between the two lines
  const top = R.map((d, i) => [x(i), y(Math.max(d[1], d[2]))]), bot = R.map((d, i) => [x(i), y(Math.min(d[1], d[2]))]);
  for (let i = 1; i < R.length; i++) {
    const pos = R[i][2] >= R[i][1];
    el('polygon', { points: `${x(i - 1)},${y(R[i - 1][1])} ${x(i)},${y(R[i][1])} ${x(i)},${y(R[i][2])} ${x(i - 1)},${y(R[i - 1][2])}`,
      fill: pos ? '#2F7D4F' : '#BC002D', opacity: .13 }, svg);
  }
  // repo: step line
  let pth = `M${x(0)} ${y(R[0][2])}`; for (let i = 1; i < R.length; i++) pth += ` H${x(i)} V${y(R[i][2])}`;
  el('path', { d: pth, fill: 'none', stroke: '#1B1B1B', 'stroke-width': 4 }, svg);
  el('polyline', { points: R.map((d, i) => x(i) + ',' + y(d[1])).join(' '), fill: 'none', stroke: '#BC002D', 'stroke-width': 3.5, 'stroke-linejoin': 'round' }, svg);
  // decision markers
  const ix = m => R.findIndex(d => d[0] === m);
  D.DEC.forEach(([dt, rate, bps, note]) => { const i = ix(dt.slice(0, 7)); if (i < 0) return;
    const g = el('g', { style: 'cursor:pointer' }, svg);
    el('circle', { cx: x(i), cy: y(rate), r: 6.5, fill: bps > 0 ? '#BC002D' : '#2F7D4F', stroke: '#fff', 'stroke-width': 2 }, g);
    g.addEventListener('pointerenter', () => showPop(pop, stage, svg, x(i), y(rate), `<div class="k">RBI decision · ${dt}</div>
      <div class="v">${rate.toFixed(2)}%</div><div class="r">${bps > 0 ? 'Hike' : 'Cut'} of <b>${Math.abs(bps)} basis points</b> (${Math.abs(bps) / 100} point).</div>
      ${note ? `<div class="r">${note}</div>` : ''}<div class="r">Inflation that month: <b>${R[i][1].toFixed(2)}%</b></div>`));
    g.addEventListener('pointerleave', () => hidePop(pop)); });
  // legend
  const lg = el('g', {}, svg);
  [['#1B1B1B', 'Repo rate (what banks pay the RBI)'], ['#BC002D', 'Inflation']].forEach(([c, t], k) => {
    el('rect', { x: x0 + k * 300, y: 6, width: 22, height: 5, fill: c }, lg);
    el('text', { x: x0 + 30 + k * 300, y: 13, 'font-size': 12, 'font-weight': 700 }, lg).textContent = t; });
  el('text', { x: x0 + 520, y: 13, 'font-size': 12, fill: '#2F7D4F', 'font-weight': 700 }, lg).textContent = '■ green: rate above inflation';
  el('text', { x: x0 + 740, y: 13, 'font-size': 12, fill: '#BC002D', 'font-weight': 700 }, lg).textContent = '■ red: inflation above rate';
  const guide = el('line', { y1: 20, y2: H - 26, stroke: '#1B1B1B', 'stroke-dasharray': '3 4', opacity: 0 }, svg);
  const hit = el('rect', { x: 0, y: 24, width: W, height: H - 24, fill: 'transparent' }, svg);
  hit.addEventListener('pointermove', ev => { const p = svgPt(svg, ev); const i = Math.max(0, Math.min(R.length - 1, Math.round((p.x - x0) / (x1 - x0) * (R.length - 1))));
    const [m, v, r] = R[i]; guide.setAttribute('x1', x(i)); guide.setAttribute('x2', x(i)); guide.setAttribute('opacity', 1);
    const real = r - v;
    showPop(pop, stage, svg, x(i), y(v), `<div class="k">${mname(m)}</div><div class="v">${real >= 0 ? '+' : ''}${real.toFixed(2)} <small style="font-size:14px">real rate</small></div>
      <div class="r">Repo <b>${r.toFixed(2)}%</b> − inflation <b>${v.toFixed(2)}%</b></div>
      <div class="r">${real > 1 ? 'Money is tight: borrowing costs more than prices are rising. Good for savers.' : real >= 0 ? 'Roughly neutral.' : 'Money is loose: prices rise faster than the interest rate. Good for borrowers, hard on savers.'}</div>`); });
  hit.addEventListener('pointerleave', () => { hidePop(pop); guide.setAttribute('opacity', 0); });
  svg.querySelectorAll('g').forEach(g => { if (g.querySelector('circle')) svg.appendChild(g); });
})();
