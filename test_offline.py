"""Run the valuation entry point with a small, local workbook."""

import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

import pandas as pd


class LocalWorkbookTest(unittest.TestCase):
    def run_prepare(self, directory):
        return subprocess.run(
            [sys.executable, str(Path(__file__).with_name("main.py").resolve()), "--prepare-only"],
            input="y\n", text=True, capture_output=True, timeout=60, cwd=directory,
            env={**os.environ, "MPLBACKEND": "Agg"},
        )

    def test_preparation_preserves_sources_and_exports_only_eligible_firms(self):
        with tempfile.TemporaryDirectory() as directory:
            workbook = Path(directory, "financial_data.xlsx")
            fields = (
                "stock_price total_debt total_revenues depreciation_amortization ni "
                "total_liabilities long_term_debt current_liabilities current_assets "
                "operating_income total_investments txt iid tic exchg gvkey conm sic "
                "gsector gsubind shares_outstanding"
            )
            data = pd.DataFrame(1.0, columns=fields.split(), index=range(4))
            data["total_investments"] = 10
            data["gvkey"] = [1, 1, 2, 2]
            data["datadate"] = ["2022-01-01", "2023-01-01", "2021-01-01", "2022-01-01"]
            data.to_excel(workbook, index=False)
            original = workbook.read_bytes()
            journal = Path(directory, "journal.log")
            journal.write_text("existing log", encoding="utf-8")
            result = self.run_prepare(directory)
            self.assertEqual(journal.read_text(encoding="utf-8"), "existing log")
            self.assertEqual(original, workbook.read_bytes(), "The source workbook changed")
            self.assertEqual(result.returncode, 0, result.stderr)
            frame = pd.read_excel(Path(directory, "outputs", "prepared.xlsx"))
            self.assertEqual(frame["gvkey"].tolist(), [1, 1])
            self.assertEqual(frame["firm_value"].tolist(), [10, 10])
            self.assertNotIn("y/n", result.stdout)

    def test_prepare_without_cache_explains_the_missing_input(self):
        with tempfile.TemporaryDirectory() as directory:
            result = self.run_prepare(directory)
            self.assertNotEqual(result.returncode, 0)
            self.assertIn("financial_data.xlsx", result.stderr)
            self.assertNotIn("Traceback", result.stderr)
            self.assertFalse(Path(directory, "outputs", "prepared.xlsx").exists())
