import pandas as pd
import pytest
from matplotlib.figure import Figure

from data_studio import plots
from data_studio.errors import DataError


@pytest.fixture
def df() -> pd.DataFrame:
    return pd.DataFrame({
        "age": [10, 20, 30, 40, None],
        "income": [1.0, 2.5, 2.0, 4.0, 3.0],
        "city": ["A", "B", "A", "C", None],
        "const": [5, 5, 5, 5, 5],
        "empty": [None] * 5,
        "flag": [True, False, False, True, False],
    }).astype({"empty": float})


def _labels(fig: Figure) -> tuple[str, str, str]:
    ax = fig.axes[0]
    return ax.get_title(), ax.get_xlabel(), ax.get_ylabel()


@pytest.mark.parametrize("draw", [
    lambda d: plots.histogram(d, "age", label="dane bieżące"),
    lambda d: plots.scatter(d, "age", "income", label="dane bieżące"),
    lambda d: plots.boxplot(d, "income", label="dane bieżące"),
    lambda d: plots.boxplot(d, "income", group="city", label="dane bieżące"),
    lambda d: plots.bar(d, "city", label="dane bieżące"),
    lambda d: plots.bar(d, "city", value="income", label="dane bieżące"),
    lambda d: plots.correlation(d, label="dane bieżące"),
])
def test_every_plot_has_title_axis_labels_and_leaves_data_unchanged(df, draw):
    before = df.copy()

    fig = draw(df)

    title, xlabel, ylabel = _labels(fig)
    assert isinstance(fig, Figure)
    assert title.endswith("– dane bieżące") and xlabel and ylabel
    pd.testing.assert_frame_equal(df, before)


def test_histogram_counts_only_present_values(df):
    fig = plots.histogram(df, "age")
    assert "n = 4" in fig.axes[0].get_title()
    assert sum(patch.get_height() for patch in fig.axes[0].patches) == 4


def test_bar_counts_categories_without_missing(df):
    ax = plots.bar(df, "city").axes[0]
    names = [label.get_text() for label in ax.get_yticklabels()]
    assert dict(zip(names, (bar.get_width() for bar in ax.patches))) == {"A": 2, "B": 1, "C": 1}
    assert names[-1] == "A"  # largest on top


def test_correlation_skips_non_numeric_and_constant_columns_and_warns_about_causality(df):
    fig = plots.correlation(df)
    names = [label.get_text() for label in fig.axes[0].get_xticklabels()]
    assert names == ["age", "income"]
    assert "przyczynowość" in fig.get_supxlabel()


@pytest.mark.parametrize("draw, message", [
    (lambda d: plots.histogram(d, "city"), "nie jest liczbowa"),
    (lambda d: plots.histogram(d, "flag"), "nie jest liczbowa"),
    (lambda d: plots.histogram(d, "const"), "jest stała"),
    (lambda d: plots.histogram(d, "empty"), "nie ma wartości"),
    (lambda d: plots.histogram(d, None), "Nie wybrano"),
    (lambda d: plots.histogram(d, "missing"), "nie istnieje"),
    (lambda d: plots.scatter(d, "age", "const"), "jest stała"),
    (lambda d: plots.scatter(d, "", "age"), "Nie wybrano"),
    (lambda d: plots.boxplot(d, "city"), "nie jest liczbowa"),
    (lambda d: plots.boxplot(d, "income", group="age"), "jest liczbowa"),
    (lambda d: plots.bar(d, "income"), "jest liczbowa"),
    (lambda d: plots.bar(d, "city", value="city"), "nie jest liczbowa"),
    (lambda d: plots.correlation(d, ["age", "const"]), "jest stała"),
    (lambda d: plots.correlation(d, ["age"]), "co najmniej dwóch"),
    (lambda d: plots.correlation(d[["city", "const"]]), "co najmniej dwóch"),
])
def test_invalid_column_is_blocked_with_message(df, draw, message):
    with pytest.raises(DataError, match=message):
        draw(df)


def test_bar_blocks_too_many_categories():
    df = pd.DataFrame({"id": [f"k{i}" for i in range(plots.MAX_CATEGORIES + 1)]})
    with pytest.raises(DataError, match="kategorii"):
        plots.bar(df, "id")


def test_figure_saves_to_png_svg_and_pdf(df, tmp_path):
    fig = plots.histogram(df, "age")
    for fmt, magic in (("png", b"\x89PNG"), ("pdf", b"%PDF"), ("svg", b"<?xml")):
        plots.save_figure(fig, tmp_path / f"h.{fmt.upper()}")
        data = (tmp_path / f"h.{fmt.upper()}").read_bytes()
        assert data.startswith(magic) and len(data) > 1000


def test_figure_save_rejects_unknown_format_and_write_error(df, tmp_path):
    fig = plots.histogram(df, "age")
    with pytest.raises(DataError, match="Nieobsługiwany format"):
        plots.save_figure(fig, tmp_path / "h.jpg")
    (tmp_path / "busy.png").mkdir()  # a folder in place of the file, like a file locked by another program
    with pytest.raises(DataError, match="Nie można zapisać wykresu"):
        plots.save_figure(fig, tmp_path / "busy.png")
