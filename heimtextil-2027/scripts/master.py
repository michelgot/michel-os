import json,re,sys,warnings
warnings.filterwarnings('ignore')
sys.path.insert(0,'scripts');sys.path.insert(0,'cnpj')
from n26_load import load
from groups import grp as g0
from collections import defaultdict
import openpyxl
from openpyxl.styles import Font,PatternFill,Alignment
from openpyxl.utils import get_column_letter
SEG={'94044000':'Colchas e edredons','63014000':'Cobertores e mantas','63022100':'Cama algodão estampada','63022200':'Cama sintética estampada','63023100':'Cama algodão lisa','63023200':'Cama sintética lisa','63023900':'Cama outras fibras','63026000':'Toalha algodão (felpuda)','63029100':'Toalha algodão (outras)','63029300':'Toalha sintética'}
NC=list(SEG)
def grp(n):
    u=n.upper()
    if 'FATEX' in u or 'CAMESA' in u: return 'Importadores/distribuidores'
    g=g0(u)
    return {'Indústrias nacionais de cama, mesa e banho (importam para complementar linha)':'Marcas nacionais com fábrica','Distribuidores/importadores especializados (concorrentes diretos)':'Importadores/distribuidores','Tradings / importação por conta e ordem':'Tradings (conta e ordem)','Magazines e varejo nacional':'Magazines e varejo','Supermercados e atacarejo nacionais':'Supermercados','Multinacionais':'Multinacionais','Outros (uso próprio/fora do setor)':'Outros'}.get(g,'Não classificado')
# ---- oficial Comex
off={};
for y in range(2019,2027):
    L=json.load(open(f'cx/yr/import_{y}.json'))['data'];L=L['list'] if isinstance(L,dict) else L
    for r in L:
        k=(r['coNcm'],y,r.get('country',''))
        off[k]=off.get(k,0)+float(r['metricFOB'])
def tot(n,y):return sum(v for (a,b,c),v in off.items() if a==n and b==y)
M=json.load(open('cx/month.json'))['data']['list']
fac={}
for n in NC:
    x={int(r['monthNumber']):float(r['metricFOB']) for r in M if r['coNcm']==n and r['year']=='2025'}
    fac[n]=sum(x.values())/sum(v for m,v in x.items() if m<=10) if x else 1.2
# ---- rankings 2025 colados
msgs=json.load(open('rank_msgs.json'))
mapi={3:'94044000',4:'63023200',5:'63014000',6:'63026000',7:'63029300',8:'63023100',9:'63022200',10:'63022100',11:'63029100',12:'63023900'}
def parse(t):
    out={'imp':[],'exp':[],'pais':[]};sec=None
    for ln in t.split('\n'):
        if 'Company Name' in ln: sec='imp'
        elif 'Enterprise' in ln: sec='exp'
        elif '\tCountry\t' in ln: sec='pais'
        p=ln.split('\t')
        if sec and len(p)>=9 and p[0].strip().isdigit():
            try: out[sec].append((p[1].strip(),float(p[4].replace(',','')),float(p[6].replace(',',''))))
            except: pass
    return out
R25={mapi[i]:parse(msgs[i]) for i in mapi}
PY={'600192':parse(msgs[14]),'5802':parse(msgs[15])}
STOP={'LTDA','LTD','SA','S','A','CO','E','DE','DO','DA','LIMITED','INDUSTRIA','COMERCIO','IMPORTACAO','EXPORTACAO','IMPORT','EXPORT','AND','PTE','INC','THE','COMPANY','LT','LDT','LIMITADA','SOCIEDAD','ANONIMA','EIRELI'}
STOP|={'SAS','GLOBAL','S','R','L','SRL'}
COUNTRY={'PARAGUAY','CHINA','PAKISTAN','INDIA','SINGAPORE','HONG','KONG','FRANCE','SPAIN','TURKEY','EGYPT','SWITZERLAND','PORTUGAL','KOREA','SOUTH','UNITED','STATES','ARAB','EMIRATES','SWEDEN','GERMANY','ITALY','BANGLADESH','VIETNAM','THAILAND','COLOMBIA'}
TYPO=[('SPINIING','SPINNING'),('SHIJIANGZHUANG','SHIJIAZHUANG'),('RED CHERRY','RED CHEERY'),('INDOCOUNT','INDO COUNT'),('ZHE JIANG','ZHEJIANG'),('MIIH YUEH','MIIHYUEH'),('MIHYUEH','MIIHYUEH'),(' MIIH ',' MIIHYUEH '),('VASQUEZ','VAZQUEZ'),('ULUSLAR ARASI','ULUSLARARASI'),(' HRACAT',' IHRACAT')]
def key(s):
    u=' '+re.sub(r'[^A-Z ]',' ',s.upper())+' '
    u=re.sub(r'\s+',' ',u)
    for a,b in TYPO: u=u.replace(a,b)
    w=[x for x in u.split() if x not in STOP]
    while len(w)>1 and w[-1] in COUNTRY: w.pop()
    return ' '.join(w[:2])
