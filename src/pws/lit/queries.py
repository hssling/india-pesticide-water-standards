"""Search strings for the measured-concentration layer, filled from data/search/measured_water.yaml (adapted from
study 27 v0.1.0 `pem.queries`). Nothing is sent: `build_queries` only writes strings."""
import re

import yaml

QUERY_KEYS = ("measured_pubmed", "measured_europepmc")
_BLOCK = re.compile(r"\{(\w+):(tiab|epmc)\}")


def _term(text):
    """A phrase (space or hyphen) is quoted; a wildcard inside a phrase is refused (PubMed ignores it)."""
    if " " in text and "*" in text:
        raise ValueError(f"wildcard inside a phrase is ignored by PubMed: {text!r}")
    return f'"{text}"' if " " in text or "-" in text else text


def build_queries(yaml_path):
    with open(yaml_path, encoding="utf-8") as handle:
        spec = yaml.safe_load(handle)

    def group(match):
        terms = [_term(str(t)) for t in spec[match[1]]]
        return " OR ".join(t + "[tiab]" for t in terms) if match[2] == "tiab" else " OR ".join("TITLE_ABS:" + t for t in terms)

    out = {key: _BLOCK.sub(group, spec[key]) for key in QUERY_KEYS}
    out["handsearch_targets"] = [dict(t) for t in spec["handsearch_targets"]]
    return out
