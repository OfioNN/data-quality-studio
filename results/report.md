# Raport jakości danych – przed i po czyszczeniu

## Wykryte problemy (dane surowe)

```
braki: total_bedrooms: 207
braki: median_income: 40
braki: ocean_proximity: 30
pełne duplikaty: 25
tekst w kolumnie liczbowej: total_rooms: 20
poza zakresem [32.5, 42.0]: latitude: 10
poza zakresem [0, None]: population: 15
outliery IQR 1.5: housing_median_age: 8
outliery IQR 1.5: median_house_value: 1073
```

## Reguły IQR (dane surowe, factor 1.5)

```
housing_median_age: Q1=18.0, Q3=37.0, granice [-10.5, 65.5], decyzja: drop
median_house_value: Q1=119600.0, Q3=264800.0, granice [-98200.0, 482600.0], decyzja: flag
```

## Przed

```
Rekordy: 20665, kolumny: 10, pełne duplikaty: 25

                      dtype  missing  missing_pct  unique
longitude           float64        0         0.00     844
latitude            float64        0         0.00     872
housing_median_age  float64        0         0.00      60
total_rooms             str        0         0.00    5929
total_bedrooms      float64      207         1.00    1923
population          float64        0         0.00    3902
households          float64        0         0.00    1815
median_income       float64       40         0.19   12912
median_house_value  float64        0         0.00    3842
ocean_proximity         str       30         0.15       5
```

## Operacje

```
       operacja                                                                  parametry  rekordy_przed  rekordy_po  dotkniete
drop_duplicates                                                                         {}          20665       20640         25
     to_numeric                                                  {'column': 'total_rooms'}          20640       20640         20
    apply_range {'column': 'latitude', 'action': 'drop', 'minimum': 32.5, 'maximum': 42.0}          20640       20630         10
    apply_range   {'column': 'population', 'action': 'nan', 'minimum': 0, 'maximum': None}          20630       20630         15
handle_outliers          {'column': 'housing_median_age', 'action': 'drop', 'factor': 1.5}          20630       20622          8
handle_outliers          {'column': 'median_house_value', 'action': 'flag', 'factor': 1.5}          20622       20622       1070
   drop_missing                                           {'columns': ['ocean_proximity']}          20622       20592         30
   fill_missing                            {'column': 'total_rooms', 'strategy': 'median'}          20592       20592         20
   fill_missing                         {'column': 'total_bedrooms', 'strategy': 'median'}          20592       20592        207
   fill_missing                             {'column': 'population', 'strategy': 'median'}          20592       20592         15
   fill_missing                          {'column': 'median_income', 'strategy': 'median'}          20592       20592         40
```

## Po

```
Rekordy: 20592, kolumny: 11, pełne duplikaty: 0

                              dtype  missing  missing_pct  unique
longitude                   float64        0          0.0     844
latitude                    float64        0          0.0     862
housing_median_age          float64        0          0.0      52
total_rooms                 float64        0          0.0    5924
total_bedrooms              float64        0          0.0    1923
population                  float64        0          0.0    3886
households                  float64        0          0.0    1815
median_income               float64        0          0.0   12897
median_house_value          float64        0          0.0    3842
ocean_proximity                 str        0          0.0       5
median_house_value_outlier     bool        0          0.0       2
```
