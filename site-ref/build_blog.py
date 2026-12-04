"""Gera as páginas do blog da Praxe (site/blog/) a partir dos artigos abaixo."""
import pathlib
OUT = pathlib.Path(__file__).resolve().parent.parent / "site" / "blog"

HEAD = """<!doctype html>
<html lang="pt-BR">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1, viewport-fit=cover">
<title>{title}</title>
<meta name="description" content="{desc}">
<meta property="og:title" content="{title}">
<meta property="og:description" content="{desc}">
<meta name="theme-color" content="#eef3f9">
<link rel="icon" href="../favicon.svg" type="image/svg+xml">
<link rel="preconnect" href="https://fonts.googleapis.com">
<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link href="https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600&family=Schibsted+Grotesk:wght@400;500;600;700&display=swap" rel="stylesheet">
<link rel="stylesheet" href="../assets/praxe.css">
</head>
<body>
<header class="hd band">
  <div class="in">
    <a class="logo" href="../index.html" aria-label="Praxe Consultoria, início">
      <svg viewBox="0 0 30 30" aria-hidden="true"><rect width="30" height="30" rx="3" fill="#3e68c6"/><path d="M9 23V8h7.2a4.6 4.6 0 0 1 0 9.2H9" fill="none" stroke="#fff" stroke-width="2.4"/></svg>
      <b>Praxe</b><span>Consultoria</span>
    </a>
    <nav>
      <a href="../index.html#solucoes">Soluções</a>
      <a href="../index.html#como">Como trabalhamos</a>
      <a href="index.html" aria-current="page">Conteúdo</a>
      <a class="cta" href="../index.html#contato">Fale conosco</a>
    </nav>
  </div>
</header>
"""
FOOT = """
<footer class="ft band">
  <div class="in">
    <div class="grid">
      <div><b>Praxe Consultoria</b>Consultoria em contratos com a Administração Pública.<br>Brasília, DF</div>
      <div><b>Navegação</b><a href="../index.html#solucoes">Soluções</a><a href="../index.html#como">Como trabalhamos</a><a href="index.html">Conteúdo</a></div>
      <div><b>Contato</b><a href="mailto:contato@praxeconsultoria.com.br">contato@praxeconsultoria.com.br</a></div>
    </div>
    <div class="low"><span>© 2026 Praxe Consultoria</span><span>praxeconsultoria.com.br</span></div>
  </div>
</footer>
<script src="../assets/art.js"></script>
</body>
</html>
"""
CTA = """<div class="endcta"><b>Quer saber se isso acontece nos seus contratos?</b><a class="btn" href="mailto:contato@praxeconsultoria.com.br?subject=An%C3%A1lise%20preliminar">Solicitar análise preliminar</a></div>
<p class="note">Conteúdo informativo, de caráter geral. Não substitui a análise do contrato e do caso concreto.</p>"""

