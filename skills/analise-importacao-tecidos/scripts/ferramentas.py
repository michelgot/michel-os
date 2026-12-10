"""Ferramentas para análise de importação de tecidos (bases de DI linha a linha).

Uso como biblioteca:
    import sys; sys.path.insert(0, '<skill>/scripts'); from ferramentas import *
    b = carregar_base('base.xlsx')          # padroniza colunas: ano, mes, emp, fob, kg, q, gr, la, mt
    b['qm'] = metros(b)
    r, D = decompor_mix(b[b.emp == 'FOCUS'], chave='artigo', ano0=2025, ano1=2026)
    cobertura(b, nome='nome')                # tabela por empresa/ano

Uso como linha de comando (consulta "prova dos 9"):
    python3 -I ferramentas.py consulta base.xlsx --empresa ADAR --ano 2026 --ate-mes 10 --texto OXFORD
"""
import re, sys, argparse
import numpy as np, pandas as pd

COLS = {'fob': 'Valor FOB Total (Soma)', 'kg': 'Peso Líquido (Soma)', 'q': 'Quantidade importada (Soma)',
        'gr': 'GRAMATURA', 'la': 'LARGURA', 'frete': 'Valor Frete Total (Soma)'}

def ler_gramatura(txt):
    """g/m² escrito na descrição: '340.00 G/M2', '120G/M²', '170 GSM'. Ignora decimais (não pega '00')."""
    t = pd.Series(txt).fillna('').astype(str).str.upper()
    g = t.str.extract(r'(\d{2,4})(?:[.,]\d+)?\s*(?:GR?S?\s*/\s*M(?:2|²|Ý)|GSM)\b')[0]
    g = pd.to_numeric(g, errors='coerce')
    return g.where(g.between(10, 1500))

def ler_largura(txt):
    """Largura em metros: 'LARGURA 1,50', '1.50M', '2.80 MTS', '150 CM'."""
    t = pd.Series(txt).fillna('').astype(str).str.upper()
    a = t.str.extract(r'LARGURA[^0-9]{0,30}(\d[.,]\d{1,2})')[0]
    b = t.str.extract(r'(?<![\d.,])([1-3][.,]\d{1,2})\s?(?:M|MT|MTS|METROS?)\b')[0]
    c = pd.to_numeric(t.str.extract(r'(?<![\d.,])(1[2-9]\d|2\d\d|3[0-2]\d)\s?CM\b')[0], errors='coerce') / 100
    v = pd.to_numeric(a.fillna(b).str.replace(',', '.'), errors='coerce').fillna(c)
    return v.where(v.between(0.5, 3.5))

def carregar_base(caminho, aba=0):
    b = pd.read_excel(caminho, sheet_name=aba) if str(caminho).lower().endswith(('xlsx', 'xls', 'xlsm')) else pd.read_csv(caminho)
    for c, s in COLS.items():
        b[c] = pd.to_numeric(b[s], errors='coerce') if s in b else np.nan
    am = pd.to_numeric(b['Ano/Mês da Operação'], errors='coerce')
    b['ano'], b['mes'] = am // 100, am % 100
    b['emp'] = b['Provável Importador'].fillna('?').astype(str).str.upper().str.strip()
    txt = b.get('Palavras-chave', pd.Series('', index=b.index)).fillna('').astype(str)
    b['gr'] = b.gr.where(b.gr > 0).fillna(ler_gramatura(txt).set_axis(b.index))
    b['la'] = b.la.where(b.la > 0).fillna(ler_largura(txt).set_axis(b.index))
    b['mt'] = b['Un. de medida'].astype(str).str.upper().str.startswith('METRO')
    return b

def metros(b):
    """Metros por linha: quantidade se em metro; senão kg*1000/(g/m² * largura); NaN se faltar dado."""
    conv = b.kg * 1000 / (b.gr * b.la)
    return pd.Series(np.where(b.mt, b.q, conv), index=b.index)

