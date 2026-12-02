"""Gera os documentos de um caso a partir dos dados no Twenty.

Uso (TWENTY_URL e TWENTY_TOKEN no ambiente):
  python3 documentos/gerar.py proposta     --caso "Nome da Empresa" --percentual 20
  python3 documentos/gerar.py contrato     --caso "Nome da Empresa" --percentual 20   (contrato + procuração, PDF)
  python3 documentos/gerar.py requerimento --caso "Nome da Empresa"          (um por órgão, com a planilha)
  python3 documentos/gerar.py cobranca     --protocolo <id>
  python3 documentos/gerar.py recurso      --protocolo <id> --razoes razoes.txt

Saída: saida/<caso>/*.docx (+ .pdf se o LibreOffice estiver instalado).
Campos que faltam no cadastro aparecem como [PREENCHER: ...] no documento e
são listados no fim, para corrigir no Twenty e gerar de novo.
"""
import argparse
import collections
import datetime as dt
import json
import re
import shutil
import statistics
import subprocess
import sys
from pathlib import Path

from docxtpl import DocxTemplate

RAIZ = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(RAIZ / "twenty"))
from cliente import chamar, listar  # noqa: E402

MODELOS = Path(__file__).parent / "modelos"
MESES = ["janeiro", "fevereiro", "março", "abril", "maio", "junho", "julho", "agosto", "setembro",
         "outubro", "novembro", "dezembro"]
UNID = ["", "um", "dois", "três", "quatro", "cinco", "seis", "sete", "oito", "nove", "dez", "onze", "doze",
        "treze", "quatorze", "quinze", "dezesseis", "dezessete", "dezoito", "dezenove"]
DEZ = ["", "", "vinte", "trinta", "quarenta", "cinquenta"]
faltando = []


def falta(rotulo):
    faltando.append(rotulo)
    return f"[PREENCHER: {rotulo}]"


def extenso(n):
    n = int(n)
    if n < 20:
        return UNID[n]
    d, u = divmod(n, 10)
    return DEZ[d] + (f" e {UNID[u]}" if u else "")


def brl(v):
    return f"{v:,.2f}".replace(",", "X").replace(".", ",").replace("X", ".")


def reais(campo):
    return ((campo or {}).get("amountMicros") or 0) / 1_000_000


def br(d):
    return dt.date.fromisoformat(d[:10]).strftime("%d/%m/%Y") if d else ""


def primeiro(r):
    return next(iter(r.get("data", {}).values()))


def achar_caso(texto):
    cs = [c for c in listar("casos") if texto.lower() in c["name"].lower() or c["id"] == texto]
    if len(cs) != 1:
        raise SystemExit(f"Achei {len(cs)} casos para '{texto}': " + "; ".join(c["name"] for c in cs))
    return cs[0]


def lastro_cfg():
    import os
    p = Path(os.environ.get("LASTRO_CFG") or RAIZ / "documentos" / "lastro.json")
    cfg = json.loads(p.read_text()) if p.exists() else {}
    out = {}
    for k, rot in [("razao_social", "razão social da Lastro"), ("cnpj", "CNPJ da Lastro"),
                   ("endereco", "endereço da Lastro"), ("representante", "representante da Lastro"),
                   ("cpf_representante", "CPF do representante da Lastro"), ("email", "e-mail da Lastro"),
                   ("cidade", "cidade"), ("foro", "foro")]:
        out[k] = cfg.get(k) or falta(rot)
    return out


def dados_empresa(emp_id):
    e = primeiro(chamar("GET", f"companies/{emp_id}"))

    def v(campo, rot):
        x = e.get(campo)
        if isinstance(x, dict):
            x = x.get("primaryEmail") or x.get("primaryLinkUrl") or ""
        return x or falta(f"{rot} ({e['name']})")
    return {
        "nome_curto": e["name"],
        "razao_social": v("razaoSocial", "razão social"),
        "cnpj": e.get("cnpj") or falta("CNPJ"),
        "endereco": v("enderecoSede", "endereço da sede"),
        "representante": v("representante", "representante legal"),
        "cargo_representante": v("cargoRepresentante", "cargo do representante"),
        "cpf_representante": v("cpfRepresentante", "CPF do representante"),
        "banco": v("dadosBancarios", "conta bancária"),
    }


def notas_do_caso(caso_id):
    itens, cursor = [], None
    while True:
        q = {"filter": f"casoId[eq]:{caso_id}", "limit": 200}
        if cursor:
            q["starting_after"] = cursor
        r = chamar("GET", "notasAtrasadas", consulta=q)
        lote = next(iter(r.get("data", {}).values()), [])
        itens += lote
        pi = r.get("pageInfo") or {}
        if not pi.get("hasNextPage") or not lote:
            return itens
        cursor = pi.get("endCursor")


