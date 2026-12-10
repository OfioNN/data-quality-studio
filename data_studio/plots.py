"""Wykresy jako matplotlib Figure (bez pyplot): ta sama funkcja rysuje dane surowe i bieżące, GUI osadza, pipeline zapisuje."""
from pathlib import Path

import pandas as pd
import seaborn as sns
from matplotlib.axes import Axes
from matplotlib.figure import Figure

from data_studio.errors import DataError

COLOR = "#2F5D73"  # ten sam stonowany petrol co akcent GUI
GRID = "#d9d9d9"
DIVERGING = sns.diverging_palette(230, 20, s=45, l=45, center="light", as_cmap=True)  # przygaszony niebieski ↔ czerwony, jasny środek
MAX_CATEGORIES = 30
SAVE_FORMATS = ("png", "pdf", "svg")
CAUSALITY_NOTE = "Korelacja ≠ przyczynowość: współczynnik mierzy współzmienność, nie wpływ jednej zmiennej na drugą."


def is_numeric(values: pd.Series) -> bool:
    # bool (np. kolumna <col>_outlier) to kategoria tak/nie, nie wielkość do histogramu ani korelacji
    return pd.api.types.is_numeric_dtype(values) and not pd.api.types.is_bool_dtype(values)


def _column(df: pd.DataFrame, column: str | None, role: str) -> pd.Series:
    if not column:
        raise DataError(f"Nie wybrano kolumny ({role}). Wybierz kolumnę z listy.")
    if column not in df.columns:
        raise DataError(f"Kolumna {column} nie istnieje w danych. Wybierz kolumnę z listy wczytanych danych.")
    return df[column]


def _numeric(df: pd.DataFrame, column: str | None, role: str) -> pd.Series:
    values = _column(df, column, role)
    if not is_numeric(values):
        raise DataError(f"Kolumna {column} nie jest liczbowa. Wybierz kolumnę liczbową ({role}) "
                        "albo najpierw skonwertuj ją do liczb.")
    values = values.dropna()
    if values.empty:
        raise DataError(f"Kolumna {column} nie ma wartości po usunięciu braków. Wybierz inną kolumnę albo uzupełnij braki.")
    if values.nunique() < 2:
        raise DataError(f"Kolumna {column} jest stała (jedna wartość: {values.iloc[0]}), wykres nic nie pokaże. "
                        "Wybierz kolumnę o zmiennych wartościach.")
    return values


def _categorical(df: pd.DataFrame, column: str | None, role: str) -> pd.Series:
    values = _column(df, column, role)
    if is_numeric(values):
        raise DataError(f"Kolumna {column} jest liczbowa, a {role} wymaga kategorii. Wybierz kolumnę tekstową.")
    values = values.dropna()
    if values.empty:
        raise DataError(f"Kolumna {column} nie ma wartości po usunięciu braków. Wybierz inną kolumnę albo uzupełnij braki.")
    if values.nunique() > MAX_CATEGORIES:
        raise DataError(f"Kolumna {column} ma {values.nunique()} kategorii – wykres byłby nieczytelny. "
                        f"Wybierz kolumnę z najwyżej {MAX_CATEGORIES} kategoriami.")
    return values


def _figure(title: str, label: str) -> tuple[Figure, Axes]:
    fig = Figure(figsize=(8, 5), dpi=100, layout="constrained")
    ax = fig.add_subplot()
    ax.set_title(f"{title} – {label}" if label else title)
    ax.grid(color=GRID, linewidth=0.6)
    ax.set_axisbelow(True)
    ax.spines[["top", "right"]].set_visible(False)
    return fig, ax


def histogram(df: pd.DataFrame, column: str | None, bins: int = 30, label: str = "") -> Figure:
    values = _numeric(df, column, "histogram")
    fig, ax = _figure(f"Rozkład {column} (n = {len(values)})", label)
    ax.hist(values, bins=bins, color=COLOR, edgecolor="white", linewidth=0.5)
    ax.set(xlabel=column, ylabel="Liczba rekordów")
    return fig


def scatter(df: pd.DataFrame, x: str | None, y: str | None, label: str = "") -> Figure:
    _numeric(df, x, "oś X")
    _numeric(df, y, "oś Y")
    pairs = df[[x, y]].dropna()
    fig, ax = _figure(f"{y} względem {x} (n = {len(pairs)})", label)
    ax.scatter(pairs[x], pairs[y], s=6, alpha=0.3, color=COLOR, linewidths=0)
    ax.set(xlabel=x, ylabel=y)
    return fig