def decompor_mix(f, chave='artigo', ano0=2025, ano1=2026, vol='qm'):
    """Variação do preço médio = efeito mix × efeito mesmo artigo. f precisa de ano, fob, <vol>, <chave>."""
    G = f.groupby([chave, 'ano']).agg(fob=('fob', 'sum'), q=(vol, 'sum')).unstack('ano').fillna(0)
    q0, q1, v0, v1 = G['q'][ano0], G['q'][ano1], G['fob'][ano0], G['fob'][ano1]
    P0, P1 = v0.sum() / q0.sum(), v1.sum() / q1.sum()
    p0, p1 = v0 / q0.replace(0, np.nan), v1 / q1.replace(0, np.nan)
    both = (q0 > 0) & (q1 > 0) & (p1 / p0).between(1 / 3, 3)
    idx = v1[both].sum() / (q1[both] * p0[both]).sum()
    ref = p0.where(both | (q1 == 0), p1 / idx)
    Pmix = (q1 * ref).sum() / q1.sum()
    contrib = (q1 / q1.sum() - q0 / q0.sum()) * (ref.fillna(p0) - P0)
    r = dict(preco_medio_0=P0, preco_medio_1=P1, variacao_media=P1 / P0 - 1, efeito_mix=Pmix / P0 - 1,
             efeito_mesmo_artigo=P1 / Pmix - 1, cobertura_valor_comum=v1[both].sum() / v1.sum())
    D = pd.DataFrame({'vol0': q0, 'vol1': q1, 'preco0': p0, 'preco1': p1, 'contrib_mix': contrib}).sort_values('contrib_mix')
    return r, D

def cobertura(b, nome='nome'):
    """Por empresa e ano: linhas, US$, % com nome, % fora das comparações em metros (sem g/m², largura ou qtd)."""
    x = b.copy()
    tem_nome = x[nome].notna() if nome in x else pd.Series(False, index=x.index)
    sem_qtd = ~(x.q > 0)
    sem_ficha = ~sem_qtd & (x.gr.isna() | x.la.isna()) & ~x.mt
    sem_ficha |= ~sem_qtd & x.mt & (x.gr.isna() | x.la.isna())
    x['_nome'], x['_fora'] = tem_nome, sem_qtd | sem_ficha
    g = x.groupby(['emp', 'ano'])
    out = pd.DataFrame({'linhas': g.size(), 'us_mi': g.fob.sum() / 1e6,
                        'linhas_com_nome': g._nome.sum(),
                        'pct_us_com_nome': g.apply(lambda d: d.fob[d._nome].sum() / d.fob.sum()),
                        'us_mi_fora_comparacoes': g.apply(lambda d: d.fob[d._fora].sum() / 1e6)})
    return out.round(3)

def consulta(b, empresa=None, ano=None, ate_mes=None, ncm=None, texto=None, por=None):
    x = b
    if empresa: x = x[x.emp.str.contains(empresa.upper(), regex=False)]
    if ano: x = x[x.ano == ano]
    if ate_mes: x = x[x.mes <= ate_mes]
    if ncm: x = x[x['NCM'].astype(str).str.replace(r'\D', '', regex=True).str.startswith(ncm.replace('.', ''))]
    if texto:
        t = (x.get('Palavras-chave', '').fillna('').astype(str) + ' ' + x.get('PRODUTO CONC', '').fillna('').astype(str) + ' ' + x['Provável Exportador'].fillna('').astype(str)).str.upper()
        x = x[t.str.contains(texto.upper(), regex=False)]
    x = x.assign(qm=metros(x))
    tot = dict(linhas=len(x), us_fob=x.fob.sum(), metros=x.qm.sum(), us_por_m=x.fob.sum() / x.qm.sum() if x.qm.sum() else np.nan, kg=x.kg.sum())
    if por:
        res = x.groupby(por).agg(linhas=('fob', 'size'), us_fob=('fob', 'sum'), metros=('qm', 'sum'), kg=('kg', 'sum'))
        res['us_por_m'] = res.us_fob / res.metros
        return tot, res.sort_values('us_fob', ascending=False), x
    return tot, None, x

if __name__ == '__main__':
    ap = argparse.ArgumentParser(); sp = ap.add_subparsers(dest='cmd', required=True)
    c = sp.add_parser('consulta'); c.add_argument('base'); c.add_argument('--empresa'); c.add_argument('--ano', type=int)
    c.add_argument('--ate-mes', type=int); c.add_argument('--ncm'); c.add_argument('--texto'); c.add_argument('--por')
    c.add_argument('--saida', help='xlsx com as linhas encontradas')
    a = ap.parse_args()
    b = carregar_base(a.base)
    tot, res, x = consulta(b, a.empresa, a.ano, a.ate_mes, a.ncm, a.texto, a.por)
    print({k: round(v, 3) if isinstance(v, float) else v for k, v in tot.items()})
    if res is not None: print(res.head(30).round(3).to_string())
    if a.saida: x.to_excel(a.saida, index=False); print('linhas salvas em', a.saida)
