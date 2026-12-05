"""Decide whether two differently-worded listings are the same product.

Store titles differ in word order, colour names and marketing words, but a 256GB phone
is not a 512GB phone and a "Pro" is not a "Pro Max". The check is deliberately strict
on things that change the price (model codes, capacity, size, generation, variant) and
lenient on things that do not (colour, "official", "free shipping").
"""
from __future__ import annotations

import re

VARIANTS = {"pro", "max", "ultra", "plus", "mini", "air", "lite", "fe", "se", "slim", "edge"}
_VARIANT_ALIASES = {"프로": "pro", "맥스": "max", "울트라": "ultra", "플러스": "plus", "미니": "mini",
                    "에어": "air", "라이트": "lite", "슬림": "slim", "엣지": "edge"}
NOISE = {"official", "genuine", "new", "free", "shipping", "sale", "deal", "edition", "version",
         "black", "white", "silver", "gray", "grey", "blue", "green", "pink", "gold", "graphite",
         "navy", "titanium", "midnight", "starlight", "wifi", "wi-fi", "정품", "무료배송", "자급제",
         "블랙", "화이트", "실버", "그레이", "블루", "그린", "핑크", "골드", "네이비"}
_SPEC = re.compile(r"(\d+(?:\.\d+)?)\s*(tb|gb|mb|inch|in|\"|mm|cm|ml|l|kg|g|w|mah|hz|ct|count|매|형|인치)\b", re.I)
_CODE = re.compile(r"\b(?=[a-z0-9-]*\d)(?=[a-z0-9-]*[a-z])[a-z0-9]+(?:-[a-z0-9]+)+\b|\b[a-z]{1,4}\d{2,}[a-z0-9]*\b", re.I)
_WORD = re.compile(r"[a-z0-9가-힣]+", re.I)

_UNIT_ALIASES = {"in": "inch", '"': "inch", "인치": "inch", "형": "inch", "count": "ct", "매": "ct"}


def _norm(text: str) -> str:
    return re.sub(r"[\[\]\(\)/,+|·]", " ", text.lower())


def specs(text: str) -> set[str]:
    """Capacity / size tokens such as '256gb', '16inch', '60ct'."""
    out = set()
    for num, unit in _SPEC.findall(_norm(text)):
        unit = _UNIT_ALIASES.get(unit.lower(), unit.lower())
        value = float(num)
        if unit == "tb":                       # 1tb == 1024gb for comparison purposes
            unit, value = "gb", value * 1024
        out.add(f"{value:g}{unit}")
    return out


def model_codes(text: str) -> set[str]:
    """Manufacturer model codes such as 'sm-s938n', '16z90u-ku7wk', 'rtx5070'."""
    codes = {c.lower() for c in _CODE.findall(_norm(text))}
    return {c for c in codes if not _SPEC.fullmatch(c)}


def words(text: str) -> set[str]:
    base = _SPEC.sub(" ", _norm(text))
    return {_VARIANT_ALIASES.get(w, w) for w in _WORD.findall(base) if w not in NOISE}


def same_product(a: str, b: str) -> bool:
    """True if listing titles `a` and `b` describe the same model, capacity and variant."""
    sa, sb = specs(a), specs(b)
    if sa and sb and sa != sb:
        return False
    wa, wb = words(a), words(b)
    if (wa & VARIANTS) != (wb & VARIANTS):     # "S26" vs "S26 Ultra" share a code but differ
        return False
    ca, cb = model_codes(a), model_codes(b)
    if ca and cb:
        return bool(ca & cb)
    da = {w for w in wa if w.isdigit()}
    db = {w for w in wb if w.isdigit()}
    if da and db and da != db:                 # generation numbers: "15" vs "16"
        return False
    if not wa or not wb:
        return False
    overlap = len(wa & wb) / min(len(wa), len(wb))
    return overlap >= 0.75
