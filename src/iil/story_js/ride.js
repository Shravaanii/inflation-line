/* ---------- The ride: the line, hover pop-ups, and a newspaper story for every turning point ---------- */
(function () {
  const svg = document.getElementById('route'), W = 1160, H = 340, x0 = 40, x1 = 1120,
    pop = document.getElementById('routePop'), stage = document.getElementById('routeStage');
  const vmax = Math.max(10, Math.ceil(Math.max(...S.map(d => d[1])))), vmin = Math.min(0, Math.floor(Math.min(...S.map(d => d[1]))));
  const y = v => H - 40 - (v - vmin) / (vmax - vmin) * (H - 80), x = i => x0 + i * (x1 - x0) / (S.length - 1);
  el('rect', { x: 0, y: y(6), width: W, height: y(2) - y(6), fill: '#2F7D4F', opacity: .06 }, svg);
  el('line', { x1: 0, x2: W, y1: y(4), y2: y(4), stroke: '#2F7D4F', 'stroke-dasharray': '6 6' }, svg);
  const ti = S.findIndex(d => d[0] === '2021-04'); el('text', { x: x(Math.max(ti, 0)), y: y(4) + 17, fill: '#2F7D4F', 'font-size': 12, 'font-weight': 700 }, svg).textContent = 'RBI TARGET 4%';
  const idx = m => S.findIndex(d => d[0] === m);
  // year ticks
  S.forEach((d, i) => { if (d[0].endsWith('-01')) el('text', { x: x(i), y: H - 12, 'text-anchor': 'middle', 'font-size': 11, fill: '#5E5850' }, svg).textContent = d[0].slice(0, 4); });
  // where the new CPI series starts
  const ni = idx(D.NEW);
  if (ni > 0) {
    el('line', { x1: x(ni), x2: x(ni), y1: 18, y2: H - 30, stroke: '#5E5850', 'stroke-dasharray': '2 5' }, svg);
    el('text', { x: x(ni) - 6, y: 30, 'text-anchor': 'end', 'font-size': 10.5, 'font-weight': 700, 'letter-spacing': 1, fill: '#5E5850' }, svg).textContent = 'NEW CPI SERIES →';
  }
  el('polyline', { points: S.map((d, i) => x(i) + ',' + y(d[1])).join(' '), fill: 'none', stroke: '#BC002D', 'stroke-width': 6, 'stroke-linejoin': 'round' }, svg);
  const guide = el('line', { y1: 20, y2: H - 26, stroke: '#1B1B1B', 'stroke-width': 1.5, 'stroke-dasharray': '3 4', opacity: 0 }, svg);
  const dot = el('circle', { r: 9, fill: '#F2C230', stroke: '#1B1B1B', 'stroke-width': 3, opacity: 0 }, svg);
  const hit = el('rect', { x: 0, y: 0, width: W, height: H, fill: 'transparent' }, svg);
  function move(ev) {
    const p = svgPt(svg, ev); const i = Math.max(0, Math.min(S.length - 1, Math.round((p.x - x0) / (x1 - x0) * (S.length - 1))));
    const [m, v] = S[i]; const r = MXm[m];
    guide.setAttribute('x1', x(i)); guide.setAttribute('x2', x(i)); guide.setAttribute('opacity', 1);
    dot.setAttribute('cx', x(i)); dot.setAttribute('cy', y(v)); dot.setAttribute('opacity', 1);
    const st = ST.find(s => s[0] === m);
    showPop(pop, stage, svg, x(i), y(v), `<div class="k">${mname(m)}</div><div class="v">${v.toFixed(2)}%</div>
     <div class="r">${v > 6 ? 'Above the RBI\'s 6% limit.' : v < 2 ? 'Below the 2% floor.' : 'Inside the 2–6% band.'}</div>
     ${r && r[3] != null ? `<div class="r">Food <b>${r[3]}%</b>${r[4] != null ? ` · ${r[5]} <b>${r[4]}%</b>` : ''}</div>` : ''}
     ${r && r[1] ? `<div class="r">Fastest riser: <b>${r[1]}</b> (${r[2] > 0 ? '+' : ''}${r[2]}%)</div>` : ''}
     ${st ? `<div class="r" style="color:var(--red2);font-weight:700">Turning point: ${st[1]}. Click its ticket below.</div>` : ''}`);
  }
  hit.addEventListener('pointermove', move);
  hit.addEventListener('pointerleave', () => { pop.classList.remove('show'); guide.setAttribute('opacity', 0); dot.setAttribute('opacity', 0); });

  // turning points: marker on the line + a ticket below
  const boards = document.getElementById('boards'), paper = document.getElementById('paper');
  const tickets = [], marks = []; let lastX = -99, lastBelow = null;
  D.EVS.forEach((e, k) => {
    const i = idx(e.month); if (i < 0) return;
    const cx = x(i), cy = y(e.value);
    const g = el('g', { style: 'cursor:pointer' }, svg);
    const ring = el('circle', { cx, cy, r: 11, fill: '#FAF7F2', stroke: '#1B1B1B', 'stroke-width': 4 }, g);
    const prev = S[Math.max(0, i - 3)][1], next = S[Math.min(S.length - 1, i + 3)][1];
    let below = e.value < (prev + next) / 2 - 0.2;
    const dx = (cx - lastX < 60 && below === lastBelow) ? 24 : 0;
    lastX = cx; lastBelow = below;
    el('text', { x: e.value < 1 ? cx + 34 : cx + dx, y: e.value < 1 ? cy + 5 : (below ? cy + 32 : cy - 19), 'text-anchor': 'middle', 'font-weight': 700, 'font-size': 14 }, g).textContent = e.value.toFixed(1) + '%';
    const b = document.createElement('div'); b.className = 'bd';
    b.innerHTML = `<div class="y">${mname(e.month)}</div><div class="n">${e.name}</div><div class="d">${e.short}</div>`;
    boards.appendChild(b); tickets.push(b); marks.push(ring);
    const open = () => { show(k); paper.scrollIntoView({ behavior: 'smooth', block: 'start' }); };
    b.onclick = open; g.onclick = open;
  });

  function show(k) {
    const e = D.EVS[k];
    tickets.forEach((t, j) => t.classList.toggle('on', j === k));
    marks.forEach((m, j) => { m.setAttribute('fill', j === k ? '#F2C230' : '#FAF7F2'); m.setAttribute('r', j === k ? 14 : 11); });
    const i = idx(e.month), before = i >= 12 ? S[i - 12][1] : null, after = i + 6 < S.length ? S[i + 6][1] : null;
    paper.innerHTML = `
      <div class="mast"><span>THE INFLATION LINE</span><span>Special edition · ${e.kicker}</span><span>${String(k + 1).padStart(2, '0')} / ${String(D.EVS.length).padStart(2, '0')}</span></div>
      <div class="pname">${e.name}</div>
      <h2 class="ph">${e.headline}</h2>
      <div class="pgrid">
        <div class="pcol">
          <h4>What happened</h4><p>${e.what}</p>
          <h4>Why prices moved</h4><p>${e.why}</p>
          <h4>What the RBI did</h4><p>${e.rbi}</p>
        </div>
        <div class="pcol">
          <div class="nums">${e.numbers.map(([a, b]) => `<div><b>${b}</b><span>${a}</span></div>`).join('')}</div>
          <div class="arrow3">
            ${before != null ? `<div><span>A year before</span><b>${before.toFixed(1)}%</b></div>` : ''}
            <div class="now"><span>${mname(e.month)}</span><b>${e.value.toFixed(1)}%</b></div>
            ${after != null ? `<div><span>Six months later</span><b>${after.toFixed(1)}%</b></div>` : '<div><span>Six months later</span><b>…</b></div>'}
          </div>
          <div class="gl"><div class="g"><h5>Who gained</h5><p>${e.gained}</p></div><div class="l"><h5>Who lost</h5><p>${e.lost}</p></div></div>
        </div>
      </div>
      <div class="yh"><h4>Also in the news that year</h4><ul>${e.year.map(h => `<li>${h}</li>`).join('')}</ul></div>
      <div class="pnav"><button id="pv" ${k === 0 ? 'disabled' : ''}>← Earlier</button><button id="nx" ${k === D.EVS.length - 1 ? 'disabled' : ''}>Later →</button></div>`;
    document.getElementById('pv').onclick = () => show(k - 1);
    document.getElementById('nx').onclick = () => show(k + 1);
  }
  show(D.EVS.length - 1);
})();
