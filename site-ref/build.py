"""Gera o site da Praxe (pasta docs/, publicada pelo GitHub Pages) a partir dos textos em site-ref/artigos/.

Uso: python3 site-ref/build.py
Cada artigo é um arquivo .html em site-ref/artigos/ que começa com um comentário JSON:
<!-- {"slug": "...", "title": "...", "desc": "...", "tag": "...", "art": "clock", "date": "2026-12-03", "min": 8, "normas": ["..."]} -->
e segue com o corpo em HTML (h2, p, ul, table...). O sumário é montado a partir dos h2.
"""
import json, pathlib, re, html

REF = pathlib.Path(__file__).resolve().parent
SITE = REF.parent / "docs"
URL = "https://praxeconsultoria.com.br"
EMAIL = "contato@praxeconsultoria.com.br"
FONE = "(61) 99323-8969"
ZAP = "5561993238969"  # WhatsApp da Praxe: só dígitos, com 55 e DDD. Vai também para a /consulta/.
INSTA = "praxe.consultoria"
MESES = "jan fev mar abr mai jun jul ago set out nov dez".split()
GOOGLE_VERIFY = ""  # código da meta google-site-verification do Search Console, se a verificação for por meta tag
UMAMI_ID = ""  # ID do site no Umami Cloud (cloud.umami.is). Vazio = medidor desligado e nada é carregado.
BING_VERIFY = ""    # código msvalidate.01 do Bing Webmaster Tools
AI_BOTS = ["GPTBot", "OAI-SearchBot", "ChatGPT-User", "ClaudeBot", "Claude-SearchBot", "Claude-User", "PerplexityBot", "Perplexity-User", "Google-Extended", "Applebot-Extended", "CCBot", "Bingbot"]
LOGO = '<svg viewBox="0 0 30 30" aria-hidden="true"><rect width="30" height="30" rx="3" fill="#3e68c6"/><path d="M9 23V8h7.2a4.6 4.6 0 0 1 0 9.2H9" fill="none" stroke="#fff" stroke-width="2.4"/></svg>'
FONTS = '<link rel="preconnect" href="https://fonts.googleapis.com">\n<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>\n<link href="https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600&family=Schibsted+Grotesk:wght@400;500;600;700&display=swap" rel="stylesheet">'

ORG = {"@type": "ProfessionalService", "@id": URL + "/#org", "name": "Praxe Consultoria", "url": URL + "/",
       "logo": URL + "/assets/logo.png", "image": URL + "/assets/og.png", "email": EMAIL, "telephone": "+" + ZAP,
       "sameAs": [f"https://www.instagram.com/{INSTA}/"],
       "description": "Consultoria especializada em contratos administrativos.",
       "address": {"@type": "PostalAddress", "addressLocality": "Brasília", "addressRegion": "DF", "addressCountry": "BR"},
       "areaServed": "BR", "knowsAbout": ["Contratos administrativos", "Lei 14.133/2021", "Execução contratual", "Reajuste e repactuação", "Processo administrativo"]}


def data_br(iso):
    a, m, d = iso.split("-")
    return f"{int(d):02d} {MESES[int(m) - 1]} {a}"


def medidor():
    """Medidor de visitas sem cookies (Umami Cloud). Fora do /painel/. Conta cliques para a /consulta/."""
    if not UMAMI_ID:
        return ""
    return (f'<script defer src="https://cloud.umami.is/script.js" data-website-id="{UMAMI_ID}"></script>\n'
            "<script>document.addEventListener('click',function(e){var a=e.target.closest&&e.target.closest('a[href*=\"consulta\"]');"
            "if(a&&window.umami)umami.track('clique_consulta',{de:location.pathname})});</script>\n")


