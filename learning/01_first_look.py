import pandas as pd

df = pd.read_csv("data/raw/data.csv", encoding="ISO-8859-1")

print("--- shape (rows, columns) ---")
print(df.shape)

print("\n--- first 5 rows ---")
print(df.head())

print("\n--- column types and non-null counts ---")
df.info()

print("\n--- missing values per column ---")
print(df.isna().sum())

print("\n--- exact duplicate rows ---")
print(df.duplicated().sum())

print("\n--- summary of number columns ---")
print(df.describe())
