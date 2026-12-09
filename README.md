# Studio jakości i wizualizacji danych

> Szkielet – pełna dokumentacja powstaje w Etapie 6.

## Dane

Prowadząca nie udostępniła zbioru referencyjnego, dlatego używamy wersji zastępczej.

- `data/housing_original.csv` – California Housing (spis USA z 1990 r., 20 640 wierszy, 10 kolumn) w wersji
  z kolumną `ocean_proximity` z repozytorium [ageron/handson-ml2](https://github.com/ageron/handson-ml2/blob/master/datasets/housing/housing.csv)
  (A. Géron, *Hands-On Machine Learning*; repozytorium na licencji Apache 2.0). Wersja Gérona to zmodyfikowany zbiór
  R. K. Pace, R. Barry, *Sparse Spatial Autoregressions*, Statistics & Probability Letters 33 (1997), udostępniany przez StatLib
  i stronę L. Torgo. Źródło zawiera już 207 braków w `total_bedrooms`.
- `data/housing_dirty.csv` – zbiór referencyjny, generowany powtarzalnie (seed 2025):
  `python scripts/make_reference_dataset.py`. Każdy problem trafia na osobne, pierwotnie kompletne wiersze,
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

Wynik: 20 665 wierszy.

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
