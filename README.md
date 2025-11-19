# Smart Beta Stock Selection

This repository contains a quantitative stock selection strategy based on Smart Beta factors for Vietnamese stock markets (HOSE/HNX).

## Setup

### 1. Create Virtual Environment

```bash
python3 -m venv .venv
source .venv/bin/activate  # On macOS/Linux
# .venv\Scripts\activate  # On Windows
```

### 2. Install Dependencies

```bash
pip install -r requirements.txt
```

### 3. Register Jupyter Kernel

```bash
python -m ipykernel install --user --name=smart-beta-env --display-name="Python (Smart Beta)"
```

## Project Structure

```
dhdkafi-documents/
├── .venv/                              # Virtual environment
├── smart_beta.md                       # Selection criteria documentation
├── smart_beta_stock_selection.ipynb    # Main analysis notebook
├── smart_beta_stock_selection.py       # Python module version
├── fundamental_features_stock(in).csv  # Fundamental data
├── quant-problems-roadmap.md           # Project roadmap
├── version-control-standards.md        # Git workflow standards
└── requirements.txt                    # Python dependencies
```

## Usage

### Running the Notebook

1. Open Jupyter:
   ```bash
   jupyter notebook
   ```

2. Open `smart_beta_stock_selection.ipynb`

3. Select the kernel: **Kernel → Change Kernel → Python (Smart Beta)**

4. Run all cells: **Cell → Run All**

### Expected Outputs

- **Terminal output**: Summary of filtering steps and stock counts
- **Visualizations**: 
  - Composite score rankings
  - Key metrics heatmap
  - Portfolio composition pie chart
  - Sector and exchange distribution
- **CSV file**: `smart_beta_selected_stocks.csv` with selected stocks

## Selection Criteria

### FILTER 1
- Min Trade Value LM ≥ 0.0015
- YOC3Y_A (Yield on Cash 3Y) ≥ 0.01
- PE Ratio: 0 ≤ PE < 15
- Debt3YG (Debt 3Y Growth) < 0
- 3Y_AFCFOE < 0.1
- SE12QG < 1.0
- IPO3Y = 1 (listed > 3 years)

### FILTER 2
- PNL ≥ -0.2 (remove stocks with >20% drawdown)

### Constraints
- Target exchanges: HOSE, HNX
- Blacklist: ROS, FLC, HAI, GAB, ITA, DLG
- Portfolio size: 5-10 stocks
- Weighting: Equal or Industry Market Cap

## Data Requirements

### Currently Available
✅ Fundamental features (balance sheet, income, cash flow)
✅ Industry classifications
✅ Company metadata

### Required for Full Implementation
⚠️ OHLCV price data (for PE, PNL, Min Trade Value)
⚠️ 3-year historical fundamentals (for time-series factors)
⚠️ Dividend history (for YOC3Y_A)

## Contributing

Follow the version control standards documented in `version-control-standards.md`.

## License

Internal use only.