def reconcile(a,b,names):
    # junta variantes: chave de 1 palavra (nome truncado + país) com chave única de mesma 1ª palavra
    for src,dst in ((b,a),(a,b)):
        for kk in [k for k in list(src) if k not in dst and k]:
            f=kk.split()[0]
            c=[k for k in dst if k and k.split()[0]==f and (len(k.split())==1 or len(kk.split())==1) and k not in src]
            if len(c)==1:
                src[c[0]]+=src.pop(kk); names.setdefault(c[0],names.get(kk))
FIX={'TEXVISTA SINGAPORE':'TEXVISTA INTERNATIONAL','MALLANA ASIA':'MALLANA ASIA','BUSY BEE':'BUSYBEE','LEGCOMP HONG':'LEGCOMP','CASATEX PARAGUAY':'CASATEX','INDUSTRIAS DELTA':'INDUSTRIAS DELTA','HAVAN':'HAVAN','JOLITEX':'JOLITEX'}
def k2(s):
    k=key(s)
    for a,b in FIX.items():
        if k.startswith(a.split()[0]) and (len(a.split())<2 or a.split()[1][:4] in k): return b
    return k
n26=load(['n26/a.xlsx','n26/b.xlsx'])
wb=openpyxl.Workbook()
H=Font(bold=True,color='FFFFFF');HF=PatternFill('solid',fgColor='14213D')
def sheet(name,head,rows,widths=None,note=None):
    ws=wb.create_sheet(name);r0=1
    if note: ws.cell(1,1,note).font=Font(italic=True,color='555555');r0=3
    for j,h in enumerate(head,1):
        c=ws.cell(r0,j,h);c.font=H;c.fill=HF;c.alignment=Alignment(wrap_text=True,vertical='center')
    for i,row in enumerate(rows,r0+1):
        for j,v in enumerate(row,1):
            c=ws.cell(i,j,v)
            if isinstance(v,float): c.number_format='0.0%' if abs(v)<=20 and head[j-1].startswith(('Var','%','Part')) else '#,##0.00'
    ws.freeze_panes=ws.cell(r0+1,1)
    for j in range(1,len(head)+1): ws.column_dimensions[get_column_letter(j)].width=(widths[j-1] if widths else 16)
    ws.auto_filter.ref=f'A{r0}:{get_column_letter(len(head))}{r0+len(rows)}'
    return ws
# 1 mercado
rows=[]
for n in NC:
    v=[round(tot(n,y)/1e6,2) for y in range(2019,2027)]
    e26=round(tot(n,2026)*fac[n]/1e6,2)
    rows.append([n,SEG[n]]+v+[e26,(e26/v[6]-1) if v[6] else None,round(fac[n],3)])
sheet('1_Mercado_NCM',['NCM','Segmento']+[str(y) for y in range(2019,2026)]+['2026 jan-out','2026 estimado','Var 26e/25','Fator sazonal'],rows,[11,28]+[10]*8+[12,11,11],'US$ milhões FOB, importação Brasil. Fonte: Comex Stat/MDIC. 9404.40 só existe a partir de 2022. 2026 estimado = jan-out × fator (ano 2025 / jan-out 2025).')
# 2 origem
rows=[]
for n in NC:
    for y in (2023,2024,2025,2026):
        t=tot(n,y)
        cs=sorted(((c,v) for (a,b,c),v in off.items() if a==n and b==y),key=lambda x:-x[1])[:6]
        for c,v in cs: rows.append([n,SEG[n],y,c,round(v/1e6,2),v/t if t else None])
