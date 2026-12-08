import pickle,re,sys
from collections import defaultdict
D=pickle.load(open(sys.argv[1],'rb'))
def cat(d):
  t=d['desc'].split(';- RODILHAS')[0]
  mf=re.search(r'MICRO ?-?FIBRA|MICROFIBER|MICROF|MICRO FIB',t)
  if re.search(r'\bMOP|REFIL|ESFREG|VASSOURA|\bRODO|LUVA',t): return 'Mop/refil/rodo/luva'
  if re.search(r'ESPONJA|CELULOSE|PERFLEX|NAO ?TECIDO|NÃO TECIDO|TNT|VISCOSE',t) and not mf: return 'Pano esponja/multiuso/não tecido'
  if mf and re.search(r'PANO|FLANELA|TOALHA|CLOTH|KIT',t): return 'Pano/flanela/toalha de microfibra'
  if mf: return 'Outros de microfibra'
  if re.search(r'FLANELA',t): return 'Flanela (não microfibra)'
  if re.search(r'PANO DE PRATO|PANO DE COPA|PANO PRATO',t): return 'Pano de prato'
  if re.search(r'PANO|TOALHA|CLOTH',t): return 'Outros panos'
  return 'Outros'
for d in D: d['cat']=cat(d); d['d0']=d['desc'].split(';- RODILHAS')[0]
pickle.dump(D,open(sys.argv[1],'wb'))
C=defaultdict(lambda:[0,0,0])
for d in D: C[d['cat']][0]+=d['fob'];C[d['cat']][1]+=d['kg'];C[d['cat']][2]+=1
for k,v in sorted(C.items(),key=lambda x:-x[1][0]): print(k,round(v[0]/1e6,2),'mi',round(v[1]/1e3),'t',round(v[0]/v[1],2) if v[1] else '',v[2])
M=[d for d in D if d['cat']=='Pano/flanela/toalha de microfibra']
T=sum(d['fob'] for d in M)
for key in ('imp','exp','fab','orig'):
  A=defaultdict(lambda:[0,0])
  for d in M: A[d[key]][0]+=d['fob'];A[d[key]][1]+=d['kg']
  print('==',key,len(A));[print(round(v[0]/1e3),round(v[0]/T*100,1),round(v[0]/v[1],2) if v[1] else '',str(k)[:70]) for k,v in sorted(A.items(),key=lambda x:-x[1][0])[:18]]
import random;random.seed(1)
for d in random.sample([d for d in D if d['cat']=='Outros'],8): print('OUT',d['d0'][:110])
