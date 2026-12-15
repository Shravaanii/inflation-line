/* Gold: ₹10,000 in a piggy bank vs ₹10,000 in gold, plus gold vs everyday prices. */
(function () {
  const G = D.growth, sl = document.getElementById('gs'); sl.max = G.length - 1; sl.value = G.findIndex(r => r.start.startsWith('2014')) >= 0 ? G.findIndex(r => r.start.startsWith('2014')) : 0;
  const svg = document.getElementById('gsvg');
  const ground = 330;
  el('line', { x1: 0, y1: ground, x2: 1160, y2: ground, stroke: '#1B1B1B', 'stroke-width': 3 }, svg);
  const pigG = el('g', {}, svg), barG = el('g', {}, svg), lab = el('g', {}, svg);
  function pig(cx, s) { const g = el('g', { transform: `translate(${cx - 22 * s} ${ground - 36 * s}) scale(${s})` }, pigG);
    el('path', { d: 'M8 22c0-7 7-11 15-11 6 0 10 2 12.5 5l3.5-.5c1.2 0 1.6 1 1.4 2l-.6 3.2c-.2.8-.9 1.3-1.7 1.3h-1.4c-.8 2.6-2.6 4.6-5 5.8l.3 3.2h-4.6l-.5-2.2c-1.5.2-3.2.2-4.8 0l-.5 2.2h-4.6l.3-3.6C11 27.2 8 25.2 8 22z', fill: '#F6D7C8', stroke: '#1B1B1B', 'stroke-width': 1.4 }, g);
    el('path', { d: 'M16 13.2l-1.2-4.4 5 2.4z', fill: '#F6D7C8', stroke: '#1B1B1B', 'stroke-width': 1.4 }, g);
    el('rect', { x: 19, y: 13.6, width: 8, height: 2, rx: 1, fill: '#1B1B1B' }, g); el('circle', { cx: 31.5, cy: 18.5, r: 1.3, fill: '#1B1B1B' }, g); }
  function bars(x0, n) { const full = Math.floor(n), part = n - full; let k = 0;
    for (let i = 0; i < Math.ceil(n); i++) { const row = Math.floor(i / 4), colm = i % 4, w = i < full ? 1 : part;
      const bx = x0 + colm * 62 + row * 8, by = ground - 26 - row * 28;
      el('path', { d: `M${bx} ${by + 24} L${bx + 8} ${by} L${bx + 8 + 44 * w} ${by} L${bx + 16 + 44 * w} ${by + 24} Z`, fill: '#F2C230', stroke: '#1B1B1B', 'stroke-width': 2 }, barG); } }
  const txt = (x, y, s, size, w, fill, anchor) => { const t = el('text', { x, y, 'font-size': size, 'font-weight': w || 400, fill: fill || '#1B1B1B', 'text-anchor': anchor || 'middle' }, lab); t.textContent = s; return t; };
  function draw() { pigG.innerHTML = ''; barG.innerHTML = ''; lab.innerHTML = ''; const r = G[sl.value], y0 = r.start.slice(0, 4), y1 = mname(r.end.slice(0, 7));
    const s = 3.6 * Math.sqrt(r.cash_real / 10000) + 0.6; pig(250, s);
    txt(250, 40, 'IN A PIGGY BANK', 13, 700, '#5E5850'); txt(250, 92, rupees(r.cash_real), 46, 900, '#1B1B1B').setAttribute('font-family', 'Noto Serif Display');
    txt(250, 120, `is what ₹10,000 from ${y0} can still buy, in ${y0} prices`, 14, 400, '#5E5850');
    bars(700, r.gold_value / 10000);
    txt(830, 40, 'IN GOLD', 13, 700, '#5E5850'); txt(830, 92, rupees(r.gold_value), 46, 900, '#A8001F').setAttribute('font-family', 'Noto Serif Display');
    txt(830, 120, `is what ₹10,000 of gold bought in ${y0} was worth by ${y1}`, 14, 400, '#5E5850');
    txt(830, 142, `(${rupees(r.gold_real)} in ${y0} prices · each bar = ₹10,000)`, 13, 400, '#5E5850');
    document.getElementById('gy').textContent = y0;
    document.getElementById('gsay').textContent = `Since ${y0}, everyday prices rose ${r.price_rise_pct.toFixed(0)}% and gold rose ${r.gold_rise_pct.toFixed(0)}%. `
      + (r.gold_real > 10000 ? `Gold kept its value and then some; cash in the piggy bank lost ${Math.round(100 - r.cash_real / 100)}% of its buying power.` : `Gold did not keep up with prices over this period.`); }
  sl.oninput = draw; draw();
  // gold vs prices line
  const s2 = document.getElementById('lsvg'), pop = document.getElementById('lPop'), stage = document.getElementById('lStage');
  const L = D.lines, W = 1160, H = 340, x0 = 50, x1 = 1120, lo = 0, hi = Math.ceil(Math.max(...L.map(r => r[1])) / 100) * 100 + 50;
  const x = i => x0 + i * (x1 - x0) / (L.length - 1), y = v => H - 30 - (v - lo) / (hi - lo) * (H - 60);
  for (let v = 100; v <= hi; v += 100) { el('line', { x1: x0, x2: x1, y1: y(v), y2: y(v), stroke: '#E5DED2' }, s2); el('text', { x: x0 - 8, y: y(v) + 4, 'text-anchor': 'end', 'font-size': 11, fill: '#5E5850' }, s2).textContent = v; }
  el('polyline', { points: L.map((r, i) => x(i) + ',' + y(r[1])).join(' '), fill: 'none', stroke: '#D4A017', 'stroke-width': 4 }, s2);
  el('polyline', { points: L.map((r, i) => r[2] == null ? null : x(i) + ',' + y(r[2])).filter(Boolean).join(' '), fill: 'none', stroke: '#BC002D', 'stroke-width': 4 }, s2);
  const li = L.length - 1; el('text', { x: x(li) - 4, y: y(Math.max(...L.slice(-14).map(r => r[1]))) - 10, 'text-anchor': 'end', 'font-weight': 700, fill: '#A8001F', 'font-size': 13 }, s2).textContent = 'GOLD';
  const lc = L.map(r => r[2]).lastIndexOf(L.filter(r => r[2] != null).slice(-1)[0][2]);
  el('text', { x: x(lc) + 6, y: y(L[lc][2]) + 18, 'font-weight': 700, fill: '#BC002D', 'font-size': 13 }, s2).textContent = 'EVERYDAY PRICES (CPI)';
  const guide = el('line', { y1: 10, y2: H - 30, stroke: '#1B1B1B', 'stroke-dasharray': '3 4', opacity: 0 }, s2);
  const hit = el('rect', { x: 0, y: 0, width: W, height: H, fill: 'transparent' }, s2);
  hit.addEventListener('pointermove', ev => { const p = svgPt(s2, ev); const i = Math.max(0, Math.min(li, Math.round((p.x - x0) / (x1 - x0) * li))); const r = L[i];
    guide.setAttribute('x1', x(i)); guide.setAttribute('x2', x(i)); guide.setAttribute('opacity', 1);
    showPop(pop, stage, s2, x(i), y(r[1]), `<div class="k">${mname(r[0])}</div><div class="v">${rupees(r[3])}</div><div class="r">per 10 g (international price in rupees)</div>
      <div class="r">Gold index <b>${r[1].toFixed(0)}</b>${r[2] != null ? ` · Prices index <b>${r[2].toFixed(0)}</b>` : ' · CPI data not available yet'}</div><div class="r">Both start at 100 in January 2014.</div>`); });
  hit.addEventListener('pointerleave', () => { hidePop(pop); guide.setAttribute('opacity', 0); });
})();