sheet('2_Origem',['NCM','Segmento','Ano','País','US$ mi','Part %'],rows,[11,28,7,18,10,9],'Top 6 países por NCM e ano. 2026 = jan-out. Fonte: Comex Stat/MDIC.')
# 3/4 imp exp 25x26
for side,nm,col in (('imp','3_Importadores_25x26','imp'),('exp','4_Exportadores_25x26','exp')):
    rows=[]
    for n in NC:
        a=defaultdict(float);names={}
        for nmx,v,w in R25[n][side]: kk=k2(nmx);a[kk]+=v;names.setdefault(kk,nmx)
        b=defaultdict(float);pais={}
        for r in n26:
            if r['ncm']==n: kk=k2(r[col]);b[kk]+=r['fob'];names.setdefault(kk,r[col]);pais[kk]=r['pais']
        pk={k:pais[k] for k in pais}
        reconcile(a,b,names)
        for k in list(b):
            if k not in pais: pais[k]=next((v for kk,v in pk.items() if kk and k and kk.split()[0]==k.split()[0]),'')
        for kk in set(a)|set(b):
            v25=a.get(kk,0)/1e6;v26=b.get(kk,0)*fac[n]/1e6
            if max(v25,v26)<0.15: continue
            row=[n,SEG[n],names[kk],round(v25,2) if kk in a else None,round(v26,2),(v26/v25-1) if v25>0 else None]
            row.append(grp(names[kk]) if side=='imp' else pais.get(kk,''))
            row[-1]=row[-1] or ''
            rows.append(row)
    rows.sort(key=lambda r:(r[0],-(r[4] or 0)))
    sheet(nm,['NCM','Segmento','Empresa','2025 US$ mi','2026 estimado US$ mi','Var %','Tipo' if side=='imp' else 'Origem 2026'],rows,[11,26,48,12,14,9,30],'2025: rankings top-50 do sistema de comércio (importação Brasil, ano completo). 2026: extração importador×exportador jan-out × fator sazonal do NCM. Só empresas ≥ US$ 0,15 mi. Em branco em 2025 = fora do top 50. Nomes casados pelas 2 primeiras palavras relevantes; conferir variações.')
# 6 paraguai mapa
mp=[['Fatex / grupo Corttex (Galassi e Faé)','Industrias Delta S.A. (RUC 80110785-7)','Cobertor, toalha, cama estampada, cama algodão','Exclusiva (100% Fatex)','2025: US$ 49,0 mi (cap. 63) + 0,8 mi (cap. 94). Marcas Corttex, Havan, Bene Casa, Mafratex etc.; fleece chinês via alfândega Campestre'],
['Camesa','Mundo Textil','Toalha algodão (6302.91, 6302.60)','Exclusiva','Camesa trocou China por PY em 2026 no 6302.91. Camesa também compra da Union Win (0,8)'],
['Seth Trade (cliente principal: Burday\'s Têxtil)','BCX Intl','Cama sintética estampada, toalha, cobertor','Exclusiva','Entrou em mai/2026'],
['Altenburg','Hogar Textil','Cama algodão, cama sintética, toalha','Exclusiva','2025: US$ 4,8 mi'],
['Karsten','Alnitak Paraguay','Toalha algodão','Exclusiva','Fábrica em Minga Guazú (2026)'],
['AP Trade','Polaco S.A.','Cama sintética estampada','Exclusiva','2025: US$ 1,8 mi'],
['Rhinos (1,4) e First (0,5)','Casatex','Cama sintética, cobertor, toalha','Quase exclusiva','Rhinos também compra Feiyan e Soft Dreams'],
['Buddemeyer','Manufactura de Pilar','Cama algodão','Quase confirmada','2026: "Manufactura de..." exporta US$ 0,65 mi direto à Buddemeyer; Buddemeyer envia tecido à fábrica. 2025: US$ 1,4 mi ao Brasil'],
['Döhler (provável)','Emhil S.A.','Toalha','A confirmar','Döhler envia tecido para a Emhil; sem exportação ao Brasil nas bases'],
['Altomax','Hoahi (cobertor) e Mandyju (toalha)','Cobertor, toalha','Hoahi exclusiva','Altomax: Hoahi 1,25 + Mandyju 1,25 em jan-out/26'],
['Imperador (varejo)','Imperador Import Export','Cobertor','Própria','Importa da própria empresa no PY'],
['Jolitex 2,1; Manhattan 0,6; Antunes Palmeira; First; Power Trade; Rhinos (11 clientes)','Feiyan Textil','Cobertor','Aberta','Cresceu 108% em 2026'],
['Hiper Têxtil 1,0; Armazém Mateus; Texluz; Rhinos; Manhattan (18 clientes)','Soft Dreams','Cobertor, toalha sintética','Aberta',''],
['Wind; Fonte Boa; Sendas; Hiper Têxtil; Muffato (12 clientes)','Algotex','Toalha algodão','Aberta','Nova em 2026'],
['Altomax 1,25; Hiper Têxtil 0,5; Têxtil Arte (5 clientes)','Mandyju','Toalha algodão','Aberta','2025: 0,7 → jan-out/26: 2,0'],
['Camesa 0,8; Hedrons; Kacyumara','Union Win','Cama algodão estampada/lisa','Aberta',''],
['Hiper Têxtil; Wind; Niazitex; Hartmann; Seth Trade (6 clientes)','Divina Home','Cama estampada, colchas','Aberta','Recebe tecido da Hogar'],
['Mafra Home; FA Maringá; Hartmann; Eurotextil; Iguaçu Home','Fernandez Vazquez Pablo Rafael','Cobertor, colchas','Aberta','Aparece como "Fernandez Vazquez" e "Pablo Rafael"'],
['Antunes Palmeira','Valentin Textil','Cama estampada, colchas','Aberta','2025: 0,8 (cap. 63) + 0,2 (cap. 94)'],
['Lepper; História de Sucesso','Texpar','Colchas, cama','Aberta',''],
['Manhattan','New Matrix','Cobertor','Aberta',''],
['— (sem cliente nos 10 NCMs)','Cortinerías del Paraguay','Cap. 63, provavelmente cortinas (6303)','—','2025: US$ 12,5 mi; fora dos 10 NCMs do estudo'],
['— (sem cliente nos 10 NCMs)','Realy S.A.','Cap. 94 (edredom/travesseiro) e compra fleece','—','2025: US$ 2,1 mi no cap. 94']]
sheet('5_Paraguai_mapa',['Importador/marca no Brasil','Fábrica no Paraguai','Produtos','Exclusiva ou aberta','Observação'],mp,[40,36,40,20,60],'Resumo das relações. Detalhe completo nas abas 5b (matriz 2026), 5c (exportadores 2025) e 5d (contatos). US$ mi. "Provável" = vínculo por envio de insumo, não confirmado.')
# 11 matriz PY 2026
pyx=defaultdict(float)
for r in n26:
    if r['pais']=='PARAGUAI': pyx[(r['exp'],r['imp'],SEG.get(r['ncm'],r['ncm']))]+=r['fob']
