"""Página do cliente da Lastro + webhook do DocuSeal.

Cada caso tem uma chave secreta (campo "Chave da página do cliente" no Twenty).
O cliente abre /c/<chave> e vê: quanto tem a receber, em que etapa está, o que
já foi protocolado e com que prazo, e o que falta mandar. Pode enviar arquivos
por ali; cada arquivo vira uma tarefa "Conferir documento" no Twenty.

Rodar:
  pip install -r requirements.txt
  TWENTY_URL=... TWENTY_TOKEN=... PORTAL_ARQUIVOS=/dados/portal \
  DOCUSEAL_WEBHOOK_SEGREDO=... uvicorn portal.app:app --host 0.0.0.0 --port 8080
"""
import datetime as dt
import json
import os
import re
import sys
from pathlib import Path

from fastapi import FastAPI, File, Form, HTTPException, Request, UploadFile
from fastapi.responses import HTMLResponse, RedirectResponse
from jinja2 import Environment, FileSystemLoader, select_autoescape

RAIZ = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(RAIZ / "twenty"))
sys.path.insert(0, str(RAIZ / "assinatura"))
from cliente import chamar, listar  # noqa: E402
from acoes import criar_tarefa  # noqa: E402

ARQUIVOS = Path(os.environ.get("PORTAL_ARQUIVOS", RAIZ / "saida" / "portal"))
SEGREDO = os.environ.get("DOCUSEAL_WEBHOOK_SEGREDO", "")
CONTATO = os.environ.get("LASTRO_CONTATO", "")
LIMITE_MB = 25

ETAPAS = [("GARIMPO", "Achado"), ("CALCULO", "Calculado"), ("FICHA", "Ficha"), ("ABORDAGEM", "Conversa"),
          ("FECHAMENTO", "Contrato"), ("DOSSIE", "Documentos"), ("REQUERIMENTO", "Pedido ao órgão"),
          ("ACOMPANHAMENTO", "Acompanhamento"), ("RECEBIMENTO", "Recebimento"), ("PAGO", "Pago")]
DOCUMENTOS = [
    ("contrato_social", "Contrato social ou última alteração consolidada"),
    ("documento_representante", "Documento do representante legal"),
    ("contratos_adm", "Contratos com os órgãos e aditivos"),
    ("comprovantes_entrega", "Comprovantes de entrega das notas fiscais (e-mail, protocolo, recibo)"),
    ("notas_fiscais", "Cópias das notas fiscais (PDF ou XML)"),
    ("dados_bancarios", "Dados da conta para receber (banco, agência, conta)"),
]
SITUACAO_PROT = {"AGUARDANDO": "Aguardando decisão", "PRORROGADO": "Prazo prorrogado", "DEFERIDO": "Deferido",
                 "DEFERIDO_PARCIAL": "Deferido em parte", "INDEFERIDO": "Indeferido", "ARQUIVADO": "Arquivado"}
TIPO_PROT = {"REQUERIMENTO": "Requerimento", "COBRANCA": "Cobrança de resposta", "RECURSO": "Recurso",
             "DOCUMENTOS": "Juntada de documentos"}

app = FastAPI(title="Lastro · página do cliente", docs_url=None, redoc_url=None)
env = Environment(loader=FileSystemLoader(Path(__file__).parent / "modelos"), autoescape=select_autoescape())


def brl(micros):
    v = ((micros or {}).get("amountMicros") or 0) / 1_000_000
    return f"{v:,.2f}".replace(",", "X").replace(".", ",").replace("X", ".")


def br(d):
    return dt.date.fromisoformat(d[:10]).strftime("%d/%m/%Y") if d else "—"


def primeiro(r):
    return next(iter(r.get("data", {}).values()))


def caso_pela_chave(chave):
    if not re.fullmatch(r"[A-Za-z0-9_\-]{16,64}", chave or ""):
        raise HTTPException(404)
    r = chamar("GET", "casos", consulta={"filter": f'chavePortal[eq]:"{chave}"', "limit": 1})
    itens = next(iter(r.get("data", {}).values()), [])
    if not itens:
        raise HTTPException(404)
    return itens[0]


def filtrar(plural, caso_id):
    return listar(plural, filter=f"casoId[eq]:{caso_id}")


@app.get("/saude")
def saude():
    return {"ok": True}


