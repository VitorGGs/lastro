"""Assinatura do contrato + procuração pelo DocuSeal.

Configuração (variáveis de ambiente):
  DOCUSEAL_URL       ex.: https://assinar.lastro.com.br
  DOCUSEAL_TOKEN     Configurações > API no DocuSeal
  DOCUSEAL_MODELO    id do modelo "Contrato + Procuração" no DocuSeal
  TWENTY_URL, TWENTY_TOKEN

Uma vez só (ou quando o texto do contrato mudar):
  1. python3 assinatura/contrato_pdf.py saida/modelo-contrato.pdf
  2. Envie saida/modelo-contrato.pdf no DocuSeal (botão Upload) e anote o id.
  3. python3 assinatura/docuseal.py configurar --modelo <id>
     (põe os campos nos quadros e as duas assinaturas, nas posições certas)

Para cada cliente:
  python3 assinatura/docuseal.py enviar --caso "Nome da Empresa" --percentual 20 [--sem-email]

Quando o cliente e a Lastro assinam, o DocuSeal chama o webhook (portal/app.py,
rota /webhooks/docuseal), que move o caso para "6 Dossiê" e grava a data.
"""
import argparse
import datetime as dt
import json
import os
import sys
import urllib.request
import uuid
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(RAIZ / "twenty"))
sys.path.insert(0, str(RAIZ / "documentos"))
sys.path.insert(0, str(RAIZ / "assinatura"))

URL = os.environ.get("DOCUSEAL_URL", "http://localhost:3001").rstrip("/")
TOKEN = os.environ.get("DOCUSEAL_TOKEN", "")


def ds(metodo, caminho, corpo=None):
    req = urllib.request.Request(f"{URL}/api/{caminho}", method=metodo,
                                 data=json.dumps(corpo).encode() if corpo is not None else None)
    req.add_header("X-Auth-Token", TOKEN)
    req.add_header("Content-Type", "application/json")
    try:
        with urllib.request.urlopen(req, timeout=60) as r:
            return json.loads(r.read() or b"{}")
    except urllib.error.HTTPError as e:
        raise SystemExit(f"DocuSeal {metodo} {caminho}: {e.code} {e.read().decode()[:400]}")


def configurar(modelo_id):
    from contrato_pdf import CONTRATADA, CONTRATANTE, gerar
    campos = gerar(str(RAIZ / "saida" / "_tmp-modelo.pdf"))
    t = ds("GET", f"templates/{modelo_id}")
    doc_uuid = t["documents"][0]["uuid"]
    papeis = {CONTRATANTE: t["submitters"][0]["uuid"]}
    subs = [{"name": CONTRATANTE, "uuid": papeis[CONTRATANTE]}]
    if len(t["submitters"]) > 1:
        papeis[CONTRATADA] = t["submitters"][1]["uuid"]
    else:
        papeis[CONTRATADA] = str(uuid.uuid4())
    subs.append({"name": CONTRATADA, "uuid": papeis[CONTRATADA]})
    fields = []
    for c in campos:
        fields.append({
            "uuid": str(uuid.uuid5(uuid.NAMESPACE_URL, "lastro-contrato/" + c["name"])),
            "name": c["name"], "type": c["type"], "required": c["type"] == "signature",
            "readonly": c["type"] != "signature",
            "submitter_uuid": papeis[c["role"]],
            "areas": [{**c["area"], "attachment_uuid": doc_uuid}],
        })
    ds("PUT", f"templates/{modelo_id}", {"name": "Lastro · Contrato de honorários + Procuração",
                                         "submitters": subs, "fields": fields})
    print(f"Modelo {modelo_id} configurado: {len(fields)} campos, papéis {list(papeis)}.")


def valores_do_caso(caso, percentual):
    import gerar as g
    from cliente import chamar
    ctx = g.base(caso)
    g.com_percentual(ctx, caso, percentual)
    notas = g.notas_do_caso(caso["id"])
    orgaos = []
    for org_id, ns in g.orgaos_do_caso(notas).items():
        o = g.primeiro(chamar("GET", f"orgaos/{org_id}"))
        orgaos.append(f"{o['name']} (UG {o.get('ug')})")
    e, lastro = ctx["empresa"], ctx["lastro"]
    pct = ctx["percentual"]
    return {
        "Contratante razão social": e["razao_social"], "Contratante CNPJ": e["cnpj"],
        "Contratante endereço": e["endereco"], "Contratante representante": e["representante"],
        "Contratante cargo": e["cargo_representante"], "Contratante CPF": e["cpf_representante"],
        "Contratada razão social": lastro["razao_social"], "Contratada CNPJ": lastro["cnpj"],
        "Contratada endereço": lastro["endereco"], "Foro": lastro["foro"],
        "Contratada representante": lastro["representante"], "Contratada CPF": lastro["cpf_representante"],
        "Percentual": f"{pct}%", "Percentual por extenso": f"{ctx['percentual_extenso']} por cento",
        "Data do cálculo": ctx["data_calculo"],
        "Valor documentado": f"R$ {ctx['caso']['valor_provado']}",
        "Órgãos": "; ".join(orgaos) or "a definir",
    }, g.faltando


