# Studio jakości i wizualizacji danych

Aplikacja desktopowa w Pythonie (Tkinter/ttk), która prowadzi od wczytania pliku CSV przez profil danych, reguły
jakości i czyszczenie aż do wykresów i eksportu wyników. Każda zmiana jest najpierw pokazywana (reguła i liczba
rekordów), wykonywana dopiero po potwierdzeniu i zapisywana w dzienniku zmian. Dzięki temu widać, co i dlaczego
zmieniło zbiór. To samo czyszczenie zbioru referencyjnego można powtórzyć bez GUI jednym poleceniem (pipeline).

## Funkcje

| Obszar | Co aplikacja robi |
| --- | --- |
| Wczytywanie | CSV z separatorem `,` lub `;` (wykrywany z nagłówka), UTF-8 z BOM lub bez; kontrolowany błąd: brak pliku, kodowanie inne niż UTF-8, wadliwy wiersz, pusty plik, sam nagłówek; podgląd 100 pierwszych wierszy |
| Profil | liczba rekordów i kolumn, typ każdej kolumny, statystyki opisowe (średnia, odchylenie, min, Q1, mediana, Q3, max), liczba i procent braków, pełne duplikaty, liczba unikalnych wartości |
| Duplikaty | usunięcie pełnych duplikatów albo duplikatów wg wskazanego klucza (wybrane kolumny) |
| Braki | usunięcie wierszy; uzupełnienie średnią lub medianą (kolumny liczbowe), modą lub wartością stałą (dowolne) |
| Wartości błędne | konwersja tekstu na liczby; tekst, którego nie da się zamienić, staje się brakiem, a raport podaje ile takich wartości było |
| Reguła zakresu | minimum i/lub maksimum dla kolumny; podgląd liczby rekordów poza zakresem bez zmiany danych, potem decyzja: zamiana na brak, usunięcie wiersza albo przycięcie do granic |
| Outliery | metoda IQR z konfigurowalnym współczynnikiem; podgląd Q1, Q3, granic i liczby rekordów, potem decyzja: oznaczenie (nowa kolumna `<kolumna>_outlier`), przycięcie, usunięcie albo pozostawienie (brak operacji) |
| Ślad zmian | dziennik: czas, operacja, parametry, kolumny, rekordy przed i po, liczba dotkniętych; zapis do CSV; reset do danych surowych bez ponownego uruchamiania |
| Wykresy | histogram, punktowy, pudełkowy (opcjonalnie wg grupy), słupkowy (liczności albo średnia kolumny liczbowej), heatmapa korelacji; dane surowe albo bieżące; tytuł i opisy osi |
| Eksport | bieżące dane do CSV, raport zmian do CSV, wykres do PNG, PDF lub SVG |

## Wymagania

| Składnik | Wersja | Uwagi |
| --- | --- | --- |
| Python z Tkinterem | 3.11+ (sprawdzono 3.14) | instalator z python.org zawiera Tkinter; na Linuksie pakiet `python3-tk` |
| pandas | 3.1.2 | wczytywanie, profil, czyszczenie |
| matplotlib | 3.11.2 | wykresy i osadzenie w oknie (`FigureCanvasTkAgg`) |
| seaborn | 0.13.2 | heatmapa korelacji |
| pytest | 9.2.0 | tylko testy |

Wersje są przypięte w `requirements.txt`; numpy instaluje się jako zależność pandas.

## Instalacja

Windows (PowerShell), w folderze projektu:

```powershell
py -m venv .venv
.venv\Scripts\activate
python -m pip install -r requirements.txt
```

Jeśli PowerShell zablokuje aktywację, uruchom raz `Set-ExecutionPolicy -Scope CurrentUser RemoteSigned`.

