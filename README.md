# Predictive E-Commerce Sales, Cohort Retention and Inventory Optimization System

A Python project that turns a year of raw e-commerce orders into decisions: which
products to reorder and when, which customers are worth keeping, and how a
data-driven reorder rule compares with a fixed one. It has a data engine
(Pandas, NumPy, Matplotlib) and a Django dashboard on top of it.

![Overview](docs/screenshots/overview.png)

## What it does

- **Cleans messy order data** (duplicates, cancellations, non-product lines, missing customer IDs).
- **Sets reorder points** per product from weekly demand: forecast demand over the supplier lead time, plus safety stock for a chosen service level.
- **Flags every product** as *Reorder now*, *At risk* or *OK*, with a suggested order quantity and a projected stockout date.
- **Segments customers** with RFM scoring and measures **cohort retention**.
- **Backtests** the dynamic reorder policy against fixed-buffer rules at equal holding cost.
- **Serves it all in a web dashboard** with logins, roles, CSV upload, filters and CSV export.

## Key findings (UCI Online Retail data, Dec 2010 to Dec 2011)

- 831 of 3,786 products (22%) make 80% of revenue, and the top 10% of products make about 60%.
- Customer revenue is just as concentrated: the top 10% of customers bring in about 60% of revenue, and the "Champions" segment (26% of customers) brings in 68%.
- **Backtest:** at about £60k a year in holding cost, the dynamic reorder policy supplied about 78% of demand, against about 60% for a fixed-buffer rule at the same cost. No fixed rule up to 6 weeks of buffer (about £152k a year) got above 71%.
- **Cohort retention:** about 14% to 24% of new customers order again in their second month, and roughly 20% to 27% are still buying in later months. Retention rises for every cohort in November, so the calendar matters as well as customer age.

![Backtest on the real data](docs/screenshots/backtest.png)

## The dashboard

The screenshots below use the bundled **synthetic demo dataset**, except the backtest above, which was run on the real data.

| Page | What it shows |
|---|---|
| Overview | Counts of products by flag, and a Pareto chart of revenue concentration |
| Reorder list | Every product with stock, reorder point, order quantity and projected stockout date. Filter by flag and ABC class, then download the filtered list as CSV |
| Product page | One product's numbers and its weekly demand chart (average, normal range, 4-week average) |
| Customers | RFM segments and a cohort retention heatmap |
| Backtest | Dynamic policy against fixed-buffer rules: fill rate and holding cost |
| Upload data | Analysts can upload their own orders CSV, which is validated and then analysed |

![Reorder list](docs/screenshots/reorder-list.png)
![Product page](docs/screenshots/product.png)
![Customers](docs/screenshots/customers.png)

### Roles

| Role | Can do |
|---|---|
| Admin (Django superuser) | Everything, plus managing users at `/admin/` |
| Analyst (group) | View every page and upload data |
| Viewer (group) | View every page, filter, and download CSV |

The uploaded dataset is shared: when an analyst uploads a file, every user sees it.
Charts are drawn in memory with Matplotlib and served as PNG images, so no image
files are written to disk.

## How the engine works

1. **Cleaning.** Drop exact duplicates, set cancellations aside, keep only positive quantities and prices, keep only real product codes (5-digit SKUs), and remove sales that were later cancelled by a matching cancellation. This leaves 519,421 order lines, 3,786 products and about 4,300 known customers.
2. **Weekly demand.** Daily demand is very lumpy (the shop never trades on Saturday and closes over Christmas), so demand is aggregated per product per week.
3. **Forecast.** Five simple forecasts were compared on mean absolute error. The 8-week median was the most accurate (error about 0.80 of mean demand, against 0.88 for a 4-week mean) and is less distorted by one-off bulk orders.
4. **Reorder point.** `forecast x lead time + z x sigma x sqrt(lead time)`, with `z` from the chosen service level (98% by default) and sigma the standard deviation of weekly demand, capped at the 99th percentile of selling weeks.
5. **Flags.** Compare stock plus on-order stock with the reorder point.
6. **Backtest.** Replay each product's weekly demand with a 1-week lead time, once under the dynamic policy and once under fixed buffers of 0 to 6 weeks, and compare fill rate with holding cost.

## Limitations

- **The dataset has no inventory records, so stock on hand is simulated.** The flags show how the method behaves, not what a real warehouse holds.
- Holding cost is assumed to be 20% of stock value per year, valued at each product's median selling price, because purchase prices are not in the data.
- Supplier lead time is assumed to be 1 week.
- Demand is lumpy, not normal, so real fill rates fall below the nominal service level (the backtest shows this).
- One year of data cannot show how demand behaves across a full seasonal cycle, for example after Christmas.
- The cohort for December 2010 contains customers who were already buying, so its retention is inflated.

## Run it locally

You need Python 3.11 or newer. PostgreSQL is optional: without `DATABASE_URL` the app uses SQLite.

```bash
git clone https://github.com/Grishti2509/ecom-analytics.git
cd ecom-analytics
python -m venv .venv
.venv\Scripts\activate          # Windows. On macOS/Linux: source .venv/bin/activate
pip install -r requirements.txt
pip install -e .
```

Create a `.env` file from the template (`.env.example`) and fill it in:

```
DJANGO_SECRET_KEY='any-long-random-string'
DJANGO_DEBUG=1
```

Generate a key with:
`python -c "from django.core.management.utils import get_random_secret_key; print(get_random_secret_key())"`

Then set up the database and start the server:

```bash
python manage.py migrate
python manage.py create_roles
python manage.py createsuperuser
python manage.py runserver
```

Open http://127.0.0.1:8000/ and log in. To try the roles, create two users in the
admin site (`/admin/`) and put one in the **Analyst** group and one in **Viewer**.
The dashboard opens on the bundled synthetic demo data (`data/demo/demo_orders.csv`).

To use the real data, download the **Online Retail** dataset from Kaggle or the UCI
Machine Learning Repository, save it as `data/raw/data.csv`, and either upload it
through the dashboard as an analyst or run the scripts in `scripts/`.

### Tests

```bash
python -m pytest              # 14 tests for the data code
python manage.py test dashboard   # 11 tests for the web app
```

### Hosting

The settings are production-ready (everything secret comes from environment variables,
static files are served by WhiteNoise, gunicorn is the server) and `build.sh` is
set up for a Render-style host. The project is not currently hosted.

## Project layout

```
src/ecom/        cleaning, inventory maths, forecasts, backtest, engine, customers, charts
dashboard/       the Django app: views, forms, roles, templates, tests
config/          Django settings and URLs
scripts/         command-line runners for each stage
learning/        step-by-step exploration scripts, kept as a record of how it was built
tests/           pytest tests for the data code
data/demo/       small synthetic dataset so the project runs without downloading anything
docs/            screenshots
```

## Tools

Python 3.11, pandas, NumPy, Matplotlib, Django 5.2 (LTS), PostgreSQL (SQLite fallback), pytest.
