import json,collections,re,shutil,os,datetime as dt
P=os.environ.get('LASTRO_CASOS','dados/casos.json')
shutil.copy(P,'casos-backup.json')
casos=json.load(open(P))
conf=json.load(open('conf.json'))
CUT12='2025-11-26'
def key(nome): return re.sub(r'[^a-z0-9]+','-',nome.lower().split(' ')[0].replace('-',' ').strip() or nome.lower()).strip('-')
novos=[]
for c in conf:
    r=c['resumo']; e=c['e']; N=c['notas']
    ok=[n for n in N if n['status']=='ok' and n['atraso']>0]
    org=collections.defaultdict(lambda:[0,0.0,'',''])
    for n in ok: o=org[n['ug']]; o[0]+=1; o[1]+=n['enc']; o[2]=n['unidade']; o[3]=n['orgao']
    pag=[]
    for p in e['pagamentos']:
        pag.append(dict(ob=p['ob'],data=p['data'],ug=p['ug'],unidade=p['unidade'],orgao=p['orgao'],valor=p['valor'],comp=p['mes'],ctr=p['ctr'],fonte=p['fonte'],venc_doc=p['venc'],atraso_doc=p['atraso'],enc_doc=p['enc'],txt=p['txt']))
    k=key(r['nome'])
    novos.append(dict(key=k,nome=r['nome'],cnpjs=[r['cnpj']],status='conferido pelo Calculista 01/12/2026',
        n_pag=e['n_pag'],valor_total=e['valor_total'],n_doc=e['n_doc'],n_late=e['n_late'],atraso_med=e['atraso_med'],atraso_max=e['atraso_max'],
        enc_doc=e['enc'],enc_doc12=e['enc12'],
        cn_total=r['n_doc'],cn_late=len(ok),cn_med=r['med'],cn_valor_late=r['valor_late'],cn_enc=r['enc'],cn_enc12=r['enc12'],
        cn_enc_conservador=r['enc_cons'],cn_enc_alerta=r['enc_alerta'],cn_descartadas=r['desc'],cn_ob_duplicada=r['dupl'],
        orgaos=sorted([dict(ug=u,nome=v[2],orgao=v[3],n=v[0],enc=round(v[1],2)) for u,v in org.items()],key=lambda x:-x['enc']),
        contratos=e['contratos'],pagamentos=pag,notas=N,
        fontes=['Portal da Transparência (OB, despesas diárias)','Contratos.gov.br API /faturas (baixado 01/12/2026)'],
        metodo='Vencimento lançado pelo órgão na fatura; se antes do protocolo, protocolo+20 du. Encargo 6% a.a. simples pro rata sobre o valor bruto da nota, proporcional à OB. Fora: nota casada errado (mês/ano), OB repetida para a mesma nota (fica a 1ª), atraso >180 d (em alerta). Conservador = vencimento nunca antes de protocolo+20 du.'))
nomes={x['nome'] for x in novos}
casos=[x for x in casos if x['nome'] not in nomes]+novos
json.dump(casos,open(P,'w'),ensure_ascii=False)
print(len(casos),[x['key'] for x in casos])