Linux / macOS:

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
```

## Uruchomienie

Polecenia uruchamia się z głównego folderu projektu, z aktywnym środowiskiem `.venv`.

### Aplikacja okienkowa

```powershell
python -m data_studio
```

Okno ma cztery zakładki w panelu po lewej; na dole pasek stanu pokazuje wynik ostatniej czynności.

1. **Dane** – „Wczytaj CSV” (np. `data/housing_dirty.csv`), podgląd pierwszych 100 wierszy bieżących danych,
   „Eksportuj bieżące dane CSV”. Błędny plik daje komunikat, a wcześniej wczytane dane zostają.
2. **Profil** – tabela profilu bieżących danych (jeden wiersz na kolumnę) i podsumowanie: wiersze, kolumny,
   pełne duplikaty, braki łącznie.
3. **Czyszczenie** – pięć sekcji: Duplikaty, Braki, Konwersja tekstu na liczby, Reguła zakresu, Outliery (IQR).
   W każdej wybiera się kolumnę i parametry. „Podgląd” pokazuje regułę i liczbę rekordów, których dotknie operacja,
   bez zmiany danych. „Zastosuj” pokazuje ten sam opis w oknie potwierdzenia i dopiero po „Tak” zmienia dane.
   Pod sekcjami: dziennik zmian, „Zapisz raport zmian” i „Reset do danych surowych”.
4. **Wykresy** – typ wykresu, dane surowe albo bieżące i kolumny. Listy pokazują tylko kolumny pasujące do pola
   (liczbowe albo kategorialne) i odświeżają się po zmianie typu, źródła danych, wczytaniu pliku i każdej operacji.
   „Utwórz” pokazuje wykres w oknie, „Zapisz wykres (PNG/PDF/SVG)” zapisuje go w formacie wynikającym z rozszerzenia.

### Pipeline (bez GUI)

```powershell
python -m data_studio.pipeline data/housing_dirty.csv results
```

Wczytuje plik, wykrywa problemy, stosuje reguły z sekcji „Reguły czyszczenia zbioru referencyjnego” i zapisuje
do podanego folderu:

| Plik | Zawartość |
| --- | --- |
| `cleaned.csv` | dane po czyszczeniu |
| `report.md` | raport przed/po: wykryte problemy, reguły IQR, profil przed, operacje z liczbą dotkniętych rekordów, profil po |
| `changes.csv` | dziennik zmian (ten sam format co eksport z GUI) |
| `plots/` | 5 wykresów (każdy typ) dla danych surowych (`_before`) i po czyszczeniu (`_after`), w PNG i SVG |

Wynik jest powtarzalny: `cleaned.csv` i wszystkie wykresy są przy każdym uruchomieniu identyczne bajt w bajt;
różnią się tylko znaczniki czasu w `changes.csv`. Folder `results/` w repozytorium to wynik tego polecenia.

### Zbiór referencyjny od nowa

```powershell
python scripts/make_reference_dataset.py
```

Tworzy `data/housing_dirty.csv` z `data/housing_original.csv` (stały seed, plik identyczny z tym w repozytorium)
i wypisuje, ile problemów którego rodzaju podłożył.

## Dane

Prowadząca nie udostępniła zbioru referencyjnego, dlatego używamy wersji zastępczej.

- `data/housing_original.csv` – California Housing (spis USA z 1990 r., 20 640 wierszy, 10 kolumn) w wersji
  z kolumną `ocean_proximity` z repozytorium [ageron/handson-ml2](https://github.com/ageron/handson-ml2/blob/master/datasets/housing/housing.csv)
  (A. Géron, *Hands-On Machine Learning*; repozytorium na licencji Apache 2.0). Wersja Gérona to zmodyfikowany zbiór
  R. K. Pace, R. Barry, *Sparse Spatial Autoregressions*, Statistics & Probability Letters 33 (1997), udostępniany przez StatLib
  i stronę L. Torgo. Źródło zawiera już 207 braków w `total_bedrooms`.
- `data/housing_dirty.csv` – zbiór referencyjny, generowany powtarzalnie (seed 2025) skryptem
  `scripts/make_reference_dataset.py`. Każdy problem trafia na osobne, pierwotnie kompletne wiersze,
  więc raport musi wykryć dokładnie poniższe liczby:

| Problem | Kolumna | Liczba |
| --- | --- | --- |
| braki liczbowe (podłożone) | `median_income` | 40 |
| braki liczbowe (już w źródle) | `total_bedrooms` | 207 |
| braki tekstowe | `ocean_proximity` | 30 |
| pełne duplikaty (wiersz tuż za oryginałem) | wszystkie | 25 |
| ujemna populacja | `population` | 15 |
| szerokość geograficzna poza Kalifornią (45–60°) | `latitude` | 10 |
| tekst w kolumnie liczbowej (`?`, `brak`, `abc`, `1 234`) | `total_rooms` | 20 |
| outliery IQR (wartości 150–299 przy źródłowym zakresie 1–52) | `housing_median_age` | 8 |

Wynik: 20 665 wierszy. Raport pipeline (`results/report.md`, sekcja „Wykryte problemy”) podaje dokładnie te liczby,
a dodatkowo 1073 naturalne outliery `median_house_value`, opisane niżej.

## Reguły czyszczenia zbioru referencyjnego

Zasada ogólna: nic nie jest usuwane automatycznie. W GUI każda operacja pokazuje regułę i liczbę rekordów przed
zastosowaniem; w pipeline reguły są stałymi na początku `data_studio/pipeline.py`, a raport podaje regułę i liczbę
zmian każdej operacji. Operacje zmieniają tylko wskazaną kolumnę (albo usuwają całe wiersze), nie ruszają danych
surowych i zwracają nową ramkę.

Kolejność i uzasadnienie (wynik: 20 665 → 20 592 wierszy, 10 → 11 kolumn):

| # | Operacja | Reguła | Dotknięte | Uzasadnienie |
| --- | --- | --- | --- | --- |
| 1 | usunięcie pełnych duplikatów | wszystkie kolumny równe | 25 | identyczny blok spisowy zapisany dwa razy to błąd zapisu; duplikaty usuwane najpierw, żeby nie zawyżały kolejnych statystyk (np. median) |
| 2 | konwersja na liczby | `total_rooms` | 20 | `?`, `brak`, `abc`, `1 234` to nie liczby; stają się brakiem i są uzupełniane w kroku 8 |
| 3 | reguła zakresu → usuń wiersz | `latitude` w [32,5; 42,0] | 10 | szerokość 45–60° leży poza Kalifornią: cała lokalizacja wiersza jest niewiarygodna, a przycięcie wymyśliłoby nowe położenie |
| 4 | reguła zakresu → brak | `population` ≥ 0 | 15 | ujemna populacja jest niemożliwa, ale reszta wiersza jest poprawna; zamiana na brak i uzupełnienie medianą zachowuje wiersz |
| 5 | outliery IQR 1,5 → usuń wiersz | `housing_median_age`, granice [−10,5; 65,5] | 8 | wartości 150–299 lat są niemożliwe (źródło ma 1–52) – to błędy, nie rzadkie obserwacje |
| 6 | outliery IQR 1,5 → oznacz | `median_house_value`, granice ok. [−98 200; 482 600] | 1070 | to prawdziwe drogie dzielnice: 964 z nich ma wartość 500 001, czyli ucięcie (górny limit) w danych źródłowych, a nie błąd; usunięcie wycięłoby najdroższe rejony, a przycięcie niczego nie poprawi; kolumna `median_house_value_outlier` pozwala je odfiltrować lub porównać |
| 7 | usunięcie wierszy z brakiem | `ocean_proximity` | 30 | kategorii położenia nie da się wiarygodnie odgadnąć (moda wpisałaby `<1H OCEAN` także nad oceanem); 30 wierszy to 0,15% zbioru |
| 8 | uzupełnienie medianą | `total_rooms` 20, `total_bedrooms` 207, `population` 15, `median_income` 40 | 282 | rozkłady są prawoskośne, więc mediana jest odporniejsza niż średnia; braków jest mało (do 1%), usunięcie wierszy straciłoby poprawne wartości w innych kolumnach |

Różnica 1073 (wykrycie) i 1070 (operacja) przy `median_house_value`: raport liczy granice IQR na danych surowych,
a operacja na bieżących, po usunięciu duplikatów i złych szerokości geograficznych.

Kiedy która decyzja dla wartości odstającej:

- **oznacz** – wartość może być prawdziwa, a chcemy ją widzieć w analizie (tu: `median_house_value`);
- **przytnij** – wartość jest prawdziwa, ale skrajna i zaburza np. średnią albo skalę wykresu; zmienia dane, więc
  tylko świadomie (w tym zbiorze nieużywane);
- **usuń** – wartość jest niemożliwa i nie da się jej poprawić (tu: `housing_median_age` 150–299, `latitude` poza stanem);
- **zostaw** – wartość jest prawdziwa i ważna dla analizy, np. naturalnie długi ogon `population` czy `total_rooms`
  w dużych blokach spisowych (tu: wszystkie pozostałe kolumny).

## Korelacja – interpretacja

Macierz korelacji Pearsona dla danych po czyszczeniu: `results/plots/correlation_after.png`
(przed czyszczeniem: `correlation_before.png` – brak `total_rooms`, bo kolumna zawiera tekst i nie jest liczbowa).
Korelacja opisuje współzmienność dwóch kolumn, **nie** to, że jedna wpływa na drugą.

- `median_income` ↔ `median_house_value`, r = 0,69 – najsilniejszy związek z wartością domów. Zamożniejsze
  dzielnice mają droższe domy, ale dane nie mówią, co jest przyczyną: obie zmienne mogą zależeć np. od lokalizacji.
  Ucięcie wartości na 500 001 zaniża r.
- `total_rooms`, `total_bedrooms`, `population`, `households`, r = 0,85–0,97 – wszystkie rosną z wielkością
  bloku spisowego (wspólny czynnik), więc niosą w dużej mierze tę samą informację.
- `longitude` ↔ `latitude`, r = −0,92 – wynika z kształtu Kalifornii (wybrzeże z północnego zachodu na
  południowy wschód), a nie z zależności między zmiennymi.
- `housing_median_age` ↔ zmienne rozmiaru, r ≈ −0,3 – związek słaby.
- r mierzy tylko zależność liniową; wartość bliska 0 nie wyklucza zależności nieliniowej.

Czyszczenie prawie nie zmienia współczynników (największa różnica 0,015), bo poprawiono niewiele wierszy na ponad 20 tys.

## Architektura

Logika danych jest oddzielona od interfejsu: GUI i pipeline korzystają z tych samych funkcji czyszczenia, sesji
i wykresów. Stan aplikacji jest tylko w obiekcie `DataSession` i w atrybutach okna; moduły nie mają zmiennych
globalnych ze stanem (są tylko stałe).

```mermaid
flowchart TD
    GUI["<b>gui.py</b><br/>okno Tkinter/ttk: zakładki, podgląd, potwierdzenia"]
    PIPE["<b>pipeline.py</b><br/>reguły zbioru referencyjnego, raport przed/po"]
    LOAD["<b>loading.py</b><br/>load_csv: separator, kodowanie, błędy"]
    PROF["<b>profiling.py</b><br/>profile → Profile"]
    SES["<b>session.py · DataSession</b><br/>raw (nietykalne), current, audit_log<br/>apply(op, **params), reset(), report()"]
    CLEAN["<b>cleaning.py</b><br/>czyste funkcje df → (nowy df, dotknięte)"]
    PLOTS["<b>plots.py</b><br/>walidacja kolumn → matplotlib Figure"]

    GUI --> LOAD
    PIPE --> LOAD
    GUI --> SES
    PIPE --> SES
    SES -- wywołuje operację --> CLEAN
    GUI --> PROF
    PIPE --> PROF
    GUI -- FigureCanvasTkAgg --> PLOTS
    PIPE -- savefig --> PLOTS

    classDef main stroke-width:2px
    class SES main
