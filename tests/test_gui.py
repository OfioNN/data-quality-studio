import tkinter as tk
from pathlib import Path

import pandas as pd
import pytest

from data_studio import gui
from data_studio.errors import DataError
from data_studio.session import DataSession


@pytest.fixture
def app(monkeypatch):
    try:
        window = gui.DataStudioApp()
    except tk.TclError as error:
        pytest.skip(f"Brak środowiska graficznego: {error}")
    window.withdraw()
    monkeypatch.setattr(gui.messagebox, "askyesno", lambda *args, **kwargs: True)
    yield window
    window.destroy()


def with_data(app: gui.DataStudioApp, df: pd.DataFrame) -> None:
    app.session, app.source = DataSession(df), Path("test.csv")
    app.refresh()


def test_load_fills_tables_and_column_lists(app):
    app.load("samples/semicolon.csv")

    columns = tuple(app.session.current.columns)
    assert tuple(app.missing_column["values"]) == columns
    assert app.key_list.get(0, "end") == columns
    assert len(app.preview_table.get_children()) == len(app.session.current)
    assert len(app.profile_table.get_children()) == len(columns)


def test_bad_file_keeps_previous_data(app):
    app.load("samples/comma.csv")

    with pytest.raises(DataError):
        app.load("samples/cp1250.csv")

    assert app.source.name == "comma.csv"


def test_operation_before_loading_raises_data_error(app):
    with pytest.raises(DataError, match="wczytaj plik"):
        app.preview(app.duplicates_request)


def test_preview_does_not_change_data(app):
    with_data(app, pd.DataFrame({"x": [1.0, 2.0, -5.0]}))
    app.range_column.set("x")
    app.range_min.insert(0, "0")

    app.preview(app.range_request)

    assert "poza zakresem: 1" in app.preview_var.get()
    assert app.session.current["x"].tolist() == [1.0, 2.0, -5.0]
    assert app.session.audit_log == []


def test_apply_refreshes_columns_and_log_then_reset_restores(app):
    with_data(app, pd.DataFrame({"x": [1.0, 2.0, 2.0, 3.0, 100.0]}))
    app.outlier_column.set("x")
    app.outlier_action.set("oznacz (kolumna _outlier)")

    app.apply(app.outlier_request)

    assert "x_outlier" in app.missing_column["values"]
    assert len(app.log_table.get_children()) == 1
    assert app.session.current["x_outlier"].sum() == 1

    app.reset()

    assert "x_outlier" not in app.missing_column["values"]
    assert len(app.log_table.get_children()) == 2


def test_number_fields_reject_text():
    assert gui.parse_number(" 1,5 ", "Minimum") == 1.5
    assert gui.parse_number("", "Minimum") is None
    with pytest.raises(DataError, match="Minimum"):
        gui.parse_number("abc", "Minimum")


def test_callback_error_shows_dialog_and_keeps_window(app, monkeypatch):
    shown = []
    monkeypatch.setattr(gui.messagebox, "showerror", lambda title, message, **kwargs: shown.append(message))

    app.report_callback_exception(DataError, DataError("Plik pusty. Wybierz inny."), None)

    assert shown == ["Plik pusty. Wybierz inny."]
    assert "nie powiodła się" in app.status_var.get()
    assert app.winfo_exists()
