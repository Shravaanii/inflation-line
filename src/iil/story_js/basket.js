/* The basket: the 12 divisions of the new CPI, sized by weight, coloured by inflation. */
(function () {
  const svg = document.getElementById('bsvg'), pop = document.getElementById('bPop'), stage = document.getElementById('bStage');
  const W = 1160, H = 440, M = D.months, sl = document.getElementById('bs');
  sl.max = M.length - 1; sl.value = M.length - 1;
  const col = v => v == null || isNaN(v) ? '#ddd' : v > 6 ? (v > 10 ? '#9F0027' : '#D9475E') : v < 2 ? (v < 0 ? '#2B6CB0' : '#8FB8DE') : v > 4 ? '#F2C9A0' : '#CFE3D3';
  const ink = v => (v > 6 || v < 0) ? '#fff' : '#1B1B1B';
  const codes = Object.keys(D.groups).sort((a, b) => D.groups[b].weight - D.groups[a].weight);
  const tot = codes.reduce((a, g) => a + D.groups[g].weight, 0);

  // squarified treemap
  function worst(row, side, scale) { const s = row.reduce((a, r) => a + r.a, 0); const mx = Math.max(...row.map(r => r.a)), mn = Math.min(...row.map(r => r.a));
    return Math.max(side * side * mx / (s * s), (s * s) / (side * side * mn)); }
  function squarify(items, x, y, w, h, out) {
    if (!items.length) return;
    const side = Math.min(w, h); let row = [items[0]], i = 1;
    while (i < items.length && worst(row.concat(items[i]), side) <= worst(row, side)) { row.push(items[i]); i++; }
    const s = row.reduce((a, r) => a + r.a, 0);
    if (w >= h) { const rw = s / h; let yy = y; row.forEach(r => { const rh = r.a / rw; out[r.c] = [x, yy, rw, rh]; yy += rh; }); squarify(items.slice(i), x + rw, y, w - rw, h, out); }
    else { const rh = s / w; let xx = x; row.forEach(r => { const rw = r.a / rh; out[r.c] = [xx, y, rw, rh]; xx += rw; }); squarify(items.slice(i), x, y + rh, w, h - rh, out); }
  }
  const boxes = {}; squarify(codes.map(c => ({ c, a: W * H * D.groups[c].weight / tot })), 0, 0, W, H, boxes);

  const rects = {}, texts = {};
  codes.forEach(g => {
    const [bx, by, bw, bh] = boxes[g], x = bx + 3, yy = by + 3, w = bw - 6, h = bh - 6, grp = el('g', { style: 'cursor:pointer' }, svg);
    rects[g] = el('rect', { x, y: yy, width: Math.max(w, 2), height: Math.max(h, 2), rx: 8, stroke: '#1B1B1B', 'stroke-width': 2.5 }, grp);
    const big = h > 120 && w > 200, mid = !big && w > 90 && h > 56;
    const name = D.groups[g].short;
    const t1 = el('text', { x: x + 12, y: yy + (big ? 28 : mid ? 22 : h / 2 + 4), 'font-weight': 700, 'font-size': big ? 15 : 11.5, 'letter-spacing': .5 }, grp);
    t1.textContent = (big || mid) ? name.toUpperCase() : (w > 46 ? name.split(' ')[0] : '');
    const t2 = (big || mid) ? el('text', { x: x + 12, y: yy + (big ? (h > 200 ? 96 : 74) : 48), 'font-family': 'Noto Serif Display', 'font-weight': 900, 'font-size': big ? (h > 200 ? 62 : 40) : 22 }, grp) : null;
    const t3 = big ? el('text', { x: x + 12, y: yy + h - 14, 'font-size': 12.5 }, grp) : null;
    if (t3) t3.textContent = D.groups[g].weight.toFixed(1) + (w > 330 ? '% of the average household\'s spending' : '% of spending');
    texts[g] = [t1, t2, t3];
    grp.addEventListener('pointermove', ev => { const p = svgPt(svg, ev); const m = M[sl.value], r = D.gy[m][g];
      showPop(pop, stage, svg, p.x, p.y, `<div class="k">${D.groups[g].name} · ${mname(m)}</div><div class="v">${pct(r[0])}</div>
        <div class="r">Share of spending: <b>${D.groups[g].weight.toFixed(2)}%</b></div>
        <div class="r">Adds <b>${r[1].toFixed(2)} points</b> of the ${pct(D.head[m])} headline (${Math.round(100 * r[1] / D.head[m])}% of it).</div>
        ${D.groups[g].note ? `<div class="r">${D.groups[g].note}</div>` : ''}`); });
    grp.addEventListener('pointerleave', () => hidePop(pop));
  });

  // contribution bar: what each division adds to the headline
  const cb = document.getElementById('cbar');
  function draw() {
    const m = M[sl.value];
    codes.forEach(g => { const v = D.gy[m][g][0]; rects[g].setAttribute('fill', col(v)); texts[g].forEach(t => t && t.setAttribute('fill', ink(v)));
      if (texts[g][1]) texts[g][1].textContent = pct(v, 1); });
    document.getElementById('bm').textContent = mname(m);
    document.getElementById('bh').innerHTML = pct(D.head[m]);
    const parts = codes.map(g => [g, D.gy[m][g][1]]).sort((a, b) => b[1] - a[1]), sum = parts.reduce((a, p) => a + Math.max(p[1], 0), 0);
    cb.innerHTML = parts.filter(p => p[1] > 0).map(([g, c]) => `<div style="flex:${c};background:${col(D.gy[m][g][0])};color:${ink(D.gy[m][g][0])}" title="${D.groups[g].name}: ${c.toFixed(2)} points">
      ${c / sum > .07 ? `<b>${c.toFixed(2)}</b><span>${D.groups[g].short}</span>` : ''}</div>`).join('');
    const tags = document.getElementById('tags'); tags.innerHTML = '';
    (D.sy[m] || []).forEach(([n, v]) => { const d = document.createElement('div'); d.className = 'tag';
      d.style.background = col(v); d.style.color = ink(v); d.innerHTML = `<b>${pct(v, 1)}</b><span>${n}</span>`; tags.appendChild(d); });
  }
  sl.oninput = () => { hidePop(pop); draw(); }; draw();
})();
