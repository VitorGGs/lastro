"""Ações comuns que os robôs fazem no Twenty: tarefa, nota e consulta de casos."""
from cliente import chamar, listar


def _primeiro(r):
    return next(iter(r.get("data", {}).values()))


def criar_tarefa(titulo, texto="", vence=None, caso_id=None, empresa_id=None):
    corpo = {"title": titulo, "status": "TODO", "bodyV2": {"markdown": texto}}
    if vence:
        corpo["dueAt"] = f"{vence}T12:00:00.000Z" if len(vence) == 10 else vence
    t = _primeiro(chamar("POST", "tasks", corpo))
    if caso_id:
        chamar("POST", "taskTargets", {"taskId": t["id"], "targetCasoId": caso_id})
    if empresa_id:
        chamar("POST", "taskTargets", {"taskId": t["id"], "targetCompanyId": empresa_id})
    return t


def criar_nota(titulo, texto, caso_id=None, empresa_id=None):
    n = _primeiro(chamar("POST", "notes", {"title": titulo, "bodyV2": {"markdown": texto}}))
    if caso_id:
        chamar("POST", "noteTargets", {"noteId": n["id"], "targetCasoId": caso_id})
    if empresa_id:
        chamar("POST", "noteTargets", {"noteId": n["id"], "targetCompanyId": empresa_id})
    return n


def tarefa_existe(titulo):
    r = chamar("GET", "tasks", consulta={"filter": f'title[eq]:"{titulo}"', "limit": 1})
    return bool(next(iter(r.get("data", {}).values()), []))


def casos(etapas=None):
    itens = listar("casos")
    if etapas:
        itens = [c for c in itens if c.get("etapa") in etapas]
    return itens


def empresa(id_):
    return _primeiro(chamar("GET", f"companies/{id_}"))
