import io
from pathlib import Path

import pandas as pd

from data_studio.errors import DataError


def detect_separator(header: str) -> str:
    # The header rarely holds decimal commas, so it is a safer hint than data rows.
    return ";" if header.count(";") > header.count(",") else ","


def load_csv(path: str | Path) -> pd.DataFrame:
    path = Path(path)
    try:
        raw = path.read_bytes()
    except OSError as error:
        raise DataError(f"Nie można otworzyć pliku {path.name}: {error.strerror}. Sprawdź ścieżkę i uprawnienia.") from error

    try:
        text = raw.decode("utf-8-sig")
    except UnicodeDecodeError as error:
        raise DataError(
            f"Plik {path.name} nie jest zapisany w UTF-8 (bajt {error.start}). "
            "Zapisz go ponownie z kodowaniem UTF-8 i wczytaj jeszcze raz."
        ) from error

    empty_error = DataError(f"Plik {path.name} nie zawiera danych. Wybierz plik CSV z nagłówkiem i co najmniej jednym wierszem.")
    if not text.strip():
        raise empty_error

    try:
        df = pd.read_csv(io.StringIO(text), sep=detect_separator(text.splitlines()[0]))
    except pd.errors.ParserError as error:
        raise DataError(
            f"Plik {path.name} ma wadliwy wiersz ({error}). "
            "Popraw ten wiersz tak, by liczba pól zgadzała się z nagłówkiem, i wczytaj plik ponownie."
        ) from error

    if df.empty:
        raise empty_error
    return df