def head(title, desc, path, root, extra="", ld=None, og_type="website", image="assets/og.png", og_title=None, art_meta=""):
    canon = URL + "/" + path
    img = URL + "/" + image
    ogt = html.escape(og_title or title)
    verif = (f'<meta name="google-site-verification" content="{GOOGLE_VERIFY}">\n' if GOOGLE_VERIFY else "") + (f'<meta name="msvalidate.01" content="{BING_VERIFY}">\n' if BING_VERIFY else "")
    lds = "".join(f'<script type="application/ld+json">{json.dumps(x, ensure_ascii=False)}</script>\n' for x in (ld or []))
    return f"""<!doctype html>
<html lang="pt-BR">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1, viewport-fit=cover">
<meta name="claude:viewport-fit-sides" content="cover">
<title>{html.escape(title)}</title>
<meta name="description" content="{html.escape(desc)}">
<link rel="canonical" href="{canon}">
<meta name="robots" content="index,follow,max-image-preview:large">
<meta property="og:site_name" content="Praxe Consultoria">
<meta property="og:locale" content="pt_BR">
<meta property="og:type" content="{og_type}">
<meta property="og:title" content="{ogt}">
<meta property="og:description" content="{html.escape(desc)}">
<meta property="og:url" content="{canon}">
<meta property="og:image" content="{img}">
<meta property="og:image:secure_url" content="{img}">
<meta property="og:image:type" content="{'image/png' if image.endswith('.png') else 'image/jpeg'}">
<meta property="og:image:width" content="1200">
<meta property="og:image:height" content="630">
<meta property="og:image:alt" content="{ogt}">
{art_meta}<meta name="twitter:card" content="summary_large_image">
<meta name="twitter:title" content="{ogt}">
<meta name="twitter:description" content="{html.escape(desc)}">
<meta name="twitter:image" content="{img}">
<meta name="theme-color" content="#eef3f9">
{verif}<link rel="icon" href="{root}favicon.svg" type="image/svg+xml">
<link rel="apple-touch-icon" href="{root}assets/apple-touch-icon.png">
<link rel="alternate" type="application/rss+xml" title="Análises | Praxe Consultoria" href="{URL}/feed.xml">
{FONTS}
<link rel="stylesheet" href="{root}assets/praxe.css">
{extra}{lds}{medidor()}</head>
<body>
"""


def header(root, here=""):
    cur = lambda k: ' aria-current="page"' if here == k else ""
    return f"""<header class="hd band">
  <div class="in">
    <a class="logo" href="{root}index.html" aria-label="Praxe Consultoria, início">{LOGO}<b>Praxe</b><span>Consultoria</span></a>
    <nav aria-label="Principal">
      <a href="{root}index.html#atuacao">Atuação</a>
      <a href="{root}blog/index.html"{cur('blog')}>Análises</a>
      <a href="{root}consulta/"{cur('consulta')}>Consulta gratuita</a>
      <a href="{root}index.html#sobre">Sobre</a>
      <a class="cta" href="{root}index.html#contato">Fale conosco</a>
    </nav>
  </div>
</header>
"""


def footer(root):
    return f"""<footer class="ft band">
  <div class="in">
    <div class="grid">
      <div><b>Praxe Consultoria</b>Consultoria em contratos administrativos.<br>Brasília, DF</div>
      <div><b>Navegação</b><a href="{root}index.html#atuacao">Atuação</a><a href="{root}blog/index.html">Análises</a><a href="{root}index.html#sobre">Sobre</a><a href="{root}consulta/">Consulta gratuita</a><a href="{root}privacidade/">Privacidade</a></div>
      <div><b>Contato</b><a href="mailto:{EMAIL}">{EMAIL}</a><a href="https://wa.me/{ZAP}" target="_blank" rel="noopener">WhatsApp {FONE}</a><a href="https://www.instagram.com/{INSTA}/" target="_blank" rel="noopener">Instagram @{INSTA}</a></div>
    </div>
    <div class="low"><span>© 2026 Praxe Consultoria</span><span>praxeconsultoria.com.br</span></div>
  </div>
</footer>
<script src="{root}assets/art.js"></script>
"""


def load():
    arts = []
    for f in sorted((REF / "artigos").glob("*.html")):
        raw = f.read_text()
        m = re.match(r"\s*<!--(.*?)-->", raw, re.S)
        a = json.loads(m.group(1))
        a["body"] = raw[m.end():].strip()
        arts.append(a)
    arts.sort(key=lambda a: (a["date"], a.get("ordem", 0)), reverse=True)
    return arts


