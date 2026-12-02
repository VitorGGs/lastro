# Garimpeiro

Rodar de novo (máquina com acesso aos portais):
1. `python3 robos/garimpeiro/scan.py out 2025-01-02 2026-11-25`  → baixa o arquivo diário de despesas do Portal da Transparência e guarda só OBs com "INSTR. DE COBRANCA" (texto gerado pelo Contratos.gov.br), mais a lista de CNPJs pagos pela Presidência (órgão 20000).
2. `python3 robos/garimpeiro/agg.py out agg.json` → só elemento 37 (locação de mão de obra), tira conta vinculada/repactuação/reajuste/glosa/multa/DEA/judicial, fundações/institutos/bancos, os CNPJs de `dados/cnpjs_conhecidos.json` e qualquer raiz de CNPJ paga pela Presidência. Ordena por valor pago.
3. `python3 robos/garimpeiro/match.py agg.json 80 match80.json` → para as 80 maiores: contratos da UG pagadora no Contratos.gov.br (mesma raiz de CNPJ), faturas, liga OB↔nota pelo número da NF + nº do contrato, atraso = data da OB − `vencimento` da fatura, encargo 6% a.a. simples pro rata.

Saídas: `dados/candidatos.json` (ranking) e `dados/varredura.json` (detalhe com cada pagamento atrasado).
`enc_doc_ate180d` = encargo sem pagamentos com atraso >180 dias (esses costumam ser nota reapresentada ou vencimento lançado errado; conferir antes de usar).
Os números são da mesma régua do `enc_doc` de dados/casos.json.
