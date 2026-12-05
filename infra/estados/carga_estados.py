"""Sobe a base calculada dos estados para a consulta gratuita do site (tabela praxe_base_uf).

Uso:
  PRAXE_TOKEN=... python3 -I carga_estados.py <pasta praxe/estados> [UF ...] [--seco]

- Lê <pasta>/<UF>/base-<uf>.json (gerado pelos scripts de cada estado; ver LEIA.md da pasta).
- Sem UF na linha de comando, sobe todos os estados que têm base-<uf>.json.
- Cada estado é recarregado inteiro: as linhas vão com um lote novo e, no fim, a função apaga
  o que ficou do lote anterior (CNPJ que saiu da base sai também da consulta).
- --seco só mostra o que subiria, sem chamar a função.
- PRAXE_TOKEN é o carga_token de praxe_config (o mesmo segredo PRAXE_TOKEN dos robôs).

O que vai para o banco por empresa: valor (encargo estimado, "enc"), total pago, nº de órgãos,
nº de contratos/empenhos com valor e até 10 deles (unidade e número). Nada de datas, atraso ou régua.
"""
import json
import os
import re
import sys
import time
import urllib.request
from collections import defaultdict
from pathlib import Path

API = "https://tfvukhqkebdulwizhanv.supabase.co/functions/v1/praxe-consulta"
MIN_ENC = 1  # empresa sem encargo nenhum não entra (não muda o resultado de ninguém)


def contratos(e):
    """Agrupa os pagamentos com valor por contrato (ou empenho, quando o estado não dá o contrato)."""
    g = defaultdict(lambda: {"enc": 0.0, "ug": ""})
    for it in e.get("itens") or []:
        if it.get("alerta") or not it.get("enc"):
            continue
        num = str(it.get("ctr") or it.get("ne") or "").strip()
        ug = str(it.get("ug") or "").strip()
        k = num or ug
        if not k:
            continue
        g[k]["enc"] += it["enc"]
        g[k]["ug"] = g[k]["ug"] or ug
        g[k]["num"] = num
    lista = []
    for k, v in sorted(g.items(), key=lambda kv: -kv[1]["enc"]):
        ug = v["ug"]
        if not ug or re.fullmatch(r"[\d .-]+", ug):  # SP só traz o código da unidade: não mostra
            continue
        lista.append({"numero": v.get("num", ""), "unidade": ug[:120]})
    return len(g), lista[:10]


def linhas(base):
    out = []
    for e in base["empresas"]:
        cnpj = re.sub(r"\D", "", str(e.get("cnpj", ""))).zfill(14)
        enc = e.get("enc") or 0
        if len(cnpj) != 14 or enc < MIN_ENC:
            continue
        n, lista = contratos(e)
        out.append({
            "cnpj": cnpj, "nome": e.get("nome"), "valor": round(enc), "pago": round(e.get("pago") or 0),
            "orgaos": max(1, len(e.get("ug") or [])), "contratos": max(1, n), "contratos_lista": lista,
        })
    return out


def chama(corpo):
    req = urllib.request.Request(API, data=json.dumps(corpo).encode(), headers={"Content-Type": "application/json"})
    for tentativa in range(5):
        try:
            with urllib.request.urlopen(req, timeout=120) as r:
                return json.loads(r.read())
        except urllib.error.HTTPError as err:
            raise SystemExit(f"erro {err.code}: {err.read()[:300]!r}")
        except Exception as err:  # rede: tenta de novo
            time.sleep(3 * (tentativa + 1))
            ultimo = err
    raise SystemExit(f"sem conexão: {ultimo}")


def main():
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    seco = "--seco" in sys.argv
    if not args:
        raise SystemExit(__doc__)
    pasta = Path(args[0])
    ufs = [u.upper() for u in args[1:]] or sorted(p.parent.name for p in pasta.glob("*/base-*.json"))
    token = os.environ.get("PRAXE_TOKEN", "")
    if not seco and not token:
        raise SystemExit("falta PRAXE_TOKEN")
    lote = time.strftime("%Y%m%d-%H%M%S")
    for uf in ufs:
        arq = pasta / uf / f"base-{uf.lower()}.json"
        ls = linhas(json.loads(arq.read_text()))
        soma = sum(x["valor"] for x in ls)
        print(f"{uf}: {len(ls)} empresas, R$ {soma/1e6:.1f} mi, {sum(x['valor'] >= 2000 for x in ls)} com R$ 2 mil ou mais", flush=True)
        if seco or not ls:
            continue
        for i in range(0, len(ls), 1000):
            chama({"acao": "carga_uf", "token": token, "uf": uf, "lote": lote, "linhas": ls[i:i + 1000]})
        print("  ", chama({"acao": "carga_uf_fim", "token": token, "uf": uf, "lote": lote}), flush=True)


if __name__ == "__main__":
    main()
