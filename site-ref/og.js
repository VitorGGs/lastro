// Gera as imagens de compartilhamento (1200x630) de cada artigo em docs/assets/og/<slug>.jpg
// e o ícone apple-touch. Uso: node site-ref/og.js   (requer playwright)
const fs = require('fs'), path = require('path');
const { chromium } = require('playwright');
const REF = __dirname, SITE = path.join(REF, '..', 'docs');
const arts = fs.readdirSync(path.join(REF, 'artigos')).filter(f => f.endsWith('.html')).map(f => {
  const raw = fs.readFileSync(path.join(REF, 'artigos', f), 'utf8');
  return JSON.parse(raw.match(/<!--([\s\S]*?)-->/)[1]);
});
const esc = s => s.replace(/&/g, '&amp;').replace(/</g, '&lt;');
// azulejos em quarto de círculo, como no painel do site; sorteio fixo por slug
function tiles(seed) {
  let x = seed; const rnd = () => (x = (x * 1103515245 + 12345) & 0x7fffffff) / 0x7fffffff;
  const inks = ['#c5d4e7', '#dfe8f3', '#8fa9d6', '#3e68c6', '#b9cbe7'], s = 105; let out = '';
  for (let r = 0; r < 6; r++) for (let c = 0; c < 4; c++) {
    const rot = Math.floor(rnd() * 4) * 90, ink = inks[Math.floor(rnd() * inks.length)], bg = rnd() < .5 ? '#e6edf6' : '#f1f5fa';
    out += `<g transform="translate(${c * s},${r * s})"><rect width="${s}" height="${s}" fill="${bg}"/><path d="M0,0 H${s} A${s},${s} 0 0 1 0,${s} Z" fill="${ink}" transform="rotate(${rot} ${s / 2} ${s / 2})"/></g>`;
  }
  return `<svg width="420" height="630" viewBox="0 0 420 630">${out}</svg>`;
}
const page = a => `<!doctype html><meta charset="utf-8">
<link href="https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600&family=Schibsted+Grotesk:wght@600;700&display=swap" rel="stylesheet">
<style>*{box-sizing:border-box;margin:0}body{width:1200px;height:630px;display:flex;background:#eef3f9;color:#1e2f48;font-family:Inter,sans-serif}
.l{flex:1;padding:64px 56px 56px 72px;display:flex;flex-direction:column}
.logo{display:flex;align-items:center;gap:14px;font:700 28px "Schibsted Grotesk";}.logo span{font:400 20px Inter;color:#5a6a80;margin-left:2px}
.tag{margin-top:auto;font:600 20px Inter;color:#3e68c6;letter-spacing:.02em}
h1{font:700 ${a.t.length > 70 ? 46 : a.t.length > 48 ? 54 : 62}px/1.12 "Schibsted Grotesk";letter-spacing:-.015em;margin-top:18px}
.u{margin-top:28px;font:500 20px Inter;color:#5a6a80}</style>
<div class="l"><div class="logo"><svg width="44" height="44" viewBox="0 0 30 30"><rect width="30" height="30" rx="3" fill="#3e68c6"/><path d="M9 23V8h7.2a4.6 4.6 0 0 1 0 9.2H9" fill="none" stroke="#fff" stroke-width="2.4"/></svg>Praxe<span>Consultoria</span></div>
<div class="tag">${esc(a.tag)}</div><h1>${esc(a.t)}</h1><div class="u">praxeconsultoria.com.br</div></div>${tiles(a.seed)}`;
(async () => {
  const b = await chromium.launch(); const p = await b.newPage({ viewport: { width: 1200, height: 630 } });
  fs.mkdirSync(path.join(SITE, 'assets', 'og'), { recursive: true });
  for (const a of arts) {
    const t = a.curto || a.title;
    await p.setContent(page({ t, tag: a.tag, seed: [...a.slug].reduce((n, ch) => n * 31 + ch.charCodeAt(0) & 0xffffff, 7) }), { waitUntil: 'networkidle' });
    await p.screenshot({ path: path.join(SITE, 'assets', 'og', a.slug + '.jpg'), type: 'jpeg', quality: 88 });
  }
  await p.setViewportSize({ width: 180, height: 180 });
  await p.setContent('<body style="margin:0"><svg width="180" height="180" viewBox="0 0 30 30"><rect width="30" height="30" fill="#3e68c6"/><path d="M9 23V8h7.2a4.6 4.6 0 0 1 0 9.2H9" fill="none" stroke="#fff" stroke-width="2.4"/></svg>');
  await p.screenshot({ path: path.join(SITE, 'assets', 'apple-touch-icon.png') });
  await b.close(); console.log('ok:', arts.length, 'imagens');
})();
