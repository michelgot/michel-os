import pickle,re,statistics as st,json,sys
from collections import defaultdict,Counter
D=pickle.load(open(sys.argv[1],'rb'))
M=[d for d in D if d['cat'].startswith('Pano/flanela/toalha') and d['fob']>0]
def ug(u):
    u=(u or '').upper()
    if re.match(r'UNID|PE[CÇ]A|PCS|PC\b|PIECE',u): return 'Peça/unidade'
    if re.match(r'KIT|CONJ|JOGO|PACOTE|PCT|PAC|SET|BLISTER|ROLO',u): return 'Kit/pacote/jogo'
    if re.match(r'CAIX|CX|FARDO|SACO|CARTON',u): return 'Caixa/fardo'
    if 'QUILO' in u or u in('KG','KGS'): return 'Quilo'
    if re.match(r'D[UÚ]ZIA',u): return 'Dúzia'
    return 'Outra'
def npk(t):
    for p in (r'KIT (?:COM|C/|DE) ?(\d{1,3})',r'(?:CONJUNTO|JOGO|PACOTE|EMBALAGEM) (?:COM|C/|DE|CONTENDO) ?(\d{1,3})',r'(\d{1,3}) ?(?:PANOS|PEÇAS|PECAS|UNIDADES|PCS|UN\b|FLANELAS|TOALHAS)',r'C/ ?(\d{1,3})'):
        m=re.search(p,t)
        if m and 1<int(m.group(1))<=200: return int(m.group(1))
    return None
def size(t):
    m=re.search(r'\b(\d{2,3}) ?(?:CM)? ?[X\*] ?(\d{2,3})\b',t)
    if not m: return 'não informado'
    a,b=sorted((int(m.group(1)),int(m.group(2))))
    if a<=25: return 'até 25 cm'
    if a<=32 and b<=32: return '30×30'
    if a<=32: return '30×40 / 30×60'
    if a<=42 and b<=42: return '40×40'
    if a<=42: return '40×60 / 40×80'
    return 'maior (toalha)'
def gsm(t):
    m=re.search(r'(\d{3}) ?(?:G/M2|G/M²|GSM|GR/M|G/M\b)',t) or re.search(r'GRAMATURA[^0-9]{0,25}(\d{3})',t)
    return int(m.group(1)) if m else None
out={}
UG=defaultdict(lambda:[0,0,0,0])
for d in M:
    d['ug']=ug(d['un']);d['npk']=npk(d['d0']);d['size']=size(d['d0']);d['gsm']=gsm(d['d0'])
    a=UG[d['ug']];a[0]+=d['fob'];a[1]+=d['kg'];a[2]+=d['qtd'];a[3]+=1
T=sum(d['fob'] for d in M)
out['units']=[[k,round(v[0]/1e3),round(v[0]/T*100,1),round(v[2]),round(v[0]/v[2],3) if v[2] else None,round(v[0]/v[1],2) if v[1] else None,v[3]] for k,v in sorted(UG.items(),key=lambda x:-x[1][0])]
# pieces estimate
pcs=0;cov=0;pp=[]
for d in M:
    n=None
    if d['ug']=='Peça/unidade': n=d['qtd']*(d['npk'] if d['npk'] and re.search(r'KIT|PACOTE|CONJUNTO|JOGO',d['d0']) else 1)
    elif d['ug']=='Kit/pacote/jogo' and d['npk']: n=d['qtd']*d['npk']
    if n:
        pcs+=n;cov+=d['fob'];d['pcs']=n;pp.append((d['fob']/n,d['fob'],d))
    else: d['pcs']=None
out['pcs']=[round(pcs),round(cov/T*100,1),round(cov/pcs,3)]
def wq(L):
    L=sorted(L);tot=sum(w for _,w in L);c=0;r=[]
    for q in (.25,.5,.75):
        c=0
        for p,w in L:
            c+=w
            if c>=q*tot: r.append(round(p,3));break
    return r
out['pp_all']=wq([(p,w) for p,w,_ in pp])
S=defaultdict(list);SK=defaultdict(lambda:[0,0,0])
for p,w,d in pp: S[d['size']].append((p,w))
for d in M: a=SK[d['size']];a[0]+=d['fob'];a[1]+=d['kg']
for d in M:
    if d.get('pcs'): SK[d['size']][2]+=d['pcs']
out['size']=[[k,round(v[0]/1e3),round(v[0]/T*100,1),round(v[2]),(wq(S[k]) if len(S[k])>=5 else None),round(v[0]/v[1],2) if v[1] else None] for k,v in sorted(SK.items(),key=lambda x:-x[1][0])]
G=[(d['gsm'],d['fob'],d['kg']) for d in M if d['gsm']]
out['gsm']=[len(G),round(sum(f for _,f,_ in G)/T*100,1),Counter((g//50)*50 for g,_,_ in G).most_common(8)]
# importers with units
I=defaultdict(lambda:[0,0,0,Counter()])
for d in M:
    a=I[d['imp']];a[0]+=d['fob'];a[1]+=d['kg'];a[2]+=d['pcs'] or 0;a[3][d['ug']]+=d['fob']
out['imp']=[[k[:40],round(v[0]/1e3),round(v[0]/T*100,1),round(v[1]/1e3,1),round(v[0]/v[1],2) if v[1] else None,round(v[2]/1e3) if v[2] else None,v[3].most_common(1)[0][0]] for k,v in sorted(I.items(),key=lambda x:-x[1][0])[:12]]
out['tot']=[round(T/1e3),round(sum(d['kg'] for d in M)/1e3),len(I)]
# monthly
Mo=defaultdict(float)
for d in M: Mo[d['dt'][:7]]+=d['fob']
out['month']=sorted([[k,round(v/1e3)] for k,v in Mo.items()])
json.dump(out,open(sys.argv[2],'w'),ensure_ascii=False,indent=0)
print(json.dumps(out,ensure_ascii=False)[:4000])
pickle.dump(D,open(sys.argv[1],'wb'))