tot_e=defaultdict(float)
for (e,i,g),v in pyx.items(): tot_e[e]+=v
rows=[[e,round(tot_e[e]/1e6,2),i,g,round(v/1e6,3)] for (e,i,g),v in pyx.items() if v>=10000]
rows.sort(key=lambda r:(-r[1],r[0],-r[4]))
sheet('5b_PY_matriz_2026',['Fábrica no Paraguai (nome na base)','Total da fábrica jan-out/26 US$ mi','Importador no Brasil','Segmento','US$ mi'],rows,[34,14,48,26,10],'Todas as relações fábrica paraguaia → importador brasileiro na extração jan-out/2026 (≥ US$ 10 mil). Fonte: sistema de inteligência de importação (provável exportador).')
# 12 PY exportadores 2025
def rd(f):
    out=[]
    for ln in open(f):
        p=ln.rstrip('\n').split('\t'); out.append((p[0],int(p[1]),float(p[2]),float(p[3])))
    return out
NOTEX={'XPLAST','PREVEMAX','ENVASES','MEGA PLASTICOS','SUPER SAFETY','TYCOON','SR PRODUCTOS','SARGAS','POLI EMBALAJES','SAN PELLEGRINO','MADERAS','HEIMA','REDE MARCA','LUIS GILBERTO','ITACORDA','ROBUSTEC','METAFLEX'}
rows=[]
for cap,f in (('63','py25/exp63_2025.tsv'),('94','py25/exp94_2025.tsv')):
    for n,fr,v,w in rd(f):
        cls='Fora (embalagem, plástico, móveis, cordas)' if any(x in n for x in NOTEX) else 'Têxtil casa'
        rows.append([cap,n,fr,round(v/1e6,3),round(w/1e3,1),round(v/w,2) if w else None,cls])
sheet('5c_PY_exportadores_2025',['Capítulo','Exportador paraguaio','Embarques','US$ mi','Toneladas','US$/kg','Classificação'],rows,[9,58,10,10,11,9,40],'Exportações do Paraguai ao Brasil em 2025, ano completo, capítulos 63 e 94 (relatório enviado pela Focus). Cap. 63 inclui cortinas, sacos e outros fora dos 10 NCMs.')
# 5d contatos
def py25(m):
    return round(sum(r[3] for r in rows if all(x in r[1].upper() for x in m.split('|'))),2) or None
