import openpyxl
import pandas as pd

from pws.consumption import headline, share_by_state
from pws.dppqs import read_table

SYN = pd.DataFrame([(n, n.lower(), n.lower(), "active", "") for n in ("Alpha", "Beta", "Gamma", "Delta", "Salt A", "Orphan")]
                   + [("Alpha Salt", "alpha-salt", "alpha", "active", "")],
                   columns=["name_raw", "iso_name", "parent_for_mrl", "kind", "source"])
OVR = pd.DataFrame(columns=["name_raw", "active_key", "reason"])
REG = {"alpha", "beta", "gamma", "delta"}


def _book(tmp_path):
    wb = openpyxl.Workbook()
    ws = wb.active
    ws.append([None] * 3)
    ws.append(["PESTICIDEWISE CONSUMPTION"])
    ws.append(["Unit : M.T."])
    ws.append(["S. No.", "Pesticides", "Group", "2021-22", "2022-23", "2023-24", "2024-25", "2025-26*"])
    ws.append([None, "CHEMICAL PESTICIDES"])
    ws.append([1, "Alpha", "i", 10, "NR", 12, 14, 20])
    ws.append([2, "Alpha + Beta", "i", 5, 5, None, 6, 7])
    ws.append([3, "Beta", "f", 100, 100, 100, 100, 100])
    ws.append([4, "Gamma", "f", 20, 20, 20, 20, 20])
    ws.append([5, "Mystery", "f", 1, 1, 1, 1, 1])
    ws.append([6, "Orphan", "f", 2, 2, 2, 2, 2])
    ws.append([7, "Alpha Salt", "i", 3, 3, 3, 3, 3])
    ws.append([8, "Alpha", "i", 1, 1, 1, 1, 1])
    ws.append([None, "Total Chemical pesticides", None, 142, 132, 138, 147, 154])
    ws.append([9, "Bio X", "bp", 1000, 1000, 1000, 1000, 1000])
    path = tmp_path / "t.xlsx"
    wb.save(path)
    return path


def _s(tmp_path, states=None):
    states = states or {"named": {"alpha"}, "not_named": {"beta", "gamma", "delta"}}
    return share_by_state(read_table(_book(tmp_path)), states, REG, SYN, OVR).set_index(["state", "year"])


def test_a_row_naming_actives_in_two_states_counts_in_both_at_the_upper_bound(tmp_path):
    s = _s(tmp_path)
    assert s.loc[("named", "2021-22"), "upper_t"] == 10 + 5 + 3 + 1 and s.loc[("not_named", "2021-22"), "upper_t"] == 5 + 100 + 20
    assert s.loc[("named", "2021-22"), "total_chemical_t"] == 142
    # the mixture row (5 t) is in both states, so the two upper bounds sum to more than the identified registered rows (139 t)
    assert s.loc[("named", "2021-22"), "upper_t"] + s.loc[("not_named", "2021-22"), "upper_t"] == 144


def test_lower_bound_counts_single_active_rows_including_salts_of_the_family_and_duplicates(tmp_path):
    s = _s(tmp_path)
    assert s.loc[("named", "2021-22"), "lower_t"] == 10 + 3 + 1  # Alpha, Alpha Salt (parent alpha), second Alpha row; not the mixture


def test_unidentified_and_unregistered_bands_are_separate(tmp_path):
    s = _s(tmp_path)
    assert s.loc[("named", "2021-22"), "unmatched_t"] == 1       # Mystery
    assert s.loc[("named", "2021-22"), "unregistered_t"] == 2    # Orphan: identified but not registered


def test_blank_or_text_cell_adds_no_zero_and_is_counted(tmp_path):
    s = _s(tmp_path)
    assert s.loc[("named", "2022-23"), "rows_not_reported"] == 1 and s.loc[("named", "2022-23"), "lower_t"] == 3 + 1
    assert s.loc[("named", "2023-24"), "upper_t"] == 12 + 3 + 1


def test_2025_26_is_provisional_and_outside_the_headline(tmp_path):
    s = share_by_state(read_table(_book(tmp_path)), {"named": {"alpha"}}, REG, SYN, OVR)
    assert s.set_index("year").loc["2025-26", "provisional"]
    assert list(headline(s)["year"]) == ["2021-22", "2022-23", "2023-24", "2024-25"]


def test_a_mixture_row_is_in_no_state_lower_bound_even_when_one_part_is_in_the_state(tmp_path):
    s = _s(tmp_path, {"named": {"alpha"}, "beta_only": {"beta"}})
    # "Alpha + Beta" (5 t) is in both upper bounds and in neither lower bound
    assert s.loc[("beta_only", "2021-22"), "upper_t"] == 5 + 100 and s.loc[("beta_only", "2021-22"), "lower_t"] == 100
    assert s.loc[("named", "2021-22"), "upper_t"] - s.loc[("named", "2021-22"), "lower_t"] == 5
