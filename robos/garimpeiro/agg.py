# aggregate scanned OBs per CNPJ, excluding known cases and Presidency-paid
import json,glob,re,sys,collections
OUT=sys.argv[1]
EXCL_TXT=re.compile(r'VINCULAD|REPACTU|REAJUST|RETROAT|GLOSA|MULTA|EXERC.{0,6}ANT|\bDEA\b|INDENIZ|JUDICIAL',re.I)
pr=set(); rows=[]
for f in sorted(glob.glob(OUT+'/*.jsonl')):
    for l in open(f):
        r=json.loads(l)
        if '_pr' in r: pr|=set(r['_pr']); continue
        rows.append(r)
# CNPJs já trabalhados (só dígitos): dados/cnpjs_conhecidos.json, fora do repositório
import os
known=set(json.load(open(os.environ.get('LASTRO_CNPJS_CONHECIDOS','dados/cnpjs_conhecidos.json'))))
by=collections.defaultdict(list)
for r in rows:
    if EXCL_TXT.search(r['txt']): continue
    if r['el']!='37': continue
    if re.search(r'FUNDA|INSTITUTO|ASSOCIA|COOPERATIVA|EMPRESA BRAS|CAIXA|BANCO|SERVICO NACIONAL|SENAC|SENAI',r['nome']): continue
    by[r['cnpj']].append(r)
res=[]
for c,rs in by.items():
    if c in known or c in pr or c[:8] in {k[:8] for k in pr}: continue
    tot=sum(r['valor'] for r in rs)
    ugs=collections.Counter(r['ug'] for r in rs)
    res.append(dict(cnpj=c,nome=rs[0]['nome'],n=len(rs),valor=round(tot,2),n_ugs=len(ugs),top_ug=ugs.most_common(1)[0][0],els=sorted({r['el'] for r in rs})))
res.sort(key=lambda x:-x['valor'])
json.dump(dict(pr=sorted(pr),cands=res),open(sys.argv[2],'w'),ensure_ascii=False)
print(len(rows),len(by),len(res),len(pr))
