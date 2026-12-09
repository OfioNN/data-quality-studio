"""Powtarzalne czyszczenie zbioru referencyjnego bez GUI: python -m data_studio.pipeline <csv> <folder>."""
import sys
from pathlib import Path

import pandas as pd
from matplotlib import rc_context

from data_studio import plots
from data_studio.cleaning import (apply_range, drop_duplicates, drop_missing, fill_missing, handle_outliers,
                                  iqr_rule, outlier_mask, range_mask, to_numeric)
from data_studio.errors import DataError
from data_studio.loading import load_csv
from data_studio.profiling import profile
from data_studio.session import DataSession

# Reguły dla zbioru referencyjnego (California Housing); uzasadnienie w README.
TEXT_IN_NUMERIC = ["total_rooms"]
RANGES = {"latitude": (32.5, 42.0, "drop"), "population": (0, None, "nan")}  # kolumna: (min, max, decyzja)
OUTLIERS = {"housing_median_age": "drop", "median_house_value": "flag"}  # IQR 1.5; inne kolumny: zostaw
IQR_FACTOR = 1.5
DROP_MISSING = ["ocean_proximity"]
FILL_MEDIAN = ["total_rooms", "total_bedrooms", "population", "median_income"]
# Wykresy przed/po: nazwa pliku -> (funkcja, parametry); rysowane tą samą funkcją dla danych surowych i bieżących.
PLOTS = {
    "histogram_housing_median_age": (plots.histogram, {"column": "housing_median_age"}),
    "scatter_longitude_latitude": (plots.scatter, {"x": "longitude", "y": "latitude"}),
    "boxplot_median_house_value": (plots.boxplot, {"column": "median_house_value", "group": "ocean_proximity"}),
    "bar_ocean_proximity": (plots.bar, {"column": "ocean_proximity"}),
    "correlation": (plots.correlation, {}),
}
PLOT_STAGES = {"before": "dane surowe", "after": "dane po czyszczeniu"}
PLOT_FORMATS = ("png", "svg")


def detect_problems(df: pd.DataFrame) -> dict[str, int]:
    """Quality report on data as loaded; changes nothing."""
    problems = {f"braki: {col}": int(n) for col, n in df.isna().sum().items() if n}
    problems["pełne duplikaty"] = int(df.duplicated().sum())
    for column in TEXT_IN_NUMERIC:
        problems[f"tekst w kolumnie liczbowej: {column}"] = to_numeric(df, column)[1]
    for column, (low, high, _) in RANGES.items():
        problems[f"poza zakresem [{low}, {high}]: {column}"] = int(range_mask(df, column, low, high).sum())
    for column in OUTLIERS:
        problems[f"outliery IQR {IQR_FACTOR}: {column}"] = int(outlier_mask(df, column, IQR_FACTOR).sum())
    return problems


def clean(raw: pd.DataFrame) -> DataSession:
    session = DataSession(raw)
    session.apply(drop_duplicates)
    for column in TEXT_IN_NUMERIC:
        session.apply(to_numeric, column=column)
    for column, (low, high, action) in RANGES.items():
        session.apply(apply_range, column=column, action=action, minimum=low, maximum=high)
    for column, action in OUTLIERS.items():
        session.apply(handle_outliers, column=column, action=action, factor=IQR_FACTOR)
    session.apply(drop_missing, columns=DROP_MISSING)
    for column in FILL_MEDIAN:
        session.apply(fill_missing, column=column, strategy="median")
    return session


def _profile_text(df: pd.DataFrame) -> str:
    p = profile(df)
    return (f"Rekordy: {p.rows}, kolumny: {p.columns}, pełne duplikaty: {p.duplicates}\n\n"
            f"{p.column_summary.to_string()}")


def build_report(session: DataSession, problems: dict[str, int]) -> str:
    problem_lines = "\n".join(f"{name}: {count}" for name, count in problems.items())
    rules = "\n".join(f"{col}: Q1={r.q1}, Q3={r.q3}, granice [{r.lower}, {r.upper}], decyzja: {action}"
                      for col, action in OUTLIERS.items() for r in [iqr_rule(session.raw, col, IQR_FACTOR)])
    changes = session.report().drop(columns=["czas", "kolumny"]).to_string(index=False)
    return "\n\n".join([
        "# Raport jakości danych – przed i po czyszczeniu",
        f"## Wykryte problemy (dane surowe)\n\n```\n{problem_lines}\n```",
        f"## Reguły IQR (dane surowe, factor {IQR_FACTOR})\n\n```\n{rules}\n```",
        f"## Przed\n\n```\n{_profile_text(session.raw)}\n```",
        f"## Operacje\n\n```\n{changes}\n```",
        f"## Po\n\n```\n{_profile_text(session.current)}\n```",
    ]) + "\n"


def save_plots(session: DataSession, folder: Path) -> None:
    folder.mkdir(parents=True, exist_ok=True)
    for stage, df in (("before", session.raw), ("after", session.current)):
        for name, (draw, params) in PLOTS.items():
            fig = draw(df, label=PLOT_STAGES[stage], **params)
            for fmt in PLOT_FORMATS:
                # stała sól i brak daty: SVG identyczne przy każdym uruchomieniu (czytelny diff w results/)
                with rc_context({"svg.hashsalt": "data_studio"}):
                    fig.savefig(folder / f"{name}_{stage}.{fmt}", metadata={"Date": None} if fmt == "svg" else None)


def run(source: str | Path, folder: str | Path) -> DataSession:
    folder = Path(folder)
    raw = load_csv(source)
    problems = detect_problems(raw)
    session = clean(raw)
    try:
        folder.mkdir(parents=True, exist_ok=True)
        session.current.to_csv(folder / "cleaned.csv", index=False)
        (folder / "report.md").write_text(build_report(session, problems), encoding="utf-8")
        save_plots(session, folder / "plots")
    except OSError as error:
        raise DataError(f"Nie można zapisać wyników w {folder}: {error.strerror}. "
                        "Zamknij otwarte pliki wyników albo wybierz inny folder.") from error
    session.save_report(folder / "changes.csv")
    return session


def main(argv: list[str]) -> int:
    if len(argv) != 2:
        print("Użycie: python -m data_studio.pipeline <plik.csv> <folder_wyników>")
        return 2
    try:
        session = run(argv[0], argv[1])
    except DataError as error:
        print(f"Błąd: {error}")
        return 1
    print(f"Zapisano cleaned.csv, report.md, changes.csv i plots/ w {argv[1]} "
          f"(rekordy: {len(session.raw)} przed, {len(session.current)} po).")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