def enviar(a):
    import gerar as g
    from cliente import chamar
    caso = g.achar_caso(a.caso)
    valores, faltando = valores_do_caso(caso, a.percentual)
    if faltando and not a.mesmo_assim:
        print("Não enviei: faltam dados no cadastro (o contrato sairia com [PREENCHER]):")
        for x in dict.fromkeys(faltando):
            print("  -", x)
        print("Corrija no Twenty (empresa) e em documentos/lastro.json, ou use --mesmo-assim para testar.")
        return
    emp = g.primeiro(chamar("GET", f"companies/{caso['empresaId']}"))
    email_cliente = a.email or ((emp.get("emailRepresentante") or {}).get("primaryEmail"))
    lastro = g.lastro_cfg()
    if not email_cliente:
        raise SystemExit("Falta o e-mail do representante da empresa (campo 'E-mail do representante').")
    r = ds("POST", "submissions", {
        "template_id": int(os.environ.get("DOCUSEAL_MODELO", a.modelo or 0)),
        "send_email": not a.sem_email,
        "order": "random",
        "external_id": caso["id"],
        "submitters": [
            {"role": "Contratante", "email": email_cliente, "name": emp.get("representante") or emp["name"],
             "external_id": caso["id"],
             "fields": [{"name": k, "default_value": v, "readonly": True} for k, v in valores.items()]},
            {"role": "Contratada", "email": lastro["email"], "name": lastro["representante"]},
        ],
    })
    subs = r if isinstance(r, list) else r.get("submitters", [])
    link = next((s.get("embed_src") for s in subs if s.get("role") == "Contratante"), None)
    chamar("PATCH", f"casos/{caso['id']}", {
        "etapa": "FECHAMENTO",
        "linkAssinatura": {"primaryLinkUrl": link or "", "primaryLinkLabel": "Assinar contrato"},
    })
    print(f"Enviado para assinatura: {email_cliente}" + (" (sem e-mail; mande o link)" if a.sem_email else ""))
    print("Link do cliente:", link)


def processar_webhook(evento):
    """Chamado pelo portal quando o DocuSeal avisa. Devolve texto do que fez."""
    from cliente import chamar
    from acoes import criar_nota
    tipo = evento.get("event_type")
    dados = evento.get("data") or {}
    caso_id = dados.get("external_id") or (dados.get("submission") or {}).get("external_id")
    if tipo != "submission.completed" or not caso_id:
        return f"ignorado ({tipo})"
    hoje = dt.date.today().isoformat()
    chamar("PATCH", f"casos/{caso_id}", {"etapa": "DOSSIE", "contratoAssinadoEm": hoje})
    docs = dados.get("documents") or []
    texto = "Contrato e procuração assinados por todas as partes.\n\n" + "\n".join(
        f"- [{d.get('name')}]({d.get('url')})" for d in docs)
    criar_nota("Contrato assinado", texto, caso_id=caso_id)
    return f"caso {caso_id} movido para Dossiê"


def main():
    ap = argparse.ArgumentParser()
    sub = ap.add_subparsers(dest="cmd", required=True)
    s = sub.add_parser("configurar")
    s.add_argument("--modelo", required=True)
    s = sub.add_parser("enviar")
    s.add_argument("--caso", required=True)
    s.add_argument("--percentual", type=float)
    s.add_argument("--email", help="e-mail de quem assina pela empresa (se não estiver no cadastro)")
    s.add_argument("--modelo")
    s.add_argument("--sem-email", action="store_true", help="não manda e-mail; só gera o link")
    s.add_argument("--mesmo-assim", action="store_true", help="envia mesmo com dados faltando (só para teste)")
    a = ap.parse_args()
    if a.cmd == "configurar":
        configurar(a.modelo)
    else:
        enviar(a)


if __name__ == "__main__":
    main()
