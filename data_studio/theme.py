"""Wygląd okna: jasny, płaski motyw z zaokrąglonymi elementami i ostrym tekstem na ekranach ze skalowaniem."""
import ctypes
import math
import sys
import tkinter as tk
from tkinter import font as tkfont
from tkinter import ttk

BACKGROUND = "#F1F2F4"
SURFACE = "#FFFFFF"
HOVER = "#E6E9EC"
LINE = "#DCE0E3"
LINE_STRONG = "#B9C0C6"
TEXT = "#1D2327"
MUTED = "#69737B"
ACCENT = "#2F5D73"
ACCENT_DARK = "#244A5C"
ACCENT_SOFT = "#E0E9EE"
FONT = ("Segoe UI Variable Text", 10)
FONT_BOLD = ("Segoe UI Variable Text Semibold", 10)

RADIUS = 6  # przyciski, pola, pozycje menu
RADIUS_LARGE = 10  # arkusz z treścią, tabele, panel podglądu
TILE = 48  # ttk tiles (does not stretch) the middle of an image element; a tiny middle means thousands of blits


def enable_sharp_rendering() -> None:
    """Without it Windows draws the window at 96 dpi and stretches the bitmap, so text is blurry on 125–150 % screens."""
    if sys.platform == "win32":
        try:
            ctypes.windll.shcore.SetProcessDpiAwareness(1)  # system-aware; Tk then scales fonts by itself
        except (AttributeError, OSError):
            pass  # older Windows without shcore: blurry but working


def _rgb(color: str) -> tuple[int, int, int]:
    return int(color[1:3], 16), int(color[3:5], 16), int(color[5:7], 16)


def rounded_image(root: tk.Misc, radius: int, fill: str, background: str, border: str | None = None) -> tk.PhotoImage:
    """Anti-aliased rounded square for a 9-slice ttk image element.

    Tk 8.6 photos have no partial transparency, so corner pixels are blended with the colour the element sits on."""
    size = 2 * radius + TILE
    outer, inner, back = _rgb(border or fill), _rgb(fill), _rgb(background)
    half = size / 2
    rows = []
    for y in range(size):
        row = []
        for x in range(size):
            qx, qy = abs(x + 0.5 - half) - (half - radius), abs(y + 0.5 - half) - (half - radius)
            distance = math.hypot(max(qx, 0), max(qy, 0)) + min(max(qx, qy), 0) - radius
            cover = min(max(0.5 - distance, 0), 1)
            core = min(max(0.5 - distance - 1, 0), 1) if border else cover
            row.append("#%02x%02x%02x" % tuple(
                round(b * (1 - cover) + o * (cover - core) + i * core) for b, o, i in zip(back, outer, inner)))
        rows.append("{" + " ".join(row) + "}")
    image = tk.PhotoImage(master=root, width=size, height=size)
    image.put(" ".join(rows))
    return image


