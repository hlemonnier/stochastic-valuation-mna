"""Missing or negative adjusted ratios used to warn before zero imputation.

Keep zero, the exact offset boundary, and positive values distinct. The predictor
matrix and target must keep the original row order and imputation behavior.
"""

import unittest
import warnings

import numpy as np
import pandas as pd

from main import prepare_variables


class RatioPreparationTest(unittest.TestCase):
    def test_domain_and_offset(self):
        names = [
            "firm_value",
            "stock_price",
            "total_debt",
            "total_revenues",
            "Mcap",
            "equity",
            "depreciation_amortization",
            "ni",
            "SD_StockPrice",
            "total_liabilities",
            "long_term_debt",
            "current_liabilities",
            "current_assets",
            "operating_income",
            "total_investments",
            "txt",
            "iid",
            "tic",
            "exchg",
            "gvkey",
            "datadate",
            "conm",
            "sic",
            "gsector",
            "gsubind",
            "shares_outstanding",
            "EBITDA",
            "EV/EBIT",
        ]
        data = pd.DataFrame(1.0, index=[5, 1, 3, 0, 7, 9], columns=names)
        ratios = ("current_ratio", "debt_ratio", "E/D+E", "EV/EBITDA(1+tr)")
        for name in ratios:
            data[name] = [-10.0, -0.0001, -0.00005, 0.0, 4.0, np.nan]

        with warnings.catch_warnings():
            warnings.simplefilter("error")
            predictors, target = prepare_variables(data)
        self.assertTrue(predictors.index.equals(data.index))
        self.assertTrue(target.index.equals(data.index))
        for name in ratios:
            np.testing.assert_array_equal(
                predictors[name].to_numpy(),
                [0.0, 0.0, np.sqrt(0.00005), 0.01, np.sqrt(4.0001), 0.0],
            )
            self.assertTrue(pd.isna(data.loc[5, name]))


if __name__ == "__main__":
    unittest.main()
