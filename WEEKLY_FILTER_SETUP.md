# Weekly Smart Beta Filter Setup Guide

## Overview

Automated weekly stock filtering system based on Smart Beta criteria from `smart_beta.md`.

**Schedule**: Every Monday (or first trading day of week)  
**Output**: Selected stock portfolio (5-10 stocks) for rebalancing

---

## Quick Start

### Manual Execution

```bash
# Activate virtual environment
source .venv/bin/activate

# Run the filter notebook
jupyter notebook weekly_smart_beta_filter.ipynb
```

Or execute via command line:

```bash
chmod +x run_weekly_filter.sh
./run_weekly_filter.sh
```

---

## Automated Scheduling

### Option 1: Cron (macOS/Linux)

1. Make the script executable:
```bash
chmod +x run_weekly_filter.sh
```

2. Edit crontab:
```bash
crontab -e
```

3. Add this line to run every Monday at 9 AM:
```cron
0 9 * * 1 cd /Users/dinhhanhduyen/GitHub/dhdkafi-documents && ./run_weekly_filter.sh
```

### Option 2: GitHub Actions (Cloud)

Create `.github/workflows/weekly_filter.yml`:

```yaml
name: Weekly Smart Beta Filter

on:
  schedule:
    - cron: '0 1 * * 1'  # Every Monday at 1 AM UTC
  workflow_dispatch:  # Manual trigger

jobs:
  run-filter:
    runs-on: ubuntu-latest
    
    steps:
      - name: Checkout repository
        uses: actions/checkout@v3
      
      - name: Set up Python
        uses: actions/setup-python@v4
        with:
          python-version: '3.12'
      
      - name: Install dependencies
        run: |
          python -m pip install --upgrade pip
          pip install -r requirements.txt
      
      - name: Run weekly filter
        run: |
          jupyter nbconvert --to notebook --execute weekly_smart_beta_filter.ipynb
      
      - name: Upload results
        uses: actions/upload-artifact@v3
        with:
          name: weekly-filter-results
          path: weekly_filters/
```

### Option 3: Launchd (macOS recommended)

1. Create plist file: `~/Library/LaunchAgents/com.smartbeta.weeklyfilter.plist`

```xml
<?xml version="1.0" encoding="UTF-8"?>
<!DOCTYPE plist PUBLIC "-//Apple//DTD PLIST 1.0//EN" "http://www.apple.com/DTDs/PropertyList-1.0.dtd">
<plist version="1.0">
<dict>
    <key>Label</key>
    <string>com.smartbeta.weeklyfilter</string>
    
    <key>ProgramArguments</key>
    <array>
        <string>/Users/dinhhanhduyen/GitHub/dhdkafi-documents/run_weekly_filter.sh</string>
    </array>
    
    <key>WorkingDirectory</key>
    <string>/Users/dinhhanhduyen/GitHub/dhdkafi-documents</string>
    
    <key>StartCalendarInterval</key>
    <dict>
        <key>Weekday</key>
        <integer>1</integer>  <!-- Monday -->
        <key>Hour</key>
        <integer>9</integer>
        <key>Minute</key>
        <integer>0</integer>
    </dict>
    
    <key>StandardOutPath</key>
    <string>/Users/dinhhanhduyen/GitHub/dhdkafi-documents/weekly_filters/logs/stdout.log</string>
    
    <key>StandardErrorPath</key>
    <string>/Users/dinhhanhduyen/GitHub/dhdkafi-documents/weekly_filters/logs/stderr.log</string>
</dict>
</plist>
```

2. Load the launch agent:
```bash
launchctl load ~/Library/LaunchAgents/com.smartbeta.weeklyfilter.plist
```

