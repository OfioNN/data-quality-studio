from pathlib import Path

import pytest

from data_studio.cleaning import outlier_mask, range_mask, to_numeric
from data_studio.errors import DataError
from data_studio.loading import load_csv
from data_studio.plots import histogram
from data_studio.profiling import profile

SAMPLES = Path(__file__).parent.parent / "samples"


@pytest.mark.parametrize("name", ["comma.csv", "semicolon.csv"])
def test_load_csv_detects_separator_and_keeps_polish_characters(name):
    df = load_csv(SAMPLES / name)

    assert list(df.columns) == ["id", "city", "price"]
    assert len(df) == 3
    assert df.loc[0, "city"] == "Łódź"
    assert df["price"].isna().sum() == 1


@pytest.mark.parametrize(
    ("name", "fragment"),
    [
        ("cp1250.csv", "nie jest zapisany w UTF-8"),
        ("bad_row.csv", "wadliwy wiersz"),
        ("empty.csv", "nie zawiera danych"),
        ("header_only.csv", "nie zawiera danych"),
        ("missing.csv", "Nie można otworzyć"),
    ],
)
def test_load_csv_raises_data_error_with_hint(name, fragment):
    with pytest.raises(DataError, match=fragment):
        load_csv(SAMPLES / name)


def test_quality_sample_has_problems_documented_in_readme():
    df = load_csv(SAMPLES / "quality.csv")
    result = profile(df)

    assert (result.rows, result.columns, result.duplicates) == (9, 5, 1)
    assert result.column_summary["missing"].to_dict() == {"id": 0, "city": 1, "price": 1, "area": 0, "vat": 0}
    assert range_mask(df, "price", 0, None).sum() == 1
    assert outlier_mask(df, "price").sum() == 2
    assert to_numeric(df, "area")[1] == 1
    with pytest.raises(DataError, match="jest stała"):
        histogram(df, "vat")
