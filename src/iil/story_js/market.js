/* The trading floor: Nifty 50 yearly return vs that year's inflation. */
(function () {
  const svg = document.getElementById('msvg'), pop = document.getElementById('mPop'), stage = document.getElementById('mStage');
  const N = D.NIFTY, W = 1160, H = 380, x0 = 60, x1 = 1130, bw = (x1 - x0) / N.length;
  const vals = N.flatMap(r => [r[1], r[4]]).concat(YA.map(a => a[1]));
  const lo = Math.min(-10, Math.floor(Math.min(...vals) / 10) * 10), hi = Math.max(40, Math.ceil(Math.max(...vals) / 10) * 10);
  const y = v => 30 + (hi - v) / (hi - lo) * (H - 80), cx = i => x0 + bw * i + bw / 2;
  for (let v = lo; v <= hi; v += 10) { el('line', { x1: x0, x2: x1, y1: y(v), y2: y(v), stroke: v === 0 ? '#1B1B1B' : '#E5DED2', 'stroke-width': v === 0 ? 2 : 1 }, svg);
    el('text', { x: x0 - 8, y: y(v) + 4, 'text-anchor': 'end', 'font-size': 11, fill: '#5E5850' }, svg).textContent = v + '%'; }
  const infl = Object.fromEntries(YA.map(a => [a[0].replace('*', ''), a[1]]));
  N.forEach((r, i) => {
    const [yr, ret, close, partial, real] = r, g = el('g', { style: 'cursor:pointer' }, svg);
    const top = y(Math.max(ret, 0)), h = Math.abs(y(ret) - y(0));
    el('rect', { x: cx(i) - bw * .32, y: top, width: bw * .64, height: Math.max(h, 2), rx: 3, fill: ret >= 0 ? '#2F7D4F' : '#BC002D',
      opacity: partial ? .55 : 1, stroke: '#1B1B1B', 'stroke-width': 2, 'stroke-dasharray': partial ? '5 3' : '' }, g);
    el('text', { x: cx(i), y: ret >= 0 ? top - 7 : y(ret) + 16, 'text-anchor': 'middle', 'font-size': 12.5, 'font-weight': 700 }, g).textContent = (ret > 0 ? '+' : '') + ret.toFixed(0) + '%';
    el('text', { x: cx(i), y: H - 14, 'text-anchor': 'middle', 'font-size': 12, 'font-weight': 700 }, g).textContent = yr + (partial ? '*' : '');
    el('rect', { x: cx(i) - bw / 2, y: 20, width: bw, height: H - 40, fill: 'transparent' }, g);
    g.addEventListener('pointerenter', () => showPop(pop, stage, svg, cx(i), y(Math.max(ret, infl[yr] || 0)), `<div class="k">${yr}${partial ? ' · so far' : ''}</div>
      <div class="v">${ret > 0 ? '+' : ''}${ret.toFixed(1)}%</div><div class="r">Nifty 50 closed at <b>${close.toLocaleString('en-IN')}</b></div>
      <div class="r">Inflation averaged <b>${(infl[yr] || 0).toFixed(2)}%</b></div>
      <div class="r">After inflation: <b style="color:${real >= 0 ? '#2F7D4F' : '#BC002D'}">${real > 0 ? '+' : ''}${real.toFixed(1)} points</b></div>
      ${EV[yr] || EV[yr + '*'] ? `<div class="r">${EV[yr] || EV[yr + '*']}</div>` : ''}`));
    g.addEventListener('pointerleave', () => hidePop(pop));
  });
  el('polyline', { points: N.map((r, i) => cx(i) + ',' + y(infl[r[0]] || 0)).join(' '), fill: 'none', stroke: '#F2C230', 'stroke-width': 4 }, svg);
  N.forEach((r, i) => el('circle', { cx: cx(i), cy: y(infl[r[0]] || 0), r: 6, fill: '#F2C230', stroke: '#1B1B1B', 'stroke-width': 2.5, 'pointer-events': 'none' }, svg));
  el('rect', { x: x0, y: 4, width: 20, height: 12, fill: '#2F7D4F', stroke: '#1B1B1B' }, svg);
  el('text', { x: x0 + 28, y: 14, 'font-size': 12, 'font-weight': 700 }, svg).textContent = 'Nifty 50 return that year';
  el('circle', { cx: x0 + 250, cy: 10, r: 6, fill: '#F2C230', stroke: '#1B1B1B', 'stroke-width': 2.5 }, svg);
  el('text', { x: x0 + 262, y: 14, 'font-size': 12, 'font-weight': 700 }, svg).textContent = 'Average inflation that year';
})();
