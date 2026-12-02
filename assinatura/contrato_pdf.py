"""Gera o PDF de Contrato + Procuração que vai para assinatura no DocuSeal.

O texto é fixo; o que muda de cliente para cliente fica em quadros (caixas)
com posição conhecida. O DocuSeal recebe esse PDF uma vez como modelo e, a
cada cliente, a Lastro manda só os valores dos quadros pela API.

  python3 assinatura/contrato_pdf.py saida/modelo-contrato.pdf          # modelo em branco
  python3 assinatura/contrato_pdf.py saida/previa.pdf --previa dados.json  # prévia preenchida

ATENÇÃO: minuta. Revisar com advogado antes do primeiro uso.
"""
import json
import sys

from reportlab.lib.pagesizes import A4
from reportlab.lib.utils import simpleSplit
from reportlab.pdfgen import canvas

W, H = A4
ME, MD = 56, 56  # margens
LARG = W - ME - MD

CLAUSULAS = [
    ("1. Objeto",
     "Identificação, cálculo e cobrança, pela via administrativa, dos valores devidos à CONTRATANTE por órgãos e "
     "entidades da Administração Pública Federal a título de compensação financeira, atualização monetária e juros "
     "por atraso no pagamento de notas fiscais emitidas em contratos administrativos, a começar pelos órgãos do "
     "Quadro 4, com base na memória de cálculo da data indicada no Quadro 3."),
    ("2. Obrigações da CONTRATADA",
     "a) elaborar a memória de cálculo de cada órgão; b) redigir e protocolar requerimentos, pedidos de andamento e "
     "recursos administrativos em nome da CONTRATANTE; c) acompanhar os processos e informar a CONTRATANTE de cada "
     "andamento, inclusive pela página do cliente; d) manter sigilo sobre as informações recebidas."),
    ("3. Obrigações da CONTRATANTE",
     "a) fornecer os documentos solicitados (contratos, aditivos, notas fiscais, comprovantes de entrega das notas, "
     "atos constitutivos); b) informar à CONTRATADA, em até 5 dias úteis, qualquer comunicação ou pagamento recebido "
     "dos órgãos relativo ao objeto; c) não desistir dos pedidos sem comunicar a CONTRATADA."),
    ("4. Honorários",
     "A CONTRATANTE pagará à CONTRATADA o percentual do Quadro 3 sobre todo valor efetivamente recebido em "
     "decorrência do objeto, inclusive por compensação ou pagamento direto, em até 10 dias corridos do crédito. "
     "Nada é devido se nada for recebido. Não há adiantamento nem reembolso de despesas, salvo as autorizadas por "
     "escrito."),
    ("5. Desistência",
     "Se a CONTRATANTE desistir de pedido já protocolado, ou receber valores sem informar a CONTRATADA, os honorários "
     "serão devidos sobre o valor reconhecido ou pago, como se houvesse êxito."),
    ("6. Escopo",
     "Este contrato não inclui ação judicial. Se necessária, será objeto de contratação própria, com advogado "
     "indicado pelas partes."),
    ("7. Prazo",
     "Vigência até o recebimento ou o arquivamento definitivo de todos os pedidos. Qualquer parte pode rescindir "
     "com aviso de 30 dias, respeitada a cláusula 5."),
    ("8. Dados pessoais",
     "As partes tratarão os dados pessoais envolvidos apenas para executar este contrato, nos termos da Lei "
     "13.709/2018."),
    ("9. Foro",
     "Fica eleito o foro indicado no Quadro 2."),
]

PROCURACAO = (
    "A CONTRATANTE do Quadro 1, como OUTORGANTE, nomeia a CONTRATADA do Quadro 2, como OUTORGADA, para "
    "representá-la perante órgãos e entidades da Administração Pública Federal, em especial os do Quadro 4, com "
    "poderes para requerer o pagamento de compensação financeira, atualização monetária e juros por atraso no "
    "pagamento de notas fiscais; protocolar requerimentos, pedidos de andamento, documentos e recursos "
    "administrativos; ter vista e obter cópias de processos; receber intimações e notificações; cadastrar-se como "
    "usuário externo em sistemas eletrônicos de processo; e praticar os demais atos necessários, na via "
    "administrativa. É VEDADO à OUTORGADA receber e dar quitação de valores, que serão pagos diretamente na conta "
    "da OUTORGANTE. Validade: até o encerramento dos processos administrativos.")