G='Guia Paraguay Exporta 2022 (MRE/REDIEX)';SEM='Sem contato público encontrado'
BUS='Buscar o RUC no site da DNIT (ruc.dnit.gov.py) e pedir apresentação à REDIEX'
MQ='Lista oficial de maquila (MIC, 2024): res. '
CT=[# fábrica, match, RUC, endereço, tel, email, site, produto, clientes BR, situação, fonte, próximo passo
['Feiyan Textil S.A.','FEIYAN','—','Km 8,5 Acaray, Ciudad del Este (Alto Paraná)','+595 61 575 515','feiyantextil@hotmail.com','—','Cobertor microfibra/flanela (6301.40); ~110 funcionários; tecido de Shaoxing (China)','11+ clientes: Jolitex, Rhinos, Seth Trade, Ciatex, Alpha Sul, Imperador','Aberta (maquila 21/2016)','Guia 2022; MIC (vídeo); ImportGenius','Ligar/e-mail; contato de 2022, confirmar. Administradora: Jimena Ramírez'],
['Soft Dreams S.A.','SOFT DREAMS','—','Km 8 Acaray (Monday), Ruta VII, Ciudad del Este','+595 993 299 891 (Waze, não oficial)','—','—','Cobertor, lençol, banho','15+ clientes: Hiper Têxtil e outros','Aberta (maquila 48/2016)','Waze; La Nación (2016); Correo Comercial',"Ligar; confirmar telefone"],
['Mandyju Paraguay S.A.','MANDYJU','—','Calle 6 Zona Granja, Km 7 Don Bosco, Ciudad del Este; loja Av. San Blas Km 4','+595 61 511 100 / +595 61 511 600 / +595 981 300 330 / +595 985 500 348','comercial@mandyju.com.py','mandyju.com.py (LinkedIn: mandyju-paraguay)','Toalha de algodão, fio, tecido, private label','Altomax e outros; exporta para Brasil, AR, UY, CL','Aberta','Site oficial; Revista Foco (jun/2026)','Contato direto. Diretor comercial: Jimmy Kim. Aliança com Kim\'s Towel; grupo Long Jiang'],
["Kim's Towel S.A.C.I.",'KIM','—','Calle 15 esq. Santiago Leguizamón, Ñemby (Central)','+595 21 951 828; WhatsApp +595 976 339 775','info@kimstowel.com.py','kimstowel.com.py','Toalha 100% algodão paraguaio (linhas Premium, Frapeada, Eco Hogar)','Exporta desde 2019','Aberta','Site oficial; Guia 2022','Contato direto (mesmo grupo da Mandyju)'],
['Divina Home S.A.','DIVINA','—','Av. Tte. Rojas Silva km 3,5 (B° Pablo Rojas) e Av. Monseñor Rodríguez km 5,5, Ciudad del Este','WhatsApp +595 994 152 104 / +595 993 283 613','—','Instagram/TikTok @divinahomepy','Lençol, toalha, edredom, cobertor, travesseiro, linha hotel','Vários','Aberta (maquila 26/2024)','CDE Hot (dez/2025)','WhatsApp. Marca também aparece em embarques da Texpar'],
['Texpar S.A.','TEXPAR','80107600-5 (provável)','Encarnación (Itapúa)','—','—','texparsa.com (fora do ar em dez/2026)','Acolchoado, manta poliéster (marca Divina Home), travesseiro','Vários; também exporta para Argentina','Aberta (maquila 34/2019)','ImportGenius; NBD; Computrabajo','Tentar o site; ligar via DNIT'],
['Valentin Textil S.A.','VALENTIN','—','Capiatá / Ciudad del Este','—','—','—','Cama, travesseiro (cap. 63 e 94)','Vários','Aberta (maquila 13/2024)','Lista maquila MIC','Buscar o RUC na DNIT e pedir apresentação à REDIEX'],
['Fernandez Vazquez Pablo Rafael','FERNANDEZ','—','Benjamin Constant e/ Colón y Montevideo, Asunción','+595 21 444 422','poolfernand@gmail.com','—','Cama/travesseiro (cap. 63 e 94)','Vários pequenos importadores','Aberta','Guia 2022','Ligar/e-mail; contato de 2022, confirmar'],
['Manufactura de Pilar S.A.','PILAR','—','Av. Rca. Argentina 2135 c/ Carios, Asunción; planta em Pilar (Ñeembucú)','+595 21 553 438 / +595 786 232 181 (planta)','—','www.pilar.com.py','Cama de algodão, toalha','Buddemeyer (quase confirmada)','Quase exclusiva','Guia 2022; ZoomInfo','Site e telefone'],
['Textil Toro Blanco S.A.I.C.','TORO BLANCO','—','Av. Rca. Argentina 2154, Asunción','+595 21 553 438 (mesmo da Manufactura de Pilar)','—','—','Têxtil (provável mesmo grupo da Pilar)','—','?','Guia 2022','Perguntar à Pilar'],
['Grupo Salinas / Salinas Textil S.A.C.I.','SALINAS','—','Calle 2 e/ 4 y 5, Fracción Frontera 1, Pedro Juan Caballero','+595 336 273 453','salinas.textil@hotmail.com','—','Têxtil para o lar (US$ 0,24 mi em 2025)','—','? (maquila 17/2017)','Guia 2022','Ligar/e-mail; contato de 2022, confirmar'],
['Cortinerías del Paraguay S.A.','CORTINER','—','Parque Mercosur Km 9,5, Ciudad del Este','+595 61 574 944','cortinerias@cortinerias.com','www.cortinerias.com','Cortinas (fora dos 10 NCMs)','—','? (maquila 23/2008)','Guia 2022','Só se a Focus quiser cortina'],
['Hoahi S.A.','HOAHI','—','Alto Paraná (maquila desde 2013, ISO 9001)','—','—','hoahi.com.py','Cobertor; também meias/malha','Altomax (cobertor)','Exclusiva (Altomax)','ZoomInfo; abc.com.py','Site'],
['Algotex','ALGOTEX','—','—','—','—','—','Toalha de algodão','Vários','Aberta','Não está na lista de maquila nem na web','Buscar o RUC na DNIT; pode ser grafia de outra empresa'],
['Union Win S.A.','UNION','—','—','—','—','—','Toalha/cobertor','Vários','Aberta','Não está na lista de maquila (há Union Business S.A. e Uniontex S.R.L.; vínculo não confirmado)','Buscar o RUC na DNIT'],
['New Matrix S.A.','NEW MATRIX','—','—','—','—','—','Cama/banho','Vários','Aberta (maquila 12/2023)','Lista maquila MIC','Buscar o RUC na DNIT'],
['Imperador','IMPERADOR','—','—','—','—','—','Cobertor','—','?','ImportGenius','Provavelmente não é fábrica: "Imperador" é marca nos embarques da Feiyan e nome de um importador brasileiro'],
['Dreamy International S.A.','DREAMY','—','—','—','—','—','Cap. 63 e 94, ainda pequena (começou em 2023)','—','? (maquila 22/2023)','Lista maquila MIC','A investigar'],
['Industrias Delta','DELTA','80110785-7','Alto Paraná','—','—','—','Cobertor, toalha, cama','Grupo Corttex/Fatex','Exclusiva','Base PY; DNIT','Referência (não vende para terceiros)'],
['Hogar Textil S.A.','HOGAR','80099641-0','Alto Paraná','—','—','—','Cama, toalha','Altenburg','Exclusiva (maquila 01/2018)','Panjiva; DNIT','Referência'],
['Polaco S.A. Import Export','POLACO','—','—','—','—','—','Cama sintética estampada','AP Trade (e Arte e Cazza)','Exclusiva (maquila 14/2020)','Lista maquila MIC','Referência'],
['Casatex S.A.','CASATEX','—','—','—','—','—','Cama sintética, cobertor','Rhinos (quase exclusiva)','Quase exclusiva (maquila 04/2019)','Lista maquila MIC','Buscar o RUC na DNIT'],
['Alnitak (Karsten)','ALNITAK','—','Parque GICAL, Ruta PY02, Minga Guazú (inaugurada 26/mar/2026)','—','—','—','Toalha','Karsten','Exclusiva','America Retail; InfoNegocios','Referência (gerente industrial: Rodrigo Prade)'],
['Realy S.A.','REALY','—','—','—','—','—','Cap. 94 (talvez móveis/colchão)','Solar Móveis (Panjiva)','? (maquila 27/2012)','Lista maquila MIC','Confirmar o produto antes'],
['REDIEX (agência oficial de exportação)','','—','Asunción','+595 21 616 3000','viviana.lima@rediex.gov.py','www.rediex.gov.py','Contato: Viviana Lima, Plataforma Textil y Confecciones','—','Institucional','Guia 2022','Pedir lista atualizada de fábricas de cama/mesa/banho e apresentações'],
['CNIME / MIC (Conselho Nacional da Maquila)','','—','Asunción','—','—','www.mic.gov.py','Lista oficial de maquiladoras (aba seguinte)','—','Institucional','informacionpublica.paraguay.gov.py','Pedir lista atualizada com endereços e contatos (pedido de informação pública)']]
crow=[[c[0],c[2],c[3],c[4],c[5],c[6],c[7],c[8],(py25(c[1]) if c[1] else None),c[9],c[10],c[11]] for c in CT]
CH=['Fábrica','RUC','Endereço / cidade','Telefone','E-mail','Site','Produto','Clientes no Brasil','US$ mi 2025 (cap. 63+94)','Situação','Fonte do contato','Próximo passo']
CW=[34,13,50,30,30,22,34,34,12,16,26,50]
CN='Contatos levantados em fontes públicas (dez/2026). Telefones e e-mails do Guia Paraguay Exporta 2022 podem estar desatualizados. "Aberta" = vende para vários importadores brasileiros. US$ 2025 = soma das grafias no relatório da Focus.'
sheet('5d_PY_contatos',CH,crow,CW,CN)
import json as _j
FALSE={'PARANA TEXTIL S.A.','SAN ANTONIO TEXTIL S.A.','TEXTIL SAN FRANCISCO S.A EMISORA','TEXTIL SOLUTIONS S.A.','UNION BUSINESS S.A.'}
mq=[]
for n,r,m,hit in _j.load(open('pyx/maq.json')):
    hit=[] if n in FALSE else hit
    v=round(sum(x[3] for x in rows if x[1] in hit),2) if hit else None
    mq.append([n,r,m.capitalize() if m else None,'Sim' if hit else 'Não',v])
