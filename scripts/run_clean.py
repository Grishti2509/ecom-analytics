from ecom.cleaning import load_and_clean

sales = load_and_clean("data/raw/data.csv")
print(sales.shape)
sales.to_csv("data/processed/sales_clean.csv", index=False)
