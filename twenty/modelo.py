"""Modelo de dados da Lastro dentro do Twenty.

Cada objeto aqui vira um objeto do Twenty, com campos e relações.
O script configurar.py lê este arquivo e cria o que faltar (pode rodar de novo
sem duplicar nada).
"""


def opcoes(*pares):
    cores = ["gray", "blue", "sky", "turquoise", "green", "yellow", "orange", "red", "purple", "pink", "gray"]
    return [
        {"value": v, "label": l, "color": cores[i % len(cores)], "position": i}
        for i, (v, l) in enumerate(pares)
    ]


ETAPAS = opcoes(
    ("GARIMPO", "1 Garimpo"),
    ("CALCULO", "2 Cálculo"),
    ("FICHA", "3 Ficha"),
    ("ABORDAGEM", "4 Abordagem"),
    ("FECHAMENTO", "5 Fechamento"),
    ("DOSSIE", "6 Dossiê"),
    ("REQUERIMENTO", "7 Requerimento"),
    ("ACOMPANHAMENTO", "8 Acompanhamento"),
    ("RECEBIMENTO", "9 Recebimento"),
    ("PAGO", "Pago"),
    ("PERDIDO", "Perdido"),
)

# Campos acrescentados a objetos que já vêm no Twenty
CAMPOS_EXTRA = {
    "company": [
        {"name": "cnpj", "label": "CNPJ", "type": "TEXT", "icon": "IconId"},
        {"name": "creditoEstimado", "label": "Crédito estimado", "type": "CURRENCY", "icon": "IconCoins"},
        {"name": "origemLead", "label": "Origem", "type": "SELECT", "icon": "IconSourceCode",
         "options": opcoes(("DADOS_PUBLICOS", "Dados públicos"), ("INDICACAO", "Indicação"),
                           ("CONTATO_MIGUEL", "Contato do Miguel"), ("ESPONTANEO", "Espontâneo"),
                           ("EVENTO", "Evento"), ("OUTRO", "Outro"))},
        {"name": "razaoSocial", "label": "Razão social", "type": "TEXT", "icon": "IconLicense"},
        {"name": "enderecoSede", "label": "Endereço da sede", "type": "TEXT", "icon": "IconMapPin"},
        {"name": "representante", "label": "Representante legal", "type": "TEXT", "icon": "IconUser"},
        {"name": "cargoRepresentante", "label": "Cargo do representante", "type": "TEXT", "icon": "IconBriefcase"},
        {"name": "cpfRepresentante", "label": "CPF do representante", "type": "TEXT", "icon": "IconId"},
        {"name": "emailRepresentante", "label": "E-mail do representante", "type": "EMAILS", "icon": "IconMail"},
        {"name": "dadosBancarios", "label": "Conta para receber", "type": "TEXT", "icon": "IconBuildingBank",
         "description": "Banco, agência e conta da empresa (o órgão paga direto nela)."},
        {"name": "excluidaPresidencia", "label": "Recebe da Presidência", "type": "BOOLEAN",
         "icon": "IconBan", "description": "Não abordar (vínculo do sócio cotista)."},
    ],
}

