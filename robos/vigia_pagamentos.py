"""Vigia, no Portal da Transparência, os pagamentos feitos aos clientes da Lastro.

Todo dia útil baixa o arquivo de pagamentos do dia anterior e procura Ordens
Bancárias para o CNPJ dos clientes com contrato assinado. Quando o texto da OB
fala em encargos, juros, mora, atualização ou compensação financeira, ou quando
é despesa de exercício anterior (elemento 92), cria uma tarefa no Twenty para a
equipe conferir: pode ser o órgão pagando o que a Lastro pediu.

Uso:
  TWENTY_URL=... TWENTY_TOKEN=... python3 robos/vigia_pagamentos.py            # ontem
  python3 robos/vigia_pagamentos.py --de 2026-11-20 --ate 2026-11-28 --todas-etapas --seco
"""
import argparse
import csv
import datetime as dt
import io
import re
import sys
import time
import urllib.request
import zipfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "twenty"))

ETAPAS_CLIENTE = {"FECHAMENTO", "DOSSIE", "REQUERIMENTO", "ACOMPANHAMENTO", "RECEBIMENTO"}
SINAIS = re.compile(
    r"ENCARGOS? MORAT|JUROS|\bMORA\b|ATUALIZA[CÇ][AÃ]O MONET|CORRE[CÇ][AÃ]O MONET"
    r"|COMPENSA[CÇ][AÃ]O FINANC|ATRASO NO PAGAMENTO|PAGAMENTO EM ATRASO",
    re.I,
)
# Falsos positivos vistos no Portal: retenção de encargos trabalhistas para a
# conta vinculada (visto em uma OB de 24/11/2026).
NAO_E = re.compile(r"TRABALHIST|CONTA VINCULADA|CONTA-DEP|RETEN[CÇ][AÃ]O|DEP[OÓ]SITO JUDICIAL", re.I)
ELEMENTO_DEA = "92"


def baixar_dia(dia):
    tag = dia.strftime("%Y%m%d")
    url = f"https://portaldatransparencia.gov.br/download-de-dados/despesas/{tag}"
    for i in range(4):
        try:
            dados = urllib.request.urlopen(url, timeout=180).read()
            break
        except Exception as e:  # noqa: BLE001
            if "404" in str(e):
                return []
            time.sleep(3 * (i + 1))
    else:
        raise RuntimeError(f"não consegui baixar {url}")
    z = zipfile.ZipFile(io.BytesIO(dados))
    nome = next(n for n in z.namelist() if n.endswith("_Despesas_Pagamento.csv"))
    with z.open(nome) as f:
        r = csv.reader(io.TextIOWrapper(f, encoding="latin1"), delimiter=";")
        cab = next(r)
        ix = {k: i for i, k in enumerate(cab)}
        for x in r:
            yield {
                "cnpj": x[ix["Código Favorecido"]],
                "tipo": x[ix["Código Tipo Documento"]],
                "ob": x[ix["Código Pagamento Resumido"]],
                "data": x[ix["Data Emissão"]],
                "ug": x[ix["Código Unidade Gestora"]],
                "unidade": x[ix["Unidade Gestora"]],
                "elemento": x[ix["Código Elemento de Despesa"]],
                "valor": float(x[ix["Valor Original do Pagamento"]].replace(".", "").replace(",", ".") or 0),
                "texto": x[ix["Observação"]],
            }


def parece_encargo(p):
    if NAO_E.search(p["texto"]):
        return False
    return bool(SINAIS.search(p["texto"])) or p["elemento"] == ELEMENTO_DEA


def dias_uteis(de, ate):
    d = de
    while d <= ate:
        if d.weekday() < 5:
            yield d
        d += dt.timedelta(days=1)


def main():
    ap = argparse.ArgumentParser()
    ontem = dt.date.today() - dt.timedelta(days=1)
    ap.add_argument("--de", type=dt.date.fromisoformat, default=ontem)
    ap.add_argument("--ate", type=dt.date.fromisoformat, default=ontem)
    ap.add_argument("--todas-etapas", action="store_true", help="vigia também quem ainda não é cliente")
    ap.add_argument("--seco", action="store_true", help="só mostra; não cria tarefa")
    a = ap.parse_args()

    from acoes import casos, criar_tarefa, empresa, tarefa_existe

    alvo = {}
    for c in casos(None if a.todas_etapas else ETAPAS_CLIENTE):
        if not c.get("empresaId"):
            continue
        e = empresa(c["empresaId"])
        cnpj = re.sub(r"\D", "", e.get("cnpj") or "")
        if cnpj:
            alvo[cnpj] = (c, e)
    print(f"Vigiando {len(alvo)} CNPJ(s) de {a.de} a {a.ate}.")
    if not alvo:
        return

    achados = 0
    for dia in dias_uteis(a.de, a.ate):
        n = 0
        try:
            pagamentos = list(baixar_dia(dia))
        except RuntimeError as e:
            print(f"  {dia}: ERRO, {e}. Rode de novo com --de {dia} --ate {dia}.")
            continue
        for p in pagamentos:
            if p["tipo"] != "OB" or p["cnpj"] not in alvo:
                continue
            n += 1
            if not parece_encargo(p):
                continue
            achados += 1
            caso, emp = alvo[p["cnpj"]]
            valor = f"{p['valor']:,.2f}".replace(",", "X").replace(".", ",").replace("X", ".")
            titulo = f"Conferir OB {p['ob']}: possível pagamento de encargo a {emp['name']} (R$ {valor})"
            texto = (f"**Unidade pagadora:** {p['unidade']} (UG {p['ug']})\n\n"
                     f"**Data:** {p['data']} · **Elemento:** {p['elemento']}\n\n"
                     f"**Texto da OB:** {p['texto']}\n\n"
                     "Se for o encargo pedido pela Lastro: registrar no Protocolo como pago, "
                     "criar o Honorário e mover o caso para Recebimento.")
            print("  •", titulo)
            if not a.seco and not tarefa_existe(titulo):
                criar_tarefa(titulo, texto, dt.date.today().isoformat(), caso_id=caso["id"], empresa_id=emp["id"])
        print(f"  {dia}: {n} pagamento(s) aos CNPJs vigiados")
    print(f"Pronto. {achados} pagamento(s) para conferir.")


if __name__ == "__main__":
    main()
