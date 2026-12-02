#!/usr/bin/env python3
"""Fichas (PDF cliente, 2 páginas) e planilha interna por empresa, a partir de casos.json.
Uso: python3 gera_fichas.py <casos.json> <pasta_saida> key1 key2 ...   (numeração continua do 6)
"""
import json, sys, os, re, datetime as dt, collections
from reportlab.pdfgen import canvas
from reportlab.lib.pagesizes import A4
from reportlab.lib.colors import HexColor
from reportlab.pdfbase.pdfmetrics import stringWidth
import openpyxl
from openpyxl.styles import Font, PatternFill, Alignment, Border, Side

NAVY = HexColor('#0d2138'); BRASS = HexColor('#a9864b'); PAPER = HexColor('#f5f2eb')
INK = HexColor('#1b2430'); GREY = HexColor('#6b7280'); RULE = HexColor('#d9d3c4')
HOJE = '01/12/2026'; CUT12 = dt.date(2025, 11, 26); HOJE_D = dt.date(2026, 12, 1)
W, H = A4; M = 46
D = lambda s: dt.date.fromisoformat(s[:10]) if s else None
K = 0.06 / 365

def brl(v):
    s = f'{v:,.2f}'.replace(',', 'X').replace('.', ',').replace('X', '.')
    return 'R$ ' + s
def dbr(s):
    d = D(s) if isinstance(s, str) else s
    return d.strftime('%d/%m/%Y') if d else ''
MES = 'jan fev mar abr mai jun jul ago set out nov dez'.split()
PEQ = {'de', 'da', 'do', 'das', 'dos', 'e'}
def titulo(nome):
    n = re.sub(r'\s*-\s*', ' ', nome).strip()
    out = []
    for i, w in enumerate(n.split()):
        lw = w.lower()
        out.append(lw if (i and lw in PEQ) else (w if len(w) <= 3 and w.isupper() and lw not in ('ltda',) and i == 0 else lw.capitalize()))
    return ' '.join(out)
def curto(nome):
    t = titulo(nome)
    return re.sub(r'\s+(Ltda|Eireli|S/?a|Me|Epp)\.?$', '', t, flags=re.I)

def base_nota(n):
    """valor pago (bruto proporcional) que gera o encargo da nota no dia do maior atraso"""
    return round(n['enc'] / (K * n['atraso']), 2) if n['atraso'] else 0.0

# ---------------------------------------------------------------- PDF
def wrap(text, font, size, width):
    lines, cur = [], ''
    for w in text.split():
        t = (cur + ' ' + w).strip()
        if stringWidth(t, font, size) <= width: cur = t
        else: lines.append(cur); cur = w
    if cur: lines.append(cur)
    return lines

def rodape(c, pag):
    c.setStrokeColor(RULE); c.setLineWidth(.6); c.line(M, 62, W - M, 62)
    c.setFillColor(GREY); c.setFont('Helvetica', 6.3)
    y = 52
    for l in wrap('Valores calculados a partir de registros oficiais de execução financeira da União, sujeitos à conferência documental. '
                  'A Lastro é empresa privada, sem vínculo com os órgãos pagadores.', 'Helvetica', 6.3, W - 2 * M - 40):
        c.drawString(M, y, l); y -= 8
    c.drawString(M, 30, 'Para não receber novas mensagens, responda REMOVER.')
    c.drawRightString(W - M, 30, f'{pag}/2')

def rotulo(c, x, y, txt, cor=BRASS, size=5.6):
    c.setFillColor(cor); c.setFont('Helvetica-Bold', size)
    c.drawString(x, y, ' '.join(txt.upper()) if False else txt.upper())
    # espaçamento de letra
def rot(c, x, y, txt, cor=BRASS, size=5.6, esp=1.1):
    t = c.beginText(x, y); t.setFont('Helvetica-Bold', size); t.setFillColor(cor); t.setCharSpace(esp); t.textOut(txt.upper()); t.setCharSpace(0); c.drawText(t)

