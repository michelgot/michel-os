"""Busca texto hebraico e fontes ligadas no Sefaria (com cache em disco)."""
import json
import re
from pathlib import Path
from urllib.parse import quote

import requests

API = "https://www.sefaria.org/api"
CACHE = Path(__file__).resolve().parent.parent / "cache"

# Categorias de links do Sefaria que valem como "fonte citada" ou "comentário".
FONTE_CATS = {"Tanakh", "Talmud", "Midrash", "Kabbalah", "Halakhah", "Mishnah",
              "Tosefta", "Chasidut", "Musar", "Jewish Thought", "Liturgy"}


def _get(url: str, cache_name: str):
    CACHE.mkdir(exist_ok=True)
    f = CACHE / (re.sub(r"[^\w.-]+", "_", cache_name) + ".json")
    if f.exists():
        return json.loads(f.read_text("utf-8"))
    r = requests.get(url, timeout=60)
    r.raise_for_status()
    data = r.json()
    f.write_text(json.dumps(data, ensure_ascii=False), "utf-8")
    return data


def url_ref(ref: str) -> str:
    return "https://www.sefaria.org/" + quote(ref.replace(" ", "_"), safe="_,.:'-")


def limpar(html: str) -> str:
    """Remove tags HTML e notas de rodapé do Sefaria; mantém o texto."""
    html = re.sub(r"<sup[^>]*>.*?</sup>\s*<i class=\"footnote\">.*?</i>", "", html, flags=re.S)
    html = re.sub(r"<[^>]+>", "", html)
    return re.sub(r"\s+", " ", html).strip()


def indice(livro: str) -> list[dict]:
    """Lista as seções (ex.: Introdução, Bereshit...) com nº de parágrafos."""
    shape = _get(f"{API}/shape/{quote(livro)}", f"shape_{livro}")
    caps = shape[0].get("chapters", [])
    return [{"ref": c["title"], "he": c["heTitle"], "paragrafos": c["chapters"]}
            for c in caps if isinstance(c, dict)]


def texto(ref: str, versao: str = "hebrew") -> dict:
    """Retorna {'ref', 'he_ref', 'versao', 'fonte_versao', 'paragrafos': [str]}."""
    d = _get(f"{API}/v3/texts/{quote(ref)}?version={versao}", f"txt_{ref}_{versao}")
    v = d["versions"][0]
    t = v["text"]
    if t and isinstance(t[0], list):  # textos com profundidade 2: achata
        t = [p for sec in t for p in sec]
    return {
        "ref": d.get("ref", ref),
        "he_ref": d.get("heRef", ""),
        "versao": v.get("versionTitle", ""),
        "fonte_versao": v.get("versionSource", ""),
        "licenca": v.get("license", ""),
        "paragrafos": [limpar(p) for p in t],
    }


def links(ref: str, livro: str = "") -> dict[int, list[dict]]:
    """Fontes ligadas a cada parágrafo: {n: [{'ref','he','cat','tipo','url'}]}."""
    d = _get(f"{API}/links/{quote(ref)}?with_text=0", f"links_{ref}")
    out: dict[int, list[dict]] = {}
    for x in d:
        m = re.search(r"(\d+)(?:-\d+)?$", x.get("anchorRef", ""))
        if not m:
            continue
        # comentário = obra escrita SOBRE este livro (ex.: "X on Toldot Yaakov Yosef")
        coment = bool(livro) and f" on {livro}" in x["ref"]
        if x.get("category") not in FONTE_CATS and not coment:
            continue
        item = {"ref": x["ref"], "he": x.get("sourceHeRef", ""), "cat": x.get("category"),
                "tipo": "comentário" if coment else "fonte",
                "url": url_ref(x["ref"])}
        lst = out.setdefault(int(m.group(1)), [])
        if item["ref"] not in {i["ref"] for i in lst}:
            lst.append(item)
    return out


def trecho(ref: str, max_chars: int = 1200) -> str:
    """Texto curto de um comentário (prefere inglês, senão hebraico) para dar contexto."""
    for versao in ("english", "hebrew"):
        try:
            t = texto(ref, versao)["paragrafos"]
        except (requests.HTTPError, KeyError, IndexError):
            continue
        s = " ".join(p for p in t if isinstance(p, str))
        if s:
            return s[:max_chars]
    return ""