@app.get("/c/{chave}", response_class=HTMLResponse)
def pagina(chave: str, enviado: str = ""):
    caso = caso_pela_chave(chave)
    emp = primeiro(chamar("GET", f"companies/{caso['empresaId']}")) if caso.get("empresaId") else {}
    notas = filtrar("notasAtrasadas", caso["id"])
    orgaos = {}
    for n in notas:
        if n.get("situacao") != "PROVADO":
            continue
        o = orgaos.setdefault(n.get("orgaoId"), {"n": 0, "micros": 0})
        o["n"] += 1
        o["micros"] += (n.get("encargo") or {}).get("amountMicros") or 0
    nomes = {}
    for oid in orgaos:
        if oid:
            o = primeiro(chamar("GET", f"orgaos/{oid}"))
            nomes[oid] = f"{o['name']} · UG {o.get('ug')}"
    lista_orgaos = sorted(
        [{"nome": nomes.get(k, "Órgão não identificado"), "n": v["n"], "valor": brl({"amountMicros": v["micros"]})}
         for k, v in orgaos.items()], key=lambda x: -x["n"])
    protocolos = [{
        "tipo": TIPO_PROT.get(p.get("tipo"), p.get("tipo") or ""), "numero": p.get("numeroProcesso") or "—",
        "data": br(p.get("dataProtocolo")), "prazo": br(p.get("prazoProrrogado") if p.get("situacao") == "PRORROGADO" else p.get("prazoDecisao")),
        "situacao": SITUACAO_PROT.get(p.get("situacao"), "Aguardando decisão"), "cod": p.get("situacao") or "AGUARDANDO",
    } for p in filtrar("protocolos", caso["id"])]
    recebidos = caso.get("documentosRecebidos") or []
    if isinstance(recebidos, str):
        recebidos = json.loads(recebidos or "[]")
    tipos_recebidos = {d.get("tipo") for d in recebidos}
    idx = next((i for i, e in enumerate(ETAPAS) if e[0] == caso.get("etapa")), 0)
    link = (caso.get("linkAssinatura") or {}).get("primaryLinkUrl")
    html = env.get_template("caso.html").render(
        empresa=emp.get("razaoSocial") or emp.get("name") or "", cnpj=emp.get("cnpj") or "",
        valor=brl(caso.get("valorProvado")), teto=brl(caso.get("valorTeto")) if (caso.get("valorTeto") or {}).get("amountMicros") else "",
        notas=caso.get("notasAtrasadas") or len(notas), atraso=int(caso.get("atrasoMediano") or 0),
        periodo=caso.get("periodo") or "", etapas=ETAPAS, etapa_idx=idx, perdido=caso.get("etapa") == "PERDIDO",
        orgaos=lista_orgaos, protocolos=protocolos, documentos=DOCUMENTOS, tipos_recebidos=tipos_recebidos,
        recebidos=recebidos, link_assinatura=link if caso.get("etapa") == "FECHAMENTO" else None,
        contrato=br(caso.get("contratoAssinadoEm")) if caso.get("contratoAssinadoEm") else "",
        enviado=enviado, chave=chave, contato=CONTATO, hoje=dt.date.today().strftime("%d/%m/%Y"),
        limite=LIMITE_MB)
    return HTMLResponse(html, headers={"X-Robots-Tag": "noindex", "Referrer-Policy": "no-referrer"})


@app.post("/c/{chave}/enviar")
async def enviar(chave: str, tipo: str = Form(...), arquivo: UploadFile = File(...)):
    caso = caso_pela_chave(chave)
    if tipo not in dict(DOCUMENTOS) and tipo != "outro":
        raise HTTPException(400, "tipo de documento inválido")
    dados = await arquivo.read()
    if len(dados) > LIMITE_MB * 1024 * 1024:
        raise HTTPException(413, f"arquivo maior que {LIMITE_MB} MB")
    nome = re.sub(r"[^\w.\- ]", "_", arquivo.filename or "arquivo")[:120]
    pasta = ARQUIVOS / caso["id"]
    pasta.mkdir(parents=True, exist_ok=True)
    carimbo = dt.datetime.now().strftime("%Y%m%d-%H%M%S")
    destino = pasta / f"{carimbo}-{tipo}-{nome}"
    destino.write_bytes(dados)
    recebidos = caso.get("documentosRecebidos") or []
    if isinstance(recebidos, str):
        recebidos = json.loads(recebidos or "[]")
    recebidos.append({"tipo": tipo, "nome": nome, "arquivo": destino.name, "quando": dt.datetime.now().isoformat(timespec="minutes")})
    chamar("PATCH", f"casos/{caso['id']}", {"documentosRecebidos": recebidos})
    rotulo = dict(DOCUMENTOS).get(tipo, "Outro documento")
    criar_tarefa(f"Conferir documento do cliente: {rotulo}",
                 f"Arquivo **{nome}** enviado pela página do cliente.\n\nGuardado em `{destino}`.",
                 dt.date.today().isoformat(), caso_id=caso["id"])
    return RedirectResponse(f"/c/{chave}?enviado={tipo}", status_code=303)


@app.post("/webhooks/docuseal")
async def webhook_docuseal(request: Request):
    if not SEGREDO or request.headers.get("X-Lastro-Segredo") != SEGREDO:
        raise HTTPException(401)
    from docuseal import processar_webhook
    return {"resultado": processar_webhook(await request.json())}