ARTS = [
 dict(slug="prazo-de-pagamento", tag="Prazos", art="clock", date="28 nov 2026", min="5 min",
  title="Qual é o prazo para a Administração pagar uma nota fiscal?",
  desc="O que a Lei 14.133/2021 e a IN SEGES/ME 77/2022 dizem sobre liquidação e pagamento em contratos administrativos.",
  body="""
<p>Quem presta serviço continuado para um órgão público conhece a rotina: o serviço do mês é executado, a nota é emitida, o fiscal atesta e, em algum momento, o dinheiro cai. A pergunta que pouca empresa faz é se esse "algum momento" respeitou o prazo.</p>
<h2>O contrato precisa dizer quando paga</h2>
<p>A Lei 14.133/2021 exige que todo contrato administrativo traga, entre as cláusulas necessárias, o preço, as condições de pagamento e os critérios de atualização monetária entre a data do adimplemento e a do efetivo pagamento (art. 92, V). Ou seja: o prazo e a consequência do atraso não são favor, são parte do contrato.</p>
<h2>O que a regra federal estabelece</h2>
<p>No âmbito federal, a Instrução Normativa SEGES/ME nº 77/2022 organiza a liquidação e o pagamento e a ordem cronológica prevista no art. 141 da lei. Em linhas gerais:</p>
<div class="scroll"><table>
<tr><th>Etapa</th><th>Prazo de referência</th></tr>
<tr><td>Liquidação (conferência e aceite da nota)</td><td>até 10 dias úteis do recebimento da nota fiscal</td></tr>
<tr><td>Pagamento</td><td>até 10 dias úteis após a liquidação</td></tr>
<tr><td>Contratações de pequeno valor</td><td>prazos reduzidos</td></tr>
</table></div>
<p>Somando as etapas, uma nota entregue corretamente deveria, em regra, ser paga em cerca de vinte dias úteis. O contrato pode trazer prazo próprio; vale sempre o que estiver nele, dentro dos limites da norma.</p>
<div class="box"><p>O vencimento de cada nota costuma ficar registrado no próprio sistema do governo (Contratos.gov.br), ao lado da data de liquidação. A data em que o dinheiro saiu está na ordem bancária, publicada no Portal da Transparência.</p></div>
<h2>Por que isso importa</h2>
<p>Quando o pagamento sai depois do vencimento, o contrato normalmente prevê encargos pelo período de atraso. Atrasos de poucas semanas, repetidos mês a mês em um contrato de vários anos, formam um valor que raramente é conferido. Explicamos como esse cálculo funciona em <a href="pagamento-em-atraso.html">Pagamento em atraso: o que o contrato garante ao fornecedor</a>.</p>
"""),
 dict(slug="pagamento-em-atraso", tag="Encargos", art="bars", date="01 dez 2026", min="6 min",
  title="Pagamento em atraso: o que o contrato garante ao fornecedor",
  desc="Como funciona a cláusula de encargos moratórios nos contratos administrativos e como o valor é calculado.",
  body="""
<p>Os modelos de contrato usados pela Administração federal trazem uma cláusula que muitas empresas assinam sem reparar: a que trata da compensação financeira quando o pagamento atrasa por culpa do órgão.</p>
<h2>A fórmula</h2>
<p>A redação mais comum, presente nos modelos da Advocacia-Geral da União, calcula os encargos moratórios de forma simples, dia a dia:</p>
<div class="box"><p><strong>EM = I × N × VP</strong><br>EM: encargos moratórios · N: dias entre a data prevista e a do efetivo pagamento · VP: valor da parcela · I: índice de compensação, 6% ao ano (0,00016438 ao dia)</p></div>
<p>Exemplo: uma nota de R$ 180.000,00 paga 37 dias depois do vencimento gera cerca de R$ 1.094,79. Parece pouco, até que se repete em todas as notas do ano e em vários contratos.</p>
<h2>Quando é devido</h2>
<ul>
<li>O atraso precisa ser da Administração. Notas devolvidas por erro da empresa, glosas e pendências documentais mudam a contagem.</li>
<li>O ponto de partida é o vencimento da nota, e não a data em que o órgão resolveu pagar.</li>
<li>O valor não é pago automaticamente: em regra, precisa ser pedido.</li>
</ul>
<h2>Além dos encargos</h2>
<p>A Lei 14.133/2021 também prevê a atualização monetária entre o adimplemento e o pagamento (art. 92, V) e, em atrasos superiores a dois meses, dá ao contratado o direito de pedir a extinção do contrato (art. 137, § 2º, IV). Reajustes e repactuações não aplicados no tempo certo são outra fonte comum de diferença.</p>
<h2>Como se comprova</h2>
<p>Tudo o que é preciso está em registros públicos: o vencimento lançado pelo órgão, a liquidação e a ordem bancária. O trabalho está em ligar cada pagamento à sua nota, parcela por parcela, e documentar o cálculo de forma que o órgão possa conferir.</p>
"""),
 dict(slug="prescricao-cinco-anos", tag="Prescrição", art="grid", date="03 dez 2026", min="4 min",
  title="Cinco anos: o prazo que corre contra quem não pede",
  desc="Decreto 20.910/1932, o pedido administrativo e o efeito sobre a prescrição de créditos contra a Administração.",
  body="""
<p>Créditos de fornecedores contra o poder público têm prazo para ser cobrados. Passado esse prazo, o direito pode existir no papel, mas deixa de ser exigível.</p>
<h2>A regra</h2>
<p>O Decreto 20.910/1932, ainda em vigor, estabelece que as dívidas passivas da União, dos Estados e dos Municípios prescrevem em cinco anos, contados da data do ato ou fato do qual se originaram (art. 1º). Na prática, cada pagamento feito com atraso abre o seu próprio prazo.</p>
<div class="box"><p>Uma nota paga com atraso em dezembro de 2021 está perto do limite hoje. Uma paga em 2026 ainda tem anos pela frente. Por isso a conferência olha os últimos cinco anos, do mais antigo para o mais recente.</p></div>
<h2>O que o pedido administrativo muda</h2>
<p>O mesmo decreto prevê que a prescrição não corre durante a demora da Administração em estudar, reconhecer ou pagar a dívida, quando o credor fez o requerimento (art. 4º). Pedir formalmente, com protocolo, é o que protege o crédito enquanto o órgão analisa.</p>
<h2>E se o órgão não responder?</h2>
<p>A Lei 9.784/1999 obriga a Administração a decidir (art. 48), em até 30 dias após concluída a instrução, prorrogáveis por mais 30 de forma motivada (art. 49). Da decisão cabe recurso em 10 dias (art. 59). Acompanhar esses prazos faz parte do trabalho: um pedido esquecido na fila vale pouco.</p>
"""),
]