FOTOS = json.loads((REF / "fotos.json").read_text()) if (REF / "fotos.json").exists() else {}


def pos(f):
    return f' style="object-position:{f["pos"]}"' if f.get("pos") else ""


def foto(slug, root, tone="mist", art="lines", grande=False):
    """Foto do artigo (assets/fotos/, licença livre, créditos em fotos.json); sem foto, cai no desenho antigo."""
    f = FOTOS.get(slug)
    if not f:
        return f'<div class="art" data-art="{art}" data-tone="{tone}"></div>'
    src = f'{root}assets/fotos/{slug}{"" if grande else "-p"}.jpg'
    return f'<div class="art ph"><img src="{src}" alt="{html.escape(f["alt"])}" loading="lazy" decoding="async" width="560" height="315"{pos(f)}></div>'


def credito(slug):
    f = FOTOS.get(slug)
    if not f:
        return ""
    fonte = {"stocksnap": "StockSnap", "rawpixel": "rawpixel", "wikimedia": "Wikimedia Commons"}.get(f["fonte"], f["fonte"])
    quem = f'{html.escape(f["autor"])} / ' if f.get("autor") else ""
    return f'Foto: <a href="{html.escape(f["pagina"])}" rel="noopener nofollow" target="_blank">{quem}{fonte}</a>, {html.escape(f["licenca"])}'


def capa(a):
    """Foto de abertura do artigo; sem foto, mantém o painel de azulejos."""
    if a["slug"] not in FOTOS:
        return f'<div class="wall"><div class="tiles" data-live data-fade="left" data-size="80" data-seed="{len(a["slug"])}"></div></div>'
    f = FOTOS[a["slug"]]
    return (f'<figure class="capa"><img src="../assets/fotos/{a["slug"]}.jpg" alt="{html.escape(f["alt"])}" width="1024" height="576" fetchpriority="high"{pos(f)}>'
            f'<figcaption>{credito(a["slug"])}</figcaption></figure>')


def card(a, rel=""):
    root = "../" if rel == "" else ""
    return (f'<a class="card" data-tag="{html.escape(a["tag"])}" href="{rel}{a["slug"]}.html">{foto(a["slug"], root, art=a["art"])}'
            f'<span class="tag">{a["tag"]}</span><h3>{a["title"]}</h3><p>{a["desc"]}</p>'
            f'<span class="meta">{data_br(a["date"])} · {a["min"]} min de leitura</span></a>')


def slugify(t):
    t = re.sub(r"<.*?>", "", t).lower()
    for a, b in zip("áàâãéêíóôõúç", "aaaaeeiooouc"):
        t = t.replace(a, b)
    return re.sub(r"[^a-z0-9]+", "-", t).strip("-")


