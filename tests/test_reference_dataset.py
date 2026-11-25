import pandas as pd

from scripts.make_reference_dataset import make_dirty


def small_source() -> pd.DataFrame:
    n = 200
    return pd.DataFrame(
        {
            "longitude": [-120.0] * n,
            "latitude": [35.0 + i / 1000 for i in range(n)],
            "housing_median_age": [float(i % 50 + 1) for i in range(n)],
            "total_rooms": [1000.0 + i for i in range(n)],
            "total_bedrooms": [None, *[200.0] * (n - 1)],
            "population": [500.0 + i for i in range(n)],
            "households": [150.0] * n,
            "median_income": [3.0 + i / 100 for i in range(n)],
            "median_house_value": [200000.0] * n,
            "ocean_proximity": ["INLAND"] * n,
        }
    )


def test_make_dirty_is_reproducible_and_plants_exact_counts():
    source = small_source()

    first, counts = make_dirty(source)
    second, _ = make_dirty(source)

    pd.testing.assert_frame_equal(first, second)
    assert source["population"].min() > 0  # input untouched
    assert len(first) == len(source) + counts["pełne duplikaty"]
    assert first.duplicated().sum() == counts["pełne duplikaty"]
    assert (first["population"] < 0).sum() == counts["ujemna populacja"]
    assert (first["latitude"] > 42).sum() == counts["latitude poza Kalifornią"]
    assert first["median_income"].isna().sum() == 40
    assert first["ocean_proximity"].isna().sum() == 30
    assert pd.to_numeric(first["total_rooms"], errors="coerce").isna().sum() == 20
    assert (first["housing_median_age"] >= 150).sum() == 8
