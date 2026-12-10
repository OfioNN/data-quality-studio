"""Okno Tkinter/ttk: wczytanie CSV, profil, czyszczenie ze śladem zmian, wykresy i eksport. Stan tylko w DataSession i w oknie."""
import tkinter as tk
import traceback
from collections.abc import Callable
from pathlib import Path
from tkinter import filedialog, messagebox, ttk
from tkinter import font as tkfont
from typing import TypeVar

import pandas as pd
from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg

from data_studio import cleaning, plots
from data_studio.errors import DataError
from data_studio.loading import load_csv
from data_studio.profiling import Profile, profile
from data_studio.session import DataSession, Operation

Request = tuple[Operation, dict[str, object]]
Widget = TypeVar("Widget", bound=tk.Widget)

PREVIEW_ROWS = 100
OPERATION_LABELS = {
    "drop_duplicates": "usunięcie duplikatów",
    "drop_missing": "usunięcie wierszy z brakami",
    "fill_missing": "uzupełnienie braków",
    "to_numeric": "konwersja na liczby",
    "apply_range": "reguła zakresu",
    "handle_outliers": "outliery (IQR)",
    "reset": "reset do danych surowych",
}
FILL_CHOICES = {"usuń wiersze": None, "średnia": "mean", "mediana": "median", "moda": "mode", "stała": "constant"}
RANGE_CHOICES = {"zamień na brak (NaN)": "nan", "usuń wiersze": "drop", "przytnij do granic": "clip"}
OUTLIER_CHOICES = {"oznacz (kolumna _outlier)": "flag", "przytnij do granic": "clip", "usuń wiersze": "drop"}
NO_CHOICE = "(brak)"
# typ -> (funkcja, pola: (parametr, etykieta, czy liczbowa, czy opcjonalna)); listy kolumn filtrowane wg typu
PLOT_TYPES = {
    "histogram": (plots.histogram, [("column", "Kolumna liczbowa", True, False)]),
    "punktowy": (plots.scatter, [("x", "Oś X (liczbowa)", True, False), ("y", "Oś Y (liczbowa)", True, False)]),
    "pudełkowy": (plots.boxplot, [("column", "Kolumna liczbowa", True, False), ("group", "Grupa (opcjonalnie)", False, True)]),
    "słupkowy": (plots.bar, [("column", "Kategoria", False, False), ("value", "Średnia z (opcjonalnie)", True, True)]),
    "korelacja (heatmapa)": (plots.correlation, []),
}
PLOT_SOURCES = ("dane bieżące", "dane surowe")
PLOT_FILES = [("PNG", "*.png"), ("PDF", "*.pdf"), ("SVG", "*.svg")]
CSV_FILES = [("Pliki CSV", "*.csv")]
PROFILE_HEADERS = {
    "dtype": "typ", "missing": "braki", "missing_pct": "braki %", "unique": "unikalne", "mean": "średnia",
    "std": "odch. std.", "25%": "Q1", "50%": "mediana", "75%": "Q3",
}

BACKGROUND = "#F3F4F8"
SURFACE = "#FFFFFF"
ACCENT = "#4F46E5"
ACCENT_DARK = "#4338CA"
TEXT = "#1F2937"
MUTED = "#6B7280"
FONT = ("Segoe UI", 10)
FONT_BOLD = ("Segoe UI Semibold", 10)


def configure_styles(root: tk.Tk) -> None:
    style = ttk.Style(root)
    style.theme_use("clam")
    root.configure(bg=BACKGROUND)
    for name in ("TFrame", "TNotebook", "TLabelframe"):
        style.configure(name, background=BACKGROUND)
    style.configure("TRadiobutton", background=BACKGROUND, foreground=TEXT, font=FONT)
    style.configure("TLabel", background=BACKGROUND, foreground=TEXT, font=FONT)
    style.configure("TLabelframe.Label", background=BACKGROUND, foreground=TEXT, font=FONT_BOLD)
    style.configure("Status.TLabel", foreground=MUTED, padding=(12, 6))
    style.configure("TNotebook.Tab", font=FONT, padding=(16, 6))
    style.configure("Treeview.Heading", font=FONT_BOLD)
    style.configure("Accent.TButton", font=FONT_BOLD, foreground=SURFACE, background=ACCENT,
                    bordercolor=ACCENT, lightcolor=ACCENT, darkcolor=ACCENT, focuscolor=ACCENT)
    hover = [("pressed", ACCENT_DARK), ("active", ACCENT_DARK)]
    style.map("Accent.TButton", background=hover, bordercolor=hover, lightcolor=hover, darkcolor=hover)


