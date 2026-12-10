import tkinter as tk
from pathlib import Path

import pandas as pd
import pytest

from data_studio import gui
from data_studio.errors import DataError
from data_studio.loading import load_csv
from data_studio.session import DataSession


def create_app() -> gui.DataStudioApp:
    # Tcl on this Windows machine sometimes fails to read init.tcl ("No error"); a retry succeeds
    for attempt in range(3):
        try:
            return gui.DataStudioApp()
        except tk.TclError as error:
            if attempt == 2:
                pytest.skip(f"Brak środowiska graficznego: {error}")


@pytest.fixture
def app(monkeypatch):
    window = create_app()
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


def choose_plot(app: gui.DataStudioApp, kind: str, *columns: str, source: str = "dane bieżące") -> None:
    app.plot_type.set(kind)
    app.plot_source.set(source)
    app.update_plot_fields()
    for box, column in zip(app.plot_fields, columns):
        box.set(column)


def test_plot_column_lists_follow_type_and_data_source(app):
    with_data(app, pd.DataFrame({"n": ["1", "2", "3"], "x": [1.0, 5.0, 2.0], "city": ["A", "B", "A"]}))
    app.session.apply(gui.cleaning.to_numeric, column="n")

    choose_plot(app, "pudełkowy")
    assert tuple(app.plot_fields[0]["values"]) == ("n", "x")
    assert tuple(app.plot_fields[1]["values"]) == (gui.NO_CHOICE, "city")

    choose_plot(app, "histogram", source="dane surowe")
    assert tuple(app.plot_fields[0]["values"]) == ("x",)  # n is still text in raw data
    assert str(app.plot_fields[1]["state"]) == "disabled"


def test_draw_replaces_previous_canvas(app):
    app.load("samples/comma.csv")
    choose_plot(app, "histogram", "price")
    app.draw_plot()
    first = app.plot_canvas.get_tk_widget()

    choose_plot(app, "słupkowy", "city")
    app.draw_plot()

    assert not first.winfo_exists()
    assert app.plot_area.winfo_children() == [app.plot_canvas.get_tk_widget()]
    assert "city" in app.plot_canvas.figure.axes[0].get_title()


def test_constant_column_plot_is_blocked_and_keeps_old_plot(app):
    with_data(app, pd.DataFrame({"x": [1.0, 2.0, 3.0], "const": [5, 5, 5]}))
    choose_plot(app, "histogram", "x")
    app.draw_plot()
    canvas = app.plot_canvas

    choose_plot(app, "histogram", "const")
    with pytest.raises(DataError, match="jest stała"):
        app.draw_plot()

    assert app.plot_canvas is canvas


def test_exports_from_gui(app, tmp_path, monkeypatch):
    app.load("samples/semicolon.csv")
    app.apply(app.duplicates_request)
    with pytest.raises(DataError, match="Utwórz"):
        app.export_plot()
    choose_plot(app, "histogram", "price")
    app.draw_plot()
    targets = iter([tmp_path / "cleaned.csv", tmp_path / "changes.csv", tmp_path / "plot.pdf"])
    monkeypatch.setattr(gui.filedialog, "asksaveasfilename", lambda **kwargs: str(next(targets)))

    app.export_csv()
    app.export_report()
    app.export_plot()

    assert load_csv(tmp_path / "cleaned.csv").shape == app.session.current.shape
    assert len(pd.read_csv(tmp_path / "changes.csv", encoding="utf-8-sig")) == 1
    assert (tmp_path / "plot.pdf").read_bytes().startswith(b"%PDF")


def test_cancelled_save_dialog_writes_nothing(app, tmp_path, monkeypatch):
    app.load("samples/comma.csv")
    monkeypatch.setattr(gui.filedialog, "asksaveasfilename", lambda **kwargs: "")
    monkeypatch.chdir(tmp_path)

    app.export_csv()

    assert list(tmp_path.iterdir()) == []
