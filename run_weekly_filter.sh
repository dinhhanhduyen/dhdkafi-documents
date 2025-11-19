#!/bin/bash
# Weekly Smart Beta Stock Filter Runner
# Schedule this script to run every Monday at 9 AM using cron

set -e  # Exit on error

# Configuration
NOTEBOOK_PATH="/Users/dinhhanhduyen/GitHub/dhdkafi-documents/weekly_smart_beta_filter.ipynb"
VENV_PATH="/Users/dinhhanhduyen/GitHub/dhdkafi-documents/.venv"
LOG_DIR="weekly_filters/logs"
RUN_DATE=$(date +%Y-%m-%d)
RUN_WEEK=$(date +%Y-W%U)

# Create log directory
mkdir -p "$LOG_DIR"

# Activate virtual environment
source "${VENV_PATH}/bin/activate"

# Run notebook
echo "=========================================="
echo "Smart Beta Weekly Filter"
echo "Date: ${RUN_DATE}"
echo "Week: ${RUN_WEEK}"
echo "=========================================="

jupyter nbconvert --to notebook --execute \
  --output "weekly_filters/${RUN_WEEK}/executed_filter_${RUN_DATE}.ipynb" \
  "$NOTEBOOK_PATH" \
  2>&1 | tee "${LOG_DIR}/filter_${RUN_DATE}.log"

if [ $? -eq 0 ]; then
    echo "✓ Filter completed successfully"
    echo "✓ Log saved: ${LOG_DIR}/filter_${RUN_DATE}.log"
else
    echo "✗ Filter failed - check log for details"
    exit 1
fi

# Optional: Send notification (uncomment if needed)
# osascript -e 'display notification "Weekly stock filter completed" with title "Smart Beta"'

echo "=========================================="
echo "Next run: $(date -v+7d +%Y-%m-%d)"
echo "=========================================="