def base(caso):
    hoje = dt.date.today()
    lastro = lastro_cfg()
    ctx = {
        "minuta": True,
        "lastro": lastro,
        "empresa": dados_empresa(caso["empresaId"]),
        "cidade": lastro["cidade"],
        "foro": lastro["foro"],
        "data_extenso": f"{hoje.day} de {MESES[hoje.month - 1]} de {hoje.year}",
        "data_calculo": hoje.strftime("%d/%m/%Y"),
        "caso": {
            "notas_atrasadas": caso.get("notasAtrasadas") or 0,
            "atraso_mediano": int(caso.get("atrasoMediano") or 0),
            "periodo": caso.get("periodo") or "",
            "valor_provado": brl(reais(caso.get("valorProvado"))),
            "valor_teto": brl(reais(caso.get("valorTeto"))) if reais(caso.get("valorTeto")) else "",
        },
        "validade_procuracao": "até o encerramento dos processos administrativos",
    }
    return ctx


def com_percentual(ctx, caso, percentual):
    pct = percentual or caso.get("percentualExito")
    ctx["percentual"] = (f"{pct:g}" if pct else falta("percentual de êxito"))
    ctx["percentual_extenso"] = extenso(pct) if pct else falta("percentual por extenso")
    return ctx


def pasta_saida(caso):
    nome = re.sub(r"[^\w\- ]", "", caso["name"].split("·")[0]).strip()
    p = RAIZ / "saida" / nome
    p.mkdir(parents=True, exist_ok=True)
    return p


def salvar(modelo, ctx, destino):
    doc = DocxTemplate(MODELOS / modelo)
    doc.render(ctx, autoescape=True)
    doc.save(destino)
    print("  ✓", destino.relative_to(RAIZ))
    if shutil.which("soffice"):
        subprocess.run(["soffice", "--headless", "--convert-to", "pdf", "--outdir", str(destino.parent), str(destino)],
                       capture_output=True, timeout=180)
        pdf = destino.with_suffix(".pdf")
        if pdf.exists():
            print("  ✓", pdf.relative_to(RAIZ))


def orgaos_do_caso(notas):
    por = collections.defaultdict(list)
    for n in notas:
        if n.get("situacao") == "PROVADO" and n.get("orgaoId"):
            por[n["orgaoId"]].append(n)
    return por


def planilha(notas, orgao, destino):
    import openpyxl
    wb = openpyxl.Workbook()
    ws = wb.active
    ws.title = "Memória de cálculo"
    ws.append([f"Memória de cálculo · {orgao['name']} (UG {orgao.get('ug')})"])
    ws.append(["Critério: EM = I × N × VP, I = 0,06/365 (6% a.a. simples pro rata dia). Fontes: Portal da "
               "Transparência (OB) e Contratos.gov.br (vencimento lançado pelo órgão)."])
    ws.append([])
    ws.append(["NF", "Contrato", "Mês do serviço", "Vencimento", "Data da OB", "OB", "Dias (N)", "Valor pago (VP)",
               "Encargo (EM)"])
    for n in notas:
        ws.append([n["name"].replace("NF ", ""), n.get("contrato"), n.get("mesServico"), br(n.get("vencimento")),
                   br(n.get("dataPagamento")), n.get("ordemBancaria"), n.get("diasAtraso"),
                   reais(n.get("valorNota")), reais(n.get("encargo"))])
    ult = ws.max_row
    ws.append(["TOTAL", "", "", "", "", "", "", f"=SUM(H5:H{ult})", f"=SUM(I5:I{ult})"])
    ws.page_setup.orientation = "landscape"
    ws.page_setup.fitToWidth, ws.page_setup.fitToHeight = 1, 0
    ws.sheet_properties.pageSetUpPr.fitToPage = True
    ws.print_title_rows = "4:4"
    for col, w in zip("ABCDEFGHI", (12, 12, 10, 12, 12, 30, 8, 16, 14)):
        ws.column_dimensions[col].width = w
    for row in ws.iter_rows(min_row=5, min_col=8, max_col=9):
        for c in row:
            c.number_format = '#,##0.00'
    wb.save(destino)
    print("  ✓", destino.relative_to(RAIZ))


