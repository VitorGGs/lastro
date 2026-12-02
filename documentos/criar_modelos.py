"""Gera os modelos .docx (com marcações Jinja do docxtpl) em documentos/modelos/.

Os modelos podem ser abertos e editados no Word depois; o que estiver entre
{{ }} e {% %} é preenchido pelo gerar.py. Rodar de novo sobrescreve os modelos,
então edite o Word OU este arquivo, não os dois.

ATENÇÃO: textos jurídicos são minutas. Revisar com advogado antes do primeiro uso.
"""
from pathlib import Path

from docx import Document
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.shared import Cm, Pt

PASTA = Path(__file__).parent / "modelos"
PASTA.mkdir(exist_ok=True)


def novo():
    d = Document()
    s = d.styles["Normal"]
    s.font.name = "Arial"
    s.font.size = Pt(11)
    for sec in d.sections:
        sec.top_margin = sec.bottom_margin = Cm(2.5)
        sec.left_margin = Cm(3)
        sec.right_margin = Cm(2)
    return d


def titulo(d, txt):
    p = d.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    r = p.add_run(txt)
    r.bold = True
    r.font.size = Pt(13)


def sec(d, txt):
    p = d.add_paragraph()
    r = p.add_run(txt)
    r.bold = True


def par(d, txt, just=True):
    p = d.add_paragraph(txt)
    if just:
        p.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
    return p


def assinatura(d, nome, sub):
    d.add_paragraph()
    p = d.add_paragraph("_" * 45)
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p = d.add_paragraph(nome)
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p = d.add_paragraph(sub)
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER


AVISO = "{% if minuta %}MINUTA: revisar com advogado antes de enviar.{% endif %}"

QUALIF_EMPRESA = ("{{ empresa.razao_social }}, pessoa jurídica de direito privado, inscrita no CNPJ sob o nº "
                  "{{ empresa.cnpj }}, com sede em {{ empresa.endereco }}, neste ato representada por "
                  "{{ empresa.representante }}, {{ empresa.cargo_representante }}, CPF {{ empresa.cpf_representante }}")
QUALIF_LASTRO = ("{{ lastro.razao_social }}, inscrita no CNPJ sob o nº {{ lastro.cnpj }}, com sede em "
                 "{{ lastro.endereco }}, neste ato representada por {{ lastro.representante }}, "
                 "CPF {{ lastro.cpf_representante }}")


def proposta():
    d = novo()
    par(d, AVISO, False)
    titulo(d, "PROPOSTA DE SERVIÇOS")
    par(d, "{{ cidade }}, {{ data_extenso }}.", False)
    par(d, "À {{ empresa.razao_social }}\nA/C {{ empresa.representante }}", False)
    par(d, "Identificamos, em dados públicos do Portal da Transparência e do Contratos.gov.br, que "
           "{{ caso.notas_atrasadas }} notas fiscais da {{ empresa.nome_curto }} foram pagas por órgãos federais "
           "depois do vencimento, entre {{ caso.periodo }}. O atraso mediano foi de {{ caso.atraso_mediano }} dias.")
    par(d, "Pelos contratos, o atraso gera direito a compensação financeira. Pelo critério do modelo de contrato "
           "da AGU (6% ao ano, pro rata dia), o valor documentado é de R$ {{ caso.valor_provado }}"
           "{% if caso.valor_teto %}, podendo chegar a R$ {{ caso.valor_teto }} se a empresa comprovar as datas de "
           "entrega das notas{% endif %}.")
    sec(d, "O que a Lastro faz")
    for t in ["Monta o cálculo nota a nota, com a fonte pública de cada data.",
              "Prepara e protocola o requerimento em cada órgão, em nome da empresa.",
              "Acompanha prazos, cobra resposta e apresenta recurso administrativo se preciso.",
              "Confirma o pagamento na conta da empresa."]:
        d.add_paragraph(t, style="List Bullet")
    sec(d, "Honorários")
    par(d, "Somente em caso de êxito: {{ percentual }}% sobre o valor efetivamente recebido pela empresa em "
           "decorrência do trabalho. Se nada for recebido, nada é devido. Sem custo de entrada.")
    par(d, "Validade desta proposta: 30 dias.")
    assinatura(d, "{{ lastro.representante }}", "{{ lastro.razao_social }}")
    d.save(PASTA / "proposta.docx")


