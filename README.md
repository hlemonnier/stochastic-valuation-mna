# Financial Data Analysis Tool

[![Checks](https://github.com/hlemonnier/stochastic-valuation-mna/actions/workflows/tests.yml/badge.svg?branch=test)](https://github.com/hlemonnier/stochastic-valuation-mna/actions/workflows/tests.yml)

## Project Overview

**Which accounting ratios move with firm value?** This exploratory Python project uses a panel of company accounts, keeps firms with observations in 2023 and compares regression estimates with a random forest.

**Start with the workbook.** You can calculate the ratios and inspect the sample without a WRDS account or a model fit. For discounted cash-flow simulations, see the separate [stochastic valuation lab](https://github.com/hlemonnier/Thesis_stochastic-valuation-lab).

<a name="1-clone-the-repository"></a>

## Installation

Use Python 3.12. A sparse clone skips the historical Windows environment. Create your own environment on macOS or Linux.

```bash
git clone --filter=blob:none --sparse https://github.com/hlemonnier/stochastic-valuation-mna.git
cd stochastic-valuation-mna
python3.12 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
python main.py --prepare-only
```

Open `outputs/prepared.xlsx`. The bundled snapshot produces **25,918 company observations**, including earlier years for eligible firms. Each run replaces that output and leaves `financial_data.xlsx` intact.

## Features

1. [Build ratios](Calculation_and_retrievale.py) from the financial statements. The firm-value proxy is book equity plus long-term debt. The filters require valid ratios, nonzero equity and membership in the 2023 sample.
2. [Fit the models](main.py) with `python main.py`. Answer **y** at the French prompt to use the local workbook. Close the plot windows to continue. The random forest search fits 36 parameter combinations across five folds and can take time.
3. Inspect the regression summary, residuals, correlation diagnostics and model errors. A Breusch–Pagan test informs the choice of standard errors.

Selecting **n** or running the full analysis without a cache requests a WRDS connection and refreshes the source workbook. Only use this option with your own data access and a separate working copy.

## Interpretation

Several ratios use the same period’s firm value in their numerator. The sample also selects firms using 2023 coverage. A good fit describes this panel and cannot establish how well a future acquisition price can be forecast. This project does not optimize portfolios.

## Contributing

Run the offline checks before submitting changes. For changes to accounting definitions, include a small example with the expected ratios and specify how missing or negative inputs are handled.

```bash
python -W error -m unittest -v test_preparation test_offline
```