def build_article(a, arts):
    toc = []

    def h2(m):
        sid = slugify(m.group(1))
        toc.append((sid, re.sub(r"<.*?>", "", m.group(1))))
        return f'<h2 id="{sid}">{m.group(1)}</h2>'

    body = re.sub(r"<h2>(.*?)</h2>", h2, a["body"])
    sumario = "".join(f'<li><a href="#{i}">{t}</a></li>' for i, t in toc)
    normas = "".join(f"<li>{n}</li>" for n in a.get("normas", []))
    resto = [o for o in arts if o is not a]
    outros = ([o for o in resto if o["tag"] == a["tag"]] + [o for o in resto if o["tag"] != a["tag"]])[:2]
    path = f'blog/{a["slug"]}.html'
    ld = [{"@context": "https://schema.org", "@type": "Article", "headline": a["title"], "description": a["desc"],
           "datePublished": a["date"], "dateModified": a.get("mod", a["date"]), "inLanguage": "pt-BR",
           "mainEntityOfPage": URL + "/" + path, "image": f'{URL}/assets/og/{a["slug"]}.jpg',
           "author": {"@type": "Organization", "name": "Praxe Consultoria", "url": URL + "/"},
           "publisher": {"@id": URL + "/#org", "@type": "Organization", "name": "Praxe Consultoria", "logo": {"@type": "ImageObject", "url": URL + "/assets/logo.png"}},
           "about": a.get("normas", [])},
          {"@context": "https://schema.org", "@type": "BreadcrumbList", "itemListElement": [
              {"@type": "ListItem", "position": 1, "name": "Início", "item": URL + "/"},
              {"@type": "ListItem", "position": 2, "name": "Análises", "item": URL + "/blog/"},
              {"@type": "ListItem", "position": 3, "name": a["title"], "item": URL + "/" + path}]}]
    if a.get("faq"):
        ld.append({"@context": "https://schema.org", "@type": "FAQPage", "mainEntity": [
            {"@type": "Question", "name": q, "acceptedAnswer": {"@type": "Answer", "text": r}} for q, r in a["faq"]]})
    faq = ""
    if a.get("faq"):
        faq = '<h2 id="perguntas-frequentes">Perguntas frequentes</h2>' + "".join(f"<details><summary>{q}</summary><p>{r}</p></details>" for q, r in a["faq"])
        sumario += '<li><a href="#perguntas-frequentes">Perguntas frequentes</a></li>'
    am = f'<meta property="article:published_time" content="{a["date"]}">\n<meta property="article:modified_time" content="{a.get("mod", a["date"])}">\n<meta property="article:section" content="{html.escape(a["tag"])}">\n'
    page = head(f'{a["title"]} | Praxe Consultoria', a["desc"], path, "../", ld=ld, og_type="article", image=f'assets/og/{a["slug"]}.jpg', og_title=a["title"], art_meta=am) + header("../", "blog") + f"""
<main>
<article>
<div class="ahd band{' comfoto' if a["slug"] in FOTOS else ''}"><div class="in"><div class="tx">
  <nav class="crumb" aria-label="Você está em"><a href="../index.html">Início</a> / <a href="index.html">Análises</a></nav>
  <span class="tag">{a["tag"]}</span><h1>{a["title"]}</h1><p>{a["desc"]}</p>
  <div class="meta">Equipe Praxe · <time datetime="{a["date"]}">{data_br(a["date"])}</time> · {a["min"]} min de leitura</div>
</div>{capa(a) if a["slug"] in FOTOS else ''}</div>{'' if a["slug"] in FOTOS else capa(a)}</div>
<div class="band"><div class="alay">
  <aside class="toc"><b>Neste artigo</b><ol>{sumario}</ol>{f'<b>Base normativa</b><ul class="normas">{normas}</ul>' if normas else ''}</aside>
  <div class="body">{body}{faq}
    <aside class="talk"><div><b>Seu contrato tem uma situação parecida?</b><span>Consulte gratuitamente, pelo CNPJ, se a sua empresa tem valores a receber em contratos federais e estaduais.</span></div><a class="btn" href="../consulta/">Fazer a consulta gratuita</a></aside>
    <p class="note">Texto de caráter informativo e geral, elaborado com base na legislação vigente na data de publicação. Não constitui parecer nem substitui a análise do contrato e do caso concreto.</p>
  </div>
</div></div>
</article>
<section class="band" style="padding-block:0 clamp(56px,7vw,96px)"><div class="in"><div class="sechd"><h2 class="h2">Leia também</h2><a class="more" href="index.html">Todas as análises →</a></div><div class="cards two">{"".join(card(o) for o in outros)}</div></div></section>
</main>
""" + footer("../") + "</body>\n</html>\n"
    (SITE / path).write_text(page)


