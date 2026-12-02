import json,re,sys,os,urllib.request,datetime,collections,glob,time,concurrent.futures as cf
SCR=os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CACHE=SCR+'/cache'; os.makedirs(CACHE,exist_ok=True)
agg=json.load(open(sys.argv[1])); N=int(sys.argv[2]); outp=sys.argv[3]
def get(url,key):
    fn=f'{CACHE}/{key}.json'
    if os.path.exists(fn): return json.load(open(fn))
    for i in range(4):
        try:
            d=json.loads(urllib.request.urlopen(url,timeout=120).read()); break
        except Exception as e:
            if '404' in str(e): d=[]; break
            time.sleep(2*(i+1))
    else: return None
    json.dump(d,open(fn,'w')); return d
EXCL_TXT=re.compile(r'VINCULAD|REPACTU|REAJUST|RETROAT|GLOSA|MULTA|EXERC.{0,6}ANT|\bDEA\b|INDENIZ|JUDICIAL',re.I)
cset={c['cnpj'] for c in agg['cands'][:N]}
rows=collections.defaultdict(list)
for f in sorted(glob.glob(SCR+'/out/*.jsonl')):
    for l in open(f):
        r=json.loads(l)
        if r.get('cnpj') in cset and not EXCL_TXT.search(r['txt']) : rows[r['cnpj']].append(r)
def fmt(c): return f'{c[:2]}.{c[2:5]}.{c[5:8]}/{c[8:12]}-{c[12:]}'
def digits(s): return re.sub(r'\D','',s).lstrip('0')
def parse(t):
    m=re.search(r'NUM\.\(S\):\s*(.*?),\s*CONTRATO',t); nfs=[digits(x) for x in re.split(r'[,;/ E]+',m.group(1))] if m else []
    nfs=[x for x in nfs if x]
    c=re.search(r'CONTRATO N.{0,3}:?\s*(\d+/\d{4})',t); mes=re.search(r'MES(?:\(ES\))?:?\s*(\d{2}/\d{4})',t)
    return nfs,(c.group(1) if c else None),(mes.group(1) if mes else None)
def d(s): return datetime.date.fromisoformat(s) if s else None
def num(s): return float(s.replace('.','').replace(',','.')) if s else 0
CUT12=datetime.date(2025,11,26)
def work(cnpj):
    rs=rows[cnpj]; pays=[]
    ugs={r['ug'] for r in rs}; ctrs={}
    for ug in ugs:
        L=get(f'https://contratos.comprasnet.gov.br/api/contrato/ug/{ug}',f'ug_{ug}') or []
        for c in L:
            if re.sub(r'\D','',c['fornecedor']['cnpj_cpf_idgener'])[:8]==cnpj[:8]: ctrs[(ug,c['numero'])]=c
    fat={}
    for k,c in ctrs.items():
        F=get(f'https://contratos.comprasnet.gov.br/api/contrato/{c["id"]}/faturas',f'fat_{c["id"]}') or []
        for f in F:
            if f.get('nota_cancelada')=='Sim': continue
            fat.setdefault((k[0],k[1],digits(f['numero'] or '')),f)
    for r in rs:
        nfs,ctr,mes=parse(r['txt']); dt=datetime.datetime.strptime(r['data'],'%d/%m/%Y').date()
        fs=[fat.get((r['ug'],ctr,n)) for n in nfs]
        fs=[f for f in fs if f]
        p=dict(ob=r['ob'],data=str(dt),ug=r['ug'],unidade=r['unidade'],orgao=r['orgao'],valor=r['valor'],ctr=ctr,mes=mes,nfs=nfs,txt=r['txt'][:300])
        if fs and all(f.get('vencimento') for f in fs) and not any(f.get('repactuacao')=='Sim' for f in fs):
            tv=sum(num(f['valorliquido'] or f['valor']) for f in fs) or 1
            enc=0; atrs=[]
            for f in fs:
                a=(dt-d(f['vencimento'])).days; atrs.append(a)
                if a>0: enc+=r['valor']*num(f['valorliquido'] or f['valor'])/tv*0.06/365*a
            p.update(venc=min(f['vencimento'] for f in fs),protocolo=min((f.get('protocolo') or '') for f in fs),atraso=max(atrs),enc=round(enc,2),fonte='vencimento Comprasnet')
        pays.append(p)
    doc=[p for p in pays if 'enc' in p]; late=[p for p in doc if p['atraso']>0]
    at=sorted(p['atraso'] for p in late)
    orgs=collections.Counter()
    for p in late: orgs[p['unidade']]+=p['enc']
    return dict(cnpj=fmt(cnpj),nome=rs[0]['nome'],n_pag=len(pays),valor_total=round(sum(p['valor'] for p in pays),2),n_doc=len(doc),n_late=len(late),
        atraso_med=at[len(at)//2] if at else 0,atraso_max=max(at) if at else 0,enc=round(sum(p['enc'] for p in doc),2),
        enc12=round(sum(p['enc'] for p in doc if d(p['data'])>=CUT12),2),n_ctr=len(ctrs),top=[(k,round(v,2)) for k,v in orgs.most_common(3)],
        contratos=[dict(numero=c['numero'],ug=k[0],orgao=c['contratante']['orgao']['nome'],objeto=(c.get('objeto') or '')[:200],categoria=c.get('categoria'),inicio=c.get('vigencia_inicio'),fim=c.get('vigencia_fim'),valor_global=c.get('valor_global'),id=c['id']) for k,c in ctrs.items()],
        pagamentos=pays)
res=[]
with cf.ThreadPoolExecutor(8) as ex:
    for i,r in enumerate(ex.map(work,[c['cnpj'] for c in agg['cands'][:N]])):
        res.append(r); print(i,r['nome'][:40],r['n_doc'],r['n_late'],r['enc'],flush=True)
res.sort(key=lambda x:-x['enc'])
json.dump(res,open(outp,'w'),ensure_ascii=False)
