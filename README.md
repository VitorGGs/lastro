# Lastro

Sistema de operação da Lastro: achar empresas que receberam pagamentos federais com atraso, calcular o que elas
têm a receber, fechar contrato, montar os pedidos aos órgãos, acompanhar os prazos e avisar quando o dinheiro cai.

> Este repositório não guarda dados de clientes. Tudo que é de cliente fica em `dados/` e `saida/`, que estão no
> `.gitignore`, e no Twenty.

## Peças

| Pasta | O que é |
|---|---|
| `infra/twenty/` | Twenty, o CRM onde a equipe trabalha (esteira de casos, tarefas, notas, protocolos). Docker. |
| `infra/lastro/` | DocuSeal (assinatura do contrato) e a página do cliente. Docker. |
| `twenty/` | Cria no Twenty os objetos da Lastro (`configurar.py`) e o cliente da API usado por todo o resto. |
| `robos/garimpeiro/` | Varre o Portal da Transparência atrás de pagamentos com atraso. |
| `robos/calculista/` | Puxa as faturas no Contratos.gov.br, liga nota ↔ pagamento e calcula o encargo. |
| `robos/fichas/` | Gera a ficha de cada empresa para a abordagem. |
| `robos/sincronizar_twenty.py` | Carrega os casos calculados no Twenty. |
| `robos/prazos.py` | Calcula prazos (Lei 9.784: 30+30 dias para decidir, 10 para recorrer, prescrição de 5 anos) e cria tarefas. |
| `robos/vigia_pagamentos.py` | Lê as ordens bancárias do dia e avisa quando um órgão paga juros/correção a um cliente. |
| `documentos/` | Proposta, requerimento (um por órgão, com a planilha de cálculo), cobrança de resposta e recurso. |
| `assinatura/` | Contrato + procuração num PDF só, enviado para assinatura pelo DocuSeal. |
| `portal/` | Página do cliente: quanto tem a receber, etapa, pedidos e prazos, envio de documentos. |

Fluxo: **garimpo → cálculo → ficha → abordagem → fechamento (contrato) → dossiê → requerimento → acompanhamento → recebimento**.

## Instalar (servidor)

Precisa de um servidor com Docker (2 GB de RAM no mínimo; 4 GB é confortável) e Python 3.11+.

```bash
git clone https://github.com/vitorggs/lastro && cd lastro
pip install -r requirements.txt

# 1. Twenty
cp infra/twenty/.env.example infra/twenty/.env      # preencher
docker compose -f infra/twenty/docker-compose.yml --env-file infra/twenty/.env up -d
#    Abra o Twenty, crie a conta e gere uma chave em Settings > APIs.
export TWENTY_URL=https://crm.seudominio.com.br TWENTY_TOKEN=...
python3 twenty/configurar.py                        # cria objetos, campos e a esteira

# 2. DocuSeal + página do cliente
cp infra/lastro/.env.example infra/lastro/.env      # preencher
docker compose -f infra/lastro/docker-compose.yml --env-file infra/lastro/.env up -d

# 3. Dados da Lastro (razão social, CNPJ, representante...) usados nos documentos
cp documentos/lastro.exemplo.json documentos/lastro.json   # preencher
python3 documentos/criar_modelos.py
```

### Assinatura (uma vez)

```bash
python3 assinatura/contrato_pdf.py saida/modelo-contrato.pdf
# Envie saida/modelo-contrato.pdf no DocuSeal (Upload) e anote o id do modelo.
DOCUSEAL_URL=... DOCUSEAL_TOKEN=... python3 assinatura/docuseal.py configurar --modelo <id>
```

No DocuSeal, em Settings > Webhooks, aponte para `https://<portal>/webhooks/docuseal` com o cabeçalho
`X-Lastro-Segredo` igual ao `DOCUSEAL_WEBHOOK_SEGREDO`. Quando as duas partes assinam, o caso vai sozinho para
"Dossiê".

## Uso do dia a dia

```bash
# carregar casos calculados
python3 robos/sincronizar_twenty.py dados/casos.json

# documentos de um caso (saem em saida/<empresa>/)
python3 documentos/gerar.py proposta     --caso "Nome" --percentual 20
python3 documentos/gerar.py contrato     --caso "Nome" --percentual 20    # prévia do PDF de assinatura
python3 documentos/gerar.py requerimento --caso "Nome"
python3 documentos/gerar.py cobranca     --protocolo <id>
python3 documentos/gerar.py recurso      --protocolo <id> --razoes razoes.txt

# mandar para assinatura (o caso vai para "Fechamento" e o link aparece na página do cliente)
python3 assinatura/docuseal.py enviar --caso "Nome" --percentual 20
```

A página de cada cliente fica em `https://<portal>/c/<chave>`; a chave está no campo
"Chave da página do cliente" do caso no Twenty.

Campos que faltam no cadastro saem como `[PREENCHER: ...]` e são listados no fim. O envio para assinatura
recusa se faltar algo.

## Rotinas automáticas

`.github/workflows/rotinas.yml` roda `prazos.py` e `vigia_pagamentos.py` todo dia útil às 7h. Precisa dos
segredos `TWENTY_URL` e `TWENTY_TOKEN` no GitHub e do Twenty acessível pela internet. Também dá para rodar pelo
cron do próprio servidor.

## Avisos

- Contrato, procuração e peças aos órgãos são **minutas**: revisar com advogado antes do primeiro uso.
- O cálculo segue o modelo da AGU (EM = I × N × VP, I = 6% a.a. / 365) quando o contrato não fixa outro índice.
- Empresas pagas pela Presidência da República são excluídas na varredura.