def build_blog_index(arts):
    ld = [{"@context": "https://schema.org", "@type": "Blog", "name": "Análises | Praxe Consultoria", "url": URL + "/blog/",
           "publisher": {"@id": URL + "/#org"}, "inLanguage": "pt-BR",
           "blogPost": [{"@type": "BlogPosting", "headline": a["title"], "url": f'{URL}/blog/{a["slug"]}.html', "datePublished": a["date"]} for a in arts]}]
    tags = sorted({a["tag"] for a in arts}, key=lambda t: (-sum(1 for a in arts if a["tag"] == t), t))
    desc = "Análises técnicas sobre execução, pagamento e equilíbrio econômico-financeiro de contratos administrativos, à luz da Lei 14.133/2021."
    page = head("Análises sobre contratos administrativos | Praxe Consultoria", desc, "blog/", "../", ld=ld) + header("../", "blog") + f"""
<main>
<div class="ahd band"><div class="in"><span class="tag">Análises</span><h1>Contratos administrativos em detalhe</h1><p>{desc}</p></div><div class="wall"><div class="tiles" data-live data-fade="left" data-size="80" data-seed="7"></div></div></div>
<section class="band" style="padding-block:clamp(36px,5vw,72px) clamp(48px,6vw,88px)"><div class="in"><div class="filt" id="filt" role="group" aria-label="Filtrar por tema"><button type="button" aria-pressed="true" data-t="">Todos</button>{"".join(f'<button type="button" aria-pressed="false" data-t="{html.escape(t)}">{html.escape(t)}</button>' for t in tags)}</div><div class="cards" id="cards">{"".join(card(a) for a in arts)}</div></div></section>
</main>
""" + footer("../") + """<script>
document.getElementById('filt').addEventListener('click', e => {
  const b = e.target.closest('button'); if (!b) return;
  document.querySelectorAll('#filt button').forEach(x => x.setAttribute('aria-pressed', x === b));
  document.querySelectorAll('#cards .card').forEach(c => { c.hidden = !!b.dataset.t && c.dataset.tag !== b.dataset.t; });
  window.dispatchEvent(new Event('resize'));
});
</script>
</body>\n</html>\n"""
    (SITE / "blog" / "index.html").write_text(page)


