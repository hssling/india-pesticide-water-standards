"""Independent check sample: a seeded stratified sample of coverage cells, and the comparison with a blind re-reading."""
import pandas as pd

STRATA = [("is10500", ["named_limit"], 8), ("is10500", ["not_covered"], 12),
          ("who", ["guideline_value"], 10), ("who", ["health_based_value_only"], 8), ("who", ["no_value_established"], 8),
          ("who", ["excluded"], 6), ("who", ["not_covered"], 8)]


def draw_sample(cov, seed=32):
    """60 (active_key, question, state, value) cells; a stratum with too few cells contributes all of them. Biologicals are excluded."""
    c = cov[cov["kind"] != "biological"]
    long = pd.concat([
        c[["active_key", "is10500", "is10500_ug_l"]].rename(columns={"is10500": "state", "is10500_ug_l": "value"}).assign(question="is10500"),
        c[["active_key", "who", "who_value_ug_l"]].rename(columns={"who": "state", "who_value_ug_l": "value"}).assign(question="who")])
    parts = []
    for q, states, n in STRATA:
        pool = long[(long["question"] == q) & long["state"].isin(states)]
        parts.append(pool.sample(min(n, len(pool)), random_state=seed))
    return pd.concat(parts).reset_index(drop=True)[["active_key", "question", "state", "value"]]


def compare_answers(key, answers):
    """Join on (active_key, question); a disagreement is a different state or a different numeric value."""
    m = key.merge(answers, on=["active_key", "question"], suffixes=("_ours", "_blind"), how="left")
    same_val = (m["value_ours"].fillna(-1).astype(float) == pd.to_numeric(m["value_blind"], errors="coerce").fillna(-1))
    bad = m[(m["state_ours"] != m["state_blind"]) | ~same_val]
    return {"n_checked": len(m), "n_disagree": len(bad), "disagreements": bad.reset_index(drop=True)}