def parse_number(text: str, field: str) -> float | None:
    """Empty field means 'no value'; a decimal comma is accepted."""
    text = text.strip().replace(",", ".")
    if not text:
        return None
    try:
        return float(text)
    except ValueError as error:
        raise DataError(f"Pole „{field}” musi być liczbą, a wpisano „{text}”. Wpisz liczbę, np. 1.5.") from error


def profile_table(result: Profile) -> pd.DataFrame:
    stats = result.describe.T.drop(columns="count", errors="ignore")
    table = result.column_summary.join(stats).round(2).rename(columns=PROFILE_HEADERS)
    return table.rename_axis("kolumna").reset_index().astype(object).fillna("")


def make_table(parent: tk.Misc) -> ttk.Treeview:
    box = ttk.Frame(parent)
    box.pack(fill="both", expand=True, pady=(8, 0))
    tree = ttk.Treeview(box, show="headings")
    vertical = ttk.Scrollbar(box, orient="vertical", command=tree.yview)
    horizontal = ttk.Scrollbar(box, orient="horizontal", command=tree.xview)
    tree.configure(yscrollcommand=vertical.set, xscrollcommand=horizontal.set)
    tree.grid(row=0, column=0, sticky="nsew")
    vertical.grid(row=0, column=1, sticky="ns")
    horizontal.grid(row=1, column=0, sticky="ew")
    box.rowconfigure(0, weight=1)
    box.columnconfigure(0, weight=1)
    return tree


def fill_table(tree: ttk.Treeview, df: pd.DataFrame) -> None:
    tree.delete(*tree.get_children())
    rows = [[str(value) for value in row] for row in df.itertuples(index=False)]
    columns = [str(column) for column in df.columns]
    tree["columns"] = columns
    char = tkfont.nametofont("TkDefaultFont").measure("0")
    for index, column in enumerate(columns):
        longest = max([len(column) + 2, *(len(row[index]) for row in rows)])
        tree.heading(column, text=column)
        tree.column(column, width=min(40, max(6, longest)) * char + 16, stretch=False, anchor="w")
    for row in rows:
        tree.insert("", "end", values=row)


