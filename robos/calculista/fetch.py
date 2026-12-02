import json,sys,os,urllib.request,time,concurrent.futures as cf
os.makedirs('cache',exist_ok=True)
d=json.load(open(os.environ.get('LASTRO_VARREDURA','dados/varredura.json')))
# CNPJs a calcular: dados/cnpjs_calculo.json (lista, fora do repositório)
C=json.load(open(os.environ.get('LASTRO_CNPJS_CALCULO','dados/cnpjs_calculo.json')))
ids=[c['id'] for e in d if e['cnpj'] in C for c in e['contratos']]
def get(i):
    fn=f'cache/fat_{i}.json'
    if os.path.exists(fn): return i,'cached'
    for k in range(4):
        try:
            x=urllib.request.urlopen(f'https://contratos.comprasnet.gov.br/api/contrato/{i}/faturas',timeout=120).read()
            open(fn,'wb').write(x); return i,'ok'
        except Exception as e:
            err=str(e); time.sleep(3*(k+1))
    return i,err
with cf.ThreadPoolExecutor(6) as ex:
    r=list(ex.map(get,ids))
print(len(ids),[x for x in r if x[1] not in('ok','cached')])
