"""Tradução com a API do Claude, econômica em tokens.

Economia:
- Cada parágrafo é traduzido UMA vez e salvo em saida/<livro>/<seção>.json.
  Rodar de novo só traduz o que falta (pode parar e continuar quando quiser).
- Vários parágrafos por chamada; o modelo devolve só a tradução (não repete o hebraico).
- Prompt fixo marcado para cache.
- Modo --lote usa a Batch API (50% mais barato, resultado em até 24h, normalmente <1h).
"""
import json
import re
from pathlib import Path

import anthropic
from anthropic.types.message_create_params import MessageCreateParamsNonStreaming
from anthropic.types.messages.batch_create_params import Request

from . import sefaria
from .prompt import ESQUEMA, SISTEMA, mensagem

SAIDA = Path(__file__).resolve().parent.parent / "saida"
MODELO = "claude-opus-5-5"
MAX_CHARS_POR_CHAMADA = 6000  # ~ hebraico por requisição


def _arquivo(ref: str) -> Path:
    livro = ref.split(",")[0].strip()
    return SAIDA / re.sub(r"\W+", "_", livro) / (re.sub(r"\W+", "_", ref) + ".json")


def carregar(ref: str) -> dict:
    """Junta texto do Sefaria + fontes + traduções já feitas."""
    f = _arquivo(ref)
    if f.exists():
        return json.loads(f.read_text("utf-8"))
    livro = ref.split(",")[0].strip()
    t = sefaria.texto(ref)
    lk = sefaria.links(ref, livro)
    doc = {
        "ref": t["ref"], "he_ref": t["he_ref"], "livro": livro,
        "edicao": t["versao"], "fonte_edicao": t["fonte_versao"], "licenca": t["licenca"],
        "url": sefaria.url_ref(t["ref"]),
        "paragrafos": [
            {"n": i, "he": p, "pt": None, "notas": [], "fontes_citadas": [],
             "fontes_sefaria": lk.get(i, [])}
            for i, p in enumerate(t["paragrafos"], 1)
        ],
    }
    salvar(doc)
    return doc


def salvar(doc: dict) -> None:
    f = _arquivo(doc["ref"])
    f.parent.mkdir(parents=True, exist_ok=True)
    f.write_text(json.dumps(doc, ensure_ascii=False, indent=1), "utf-8")


def _blocos(doc: dict, de: int, ate: int | None):
    """Agrupa parágrafos ainda não traduzidos em blocos de ~MAX_CHARS_POR_CHAMADA."""
    bloco, tam = [], 0
    for p in doc["paragrafos"]:
        if p["pt"] or p["n"] < de or (ate and p["n"] > ate) or not p["he"]:
            continue
        if bloco and tam + len(p["he"]) > MAX_CHARS_POR_CHAMADA:
            yield bloco
            bloco, tam = [], 0
        bloco.append(p)
        tam += len(p["he"])
    if bloco:
        yield bloco


def _comentarios(bloco) -> str:
    linhas = []
    for p in bloco:
        for f in p["fontes_sefaria"]:
            if f["tipo"] == "comentário":
                txt = sefaria.trecho(f["ref"])
                if txt:
                    linhas.append(f"[{p['n']}] {f['ref']}: {txt}")
    return "\n".join(linhas)


def _params(doc, bloco, modelo, esforco) -> dict:
    return dict(
        model=modelo,
        max_tokens=32000,
        system=[{"type": "text", "text": SISTEMA, "cache_control": {"type": "ephemeral"}}],
        output_config={"effort": esforco, "format": {"type": "json_schema", "schema": ESQUEMA}},
        messages=[{"role": "user", "content": mensagem(
            doc["he_ref"], doc["ref"], [(p["n"], p["he"]) for p in bloco], _comentarios(bloco))}],
    )


def _aplicar(doc: dict, texto_json: str) -> int:
    por_n = {p["n"]: p for p in doc["paragrafos"]}
    feitos = 0
    for r in json.loads(texto_json)["paragrafos"]:
        p = por_n.get(r["n"])
        if p is not None:
            p.update(pt=r["pt"], notas=r["notas"], fontes_citadas=r["fontes_citadas"])
            feitos += 1
    return feitos


def traduzir(ref: str, de: int = 1, ate: int | None = None,
             modelo: str = MODELO, esforco: str = "medium", log=print) -> dict:
    """Traduz agora (síncrono). Salva após cada bloco."""
    client = anthropic.Anthropic()
    doc = carregar(ref)
    total_in = total_out = 0
    for bloco in _blocos(doc, de, ate):
        log(f"  traduzindo §{bloco[0]['n']}–{bloco[-1]['n']}…")
        with client.beta.messages.stream(
            **_params(doc, bloco, modelo, esforco),
            betas=["server-side-fallback-2026-07-01"],
            fallbacks="default",  # se o modelo recusar, outro modelo continua
        ) as s:
            msg = s.get_final_message()
        if msg.stop_reason == "refusal":
            log(f"  ! recusado em §{bloco[0]['n']}; pulando")
            continue
        if msg.stop_reason == "max_tokens":
            log("  ! resposta cortada; diminua MAX_CHARS_POR_CHAMADA")
            continue
        texto = next(b.text for b in msg.content if b.type == "text")
        _aplicar(doc, texto)
        salvar(doc)
        u = msg.usage
        total_in += u.input_tokens + (u.cache_read_input_tokens or 0)
        total_out += u.output_tokens
    log(f"  tokens: entrada {total_in}, saída {total_out}")
    return doc


# ---------- Modo lote (Batch API, metade do preço) ----------

def enviar_lote(ref: str, de: int = 1, ate: int | None = None,
                modelo: str = MODELO, esforco: str = "medium") -> str | None:
    client = anthropic.Anthropic()
    doc = carregar(ref)
    reqs = [Request(custom_id=f"p{b[0]['n']}-{b[-1]['n']}",
                    params=MessageCreateParamsNonStreaming(**_params(doc, b, modelo, esforco)))
            for b in _blocos(doc, de, ate)]
    if not reqs:
        return None
    lote = client.messages.batches.create(requests=reqs)
    doc.setdefault("lotes", []).append(lote.id)
    salvar(doc)
    return lote.id


def coletar_lote(ref: str, log=print) -> bool:
    """Busca resultados dos lotes pendentes. Retorna True se todos terminaram."""
    client = anthropic.Anthropic()
    doc = carregar(ref)
    pendentes = []
    for lid in doc.get("lotes", []):
        lote = client.messages.batches.retrieve(lid)
        if lote.processing_status != "ended":
            log(f"  lote {lid}: {lote.processing_status}")
            pendentes.append(lid)
            continue
        for r in client.messages.batches.results(lid):
            if r.result.type == "succeeded" and r.result.message.stop_reason == "end_turn":
                texto = next(b.text for b in r.result.message.content if b.type == "text")
                _aplicar(doc, texto)
            else:
                log(f"  {r.custom_id}: falhou ({r.result.type}); rode de novo para refazer")
    doc["lotes"] = pendentes
    salvar(doc)
    return not pendentes
