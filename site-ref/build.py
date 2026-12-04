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
MESES = "jan fev mar abr mai jun jul ago set out nov dez".split()
LOGO = '<svg viewBox="0 0 30 30" aria-hidden="true"><rect width="30" height="30" rx="3" fill="#3e68c6"/><path d="M9 23V8h7.2a4.6 4.6 0 0 1 0 9.2H9" fill="none" stroke="#fff" stroke-width="2.4"/></svg>'
FONTS = '<link rel="preconnect" href="https://fonts.googleapis.com">\n<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>\n<link href="https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600&family=Schibsted+Grotesk:wght@400;500;600;700&display=swap" rel="stylesheet">'

ORG = {"@type": "ProfessionalService", "@id": URL + "/#org", "name": "Praxe Consultoria", "url": URL + "/",
       "logo": URL + "/assets/logo.png", "image": URL + "/assets/og.png", "email": EMAIL,
       "description": "Consultoria especializada em contratos administrativos de serviços continuados.",
       "address": {"@type": "PostalAddress", "addressLocality": "Brasília", "addressRegion": "DF", "addressCountry": "BR"},
       "areaServed": "BR", "knowsAbout": ["Contratos administrativos", "Lei 14.133/2021", "Execução contratual", "Reajuste e repactuação", "Processo administrativo"]}


def data_br(iso):
    a, m, d = iso.split("-")
    return f"{int(d):02d} {MESES[int(m) - 1]} {a}"


def head(title, desc, path, root, extra="", ld=None, og_type="website"):
    canon = URL + "/" + path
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
<meta property="og:title" content="{html.escape(title)}">
<meta property="og:description" content="{html.escape(desc)}">
<meta property="og:url" content="{canon}">
<meta property="og:image" content="{URL}/assets/og.png">
<meta name="twitter:card" content="summary_large_image">
<meta name="theme-color" content="#eef3f9">
<link rel="icon" href="{root}favicon.svg" type="image/svg+xml">
{FONTS}
<link rel="stylesheet" href="{root}assets/praxe.css">
{extra}{lds}</head>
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
      <div><b>Contato</b><a href="mailto:{EMAIL}">{EMAIL}</a></div>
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


