"""Leva os casos calculados (casos.json) para o Twenty.

Para cada caso: cria ou atualiza a empresa (pelo CNPJ), os órgãos (pela UG),
o Caso com os valores e todas as notas atrasadas ligadas a ele.

Uso:
  TWENTY_URL=... TWENTY_TOKEN=... python3 robos/sincronizar_twenty.py dados/casos.json [--so nova-rio,vinil]

Não mexe na etapa de um caso que já existe (quem move é a equipe).
"""
import argparse
import json
import secrets
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "twenty"))
from cliente import chamar  # noqa: E402

# Etapa inicial de quem entra no sistema já com ficha pronta.
ETAPA_INICIAL = "FICHA"
# Casos que ficaram fracos depois da revisão e não devem ir para abordagem.
ETAPA_ESPECIAL = {"map": "CALCULO"}


def brl(v):
    return {"amountMicros": int(round((v or 0) * 1_000_000)), "currencyCode": "BRL"}


def nome_curto(nome):
    tira = ("LTDA", "LTDA.", "EIRELI", "S/A", "SA", "ME", "-")
    partes = [p.strip("-") for p in nome.replace(".", " ").split() if p.upper() not in tira]
    partes = [p for p in partes if p]
    return " ".join(partes).title()


def buscar(plural, campo, valor):
    r = chamar("GET", plural, consulta={"filter": f'{campo}[eq]:"{valor}"', "limit": 1})
    itens = next(iter(r.get("data", {}).values()), [])
    return itens[0] if itens else None


def criar(plural, corpo):
    r = chamar("POST", plural, corpo)
    return next(iter(r.get("data", {}).values()))


def atualizar(plural, id_, corpo):
    chamar("PATCH", f"{plural}/{id_}", corpo)


def garantir_empresa(c):
    cnpj = c["cnpjs"][0]
    emp = buscar("companies", "cnpj", cnpj)
    corpo = {"name": nome_curto(c["nome"]), "cnpj": cnpj, "creditoEstimado": brl(c["cn_enc"]),
             "origemLead": "DADOS_PUBLICOS"}
    if emp:
        atualizar("companies", emp["id"], {"creditoEstimado": corpo["creditoEstimado"], "cnpj": cnpj})
        return emp["id"]
    return criar("companies", corpo)["id"]


def mapa_ug(c):
    """Número do contrato → (UG, nome da unidade, órgão)."""
    m = {}
    for k in c.get("contratos", []):
        m[k["numero"]] = (k["ug"], k.get("unidade") or "", k.get("orgao") or "")
    return m


_orgaos = {}


def garantir_orgao(ug, unidade, superior):
    if ug in _orgaos:
        return _orgaos[ug]
    o = buscar("orgaos", "ug", ug)
    if not o:
        o = criar("orgaos", {"name": unidade.title()[:120] or f"UG {ug}", "ug": ug, "orgaoSuperior": superior.title()})
    _orgaos[ug] = o["id"]
    return o["id"]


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


def situacao_nota(n):
    st = (n.get("status") or "ok").lower()
    if st.startswith("descart"):
        return "DESCARTADA"
    if st.startswith("alerta"):
        return "ALERTA"
    return "PROVADO"


def sincronizar_caso(c):
    emp_id = garantir_empresa(c)
    nome = f"{nome_curto(c['nome'])} · encargos de atraso"
    caso = buscar("casos", "name", nome)
    valores = {
        "valorProvado": brl(c["cn_enc"]),
        "notasAtrasadas": c.get("cn_late"),
        "atrasoMediano": c.get("cn_med"),
        "periodo": "02/01/2025 a 25/11/2026",
    }
    if caso:
        atualizar("casos", caso["id"], valores)
        existentes = notas_do_caso(caso["id"])
        if len(existentes) == len(c["notas"]):
            print(f"  = {nome}: valores atualizados, {len(existentes)} notas já estavam lá")
            return
        # carga anterior incompleta ou cálculo refeito: troca as notas
        for n in existentes:
            chamar("DELETE", f"notasAtrasadas/{n['id']}")
    else:
        caso = criar("casos", {"name": nome, "empresaId": emp_id,
                               "etapa": ETAPA_ESPECIAL.get(c["key"], ETAPA_INICIAL),
                               "chavePortal": secrets.token_urlsafe(18), **valores})
    ugs = mapa_ug(c)
    lote = []
    for n in c["notas"]:
        ug, unidade, superior = (n.get("ug"), n.get("unidade") or "", n.get("orgao") or "")
        if not ug and n.get("ctr") in ugs:
            ug, unidade2, superior = ugs[n["ctr"]]
            unidade = unidade or unidade2
        org_id = garantir_orgao(ug, unidade, superior) if ug else None
        lote.append({
            "name": f"NF {n['nf']}",
            "casoId": caso["id"],
            **({"orgaoId": org_id} if org_id else {}),
            "contrato": n.get("ctr"),
            "mesServico": n.get("mesref"),
            "vencimento": n.get("venc_usado") or n.get("venc"),
            "dataPagamento": n.get("obdate"),
            "ordemBancaria": n.get("ob"),
            "diasAtraso": n.get("atraso"),
            "valorNota": brl(n.get("valor")),
            "encargo": brl(n.get("enc")),
            "situacao": situacao_nota(n),
        })
    for i in range(0, len(lote), 60):
        chamar("POST", "batch/notasAtrasadas", lote[i:i + 60])
    valor = f"{c['cn_enc']:,.2f}".replace(",", "X").replace(".", ",").replace("X", ".")
    print(f"  + {nome}: {len(lote)} notas, R$ {valor}")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("casos")
    ap.add_argument("--so", help="chaves separadas por vírgula (ex.: nova-rio,vinil)")
    a = ap.parse_args()
    casos = json.load(open(a.casos))
    if a.so:
        quero = set(a.so.split(","))
        casos = [c for c in casos if c["key"] in quero]
    print(f"Sincronizando {len(casos)} caso(s) com o Twenty…")
    for c in casos:
        sincronizar_caso(c)
    print("Pronto.")


if __name__ == "__main__":
    main()