# Objetos novos. O primeiro campo de cada um é o "nome" que aparece nas listas.
OBJETOS = [
    {
        "nameSingular": "orgao", "namePlural": "orgaos",
        "labelSingular": "Órgão", "labelPlural": "Órgãos", "icon": "IconBuildingBank",
        "description": "Unidade pagadora federal (UG) que atrasou o pagamento.",
        "campos": [
            {"name": "ug", "label": "UG", "type": "TEXT", "icon": "IconHash"},
            {"name": "orgaoSuperior", "label": "Órgão superior", "type": "TEXT", "icon": "IconBuildingCommunity"},
            {"name": "uf", "label": "UF", "type": "TEXT", "icon": "IconMap"},
            {"name": "canalProtocolo", "label": "Onde protocolar", "type": "SELECT", "icon": "IconSend",
             "options": opcoes(("SEI_EXTERNO", "SEI usuário externo"), ("PROTOCOLO_GOV", "Protocolo.gov.br"),
                               ("EMAIL", "E-mail"), ("FISICO", "Físico"))},
            {"name": "emailProtocolo", "label": "E-mail do protocolo", "type": "EMAILS", "icon": "IconMail"},
        ],
    },
    {
        "nameSingular": "caso", "namePlural": "casos",
        "labelSingular": "Caso", "labelPlural": "Casos", "icon": "IconBriefcase",
        "description": "Um crédito de uma empresa, do garimpo ao pagamento.",
        "campos": [
            {"name": "etapa", "label": "Etapa", "type": "SELECT", "icon": "IconProgress",
             "options": ETAPAS, "defaultValue": "'GARIMPO'"},
            {"name": "valorProvado", "label": "Valor provado", "type": "CURRENCY", "icon": "IconCoins",
             "description": "Encargo calculado pelo vencimento registrado pelo órgão."},
            {"name": "valorTeto", "label": "Valor teto", "type": "CURRENCY", "icon": "IconCoinsOff",
             "description": "Depende de a empresa provar a data de entrega das notas."},
            {"name": "notasAtrasadas", "label": "Notas atrasadas", "type": "NUMBER", "icon": "IconFileInvoice"},
            {"name": "atrasoMediano", "label": "Atraso mediano (dias)", "type": "NUMBER", "icon": "IconClock"},
            {"name": "periodo", "label": "Período analisado", "type": "TEXT", "icon": "IconCalendar"},
            {"name": "percentualExito", "label": "% de êxito", "type": "NUMBER", "icon": "IconPercentage"},
            {"name": "contratoAssinadoEm", "label": "Contrato assinado em", "type": "DATE", "icon": "IconSignature"},
            {"name": "linkAssinatura", "label": "Link de assinatura", "type": "LINKS", "icon": "IconLink"},
            {"name": "chavePortal", "label": "Chave da página do cliente", "type": "TEXT", "icon": "IconKey",
             "description": "Gerada pelo sistema; não compartilhe fora do cliente."},
            {"name": "documentosRecebidos", "label": "Documentos recebidos", "type": "RAW_JSON", "icon": "IconFiles"},
        ],
        "relacoes": [
            {"name": "empresa", "label": "Empresa", "alvo": "company", "rotuloInverso": "Casos Lastro", "icone": "IconBuildingSkyscraper"},
        ],
    },
    {
        "nameSingular": "notaAtrasada", "namePlural": "notasAtrasadas",
        "labelSingular": "Nota atrasada", "labelPlural": "Notas atrasadas", "icon": "IconFileInvoice",
        "description": "Uma nota fiscal paga depois do vencimento, com o encargo calculado.",
        "campos": [
            {"name": "contrato", "label": "Contrato", "type": "TEXT", "icon": "IconFileText"},
            {"name": "mesServico", "label": "Mês do serviço", "type": "TEXT", "icon": "IconCalendar"},
            {"name": "vencimento", "label": "Vencimento", "type": "DATE", "icon": "IconCalendarDue"},
            {"name": "dataPagamento", "label": "Data da OB", "type": "DATE", "icon": "IconCalendarCheck"},
            {"name": "ordemBancaria", "label": "Ordem bancária", "type": "TEXT", "icon": "IconReceipt"},
            {"name": "diasAtraso", "label": "Dias de atraso", "type": "NUMBER", "icon": "IconClock"},
            {"name": "valorNota", "label": "Valor pago", "type": "CURRENCY", "icon": "IconCash"},
            {"name": "encargo", "label": "Encargo", "type": "CURRENCY", "icon": "IconCoins"},
            {"name": "situacao", "label": "Situação", "type": "SELECT", "icon": "IconCheckbox",
             "options": opcoes(("PROVADO", "Provado"), ("TETO", "Depende de prova"),
                               ("ALERTA", "Alerta: conferir"), ("DESCARTADA", "Descartada"))},
        ],
        "relacoes": [
            {"name": "caso", "label": "Caso", "alvo": "caso", "rotuloInverso": "Notas do caso", "icone": "IconFileInvoice"},
            {"name": "orgao", "label": "Órgão", "alvo": "orgao", "rotuloInverso": "Notas atrasadas", "icone": "IconFileInvoice"},
        ],
    },
    {
        "nameSingular": "protocolo", "namePlural": "protocolos",
        "labelSingular": "Protocolo", "labelPlural": "Protocolos", "icon": "IconStamp",
        "description": "Tudo que foi enviado a um órgão, com prazo de resposta.",
        "campos": [
            {"name": "tipo", "label": "Tipo", "type": "SELECT", "icon": "IconCategory",
             "options": opcoes(("REQUERIMENTO", "Requerimento"), ("COBRANCA", "Cobrança de resposta"),
                               ("RECURSO", "Recurso"), ("DOCUMENTOS", "Juntada de documentos"))},
            {"name": "numeroProcesso", "label": "Nº do processo", "type": "TEXT", "icon": "IconHash"},
            {"name": "dataProtocolo", "label": "Data do protocolo", "type": "DATE", "icon": "IconCalendar"},
            {"name": "canal", "label": "Canal", "type": "SELECT", "icon": "IconSend",
             "options": opcoes(("SEI_EXTERNO", "SEI usuário externo"), ("PROTOCOLO_GOV", "Protocolo.gov.br"),
                               ("EMAIL", "E-mail"), ("FISICO", "Físico"))},
            {"name": "valorPedido", "label": "Valor pedido", "type": "CURRENCY", "icon": "IconCoins"},
            {"name": "prazoDecisao", "label": "Prazo para decidir", "type": "DATE", "icon": "IconCalendarDue",
             "description": "Calculado: 30 dias (Lei 9.784/99, art. 49)."},
            {"name": "prazoProrrogado", "label": "Prazo prorrogado", "type": "DATE", "icon": "IconCalendarPlus",
             "description": "Calculado: +30 dias, se o órgão prorrogar."},
            {"name": "prazoRecurso", "label": "Prazo para recorrer", "type": "DATE", "icon": "IconGavel",
             "description": "10 dias da ciência da decisão (art. 59)."},
            {"name": "situacao", "label": "Situação", "type": "SELECT", "icon": "IconProgress",
             "options": opcoes(("AGUARDANDO", "Aguardando decisão"), ("PRORROGADO", "Prorrogado"),
                               ("DEFERIDO", "Deferido"), ("DEFERIDO_PARCIAL", "Deferido em parte"),
                               ("INDEFERIDO", "Indeferido"), ("ARQUIVADO", "Arquivado"))},
            {"name": "dataDecisao", "label": "Data da decisão", "type": "DATE", "icon": "IconCalendarCheck"},
            {"name": "valorReconhecido", "label": "Valor reconhecido", "type": "CURRENCY", "icon": "IconCoins"},
        ],
        "relacoes": [
            {"name": "caso", "label": "Caso", "alvo": "caso", "rotuloInverso": "Protocolos", "icone": "IconStamp"},
            {"name": "orgao", "label": "Órgão", "alvo": "orgao", "rotuloInverso": "Protocolos", "icone": "IconStamp"},
        ],
    },
    {
        "nameSingular": "honorario", "namePlural": "honorarios",
        "labelSingular": "Honorário", "labelPlural": "Honorários", "icon": "IconReceiptTax",
        "description": "Honorário de êxito devido à Lastro quando o órgão paga.",
        "campos": [
            {"name": "obPagamento", "label": "OB que pagou o cliente", "type": "TEXT", "icon": "IconReceipt"},
            {"name": "dataPagamentoCliente", "label": "Data em que o cliente recebeu", "type": "DATE", "icon": "IconCalendarCheck"},
            {"name": "valorRecebidoCliente", "label": "Valor recebido pelo cliente", "type": "CURRENCY", "icon": "IconCash"},
            {"name": "percentual", "label": "%", "type": "NUMBER", "icon": "IconPercentage"},
            {"name": "valorHonorario", "label": "Honorário", "type": "CURRENCY", "icon": "IconCoins"},
            {"name": "vencimento", "label": "Vencimento", "type": "DATE", "icon": "IconCalendarDue"},
            {"name": "situacao", "label": "Situação", "type": "SELECT", "icon": "IconProgress",
             "options": opcoes(("A_EMITIR", "A emitir"), ("EMITIDO", "Nota emitida"),
                               ("PAGO", "Pago"), ("EM_ATRASO", "Em atraso"))},
        ],
        "relacoes": [
            {"name": "caso", "label": "Caso", "alvo": "caso", "rotuloInverso": "Honorários", "icone": "IconReceiptTax"},
        ],
    },
]
