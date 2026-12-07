"""Gera HTML bilíngue: português à esquerda, hebraico à direita, notas e fontes."""
import html
import re

from .sefaria import url_ref

CSS = """
body{font-family:Georgia,'Times New Roman',serif;max-width:1150px;margin:2rem auto;padding:0 1rem;color:#1c1c1c;background:#fdfcf8;line-height:1.6}
header{border-bottom:2px solid #333;margin-bottom:1.5rem}
h1{margin:.2rem 0;font-size:1.6rem} h1 .he{font-family:'Frank Ruhl Libre','SBL Hebrew','Times New Roman',serif;float:right}
.meta{font-size:.85rem;color:#555}
.par{display:grid;grid-template-columns:1fr 1fr;gap:2rem;padding:1rem 0;border-bottom:1px solid #ddd;page-break-inside:avoid}
.pt{font-size:1rem} .pt b{font-weight:700}
.he{direction:rtl;text-align:right;font-family:'Frank Ruhl Libre','SBL Hebrew','Times New Roman',serif;font-size:1.25rem;line-height:1.8}
.num{color:#8a6d3b;font-weight:bold;font-size:.8rem;margin-right:.4rem}
.notas{grid-column:1/-1;font-size:.85rem;color:#333;background:#f4f1e8;border-left:3px solid #8a6d3b;padding:.4rem .8rem}
.notas ol{margin:.2rem 0;padding-left:1.2rem}
.fontes{font-size:.78rem;color:#666;margin-top:.3rem}
.fontes a{color:#2b5797;text-decoration:none;margin-right:.6rem}
.pend{color:#999;font-style:italic}
@media(max-width:700px){.par{grid-template-columns:1fr}}
@media print{body{background:#fff}.fontes a{color:#000}}
"""


def _md(s: str) -> str:
    s = html.escape(s)
    s = re.sub(r"\*\*(.+?)\*\*", r"<b>\1</b>", s, flags=re.S)
    s = re.sub(r"(?<![\w])_(.+?)_(?![\w])", r"<i>\1</i>", s)
    return s


def html_secao(doc: dict, de: int = 1, ate: int | None = None, so_traduzidos=True) -> str:
    linhas = []
    for p in doc["paragrafos"]:
        if p["n"] < de or (ate and p["n"] > ate) or (so_traduzidos and not p["pt"]):
            continue
        pt = _md(p["pt"]) if p["pt"] else '<span class="pend">(ainda não traduzido)</span>'
        a = lambda r, u: f'<a href="{html.escape(u)}">{html.escape(r)}</a>'
        citadas = "".join(a(r, url_ref(r)) for r in p.get("fontes_citadas", []))
        coment = "".join(a(f["ref"], f["url"]) for f in p.get("fontes_sefaria", []) if f["tipo"] == "comentário")
        ligadas = "".join(a(f["ref"], f["url"]) for f in p.get("fontes_sefaria", []) if f["tipo"] == "fonte")
        fontes_html = a("↗ original no Sefaria", url_ref(f"{doc['ref']} {p['n']}"))
        if citadas:
            fontes_html += f"<br>Citadas no texto: {citadas}"
        if coment:
            fontes_html += f"<br>Comentários sobre o trecho: {coment}"
        if ligadas:
            fontes_html += f"<br><small>Ligações automáticas do Sefaria (conferir): {ligadas}</small>"
        notas = ""
        if p.get("notas"):
            notas = "<ol>" + "".join(f"<li>{_md(n)}</li>" for n in p["notas"]) + "</ol>"
        linhas.append(
            f'<section class="par" id="p{p["n"]}">'
            f'<div class="pt"><span class="num">{p["n"]}</span>{pt}</div>'
            f'<div class="he">{html.escape(p["he"])}</div>'
            f'<div class="notas">{notas}<div class="fontes">{fontes_html}</div></div>'
            f"</section>")
    return f"""<!DOCTYPE html>
<html lang="pt-BR"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>{html.escape(doc['ref'])} — tradução</title><style>{CSS}</style></head>
<body><header>
<h1>{html.escape(doc['ref'])} <span class="he">{html.escape(doc['he_ref'])}</span></h1>
<p class="meta">Texto hebraico: Sefaria — {html.escape(doc['edicao'])}
(<a href="{html.escape(doc['fonte_edicao'])}">fonte</a>, licença {html.escape(doc['licenca'])}).
Tradução em <b>negrito</b> = literal; texto normal = explicação acrescentada.
<a href="{html.escape(doc['url'])}">Ver no Sefaria</a>.</p>
</header>
{''.join(linhas)}
</body></html>"""
