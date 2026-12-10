from collections.abc import Callable
from dataclasses import dataclass, field
from datetime import datetime
from pathlib import Path

import pandas as pd

from data_studio.errors import DataError

Operation = Callable[..., tuple[pd.DataFrame, int]]
REPORT_COLUMNS = ["czas", "operacja", "parametry", "kolumny", "rekordy_przed", "rekordy_po", "dotkniete"]


@dataclass(frozen=True)
class AuditEntry:
    time: datetime
    operation: str
    params: dict[str, object]
    columns: list[str]
    rows_before: int
    rows_after: int
    affected: int


def _touched_columns(params: dict[str, object], df: pd.DataFrame) -> list[str]:
    if "column" in params:
        return [str(params["column"])]
    return list(params.get("columns") or params.get("subset") or df.columns)


@dataclass
class DataSession:
    raw: pd.DataFrame
    current: pd.DataFrame = field(init=False)
    audit_log: list[AuditEntry] = field(default_factory=list)

    def __post_init__(self) -> None:
        self.current = self.raw.copy()

    def apply(self, operation: Operation, **params: object) -> AuditEntry:
        """Runs a cleaning operation on current data; on DataError nothing changes."""
        result, affected = operation(self.current, **params)
        entry = AuditEntry(datetime.now(), operation.__name__, params, _touched_columns(params, self.current),
                           len(self.current), len(result), affected)
        self.current = result
        self.audit_log.append(entry)
        return entry

    def reset(self) -> None:
        entry = AuditEntry(datetime.now(), "reset", {}, list(self.raw.columns), len(self.current), len(self.raw), 0)
        self.current = self.raw.copy()
        self.audit_log.append(entry)

    def report(self) -> pd.DataFrame:
        rows = [
            (e.time.isoformat(timespec="seconds"), e.operation, str(e.params), ", ".join(e.columns),
             e.rows_before, e.rows_after, e.affected)
            for e in self.audit_log
        ]
        return pd.DataFrame(rows, columns=REPORT_COLUMNS)

    def save_report(self, path: str | Path) -> None:
        _save(path, lambda: self.report().to_csv(path, index=False, encoding="utf-8-sig"))

    def save_current(self, path: str | Path) -> None:
        _save(path, lambda: self.current.to_csv(path, index=False, encoding="utf-8-sig"))


def _save(path: str | Path, write: Callable[[], object]) -> None:
    """utf-8-sig (BOM): Excel shows Polish letters correctly and load_csv reads it back."""
    try:
        write()
    except OSError as error:
        raise DataError(f"Nie można zapisać pliku {Path(path).name}: {error.strerror}. "
                        "Zamknij plik, jeśli jest otwarty (np. w Excelu), albo wybierz inne miejsce.") from error