def boxplot(df: pd.DataFrame, column: str | None, group: str | None = None, label: str = "") -> Figure:
    values = _numeric(df, column, "wykres pudełkowy")
    style = {"patch_artist": True, "boxprops": {"facecolor": "#D5E2E8", "edgecolor": COLOR},
             "medianprops": {"color": COLOR, "linewidth": 2}, "flierprops": {"markersize": 3, "alpha": 0.4}}
    if group is None:
        fig, ax = _figure(f"Rozkład {column} (n = {len(values)})", label)
        ax.boxplot(values, tick_labels=["wszystkie rekordy"], **style)
        ax.set_xlabel(column)
    else:
        _categorical(df, group, "grupa")
        groups = df[[column, group]].dropna().groupby(group)[column]
        fig, ax = _figure(f"{column} wg {group} (n = {int(groups.size().sum())})", label)
        ax.boxplot([g for _, g in groups], tick_labels=[str(name) for name, _ in groups], **style)
        ax.tick_params(axis="x", labelrotation=20)
        ax.set_xlabel(group)
    ax.set_ylabel(column)
    return fig


def bar(df: pd.DataFrame, column: str | None, value: str | None = None, label: str = "") -> Figure:
    categories = _categorical(df, column, "wykres słupkowy")
    if value is None:
        heights = categories.value_counts()
        title, axis = f"Liczba rekordów wg {column}", "Liczba rekordów"
    else:
        _numeric(df, value, "wartość słupka")
        heights = df.groupby(column)[value].mean().dropna().sort_values(ascending=False)
        title, axis = f"Średnia {value} wg {column}", f"Średnia {value}"
    fig, ax = _figure(title, label)
    heights = heights.iloc[::-1]  # barh rysuje od dołu – największy na górze
    bars = ax.barh([str(name) for name in heights.index], heights.to_numpy(), color=COLOR, height=0.6)
    ax.bar_label(bars, fmt="%g", padding=3, fontsize=8)  # małe kategorie (np. ISLAND: 5) byłyby niewidoczne
    ax.grid(axis="y", visible=False)
    ax.set(xlabel=axis, ylabel=column)
    return fig


def correlation(df: pd.DataFrame, columns: list[str] | None = None, label: str = "") -> Figure:
    if columns is None:
        columns = [c for c in df.columns if is_numeric(df[c]) and df[c].nunique() > 1]
    for column in columns:
        _numeric(df, column, "korelacja")
    if len(columns) < 2:
        raise DataError("Korelacja wymaga co najmniej dwóch zmiennych liczbowych, niestałych kolumn. "
                        "Wybierz więcej kolumn albo najpierw skonwertuj tekst do liczb.")
    fig, ax = _figure("Korelacja Pearsona zmiennych liczbowych", label)
    fig.set_size_inches(8, 7)
    ax.grid(False)
    sns.heatmap(df[columns].corr(), ax=ax, vmin=-1, vmax=1, cmap=DIVERGING, annot=True, fmt=".2f",
                annot_kws={"fontsize": 8}, linewidths=1, linecolor="white", square=True,
                cbar_kws={"label": "współczynnik r"})
    for tick in ax.get_xticklabels():
        tick.set(rotation=35, ha="right", rotation_mode="anchor")
    ax.set(xlabel="Zmienna", ylabel="Zmienna")
    fig.supxlabel(CAUSALITY_NOTE, fontsize=8, color="#555555")
    return fig


def save_figure(fig: Figure, path: str | Path) -> None:
    """Format comes from the file extension: PNG, PDF or SVG."""
    path = Path(path)
    if path.suffix.lower().lstrip(".") not in SAVE_FORMATS:
        raise DataError(f"Nieobsługiwany format pliku {path.name}. Zapisz wykres jako .png, .pdf albo .svg.")
    try:
        fig.savefig(path)
    except OSError as error:
        raise DataError(f"Nie można zapisać wykresu {path.name}: {error.strerror}. "
                        "Zamknij plik, jeśli jest otwarty, albo wybierz inne miejsce.") from error
