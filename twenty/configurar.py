"""Cria no Twenty os objetos, campos, relações e o quadro (kanban) da Lastro.

Uso:
  TWENTY_URL=... TWENTY_TOKEN=... python3 twenty/configurar.py

Pode rodar quantas vezes quiser: só cria o que ainda não existe.
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from cliente import chamar, listar, ErroTwenty  # noqa: E402
from modelo import CAMPOS_EXTRA, OBJETOS  # noqa: E402


def objetos_por_nome():
    return {o["nameSingular"]: o for o in listar("metadata/objects")}


def garantir_objeto(spec, existentes):
    if spec["nameSingular"] in existentes:
        return existentes[spec["nameSingular"]]
    corpo = {k: spec[k] for k in ("nameSingular", "namePlural", "labelSingular", "labelPlural", "icon", "description")}
    r = chamar("POST", "metadata/objects", corpo)
    obj = r.get("data", r)
    obj = obj.get("createOneObject", obj) if isinstance(obj, dict) else obj
    print(f"  + objeto {spec['labelSingular']}")
    return obj


def garantir_campo(obj, campo, nomes):
    if campo["name"] in nomes:
        return
    corpo = {"objectMetadataId": obj["id"], **{k: v for k, v in campo.items()}}
    chamar("POST", "metadata/fields", corpo)
    nomes.add(campo["name"])
    print(f"    + campo {obj['nameSingular']}.{campo['name']}")


def garantir_relacao(obj, rel, objs, nomes):
    if rel["name"] in nomes:
        return
    alvo = objs[rel["alvo"]]
    corpo = {
        "objectMetadataId": obj["id"],
        "name": rel["name"],
        "label": rel["label"],
        "type": "RELATION",
        "icon": rel.get("icone", "IconLink"),
        "relationCreationPayload": {
            "type": "MANY_TO_ONE",
            "targetObjectMetadataId": alvo["id"],
            "targetFieldLabel": rel["rotuloInverso"],
            "targetFieldIcon": rel.get("icone", "IconLink"),
        },
    }
    chamar("POST", "metadata/fields", corpo)
    nomes.add(rel["name"])
    print(f"    + relação {obj['nameSingular']}.{rel['name']} → {rel['alvo']}")


def garantir_kanban_casos(objs):
    caso = objs["caso"]
    etapa = next(f for f in caso["fields"] if f["name"] == "etapa")
    valor = next(f for f in caso["fields"] if f["name"] == "valorProvado")
    views = [v for v in listar("metadata/views") if v.get("objectMetadataId") == caso["id"]]
    if any(v.get("type") == "KANBAN" for v in views):
        return
    r = chamar("POST", "metadata/views", {
        "name": "Esteira", "objectMetadataId": caso["id"], "type": "KANBAN", "icon": "IconLayoutKanban",
        "mainGroupByFieldMetadataId": etapa["id"],
        "kanbanAggregateOperation": "SUM", "kanbanAggregateOperationFieldMetadataId": valor["id"],
    })
    view = r.get("data", r)
    view = view.get("createOneView", view) if isinstance(view, dict) and "createOneView" in view else view
    # O Twenty cria sozinho uma coluna por etapa ao agrupar pelo campo; só completa se faltar.
    ja = {g["fieldValue"] for g in listar("metadata/viewGroups") if g.get("viewId") == view["id"]}
    for i, op in enumerate(etapa.get("options") or []):
        if op["value"] not in ja:
            chamar("POST", "metadata/viewGroups", {"viewId": view["id"], "fieldValue": op["value"], "isVisible": True, "position": i})
    visiveis = ["name", "empresa", "valorProvado", "valorTeto", "notasAtrasadas"]
    por_nome = {f["name"]: f for f in caso["fields"]}
    for i, n in enumerate(visiveis):
        if n in por_nome:
            chamar("POST", "metadata/viewFields", {"viewId": view["id"], "fieldMetadataId": por_nome[n]["id"], "isVisible": True, "position": i})
    print("  + quadro Esteira (kanban por etapa, soma do valor provado)")


# Colunas que aparecem na tabela padrão de cada objeto (o resto fica escondido).
COLUNAS = {
    "caso": ["name", "etapa", "empresa", "valorProvado", "notasAtrasadas", "atrasoMediano", "periodo", "contratoAssinadoEm"],
    "notaAtrasada": ["name", "caso", "orgao", "contrato", "mesServico", "vencimento", "dataPagamento", "diasAtraso",
                     "valorNota", "encargo", "situacao"],
    "orgao": ["name", "ug", "orgaoSuperior", "uf", "canalProtocolo", "emailProtocolo"],
    "protocolo": ["name", "caso", "orgao", "tipo", "numeroProcesso", "dataProtocolo", "prazoDecisao", "prazoProrrogado",
                  "situacao", "valorPedido", "valorReconhecido"],
    "honorario": ["name", "caso", "dataPagamentoCliente", "valorRecebidoCliente", "percentual", "valorHonorario",
                  "vencimento", "situacao"],
    "company": ["name", "cnpj", "creditoEstimado", "representante", "emailRepresentante", "origemLead",
                "excluidaPresidencia"],
}


def arrumar_tabelas(objs):
    todos_vf = listar("metadata/viewFields")
    for nome, cols in COLUNAS.items():
        obj = objs.get(nome)
        if not obj:
            continue
        por_nome = {f["name"]: f for f in obj["fields"]}
        for view in [v for v in listar("metadata/views")
                     if v.get("objectMetadataId") == obj["id"] and v.get("type") == "TABLE"]:
            _colunas(view, cols, por_nome, todos_vf)
        print(f"  = colunas de {nome}")


def _colunas(view, cols, por_nome, todos_vf):
    vf = {x["fieldMetadataId"]: x for x in todos_vf if x["viewId"] == view["id"]}
    ids_cols = [por_nome[c]["id"] for c in cols if c in por_nome]
    for pos, fid in enumerate(ids_cols):
        if fid in vf:
            if not vf[fid]["isVisible"] or vf[fid]["position"] != pos:
                chamar("PATCH", f"metadata/viewFields/{vf[fid]['id']}", {"isVisible": True, "position": pos})
        else:
            chamar("POST", "metadata/viewFields", {"viewId": view["id"], "fieldMetadataId": fid,
                                                   "isVisible": True, "position": pos})
    for fid, x in vf.items():
        if fid not in ids_cols and x["isVisible"]:
            chamar("PATCH", f"metadata/viewFields/{x['id']}", {"isVisible": False})


def limpar_exemplos():
    """Apaga as empresas/pessoas/oportunidades de demonstração que o Twenty cria sozinho."""
    for plural in ("opportunities", "people", "companies"):
        for x in listar(plural):
            if (x.get("createdBy") or {}).get("source") == "SYSTEM":
                chamar("DELETE", f"{plural}/{x['id']}")
                print(f"  - exemplo apagado: {plural} {x.get('name')}")


def main():
    print("Configurando o Twenty da Lastro…")
    objs = objetos_por_nome()
    for nome, campos in CAMPOS_EXTRA.items():
        nomes = {f["name"] for f in objs[nome]["fields"]}
        for c in campos:
            garantir_campo(objs[nome], c, nomes)
    for spec in OBJETOS:
        garantir_objeto(spec, objs)
    objs = objetos_por_nome()
    for spec in OBJETOS:
        obj = objs[spec["nameSingular"]]
        nomes = {f["name"] for f in obj["fields"]}
        for c in spec["campos"]:
            garantir_campo(obj, c, nomes)
    objs = objetos_por_nome()
    for spec in OBJETOS:
        obj = objs[spec["nameSingular"]]
        nomes = {f["name"] for f in obj["fields"]}
        for rel in spec.get("relacoes", []):
            garantir_relacao(obj, rel, objs, nomes)
    objs = objetos_por_nome()
    try:
        garantir_kanban_casos(objs)
    except ErroTwenty as e:
        print("  ! quadro kanban não criado automaticamente:", e)
        print("    Crie à mão: Casos > + Visualização > Kanban > agrupar por Etapa.")
    arrumar_tabelas(objetos_por_nome())
    limpar_exemplos()
    print("Pronto.")


if __name__ == "__main__":
    main()
