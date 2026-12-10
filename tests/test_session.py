import pandas as pd
import pytest

from data_studio.cleaning import apply_range, drop_duplicates, fill_missing
from data_studio.errors import DataError
from data_studio.loading import load_csv
from data_studio.session import REPORT_COLUMNS, DataSession


def session() -> DataSession:
    return DataSession(pd.DataFrame({"x": [1.0, 1.0, None, -5.0], "city": ["A", "A", "B", "C"]}))


def test_apply_logs_entry_and_keeps_raw():
    s = session()
    raw = s.raw.copy()

    entry = s.apply(drop_duplicates)
    s.apply(fill_missing, column="x", strategy="median")

    assert (entry.operation, entry.rows_before, entry.rows_after, entry.affected) == ("drop_duplicates", 4, 3, 1)
    assert s.audit_log[1].columns == ["x"]
    assert s.audit_log[1].params == {"column": "x", "strategy": "median"}
    assert s.current["x"].isna().sum() == 0
    pd.testing.assert_frame_equal(s.raw, raw)


def test_failed_operation_changes_nothing():
    s = session()

    with pytest.raises(DataError):
        s.apply(fill_missing, column="city", strategy="mean")

    assert s.audit_log == []
    pd.testing.assert_frame_equal(s.current, s.raw)


def test_reset_restores_raw_and_is_logged():
    s = session()
    s.apply(apply_range, column="x", action="drop", minimum=0)

    s.reset()

    pd.testing.assert_frame_equal(s.current, s.raw)
    assert [e.operation for e in s.audit_log] == ["apply_range", "reset"]
    assert (s.audit_log[1].rows_before, s.audit_log[1].rows_after) == (3, 4)


def test_report_is_saved_and_readable(tmp_path):
    s = session()
    s.apply(drop_duplicates)
    path = tmp_path / "changes.csv"

    s.save_report(path)

    report = pd.read_csv(path, encoding="utf-8-sig")
    assert list(report.columns) == REPORT_COLUMNS
    assert report.loc[0, "dotkniete"] == 1


def test_report_write_error_is_data_error(tmp_path):
    with pytest.raises(DataError, match="Nie można zapisać pliku"):
        session().save_report(tmp_path)  # a folder, not a file


def test_exported_current_data_loads_again(tmp_path):
    s = session()
    s.apply(drop_duplicates)
    path = tmp_path / "cleaned.csv"

    s.save_current(path)

    pd.testing.assert_frame_equal(load_csv(path), s.current.reset_index(drop=True))


def test_export_write_error_is_data_error(tmp_path):
    with pytest.raises(DataError, match="Zamknij plik"):
        session().save_current(tmp_path)
