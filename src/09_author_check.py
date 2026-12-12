"""Draw the 60-cell check sample (blind file: active_key, question only) or, with --compare, compare the blind answers."""
import sys
from pathlib import Path

import pandas as pd

from pws.check import compare_answers, draw_sample

OUT = Path(__file__).resolve().parents[1] / "outputs"


def main():
    if "--compare" in sys.argv:
        key = pd.read_csv(OUT / "author_check_key.csv", keep_default_na=False)
        key["value"] = pd.to_numeric(key["value"], errors="coerce")
        ans = pd.read_csv(OUT / "author_check_blind_answers.csv", keep_default_na=False)
        res = compare_answers(key, ans)
        res["disagreements"].to_csv(OUT / "author_check_disagreements.csv", index=False)
        pd.DataFrame([{"n_checked": res["n_checked"], "n_disagree": res["n_disagree"]}]).to_csv(OUT / "author_check_summary.csv", index=False)
        print(res["n_checked"], "checked;", res["n_disagree"], "disagree")
        return
    cov = pd.read_csv(OUT / "coverage.csv", keep_default_na=False)
    cov["is10500_ug_l"] = pd.to_numeric(cov["is10500_ug_l"], errors="coerce")
    cov["who_value_ug_l"] = pd.to_numeric(cov["who_value_ug_l"], errors="coerce")
    s = draw_sample(cov)
    s.to_csv(OUT / "author_check_key.csv", index=False)
    s[["active_key", "question"]].sample(frac=1, random_state=7).to_csv(OUT / "author_check_blind.csv", index=False)
    print(len(s), s["question"].value_counts().to_dict())


if __name__ == "__main__":
    main()
