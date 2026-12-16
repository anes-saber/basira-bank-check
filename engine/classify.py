"""classify(table) -> "VERIFY NOW", "WATCH" or "SAFE" for one bank account. Works offline, needs numpy and pandas."""
import json
from pathlib import Path

import numpy as np
import pandas as pd

from .account_clues import account_months

MODEL = json.loads((Path(__file__).parent / "account_model.json").read_text())
CHANNELS = {"transfer": 0, "card": 1, "cheque": 3, "abroad": 4, "cash": 5}
COLUMNS = ["date", "direction", "amount", "channel", "other_party"]


def percent(x):
    """Add the answers of all the small trees, then turn the total into a percentage."""
    total = 0.0
    for t in MODEL["trees"]:
        n = 0
        while t["f"][n] >= 0:
            n = t["l"][n] if x[t["f"][n]] <= t["t"][n] else t["r"][n]
        total += t["v"][n]
    return 100 / (1 + np.exp(-(MODEL["a"] * total + MODEL["b"])))


def classify(table):
    """table = all the movements of ONE account. The answer is about its last month."""
    missing = [c for c in COLUMNS if c not in table.columns]
    if missing:
        raise ValueError("Missing columns: " + ", ".join(missing))
    t = table.copy()
    t["date"] = pd.to_datetime(t["date"])
    t = t.sort_values("date", kind="stable").reset_index(drop=True)
    money_in = (t["direction"] == "in").values
    kind = t["channel"].map(CHANNELS).fillna(0).values
    kind = np.where((kind == 5) & ~money_in, 6, kind)          # 6 = cash taken out
    months = account_months(pd.DataFrame({
        "acc": 0, "other": pd.factorize(t["other_party"])[0], "in": money_in.astype(int),
        "day": (t["date"] - t["date"].min().normalize()).dt.total_seconds() / 86400,
        "amount": t["amount"].astype(float), "kind": kind, "month": t["date"].dt.year * 12 + t["date"].dt.month}))
    if len(months) < 4:
        return "NOT ENOUGH DATA"                               # less than 4 active months: the model cannot judge
    p = percent(months.iloc[-1][MODEL["clues"]].values.astype(np.float32))
    return "VERIFY NOW" if p >= MODEL["verify"] else "WATCH" if p >= MODEL["watch"] else "SAFE"
