"""Conta os prazos de cada protocolo e cria alertas no Twenty.

Regras (conferir com advogado antes de usar em recurso):
  - Prazo para o órgão decidir: 30 dias depois do protocolo, prorrogáveis por
    mais 30 (Lei 9.784/99, art. 49).
  - Prazo para recorrer: 10 dias da ciência da decisão (art. 59). Usamos a data
    da decisão registrada; se a ciência foi depois, corrija à mão.
  - Contagem contínua, exclui o dia do começo e, se vencer em dia sem
    expediente, passa para o próximo dia útil (art. 66).
  - Prescrição: 5 anos de cada pagamento (Decreto 20.910/32, art. 1º).

O que o robô faz, todo dia:
  1. Preenche prazoDecisao, prazoProrrogado e prazoRecurso quando estão vazios.
  2. Cria tarefa 5 dias antes e no dia do vencimento de cada prazo.
  3. Cria tarefa "cobrar resposta" quando o prazo de decisão passou sem decisão.
  4. Avisa quando a nota mais antiga de um caso sem protocolo está a menos de
     180 dias de prescrever.

Uso:
  TWENTY_URL=... TWENTY_TOKEN=... python3 robos/prazos.py [--hoje 2026-12-02] [--seco]
"""
import argparse
import datetime as dt
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "twenty"))


def pascoa(ano):
    a = ano % 19
    b, c = divmod(ano, 100)
    d, e = divmod(b, 4)
    f = (b + 8) // 25
    g = (b - f + 1) // 3
    h = (19 * a + b - d - g + 15) % 30
    i, k = divmod(c, 4)
    l_ = (32 + 2 * e + 2 * i - h - k) % 7
    m = (a + 11 * h + 22 * l_) // 451
    mes, dia = divmod(h + l_ - 7 * m + 114, 31)
    return dt.date(ano, mes, dia + 1)


def feriados(ano):
    p = pascoa(ano)
    fixos = [(1, 1), (4, 21), (5, 1), (9, 7), (10, 12), (11, 2), (11, 15), (11, 20), (12, 25)]
    moveis = [p - dt.timedelta(days=48), p - dt.timedelta(days=47),  # carnaval (sem expediente federal)
              p - dt.timedelta(days=2),  # sexta-feira santa
              p + dt.timedelta(days=60)]  # Corpus Christi
    return {dt.date(ano, m, d) for m, d in fixos} | set(moveis)


def util(d):
    return d.weekday() < 5 and d not in feriados(d.year)


def vencimento(inicio, dias):
    d = inicio + dt.timedelta(days=dias)
    while not util(d):
        d += dt.timedelta(days=1)
    return d


def data(s):
    return dt.date.fromisoformat(s[:10]) if s else None


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--hoje", type=dt.date.fromisoformat, default=dt.date.today())
    ap.add_argument("--seco", action="store_true", help="só mostra; não grava")
    a = ap.parse_args()
    hoje = a.hoje

    from cliente import chamar, listar
    from acoes import criar_tarefa, tarefa_existe

    def tarefa(titulo, texto, vence, caso_id):
        print("  •", titulo)
        if not a.seco and not tarefa_existe(titulo):
            criar_tarefa(titulo, texto, vence.isoformat(), caso_id=caso_id)

    casos = {c["id"]: c for c in listar("casos")}
    protocolos = listar("protocolos")
    print(f"{len(protocolos)} protocolo(s), {len(casos)} caso(s). Hoje: {hoje:%d/%m/%Y}.")

    for p in protocolos:
        nome = p.get("name") or p.get("numeroProcesso") or p["id"][:8]
        caso_id = p.get("casoId")
        prot = data(p.get("dataProtocolo"))
        if not prot:
            continue
        novos = {}
        if not p.get("prazoDecisao"):
            novos["prazoDecisao"] = vencimento(prot, 30).isoformat()
        if not p.get("prazoProrrogado"):
            novos["prazoProrrogado"] = vencimento(prot, 60).isoformat()
        decisao = data(p.get("dataDecisao"))
        if decisao and p.get("situacao") in ("INDEFERIDO", "DEFERIDO_PARCIAL") and not p.get("prazoRecurso"):
            novos["prazoRecurso"] = vencimento(decisao, 10).isoformat()
        if novos and not a.seco:
            chamar("PATCH", f"protocolos/{p['id']}", novos)
        p = {**p, **novos}

        situacao = p.get("situacao") or "AGUARDANDO"
        if situacao in ("AGUARDANDO", "PRORROGADO"):
            limite = data(p["prazoProrrogado"] if situacao == "PRORROGADO" else p["prazoDecisao"])
            faltam = (limite - hoje).days
            if 0 < faltam <= 5:
                tarefa(f"Prazo de decisão em {faltam} dia(s): {nome}",
                       f"O órgão tem até {limite:%d/%m/%Y} para decidir (Lei 9.784/99, art. 49).", limite, caso_id)
            elif faltam <= 0:
                tarefa(f"Cobrar resposta do órgão: {nome}",
                       f"O prazo de decisão venceu em {limite:%d/%m/%Y} sem resposta registrada. "
                       "Gerar o documento de cobrança (documentos/gerar.py cobranca) e protocolar.",
                       hoje, caso_id)
        if p.get("prazoRecurso") and situacao in ("INDEFERIDO", "DEFERIDO_PARCIAL"):
            limite = data(p["prazoRecurso"])
            faltam = (limite - hoje).days
            if 0 <= faltam <= 5:
                tarefa(f"Recurso vence em {faltam} dia(s): {nome}",
                       f"Prazo para recorrer até {limite:%d/%m/%Y} (art. 59). Gerar com documentos/gerar.py recurso.",
                       limite, caso_id)

    # prescrição: casos ainda sem protocolo
    com_protocolo = {p.get("casoId") for p in protocolos}
    for c in casos.values():
        if c["id"] in com_protocolo or c.get("etapa") in ("PAGO", "PERDIDO"):
            continue
        r = chamar("GET", "notasAtrasadas", consulta={
            "filter": f"casoId[eq]:{c['id']}", "order_by": "dataPagamento[AscNullsLast]", "limit": 1})
        nota = next(iter(r.get("data", {}).values()), [])
        if not nota or not nota[0].get("dataPagamento"):
            continue
        prescreve = data(nota[0]["dataPagamento"]).replace(year=data(nota[0]["dataPagamento"]).year + 5)
        if (prescreve - hoje).days <= 180:
            tarefa(f"Prescrição em {prescreve:%d/%m/%Y}: {c['name']}",
                   "A nota mais antiga deste caso prescreve nessa data (Decreto 20.910/32). "
                   "Protocolar o requerimento antes.", prescreve - dt.timedelta(days=30), c["id"])
    print("Pronto.")


if __name__ == "__main__":
    main()