```

Każda operacja czyszczenia to funkcja `(df, **parametry) -> (nowy_df, liczba_dotkniętych)`, która nie zmienia
wejścia. `DataSession.apply` wywołuje ją na `current`, zapisuje wynik i dopisuje `AuditEntry` (czas, operacja,
parametry, kolumny, rekordy przed i po, dotknięte); błąd operacji nie zmienia ani danych, ani dziennika.
Ponieważ operacje są czyste, podgląd w GUI uruchamia tę samą funkcję bez zapisu do sesji. Funkcje wykresów
zwracają `Figure` (bez pyplot), więc ten sam obiekt jest osadzany w oknie i zapisywany do pliku, a nowy wykres
usuwa widżet poprzedniego.

| Plik | Odpowiedzialność |
| --- | --- |
| `data_studio/errors.py` | wspólny wyjątek `DataError` dla przewidzianych błędów |
| `data_studio/loading.py` | `load_csv`: wykrycie separatora, dekodowanie UTF-8, kontrolowane błędy |
| `data_studio/profiling.py` | `profile`: rozmiar, typy, braki, unikalne, duplikaty, statystyki opisowe |
| `data_studio/cleaning.py` | operacje czyszczenia, `range_mask` (wykrycie zakresu), `iqr_rule` i `outlier_mask` (podgląd IQR) |
| `data_studio/session.py` | `DataSession`, `AuditEntry`, raport zmian, zapis CSV |
| `data_studio/plots.py` | 5 typów wykresów z walidacją kolumn, `save_figure` (PNG/PDF/SVG) |
| `data_studio/pipeline.py` | czyszczenie zbioru referencyjnego bez GUI |
| `data_studio/gui.py`, `__main__.py` | interfejs okienkowy, `python -m data_studio` |
| `data_studio/theme.py` | wygląd okna: kolory, zaokrąglone elementy ttk, ostry tekst przy skalowaniu ekranu (Windows) |
| `scripts/make_reference_dataset.py` | powtarzalne „zabrudzenie” oryginalnego zbioru |
| `tests/` | testy pytest na małych, ręcznie zbudowanych ramkach i plikach z `samples/` |
| `samples/` | małe pliki CSV do testów i demonstracji |
| `data/` | zbiór źródłowy i referencyjny |
| `results/` | pliki do oddania wygenerowane przez pipeline |

## Walidacja i obsługa błędów

Przewidziane błędy są zgłaszane jako `DataError` z komunikatem: przyczyna + co zrobić. GUI pokazuje go w oknie
błędu i działa dalej (nadpisane `report_callback_exception`); nieprzewidziany błąd daje ogólny komunikat,
a ślad stosu trafia na konsolę. Pipeline wypisuje komunikat i kończy się kodem 1.

| Scenariusz | Przykładowy komunikat |
| --- | --- |
| błędny plik | „Plik cp1250.csv nie jest zapisany w UTF-8 (bajt 16). Zapisz go ponownie z kodowaniem UTF-8 i wczytaj jeszcze raz.” (także: brak pliku, wadliwy wiersz) |
| puste dane | „Plik empty.csv nie zawiera danych. Wybierz plik CSV z nagłówkiem i co najmniej jednym wierszem.” |
| zły typ kolumny | „Kolumna city nie jest liczbowa. Wybierz kolumnę liczbową (histogram) albo najpierw skonwertuj ją do liczb.” |
| stała kolumna | „Kolumna vat jest stała (jedna wartość: 23), wykres nic nie pokaże. Wybierz kolumnę o zmiennych wartościach.” |
| brak wyboru | „Nie wybrano kolumny w sekcji „Reguła zakresu”. Wybierz kolumnę z listy.”; „Nie wczytano danych. Najpierw wczytaj plik CSV w zakładce Dane.” |
| błąd zapisu | „Nie można zapisać pliku cleaned.csv: Permission denied. Zamknij plik, jeśli jest otwarty (np. w Excelu), albo wybierz inne miejsce.” |
| niepoprawne parametry reguły | „Minimum (10.0) jest większe od maksimum (2.0). Popraw granice zakresu.”; „Pole „Współczynnik” musi być liczbą, a wpisano „abc”. Wpisz liczbę, np. 1.5.”; „Współczynnik IQR musi być dodatni (podano -1.0). Typowo 1.5 albo 3.” |

Pola liczbowe w GUI przyjmują także przecinek dziesiętny (`1,5`); puste pole granicy zakresu oznacza brak granicy.

## Dane testowe

Folder `samples/` zawiera małe pliki o znanej zawartości; zbiór referencyjny opisuje sekcja „Dane”.

| Plik | Zawartość | Oczekiwany wynik |
| --- | --- | --- |
| `comma.csv` | separator `,`, polskie znaki, pusta komórka | 3 kolumny (`id`, `city`, `price`), 2 wiersze, 1 brak w `price` |
| `semicolon.csv` | separator `;`, UTF-8 z BOM (zapis z Excela) | jak wyżej |
| `cp1250.csv` | polskie znaki w kodowaniu Windows-1250 | komunikat o kodowaniu innym niż UTF-8 |
| `bad_row.csv` | wiersz z nadmiarowymi polami | komunikat o wadliwym wierszu |
| `empty.csv`, `header_only.csv` | pusty plik; sam nagłówek | komunikat „nie zawiera danych” |
| `quality.csv` | 9 wierszy z problemem każdego rodzaju (do demonstracji GUI) | patrz niżej |

`quality.csv` w GUI – oczekiwany wynik:

| Krok | Oczekiwany wynik |
| --- | --- |
| Profil | 9 wierszy, 5 kolumn, 1 pełny duplikat; braki: `city` 1, `price` 1; `area` ma typ `str`; `vat` ma 1 unikalną wartość |
| Duplikaty, pusty klucz | dotknie 1 rekordu (9 → 8 wierszy) |
| Duplikaty, klucz `city` | dotknie 3 rekordów (powtórzone `Kraków` i `Łódź`) |
| Reguła zakresu `price` ≥ 0, podgląd | poza zakresem: 1; dane bez zmian do „Zastosuj” |
| Outliery `price` (IQR 1,5) na danych surowych | Q1 = 372 500, Q3 = 520 000, granice [151 250; 741 250], outlierów 2 (−1000 i 9 900 000) |
| Konwersja `area` na liczby | dotknie 1 rekordu (`abc` → brak) |
| Braki `price` → mediana | dotknie 1 rekordu |
| Histogram `vat` | blokada: „Kolumna vat jest stała…” |
| Histogram – lista kolumn | bez `city` i `area` (nieliczbowe) – nieliczbowej kolumny nie da się wybrać |

## Raport testów

Wszystkie 89 testów automatycznych przechodzi, a wszystkie przypadki macierzy testów z instrukcji są zaliczone.
Uruchomienie: `python -m pytest` (szczegóły: `python -m pytest -v`). Testy GUI tworzą ukryte okno; bez środowiska
graficznego są pomijane (`skipped`).

### Testy automatyczne

| Plik | Testy | Co sprawdza |
| --- | --- | --- |
| `test_loading.py` | 8 | separator `,` i `;` → 3 kolumny i polskie znaki; cp1250, wadliwy wiersz, pusty plik, sam nagłówek, brak pliku → `DataError` z podpowiedzią; problemy w `quality.csv` zgodne z tabelą wyżej |
| `test_profiling.py` | 2 | braki (liczba i %), duplikaty, unikalne, typy, statystyki; ramka bez kolumn liczbowych |
| `test_cleaning.py` | 28 | każda operacja na małej ramce: liczba dotkniętych, wejście niezmienione, inne kolumny bez zmian; kontrolowana para duplikatów (pełne i wg klucza); `range_mask` nie zmienia danych; reguła IQR i oznaczanie; stała kolumna bez outlierów; niepoprawne parametry → `DataError` |
| `test_session.py` | 7 | dziennik i nietykalne `raw`; nieudana operacja niczego nie zmienia; reset; raport zmian zapisany i wczytany ponownie; eksport CSV wczytany ponownie przez `load_csv`; błąd zapisu → `DataError` |
| `test_plots.py` | 28 | każdy typ zwraca `Figure` z tytułem i opisami osi i nie zmienia danych; kolumna nieliczbowa, stała, pusta, brak wyboru, brak kolumny, za dużo kategorii → `DataError`; korelacja z dopiskiem o przyczynowości; zapis PNG/SVG/PDF z poprawnym nagłówkiem pliku; nieznany format i błąd zapisu |
| `test_reference_dataset.py` | 1 | generator zbioru jest powtarzalny i podkłada dokładnie zadeklarowane liczby problemów |
| `test_pipeline.py` | 3 | raport wykrywa dokładnie podłożone problemy; pipeline zapisuje wyniki, `cleaned.csv` jest powtarzalny; brak pliku → kod 1 i komunikat |
| `test_gui.py` | 12 | test dymny GUI: wczytanie wypełnia tabele i listy kolumn; błędny plik zostawia poprzednie dane; podgląd nie zmienia danych; zastosowanie odświeża listy (nowa kolumna `_outlier`) i dziennik, reset przywraca dane; okno błędu bez zamknięcia aplikacji; listy kolumn wykresu wg typu i źródła; nowy wykres zastępuje canvas; stała kolumna blokuje wykres i zostawia poprzedni; eksport CSV, raportu i wykresu; anulowany zapis nic nie tworzy |

Log uruchomienia na czystym środowisku przygotowanym dokładnie według sekcji „Instalacja” (Windows 11,
Python 3.14.0, kopia projektu bez `.venv`):

```text
============================= test session starts =============================
platform win32 -- Python 3.14.0, pytest-9.2.0, pluggy-1.7.0
collected 89 items

