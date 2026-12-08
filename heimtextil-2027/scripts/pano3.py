import pickle,re,sys,openpyxl
from collections import defaultdict
from openpyxl.styles import Font,PatternFill
D=pickle.load(open(sys.argv[1],'rb'))
print([ (d['imp'],round(d['fob'])) for d in D if 'FOCUS' in d['imp']][:5])
MF='Pano/flanela/toalha de microfibra'
wb=openpyxl.Workbook();H=Font(bold=True,color='FFFFFF');F=PatternFill('solid',fgColor='14213D')
def sheet(name,head,rows,widths,note):
    ws=wb.create_sheet(name);ws.cell(1,1,note).font=Font(italic=True,color='555555')
    for j,h in enumerate(head,1): c=ws.cell(3,j,h);c.font=H;c.fill=F
    for r in rows: ws.append(r)
    for j,w in enumerate(widths): ws.column_dimensions[openpyxl.utils.get_column_letter(j+1)].width=w
    ws.freeze_panes='A4';ws.auto_filter.ref=f'A3:{openpyxl.utils.get_column_letter(len(head))}{3+len(rows)}'
def agg(S,key,sub):
    A=defaultdict(lambda:[0,0,defaultdict(float),set()])
    for d in S:
        a=A[key(d)];a[0]+=d['fob'];a[1]+=d['kg'];a[2][sub(d)]+=d['fob']
    return sorted(A.items(),key=lambda x:-x[1][0])
NOTE='NCM 6307.10.00 (panos de limpeza, flanelas, esfregões), importação Brasil 2025 (02/jan-16/dez), base declaração a declaração do sistema de importação: US$ 23,8 mi = 97% do oficial (24,5). Peso rateado do peso estatístico da declaração. Categoria inferida pela descrição.'
T=sum(d['fob'] for d in D)
C=agg(D,lambda d:d['cat'],lambda d:d['imp'])
sheet('Resumo',['Categoria (pela descrição)','US$ mil','% do NCM','Toneladas','US$/kg','Importadores','Maiores importadores (US$ mil)'],[[k,round(v[0]/1e3),round(v[0]/T*100,1),round(v[1]/1e3),round(v[0]/v[1],2) if v[1] else None,len(v[2]),'; '.join(f'{s[:35]} {round(x/1e3)}' for s,x in sorted(v[2].items(),key=lambda x:-x[1])[:4])] for k,v in C],[36,10,9,10,8,12,110],NOTE)
M=[d for d in D if d['cat']==MF];TM=sum(d['fob'] for d in M)
cn={d['imp']:d['cnpj'] for d in D};uf={}
for d in D:
    m=re.search(r' - ([A-Z\s\.]+), ([A-Z]{2}) - ',d['uf'] or '');uf[d['imp']]=(m.group(1).strip()+'/'+m.group(2)) if m else ''
for nm,S,TT in (('Importadores_microfibra',M,TM),('Importadores_6307_total',D,T)):
    sheet(nm,['Importador','CNPJ','Cidade/UF','US$ mil','Share %','Toneladas','US$/kg','Principais exportadores (US$ mil)'],[[k,cn.get(k),uf.get(k),round(v[0]/1e3,1),round(v[0]/TT*100,2),round(v[1]/1e3,1),round(v[0]/v[1],2) if v[1] else None,'; '.join(f'{s[:40]} {round(x/1e3)}' for s,x in sorted(v[2].items(),key=lambda x:-x[1])[:3])] for k,v in agg(S,lambda d:d['imp'],lambda d:d['exp'])],[55,20,22,10,8,10,8,110],('Só pano/flanela/toalha de microfibra. ' if S is M else 'Todo o NCM 6307.10. ')+NOTE)
sheet('Exportadores_microfibra',['Exportador','US$ mil','Share %','Toneladas','US$/kg','Clientes no Brasil (US$ mil)'],[[k,round(v[0]/1e3,1),round(v[0]/TM*100,2),round(v[1]/1e3,1),round(v[0]/v[1],2) if v[1] else None,'; '.join(f'{s[:40]} {round(x/1e3)}' for s,x in sorted(v[2].items(),key=lambda x:-x[1])[:4])] for k,v in agg(M,lambda d:d['exp'],lambda d:d['imp'])],[55,10,8,10,8,120],'Só microfibra. '+NOTE)
sheet('Fabricantes_microfibra',['Fabricante declarado (vazio = não informado)','US$ mil','Share %','US$/kg','Exportadores que usam (US$ mil)'],[[k or '(não informado)',round(v[0]/1e3,1),round(v[0]/TM*100,2),round(v[0]/v[1],2) if v[1] else None,'; '.join(f'{s[:40]} {round(x/1e3)}' for s,x in sorted(v[2].items(),key=lambda x:-x[1])[:3])] for k,v in agg(M,lambda d:d['fab'],lambda d:d['exp'])],[55,10,8,8,110],'Campo "fabricante" da declaração. Útil para ir direto à fábrica em vez da trading. '+NOTE)
P=[d for d in M if re.search(r'\b(30|40) ?[X\*] ?(30|40)\b',d['d0']) and re.match(r'PE[CÇ]A|UNIDADE',d['un']) and d['qtd']>0]
sheet('Preco_30x30_40x40',['Data','Importador','Exportador','Quantidade','Unidade','US$ FOB','US$/peça','g/peça','Descrição'],[[d['dt'],d['imp'],d['exp'],d['qtd'],d['un'],round(d['fob'],2),round(d['fob']/d['qtd'],3),round(d['kg']/d['qtd']*1000) if d['kg'] else None,d['d0'][:250]] for d in sorted(P,key=lambda d:-d['fob'])],[11,40,40,10,10,10,9,8,120],'Itens de microfibra 30x30 ou 40x40 vendidos por peça/unidade (atenção: descrições com "kit c/ N" distorcem o preço por peça). Mediana 30x30 sem kit: ~US$ 0,13/peça, ~45 g; 40x40: ~US$ 0,22/peça, ~70 g.')
sheet('Base_microfibra',['Data','Importador','CNPJ','Exportador','Fabricante','Origem','US$ FOB','kg (rateado)','Qtd','Unidade','Descrição'],[[d['dt'],d['imp'],d['cnpj'],d['exp'],d['fab'],d['orig'],round(d['fob'],2),round(d['kg'],1),d['qtd'],d['un'],d['d0'][:300]] for d in sorted(M,key=lambda d:d['dt'])],[11,40,20,40,40,10,10,10,10,10,120],'Todas as linhas classificadas como pano/flanela/toalha de microfibra. '+NOTE)
del wb['Sheet']
wb.save(sys.argv[2]);print('ok')