def build_home(arts):
    f = arts[:3]
    tiles = ""
    for i, a in enumerate(f):
        tone = "mist" if i == 0 else "ice"
        tiles += f"""      <a class="tile t{i + 1}" href="blog/{a["slug"]}.html">
        {foto(a["slug"], "", tone=tone, art=a["art"], grande=i == 0)}
        <div class="tx"><span class="tag">{a.get("tagc", a["tag"])}</span><h3>{a.get("curto", a["title"])}</h3><span class="go">→</span></div>
      </a>
"""
    ld = [dict({"@context": "https://schema.org"}, **ORG),
          {"@context": "https://schema.org", "@type": "WebSite", "name": "Praxe Consultoria", "url": URL + "/", "inLanguage": "pt-BR", "publisher": {"@id": URL + "/#org"}}]
    desc = "Consultoria de Brasília especializada em contratos administrativos: execução contratual, equilíbrio econômico-financeiro e processo administrativo."
    page = head("Praxe Consultoria | Contratos administrativos", desc, "", "", extra='<link rel="stylesheet" href="assets/home.css">\n', ld=ld) + header("") + f"""
<main>
<section class="hero">
  <div class="band"><div class="in">
    <div class="txt">
      <h1>Rigor técnico em contratos com o <span>setor público</span>.</h1>
      <p class="sub">Consultoria especializada em contratos administrativos.</p>
      <form class="cq" action="consulta/" method="get">
        <label for="hcnpj">Consulta gratuita: sua empresa tem valores a receber em contratos federais ou estaduais?</label>
        <div class="row"><input id="hcnpj" name="cnpj" inputmode="numeric" autocomplete="off" placeholder="CNPJ da empresa" maxlength="18" required><button class="btn" type="submit">Consultar</button></div>
      </form>
      <a class="alt" href="#contato">ou fale com a Praxe →</a>
    </div>
  </div></div>
  <div class="wall"><div class="tiles" data-live data-palette="soft" data-fade="left" data-size="80" data-seed="5"></div></div>
</section>

<section class="sec band" id="analises">
  <div class="in">
    <div class="sechd"><div><span class="tag">Análises</span><h2 class="h2">Em destaque</h2></div><a class="more" href="blog/index.html">Ver todas as análises →</a></div>
    <div class="mosaic" id="mosaic">
{tiles}      <a class="tile t4" href="blog/index.html">
        {foto("_biblioteca", "", tone="blue", art="lines")}
        <div class="tx"><span class="tag">Biblioteca</span><h3>Todas as análises sobre a Lei 14.133/2021</h3><span class="go">→</span></div>
      </a>
    </div>
  </div>
</section>

<section class="sec band ice" id="atuacao">
  <div class="in">
    <div class="sechd"><div><span class="tag">Atuação</span><h2 class="h2">Áreas de atuação</h2></div></div>
    <div class="sol">
      <div class="it">{foto("_area-execucao", "", grande=True)}<h3>Execução contratual</h3><p>Liquidação, pagamento e obrigações acessórias.</p></div>
      <div class="it">{foto("_area-equilibrio", "", grande=True)}<h3>Equilíbrio econômico-financeiro</h3><p>Reajuste, repactuação e revisão de preços.</p></div>
      <div class="it">{foto("_area-processo", "", grande=True)}<h3>Processo administrativo</h3><p>Requerimentos, defesas e recursos.</p></div>
    </div>
    <p class="cred">Fotos adaptadas. {" · ".join(credito(k).replace("Foto: ", "") for k in ("_area-execucao", "_area-equilibrio", "_area-processo"))}</p>
  </div>
</section>

<section class="sec band" id="sobre">
  <div class="in about">
    <div><span class="tag">Sobre</span><h2 class="h2">A Praxe</h2></div>
    <div>
      <p class="stmt">Uma consultoria de Brasília dedicada às empresas que contratam com a Administração Pública federal, estadual e distrital.</p>
      <ul class="facts">
        <li><b>Especialização</b>Um único tema: o contrato administrativo, da assinatura ao encerramento.</li>
        <li><b>Fundamentação</b>Lei 14.133/2021, normas da SEGES e jurisprudência do TCU.</li>
        <li><b>Confidencialidade</b>Informações do cliente tratadas sob sigilo contratual.</li>
      </ul>
    </div>
  </div>
</section>

<section class="close" id="contato">
  <div class="band"><div class="in">
    <div class="tx">
      <h2>Fale com a Praxe.</h2>
      <p>Atendimento reservado. Retorno em até dois dias úteis.</p>
      <a class="btn" href="https://wa.me/{ZAP}" target="_blank" rel="noopener">Chamar no WhatsApp</a>
      <ul class="ct">
        <li><a href="https://wa.me/{ZAP}" target="_blank" rel="noopener">{FONE}</a></li>
        <li><a href="mailto:{EMAIL}">{EMAIL}</a></li>
        <li><a href="https://www.instagram.com/{INSTA}/" target="_blank" rel="noopener">@{INSTA}</a></li>
      </ul>
    </div>
  </div></div>
  <div class="wall"><div class="tiles" data-live data-palette="blue" data-fade="left" data-size="80" data-seed="9"></div></div>
</section>
<script>
(function(){{var i=document.getElementById('hcnpj');if(!i)return;i.addEventListener('input',function(){{var d=i.value.replace(/\\D/g,'').slice(0,14),o=d.slice(0,2);if(d.length>2)o+='.'+d.slice(2,5);if(d.length>5)o+='.'+d.slice(5,8);if(d.length>8)o+='/'+d.slice(8,12);if(d.length>12)o+='-'+d.slice(12);i.value=o}})}})();
</script>
</main>
""" + footer("") + """<script>
{
  const tiles = [...document.querySelectorAll('#mosaic .tile')];
  let i = 0, paused = false;
  tiles.forEach(t => { t.addEventListener('mouseenter', () => { paused = true; tiles.forEach(x => x.classList.remove('on')); }); t.addEventListener('mouseleave', () => { paused = false; }); });
  if (!matchMedia('(prefers-reduced-motion: reduce)').matches) {
    const cycle = setInterval(() => {
      if (paused) return;
      tiles.forEach(x => x.classList.remove('on'));
      tiles[i % tiles.length].classList.add('on');
      i++;
    }, 3200);
  }
}
</script>
</body>
</html>
"""
    (SITE / "index.html").write_text(page)


