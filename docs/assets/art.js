// Desenhos animados do site. Cada .art[data-art] e cada .tiles recebe um SVG do tamanho real da caixa.
{
  // tons: [fundo 1, fundo 2, traço forte, traço suave]
  const tones = {
    ice:  ['#e6edf6', '#f1f5fa', '#3e68c6', '#a9bfe4'],
    mist: ['#d6e1ef', '#e6edf6', '#3e68c6', '#8fabd6'],
    blue: ['#3e68c6', '#5f86da', '#ffffff', '#c9d9f7']
  };
  const kinds = {
    // linhas de fluxo
    lines(W, H, c, c2) {
      let s = '';
      for (let i = 0; i < 12; i++) {
        const y = H * (0.2 + i * 0.055), a = H * (0.06 + (i % 4) * 0.025), cls = 'a' + (1 + (i % 3));
        s += `<path class="${cls}" stroke="${i % 3 ? c2 : c}" stroke-opacity="${0.45 + (i % 4) * 0.15}" d="M${-W * .1},${y} C${W * .25},${y - a} ${W * .45},${y + a * 1.6} ${W * .7},${y} S${W * 1.05},${y - a} ${W * 1.15},${y + a * .4}"/>`;
      }
      return `<g class="flow">${s}</g>`;
    },
    // barras (pagamentos por mês)
    bars(W, H, c, c2) {
      const n = 12, g = W * 0.014, bw = (W * 0.72 - g * (n - 1)) / n; let s = '';
      const hs = [.35, .5, .42, .6, .55, .72, .48, .66, .8, .58, .9, .74];
      hs.forEach((h, i) => {
        const x = W * .14 + i * (bw + g), bh = H * .56 * h;
        s += `<rect x="${x}" y="${H * .8 - bh}" width="${bw}" height="${bh}" rx="2" fill="${i === 10 ? c : c2}" style="transform-origin:${x}px ${H * .8}px;animation:grow 4s ${i * .15}s ease-in-out infinite alternate"/>`;
      });
      return s + `<rect x="${W * .14}" y="${H * .8 + 4}" width="${W * .72}" height="1.5" fill="${c2}"/>`;
    },
    // relógio (prazos)
    clock(W, H, c, c2) {
      const r = Math.min(W, H) * .3, cx = W * .5, cy = H * .5; let s = '';
      s += `<circle cx="${cx}" cy="${cy}" r="${r * 1.32}" fill="#fff" fill-opacity=".55"/>`;
      for (let i = 0; i < 60; i++) {
        const a = i / 60 * Math.PI * 2, r1 = r * (i % 5 ? .93 : .82);
        s += `<line x1="${cx + Math.cos(a) * r1}" y1="${cy + Math.sin(a) * r1}" x2="${cx + Math.cos(a) * r}" y2="${cy + Math.sin(a) * r}" stroke="${i % 5 ? c2 : c}" stroke-width="${i % 5 ? 1 : 2}" stroke-linecap="round"/>`;
      }
      s += `<line x1="${cx}" y1="${cy}" x2="${cx}" y2="${cy - r * .72}" stroke="${c}" stroke-width="2.5" stroke-linecap="round" style="transform-origin:${cx}px ${cy}px;animation:spin 14s linear infinite"/>`;
      s += `<line x1="${cx}" y1="${cy}" x2="${cx + r * .46}" y2="${cy}" stroke="${c}" stroke-width="3.5" stroke-linecap="round" style="transform-origin:${cx}px ${cy}px;animation:spin 120s linear infinite"/>`;
      return s + `<circle cx="${cx}" cy="${cy}" r="5" fill="${c}"/>`;
    },
    // calendário (prescrição: meses passando)
    grid(W, H, c, c2) {
      const cols = Math.max(7, Math.round(W / 40)), rows = Math.max(3, Math.round(H / 44));
      const cell = Math.min(W * .8 / cols, H * .7 / rows), ox = (W - cols * cell) / 2, oy = (H - rows * cell) / 2; let s = '';
      let seed = 11;
      const rnd = () => (seed = seed * 16807 % 2147483647) / 2147483647;
      for (let y = 0; y < rows; y++) for (let x = 0; x < cols; x++) {
        const hit = rnd() < .14;
        s += `<rect x="${ox + x * cell + cell * .16}" y="${oy + y * cell + cell * .16}" width="${cell * .68}" height="${cell * .68}" rx="3" fill="${hit ? c : c2}" fill-opacity="${hit ? 1 : .55}"${hit ? ` style="animation:blink 4s ${(rnd() * 3).toFixed(2)}s ease-in-out infinite"` : ''}/>`;
      }
      return s;
    },
    // arcos (as colunatas de Brasília)
    arcs(W, H, c, c2) {
      const bay = Math.max(40, W / 8), base = H * .82; let s = '';
      for (let x = -bay; x < W + bay * 2; x += bay) s += `<path d="M${x},${base} L${x},${H * .5} C${x},${H * .16} ${x + bay},${H * .16} ${x + bay},${H * .5} L${x + bay},${base}" fill="none" stroke="${c2}" stroke-width="1.6"/>`;
      return `<g class="flow"><g class="a2">${s}</g></g><rect x="0" y="${base}" width="${W}" height="1.5" fill="${c}"/>`;
    }
  };

  // Azulejos: um módulo geométrico só, girado ao acaso, como nos painéis de Brasília.
  const modules = {
    quarter: (s, a) => `<path d="M0,0 H${s} A${s},${s} 0 0 1 0,${s} Z" fill="${a}"/>`,
    ring: (s, a) => `<path d="M0,${s} A${s},${s} 0 0 1 ${s},0 V${s * .46} A${s * .54},${s * .54} 0 0 0 ${s * .46},${s} Z" fill="${a}"/>`,
    pair: (s, a) => `<path d="M0,0 H${s / 2} A${s / 2},${s / 2} 0 0 1 0,${s / 2} Z" fill="${a}"/><path d="M${s},${s} H${s / 2} A${s / 2},${s / 2} 0 0 1 ${s},${s / 2} Z" fill="${a}"/>`
  };
  const palettes = {
    soft: { inks: ['#b9cbe7', '#b9cbe7', '#b9cbe7', '#cfdcee', '#cfdcee', '#8fabd3', '#8fabd3', '#3e68c6', '#ffffff', '#ffffff'], line: '#e1e9f3' },
    blue: { inks: ['#5079d2', '#5079d2', '#5079d2', '#3559b3', '#3559b3', '#6b90de', '#6b90de', '#c3d3f2'], line: '#4a72cd' }
  };
  const drawTiles = el => {
    const W = el.clientWidth, H = el.clientHeight;
    if (!W || !H) return;
    const target = +el.dataset.size || 72;
    const cols = Math.max(2, Math.round(W / target)), s = W / cols, rows = Math.ceil(H / s);
    const p = palettes[el.dataset.palette || 'soft'], mod = modules[el.dataset.module || 'quarter'];
    const fade = el.dataset.fade, empty = +(el.dataset.empty || .12);
    let seed = +el.dataset.seed || 5;
    const rnd = () => (seed = seed * 16807 % 2147483647) / 2147483647;
    const cid = 'tc' + (el.dataset.seed || 5) + Math.round(s * 10);
    let out = `<defs><clipPath id="${cid}"><rect width="${s}" height="${s}"/></clipPath></defs>`;
    for (let y = 0; y < rows; y++) for (let x = 0; x < cols; x++) {
      const ink = p.inks[Math.floor(rnd() * p.inks.length)], rot = Math.floor(rnd() * 4) * 90, r = rnd();
      // com data-fade="left" o painel vai rareando para a esquerda, até sumir no fundo
      const t = cols > 1 ? x / (cols - 1) : 1;
      const blank = fade === 'left' ? Math.max(empty, 1 - t * 1.5) : empty;
      const grid = fade === 'left' ? Math.min(1, t * 2.2) : 1;
      out += `<g transform="translate(${x * s},${y * s})" clip-path="url(#${cid})">` +
        (r < blank ? '' : `<g data-r="${rot}" style="transform-origin:${s / 2}px ${s / 2}px;transform:rotate(${rot}deg)">${mod(s, ink)}</g>`) +
        `<rect width="${s}" height="${s}" fill="none" stroke="${p.line}" stroke-opacity="${grid}" stroke-width="1"/></g>`;
    }
    el.innerHTML = `<svg viewBox="0 0 ${W} ${H}" width="${W}" height="${H}" aria-hidden="true">${out}</svg>`;
  };
  // de tempos em tempos um azulejo gira um quarto de volta
  const still = matchMedia('(prefers-reduced-motion: reduce)').matches;
  const turnOne = () => {
    document.querySelectorAll('.tiles[data-live]').forEach(el => {
      const gs = el.querySelectorAll('g[data-r]');
      if (!gs.length) return;
      const g = gs[Math.floor(Math.random() * gs.length)];
      const r = +g.dataset.r + 90;
      g.dataset.r = r;
      g.style.transform = `rotate(${r}deg)`;
    });
  };
  if (!still) setInterval(turnOne, 1400);

  const style = document.createElement('style');
  style.textContent = '@keyframes grow{from{transform:scaleY(.72)}to{transform:scaleY(1)}}@keyframes spin{to{transform:rotate(360deg)}}@keyframes blink{0%,100%{fill-opacity:1}50%{fill-opacity:.3}}';
  document.head.appendChild(style);
  const paint = el => {
    const W = el.clientWidth, H = el.clientHeight;
    if (!W || !H) return;
    const t = tones[el.dataset.tone || 'ice'], k = kinds[el.dataset.art] || kinds.lines, id = 'g' + Math.round(W) + 'x' + Math.round(H) + (el.dataset.tone || 'ice');
    el.innerHTML = `<svg viewBox="0 0 ${W} ${H}" width="${W}" height="${H}" aria-hidden="true"><defs><linearGradient id="${id}" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="${t[0]}"/><stop offset="1" stop-color="${t[1]}"/></linearGradient></defs><rect width="${W}" height="${H}" fill="url(#${id})"/>${k(W, H, t[2], t[3])}</svg>`;
  };
  const artObserver = new ResizeObserver(es => es.forEach(e => (e.target.classList.contains('tiles') ? drawTiles : paint)(e.target)));
  document.querySelectorAll('.art:not(.ph),.tiles').forEach(el => artObserver.observe(el));
}