mq.sort(key=lambda x:-(x[4] or 0))
sheet('5e_PY_maquila_textil',['Empresa (razão social)','Resolução maquila','Mês','Exportou cap. 63/94 ao Brasil em 2025?','US$ mi 2025'],mq,[60,14,12,22,12],'Lista oficial de empresas com programa de maquila aprovado, setor Confecciones y Textiles (MIC/CNIME, pedido de informação pública, dez/2024). Inclui confecção de roupa; só as marcadas "Sim" venderam cama/mesa/banho/cap. 94 ao Brasil em 2025.')

# 7 delta
dl=[['Exportação Delta → Fatex 2025 (dado Brasil)','US$ 49,8 mi','Base Fatex 2025'],
['Cobertor 6301.40','US$ 25,2 mi · 7.732 t · US$ 3,26/kg',''],['Toalha 6302.60','US$ 16,4 mi · 2.541 t · US$ 6,44/kg',''],
['Cama estampada 6302.22 / 6302.21','US$ 3,4 mi / US$ 3,3 mi',''],
['Para a Havan (notificante)','US$ 2,6 mi (cobertor 1,7 + toalha 0,9)','Base Fatex 2025'],
['Marcas nas exportações 2026 (dado PY, jan-out)','Corttex 25,3 · sem marca 15,6 · Havan 5,8 · Bene Casa 1,8 · Home Land 0,9 · Entreposto 0,8 · Pluma de Ganso 0,8 · Mafratex 0,7 · Charm 0,6','Base PY exportação Delta'],
['Fleece importado em nome da Delta 2025','US$ 1,6 mi · 828 t · US$ 1,93/kg','Base PY importação'],
['Fleece sem nome, alfândega Campestre, mesma descrição 2025','US$ 15,2 mi · ~7.100 t · US$ 2,05/kg','Atribuído à Delta por alfândega+descrição+volume'],
['Insumos enviados pela Fatex Brasil','~US$ 0,8-0,9 mi/ano: embalagens, encartes, etiquetas, elásticos, linha','Base PY importação Delta'],
['Valor agregado no cobertor','fleece US$ 2,05/kg → cobertor US$ 3,26/kg (+US$ 1,21/kg)',''],
['Ressalva','Totais da base PY não batem com o Brasil (2025: PY 20 vs BR 50; 2026: PY 54 vs BR ~35). Usar PY para quem/marca/insumo e BR para valores.','']]
sheet('6_Delta_ciclo',['Item','Valor','Fonte / nota'],dl,[52,90,45])
# 8 PY tecidos
rows=[]
for k,lab in (('600192','Fleece 6001.92 (out/24-out/26)'),('5802','Atoalhado 5802 (out/24-out/26)')):
    for side in ('pais','imp','exp'):
        for nmx,v,w in PY[k][side][:20]: rows.append([lab,{'pais':'País','imp':'Importador PY','exp':'Exportador'}[side],nmx,round(v/1e6,3),round(w/1e3,1)])