tests\test_cleaning.py ............................                      [ 31%]
tests\test_gui.py ............                                           [ 44%]
tests\test_loading.py ........                                           [ 53%]
tests\test_pipeline.py ...                                               [ 57%]
tests\test_plots.py ............................                         [ 88%]
tests\test_profiling.py ..                                               [ 91%]
tests\test_reference_dataset.py .                                        [ 92%]
tests\test_session.py .......                                            [100%]

============================= 89 passed in 18.24s =============================
```

Pipeline na tym samym środowisku (`cleaned.csv`, `report.md` i wszystkie wykresy identyczne z `results/`):

```text
> python -m data_studio.pipeline data/housing_dirty.csv out
Zapisano cleaned.csv, report.md, changes.csv i plots/ w out (rekordy: 20665 przed, 20592 po).
> python -m data_studio.pipeline brak.csv out
Błąd: Nie można otworzyć pliku brak.csv: No such file or directory. Sprawdź ścieżkę i uprawnienia.
> python -m data_studio.pipeline samples/cp1250.csv out
Błąd: Plik cp1250.csv nie jest zapisany w UTF-8 (bajt 16). Zapisz go ponownie z kodowaniem UTF-8 i wczytaj jeszcze raz.
```

### Macierz testów z instrukcji

| Przypadek | Oczekiwany rezultat | Dowód | Wynik |
| --- | --- | --- | --- |
| CSV z `,` i `;` | poprawna liczba kolumn | `samples/comma.csv`, `samples/semicolon.csv`; test `test_load_csv_detects_separator_and_keeps_polish_characters` | zaliczony |
| braki liczbowe i tekstowe | strategia działa, raport podaje liczbę zmian | `results/report.md` (przed: braki 207/40/30; operacje: 30 usuniętych, 20+207+15+40 uzupełnionych; po: 0 braków); testy `fill_missing`/`drop_missing` w `test_cleaning.py` | zaliczony |
| duplikaty | usuwane tylko pełne duplikaty albo wskazany klucz | `test_drop_duplicates_removes_only_exact_pair` (z trzech wierszy usuwany tylko pełny duplikat, wiersz różniący się jedną kolumną zostaje); duplikaty wg klucza: parametryzowany test operacji w `test_cleaning.py`; w raporcie 25 usuniętych | zaliczony |
| wartość poza zakresem | wykryta, dane bez zmian do decyzji | `test_range_mask_detects_without_changing_data`, `test_preview_does_not_change_data`; raport: sekcja „Wykryte problemy” (10 i 15) osobno od operacji; w GUI „Podgląd” | zaliczony |
| kolumna stała / nieliczbowa | wykres zablokowany z komunikatem | GUI z `samples/quality.csv`: histogram `vat` → komunikat „jest stała”, `city`/`area` nie ma na liście kolumn liczbowych; testy `test_constant_column_plot_is_blocked_and_keeps_old_plot`, `test_invalid_column_is_blocked_with_message` | zaliczony |
| eksport | CSV wczytuje się ponownie, PNG/PDF/SVG się otwierają | `test_exported_current_data_loads_again`, `test_figure_saves_to_png_svg_and_pdf` (nagłówki `\x89PNG`, `%PDF`, `<?xml`), `test_exports_from_gui`; pliki w `results/` | zaliczony |

## Znane ograniczenia

- Pliki wejściowe muszą być w UTF-8 (z BOM lub bez); separator tylko `,` albo `;`. Przecinek dziesiętny w danych
  (`10,5`) nie jest rozpoznawany: kolumna jest tekstowa, a konwersja na liczby zamieni takie wartości na braki.
- Kolumny typu bool (np. `median_house_value_outlier`) są traktowane jako kategorie: można je pokazać na wykresie
  słupkowym, nie na histogramie ani w korelacji.
- Reguła zakresu i IQR wymagają kolumny liczbowej; kolumnę z tekstem trzeba najpierw skonwertować na liczby.
- Wykres słupkowy i grupa wykresu pudełkowego przyjmują najwyżej 30 kategorii; korelacja w GUI obejmuje wszystkie
  liczbowe, niestałe kolumny.
- Cofnąć można tylko wszystko naraz (reset do danych surowych), nie pojedynczą operację.
- Reguły pipeline są stałymi w `pipeline.py` i dotyczą zbioru referencyjnego; inny plik czyści się w GUI.
- Wczytywanie i rysowanie działają w wątku okna – przy plikach znacznie większych niż zbiór referencyjny okno
  może chwilę nie odpowiadać. Podgląd pokazuje 100 pierwszych wierszy.
- Na Windows okno startuje zmaksymalizowane, bo przy skalowaniu ekranu 125% sekcje czyszczenia nie mieszczą się
  w mniejszym oknie.

## Historia zmian

Praca była prowadzona w repozytorium Git, małymi commitami (moduł razem z testami); pełną historię pokazuje
`git log --oneline`. Zakres poszczególnych laboratoriów:

| Laboratorium | Zakres | Ostatni commit etapu |
| --- | --- | --- |
| Lab. 9 | zakładka Wykresy z osadzonym wykresem, eksport CSV, raportu i wykresów (PNG/PDF/SVG), plik demonstracyjny `quality.csv`, README z raportem testów | `docs: complete README with cleaning rules, architecture and test report` |
| Lab. 8 | GUI: zakładki Dane, Profil, Czyszczenie z podglądem i potwierdzeniem operacji, dziennik zmian, reset | `feat: add GUI with data, profile and cleaning tabs` |
| Lab. 7 | 5 typów wykresów z walidacją kolumn, wykresy przed/po w pipeline, interpretacja korelacji | `docs: add correlation interpretation` |
| Lab. 6 | wczytywanie CSV, profil, zbiór referencyjny, operacje czyszczenia, sesja z dziennikiem zmian, pipeline z raportem przed/po i `cleaned.csv` | `feat: add reproducible cleaning pipeline with before/after report` |

## Źródła, biblioteki i narzędzia AI

Biblioteki: `pandas` (dane), `matplotlib` (wykresy, osadzenie w Tkinter), `seaborn` (heatmapa korelacji),
`pytest` (testy); pozostałe moduły pochodzą z biblioteki standardowej Pythona (m.in. `tkinter`, `dataclasses`,
`pathlib`). Dane: California Housing (źródło w sekcji „Dane”).

Narzędzia AI: podczas realizacji projektu korzystano z narzędzia Claude (Anthropic). Wykorzystany kod został
przeanalizowany i przetestowany przez autora.

Dokumentacja:

- [pandas.read_csv](https://pandas.pydata.org/docs/reference/api/pandas.read_csv.html),
  [pandas User Guide](https://pandas.pydata.org/docs/user_guide/index.html) (braki, duplikaty, Copy-on-Write)
- [Matplotlib: Embed in Tk](https://matplotlib.org/stable/gallery/user_interfaces/embedding_in_tk_sgskip.html),
  [Matplotlib Figure API](https://matplotlib.org/stable/api/figure_api.html)
- [Seaborn tutorial](https://seaborn.pydata.org/tutorial.html), [seaborn.heatmap](https://seaborn.pydata.org/generated/seaborn.heatmap.html)
- Python: [tkinter](https://docs.python.org/3/library/tkinter.html), [tkinter.ttk](https://docs.python.org/3/library/tkinter.ttk.html),
  [tkinter.filedialog](https://docs.python.org/3/library/dialog.html), [dataclasses](https://docs.python.org/3/library/dataclasses.html)
- [pytest](https://docs.pytest.org/)
- Instrukcja projektu „Programowanie V – Projekt 2. Studio jakości i wizualizacji danych” (metoda IQR, kod inspiracyjny `DataSession`)

## Autor

Dawid Szymik – projekt indywidualny.