# (nome do campo no DocuSeal, rótulo impresso, papel que preenche)
# Papel "Contratada" = a Lastro, preenchido pela API e travado.
CONTRATANTE = "Contratante"
CONTRATADA = "Contratada"


class Doc:
    def __init__(self, caminho, previa=None):
        self.c = canvas.Canvas(caminho, pagesize=A4)
        self.c.setTitle("Contrato de honorários e procuração · Lastro")
        self.pagina = 1
        self.y = H - 56
        self.campos = []
        self.previa = previa or {}

    def nova_pagina(self):
        self.rodape()
        self.c.showPage()
        self.pagina += 1
        self.y = H - 56

    def rodape(self):
        self.c.setFont("Helvetica", 7.5)
        self.c.setFillGray(0.35)
        self.c.drawString(ME, 30, "Lastro · Contrato de prestação de serviços com remuneração por êxito e procuração")
        self.c.drawRightString(W - MD, 30, f"página {self.pagina}")
        self.c.setFillGray(0)

    def titulo(self, txt, tam=13):
        self.c.setFont("Helvetica-Bold", tam)
        for linha in txt.split("\n"):
            self.c.drawString(ME, self.y, linha)
            self.y -= tam + 4
        self.y -= 4

    def texto(self, txt, tam=9.5, negrito=False, antes=0):
        self.y -= antes
        fonte = "Helvetica-Bold" if negrito else "Helvetica"
        linhas = simpleSplit(txt, fonte, tam, LARG)
        if self.y - len(linhas) * (tam + 3) < 60:
            self.nova_pagina()
        self.c.setFont(fonte, tam)
        for li in linhas:
            self.c.drawString(ME, self.y, li)
            self.y -= tam + 3

    def quadro(self, titulo, linhas):
        """linhas: lista de listas [(nome, rotulo, papel, fração da largura, altura)]."""
        alt_total = 16 + sum(max(c[4] for c in li) for li in linhas)
        if self.y - alt_total < 60:
            self.nova_pagina()
        c = self.c
        c.setFillGray(0)
        c.rect(ME, self.y - 14, LARG, 14, fill=1, stroke=0)
        c.setFillGray(1)
        c.setFont("Helvetica-Bold", 8.5)
        c.drawString(ME + 6, self.y - 10, titulo.upper())
        c.setFillGray(0)
        self.y -= 14
        for li in linhas:
            alt = max(x[4] for x in li)
            x = ME
            for nome, rotulo, papel, frac, _ in li:
                w = LARG * frac
                c.setLineWidth(0.8)
                c.rect(x, self.y - alt, w, alt)
                c.setFont("Helvetica", 6.5)
                c.setFillGray(0.35)
                c.drawString(x + 4, self.y - 9, rotulo.upper())
                c.setFillGray(0)
                # área onde o DocuSeal desenha o campo: abaixo do rótulo
                area = (x + 3, self.y - alt + 3, w - 6, alt - 14)
                self.registrar(nome, papel, area, "text")
                if nome in self.previa:
                    c.setFont("Helvetica", 9)
                    for i, t in enumerate(simpleSplit(str(self.previa[nome]), "Helvetica", 9, w - 10)[:4]):
                        c.drawString(x + 5, self.y - 21 - i * 11, t)
                x += w
            self.y -= alt
        self.y -= 10

    def registrar(self, nome, papel, area, tipo):
        x, y, w, h = area
        self.campos.append({
            "name": nome, "role": papel, "type": tipo,
            "area": {"page": self.pagina - 1, "x": round(x / W, 5), "y": round((H - y - h) / H, 5),
                     "w": round(w / W, 5), "h": round(h / H, 5)},
        })

    def assinatura(self, papel, rotulo, x, w):
        c = self.c
        alt = 70
        c.rect(x, self.y - alt, w, alt)
        c.setFont("Helvetica", 6.5)
        c.setFillGray(0.35)
        c.drawString(x + 4, self.y - 9, rotulo.upper())
        c.setFillGray(0)
        self.registrar(f"Assinatura {papel}", papel, (x + 4, self.y - alt + 4, w - 8, alt - 16), "signature")

    def salvar(self):
        self.rodape()
        self.c.save()
        return self.campos


