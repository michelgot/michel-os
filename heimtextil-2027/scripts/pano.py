import openpyxl,re,pickle,sys
from collections import Counter
wb=openpyxl.load_workbook(sys.argv[1]);ws=wb.active
rows=list(ws.iter_rows(values_only=True));H=rows[1]
idx={h:i for i,h in reversed(list(enumerate(H)))}
def g(r,h): return r[idx[h]]
D=[]
for r in rows[2:]:
    if not r[0]: continue
    D.append(dict(dt=g(r,'customs clearance date'),imp=(g(r,'Importer') or '').strip(),cnpj=g(r,'Importer Code'),uf=g(r,'Importer Address'),exp=(g(r,'exporter') or '').strip(),fab=(g(r,'manufacturer') or '').strip(),ncm=str(g(r,'NCM code') or g(r,'HS code')),desc=(g(r,'Product Description') or '').upper(),kg=(float(r[39] or 0)*float(r[36] or 0)/float(r[34])) if r[34] and 'QUILO' in str(r[40]).upper() else 0.0,qtd=float(r[38] or 0),un=(r[41] or ''),fob=float(r[46] or 0),orig=g(r,'Country of Origin'),buy=g(r,'country of purchase'),rel=g(r,'exporter nature')))
pickle.dump(D,open(sys.argv[2],'wb'))
print(len(D),Counter(d['ncm'] for d in D).most_common(5),round(sum(d['fob'] for d in D)/1e6,2),'mi',round(sum(d['kg'] for d in D)/1e3),'t')
print(min(d['dt'] for d in D),max(d['dt'] for d in D))
print(Counter(d['un'] for d in D).most_common(8))
