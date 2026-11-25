"""Powtarzalnie „brudzi” California Housing: python scripts/make_reference_dataset.py [źródło] [cel]."""
import sys
from pathlib import Path

import numpy as np
import pandas as pd

SEED = 2025
MISSING_NUMERIC = ("median_income", 40)
MISSING_TEXT = ("ocean_proximity", 30)
DUPLICATES = 25
NEGATIVE_POPULATION = 15
LATITUDE_OUT_OF_RANGE = 10  # Kalifornia: ok. 32.5–42.0
TEXT_IN_NUMERIC = ("total_rooms", 20)
OUTLIERS = ("housing_median_age", 8)  # źródło: 1–52, granice IQR 1.5 ≈ −10.5…65.5 – brak naturalnych outlierów
TEXT_TOKENS = ["?", "brak", "abc", "1 234"]  # celowo nie "n/a"/"NA" – pandas czyta je jako NaN już przy wczytaniu


def make_dirty(original: pd.DataFrame, seed: int = SEED) -> tuple[pd.DataFrame, dict[str, int]]:
    """Each problem lands on its own rows (no overlap), so the counts can be checked exactly."""
    rng = np.random.default_rng(seed)
    df = original.copy()
    sizes = [MISSING_NUMERIC[1], MISSING_TEXT[1], DUPLICATES, NEGATIVE_POPULATION,
             LATITUDE_OUT_OF_RANGE, TEXT_IN_NUMERIC[1], OUTLIERS[1]]
    clean_rows = df.index[df.notna().all(axis=1)]
    picked = np.split(rng.choice(clean_rows, sum(sizes), replace=False), np.cumsum(sizes)[:-1])
    nan_rows, text_nan_rows, dup_rows, pop_rows, lat_rows, text_rows, outlier_rows = picked

    df.loc[nan_rows, MISSING_NUMERIC[0]] = np.nan
    df.loc[text_nan_rows, MISSING_TEXT[0]] = np.nan
    df.loc[pop_rows, "population"] = -df.loc[pop_rows, "population"]
    df.loc[lat_rows, "latitude"] = rng.uniform(45, 60, len(lat_rows)).round(2)
    df.loc[outlier_rows, OUTLIERS[0]] = rng.integers(150, 300, len(outlier_rows)).astype(float)
    df[TEXT_IN_NUMERIC[0]] = df[TEXT_IN_NUMERIC[0]].astype(object)  # pandas 3 refuses str in a float column
    df.loc[text_rows, TEXT_IN_NUMERIC[0]] = rng.choice(TEXT_TOKENS, len(text_rows))
    # A duplicate lands right after its source row.
    df = pd.concat([df, df.loc[dup_rows]]).sort_index(kind="stable").reset_index(drop=True)

    counts = {
        f"braki liczbowe ({MISSING_NUMERIC[0]}, podłożone)": MISSING_NUMERIC[1],
        "braki liczbowe (total_bedrooms, już w źródle)": int(original["total_bedrooms"].isna().sum()),
        f"braki tekstowe ({MISSING_TEXT[0]})": MISSING_TEXT[1],
        "pełne duplikaty": DUPLICATES,
        "ujemna populacja": NEGATIVE_POPULATION,
        "latitude poza Kalifornią": LATITUDE_OUT_OF_RANGE,
        f"tekst w kolumnie liczbowej ({TEXT_IN_NUMERIC[0]})": TEXT_IN_NUMERIC[1],
        f"outliery IQR ({OUTLIERS[0]})": OUTLIERS[1],
    }
    return df, counts


def main(argv: list[str]) -> None:
    source = Path(argv[0] if argv else "data/housing_original.csv")
    target = Path(argv[1] if len(argv) > 1 else "data/housing_dirty.csv")
    dirty, counts = make_dirty(pd.read_csv(source))
    dirty.to_csv(target, index=False)
    print(f"Zapisano {target} ({len(dirty)} wierszy, seed {SEED}). Podłożone problemy:")
    for name, count in counts.items():
        print(f"  {name}: {count}")


if __name__ == "__main__":
    main(sys.argv[1:])