def gerar(caminho, previa=None):
    d = Doc(caminho, previa)
    d.titulo("CONTRATO DE PRESTAÇÃO DE SERVIÇOS DE CONSULTORIA\nCOM REMUNERAÇÃO EXCLUSIVA POR ÊXITO, E PROCURAÇÃO")
    if previa is None or previa.get("_minuta", True):
        d.texto("MINUTA: revisar com advogado antes do primeiro uso.", 8, antes=0)
        d.y -= 4
    # Campos dos quadros: do papel Contratante, preenchidos pela API e travados.
    L = CONTRATANTE
    d.quadro("Quadro 1 · Contratante (outorgante)", [
        [("Contratante razão social", "Razão social", L, 0.68, 30), ("Contratante CNPJ", "CNPJ", L, 0.32, 30)],
        [("Contratante endereço", "Endereço da sede", L, 1.0, 30)],
        [("Contratante representante", "Representante legal", L, 0.45, 30),
         ("Contratante cargo", "Cargo", L, 0.25, 30), ("Contratante CPF", "CPF", L, 0.30, 30)],
    ])
    d.quadro("Quadro 2 · Contratada (outorgada)", [
        [("Contratada razão social", "Razão social", L, 0.68, 30), ("Contratada CNPJ", "CNPJ", L, 0.32, 30)],
        [("Contratada endereço", "Endereço", L, 0.70, 30), ("Foro", "Foro", L, 0.30, 30)],
        [("Contratada representante", "Representante", L, 0.70, 30), ("Contratada CPF", "CPF", L, 0.30, 30)],
    ])
    d.quadro("Quadro 3 · Honorários de êxito e cálculo", [
        [("Percentual", "Percentual sobre o recebido", L, 0.30, 30),
         ("Percentual por extenso", "Por extenso", L, 0.40, 30),
         ("Data do cálculo", "Memória de cálculo de", L, 0.30, 30)],
        [("Valor documentado", "Valor documentado na memória (estimativa, não é garantia)", L, 1.0, 30)],
    ])
    d.quadro("Quadro 4 · Órgãos (unidades pagadoras)", [
        [("Órgãos", "Órgão e UG", L, 1.0, 58)],
    ])
    d.texto("As partes ajustam este contrato, que se regerá pelas cláusulas seguintes.", antes=2)
    for t, x in CLAUSULAS:
        d.texto(t, 9.5, negrito=True, antes=6)
        d.texto(x)
    d.nova_pagina()
    d.titulo("PROCURAÇÃO")
    d.texto(PROCURACAO)
    d.y -= 24
    d.titulo("ASSINATURAS", 11)
    d.texto("A CONTRATANTE assina o contrato e a procuração acima; a CONTRATADA assina o contrato. As partes "
            "concordam com a assinatura eletrônica deste documento.", 9)
    d.y -= 10
    meio = LARG / 2
    d.assinatura(CONTRATANTE, "Contratante / outorgante (representante legal)", ME, meio - 6)
    d.assinatura(CONTRATADA, "Contratada", ME + meio + 6, meio - 6)
    return d.salvar()


if __name__ == "__main__":
    destino = sys.argv[1]
    previa = None
    if "--previa" in sys.argv:
        previa = json.load(open(sys.argv[sys.argv.index("--previa") + 1]))
    campos = gerar(destino, previa)
    json.dump(campos, open(destino.replace(".pdf", ".campos.json"), "w"), ensure_ascii=False, indent=1)
    print(f"{destino}: {len(campos)} campos")
