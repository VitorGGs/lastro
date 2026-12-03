// Desenhos animados dos blocos e cartões. Cada .art[data-art] recebe um SVG do tamanho real da caixa.
{
  const tones = { deep: ['#061a33', '#0b2a52'], blue: ['#1840e0', '#2251ff'], mid: ['#0b2a52', '#123a6e'], ice: ['#dfe8f7', '#eef3fb'] };
  const kinds = {
    // linhas de fluxo (prazos correndo)
    lines(W, H, c) {
      let s = '';
      for (let i = 0; i < 14; i++) {
        const y = H * (0.18 + i * 0.05), a = H * (0.06 + (i % 4) * 0.025), cls = 'a' + (1 + (i % 3));
        s += `<path class="${cls}" stroke="${c}" stroke-opacity="${0.18 + (i % 5) * 0.12}" d="M${-W * .1},${y} C${W * .25},${y - a} ${W * .45},${y + a * 1.6} ${W * .7},${y} S${W * 1.05},${y - a} ${W * 1.15},${y + a * .4}"/>`;
      }
      return `<g class="flow">${s}</g>`;
    },
    // barras (pagamentos por mês)
    bars(W, H, c) {
      const n = 12, g = W * 0.012, bw = (W * 0.8 - g * (n - 1)) / n; let s = '';
      const hs = [.35, .5, .42, .6, .55, .72, .48, .66, .8, .58, .9, .74];
      hs.forEach((h, i) => {
        const x = W * .1 + i * (bw + g), bh = H * .62 * h;
        s += `<rect x="${x}" y="${H * .82 - bh}" width="${bw}" height="${bh}" fill="${c}" fill-opacity="${i === 10 ? 1 : .35}" style="transform-origin:${x}px ${H * .82}px;animation:grow 4s ${i * .15}s ease-in-out infinite alternate"/>`;
      });
      return s + `<rect x="${W * .1}" y="${H * .82}" width="${W * .8}" height="1.5" fill="${c}" fill-opacity=".6"/>`;
    },
    // relógio / calendário (prazos)
    clock(W, H, c) {
      const r = Math.min(W, H) * .3, cx = W * .62, cy = H * .52; let s = '';
      for (let i = 0; i < 60; i++) {
        const a = i / 60 * Math.PI * 2, r1 = r * (i % 5 ? .92 : .82);
        s += `<line x1="${cx + Math.cos(a) * r1}" y1="${cy + Math.sin(a) * r1}" x2="${cx + Math.cos(a) * r}" y2="${cy + Math.sin(a) * r}" stroke="${c}" stroke-opacity="${i % 5 ? .35 : .9}" stroke-width="${i % 5 ? 1 : 2}"/>`;
      }
      s += `<circle cx="${cx}" cy="${cy}" r="${r * 1.25}" fill="none" stroke="${c}" stroke-opacity=".15"/>`;
      s += `<line x1="${cx}" y1="${cy}" x2="${cx}" y2="${cy - r * .75}" stroke="${c}" stroke-width="2.5" style="transform-origin:${cx}px ${cy}px;animation:spin 12s linear infinite"/>`;
      s += `<line x1="${cx}" y1="${cy}" x2="${cx + r * .5}" y2="${cy}" stroke="${c}" stroke-width="3" style="transform-origin:${cx}px ${cy}px;animation:spin 90s linear infinite"/>`;
      return s + `<circle cx="${cx}" cy="${cy}" r="4" fill="${c}"/>`;
    },
    // grade de documentos (notas conferidas)
    grid(W, H, c) {
      const cols = Math.max(6, Math.round(W / 34)), rows = Math.max(4, Math.round(H / 34)), cw = W / cols, ch = H / rows; let s = '';
      let seed = 7;
      const rnd = () => (seed = seed * 16807 % 2147483647) / 2147483647;
      for (let y = 0; y < rows; y++) for (let x = 0; x < cols; x++) {
        const hit = rnd() < .12;
        s += `<rect x="${x * cw + cw * .22}" y="${y * ch + ch * .22}" width="${cw * .56}" height="${ch * .56}" fill="${c}" fill-opacity="${hit ? .95 : .14}"${hit ? ` style="animation:blink 3.6s ${(rnd() * 3).toFixed(2)}s ease-in-out infinite"` : ''}/>`;
      }
      return s;
    },
    // arcos (Brasília / instituições)
    arcs(W, H, c) {
      const bay = Math.max(36, W / 9), base = H * .86; let s = '';
      for (let x = -bay; x < W + bay; x += bay) s += `<path d="M${x},${base} L${x},${H * .45} C${x},${H * .12} ${x + bay},${H * .12} ${x + bay},${H * .45} L${x + bay},${base}" fill="none" stroke="${c}" stroke-opacity=".55" stroke-width="1.4"/>`;
      return `<g class="flow"><g class="a2">${s}</g></g><rect x="0" y="${base}" width="${W}" height="1.5" fill="${c}" fill-opacity=".7"/>`;
    }
  };
  const style = document.createElement('style');
  style.textContent = '@keyframes grow{from{transform:scaleY(.7)}to{transform:scaleY(1)}}@keyframes spin{to{transform:rotate(360deg)}}@keyframes blink{0%,100%{fill-opacity:.95}50%{fill-opacity:.25}}';
  document.head.appendChild(style);
  const paint = el => {
    const W = el.clientWidth, H = el.clientHeight;
    if (!W || !H) return;
    const t = tones[el.dataset.tone || 'deep'], k = kinds[el.dataset.art] || kinds.lines;
    const ink = el.dataset.tone === 'ice' ? '#2251ff' : (el.dataset.tone === 'blue' ? '#ffffff' : '#7fb2ff');
    el.innerHTML = `<svg viewBox="0 0 ${W} ${H}" width="${W}" height="${H}" aria-hidden="true"><defs><linearGradient id="g${W}${H}" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="${t[0]}"/><stop offset="1" stop-color="${t[1]}"/></linearGradient></defs><rect width="${W}" height="${H}" fill="url(#g${W}${H})"/>${k(W, H, ink)}</svg>`;
  };
  const artObserver = new ResizeObserver(es => es.forEach(e => paint(e.target)));
  document.querySelectorAll('.art').forEach(el => artObserver.observe(el));
}
