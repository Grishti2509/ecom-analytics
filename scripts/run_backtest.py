import sys

from ecom.backtest import backtest_summary
from ecom.cleaning import load_and_clean

path = sys.argv[1] if len(sys.argv) > 1 else "data/demo/demo_orders.csv"
table = backtest_summary(load_and_clean(path))
print(table.round(3).to_string(index=False))