def configure_styles(root: tk.Tk) -> list[tk.PhotoImage]:
    """White sheet on a grey desk, a sidebar for navigation; the accent marks the main action of each page.

    Returns the corner images: the caller keeps them, Tk drops a photo once Python forgets it."""
    for name in ("TkDefaultFont", "TkTextFont", "TkMenuFont", "TkHeadingFont"):
        tkfont.nametofont(name).configure(family=FONT[0], size=FONT[1])
    for option, value in {"TCombobox*Listbox.selectBackground": ACCENT_SOFT, "TCombobox*Listbox.selectForeground": TEXT,
                          "Listbox.background": SURFACE, "Listbox.foreground": TEXT, "Listbox.relief": "flat",
                          "Listbox.borderWidth": 0, "Listbox.highlightThickness": 0, "Listbox.activeStyle": "none",
                          "Listbox.selectBackground": ACCENT_SOFT, "Listbox.selectForeground": TEXT}.items():
        root.option_add("*" + option, value)

    style = ttk.Style(root)
    style.theme_use("clam")
    root.configure(bg=BACKGROUND)
    scale = root.winfo_fpixels("1i") / 96
    small, large = round(RADIUS * scale), round(RADIUS_LARGE * scale)
    images: list[tk.PhotoImage] = []

    def element(name: str, radius: int, on: str, states: list[tuple[str, str, str | None]]) -> None:
        """states: (ttk state, fill, border); the first one is the default look."""
        made = [rounded_image(root, radius, fill, on, border) for _, fill, border in states]
        images.extend(made)
        specs = [(state, image) for (state, _, _), image in zip(states[1:], made[1:])]
        style.element_create(name, "image", made[0], *specs, border=radius, sticky="nsew",
                             width=2 * radius + 2, height=2 * radius + 2)  # minimum size, not the image size

    element("Sheet.bg", large, BACKGROUND, [("", SURFACE, None)])
    element("Card.bg", large, SURFACE, [("", SURFACE, LINE)])
    element("Panel.bg", large, SURFACE, [("", BACKGROUND, None)])
    element("Nav.bg", small, BACKGROUND, [("", BACKGROUND, None), ("selected", ACCENT_SOFT, None), ("active", HOVER, None)])
    element("Field.bg", small, SURFACE, [("", SURFACE, LINE), ("disabled", BACKGROUND, LINE), ("focus", SURFACE, ACCENT),
                                         ("hover", SURFACE, LINE_STRONG)])
    element("Button.bg", small, SURFACE, [("", SURFACE, LINE), ("pressed", HOVER, LINE_STRONG), ("focus", SURFACE, MUTED),
                                          ("active", BACKGROUND, LINE_STRONG)])
    element("Accent.bg", small, SURFACE, [("", ACCENT, None), ("pressed", ACCENT_DARK, None), ("active", ACCENT_DARK, None)])
    element("Thumb.bg", round(4 * scale), SURFACE, [("", LINE, None), ("active", LINE_STRONG, None)])

    def plain(name: str, background: str) -> None:
        style.layout(name, [(background, {"sticky": "nsew"})])

    plain("Sheet.TFrame", "Sheet.bg")
    plain("Card.TFrame", "Card.bg")
    for name, background in (("TButton", "Button.bg"), ("Accent.TButton", "Accent.bg")):
        style.layout(name, [(background, {"sticky": "nsew", "children": [
            ("Button.padding", {"sticky": "nsew", "children": [("Button.label", {"sticky": "nsew"})]})]})])
    style.layout("Nav.TRadiobutton", [("Nav.bg", {"sticky": "nsew", "children": [
        ("Radiobutton.padding", {"sticky": "nsew", "children": [("Radiobutton.label", {"sticky": "w"})]})]})])
    style.layout("Panel.TLabel", [("Panel.bg", {"sticky": "nsew", "children": [
        ("Label.padding", {"sticky": "nsew", "children": [("Label.label", {"sticky": "nsew"})]})]})])
    style.layout("TEntry", [("Field.bg", {"sticky": "nsew", "children": [
        ("Entry.padding", {"sticky": "nsew", "children": [("Entry.textarea", {"sticky": "nsew"})]})]})])
    style.layout("TCombobox", [("Field.bg", {"sticky": "nsew", "children": [
        ("Combobox.downarrow", {"side": "right", "sticky": "ns"}),
        ("Combobox.padding", {"expand": "1", "sticky": "nsew", "children": [("Combobox.textarea", {"sticky": "nsew"})]})]})])
    for orient, sticky in (("Vertical", "ns"), ("Horizontal", "ew")):
        style.layout(f"{orient}.TScrollbar", [(f"{orient}.Scrollbar.trough", {"sticky": sticky, "children": [
            ("Thumb.bg", {"expand": "1", "sticky": "nsew"})]})])

    flat = {"bordercolor": SURFACE, "lightcolor": SURFACE, "darkcolor": SURFACE}
    style.configure(".", background=SURFACE, foreground=TEXT, font=FONT, focuscolor=SURFACE, **flat)
    style.configure("Side.TFrame", background=BACKGROUND)
    style.configure("Status.TLabel", background=BACKGROUND, foreground=MUTED, padding=(20, 6))
    style.configure("Nav.TRadiobutton", background=BACKGROUND, foreground=MUTED, padding=(12, 8), width=14)
    style.map("Nav.TRadiobutton", foreground=[("selected", ACCENT), ("active", TEXT)], font=[("selected", FONT_BOLD)])
    style.configure("Panel.TLabel", background=BACKGROUND, padding=(14, 10))
    style.configure("TLabelframe", relief="flat", borderwidth=0)
    style.configure("TLabelframe.Label", font=FONT_BOLD, padding=(0, 0, 0, 4))

    style.configure("TButton", padding=(14, 5), anchor="center")
    style.configure("Accent.TButton", font=FONT_BOLD, foreground=SURFACE)
    style.map("Accent.TButton", foreground=[("disabled", BACKGROUND)])
    style.configure("TEntry", padding=(8, 4), insertcolor=TEXT, selectbackground=ACCENT_SOFT, selectforeground=TEXT)
    style.configure("TCombobox", padding=(8, 4), arrowcolor=MUTED, background=SURFACE, arrowsize=round(10 * scale),
                    selectbackground=SURFACE, selectforeground=TEXT, **flat)
    style.map("TCombobox", background=[("disabled", BACKGROUND)], bordercolor=[("disabled", BACKGROUND)],
              lightcolor=[("disabled", BACKGROUND)], darkcolor=[("disabled", BACKGROUND)],
              foreground=[("disabled", MUTED)], arrowcolor=[("disabled", LINE_STRONG)])
    style.configure("TRadiobutton", indicatorbackground=SURFACE, indicatorforeground=ACCENT,
                    indicatorsize=round(13 * scale), indicatormargin=(0, 0, 8, 0), upperbordercolor=LINE_STRONG, lowerbordercolor=LINE_STRONG)
    style.map("TRadiobutton", background=[("active", SURFACE)], indicatorbackground=[("pressed", ACCENT_SOFT)])

    rows = tkfont.Font(font=FONT).metrics("linespace") + round(10 * scale)
    style.configure("Treeview", fieldbackground=SURFACE, rowheight=rows, borderwidth=0)
    style.map("Treeview", background=[("selected", ACCENT_SOFT)], foreground=[("selected", TEXT)])
    style.configure("Treeview.Heading", foreground=MUTED, font=FONT_BOLD, relief="flat", padding=(6, 6), **flat)
    style.map("Treeview.Heading", background=[("active", BACKGROUND)])
    style.configure("TScrollbar", troughcolor=SURFACE, gripcount=0, **flat)
    return images