def ficha_pdf(caso, path):
    nome = titulo(caso['nome']); ok = [n for n in caso['notas'] if n['status'] == 'ok' and n['atraso'] > 0]
    c = canvas.Canvas(path, pagesize=A4)
    c.setTitle(f'Ficha de crédito - {nome}'); c.setAuthor('Lastro')
    # cabeçalho
    c.setFillColor(NAVY); c.rect(0, H - 88, W, 88, fill=1, stroke=0)
    c.setStrokeColor(HexColor('#ffffff')); c.setLineWidth(1.6)
    c.line(M - 2, H - 22, M - 2, H - 63); c.line(M - 2, H - 63, M + 22, H - 63)
    c.setFillColor(BRASS); c.rect(M + 6, H - 56, 11, 11, fill=1, stroke=0)
    c.setFillColor(HexColor('#ffffff')); c.setFont('Times-Bold', 17); c.drawString(M + 30, H - 46, 'Lastro')
    rot(c, M + 30, H - 61, 'Recuperação de créditos públicos', HexColor('#c9d1dc'), 5.2, 1.3)
    c.setFont('Helvetica', 6.8); c.drawRightString(W - M, H - 46, f'Ficha de crédito · {HOJE}')
    # empresa
    y = H - 132
    rot(c, M, y, 'Empresa'); y -= 22
    c.setFillColor(NAVY); fs = 19
    while stringWidth(nome, 'Times-Bold', fs) > W - 2 * M and fs > 13: fs -= .5
    c.setFont('Times-Bold', fs); c.drawString(M, y, nome); y -= 15
    c.setFillColor(GREY); c.setFont('Helvetica', 7.2); c.drawString(M, y, 'CNPJ ' + ' e '.join(caso['cnpjs']))
    # bloco de valor
    top = y - 22; bh = 98
    c.setFillColor(PAPER); c.rect(M, top - bh, W - 2 * M, bh, fill=1, stroke=0)
    rot(c, M + 18, top - 20, 'Crédito da empresa contra a União')
    c.setFillColor(NAVY); c.setFont('Times-Bold', 31); c.drawString(M + 18, top - 58, brl(caso['cn_enc']))
    c.setFillColor(INK); c.setFont('Helvetica', 6.8)
    c.drawString(M + 18, top - 76, 'encargos de pagamentos feitos depois do vencimento, jan/2025 a nov/2026')
    xr = M + 340
    c.setStrokeColor(RULE); c.setLineWidth(2.2); c.line(xr - 14, top - 14, xr - 14, top - bh + 14)
    rot(c, xr, top - 20, 'Últimos 12 meses')
    c.setFillColor(NAVY); c.setFont('Times-Bold', 15); c.drawString(xr, top - 40, brl(caso['cn_enc12']))
    if caso['cn_enc12'] * 5 >= caso['cn_enc']:  # projeção só quando o ritmo recente sustenta o valor
        rot(c, xr, top - 58, 'Em 5 anos, no mesmo ritmo')
        c.setFillColor(BRASS); c.setFont('Times-Bold', 13); c.drawString(xr, top - 77, brl(round(caso['cn_enc12'] * 5, 2)))
    # números
    y = top - bh - 32
    med = caso['cn_med']; med = int(med) if float(med).is_integer() else str(med).replace('.', ',')
    nums = [(f"{caso['n_pag']}", 'ordens bancárias analisadas'), (f"{len(caso['orgaos'])}", 'unidades pagadoras'),
            (f"{caso['cn_late']}", 'notas pagas após o vencimento'), (f'{med} dias', 'atraso mediano')]
    cw = (W - 2 * M) / 4
    for i, (v, l) in enumerate(nums):
        x = M + i * cw + (10 if i else 0)
        if i: c.setStrokeColor(RULE); c.setLineWidth(1.6); c.line(M + i * cw, y - 18, M + i * cw, y + 14)
        c.setFillColor(NAVY); c.setFont('Times-Bold', 15); c.drawString(x, y, v)
        c.setFillColor(GREY); c.setFont('Helvetica', 5.8); c.drawString(x, y - 13, l)
    # contratos
    y -= 50; rot(c, M, y, 'Contratos da empresa'); y -= 16
    cnt = collections.Counter((n['ctr'], n['ug']) for n in ok)
    enc_ctr = collections.defaultdict(float)
    for n in ok: enc_ctr[(n['ctr'], n['ug'])] += n['enc']
    ctrs = [k for k in caso['contratos'] if (k['numero'], k['ug']) in cnt]
    ctrs.sort(key=lambda k: -enc_ctr[(k['numero'], k['ug'])])
    mostra = ctrs[:6]
    cols = [M + 4, M + 62, M + 250, W - M - 50, W - M - 38]
    c.setFillColor(GREY); c.setFont('Helvetica-Bold', 5.8)
    for x, t in zip(cols[:3], ['Contrato', 'Unidade', 'Vigência']): c.drawString(x, y, t)
    c.drawRightString(cols[3], y, 'Valor global'); c.drawString(cols[4], y, 'Situação')
    y -= 6; c.setStrokeColor(RULE); c.setLineWidth(.6); c.line(M, y, W - M, y)
    for k in mostra:
        y -= 13; c.setFillColor(INK); c.setFont('Helvetica', 6.6)
        un = k['orgao'] or ''
        while stringWidth(un, 'Helvetica', 6.6) > 178: un = un[:-2]
        if un != (k['orgao'] or ''): un = un.rstrip(' .,') + '…'
        c.drawString(cols[0], y, k['numero']); c.drawString(cols[1], y, un)
        c.drawString(cols[2], y, f"{dbr(k['inicio'])} a {dbr(k['fim'])}")
        c.drawRightString(cols[3], y, 'R$ ' + (k['valor_global'] or '-'))
        c.drawString(cols[4], y, 'Ativo' if k['fim'] and D(k['fim']) >= HOJE_D else 'Encerrado')
        y -= 5; c.line(M, y, W - M, y)
    if len(ctrs) > len(mostra):
        y -= 11; c.setFillColor(GREY); c.setFont('Helvetica-Oblique', 6)
        c.drawString(M + 4, y, f'e mais {len(ctrs) - len(mostra)} contrato(s) com pagamento após o vencimento.')
    # linha do tempo
    y -= 30; rot(c, M, y, 'Linha do tempo · encargo por mês de pagamento')
    meses = [(2025 + (i // 12), i % 12 + 1) for i in range(23)]
    porm = collections.defaultdict(float)
    for n in ok:
        d = D(n['obdate']); porm[(d.year, d.month)] += n['enc']
    mx = max(porm.values()) if porm else 1
    km = max(porm, key=porm.get)
    c.setFillColor(GREY); c.setFont('Helvetica-Bold', 5.6)
    c.drawRightString(W - M, y - 10, f'maior mês: {brl(porm[km])} ({MES[km[1]-1]}/{str(km[0])[2:]})')
    base = max(y - 136, 110); alt = min(108, base - 0)
    alt = (y - 22) - base
    bw = (W - 2 * M) / 23
    for i, m in enumerate(meses):
        v = porm.get(m, 0); h = alt * v / mx if mx else 0
        c.setFillColor(BRASS); c.rect(M + i * bw + 1, base, bw - 3, max(h, .8 if v else 0), fill=1, stroke=0)
        if m[1] in (1, 7):
            c.setFillColor(GREY); c.setFont('Helvetica', 5.6); c.drawString(M + i * bw + 1, base - 10, f'{MES[m[1]-1]}/{str(m[0])[2:]}')
    c.setStrokeColor(RULE); c.setLineWidth(.6); c.line(M, base, W - M, base)
    rodape(c, 1); c.showPage()

    # ---------- página 2
    c.setFillColor(NAVY); c.rect(0, H - 30, W, 30, fill=1, stroke=0)
    c.setFillColor(HexColor('#ffffff')); c.setFont('Helvetica', 6.4)
    c.drawString(M, H - 18, f'Lastro · Ficha de crédito · {nome}')
    y = H - 64; c.setFillColor(NAVY); c.setFont('Times-Bold', 15); c.drawString(M, y, 'Como chegamos ao valor')
    # nota exemplo: maior encargo entre notas de uma só OB
    cand = [n for n in ok if ',' not in n['ob'] and n['atraso'] <= 120] or ok
    ex = max(cand, key=lambda n: n['enc'])
    nf = re.sub(r'\D', '', ex['nf']) or ex['nf']
    caixas = [('1 · Fonte', ['Registros oficiais de execução financeira da União: o contrato, cada nota fiscal, a data de vencimento lançada pelo próprio órgão e a ordem bancária que pagou a nota.']),
              ('2 · Cálculo de uma nota', [f"Contrato {ex['ctr']}, nota nº ••••{nf[-2:]}.", f"Vencimento: {dbr(ex['venc_usado'])}", f"Pagamento: {dbr(ex['obdate'])}",
                                          f"Atraso: {ex['atraso']} dias", f"Valor: {brl(base_nota(ex))}", f"Encargo = 6% a.a. / 365 × {ex['atraso']} dias × valor", f"= {brl(ex['enc'])}"]),
              ('3 · Linha do tempo', [f"A primeira nota paga com atraso no período é de {dbr(min(n['obdate'] for n in ok))} e a última de {dbr(max(n['obdate'] for n in ok))}. Cada pagamento pode ser cobrado por 5 anos, contados da data em que foi feito."])]
    bw3 = (W - 2 * M - 20) / 3; top = y - 16; bh = 118
    for i, (t, paras) in enumerate(caixas):
        x = M + i * (bw3 + 10)
        c.setFillColor(PAPER); c.rect(x, top - bh, bw3, bh, fill=1, stroke=0)
        c.setFillColor(NAVY); c.setFont('Helvetica-Bold', 6.8); c.drawString(x + 10, top - 16, t)
        yy = top - 34; c.setFillColor(INK); c.setFont('Helvetica', 6.5)
        for p in paras:
            for l in wrap(p, 'Helvetica', 6.5, bw3 - 20): c.drawString(x + 10, yy, l); yy -= 9.2
    # faixas
    y = top - bh - 30; rot(c, M, y, 'Notas pagas depois do vencimento, por faixa de atraso'); y -= 16
    fx = [('1 a 15 dias', 1, 15), ('16 a 30 dias', 16, 30), ('31 a 60 dias', 31, 60), ('mais de 60 dias', 61, 10**6)]
    c.setFillColor(GREY); c.setFont('Helvetica-Bold', 5.8)
    c.drawString(M + 4, y, 'Atraso'); c.drawRightString(M + 230, y, 'Notas'); c.drawRightString(M + 380, y, 'Valor das notas'); c.drawRightString(W - M - 4, y, 'Encargo')
    y -= 6; c.setStrokeColor(RULE); c.setLineWidth(.6); c.line(M, y, W - M, y)
    tot = [0, 0, 0]
    for lab, a, b in fx:
        s = [n for n in ok if a <= n['atraso'] <= b]
        q, v, e = len(s), sum(n['valor'] for n in s), sum(n['enc'] for n in s)
        tot = [tot[0] + q, tot[1] + v, tot[2] + e]
        y -= 14; c.setFillColor(INK); c.setFont('Helvetica', 6.7)
        c.drawString(M + 4, y, lab); c.drawRightString(M + 230, y, str(q)); c.drawRightString(M + 380, y, brl(v)); c.drawRightString(W - M - 4, y, brl(e))
        y -= 6; c.line(M, y, W - M, y)
    y -= 14; c.setFont('Helvetica-Bold', 6.7)
    c.drawString(M + 4, y, 'Total'); c.drawRightString(M + 230, y, str(tot[0])); c.drawRightString(M + 380, y, brl(tot[1])); c.drawRightString(W - M - 4, y, brl(round(tot[2], 2)))
    y -= 6; c.setStrokeColor(NAVY); c.setLineWidth(.9); c.line(M, y, W - M, y)
    assert abs(tot[2] - caso['cn_enc']) < 0.05, (caso['key'], tot[2], caso['cn_enc'])
    # como funciona
    y -= 34; c.setFillColor(NAVY); c.setFont('Times-Bold', 15); c.drawString(M, y, 'Como funciona'); y -= 22
    for t, d in [('Dossiê completo', 'Entregamos o cálculo nota a nota e o requerimento pronto para protocolo. A empresa não precisa levantar documentos.'),
                 ('Pedido ao órgão', 'Pedido administrativo previsto no contrato, dirigido ao gestor. Não é processo nem denúncia.'),
                 ('Acompanhamento', 'Acompanhamos o pedido até o pagamento. O protocolo suspende o prazo enquanto está em análise.'),
                 ('Honorário só no êxito', 'Nada é cobrado antes. 20% do valor que efetivamente entrar na conta da empresa.')]:
        c.setFillColor(BRASS); c.rect(M, y - 1, 6, 6, fill=1, stroke=0)
        c.setFillColor(NAVY); c.setFont('Helvetica-Bold', 6.8); c.drawString(M + 14, y, t)
        c.setFillColor(INK); c.setFont('Helvetica', 6.5); c.drawString(M + 14, y - 11, d); y -= 30
    y -= 10; c.setFillColor(NAVY); c.rect(M, y - 46, W - 2 * M, 50, fill=1, stroke=0)
    c.setFillColor(HexColor('#ffffff')); c.setFont('Times-Bold', 13); c.drawString(M + 16, y - 16, 'Responda RECUPERAR.')
    c.setFont('Helvetica', 6.6); c.drawString(M + 16, y - 32, 'Uma palavra, por e-mail ou WhatsApp, e enviamos o dossiê para assinatura.')
    rodape(c, 2); c.save()

# ---------------------------------------------------------------- XLSX
HF = Font(name='Arial', bold=True, color='FFFFFF', size=9); HFILL = PatternFill('solid', fgColor='0D2138')
BF = Font(name='Arial', size=9); BOLD = Font(name='Arial', size=9, bold=True)
MONEY = '"R$" #,##0.00'; DATE = 'dd/mm/yyyy'
THIN = Border(bottom=Side(style='thin', color='D9D3C4'))

def cabec(ws, cols, widths):
    ws.append(cols)
    for i, cell in enumerate(ws[1]):
        cell.font = HF; cell.fill = HFILL; cell.alignment = Alignment(vertical='center', wrap_text=True)
        ws.column_dimensions[cell.column_letter].width = widths[i]
    ws.row_dimensions[1].height = 28; ws.freeze_panes = 'A2'

def planilha(caso, path):
    wb = openpyxl.Workbook(); rs = wb.active; rs.title = 'Resumo'
    notas = caso['notas']; ok = sorted([n for n in notas if n['status'] == 'ok' and n['atraso'] > 0], key=lambda n: (n['obdate'], n['ctr'], n['nf']))
    fora = [n for n in notas if n['status'] != 'ok']
    # Notas atrasadas
    ws = wb.create_sheet('Notas atrasadas')
    cabec(ws, ['Contrato', 'Nota fiscal', 'Mês do serviço', 'Unidade', 'UG', 'Protocolo', 'Ateste', 'Liquidação', 'Vencimento (órgão)',
               'Vencimento usado', 'Ordem bancária', 'Data do pagamento', 'Valor da nota', 'Valor pago (base do encargo)', 'Dias de atraso',
               'Encargo 6% a.a.', 'Encargo conservador', 'Observação'],
          [12, 16, 10, 34, 8, 11, 11, 11, 12, 12, 16, 12, 15, 15, 8, 13, 13, 60])
    for i, n in enumerate(ok, start=2):
        ws.append([n['ctr'], n['nf'], n['mesref'], n['unidade'], n['ug'], D(n['prot']), D(n['ateste']), D(n['liq']), D(n['venc']),
                   D(n['venc_usado']), n['ob'], D(n['obdate']), n['valor'], base_nota(n), f'=L{i}-J{i}', f'=ROUND(N{i}*0.06/365*O{i},2)',
                   n['enc_cons'], '; '.join(n['obs'] + (['várias OBs: base equivalente ao maior atraso'] if ',' in n['ob'] else []))])
        # confere a fórmula dos dias
        assert (D(n['obdate']) - D(n['venc_usado'])).days == n['atraso'], (caso['key'], n['nf'])
    last = len(ok) + 1; t = last + 1
    ws.append([None] * 11 + ['Total', f'=SUM(M2:M{last})', f'=SUM(N2:N{last})', None, f'=SUM(P2:P{last})', f'=SUM(Q2:Q{last})'])
    for row in ws.iter_rows(min_row=2, max_row=t):
        for cell in row:
            cell.font = BOLD if cell.row == t else BF
            if cell.column in (6, 7, 8, 9, 10, 12): cell.number_format = DATE
            if cell.column in (13, 14, 16, 17): cell.number_format = MONEY
    ws.auto_filter.ref = f'A1:R{last}'
    # Fora da conta
    wf = wb.create_sheet('Fora da conta')
    cabec(wf, ['Situação', 'Contrato', 'Nota fiscal', 'Mês do serviço', 'Unidade', 'Vencimento usado', 'Ordem bancária', 'Data do pagamento',
               'Valor da nota', 'Dias de atraso', 'Encargo (não somado)', 'Motivo'], [11, 12, 18, 10, 34, 12, 30, 12, 15, 8, 13, 80])
    for n in fora:
        wf.append([n['status'], n['ctr'], n['nf'], n['mesref'], n['unidade'], D(n['venc_usado']), n['ob'], D(n['obdate']), n['valor'], n['atraso'], n['enc'], '; '.join(n['obs'])])
    if not fora: wf.append(['Nenhuma nota ficou fora da conta neste caso.'])
    for row in wf.iter_rows(min_row=2):
        for cell in row:
            cell.font = BF
            if cell.column in (6, 8): cell.number_format = DATE
            if cell.column in (9, 11): cell.number_format = MONEY
    # Ordens bancárias
    wo = wb.create_sheet('Ordens bancárias')
    cabec(wo, ['Ordem bancária', 'Data', 'Órgão', 'Unidade', 'UG', 'Contrato', 'Mês do serviço', 'Valor pago', 'Base da data de partida',
               'Vencimento documentado', 'Dias (documentado)', 'Encargo (varredura)', 'Texto da ordem bancária'],
          [15, 11, 26, 30, 8, 11, 9, 14, 22, 12, 9, 12, 90])
    for p in sorted(caso['pagamentos'], key=lambda p: p['data']):
        wo.append([p['ob'], D(p['data']), p['orgao'], p['unidade'], p['ug'], p['ctr'], p['comp'], p['valor'], p['fonte'], D(p['venc_doc']), p['atraso_doc'], p['enc_doc'], p['txt']])
    for row in wo.iter_rows(min_row=2):
        for cell in row:
            cell.font = BF
            if cell.column in (2, 10): cell.number_format = DATE
            if cell.column in (8, 12): cell.number_format = MONEY
    # Contratos
    wc = wb.create_sheet('Contratos')
    cabec(wc, ['Contrato', 'Unidade', 'UG', 'Objeto', 'Categoria', 'Início', 'Fim', 'Valor global', 'Situação', 'Notas atrasadas', 'Encargo'],
          [12, 34, 8, 70, 14, 11, 11, 16, 10, 10, 13])
    cnt = collections.Counter((n['ctr'], n['ug']) for n in ok); enc = collections.defaultdict(float)
    for n in ok: enc[(n['ctr'], n['ug'])] += n['enc']
    for k in sorted(caso['contratos'], key=lambda k: (-enc[(k['numero'], k['ug'])], k['numero'])):
        vg = k['valor_global']
        try: vg = float(vg.replace('.', '').replace(',', '.'))
        except Exception: pass
        wc.append([k['numero'], k['orgao'], k['ug'], k['objeto'], k.get('categoria'), D(k['inicio']), D(k['fim']), vg,
                   'Ativo' if k['fim'] and D(k['fim']) >= HOJE_D else 'Encerrado', cnt.get((k['numero'], k['ug']), 0), round(enc[(k['numero'], k['ug'])], 2)])
    for row in wc.iter_rows(min_row=2):
        for cell in row:
            cell.font = BF
            if cell.column in (6, 7): cell.number_format = DATE
            if cell.column in (8, 11): cell.number_format = MONEY
    # Resumo
    rs.column_dimensions['A'].width = 52; rs.column_dimensions['B'].width = 22
    med = caso['cn_med']
    linhas = [
        (caso['nome'], None), ('CNPJ: ' + ' e '.join(caso['cnpjs']), None),
        ('Período: jan/2025 a nov/2026 · Fontes públicas: Portal da Transparência e Contratos.gov.br', None),
        (caso.get('status', ''), None), (None, None),
        ('Crédito apurado (notas atrasadas)', f"='Notas atrasadas'!P{t}"),
        ('Últimos 12 meses (pagamentos desde 26/11/2025)', f"=SUMIFS('Notas atrasadas'!P2:P{last},'Notas atrasadas'!L2:L{last},\">=\"&DATE(2025,11,26))"),
        ('Projeção 5 anos (12 meses × 5)', '=B7*5'),
        ('Conservador (vencimento nunca antes de protocolo + 20 dias úteis)', f"='Notas atrasadas'!Q{t}"),
        ('Em alerta, fora do total (atraso > 180 dias)', round(caso.get('cn_enc_alerta') or 0, 2)),
        ('Notas registradas no Contratos.gov.br', caso['cn_total']),
        ('Notas pagas depois do vencimento', f"=COUNT('Notas atrasadas'!O2:O{last})"),
        ('Atraso mediano (dias)', f"=MEDIAN('Notas atrasadas'!O2:O{last})"),
        ('Valor das notas atrasadas', f"='Notas atrasadas'!M{t}"),
        ('Notas fora da conta (descartadas ou em alerta)', len(fora)),
        ('Ordens bancárias no período', caso['n_pag']),
        ('Valor pago no período', caso['valor_total']),
        ('Unidades pagadoras com atraso', len(caso['orgaos'])),
        ('Contratos', len(caso['contratos'])),
        ('Varredura inicial (antes da conferência)', caso['enc_doc']),
        (None, None), ('Premissas', None),
        ('Prazo de pagamento: IN SEGES/ME 77/2022, art. 7º (10 dias úteis para liquidar + 10 para pagar).', None),
        ('Vencimento usado: o lançado pelo órgão em cada nota no Contratos.gov.br; se lançado antes do protocolo, protocolo + 20 dias úteis.', None),
        ('Encargo: 6% ao ano, simples, pro rata dia (EM = I × N × VP, I = 0,06/365), sobre o valor pago levado ao bruto proporcional.', None),
        ('Mesma nota paga por duas OBs: conta só a primeira. Nota casada com OB de outro mês: descartada (ver aba "Fora da conta").', None),
        ('Fora da conta: conta vinculada, repactuação, reajuste retroativo, glosa, multa e despesas de exercícios anteriores.', None),
        ('Prescrição: 5 anos (Decreto 20.910/1932, art. 1º). Valores sujeitos à conferência documental com a empresa.', None),
        ('Régua mais rígida que a dos 5 primeiros casos: não comparar os valores diretamente.', None),
    ]
    for a, b in linhas: rs.append([a, b])
    rs['A1'].font = Font(name='Arial', bold=True, size=12, color='0D2138')
    for r in range(2, rs.max_row + 1):
        rs.cell(r, 1).font = BOLD if rs.cell(r, 1).value == 'Premissas' else BF
        rs.cell(r, 2).font = BOLD if r in (6, 7, 8) else BF
    for r in (6, 7, 8, 9, 10, 14, 17, 20): rs.cell(r, 2).number_format = MONEY
    for r in range(6, 21): rs.cell(r, 1).border = THIN; rs.cell(r, 2).border = THIN
    wb.save(path)

if __name__ == '__main__':
    src, out, *keys = sys.argv[1:]
    casos = {c['key']: c for c in json.load(open(src))}
    keys = sorted(keys, key=lambda k: -casos[k]['cn_enc'])
    os.makedirs(out, exist_ok=True)
    for i, k in enumerate(keys, start=6):
        c = casos[k]; nm = curto(c['nome'])
        pasta = os.path.join(out, f'{i} - {nm}'); os.makedirs(pasta, exist_ok=True)
        ficha_pdf(c, os.path.join(pasta, f'Ficha - {nm}.pdf'))
        planilha(c, os.path.join(pasta, f'Planilha - {nm}.xlsx'))
        print(pasta, c['cn_enc'], c['cn_enc12'])
