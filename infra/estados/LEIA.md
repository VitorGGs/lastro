# Estados na consulta gratuita

A consulta do site soma o federal (`praxe_base`) com cada estado (`praxe_base_uf`, uma linha por UF e CNPJ).

Recarregar um estado (ou todos) depois que a base dele mudar em `praxe/estados/<UF>/base-<uf>.json`:

    PRAXE_TOKEN=<carga_token> python3 -I infra/estados/carga_estados.py /mnt/project-files/praxe/estados [UF ...]

- `--seco` mostra o que subiria sem gravar.
- Estado novo entra só por ter o `base-<uf>.json` na pasta; o nome do governo já está na função (`UFS`).
- Cada carga troca o estado inteiro (o que saiu da base sai da consulta) e libera leads da fila que passaram a ter valor.
- Liga/desliga os estados no resultado público: `praxe_config.consulta_estados` = `sim`. O painel interno mostra sempre.
- Vai para o banco só: valor, total pago, nº de órgãos e contratos/empenhos e até 10 deles (unidade e número). Nada de datas, atraso ou régua.
