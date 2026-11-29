#How to Run It

1. Install dependencies (one-time setup):
bash
pip install pandas numpy openpyxl
Use code with caution.
2. Run directly from your terminal on any file:
bash
# Automatically creates messy_sales_cleaned.csv
python cleaner.py messy_sales.csv

# Or specify output path and missing-value rules
python cleaner.py data.xlsx -o clean_data.csv --num-fill zero --cat-fill mode
Use code with caution.
3. Or import it into another Python script / Jupyter Notebook:
python
from cleaner import clean_dataset

df = clean_dataset("raw_data.csv", num_fill="none", cat_fill="none")
Use code with caution.

What Makes It Universal

• Multi-format I/O: Automatically detects and converts .csv, .tsv, .xls, .xlsx, and .json files based on the file extension.
• Safe Header Deduplication: Converts headers to snake_case and automatically numbers duplicate column names (price, price_1) so pandas operations don't collide.
• Non-Destructive Option: Setting --num-fill none and --cat-fill none cleans formatting, types, and duplicates while leaving NaN values intact for downstream machine learning pipelines.
Would you like to add any of these upgrades to the script?
• Batch folder mode to clean an entire directory of CSV/Excel files at once
• Outlier handling (e.g., capping extreme values using the IQR method)
• Encoding auto-detection for legacy CSV files that throw UnicodeDecodeError
