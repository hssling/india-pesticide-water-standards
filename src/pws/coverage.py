"""Coverage of each active by the Indian standards, the FSSAI wording and WHO (study 32; analysis plan rules).

States, never merged. IS 10500 and IS 14543 Annex D: named_limit | not_covered. FSSAI chapter 2.10: generic_by_wording for every
non-biological active, named_limit where also in Annex D. WHO: guideline_value | health_based_value_only | no_value_established | excluded |
not_covered (strongest wins; every entry is listed). Biological products are not_classified in every regime.
Matching goes through families (parent_for_mrl); a metabolite or group row assesses only its named parent (data/who_entry_map.csv); an isomer is
assessed through a curated alias (data/assess_via.csv) and never by widening.
"""
import pandas as pd

from pws.universe import family_of, parent_key
from pws.who import strongest

STATES = {"is10500": {"named_limit", "not_covered", "not_classified"},
          "annexd": {"named_limit", "not_covered", "not_classified"},
          "fssai": {"generic_by_wording", "named_limit", "not_classified"},
          "who": {"guideline_value", "health_based_value_only", "no_value_established", "excluded", "not_covered", "not_classified"}}


def _family_set(rows, synonyms):
    return {parent_key(k, synonyms) for keys in rows for k in keys if k}


def coverage(universe, synonyms, is10500, annexd, who_entries, entry_map, assess_via):
    is_fam = _family_set(is10500["active_keys"], synonyms)
    ad_fam = _family_set(annexd["active_keys"], synonyms)
    limit = {}
    for r in is10500.to_dict("records"):
        for k in r["active_keys"]:
            fk = parent_key(k, synonyms)
            limit[fk] = min(limit.get(fk, float(r["limit_ug_l"])), float(r["limit_ug_l"]))  # lowest named limit in the family
    emap = {r["entry"]: [k for k in str(r["active_keys"]).split(";") if k] for r in entry_map.to_dict("records")}
    who = {}
    for r in who_entries.to_dict("records"):
        for k in emap.get(r["entry"], []):
            who.setdefault(parent_key(k, synonyms), []).append(r)
    rows = []
    for u in universe.to_dict("records"):
        key = u["active_key"]
        fam = family_of(key, synonyms, assess_via)
        bio = u["kind"] == "biological"
        entries_ = who.get(fam, [])
        value = None
        gv = [e["value_ug_l"] for e in entries_ if e["state"] == "guideline_value"]
        hb = [e["value_ug_l"] for e in entries_ if e["state"] == "health_based_value_only"]
        if gv or hb:
            value = (gv or hb)[0]
        rows.append({
            "active_key": key, "family": fam, "kind": u["kind"], "status": u["status"], "on_registered": u["on_registered"],
            "is10500": "not_classified" if bio else ("named_limit" if fam in is_fam else "not_covered"),
            "annexd": "not_classified" if bio else ("named_limit" if fam in ad_fam else "not_covered"),
            "fssai": "not_classified" if bio else ("named_limit" if fam in ad_fam else "generic_by_wording"),
            "who": "not_classified" if bio else strongest([e["state"] for e in entries_]),
            "who_entries": "; ".join(sorted({f"{e['table']}:{e['state']}" for e in entries_})),
            "who_value_ug_l": value, "is10500_ug_l": limit.get(fam)})
    return pd.DataFrame(rows)
