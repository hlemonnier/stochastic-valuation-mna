"""Run the valuation entry point with a small, local workbook."""

import ast
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

import pandas as pd

# Matplotlib loads this module as the display backend for the hover test.
from matplotlib.backends.backend_agg import FigureCanvasAgg as FigureCanvas


def show():
    """Inspect each displayed chart and close it as a user would."""
    from matplotlib import pyplot as plt

    if os.environ.get("STOP_AFTER_SELECTION") == "1":
        # Selection is printed before the first chart. Skip the 180 later fits.
        raise SystemExit(0)

    fig = plt.gcf()
    fig.canvas.draw()
    ax = fig.axes[0]
    print("Chart:", ax.get_title())
    box = ax.get_tightbbox(fig.canvas.get_renderer())
    if not all(fig.bbox.contains(*corner) for corner in box.get_points()):
        print("Clipped labels:", ax.get_title())
    if ax.get_title() == "Predicted values vs. actual values":
        check_company_labels(fig, ax)
    plt.close(fig)


def check_company_labels(fig, ax):
    from matplotlib.backend_bases import MouseEvent
    from matplotlib.text import Annotation

    companies = pd.read_excel("outputs/prepared.xlsx")["conm"]
    points = ax.collections[0].get_offsets()
    pixels = ax.transData.transform(points)
    for x, y in (pixels[pixels[:, 0].argmin()], pixels[pixels[:, 0].argmax()]):
        move = MouseEvent("motion_notify_event", fig.canvas, x, y)
        # A mouse moves in whole pixels. Several years can map to the same pixel.
        distance_sq = ((pixels - [move.x, move.y]) ** 2).sum(axis=1)
        i = distance_sq.argmin()
        fig.canvas.callbacks.process(move.name, move)
        fig.canvas.draw()
        labels = [t for t in fig.findobj(Annotation) if t.get_visible()]
        if [t.get_text() for t in labels] != [companies.iloc[i]]:
            raise AssertionError(f"Wrong company for point {i}")
        box = labels[0].get_window_extent(fig.canvas.get_renderer())
        if not all(fig.bbox.contains(*corner) for corner in box.get_points()):
            raise AssertionError(f"Company label clipped at point {i}")
    print("Both company labels are visible")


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

    def test_tied_ratios_are_selected_in_the_same_order_across_processes(self):
        source = Path(__file__).resolve().parent
        # On the full workbook several candidate p-values round to zero.
        orders = []
        with tempfile.TemporaryDirectory() as directory:
            workbook = Path(directory, "financial_data.xlsx")
            workbook.write_bytes((source / workbook.name).read_bytes())
            for seed in ("0", "1"):
                result = subprocess.run(
                    [sys.executable, "-W", "error", str(source / "main.py")],
                    cwd=directory, input="y\n", text=True, capture_output=True, timeout=180,
                    env={**os.environ, "PYTHONHASHSEED": seed,
                         "MPLBACKEND": "module://test_offline", "STOP_AFTER_SELECTION": "1"},
                )
                self.assertEqual(result.returncode, 0, result.stderr)
                marker = "Selected features after stepwise selection:\n"
                self.assertIn(marker, result.stdout)
                selected = ast.literal_eval(result.stdout.split(marker)[1].splitlines()[0].strip())
                self.assertGreater(len(selected), 1)
                orders.append(selected)
        self.assertEqual(orders[0], orders[1])

    def test_charts_show_full_labels_and_hover_matches_filtered_companies(self):
        source = Path(__file__).resolve().parent
        with tempfile.TemporaryDirectory() as directory:
            sample = pd.read_excel(source / "financial_data.xlsx", nrows=1200)
            sample["conm"] = [f"Example Company {i}" for i in sample.index]
            sample.to_excel(Path(directory, "financial_data.xlsx"), index=False)
            result = subprocess.run(
                [sys.executable, "-W", "error", str(source / "main.py")],
                cwd=directory, input="y\n", text=True, capture_output=True, timeout=420,
                env={**os.environ, "MPLBACKEND": "module://test_offline", "LOKY_MAX_CPU_COUNT": "1"},
            )
            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertIn("Both company labels are visible", result.stdout)
            titles = [line for line in result.stdout.splitlines() if line.startswith("Chart:")]
            self.assertEqual(len(titles), 7)
            with self.subTest("axis labels"):
                self.assertNotIn("Clipped labels:", result.stdout, "A plot extends outside its canvas")
            with self.subTest("prediction model"):
                self.assertIn("random forest", titles[-1].lower())