3. Test immediately (don't wait for Monday):
```bash
launchctl start com.smartbeta.weeklyfilter
```

---

## Filter Logic

### Data Sources
- **Required**: `data/2025-10-09/fundamental_features_stock.csv`
- **Required**: `data/2025-10-09/stock_ohlcv.csv` (for PE, PNL, Trade Value filters)

### FILTER 1 (Smart Beta Criteria)

✅ **Implemented**:
1. Blacklist removal (ROS, FLC, HAI, GAB, ITA, DLG)
2. Exchange filter (HOSE, HNX only)
3. IPO > 3 years
4. Valid financials (positive equity/assets)
5. PE ratio (0 ≤ PE < 15)
6. Min trade value ≥ 0.0015 (volume * price / total assets)

⚠️ **Pending** (require historical data):
7. YOC3Y_A ≥ 0.01 (3-year dividend yield)
8. DEBT_3YG < 0 (decreasing debt)
9. 3Y_AFCFOE < 0.1 (financing CF / equity)
10. SE12QG < 1.0 (12-quarter equity growth)

### FILTER 2 (Price Momentum)

✅ PNL ≥ -0.2 (remove stocks with >20% drawdown from period start)

### Ranking Algorithm

**Composite Score** = Quality factors + Growth factors + Cash flow - Leverage penalty

- **Quality** (30x weight): ROE, ROA, profit margins
- **Growth** (10x weight): Revenue growth, profit growth
- **Cash Flow** (10x weight): OCF / Assets
- **F-Score** (1x weight): Piotroski score
- **Leverage penalty** (-0.5x): Debt/Equity ratio

### Output

Top 5-10 stocks with equal weighting.

---

## Output Structure

```
weekly_filters/
├── 2024-W43/
│   ├── selected_stocks_2024-10-21.csv      # Top picks
│   ├── filtered_stocks_2024-10-21.csv      # All passing stocks
│   ├── summary_2024-10-21.txt              # Report
│   └── executed_filter_2024-10-21.ipynb    # Executed notebook
└── logs/
    ├── filter_2024-10-21.log
    ├── stdout.log
    └── stderr.log
```

---

## Configuration

Edit `weekly_smart_beta_filter.ipynb` cell 2:

```python
# Data source
USE_BIGQUERY = False  # Set to True for BigQuery
DATA_PATH = '.'

# Smart Beta parameters
BLACKLIST = ['ROS', 'FLC', 'HAI', 'GAB', 'ITA', 'DLG']
TARGET_EXCHANGES = ['HOSE', 'HNX']
MIN_PORTFOLIO_SIZE = 5
MAX_PORTFOLIO_SIZE = 10

# Filter thresholds
PE_MIN = 0.0
PE_MAX = 15.0
MIN_PNL = -0.2
IPO_MIN_YEARS = 3
```

---

## Monitoring

### Check Logs

```bash
# Latest run log
tail -f weekly_filters/logs/filter_$(date +%Y-%m-%d).log

# Cron execution logs (if using cron)
tail -f weekly_filters/logs/stdout.log
tail -f weekly_filters/logs/stderr.log
```

### Verify Output

```bash
# List recent weeks
ls -lh weekly_filters/

# View latest selection
cat weekly_filters/2024-W43/selected_stocks_*.csv | column -t -s,

# Read summary
cat weekly_filters/2024-W43/summary_*.txt
```

---

## Portfolio Rebalancing Workflow

1. **Monday 9 AM**: Automated filter runs
2. **Review**: Check `selected_stocks_*.csv` for new picks
3. **Compare**: Diff against previous week's selection
4. **Rebalance**: Execute trades if portfolio changes
5. **Record**: Log portfolio weights and returns

### Comparison Script

```bash
# Compare this week vs last week
week_current=$(date +%Y-W%U)
week_previous=$(date -v-7d +%Y-W%U)

echo "Current week ($week_current):"
cat "weekly_filters/${week_current}/selected_stocks_"*.csv | head -20

echo -e "\nPrevious week ($week_previous):"
cat "weekly_filters/${week_previous}/selected_stocks_"*.csv | head -20
```

---

## Troubleshooting

### Issue: Script doesn't run

```bash
# Check cron is running
ps aux | grep cron

# Check launchd agent status
launchctl list | grep smartbeta

# Test script manually
./run_weekly_filter.sh
```

### Issue: Missing price data

If `stock_ohlcv.csv` is not available, the filter will skip:
- PE ratio filter
- PNL momentum filter

To enable these filters:
1. Provide `stock_ohlcv.csv` with columns: `sec_cd`, `date`, `close`, `volume`
2. Or set `USE_BIGQUERY = True` and query from BigQuery

### Issue: Historical factors missing

Factors requiring 3-year time series (YOC3Y_A, DEBT_3YG, etc.) need historical data.

Solution:
1. Query 3 years of `fundamental_features_stock` data
2. Compute rolling metrics in separate preprocessing step
3. Merge with latest fundamentals before filtering

---

## Next Steps

### Phase 1: Current (Manual + Partial Filters)
✅ Weekly execution with available data
✅ Core quality/growth/cash flow factors
⚠️ Manual price data updates

### Phase 2: Price Data Integration
- [ ] Automate OHLCV data fetch
- [ ] Enable PE and PNL filters
- [ ] Add min trade value filter

### Phase 3: Historical Factors
- [ ] 3-year dividend history (YOC3Y_A)
- [ ] 3-year debt trend (DEBT_3YG)
- [ ] 12-quarter equity growth (SE12QG)
- [ ] 3-year financial CF ratio (3Y_AFCFOE)

### Phase 4: Enhancements
- [ ] Email/Slack notifications on completion
- [ ] Portfolio comparison visualization
- [ ] Backtest results tracking
- [ ] Risk metrics (volatility, beta, Sharpe)

---

## References

- **Smart Beta Criteria**: See `smart_beta.md`
- **Data Query**: See `query_data.ipynb`
- **Full Selection Logic**: See `smart_beta_stock_selection.ipynb`
- **Version Control**: See `version-control-standards.md`

---

**Maintainer**: Data Science Team  
**Last Updated**: 2024-10-21  
**Version**: 1.0
