import pandas as pd
import pytest

from data_studio import cleaning
from data_studio.errors import DataError


def frame() -> pd.DataFrame:
    return pd.DataFrame(
        {
            "id": [1, 2, 2, 3, 4, 5],
            "x": [1.0, None, None, 3.0, 4.0, 100.0],
            "city": ["A", "B", "B", None, "A", "C"],
            "raw": ["1", "2", "2", "abc", None, "5"],
        }
    )


@pytest.mark.parametrize(
    ("operation", "params", "changed", "affected"),
    [
        (cleaning.drop_duplicates, {}, None, 1),
        (cleaning.drop_duplicates, {"subset": ["city"]}, None, 2),
        (cleaning.drop_missing, {"columns": ["x"]}, None, 2),
        (cleaning.fill_missing, {"column": "x", "strategy": "mean"}, "x", 2),
        (cleaning.fill_missing, {"column": "x", "strategy": "median"}, "x", 2),
        (cleaning.fill_missing, {"column": "city", "strategy": "mode"}, "city", 1),
        (cleaning.fill_missing, {"column": "city", "strategy": "constant", "value": "?"}, "city", 1),
        (cleaning.to_numeric, {"column": "raw"}, "raw", 1),
        (cleaning.apply_range, {"column": "x", "action": "nan", "maximum": 10}, "x", 1),
        (cleaning.apply_range, {"column": "x", "action": "clip", "minimum": 2, "maximum": 10}, "x", 2),
        (cleaning.apply_range, {"column": "x", "action": "drop", "minimum": 2}, None, 1),
        (cleaning.handle_outliers, {"column": "x", "action": "clip"}, "x", 1),
        (cleaning.handle_outliers, {"column": "x", "action": "drop"}, None, 1),
    ],
)
def test_operation_reports_affected_and_leaves_input_and_other_columns(operation, params, changed, affected):
    df = frame()
    original = df.copy()

    result, count = operation(df, **params)

    assert count == affected
    pd.testing.assert_frame_equal(df, original)
    others = [c for c in df.columns if c != changed]
    pd.testing.assert_frame_equal(result[others], original.loc[result.index, others])
    if changed is None:  # row-removing operations
        assert len(result) == len(df) - affected


def test_drop_duplicates_removes_only_exact_pair():
    df = pd.DataFrame({"a": [1, 1, 1], "b": ["x", "x", "y"]})

    result, removed = cleaning.drop_duplicates(df)

    assert removed == 1
    assert result.to_dict("list") == {"a": [1, 1], "b": ["x", "y"]}


def test_fill_missing_values():
    df = frame()
    assert cleaning.fill_missing(df, "x", "median")[0]["x"].tolist() == [1.0, 3.5, 3.5, 3.0, 4.0, 100.0]
    assert cleaning.fill_missing(df, "city", "mode")[0].loc[3, "city"] in ("A", "B")


def test_to_numeric_converts_text_and_counts_only_new_missing():
    result, count = cleaning.to_numeric(frame(), "raw")

    assert pd.api.types.is_numeric_dtype(result["raw"])
    assert result["raw"].isna().sum() == 2  # "abc" (counted) + an existing gap (not counted)
    assert count == 1


def test_range_mask_detects_without_changing_data():
    df = frame()
    original = df.copy()

    mask = cleaning.range_mask(df, "x", minimum=0, maximum=10)

    assert mask.tolist() == [False, False, False, False, False, True]
    pd.testing.assert_frame_equal(df, original)


def test_iqr_rule_preview_and_flag():
    df = frame()

    rule = cleaning.iqr_rule(df, "x")
    result, count = cleaning.handle_outliers(df, "x", "flag")

    assert (rule.q1, rule.q3) == (2.5, 28.0)
    assert rule.upper == 28.0 + 1.5 * 25.5
    assert count == 1
    assert result["x_outlier"].tolist() == [False] * 5 + [True]
    pd.testing.assert_frame_equal(result.drop(columns="x_outlier"), df)


def test_constant_column_has_no_outliers():
    df = pd.DataFrame({"x": [5.0, 5.0, 5.0, 5.0, 9.0]})
    assert cleaning.handle_outliers(df, "x", "drop")[1] == 0


@pytest.mark.parametrize(
    ("operation", "params", "fragment"),
    [
        (cleaning.fill_missing, {"column": "city", "strategy": "mean"}, "nie jest liczbowa"),
        (cleaning.fill_missing, {"column": "city", "strategy": "constant"}, "wymaga wartości"),
        (cleaning.fill_missing, {"column": "x", "strategy": "magic"}, "Nieznana"),
        (cleaning.drop_missing, {"columns": ["nope"]}, "nie istnieje"),
        (cleaning.apply_range, {"column": "x", "action": "nan"}, "nie ma granic"),
        (cleaning.apply_range, {"column": "x", "action": "nan", "minimum": 5, "maximum": 1}, "większe od maksimum"),
        (cleaning.apply_range, {"column": "raw", "action": "nan", "minimum": 0}, "nie jest liczbowa"),
        (cleaning.handle_outliers, {"column": "x", "action": "flag", "factor": 0}, "dodatni"),
    ],
)
def test_invalid_parameters_raise_data_error(operation, params, fragment):
    with pytest.raises(DataError, match=fragment):
        operation(frame(), **params)


def test_fill_missing_on_empty_column_raises():
    with pytest.raises(DataError, match="nie ma żadnych wartości"):
        cleaning.fill_missing(pd.DataFrame({"x": [None, None]}, dtype=float), "x", "median")
