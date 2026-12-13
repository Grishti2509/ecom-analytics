import pandas as pd
from django import forms

REQUIRED_COLUMNS = [
    "InvoiceNo", "StockCode", "Description", "Quantity",
    "InvoiceDate", "UnitPrice", "CustomerID", "Country",
]
MAX_SIZE_MB = 50


class UploadForm(forms.Form):
    file = forms.FileField(label="Orders CSV file")

    def clean_file(self):
        f = self.cleaned_data["file"]

        if not f.name.lower().endswith(".csv"):
            raise forms.ValidationError("Please upload a .csv file.")
        if f.size > MAX_SIZE_MB * 1024 * 1024:
            raise forms.ValidationError(
                f"File is larger than {MAX_SIZE_MB} MB.")

        try:
            header = pd.read_csv(f, encoding="ISO-8859-1", nrows=0)
        except Exception:
            raise forms.ValidationError("Could not read this file as a CSV.")
        f.seek(0)  # rewind so the file can be read again later

        missing = [c for c in REQUIRED_COLUMNS if c not in header.columns]
        if missing:
            raise forms.ValidationError(
                "Missing columns: " + ", ".join(missing))
        return f
