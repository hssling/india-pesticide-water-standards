"""The universe of actives, families and name resolution (study 32).

The unit of coverage is a family: an active and the salts and esters that the study 24 synonym table maps to it through
`parent_for_mrl`. Matching goes through families, never through an exact-key membership test (the register holds the glyphosate
salts while the consumption table prints "Glyphosate"). A name that the synonym table and the curated alias table do not know is
never guessed.
"""
import pandas as pd


def _norm(text):
    return " ".join(str(text).casefold().split())


def _parent_map(synonyms):
    return dict(zip(synonyms["iso_name"].astype(str).str.lower(), synonyms["parent_for_mrl"].astype(str).str.lower()))


def parent_key(key, synonyms):
    """The parent_for_mrl of an active key, or the key itself when the table does not know it."""
    return _parent_map(synonyms).get(str(key).lower(), str(key).lower())


def resolve(name, synonyms, aliases):
    """Family key for a printed name: curated alias first, then the synonym table's parent; None if unknown."""
    n = _norm(name)
    hit = aliases[aliases["name"].astype(str).map(_norm) == n]
    if len(hit):
        return str(hit.iloc[0]["active_key"]).lower()
    hit = synonyms[synonyms["name_raw"].astype(str).map(_norm) == n]
    if len(hit):
        return str(hit.iloc[0]["parent_for_mrl"]).lower()
    return None


def registered_set(universe):
    """Registered non-biological active keys (the plan's 346)."""
    reg = universe[(universe["on_registered"].astype(str) == "True") & (universe["kind"] != "biological")]
    return set(reg["active_key"])


def families(universe, synonyms):
    """family key -> sorted list of universe keys, each key in exactly one family."""
    out = {}
    for key in universe["active_key"]:
        out.setdefault(parent_key(key, synonyms), []).append(key)
    return {k: sorted(v) for k, v in out.items()}


def family_of(key, synonyms, via=None):
    """The family an active is assessed under: its curated assess-via key if it has one, then its parent_for_mrl."""
    key = str(key).lower()
    if via is not None and len(via):
        mapped = dict(zip(via["active_key"], via["via_key"]))
        key = mapped.get(key, key)
    return parent_key(key, synonyms)


def registered_families(universe, synonyms, via=None):
    return {family_of(k, synonyms, via) for k in registered_set(universe)}
