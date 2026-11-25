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
