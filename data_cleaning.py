"""
Data cleaning module for the APL Logistics dashboard.

Design rule (standing rule from the project): this function must be SAFE TO
RUN ON ANY FILE, clean or not, and running it twice on the same data must
give the same result (idempotent). It NEVER drops a column, even one that
looks like an exact duplicate of another - it only flags duplicates in the
report so a person can see them. It also NEVER adds a new column on its own
(for example, it will not invent a date column) - adding columns is a
separate, manual, approved step, not something this automatic cleaning does.

What it fixes automatically, every time, on any data:
  1. Trims stray leading/trailing/double spaces in every text column.
  2. Fills blank last-name-style fields with "Unknown" (only if that exact
     column exists).
  3. Spots rows where an address field looks shifted (the "state" column
     holds something that looks like a zip code while the real zip code
     field is blank) and marks the state as "Unknown" in just that row,
     because a zip-code-looking value in a state field is not trustworthy -
     it never touches the city field.
  4. Finds column pairs that are 100% identical in value and flags them in
     the report (never removes either column).

Returns the cleaned DataFrame plus a small "report" dictionary that the
dashboard's Data Quality panel reads to show what happened.
"""
import re
import pandas as pd


def _looks_like_zipcode(value) -> bool:
    """True if a value looks like a US zip code (5 digits, or 5+4)."""
    if pd.isna(value):
        return False
    s = str(value).strip()
    return bool(re.fullmatch(r"\d{5}(-\d{4})?", s))


def clean_dataframe(df: pd.DataFrame) -> tuple[pd.DataFrame, dict]:
    df = df.copy()
    report = {
        "rows_in": len(df),
        "columns_in": len(df.columns),
        "whitespace_cells_fixed": 0,
        "missing_names_filled": 0,
        "shifted_address_rows_fixed": 0,
        "duplicate_column_pairs": [],
        "notes": [],
    }

    # 1. Trim whitespace / collapse double spaces in every text column
    text_cols = df.select_dtypes(include="object").columns
    for col in text_cols:
        original = df[col]
        cleaned = original.apply(
            lambda v: re.sub(r"\s+", " ", v.strip()) if isinstance(v, str) else v
        )
        changed = (original.fillna("\0") != cleaned.fillna("\0")).sum()
        if changed:
            report["whitespace_cells_fixed"] += int(changed)
            df[col] = cleaned

    # 2. Fill blank last names, only if that exact column exists
    if "Customer Lname" in df.columns:
        missing = df["Customer Lname"].isna() | (df["Customer Lname"] == "")
        count = int(missing.sum())
        if count:
            df.loc[missing, "Customer Lname"] = "Unknown"
            report["missing_names_filled"] = count

    # 3. Shifted-address detection: State field holds a zip-code-looking
    #    value while the real Zipcode field is blank. Fix the State value
    #    only; the City field is left exactly as-is, by design.
    if "Customer State" in df.columns and "Customer Zipcode" in df.columns:
        shifted = df["Customer State"].apply(_looks_like_zipcode) & df["Customer Zipcode"].isna()
        count = int(shifted.sum())
        if count:
            df.loc[shifted, "Customer State"] = "Unknown"
            report["shifted_address_rows_fixed"] = count

    # 4. Flag (never drop) fully-duplicate column pairs
    cols = list(df.columns)
    checked = set()
    for i, col_a in enumerate(cols):
        for col_b in cols[i + 1:]:
            pair_key = tuple(sorted([col_a, col_b]))
            if pair_key in checked:
                continue
            checked.add(pair_key)
            try:
                if df[col_a].equals(df[col_b]):
                    report["duplicate_column_pairs"].append([col_a, col_b])
            except Exception:
                pass  # columns not directly comparable (e.g. mixed types) - skip quietly

    report["rows_out"] = len(df)
    report["columns_out"] = len(df.columns)
    report["rows_fixed_total"] = report["missing_names_filled"] + report["shifted_address_rows_fixed"]

    if report["columns_out"] != report["columns_in"]:
        # This should never happen - this function must never add/drop columns.
        report["notes"].append(
            "WARNING: column count changed during cleaning - this should never happen, please check data_cleaning.py."
        )

    return df, report
