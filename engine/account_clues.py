# Clues of an account for one month, using this month and the months before. No absolute amounts: only shares and
# comparisons with the account's own habits, so the same model reads pounds or dinars.
import numpy as np
import pandas as pd

CASH_IN, CASH_OUT, ABROAD = 5, 6, 4


def account_months(L):
    """L: acc, other, in (1 = money in), day, amount, kind, month. Sorted by acc and day."""
    L = L.copy()
    inn, amt = L["in"].values == 1, L["amount"].values
    L["new"] = ~L.duplicated(["acc", "other", "in"])                       # first time with this person, in this direction
    same = L["acc"].values[1:] == L["acc"].values[:-1]
    idx = np.arange(len(L))
    first = np.maximum.accumulate(np.where(np.r_[True, ~same], idx, 0))
    last_in = np.maximum.accumulate(np.r_[-1, np.where(inn, idx, -1)[:-1]])
    ok = last_in >= first
    wait = np.where(ok, L["day"].values - L["day"].values[np.maximum(last_in, 0)], 99)
    cols = {"n_in": inn, "n_out": ~inn, "sum_in": amt * inn, "sum_out": amt * ~inn, "new_in": inn & L["new"], "new_out": ~inn & L["new"],
            "new_in_sum": amt * (inn & L["new"]), "new_out_sum": amt * (~inn & L["new"]), "cash_in": amt * (inn & (L["kind"] == CASH_IN)),
            "n_cash_in": inn & (L["kind"] == CASH_IN), "cash_out": amt * (~inn & (L["kind"] == CASH_OUT)), "n_cash_out": ~inn & (L["kind"] == CASH_OUT),
            "abroad": amt * (L["kind"] == ABROAD), "fast_out": amt * (~inn & (wait <= 3)), "sq_in": amt ** 2 * inn}
    for k, v in cols.items():
        L[k] = np.asarray(v, dtype="float64")
    L["max_in"], L["max_out"] = L["sum_in"], L["sum_out"]
    how = {k: "sum" for k in cols} | {"max_in": "max", "max_out": "max"}
    m = L.groupby(["acc", "month"]).agg(how).reset_index()
    p = L.groupby(["acc", "month", "other"])[["sum_in", "sum_out"]].sum()  # per person
    both = pd.DataFrame({"back": p.min(axis=1), "top_in": p["sum_in"], "top_out": p["sum_out"], "people_in": p["sum_in"] > 0, "people_out": p["sum_out"] > 0})
    m = m.merge(both.groupby(level=[0, 1]).agg({"back": "sum", "top_in": "max", "top_out": "max", "people_in": "sum", "people_out": "sum"}).reset_index(), on=["acc", "month"])
    d = L.assign(d=L["day"].astype(int)).groupby(["acc", "month", "d"]).size().groupby(level=[0, 1]).agg(["max", "size"]).reset_index()
    m["busiest_day"], m["active_days"] = d["max"].values, d["size"].values

    si, so = np.maximum(m["sum_in"], 1), np.maximum(m["sum_out"], 1)
    X = m[["acc", "month", "n_in", "n_out", "people_in", "people_out", "new_in", "new_out", "n_cash_in", "n_cash_out", "busiest_day", "active_days"]].copy()
    X["new_in_share"], X["new_out_share"] = m["new_in_sum"] / si, m["new_out_sum"] / so
    X["cash_in_share"], X["cash_out_share"] = m["cash_in"] / si, m["cash_out"] / so
    X["abroad_share"] = m["abroad"] / (si + so)
    X["fast_out_share"] = np.minimum(m["fast_out"], m["sum_in"]) / si
    X["came_back_share"] = m["back"] / si
    X["top_in_share"], X["top_out_share"] = m["top_in"] / si, m["top_out"] / so
    X["passed_on"] = np.minimum(so / si, 50)                               # money out compared with money in
    X["same_size_in"] = np.sqrt(np.maximum(m["sq_in"] / np.maximum(m["n_in"], 1) - (m["sum_in"] / np.maximum(m["n_in"], 1)) ** 2, 0)) / (si / np.maximum(m["n_in"], 1))
    # the same account in the months before
    g = m.groupby("acc")
    X["months_known"] = m["month"] - g["month"].transform("min")
    X["months_silent"] = (m["month"] - g["month"].shift(1)).fillna(0) - 1
    seen = g.cumcount()
    span = np.maximum(X["months_known"], 1)
    for k in ("sum_in", "sum_out", "n_in", "n_out", "new_in", "new_out", "people_in", "cash_in"):
        usual = (g[k].cumsum() - m[k]) / span
        if k in ("sum_in", "sum_out", "cash_in"):
            X[f"{k}_vs_usual"] = np.where(seen > 0, np.clip(np.log((m[k] + 100) / (usual + 100)), -6, 6), 0)
        else:
            X[f"{k}_usual"] = usual
            X[f"{k}_jump"] = m[k] - usual
    big = g["max_in"].cummax().groupby(m["acc"]).shift(1)
    X["biggest_in_vs_past"] = np.where(seen > 0, np.clip(np.log((m["max_in"] + 100) / (big.fillna(0) + 100)), -6, 6), 0)
    for k in ("new_in", "new_out", "new_in_share", "new_out_share", "fast_out_share", "cash_in_share", "n_in"):   # last month too: schemes can cross two months
        X[f"{k}_last"] = X.groupby("acc")[k].shift(1).where(X["months_silent"] == 0, 0).fillna(0)
    return X.fillna(0)