sheet('7_PY_tecidos',['Tecido','Visão','Nome','US$ mi','Toneladas'],rows,[32,16,55,10,11],'Importação do Paraguai. ~87-92% do valor vem sem nome do importador. Fleece 2025 detalhado: 33,1 mi / 15.700 t; Campestre (Delta) ~7.900 t; portos fluviais (Villeta, Pto Seguro) ~US$ 14 mi, marca "ML" 6,7 mi.')
# 9 grupos
gr=[['Corttex Ind. Com. Imp. Exp.','48.606.503/0001-31','1976','São Paulo/SP','Waltier e Meiri Galassi; Roberto e Maria Regina Faé; administradores (2025): Fábio, Marcelo e Rosana Galassi; Thalita, Thiago e Thomas Faé'],
['Fatex Industrial Com. Imp. Exp.','34.244.135/0001-14 (filiais /0002 Três Lagoas, /0005 Itajaí)','2019','São Paulo/SP','Mesmos 10 sócios/administradores da Corttex'],
['Fatex Ind. Com. Imp. Exp. (antiga)','07.280.722/0001-96','2005','Três Lagoas/MS','Holdings Galassi, Faé, Furlan, Enzo, MM'],
['Seth Trade Imp. Exp.','13.474.619/0002-60','—','Itajaí/SC','Trading conta e ordem. 2025: US$ 37 mi, 63% para Burday\'s'],
['Burday\'s Têxtil e Modas','54.508.031/0009-34','2012','Itajaí/SC','Adm. Ahmad Ali Ahmad Yassin; sócia Syadrub Participações. 2025 via Seth: malha 11,8, tecido sintético 8,5, colchas 1,1 (US$ mi)'],
['JBG Sourcing','—','—','—','Exporta pela Mallana Asia (Singapura), importa pela Wind Importação']]
sheet('8_Grupos_societarios',['Empresa','CNPJ','Abertura','Sede','Sócios / observação'],gr,[34,40,9,16,100],'Fonte: Receita Federal via BrasilAPI; bases de importação (campo notificante).')
fx=[['Cama, mesa e banho (6301/6302/9404)',63.5,'Delta (PY) 49,8; agentes Ningbo (Youxing, Youjin, Jianhao)'],
['Tapetes (5702/5703/5705)',7.8,'Jiangsu Smart, Changshu Yingwei, Mac Carpet (Egito), Índia'],
['Malha 6001 (pelúcia/fleece)',2.6,'Nantong Darun, Changshu Qinda'],['Tecido sintético 5407',1.2,'Laimei, Zhejiang Tongkun'],['Pijama 6108',0.9,'Jiande Yiwang'],
['Fábricas de colcha por trás dos agentes de Ningbo','—','Pujiang Changwei (~4,5), Pujiang Shengmei (~2,2), Pujiang Yajia (~1,6), Pujiang Fumeijia (~0,8)']]
sheet('9_Fatex_2025',['Linha','US$ mi 2025','Fornecedores / fabricantes'],fx,[48,12,100],'Base detalhada Fatex 2025 (jan-nov completos; dez parcial).')
src=[['Comex Stat/MDIC','Importação oficial por NCM e país, 2019-2026 (jan-out)','api-comexstat.mdic.gov.br'],
['Sistema de inteligência de importação','Rankings 2025 por NCM; extração importador×exportador jan-out/2026; bases detalhadas Fatex, Seth Trade, Delta (PY)','Arquivos enviados pelo usuário'],
['Base Paraguai','Importação/exportação Delta 2025-26; fleece 6001.92 e atoalhado 5802 (out/24-out/26; fleece 2025 detalhado)','Arquivos enviados pelo usuário'],
['Receita Federal','Sócios e CNPJ','brasilapi.com.br'],['IBGE','PIA-Produto, PIM-PF, IPCA, CEMPRE','sidra.ibge.gov.br'],
['Feiras','Expositores Heimtextil 2027, Canton Fair, Intertextile','Sites oficiais'],
['Ressalvas','2026 = jan-out; cobertura da extração 2026: 84-98% por NCM (6302.21 84%, 6302.31 92%); registros PY sem nome do importador (87-92%); casamento de nomes aproximado','']]
sheet('10_Fontes',['Fonte','O que foi usado','Onde'],src,[34,100,40])
ws=wb['Sheet'];ws.title='0_LEIA-ME'
txt=['Planilha-mestre — Importação de cama, mesa e banho (Focus)','',
'Abas:','1_Mercado_NCM — tamanho por segmento 2019-2026','2_Origem — países por NCM e ano','3_Importadores_25x26 — quem compra, 2025 x 2026','4_Exportadores_25x26 — quem vende, 2025 x 2026','5_Paraguai_mapa — marca brasileira → fábrica paraguaia','5b_PY_matriz_2026 — todas as relações fábrica PY → importador BR (jan-out/26)','5c_PY_exportadores_2025 — exportadores PY ao Brasil 2025, cap. 63 e 94','5d_PY_contatos — contatos das fábricas paraguaias','5e_PY_maquila_textil — lista oficial de maquiladoras têxteis (MIC)','6_Delta_ciclo — caso Delta/Fatex/Corttex','7_PY_tecidos — fleece e atoalhado importados pelo Paraguai','8_Grupos_societarios — CNPJs e sócios','9_Fatex_2025 — linhas e fabricantes da Fatex','10_Fontes — fontes e ressalvas','',
'Planilhas de apoio já existentes: Heimtextil_2027_expositores.xlsx, Canton_Fair_expositores_x_Brasil.xlsx, Feiras_tecidos_expositores.xlsx, Importadores_x_Exportadores_2026.xlsx, Base_cotacao_fornecedores_2025.xlsx']
for i,t in enumerate(txt,1): ws.cell(i,1,t).font=Font(bold=(i==1),size=13 if i==1 else 11)
ws.column_dimensions['A'].width=110
wb.save('/home/user/michel-os/heimtextil-2027/Planilha_mestre_mercado_CMB.xlsx')
wb2=openpyxl.Workbook();wb2.remove(wb2.active)
_wb=wb;wb=wb2
sheet('Contatos_PY',CH,crow,CW,CN)
wb=_wb
wb2.save('/home/user/michel-os/heimtextil-2027/Contatos_fabricas_Paraguai.xlsx')
print('ok',{n:round(fac[n],2) for n in NC})
