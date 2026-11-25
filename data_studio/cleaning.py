"""Czyste operacje czyszczenia: df -> (nowy_df, liczba_dotkniętych). Nie mutują wejścia i nie ruszają innych kolumn."""
from dataclasses import dataclass

import pandas as pd

from data_studio.errors import DataError

FILL_STRATEGIES = ("mean", "median", "mode", "constant")
RANGE_ACTIONS = ("nan", "drop", "clip")
OUTLIER_ACTIONS = ("flag", "clip", "drop")


@dataclass(frozen=True)
class IqrRule:
    q1: float
    q3: float
    lower: float
    upper: float


def _require_column(df: pd.DataFrame, column: str) -> pd.Series:
    if column not in df.columns:
        raise DataError(f"Kolumna {column} nie istnieje. Wybierz kolumnę z listy wczytanych danych.")
    return df[column]


def _require_numeric(df: pd.DataFrame, column: str) -> pd.Series:
    values = _require_column(df, column)
    if not pd.api.types.is_numeric_dtype(values):
        raise DataError(f"Kolumna {column} nie jest liczbowa. Najpierw skonwertuj ją do liczb albo wybierz kolumnę liczbową.")
    return values


def _require_choice(value: str, allowed: tuple[str, ...], what: str) -> None:
    if value not in allowed:
        raise DataError(f"Nieznana {what}: {value}. Wybierz jedną z: {', '.join(allowed)}.")


def drop_duplicates(df: pd.DataFrame, subset: list[str] | None = None) -> tuple[pd.DataFrame, int]:
    for column in subset or []:
        _require_column(df, column)
    result = df.drop_duplicates(subset=subset)
    return result, len(df) - len(result)


def drop_missing(df: pd.DataFrame, columns: list[str]) -> tuple[pd.DataFrame, int]:
    for column in columns:
        _require_column(df, column)
    result = df.dropna(subset=columns)
    return result, len(df) - len(result)


def fill_missing(df: pd.DataFrame, column: str, strategy: str, value: object = None) -> tuple[pd.DataFrame, int]:
    _require_choice(strategy, FILL_STRATEGIES, "strategia uzupełniania")
    values = _require_numeric(df, column) if strategy in ("mean", "median") else _require_column(df, column)
    if strategy == "constant":
        if value is None:
            raise DataError("Strategia „stała” wymaga wartości. Podaj wartość, którą wpisać w miejsce braków.")
        fill = value
    elif strategy == "mode":
        modes = values.mode()
        fill = modes.iloc[0] if len(modes) else None
    else:
        fill = getattr(values, strategy)()
    if fill is None or pd.isna(fill):
        raise DataError(f"Kolumna {column} nie ma żadnych wartości, z których można wyliczyć zastępstwo. Wybierz inną strategię.")
    return df.assign(**{column: values.fillna(fill)}), int(values.isna().sum())


def to_numeric(df: pd.DataFrame, column: str) -> tuple[pd.DataFrame, int]:
    """Affected = values that were present but could not be parsed (they become NaN)."""
    values = _require_column(df, column)
    converted = pd.to_numeric(values, errors="coerce")
    return df.assign(**{column: converted}), int((values.notna() & converted.isna()).sum())


def range_mask(df: pd.DataFrame, column: str, minimum: float | None = None, maximum: float | None = None) -> pd.Series:
    """Detection only: True where a value lies outside [minimum, maximum]; missing values are not flagged."""
    if minimum is None and maximum is None:
        raise DataError("Reguła zakresu nie ma granic. Podaj minimum, maksimum albo oba.")
    if minimum is not None and maximum is not None and minimum > maximum:
        raise DataError(f"Minimum ({minimum}) jest większe od maksimum ({maximum}). Popraw granice zakresu.")
    values = _require_numeric(df, column)
    below = values < minimum if minimum is not None else False
    above = values > maximum if maximum is not None else False
    return pd.Series(below | above, index=df.index)


def apply_range(df: pd.DataFrame, column: str, action: str,
                minimum: float | None = None, maximum: float | None = None) -> tuple[pd.DataFrame, int]:
    _require_choice(action, RANGE_ACTIONS, "decyzja dla reguły zakresu")
    mask = range_mask(df, column, minimum, maximum)
    affected = int(mask.sum())
    if action == "drop":
        return df[~mask], affected
    if action == "nan":
        return df.assign(**{column: df[column].mask(mask)}), affected
    return df.assign(**{column: df[column].clip(minimum, maximum)}), affected


def iqr_rule(df: pd.DataFrame, column: str, factor: float = 1.5) -> IqrRule:
    if factor <= 0:
        raise DataError(f"Współczynnik IQR musi być dodatni (podano {factor}). Typowo 1.5 albo 3.")
    values = _require_numeric(df, column).dropna()
    if values.empty:
        raise DataError(f"Kolumna {column} nie ma wartości liczbowych. Wybierz kolumnę z danymi.")
    q1, q3 = (float(q) for q in values.quantile([0.25, 0.75]))
    iqr = q3 - q1
    return IqrRule(q1, q3, q1 - factor * iqr, q3 + factor * iqr)


def outlier_mask(df: pd.DataFrame, column: str, factor: float = 1.5) -> pd.Series:
    """Preview of the IQR rule; a column with zero spread has no outliers."""
    rule = iqr_rule(df, column, factor)
    if rule.q1 == rule.q3:
        return pd.Series(False, index=df.index)
    return (df[column] < rule.lower) | (df[column] > rule.upper)


def handle_outliers(df: pd.DataFrame, column: str, action: str, factor: float = 1.5) -> tuple[pd.DataFrame, int]:
    """Leaving outliers as they are needs no call: preview them with iqr_rule/outlier_mask instead."""
    _require_choice(action, OUTLIER_ACTIONS, "decyzja dla outlierów")
    mask = outlier_mask(df, column, factor)
    affected = int(mask.sum())
    if action == "flag":
        return df.assign(**{f"{column}_outlier": mask}), affected
    if action == "drop":
        return df[~mask], affected
    rule = iqr_rule(df, column, factor)
    return df.assign(**{column: df[column].mask(mask, df[column].clip(rule.lower, rule.upper))}), affected
