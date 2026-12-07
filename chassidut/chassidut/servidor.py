"""API HTTP opcional:  uvicorn chassidut.servidor:app --reload

GET /secoes?livro=Toldot Yaakov Yosef
GET /traducao?ref=Toldot Yaakov Yosef, Introduction&de=1&ate=10          -> JSON
GET /ler?ref=Toldot Yaakov Yosef, Introduction                           -> HTML bilíngue
POST /traduzir?ref=...&de=1&ate=10   (traduz o que faltar; usa a API do Claude)
"""
from fastapi import FastAPI
from fastapi.responses import HTMLResponse

from . import render, sefaria, traduzir

app = FastAPI(title="Chassidut bilíngue")


@app.get("/secoes")
def secoes(livro: str):
    return sefaria.indice(livro)


@app.get("/traducao")
def traducao(ref: str, de: int = 1, ate: int | None = None):
    doc = traduzir.carregar(ref)
    doc["paragrafos"] = [p for p in doc["paragrafos"] if p["n"] >= de and (not ate or p["n"] <= ate)]
    return doc


@app.get("/ler", response_class=HTMLResponse)
def ler(ref: str, de: int = 1, ate: int | None = None):
    return render.html_secao(traduzir.carregar(ref), de, ate, so_traduzidos=False)


@app.post("/traduzir")
def traduzir_(ref: str, de: int = 1, ate: int | None = None, esforco: str = "medium"):
    doc = traduzir.traduzir(ref, de, ate, esforco=esforco, log=lambda *_: None)
    return {"traduzidos": sum(1 for p in doc["paragrafos"] if p["pt"]),
            "total": len(doc["paragrafos"])}
