import sys, os, csv, io, json, zipfile, urllib.request, datetime, concurrent.futures as cf, time, re
OUT=sys.argv[1]; start=datetime.date.fromisoformat(sys.argv[2]); end=datetime.date.fromisoformat(sys.argv[3])
os.makedirs(OUT,exist_ok=True)
def day(d):
    tag=d.strftime('%Y%m%d'); fn=f'{OUT}/{tag}.jsonl'
    if os.path.exists(fn): return tag,'skip'
    url=f'https://portaldatransparencia.gov.br/download-de-dados/despesas/{tag}'
    for i in range(4):
        try:
            data=urllib.request.urlopen(url,timeout=120).read(); break
        except Exception as e:
            if '404' in str(e): open(fn,'w').close(); return tag,'404'
            time.sleep(3*(i+1))
    else: return tag,'fail'
    try: z=zipfile.ZipFile(io.BytesIO(data))
    except Exception: open(fn,'w').close(); return tag,'nozip'
    name=[n for n in z.namelist() if n.endswith('_Despesas_Pagamento.csv')][0]
    rows=[]; pr=set()
    with z.open(name) as f:
        r=csv.reader(io.TextIOWrapper(f,encoding='latin1'),delimiter=';')
        h=next(r); ix={k:i for i,k in enumerate(h)}
        for x in r:
            cnpj=x[ix['Código Favorecido']]
            if len(cnpj)!=14 or not cnpj.isdigit(): continue
            if x[ix['Código Órgão Superior']]=='20000': pr.add(cnpj)
            if x[ix['Código Tipo Documento']]!='OB': continue
            obs=x[ix['Observação']]
            if 'COBRANCA' not in obs: continue
            rows.append(dict(ob=x[ix['Código Pagamento Resumido']],data=x[ix['Data Emissão']],ug=x[ix['Código Unidade Gestora']],unidade=x[ix['Unidade Gestora']],orgao=x[ix['Órgão']],osup=x[ix['Código Órgão Superior']],cnpj=cnpj,nome=x[ix['Favorecido']],el=x[ix['Código Elemento de Despesa']],valor=float(x[ix['Valor Original do Pagamento']].replace('.','').replace(',','.') or 0),txt=obs))
    with open(fn,'w') as f:
        for rr in rows: f.write(json.dumps(rr,ensure_ascii=False)+'\n')
        f.write(json.dumps({'_pr':sorted(pr)})+'\n')
    return tag,len(rows)
days=[start+datetime.timedelta(i) for i in range((end-start).days+1)]
days=[d for d in days if d.weekday()<5]
with cf.ThreadPoolExecutor(6) as ex:
    for t,n in ex.map(day,days): print(t,n,flush=True)
