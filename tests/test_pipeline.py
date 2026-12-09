from pathlib import Path

import pandas as pd

from data_studio import pipeline
from scripts import make_reference_dataset as ref

DIRTY = Path(__file__).parent.parent / "data" / "housing_dirty.csv"


def test_detects_exactly_the_planted_problems():
    problems = pipeline.detect_problems(pd.read_csv(DIRTY))

    assert problems == {
        "braki: total_bedrooms": 207,  # already in the source
        f"braki: {ref.MISSING_NUMERIC[0]}": ref.MISSING_NUMERIC[1],
        f"braki: {ref.MISSING_TEXT[0]}": ref.MISSING_TEXT[1],
        "pełne duplikaty": ref.DUPLICATES,
        f"tekst w kolumnie liczbowej: {ref.TEXT_IN_NUMERIC[0]}": ref.TEXT_IN_NUMERIC[1],
        "poza zakresem [32.5, 42.0]: latitude": ref.LATITUDE_OUT_OF_RANGE,
        "poza zakresem [0, None]: population": ref.NEGATIVE_POPULATION,
        f"outliery IQR 1.5: {ref.OUTLIERS[0]}": ref.OUTLIERS[1],
        "outliery IQR 1.5: median_house_value": 1073,  # natural (capped values), flagged and kept
    }


def test_run_writes_clean_reproducible_results(tmp_path):
    first = pipeline.run(DIRTY, tmp_path / "a")
    pipeline.run(DIRTY, tmp_path / "b")

    cleaned = (tmp_path / "a" / "cleaned.csv").read_bytes()
    assert cleaned == (tmp_path / "b" / "cleaned.csv").read_bytes()
    assert "## Po" in (tmp_path / "a" / "report.md").read_text(encoding="utf-8")
    assert len(pd.read_csv(tmp_path / "a" / "changes.csv", encoding="utf-8-sig")) == len(first.audit_log)
    plots = {p.name for p in (tmp_path / "a" / "plots").iterdir() if p.stat().st_size}
    assert plots == {f"{name}_{stage}.{fmt}" for name in pipeline.PLOTS for stage in ("before", "after")
                     for fmt in pipeline.PLOT_FORMATS}

    df = first.current
    assert len(df) == 20592
    assert df.duplicated().sum() == 0
    assert df.drop(columns="ocean_proximity").select_dtypes("number").isna().sum().sum() == 0
    assert df["ocean_proximity"].notna().all()
    assert df["latitude"].between(32.5, 42.0).all() and (df["population"] >= 0).all()
    assert df["housing_median_age"].max() <= 52


def test_main_reports_missing_file(tmp_path, capsys):
    assert pipeline.main([str(tmp_path / "missing.csv"), str(tmp_path)]) == 1
    assert "Nie można otworzyć" in capsys.readouterr().out
