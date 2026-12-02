import json,re,datetime as dt,collections,sys,os
D=lambda s: dt.date.fromisoformat(s) if s else None
num=lambda s: float(s.replace('.','').replace(',','.')) if s else 0.0
dig=lambda s: re.sub(r'\D','',s or '').lstrip('0')
# feriados nacionais 2024-2026
FER={'2024-01-01','2024-02-12','2024-02-13','2024-03-29','2024-04-21','2024-05-01','2024-05-30','2024-09-07','2024-10-12','2024-11-02','2024-11-15','2024-11-20','2024-12-25',
'2025-01-01','2025-03-03','2025-03-04','2025-04-18','2025-04-21','2025-05-01','2025-06-19','2025-09-07','2025-10-12','2025-11-02','2025-11-15','2025-11-20','2025-12-25',
'2026-01-01','2026-02-16','2026-02-17','2026-04-03','2026-04-21','2026-05-01','2026-06-04','2026-09-07','2026-10-12','2026-11-02','2026-11-15','2026-11-20','2026-12-25'}
def du(d,n):
    while n>0:
        d+=dt.timedelta(1)
        if d.weekday()<5 and str(d) not in FER: n-=1
    return d
CUT12=dt.date(2025,11,26)
V=json.load(open(os.environ.get('LASTRO_VARREDURA','dados/varredura.json')))
C=sys.argv[1].split(',')
out=[]
for e in V:
    if e['cnpj'] not in C: continue
    cid={(c['ug'],c['numero']):c for c in e['contratos']}
    fats=collections.defaultdict(list)
    for (ug,n),c in cid.items():
        for f in json.load(open(f'cache/fat_{c["id"]}.json')):
            if f.get('nota_cancelada')=='Sim': continue
            fats[(ug,n,dig(f['numero']))].append(f)
    # agrupar OBs por nota
    links=[]; prob=[]
    for p in e['pagamentos']:
        cand=[]
        for nf in p['nfs']:
            L=fats.get((p['ug'],p['ctr'],nf),[])
            if p['mes'] and len(L)>1:
                m,a=p['mes'].split('/')
                L2=[f for f in L if any(r['mesref'].zfill(2)==m and r['anoref']==a for r in f.get('dados_referencia') or [])]
                L=L2 or L
            L=[f for f in L if f.get('protocolo') is None or D(f['protocolo'])<=D(p['data'])] or L
            if L: cand.append(max(L,key=lambda f:f.get('protocolo') or ''))
        if not cand: prob.append((p['ob'],'nota não achada')); continue
        tot=sum(num(f['valor']) for f in cand) or 1
        for f in cand: links.append((p,f,num(f['valor'])/tot))
    # por nota
    bynote=collections.defaultdict(list)
    for p,f,sh in links: bynote[f['id']].append((p,f,sh))
    notas=[]
    for fid,L in bynote.items():
        f=L[0][1]; bruto=num(f['valor']); liq=num(f['valorliquido']) or bruto
        refs=[(r['mesref'].zfill(2)+'/'+r['anoref']) for r in f.get('dados_referencia') or []]
        obs=sorted(L,key=lambda x:x[0]['data'])
        pago=sum(p['valor']*sh for p,_,sh in obs)
        venc=D(f['vencimento']); prot=D(f.get('protocolo')); ate=D(f.get('ateste'))
        flags=[]; status='ok'
        # 1. vencimento antes da entrega da nota
        venc_c=venc
        if prot and venc<prot: flags.append('vencimento lançado antes do protocolo: refeito com protocolo+20 du'); venc_c=du(prot,20)
        # 2. nota paga duas vezes (soma das OBs > 105% do líquido)
        if pago>liq*1.05 and len(obs)>1:
            flags.append(f'OBs somam {pago/liq:.0%} do líquido: fica só a primeira OB'); obs=obs[:1]
        # 3. mês do serviço da OB não bate com a nota
        mobs={p['mes'] for p,_,_ in obs if p['mes']}
        if refs and mobs and not (mobs & set(refs)):
            # aceita se a diferença for só digitação de ano (ex.: 12/2025 x 12/2024)
            if not any(m[:2]==r[:2] for m in mobs for r in refs):
                flags.append(f'mês na OB {sorted(mobs)} ≠ mês da nota {refs}'); status='descartada'
        # 4. nota de outro ano casada pelo número (protocolo muito antes do mês de serviço)
        if refs and prot:
            m,a=refs[0].split('/'); fimmes=dt.date(int(a),int(m),28)
            if prot < fimmes - dt.timedelta(40):
                if max((D(p['data'])-venc_c).days for p,_,_ in obs)>180: flags.append('datas da nota um ano antes do mês de serviço (ano digitado errado; pela data certa foi paga em dia)'); status='descartada'
                else: flags.append('mês de referência da nota digitado errado (o protocolo mostra o mês certo)')
        ve=[]; enc=0; atr=0
        for p,_,sh in obs:
            a=(D(p['data'])-venc_c).days; atr=max(atr,a)
            vp=p['valor']*sh/(liq/bruto if liq else 1)  # leva ao bruto proporcional
            if a>0: enc+=vp*0.06/365*a
        if atr>180 and status=='ok': status='alerta'; flags.append('atraso >180 dias: conferir reapresentação/restos a pagar')
        if not ate: flags.append('sem data de ateste')
        notas.append(dict(ctr=obs[0][0]['ctr'],nf=f['numero'],valor=bruto,liquido=liq,emissao=f.get('emissao'),prot=f.get('protocolo'),ateste=f.get('ateste'),liq=f.get('data_liquidacao'),
            venc=f['vencimento'],venc_usado=str(venc_c),ob=','.join(p['ob'] for p,_,_ in obs),obdate=obs[-1][0]['data'],atraso=atr,enc=round(enc,2),
            unidade=obs[0][0]['unidade'],ug=obs[0][0]['ug'],orgao=obs[0][0]['orgao'],mesref=','.join(refs) or obs[0][0]['mes'],status=status,obs=flags,
            enc_cons=None))
        # piso conservador: vencimento = max(lançado, protocolo+20du)
        vcons=max(venc_c,du(prot,20)) if prot else venc_c
        ec=sum(p['valor']*sh/(liq/bruto if liq else 1)*0.06/365*max(0,(D(p['data'])-vcons).days) for p,_,sh in obs)
        notas[-1]['enc_cons']=round(ec,2)
    ok=[n for n in notas if n['status']=='ok' and n['atraso']>0]
    at=sorted(n['atraso'] for n in ok)
    med=(at[len(at)//2] if len(at)%2 else (at[len(at)//2-1]+at[len(at)//2])/2) if at else 0
    s=dict(cnpj=e['cnpj'],nome=e['nome'],garimpeiro=e['enc'],n_doc=e['n_doc'],n_pag_atr=len(e['pagamentos']),nao_achadas=len(prob),
        notas_ok=len(ok),desc=sum(n['status']=='descartada' for n in notas),alerta=sum(n['status']=='alerta' for n in notas),
        enc=round(sum(n['enc'] for n in ok),2),enc12=round(sum(n['enc'] for n in ok if D(n['obdate'])>=CUT12),2),
        enc_cons=round(sum(n['enc_cons'] for n in ok),2),enc_alerta=round(sum(n['enc'] for n in notas if n['status']=='alerta'),2),
        med=med,vrefeito=sum(1 for n in notas if any('refeito' in x for x in n['obs'])),dupl=sum(1 for n in notas if any('primeira OB' in x for x in n['obs'])),
        valor_late=round(sum(n['valor'] for n in ok),2))
    out.append(dict(resumo=s,notas=notas,prob=prob,e=e))
    print(json.dumps(s,ensure_ascii=False))
json.dump(out,open('conf.json','w'),ensure_ascii=False,default=str)