def card(a, rel=""):
    return (f'<a class="card" href="{rel}{a["slug"]}.html"><div class="art" data-art="{a["art"]}" data-tone="mist"></div>'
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
    outros = [o for o in arts if o is not a][:2]
    path = f'blog/{a["slug"]}.html'
    ld = [{"@context": "https://schema.org", "@type": "Article", "headline": a["title"], "description": a["desc"],
           "datePublished": a["date"], "dateModified": a.get("mod", a["date"]), "inLanguage": "pt-BR",
           "mainEntityOfPage": URL + "/" + path, "image": URL + "/assets/og.png",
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
    page = head(f'{a["title"]} | Praxe Consultoria', a["desc"], path, "../", ld=ld, og_type="article") + header("../", "blog") + f"""
<main>
<article>
<div class="ahd band"><div class="in">
  <nav class="crumb" aria-label="Você está em"><a href="../index.html">Início</a> / <a href="index.html">Análises</a></nav>
  <span class="tag">{a["tag"]}</span><h1>{a["title"]}</h1><p>{a["desc"]}</p>
  <div class="meta">Equipe Praxe · <time datetime="{a["date"]}">{data_br(a["date"])}</time> · {a["min"]} min de leitura</div>
</div><div class="wall"><div class="tiles" data-live data-fade="left" data-size="80" data-seed="{len(a["slug"])}"></div></div></div>
<div class="band"><div class="alay">
  <aside class="toc"><b>Neste artigo</b><ol>{sumario}</ol>{f'<b>Base normativa</b><ul class="normas">{normas}</ul>' if normas else ''}</aside>
  <div class="body">{body}{faq}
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
    desc = "Análises técnicas sobre execução, pagamento e equilíbrio econômico-financeiro de contratos administrativos, à luz da Lei 14.133/2021."
    page = head("Análises sobre contratos administrativos | Praxe Consultoria", desc, "blog/", "../", ld=ld) + header("../", "blog") + f"""
<main>
<div class="ahd band"><div class="in"><span class="tag">Análises</span><h1>Contratos administrativos em detalhe</h1><p>{desc}</p></div><div class="wall"><div class="tiles" data-live data-fade="left" data-size="80" data-seed="7"></div></div></div>
<section class="band" style="padding-block:clamp(48px,6vw,88px)"><div class="in"><div class="cards">{"".join(card(a) for a in arts)}</div></div></section>
</main>
""" + footer("../") + "</body>\n</html>\n"
    (SITE / "blog" / "index.html").write_text(page)


def build_home(arts):
    f = arts[:3]
    tiles = ""
    for i, a in enumerate(f):
        tone = "mist" if i == 0 else "ice"
        tiles += f"""      <a class="tile t{i + 1}" href="blog/{a["slug"]}.html">
        <div class="art" data-art="{a["art"]}" data-tone="{tone}"></div>
        <div class="tx"><span class="tag">{a.get("tagc", a["tag"])}</span><h3>{a.get("curto", a["title"])}</h3><span class="go">→</span></div>
      </a>
"""
    ld = [dict({"@context": "https://schema.org"}, **ORG),
          {"@context": "https://schema.org", "@type": "WebSite", "name": "Praxe Consultoria", "url": URL + "/", "inLanguage": "pt-BR", "publisher": {"@id": URL + "/#org"}}]
    desc = "Consultoria de Brasília especializada em contratos administrativos de serviços continuados: execução contratual, equilíbrio econômico-financeiro e processo administrativo."
    page = head("Praxe Consultoria | Contratos administrativos", desc, "", "", extra='<link rel="stylesheet" href="assets/home.css">\n', ld=ld) + header("") + f"""
<main>
<section class="hero">
  <div class="band"><div class="in">
    <div class="txt">
      <h1>Rigor técnico em contratos com o <span>setor público</span>.</h1>
      <p class="sub">Consultoria especializada em contratos administrativos de serviços continuados.</p>
      <a class="btn" href="#contato">Fale com a Praxe</a>
    </div>
  </div></div>
  <div class="wall"><div class="tiles" data-live data-palette="soft" data-fade="left" data-size="80" data-seed="5"></div></div>
</section>

<section class="sec band" id="analises">
  <div class="in">
    <div class="sechd"><div><span class="tag">Análises</span><h2 class="h2">Em destaque</h2></div><a class="more" href="blog/index.html">Ver todas as análises →</a></div>
    <div class="mosaic" id="mosaic">
{tiles}      <a class="tile t4" href="blog/index.html">
        <div class="art" data-art="lines" data-tone="blue"></div>
        <div class="tx"><span class="tag">Biblioteca</span><h3>Todas as análises sobre a Lei 14.133/2021</h3><span class="go">→</span></div>
      </a>
    </div>
  </div>
</section>

<section class="sec band ice" id="atuacao">
  <div class="in">
    <div class="sechd"><div><span class="tag">Atuação</span><h2 class="h2">Áreas de atuação</h2></div></div>
    <div class="sol">
      <div class="it"><div class="art" data-art="grid" data-tone="mist"></div><h3>Execução contratual</h3><p>Liquidação, pagamento e obrigações acessórias.</p></div>
      <div class="it"><div class="art" data-art="bars" data-tone="mist"></div><h3>Equilíbrio econômico-financeiro</h3><p>Reajuste, repactuação e revisão de preços.</p></div>
      <div class="it"><div class="art" data-art="arcs" data-tone="mist"></div><h3>Processo administrativo</h3><p>Requerimentos, defesas e recursos.</p></div>
    </div>
  </div>
</section>

<section class="sec band" id="sobre">
  <div class="in about">
    <div><span class="tag">Sobre</span><h2 class="h2">A Praxe</h2></div>
    <div>
      <p class="stmt">Uma consultoria de Brasília dedicada às empresas que prestam serviços continuados à Administração Pública federal e distrital.</p>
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
      <a class="btn" href="mailto:{EMAIL}">Escrever para a Praxe</a>
      <a class="mail" href="mailto:{EMAIL}">{EMAIL}</a>
    </div>
  </div></div>
  <div class="wall"><div class="tiles" data-live data-palette="blue" data-fade="left" data-size="80" data-seed="9"></div></div>
</section>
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


def build_consulta():
    """Consulta gratuita por CNPJ (/consulta/) e política de privacidade (/privacidade/)."""
    tpl = (REF / "consulta.html").read_text().replace("{root}", "../")
    desc = "Consulta gratuita e confidencial: verifique se a sua empresa tem valores a receber em contratos com a Administração Pública federal."
    (SITE / "consulta").mkdir(exist_ok=True)
    (SITE / "consulta" / "index.html").write_text(head("Consulta gratuita de valores a receber | Praxe Consultoria", desc, "consulta/", "../") + header("../", "consulta") + tpl + "\n" + footer("../") + "</body>\n</html>\n")
    pv = (REF / "privacidade.html").read_text()
    (SITE / "privacidade").mkdir(exist_ok=True)
    (SITE / "privacidade" / "index.html").write_text(head("Política de Privacidade | Praxe Consultoria", "Como a Praxe Consultoria trata os dados informados no site.", "privacidade/", "../") + header("../") + pv + "\n" + footer("../") + "</body>\n</html>\n")


def build_misc(arts):
    hoje = max(a.get("mod", a["date"]) for a in arts)
    urls = [("", hoje, "1.0"), ("consulta/", hoje, "0.9"), ("blog/", hoje, "0.8"), ("privacidade/", hoje, "0.2")] + [(f'blog/{a["slug"]}.html', a.get("mod", a["date"]), "0.7") for a in arts]
    sm = '<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n' + "".join(
        f"  <url><loc>{URL}/{u}</loc><lastmod>{d}</lastmod><priority>{p}</priority></url>\n" for u, d, p in urls) + "</urlset>\n"
    (SITE / "sitemap.xml").write_text(sm)
    (SITE / "robots.txt").write_text(f"User-agent: *\nAllow: /\n\nSitemap: {URL}/sitemap.xml\n")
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
    build_misc(arts)
    print("ok:", len(arts), "artigos ->", [a["slug"] for a in arts])
