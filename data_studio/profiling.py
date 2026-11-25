from dataclasses import dataclass

import pandas as pd


@dataclass(frozen=True)
class Profile:
    rows: int
    columns: int
    duplicates: int
    column_summary: pd.DataFrame  # index: column; dtype, missing, missing_pct, unique
    describe: pd.DataFrame  # numeric columns only; empty when there are none


def profile(df: pd.DataFrame) -> Profile:
    missing = df.isna().sum()
    column_summary = pd.DataFrame(
        {
            "dtype": df.dtypes.astype(str),
            "missing": missing,
            "missing_pct": (missing / max(len(df), 1) * 100).round(2),
            "unique": df.nunique(),
        }
    )
    numeric = df.select_dtypes("number")
    return Profile(
        rows=len(df),
        columns=df.shape[1],
        duplicates=int(df.duplicated().sum()),
        column_summary=column_summary,
        describe=numeric.describe() if numeric.shape[1] else pd.DataFrame(),
    )
