# E-Commerce Sales, Retention and Inventory Analytics

Turns a raw order log into (1) reorder recommendations for each product,
(2) customer segments and cohort retention, and (3) a backtest showing how
the recommendations would have performed on past data.

Built with Pandas, NumPy and Matplotlib. A Django dashboard is in progress.

## What it does

- **Cleaning:** removes duplicates, cancelled orders, non-product codes
  (postage, fees) and stock adjustments from the raw log.
- **Inventory:** weekly demand per product, 8-week median forecast, safety stock
  and reorder point from forecast error, A/B/C classes, and flags
  (Reorder now / At risk / OK) with order quantities and projected stockout dates.
- **Customers:** RFM scores and segments, monthly cohort retention heatmap.
- **Backtest:** replays a year of history under a fixed-buffer rule and under the
  dynamic policy, comparing fill rate, stockouts and holding cost.

## Key findings (UCI Online Retail data, Dec 2010 to Dec 2011)

- 831 of 3,786 products (22%) make 80% of revenue, and the top 10% of products
  make about 60%.
- Customer revenue is just as concentrated: the top 10% of customers bring in
  about 60% of revenue, and the "Champions" segment (26% of customers) brings in 68%.
- Backtest: at about £60k a year in holding cost, the dynamic reorder policy
  supplied about 78% of demand, against about 60% for a fixed-buffer rule at the
  same cost (interpolated between 2 and 3 weeks of buffer). No fixed rule up to
  6 weeks of buffer (about £152k a year) got above 71%.
- Cohort retention: about 14% to 24% of new customers order again in their second
  month, and roughly 20% to 27% are still buying in later months. Retention rises
  for every cohort in November, so the calendar matters as well as customer age.

## Project layout

    src/ecom/      cleaning, inventory, backtest, engine, customers, charts, demo_data
    scripts/       runnable scripts (engine, charts, demo data)
    learning/      step-by-step exploration scripts
    tests/         pytest tests
    data/demo/     small synthetic dataset for trying the project

## How to run

    python -m venv .venv
    .venv\Scripts\activate          (Mac/Linux: source .venv/bin/activate)
    pip install -r requirements.txt
    pip install -e .
    python scripts/make_demo_csv.py
    python scripts/check_demo.py
    pytest

To use the real data, download the Online Retail dataset (see Data) and save it
as `data/raw/data.csv`, then run `python scripts/run_engine.py`.

## Limitations and assumptions

- The dataset has no stock-on-hand numbers, so current stock is **simulated**
  from the backtest. Replace it with real stock levels for real use.
- Assumes a 1-week supplier lead time for every product and a 20% yearly holding
  cost. Both are assumptions, not measurements.
- Only one year of data, so seasonality cannot be learned. Demand after the
  November peak is uncertain.
- Sales are not the same as demand: weeks when a product was out of stock look
  like low demand.
- The 98% service-level target is not reached in practice (fill rate is lower),
  because demand is lumpy rather than bell-shaped.
- The demo dataset is synthetic. Its numbers are not real results.

## Data

Online Retail dataset, UCI Machine Learning Repository. Check the licence and
citation requirements on the page you downloaded it from.