import pandas as pd

from data_studio.profiling import profile


def test_profile_counts_missing_duplicates_and_unique():
    df = pd.DataFrame({"x": [1.0, None, 3.0, 3.0], "city": ["A", "B", None, None]})

    result = profile(df)

    assert (result.rows, result.columns, result.duplicates) == (4, 2, 1)
    assert result.column_summary.loc["x", "missing"] == 1
    assert result.column_summary.loc["city", "missing_pct"] == 50.0
    assert result.column_summary.loc["x", "unique"] == 2
    assert list(result.describe.columns) == ["x"]


def test_profile_without_numeric_columns_has_empty_describe():
    result = profile(pd.DataFrame({"city": ["A", "B"]}))

    assert result.describe.empty
    assert result.duplicates == 0