def tabela_notas(d):
    cab = ["NF", "Contrato", "Mês", "Vencimento", "Pago em", "Ordem bancária", "Dias", "Valor pago (R$)", "Encargo (R$)"]
    campos = ["{{ n.nf }}", "{{ n.contrato }}", "{{ n.mes }}", "{{ n.vencimento }}", "{{ n.pagamento }}",
              "{{ n.ob }}", "{{ n.dias }}", "{{ n.valor }}", "{{ n.encargo }}"]
    larg = [Cm(1.7), Cm(1.8), Cm(1.5), Cm(1.9), Cm(1.9), Cm(2.9), Cm(1.0), Cm(2.2), Cm(1.9)]
    t = d.add_table(rows=4, cols=len(cab))
    t.style = "Table Grid"
    t.autofit = False

    def cel(c, txt, negrito=False):
        c.text = txt
        for r in c.paragraphs[0].runs:
            r.bold = negrito
            r.font.size = Pt(7.5)

    for i, h in enumerate(cab):
        cel(t.rows[0].cells[i], h, True)
    t.rows[1].cells[0].text = "{%tr for n in notas %}"
    for i, c in enumerate(campos):
        cel(t.rows[2].cells[i], c)
    t.rows[3].cells[0].text = "{%tr endfor %}"
    tot = t.add_row()
    cel(tot.cells[0], "TOTAL", True)
    cel(tot.cells[len(cab) - 1], "{{ total_encargo }}", True)
    for i, w in enumerate(larg):
        t.columns[i].width = w
        for row in t.rows:
            row.cells[i].width = w


def requerimento():
    d = novo()
    par(d, AVISO, False)
    par(d, "AO(À) SENHOR(A) ORDENADOR(A) DE DESPESAS DA {{ orgao.nome | upper }}\n"
           "UG {{ orgao.ug }}{% if orgao.superior %} · {{ orgao.superior }}{% endif %}", False)
    d.add_paragraph()
    par(d, "Ref.: Contrato(s) nº {{ contratos }} · Requerimento de pagamento de compensação financeira por "
           "atraso no pagamento de notas fiscais", False)
    par(d, QUALIF_EMPRESA + ", por sua procuradora " + QUALIF_LASTRO +
        " (procuração anexa), vem requerer o pagamento da compensação financeira devida pelo atraso no pagamento "
        "das notas fiscais abaixo, pelos fatos e fundamentos a seguir.")
    sec(d, "1. DOS FATOS")
    par(d, "A requerente presta serviços a esta unidade pelo(s) contrato(s) acima. As {{ notas | length }} notas "
           "fiscais listadas foram pagas depois do vencimento registrado por esta própria unidade no "
           "Contratos.gov.br, conforme as Ordens Bancárias publicadas no Portal da Transparência, com atraso "
           "mediano de {{ atraso_mediano }} dias.")
    tabela_notas(d)
    par(d, "A memória de cálculo completa, com a fonte de cada data, segue no Anexo I.")
    sec(d, "2. DO DIREITO")
    par(d, "{% if lei_14133 %}A Lei 14.133/2021, art. 92, V, exige que o contrato preveja os critérios de "
           "atualização monetária entre a data do adimplemento das obrigações e a do efetivo pagamento."
           "{% endif %}{% if lei_8666 %} A Lei 8.666/1993, art. 40, XIV, \"c\" e \"d\", e art. 55, III, exige "
           "critério de atualização financeira desde o fim de cada período de adimplemento até o pagamento, e "
           "compensação financeira por eventuais atrasos.{% endif %} O contrato prevê, para o atraso não "
           "causado pela contratada, a compensação EM = I × N × VP, com I = 0,06/365 (6% ao ano), que é o "
           "critério usado neste cálculo.")
    par(d, "O prazo para pagamento das notas é o fixado no contrato e na Instrução Normativa SEGES/ME nº 77/2022. "
           "A Administração tem o dever de decidir este pedido em até 30 dias, prorrogáveis por igual período "
           "motivadamente (Lei 9.784/1999, arts. 48 e 49).")
    sec(d, "3. DO PEDIDO")
    par(d, "Requer: a) o reconhecimento do débito de R$ {{ total_encargo }}, atualizado até o efetivo pagamento "
           "pelo mesmo critério; b) o pagamento na conta da requerente: {{ empresa.banco }}; c) que as "
           "comunicações deste processo sejam enviadas também à procuradora, em {{ lastro.email }}.")
    par(d, "Anexos: I · memória de cálculo; II · procuração; III · ato constitutivo da requerente; "
           "IV · cópias das notas fiscais{% if anexos_extra %}; {{ anexos_extra }}{% endif %}.", False)
    par(d, "{{ cidade }}, {{ data_extenso }}.", False)
    assinatura(d, "{{ lastro.representante }}", "p/ {{ empresa.razao_social }}")
    d.save(PASTA / "requerimento.docx")


