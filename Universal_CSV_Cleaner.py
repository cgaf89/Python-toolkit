import argparse
import re
from pathlib import Path
import numpy as np
import pandas as pd


def load_data(path: Path) -> pd.DataFrame:
    ext = path.suffix.lower()
    if ext == ".csv":
        return pd.read_csv(path, low_memory=False)
    if ext in {".tsv", ".txt"}:
        return pd.read_csv(path, sep="\t", low_memory=False)
    if ext in {".xls", ".xlsx"}:
        return pd.read_excel(path)
    if ext == ".json":
        return pd.read_json(path)
    raise ValueError(f"Unsupported file type: {ext}. Use CSV, TSV, Excel, or JSON.")


def save_data(df: pd.DataFrame, path: Path) -> None:
    ext = path.suffix.lower()
    if ext == ".csv":
        df.to_csv(path, index=False)
    elif ext in {".tsv", ".txt"}:
        df.to_csv(path, sep="\t", index=False)
    elif ext in {".xls", ".xlsx"}:
        df.to_excel(path, index=False)
    elif ext == ".json":
        df.to_json(path, orient="records", indent=2)
    else:
        df.to_csv(path.with_suffix(".csv"), index=False)


def clean_dataset(
    input_file: str,
    output_file: str = None,
    num_fill: str = "median",      # 'median', 'mean', 'zero', 'drop', or 'none'
    cat_fill: str = "unknown",     # 'mode', 'unknown', 'drop', or 'none'
    empty_col_thresh: float = 0.85 # Drop columns missing >85% of values
) -> pd.DataFrame:
    in_path = Path(input_file)
    df = load_data(in_path)
    start_rows, start_cols = df.shape

    # 1. Standardize column names to snake_case and deduplicate headers
    seen = {}
    new_cols = []
    for col in df.columns:
        clean_col = re.sub(r"[^a-zA-Z0-9]+", "_", str(col).strip().lower()).strip("_") or "col"
        if clean_col in seen:
            seen[clean_col] += 1
            clean_col = f"{clean_col}_{seen[clean_col]}"
        else:
            seen[clean_col] = 0
        new_cols.append(clean_col)
    df.columns = new_cols

    # 2. Drop completely empty rows/columns and sparse columns
    df.dropna(how="all", axis=0, inplace=True)
    df.dropna(how="all", axis=1, inplace=True)
    min_valid = int((1 - empty_col_thresh) * len(df))
    df.dropna(thresh=min_valid, axis=1, inplace=True)

    # 3. Clean text strings and convert disguised nulls to NaN
    null_tokens = {"", "na", "n/a", "null", "none", "nan", "?", "-", "--"}
    obj_cols = df.select_dtypes(include=["object", "string"]).columns

    for col in obj_cols:
        s = df[col].where(df[col].notna(), np.nan)
        s = s.astype(str).str.strip().str.replace(r"\s+", " ", regex=True)
        df[col] = s.where(~s.str.lower().isin(null_tokens), np.nan)

    # 4. Auto-convert numeric strings (e.g., "$1,250.00", "42%") and date strings
    for col in df.select_dtypes(include=["object", "string"]).columns:
        non_null = df[col].dropna()
        if non_null.empty:
            continue

        # Check numeric
        stripped_num = non_null.str.replace(r"[$,%\s]", "", regex=True)
        parsed_num = pd.to_numeric(stripped_num, errors="coerce")
        if parsed_num.notna().mean() > 0.85:
            df[col] = pd.to_numeric(
                df[col].str.replace(r"[$,%\s]", "", regex=True), errors="coerce"
            )
            continue

        # Check dates
        if non_null.str.contains(r"[-/]", regex=True).mean() > 0.70:
            parsed_date = pd.to_datetime(non_null, errors="coerce", format="mixed")
            if parsed_date.notna().mean() > 0.80:
                df[col] = pd.to_datetime(df[col], errors="coerce", format="mixed")

    # 5. Remove exact duplicate rows
    dupes = df.duplicated().sum()
    df.drop_duplicates(inplace=True)

    # 6. Handle missing values
    num_cols = df.select_dtypes(include=[np.number]).columns
    cat_cols = df.select_dtypes(include=["object", "string", "category"]).columns

    if num_fill == "median":
        df[num_cols] = df[num_cols].fillna(df[num_cols].median())
    elif num_fill == "mean":
        df[num_cols] = df[num_cols].fillna(df[num_cols].mean())
    elif num_fill == "zero":
        df[num_cols] = df[num_cols].fillna(0)
    elif num_fill == "drop":
        df.dropna(subset=num_cols, inplace=True)

    if cat_fill == "mode":
        for col in cat_cols:
            modes = df[col].mode()
            if not modes.empty:
                df[col] = df[col].fillna(modes.iloc[0])
    elif cat_fill == "unknown":
        df[cat_cols] = df[cat_cols].fillna("Unknown")
    elif cat_fill == "drop":
        df.dropna(subset=cat_cols, inplace=True)

    df.reset_index(drop=True, inplace=True)

    # 7. Save output
    out_path = Path(output_file) if output_file else in_path.with_name(f"{in_path.stem}_cleaned{in_path.suffix}")
    save_data(df, out_path)

    print(f"File: {in_path.name} -> {out_path.name}")
    print(f"Rows: {start_rows} -> {len(df)} (Removed {dupes} duplicates)")
    print(f"Cols: {start_cols} -> {df.shape[1]}")
    return df


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Universal tabular data cleaner.")
    parser.add_argument("input", help="Path to raw CSV, TSV, Excel, or JSON file")
    parser.add_argument("-o", "--output", help="Optional output file path")
    parser.add_argument("--num-fill", default="median", choices=["median", "mean", "zero", "drop", "none"])
    parser.add_argument("--cat-fill", default="unknown", choices=["mode", "unknown", "drop", "none"])
    args = parser.parse_args()

    clean_dataset(args.input, args.output, args.num_fill, args.cat_fill)