def card(a, rel=""):
    return f'<a class="card" href="{rel}{a["slug"]}.html"><div class="art" data-art="{a["art"]}" data-tone="mist"></div><span class="tag">{a["tag"]}</span><h3>{a["title"]}</h3><p>{a["desc"]}</p><span class="meta">{a["date"]} · {a["min"]}</span></a>'

for i, a in enumerate(ARTS):
    others = "".join(card(o) for o in ARTS if o is not a)
    html = HEAD.format(title=f'{a["title"]} | Praxe Consultoria', desc=a["desc"]) + f"""
<article>
<div class="ahd band"><div class="in"><span class="tag">{a["tag"]}</span><h1>{a["title"]}</h1><p>{a["desc"]}</p><div class="meta">Equipe Praxe · {a["date"]} · {a["min"]} de leitura</div></div><div class="wall"><div class="tiles" data-live data-fade="left" data-size="80" data-seed="{i+3}"></div></div></div>
<div class="band"><div class="body">{a["body"]}{CTA}</div></div>
</article>
<section class="band" style="padding-block:0 clamp(56px,7vw,96px)"><div class="in"><div class="sechd"><h2 class="h2">Leia também</h2><a class="more" href="index.html">Todos os artigos →</a></div><div class="cards two">{others}</div></div></section>
""" + FOOT
    (OUT / f'{a["slug"]}.html').write_text(html)

idx = HEAD.format(title="Conteúdo | Praxe Consultoria", desc="Análises e guias sobre pagamentos, prazos e encargos em contratos com a Administração Pública.") + f"""
<div class="ahd band"><div class="in"><span class="tag">Conteúdo</span><h1>Análises e guias</h1><p>Pagamentos, prazos e encargos em contratos com a Administração Pública, explicados com base na lei e nos registros oficiais.</p></div><div class="wall"><div class="tiles" data-live data-fade="left" data-size="80" data-seed="7"></div></div></div>
<section class="band" style="padding-block:clamp(48px,6vw,88px)"><div class="in"><div class="cards">{"".join(card(a) for a in reversed(ARTS))}</div></div></section>
""" + FOOT
(OUT / "index.html").write_text(idx)
print("ok", [a["slug"] for a in ARTS])
