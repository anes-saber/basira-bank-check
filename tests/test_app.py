import json
import sys
import unittest
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from engine import classify  # noqa: E402

ENGINE = ROOT / "engine"


class EngineTest(unittest.TestCase):
    def test_demo_accounts_match_listed_statuses(self):
        for row in json.loads((ENGINE / "statuses.json").read_text()):
            with self.subTest(row["account"]):
                table = pd.read_csv(ENGINE / "demo" / f"{row['account']}.csv")
                self.assertEqual(classify(table), row["status"])

    def test_short_history(self):
        table = pd.DataFrame([["2026-01-05", "in", 100, "cash", "a"]],
                             columns=["date", "direction", "amount", "channel", "other_party"])
        self.assertEqual(classify(table), "NOT ENOUGH DATA")

    def test_missing_columns(self):
        with self.assertRaisesRegex(ValueError, "Missing columns"):
            classify(pd.DataFrame({"date": []}))


if __name__ == "__main__":
    unittest.main()
