# Estimating urban Polish mother tongue across provinces

[Map](../outputs/maps/urban_polish_holdout.png) · [Predictions and errors](../outputs/validation/urban_polish_holdout.csv) · [Abridged census returns](../research/short1931/README.md)

![Published shares, predictions and signed errors](../outputs/maps/urban_polish_holdout.png)

The experiment covers 217 districts and 4,545,584 urban residents in 16 provinces. The estimated quantity is the percentage of town residents reporting Polish mother tongue in each district. The entire polygon carries that town estimate. The model cannot identify particular households, neighbourhoods or ethnic identities.

## How the predictions are made

The source has separate town and rural returns. Each pair adds up exactly to the base district totals for population, Roman Catholic residents and Polish speakers. The selection uses this reconciliation as a quality check. The residual flag marks a return derived by subtraction.

For each province we remove all its districts from training, fit ordinary least squares to the remaining districts with equal weight and predict each excluded district. We repeat this for every province. We hold out the division of Polish speakers between town and countryside. District totals, town population and town Roman Catholic counts remain available.

The response is the urban Polish share minus the district Polish share. The six predictors, expressed as fractions, are

1. Urban Roman Catholic share minus district Roman Catholic share
2. District Polish share minus district Roman Catholic share
3. District share reporting Jewish religion minus the combined share reporting Yiddish or Hebrew
4. District Orthodox share
5. District Greek Catholic share
6. Urban fraction of the district population

All shares in a district use the same district population denominator except urban shares, which use the town population. The regression includes an intercept. We add its predicted difference to the district share. For a district with P Polish speakers, U urban residents and R rural residents, the implied urban Polish count must lie between max(0, P − R) and min(U, P). We clip predictions to this interval and assign the balance to rural residents.

The Huber trial uses the same district folds, inputs and count constraints. During training it uses quadratic loss up to one percentage point of error and linear loss beyond that. This limits the influence of large residuals. The threshold is an exploratory modelling choice. Evaluation still uses the full errors. The static map shows least squares. In the atlas, select **Urban language errors → Polish → Huber regression** to inspect the trial.

## Results in percentage points

| Method | Mean absolute error | Median absolute error | Largest absolute error | Mean weighted by urban population |
|---|---:|---:|---:|---:|
| District Polish share | 14.36 | 11.80 | 45.98 | 14.39 |
| District Polish share plus the Roman Catholic share difference | 3.56 | 1.33 | 33.17 | 3.11 |
| Least squares | 2.71 | 1.82 | 17.52 | 2.49 |
| Huber regression | 2.51 | 1.36 | 18.01 | 2.27 |

Huber improves on least squares in 130 districts and nine of the 16 [province averages](../outputs/validation/urban_polish_provinces.csv). Poznańskie gains 0.81 points. Ziemia Wileńska loses 0.49 points across its four eligible districts. Both methods have their largest error in Lwowski, where Huber predicts 50.85% against 68.86% reported. Positive values of `huber_gain_pp` indicate lower mean absolute error with Huber.

Least squares reduced absolute error against the Roman Catholic adjustment in 107 of 217 districts. Its lower mean reflects smaller large errors. The simpler adjustment had the lower median. In Lwowski least squares predicted 51.33% against 68.86% published. In Włodawski it overestimated by 12.84 points. Signed errors in the file equal predicted minus published share.

In the 46 districts also covered by the [detailed language benchmark](PROJECT.md#urban-language-benchmark), mean absolute errors for Polish alone were 1.45 points for Huber, 1.87 for least squares, 2.04 for the Roman Catholic adjustment and 2.64 for IPF with separate regional seeds. The IPF model uses more detailed area religion data and regional census tables, and estimates all languages jointly. It has a different information set and training procedure. This comparison cannot establish performance on other languages.

Both regressions remain experimental. They preserve measured returns and leave unchanged the six identity scenarios. The sample excludes districts with unmatched boundaries or no paired return. Predictions for those districts could have different errors.

## Sensitivity to the Huber threshold

The [five fixed thresholds](../outputs/validation/huber_sensitivity.csv) use the same 217 districts and province exclusions. The threshold controls when training loss becomes linear. It never caps the reported prediction error.

| Threshold (pp) | Mean absolute error | Median | 90th percentile | Largest error |
|---:|---:|---:|---:|---:|
| 0.25 | 2.51 | 1.34 | 6.13 | 18.36 |
| 0.50 | 2.50 | 1.31 | 6.03 | 18.17 |
| 1.00 | 2.51 | 1.36 | 6.19 | 18.01 |
| 2.00 | 2.54 | 1.40 | 6.32 | 17.88 |
| 4.00 | 2.58 | 1.55 | 6.28 | 17.81 |

All five fits improve on least squares in mean absolute error and have a larger worst error. The original 1-point setting remains in the map. Selecting the lowest observed error on these same provinces would require independent validation. The largest [district spread](../outputs/validation/huber_districts.csv) is 2.04 points in Łukowski, where predictions range from 68.08% to 70.12%. In the atlas select Huber regression, choose a district and expand **Huber threshold sensitivity**. The spread covers only this modelling choice.

## Reproduction

Run `python scripts/validate_urban.py`, `python scripts/urban_holdout.py`, `python scripts/huber_sensitivity.py` and `python scripts/map_urban_holdout.py`. The full rebuild also adds the `urban_polish_holdout` table to the GIS package. Join on `powiat`. Fields ending in `_pct` contain percentages and `_error_pp` contains signed percentage-point errors. Missing IPF entries indicate no comparable detailed benchmark.