def cmd_requerimento(a):
    caso = achar_caso(a.caso)
    ctx0 = base(caso)
    notas = notas_do_caso(caso["id"])
    saida = pasta_saida(caso)
    for org_id, ns in orgaos_do_caso(notas).items():
        org = primeiro(chamar("GET", f"orgaos/{org_id}"))
        if a.ug and org.get("ug") != a.ug:
            continue
        ns.sort(key=lambda n: n.get("dataPagamento") or "")
        total = sum(reais(n.get("encargo")) for n in ns)
        contratos = sorted({n.get("contrato") or "" for n in ns})
        anos = [int(c.split("/")[-1]) for c in contratos if re.search(r"/\d{4}$", c)]
        ctx = {**ctx0,
               "orgao": {"nome": org["name"], "ug": org.get("ug"), "superior": org.get("orgaoSuperior")},
               "contratos": ", ".join(contratos),
               "lei_14133": any(x >= 2024 for x in anos),  # conferir: contratos de 2021-2023 podem ser de qualquer uma
               "lei_8666": any(x < 2024 for x in anos) or not anos,
               "atraso_mediano": int(statistics.median([n.get("diasAtraso") or 0 for n in ns])),
               "total_encargo": brl(total),
               "notas": [{"nf": n["name"].replace("NF ", ""), "contrato": n.get("contrato"), "mes": n.get("mesServico"),
                          "vencimento": br(n.get("vencimento")), "pagamento": br(n.get("dataPagamento")),
                          "ob": (n.get("ordemBancaria") or "").replace(";", "; "), "dias": n.get("diasAtraso"),
                          "valor": brl(reais(n.get("valorNota"))), "encargo": brl(reais(n.get("encargo")))} for n in ns],
               "anexos_extra": ""}
        nome = f"Requerimento - UG {org.get('ug')}"
        salvar("requerimento.docx", ctx, saida / f"{nome}.docx")
        planilha(ns, org, saida / f"Anexo I - Memoria de calculo - UG {org.get('ug')}.xlsx")
        print(f"    {org['name']}: {len(ns)} notas, R$ {brl(total)}")


def cmd_simples(modelo, arquivo):
    def f(a):
        caso = achar_caso(a.caso)
        ctx = base(caso)
        com_percentual(ctx, caso, a.percentual)
        salvar(modelo, ctx, pasta_saida(caso) / arquivo)
    return f


def cmd_contrato(a):
    """Contrato + procuração saem de uma fonte só: assinatura/contrato_pdf.py,
    o mesmo PDF que vai para o DocuSeal. Aqui gera a prévia preenchida."""
    sys.path.insert(0, str(RAIZ / "assinatura"))
    from contrato_pdf import gerar as gerar_pdf
    from docuseal import valores_do_caso
    caso = achar_caso(a.caso)
    valores, _ = valores_do_caso(caso, a.percentual)
    destino = pasta_saida(caso) / "Contrato e procuracao (previa).pdf"
    gerar_pdf(str(destino), valores)
    print("  ", destino)


def cmd_protocolo(modelo):
    def f(a):
        p = primeiro(chamar("GET", f"protocolos/{a.protocolo}"))
        caso = primeiro(chamar("GET", f"casos/{p['casoId']}"))
        org = primeiro(chamar("GET", f"orgaos/{p['orgaoId']}")) if p.get("orgaoId") else {"name": falta("órgão do protocolo"), "ug": ""}
        ctx = {**base(caso),
               "orgao": {"nome": org["name"], "ug": org.get("ug")},
               "protocolo": {"numero": p.get("numeroProcesso") or falta("nº do processo"),
                             "data": br(p.get("dataProtocolo")), "prazo": br(p.get("prazoDecisao")),
                             "data_decisao": br(p.get("dataDecisao"))},
               }
        if modelo == "recurso.docx":
            ctx.update({
                "autoridade_decisao": a.autoridade or falta("autoridade que decidiu"),
                "resultado_decisao": ("indeferiu o pedido" if p.get("situacao") == "INDEFERIDO"
                                      else "deferiu o pedido apenas em parte"),
                "resumo_decisao": a.resumo or falta("resumo da decisão"),
                "razoes": Path(a.razoes).read_text() if a.razoes else falta("razões do recurso"),
                "valor_pedido": brl(reais(p.get("valorPedido")) - reais(p.get("valorReconhecido")))})
        nome = ("Cobranca de resposta" if modelo == "cobranca.docx" else "Recurso") + f" - {p.get('numeroProcesso') or p['id'][:8]}"
        salvar(modelo, ctx, pasta_saida(caso) / f"{nome}.docx")
    return f


def main():
    ap = argparse.ArgumentParser()
    sub = ap.add_subparsers(dest="cmd", required=True)
    s = sub.add_parser("proposta")
    s.add_argument("--caso", required=True)
    s.add_argument("--percentual", type=float)
    s.set_defaults(f=cmd_simples("proposta.docx", "Proposta.docx"))
    s = sub.add_parser("contrato", help="contrato + procuração (o mesmo PDF que vai ao DocuSeal)")
    s.add_argument("--caso", required=True)
    s.add_argument("--percentual", type=float)
    s.set_defaults(f=cmd_contrato)
    s = sub.add_parser("requerimento")
    s.add_argument("--caso", required=True)
    s.add_argument("--ug", help="só este órgão")
    s.set_defaults(f=cmd_requerimento)
    for nome in ("cobranca", "recurso"):
        s = sub.add_parser(nome)
        s.add_argument("--protocolo", required=True)
        s.add_argument("--autoridade")
        s.add_argument("--resumo")
        s.add_argument("--razoes", help="arquivo .txt com as razões")
        s.set_defaults(f=cmd_protocolo(f"{nome}.docx"))
    a = ap.parse_args()
    a.f(a)
    if faltando:
        print("\nFaltam dados (aparecem como [PREENCHER] no documento):")
        for x in dict.fromkeys(faltando):
            print("  -", x)


if __name__ == "__main__":
    main()
