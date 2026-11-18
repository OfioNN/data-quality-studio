from pathlib import Path

import pytest

from data_studio.errors import DataError
from data_studio.loading import load_csv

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