def cobranca():
    d = novo()
    par(d, AVISO, False)
    par(d, "AO(À) SENHOR(A) ORDENADOR(A) DE DESPESAS DA {{ orgao.nome | upper }} · UG {{ orgao.ug }}", False)
    par(d, "Ref.: Processo nº {{ protocolo.numero }} · Pedido de andamento", False)
    par(d, "{{ empresa.razao_social }}, CNPJ {{ empresa.cnpj }}, por sua procuradora {{ lastro.razao_social }}, "
           "informa que o requerimento protocolado em {{ protocolo.data }} ainda não foi decidido, embora "
           "vencido em {{ protocolo.prazo }} o prazo do art. 49 da Lei 9.784/1999.")
    par(d, "Requer a decisão do pedido no prazo de 10 dias, ou a informação motivada da prorrogação, e lembra que "
           "o valor segue sendo atualizado até o efetivo pagamento.")
    par(d, "{{ cidade }}, {{ data_extenso }}.", False)
    assinatura(d, "{{ lastro.representante }}", "p/ {{ empresa.razao_social }}")
    d.save(PASTA / "cobranca.docx")


def recurso():
    d = novo()
    par(d, AVISO, False)
    par(d, "AO(À) SENHOR(A) {{ autoridade_decisao | upper }}\n"
           "(para reconsideração ou encaminhamento à autoridade superior, art. 56, § 1º, Lei 9.784/1999)", False)
    par(d, "Ref.: Processo nº {{ protocolo.numero }} · Recurso administrativo", False)
    par(d, "{{ empresa.razao_social }}, CNPJ {{ empresa.cnpj }}, por sua procuradora {{ lastro.razao_social }}, "
           "não se conformando com a decisão de {{ protocolo.data_decisao }}, que {{ resultado_decisao }}, "
           "apresenta RECURSO, no prazo do art. 59 da Lei 9.784/1999, pelos motivos a seguir.")
    sec(d, "1. DA DECISÃO RECORRIDA")
    par(d, "{{ resumo_decisao }}")
    sec(d, "2. DAS RAZÕES")
    par(d, "{{ razoes }}")
    sec(d, "3. DO PEDIDO")
    par(d, "Requer a reforma da decisão e o pagamento de R$ {{ valor_pedido }}, atualizado até o efetivo pagamento.")
    par(d, "{{ cidade }}, {{ data_extenso }}.", False)
    assinatura(d, "{{ lastro.representante }}", "p/ {{ empresa.razao_social }}")
    d.save(PASTA / "recurso.docx")


if __name__ == "__main__":
    for f in (proposta, requerimento, cobranca, recurso):
        f()
    print("Modelos gerados em", PASTA)
