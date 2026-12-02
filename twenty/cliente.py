"""Cliente mínimo da API REST do Twenty (dados e metadados).

Configuração por variáveis de ambiente:
  TWENTY_URL   ex.: https://crm.lastro.com.br  (padrão http://localhost:3000)
  TWENTY_TOKEN chave criada em Configurações > Developers > API Keys
"""
import json
import os
import time
import urllib.error
import urllib.request

URL = os.environ.get("TWENTY_URL", "http://localhost:3000").rstrip("/")
TOKEN = os.environ.get("TWENTY_TOKEN", "")


class ErroTwenty(Exception):
    pass


def chamar(metodo, caminho, corpo=None, consulta=None, tentativas=40):
    """Chama a API. Espera e tenta de novo enquanto o Twenty ainda aplica
    mudanças de estrutura anteriores ("deferred schema operation")."""
    for i in range(tentativas):
        try:
            return _chamar(metodo, caminho, corpo, consulta)
        except ErroTwenty as e:
            if "deferred schema operation" in str(e) and i < tentativas - 1:
                time.sleep(3)
                continue
            if "RATE_LIMITED" in str(e) and i < tentativas - 1:
                # limite padrão do Twenty: 100 chamadas por minuto por chave
                time.sleep(5)
                continue
            raise


def _chamar(metodo, caminho, corpo=None, consulta=None):
    url = f"{URL}/rest/{caminho.lstrip('/')}"
    if consulta:
        url += "?" + urllib.parse.urlencode(consulta)
    dados = json.dumps(corpo).encode() if corpo is not None else None
    req = urllib.request.Request(url, data=dados, method=metodo)
    req.add_header("Authorization", f"Bearer {TOKEN}")
    req.add_header("Content-Type", "application/json")
    try:
        with urllib.request.urlopen(req, timeout=60) as r:
            txt = r.read().decode()
            return json.loads(txt) if txt else {}
    except urllib.error.HTTPError as e:
        raise ErroTwenty(f"{metodo} {caminho}: {e.code} {e.read().decode()[:500]}") from None


import urllib.parse  # noqa: E402  (usado em chamar)


def listar(caminho, **filtros):
    """Lista todos os itens de um endpoint paginado (metadados ou registros)."""
    itens, cursor = [], None
    while True:
        q = {"limit": 200, **filtros}
        if cursor:
            q["starting_after"] = cursor
        r = chamar("GET", caminho, consulta=q)
        dados = r.get("data", r)
        if isinstance(dados, dict):
            # registros: {"data": {"companies": [...]}}
            dados = next(iter(dados.values())) if dados else []
        itens += dados
        pi = r.get("pageInfo") or {}
        if not pi.get("hasNextPage") or not dados:
            return itens
        cursor = pi.get("endCursor")
