"""Linha de comando.

  python -m chassidut secoes "Toldot Yaakov Yosef"
  python -m chassidut baixar "Toldot Yaakov Yosef"
  python -m chassidut traduzir "Toldot Yaakov Yosef, Introduction" --ate 10
  python -m chassidut lote     "Toldot Yaakov Yosef, Bereshit"      # 50% mais barato
  python -m chassidut coletar  "Toldot Yaakov Yosef, Bereshit"
  python -m chassidut html     "Toldot Yaakov Yosef, Introduction"
"""
import argparse
from pathlib import Path

from . import render, sefaria, traduzir


def main():
    ap = argparse.ArgumentParser(prog="chassidut", description="Tradutor bilíngue de Chassidut")
    sub = ap.add_subparsers(dest="cmd", required=True)
    s = sub.add_parser("secoes", help="lista as seções de um livro")
    s.add_argument("livro")
    b = sub.add_parser("baixar", help="baixa o livro inteiro do Sefaria (texto + fontes)")
    b.add_argument("livro")
    for nome, ajuda in [("traduzir", "traduz agora"), ("lote", "envia para a Batch API"),
                        ("coletar", "busca resultado do lote"), ("html", "gera o HTML")]:
        p = sub.add_parser(nome, help=ajuda)
        p.add_argument("ref", help='ex.: "Toldot Yaakov Yosef, Introduction"')
        p.add_argument("--de", type=int, default=1)
        p.add_argument("--ate", type=int)
        p.add_argument("--modelo", default=traduzir.MODELO)
        p.add_argument("--esforco", default="medium", choices=["low", "medium", "high", "xhigh", "max"])
    a = ap.parse_args()

    if a.cmd == "secoes":
        for c in sefaria.indice(a.livro):
            print(f"{c['ref']:55} {c['he']:30} {c['paragrafos']} §")
        return
    if a.cmd == "baixar":
        secs = sefaria.indice(a.livro)
        for c in secs:
            doc = traduzir.carregar(c["ref"])
            print(f"{c['ref']}: {len(doc['paragrafos'])} §")
        print(f"{len(secs)} seções salvas em {traduzir.SAIDA}")
        return
    if a.cmd == "traduzir":
        traduzir.traduzir(a.ref, a.de, a.ate, a.modelo, a.esforco)
    elif a.cmd == "lote":
        lid = traduzir.enviar_lote(a.ref, a.de, a.ate, a.modelo, a.esforco)
        print(f"lote enviado: {lid}" if lid else "nada a traduzir")
        return
    elif a.cmd == "coletar":
        if not traduzir.coletar_lote(a.ref):
            print("ainda processando; tente mais tarde")
    doc = traduzir.carregar(a.ref)
    out = traduzir._arquivo(a.ref).with_suffix(".html")
    out.write_text(render.html_secao(doc, a.de, a.ate), "utf-8")
    print(f"HTML: {out}")
