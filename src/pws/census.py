"""Link to the study 24 census: food uses of an active (registered pairs of pesticide and crop)."""
import pandas as pd

from pws.universe import parent_key

FOOD = ("registered_no_mrl", "registered_with_mrl")


def food_uses(active_key, census, synonyms):
    """n_crops, n_pairs, n_no_limit and in_census (False when the active has no census row at all, which is not zero pairs)."""
    keys = set(census["pesticide_key"])
    ckey = active_key if active_key in keys else parent_key(active_key, synonyms)
    if ckey not in keys:
        return {"n_crops": 0, "n_pairs": 0, "n_no_limit": 0, "in_census": False}
    rows = census[(census["pesticide_key"] == ckey) & census["category"].isin(FOOD)]
    return {"n_crops": int(rows["crop_key"].nunique()), "n_pairs": len(rows),
            "n_no_limit": int((rows["category"] == "registered_no_mrl").sum()), "in_census": True}