def texto(body):
    """Corpo do artigo em texto simples (markdown leve) para o llms-full.txt."""
    t = re.sub(r"<h2>(.*?)</h2>", r"\n## \1\n", body)
    t = re.sub(r"<tr>(.*?)</tr>", lambda m: "| " + " | ".join(re.sub(r"<.*?>", "", c).strip() for c in re.findall(r"<t[hd]>(.*?)</t[hd]>", m.group(1), re.S)) + " |", t, flags=re.S)
    t = re.sub(r"<li>(.*?)</li>", r"- \1", t, flags=re.S)
    t = re.sub(r'<a href="([a-z0-9-]+\.html)">(.*?)</a>', lambda m: f"{m.group(2)} ({URL}/blog/{m.group(1)})", t)
    t = re.sub(r"<sub>(.*?)</sub>", r"\1", t)
    t = html.unescape(re.sub(r"<[^>]+>", "", t))
    return re.sub(r"\n{3,}", "\n\n", t).strip()


def build_consulta():
    """Consulta gratuita por CNPJ (/consulta/) e política de privacidade (/privacidade/)."""
    tpl = (REF / "consulta.html").read_text().replace("{root}", "../").replace("{zap}", ZAP)
    desc = "Consulta gratuita e confidencial: verifique se a sua empresa tem valores a receber em contratos com a União e com os governos estaduais."
    (SITE / "consulta").mkdir(exist_ok=True)
    (SITE / "consulta" / "kit-teste.js").write_text((REF / "kit-teste.js").read_text())  # kit só no modo de teste (CNPJs 99.999.001)
    (SITE / "consulta" / "index.html").write_text(head("Consulta gratuita de valores a receber | Praxe Consultoria", desc, "consulta/", "../") + header("../", "consulta") + tpl + "\n" + footer("../") + "</body>\n</html>\n")
    pv = (REF / "privacidade.html").read_text()
    (SITE / "privacidade").mkdir(exist_ok=True)
    (SITE / "privacidade" / "index.html").write_text(head("Política de Privacidade | Praxe Consultoria", "Como a Praxe Consultoria trata os dados informados no site.", "privacidade/", "../") + header("../") + pv + "\n" + footer("../") + "</body>\n</html>\n")


def build_painel():
    """Painel interno de leads (/painel/): página sem dados, fora do menu, do sitemap e dos buscadores. Os dados só vêm da função praxe-painel com código pessoal."""
    hd = head("Leads da consulta · Praxe", "Uso interno.", "painel/", "../").replace('content="index,follow,max-image-preview:large"', 'content="noindex,nofollow,noarchive"')
    hd = hd.replace(medidor(), "") if medidor() else hd
    hd = hd.replace("</head>", '<meta name="referrer" content="no-referrer">\n</head>')
    (SITE / "painel").mkdir(exist_ok=True)
    (SITE / "painel" / "index.html").write_text(hd + header("../") + (REF / "painel.html").read_text() + "\n" + footer("../") + "</body>\n</html>\n")