class DataStudioApp(tk.Tk):
    def __init__(self) -> None:
        super().__init__()
        self.title("Studio jakości danych")
        self.minsize(960, 600)
        self.state("zoomed")  # the cleaning tab and data tables need the room on scaled (125–150%) screens
        configure_styles(self)

        self.session: DataSession | None = None
        self.source: Path | None = None
        self.column_boxes: list[ttk.Combobox] = []
        self.plot_canvas: FigureCanvasTkAgg | None = None
        self.plot_source = tk.StringVar(value=PLOT_SOURCES[0])
        self.status_var = tk.StringVar(value="Wczytaj plik CSV w zakładce Dane.")
        self.data_info = tk.StringVar(value="Nie wczytano pliku.")
        self.profile_info = tk.StringVar(value="Profil pojawi się po wczytaniu pliku.")
        self.preview_var = tk.StringVar(value="Wybierz operację i kliknij Podgląd – zobaczysz regułę i liczbę rekordów.")

        ttk.Label(self, textvariable=self.status_var, style="Status.TLabel").pack(side="bottom", fill="x")
        notebook = ttk.Notebook(self)
        notebook.pack(fill="both", expand=True, padx=12, pady=(12, 0))
        notebook.add(self.build_data_tab(notebook), text="Dane")
        notebook.add(self.build_profile_tab(notebook), text="Profil")
        notebook.add(self.build_cleaning_tab(notebook), text="Czyszczenie")
        notebook.add(self.build_plots_tab(notebook), text="Wykresy")

    def report_callback_exception(self, exc: type[BaseException], value: BaseException, tb: object) -> None:
        """Every callback error ends in a dialog; the window stays open and the data stay as they were."""
        if isinstance(value, DataError):
            messagebox.showerror("Błąd danych", str(value), parent=self)
        else:
            traceback.print_exception(exc, value, tb)
            messagebox.showerror("Nieoczekiwany błąd", f"{value}\n\nDane nie zostały zmienione. "
                                 "Spróbuj ponownie albo wczytaj plik jeszcze raz.", parent=self)
        self.status_var.set("Ostatnia akcja nie powiodła się – dane bez zmian.")

    # --- zakładki ---

    def build_data_tab(self, parent: ttk.Notebook) -> ttk.Frame:
        frame = ttk.Frame(parent, padding=12)
        top = ttk.Frame(frame)
        top.pack(fill="x")
        ttk.Button(top, text="Wczytaj CSV…", style="Accent.TButton", command=self.choose_file).pack(side="left")
        ttk.Button(top, text="Eksportuj bieżące dane CSV…", command=self.export_csv).pack(side="left", padx=(8, 0))
        ttk.Label(top, textvariable=self.data_info).pack(side="left", padx=12)
        self.preview_table = make_table(frame)
        return frame

    def build_profile_tab(self, parent: ttk.Notebook) -> ttk.Frame:
        frame = ttk.Frame(parent, padding=12)
        ttk.Label(frame, textvariable=self.profile_info).pack(anchor="w")
        self.profile_table = make_table(frame)
        return frame

    def build_cleaning_tab(self, parent: ttk.Notebook) -> ttk.Frame:
        frame = ttk.Frame(parent, padding=12)
        operations = ttk.Frame(frame)
        operations.pack(fill="x")
        left, right = ttk.Frame(operations), ttk.Frame(operations)
        left.pack(side="left", fill="y", anchor="n")
        right.pack(side="left", fill="y", anchor="n", padx=(12, 0))
        side = ttk.Frame(frame)
        side.pack(fill="both", expand=True)

        fields = self.section(left, "Duplikaty", self.duplicates_request)
        ttk.Label(fields, text="Klucz (nic nie zaznaczone = pełne duplikaty):").grid(row=0, column=0, columnspan=2, sticky="w")
        self.key_list = tk.Listbox(fields, selectmode="multiple", exportselection=False, height=3, font=FONT)
        self.key_list.grid(row=1, column=0, columnspan=2, sticky="ew")

        fields = self.section(left, "Braki", self.missing_request)
        self.missing_column = self.row(fields, 0, "Kolumna", self.column_box(fields))
        self.missing_strategy = self.row(fields, 1, "Strategia", self.choice_box(fields, FILL_CHOICES))
        self.missing_value = self.row(fields, 2, "Wartość stała", ttk.Entry(fields))

        fields = self.section(left, "Konwersja tekstu na liczby", self.numeric_request)
        self.numeric_column = self.row(fields, 0, "Kolumna", self.column_box(fields))

        fields = self.section(right, "Reguła zakresu", self.range_request)
        self.range_column = self.row(fields, 0, "Kolumna", self.column_box(fields))
        self.range_min = self.row(fields, 1, "Minimum", ttk.Entry(fields))
        self.range_max = self.row(fields, 2, "Maksimum", ttk.Entry(fields))
        self.range_action = self.row(fields, 3, "Decyzja", self.choice_box(fields, RANGE_CHOICES))

        fields = self.section(right, "Outliery (IQR)", self.outlier_request)
        self.outlier_column = self.row(fields, 0, "Kolumna", self.column_box(fields))
        self.outlier_factor = self.row(fields, 1, "Współczynnik", ttk.Entry(fields))
        self.outlier_factor.insert(0, "1.5")
        self.outlier_action = self.row(fields, 2, "Decyzja", self.choice_box(fields, OUTLIER_CHOICES))

        ttk.Label(side, text="Podgląd zmiany", font=FONT_BOLD).pack(anchor="w")
        preview = ttk.Label(side, textvariable=self.preview_var, justify="left")
        preview.pack(fill="x", pady=(4, 12))
        preview.bind("<Configure>", lambda event: preview.configure(wraplength=event.width))
        header = ttk.Frame(side)
        header.pack(fill="x")
        ttk.Label(header, text="Dziennik zmian", font=FONT_BOLD).pack(side="left")
        ttk.Button(header, text="Reset do danych surowych", command=self.reset).pack(side="right")
        ttk.Button(header, text="Zapisz raport zmian…", command=self.export_report).pack(side="right", padx=(0, 8))
        self.log_table = make_table(side)
        return frame

    def build_plots_tab(self, parent: ttk.Notebook) -> ttk.Frame:
        frame = ttk.Frame(parent, padding=12)
        fields = ttk.LabelFrame(frame, text="Wykres", padding=(8, 4))
        fields.pack(side="left", fill="y", anchor="n")
        self.plot_type = self.row(fields, 0, "Typ", self.choice_box(fields, PLOT_TYPES))
        self.plot_type.bind("<<ComboboxSelected>>", lambda event: self.update_plot_fields())
        ttk.Label(fields, text="Dane").grid(row=1, column=0, sticky="nw", pady=2)
        sources = ttk.Frame(fields)
        sources.grid(row=1, column=1, sticky="w", padx=(8, 0))
        for source in PLOT_SOURCES:
            ttk.Radiobutton(sources, text=source, value=source, variable=self.plot_source,
                            command=self.update_plot_fields).pack(anchor="w")
        self.plot_labels = [tk.StringVar(), tk.StringVar()]
        self.plot_fields = []
        for index, label in enumerate(self.plot_labels, start=2):
            ttk.Label(fields, textvariable=label).grid(row=index, column=0, sticky="w", pady=2)
            box = ttk.Combobox(fields, state="disabled", width=26, font=FONT)
            box.grid(row=index, column=1, sticky="ew", padx=(8, 0), pady=1)
            self.plot_fields.append(box)
        buttons = ttk.Frame(fields)
        buttons.grid(row=4, column=0, columnspan=2, sticky="ew", pady=(8, 4))
        ttk.Button(buttons, text="Rysuj", style="Accent.TButton", command=self.draw_plot).pack(fill="x")
        ttk.Button(buttons, text="Zapisz wykres (PNG/PDF/SVG)…", command=self.export_plot).pack(fill="x", pady=(4, 0))
        self.plot_area = ttk.Frame(frame)
        self.plot_area.pack(side="left", fill="both", expand=True, padx=(12, 0))
        self.update_plot_fields()
        return frame

    def section(self, parent: tk.Misc, title: str, build: Callable[[], Request]) -> ttk.Frame:
        box = ttk.LabelFrame(parent, text=title, padding=(8, 4))
        box.pack(fill="x", pady=(0, 6))
        buttons = ttk.Frame(box)
        buttons.pack(side="right", anchor="n", padx=(12, 0))
        ttk.Button(buttons, text="Podgląd", command=lambda: self.preview(build)).pack(fill="x")
        ttk.Button(buttons, text="Zastosuj…", style="Accent.TButton",
                   command=lambda: self.apply(build)).pack(fill="x", pady=(4, 0))
        fields = ttk.Frame(box)
        fields.pack(side="left", fill="x", expand=True)
        fields.columnconfigure(1, weight=1)
        return fields

    @staticmethod
    def row(fields: ttk.Frame, row: int, label: str, widget: Widget) -> Widget:
        ttk.Label(fields, text=label).grid(row=row, column=0, sticky="w", pady=2)
        widget.grid(row=row, column=1, sticky="ew", padx=(8, 0), pady=1)
        return widget

    def column_box(self, parent: tk.Misc) -> ttk.Combobox:
        box = ttk.Combobox(parent, state="readonly", width=26, font=FONT)
        self.column_boxes.append(box)
        return box

    @staticmethod
    def choice_box(parent: tk.Misc, choices: dict[str, object]) -> ttk.Combobox:
        box = ttk.Combobox(parent, state="readonly", values=list(choices), width=26, font=FONT)
        box.current(0)
        return box

    # --- dane i odświeżanie ---

    def current_session(self) -> DataSession:
        if self.session is None:
            raise DataError("Nie wczytano danych. Najpierw wczytaj plik CSV w zakładce Dane.")
        return self.session

    def choose_file(self) -> None:
        path = filedialog.askopenfilename(parent=self, title="Wybierz plik CSV",
                                          filetypes=[("Pliki CSV", "*.csv"), ("Wszystkie pliki", "*.*")])
        if path:
            self.load(path)

    def load(self, path: str | Path) -> None:
        df = load_csv(path)  # DataError leaves the previous session untouched
        self.session = DataSession(df)
        self.source = Path(path)
        self.clear_plot()
        self.preview_var.set("Nowy plik – wybierz operację i kliknij Podgląd.")
        self.refresh()
        self.status_var.set(f"Wczytano {self.source.name}: {len(df)} wierszy, {df.shape[1]} kolumn.")

    def refresh(self) -> None:
        session = self.current_session()
        df = session.current
        fill_table(self.preview_table, df.head(PREVIEW_ROWS))
        self.data_info.set(f"{self.source.name if self.source else ''} – bieżące dane: {len(df)} wierszy, "
                           f"{df.shape[1]} kolumn (surowe: {len(session.raw)} wierszy); "
                           f"podgląd pierwszych {min(PREVIEW_ROWS, len(df))}.")
        result = profile(df)
        self.profile_info.set(f"Profil bieżących danych – wiersze: {result.rows}, kolumny: {result.columns}, "
                              f"pełne duplikaty: {result.duplicates}, braki łącznie: {int(result.column_summary['missing'].sum())}.")
        fill_table(self.profile_table, profile_table(result))
        log = session.report()
        fill_table(self.log_table, log.assign(operacja=log["operacja"].map(OPERATION_LABELS)))
        self.refresh_columns([str(column) for column in df.columns])
        self.update_plot_fields()

    def refresh_columns(self, columns: list[str]) -> None:
        for box in self.column_boxes:
            box["values"] = columns
            if box.get() not in columns:
                box.set("")
        keys = set(self.selected_keys())
        self.key_list.delete(0, "end")
        for index, column in enumerate(columns):
            self.key_list.insert("end", column)
            if column in keys:
                self.key_list.selection_set(index)

    # --- operacje: parametry z formularza -> (funkcja, parametry) ---

    def selected_keys(self) -> list[str]:
        return [self.key_list.get(index) for index in self.key_list.curselection()]

    @staticmethod
    def selected_column(box: ttk.Combobox, section: str) -> str:
        if not box.get():
            raise DataError(f"Nie wybrano kolumny w sekcji „{section}”. Wybierz kolumnę z listy.")
        return box.get()

    def duplicates_request(self) -> Request:
        keys = self.selected_keys()
        return cleaning.drop_duplicates, ({"subset": keys} if keys else {})

    def missing_request(self) -> Request:
        column = self.selected_column(self.missing_column, "Braki")
        strategy = FILL_CHOICES[self.missing_strategy.get()]
        if strategy is None:
            return cleaning.drop_missing, {"columns": [column]}
        params: dict[str, object] = {"column": column, "strategy": strategy}
        if strategy == "constant":
            text = self.missing_value.get().strip()
            numeric = pd.api.types.is_numeric_dtype(self.current_session().current[column])
            params["value"] = parse_number(text, "Wartość stała") if numeric else (text or None)
        return cleaning.fill_missing, params

    def numeric_request(self) -> Request:
        return cleaning.to_numeric, {"column": self.selected_column(self.numeric_column, "Konwersja tekstu na liczby")}

    def range_request(self) -> Request:
        return cleaning.apply_range, {
            "column": self.selected_column(self.range_column, "Reguła zakresu"),
            "action": RANGE_CHOICES[self.range_action.get()],
            "minimum": parse_number(self.range_min.get(), "Minimum"),
            "maximum": parse_number(self.range_max.get(), "Maksimum"),
        }

    def outlier_request(self) -> Request:
        factor = parse_number(self.outlier_factor.get(), "Współczynnik")
        if factor is None:
            raise DataError("Pole „Współczynnik” jest puste. Wpisz współczynnik IQR, np. 1.5.")
        return cleaning.handle_outliers, {
            "column": self.selected_column(self.outlier_column, "Outliery (IQR)"),
            "action": OUTLIER_CHOICES[self.outlier_action.get()],
            "factor": factor,
        }

    # --- podgląd, zastosowanie, reset ---

    def describe_change(self, request: Request) -> str:
        """Operations are pure, so running one on current data previews it without touching the session."""
        operation, params = request
        df = self.current_session().current
        result, affected = operation(df, **params)
        lines = []
        if operation is cleaning.apply_range:
            low = "−∞" if params["minimum"] is None else f"{params['minimum']:g}"
            high = "∞" if params["maximum"] is None else f"{params['maximum']:g}"
            lines.append(f"Reguła zakresu dla {params['column']}: dozwolone [{low}, {high}]; poza zakresem: {affected}.")
        if operation is cleaning.handle_outliers:
            rule = cleaning.iqr_rule(df, str(params["column"]), float(params["factor"]))
            lines.append(f"Reguła IQR dla {params['column']} (×{params['factor']:g}): Q1 = {rule.q1:g}, Q3 = {rule.q3:g}, "
                         f"granice [{rule.lower:g}, {rule.upper:g}]; outlierów: {affected}.")
        lines.append(f"Operacja „{OPERATION_LABELS[operation.__name__]}”: dotknie {affected} rekordów, "
                     f"wierszy {len(df)} → {len(result)}, kolumn {df.shape[1]} → {result.shape[1]}.")
        return "\n".join(lines)

    def preview(self, build: Callable[[], Request]) -> None:
        self.preview_var.set(self.describe_change(build()))
        self.status_var.set("Podgląd gotowy – dane bez zmian do decyzji (Zastosuj…).")

    def apply(self, build: Callable[[], Request]) -> None:
        operation, params = request = build()
        description = self.describe_change(request)
        self.preview_var.set(description)
        if not messagebox.askyesno("Potwierdź zmianę", f"{description}\n\nZastosować do bieżących danych?", parent=self):
            self.status_var.set("Anulowano – dane bez zmian.")
            return
        entry = self.current_session().apply(operation, **params)
        self.refresh()
        self.status_var.set(f"Zastosowano: {OPERATION_LABELS[entry.operation]} – dotkniętych rekordów {entry.affected}, "
                            f"wierszy {entry.rows_before} → {entry.rows_after}.")

    def reset(self) -> None:
        session = self.current_session()
        if not messagebox.askyesno("Reset", "Przywrócić dane surowe? Wszystkie zmiany zostaną cofnięte "
                                   "(dziennik je zachowa).", parent=self):
            return
        session.reset()
        self.refresh()
        self.status_var.set(f"Przywrócono dane surowe: {len(session.raw)} wierszy.")

    # --- wykresy ---

    def plot_data(self) -> tuple[pd.DataFrame, str]:
        session = self.current_session()
        source = self.plot_source.get()
        return (session.raw if source == "dane surowe" else session.current), source

    def update_plot_fields(self) -> None:
        """Lists only columns of the type the chosen plot needs, taken from the chosen data (raw or current)."""
        df = self.plot_data()[0] if self.session else pd.DataFrame()
        specs = PLOT_TYPES[self.plot_type.get()][1]
        for index, (label, box) in enumerate(zip(self.plot_labels, self.plot_fields)):
            if index >= len(specs):
                label.set("")
                box.configure(values=[], state="disabled")
                box.set("")
                continue
            _, text, numeric, optional = specs[index]
            columns = [str(c) for c in df.columns if plots.is_numeric(df[c]) == numeric]
            values = [NO_CHOICE, *columns] if optional else columns
            label.set(text)
            box.configure(values=values, state="readonly")
            if box.get() not in values:
                box.set(NO_CHOICE if optional else "")

    def draw_plot(self) -> None:
        df, source = self.plot_data()
        draw, specs = PLOT_TYPES[self.plot_type.get()]
        params = {spec[0]: (None if box.get() in ("", NO_CHOICE) else box.get())
                  for spec, box in zip(specs, self.plot_fields)}
        figure = draw(df, label=source, **params)  # DataError (stała/nieliczbowa/pusta kolumna) keeps the old plot
        self.clear_plot()
        self.plot_canvas = FigureCanvasTkAgg(figure, master=self.plot_area)
        self.plot_canvas.draw()
        self.plot_canvas.get_tk_widget().pack(fill="both", expand=True)
        self.status_var.set(f"Narysowano: {figure.axes[0].get_title()}.")

    def clear_plot(self) -> None:
        """Figures are not registered in pyplot, so dropping the widget and the reference frees them."""
        if self.plot_canvas is not None:
            self.plot_canvas.get_tk_widget().destroy()
            self.plot_canvas = None

    # --- eksport ---

    def ask_save_path(self, title: str, initial: str, types: list[tuple[str, str]]) -> str:
        return filedialog.asksaveasfilename(parent=self, title=title, initialfile=initial,
                                            defaultextension=Path(initial).suffix, filetypes=types)

    def export_csv(self) -> None:
        session = self.current_session()
        if path := self.ask_save_path("Eksport bieżących danych", "cleaned.csv", CSV_FILES):
            session.save_current(path)
            self.status_var.set(f"Zapisano {Path(path).name}: {len(session.current)} wierszy.")

    def export_report(self) -> None:
        session = self.current_session()
        if path := self.ask_save_path("Zapis raportu zmian", "changes.csv", CSV_FILES):
            session.save_report(path)
            self.status_var.set(f"Zapisano raport zmian {Path(path).name}: {len(session.audit_log)} operacji.")

    def export_plot(self) -> None:
        if self.plot_canvas is None:
            raise DataError("Nie ma wykresu do zapisania. Wybierz typ i kolumny, kliknij Rysuj, a potem zapisz.")
        if path := self.ask_save_path("Zapis wykresu", "wykres.png", PLOT_FILES):
            plots.save_figure(self.plot_canvas.figure, path)
            self.status_var.set(f"Zapisano wykres {Path(path).name}.")


def main() -> None:
    DataStudioApp().mainloop()