def build_misc(arts):
    hoje = max(a.get("mod", a["date"]) for a in arts)
    urls = [("", hoje, "1.0"), ("consulta/", hoje, "0.9"), ("blog/", hoje, "0.8"), ("privacidade/", hoje, "0.2")] + [(f'blog/{a["slug"]}.html', a.get("mod", a["date"]), "0.7") for a in arts]
    sm = '<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n' + "".join(
        f"  <url><loc>{URL}/{u}</loc><lastmod>{d}</lastmod><priority>{p}</priority></url>\n" for u, d, p in urls) + "</urlset>\n"
    (SITE / "sitemap.xml").write_text(sm)
    bots = "".join(f"User-agent: {b}\nAllow: /\n\n" for b in AI_BOTS)
    (SITE / "robots.txt").write_text(f"User-agent: *\nAllow: /\n\n{bots}Sitemap: {URL}/sitemap.xml\n")
    grupos = {}
    for a in arts:
        grupos.setdefault(a["tag"], []).append(a)
    llms = ("# Praxe Consultoria\n\n> Consultoria de Brasília especializada em contratos administrativos com a Administração Pública federal, estadual e distrital. "
            "O site publica análises técnicas sobre execução contratual, pagamento e equilíbrio econômico-financeiro, à luz da Lei 14.133/2021.\n\n"
            f"Contato: {EMAIL}, WhatsApp {FONE}, Instagram @{INSTA}. Os textos têm caráter informativo e geral e não substituem a análise do contrato e do caso concreto. "
            f"Versão integral das análises em texto simples: {URL}/llms-full.txt\n\n")
    for t, g in grupos.items():
        llms += f"## {t}\n\n" + "".join(f'- [{a["title"]}]({URL}/blog/{a["slug"]}.html): {a["desc"]}\n' for a in g) + "\n"
    llms += f"## Institucional\n\n- [Página inicial]({URL}/): áreas de atuação e contato\n- [Todas as análises]({URL}/blog/)\n- [Consulta gratuita por CNPJ]({URL}/consulta/): verificação gratuita e confidencial de valores a receber em contratos com a Administração Pública federal\n"
    (SITE / "llms.txt").write_text(llms)
    full = f"# Praxe Consultoria: análises sobre contratos administrativos\n\nFonte: {URL}/blog/\n\n"
    for a in arts:
        full += f'---\n\n# {a["title"]}\n\nURL: {URL}/blog/{a["slug"]}.html\nPublicado em: {a["date"]}\nBase normativa: {"; ".join(a.get("normas", []))}\n\n{a["desc"]}\n\n{texto(a["body"])}\n\n'
        if a.get("faq"):
            full += "## Perguntas frequentes\n\n" + "".join(f"**{q}**\n{r}\n\n" for q, r in a["faq"])
    (SITE / "llms-full.txt").write_text(full)
    from email.utils import format_datetime
    from datetime import datetime, timezone
    rfc = lambda iso: format_datetime(datetime.fromisoformat(iso).replace(hour=12, tzinfo=timezone.utc))
    items = "".join(f'<item><title>{html.escape(a["title"])}</title><link>{URL}/blog/{a["slug"]}.html</link><guid isPermaLink="true">{URL}/blog/{a["slug"]}.html</guid>'
                    f'<pubDate>{rfc(a["date"])}</pubDate><category>{html.escape(a["tag"])}</category><description>{html.escape(a["desc"])}</description></item>\n' for a in arts)
    (SITE / "feed.xml").write_text('<?xml version="1.0" encoding="UTF-8"?>\n<rss version="2.0" xmlns:atom="http://www.w3.org/2005/Atom"><channel>\n'
        f'<title>Análises | Praxe Consultoria</title><link>{URL}/blog/</link><description>Análises técnicas sobre contratos administrativos.</description><language>pt-BR</language>'
        f'<lastBuildDate>{rfc(hoje)}</lastBuildDate><atom:link href="{URL}/feed.xml" rel="self" type="application/rss+xml"/>\n{items}</channel></rss>\n')
    nf = head("Página não encontrada | Praxe Consultoria", "Página não encontrada.", "404.html", "/").replace('content="index,follow,max-image-preview:large"', 'content="noindex"') + header("/") + \
        '<main><div class="ahd band"><div class="in"><span class="tag">Erro 404</span><h1>Página não encontrada</h1><p>O endereço pode ter mudado. <a href="/">Voltar ao início</a> ou <a href="/blog/">ver as análises</a>.</p></div></div></main>\n' + footer("/") + "</body>\n</html>\n"
    (SITE / "404.html").write_text(nf)


if __name__ == "__main__":
    arts = load()
    for old in (SITE / "blog").glob("*.html"):
        old.unlink()
    for a in arts:
        build_article(a, arts)
    build_blog_index(arts)
    build_home(arts)
    build_consulta()
    build_painel()
    build_misc(arts)
    print("ok:", len(arts), "artigos ->", [a["slug"] for a in arts])
