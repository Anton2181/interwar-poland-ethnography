# Urban language errors across provinces

Open the [offline atlas](../outputs/maps/settlements.html), choose **Urban language errors**, select a mother tongue and change the prediction method. Red marks underestimates and blue marks overestimates. Each polygon describes town residents in the district. Select one to see the source pages, published share and errors in percentage points. Grey means there is no comparison for the selected method and language.

The [Polish comparison](URBAN_HOLDOUT.md) uses its own regression and a detailed IPF benchmark. For the other five groups the [district file](../outputs/validation/language_holdout.csv) covers 337 comparisons in 215 distinct districts. A district may appear for several groups.

## Mean absolute error in percentage points

| Mother tongue | Districts | Provinces | District share | Generic IPF | Proxy | Blend | Adjusted proxy |
|---|---:|---:|---:|---:|---:|---:|---:|
| Yiddish and Hebrew | 169 | 16 | 22.97 | 1.37 | 1.19 | 1.19 | 1.22 |
| German | 83 | 12 | 3.64 | 2.49 | 0.88 | 0.89 | 1.09 |
| Ukrainian and Ruthenian | 48 | 4 | 29.08 | 6.71 | 3.14 | 3.14 | 2.97 |
| Belarusian | 19 | 4 | 18.99 | 5.73 | 3.89 | 3.89 | 2.78 |
| Russian | 18 | 5 | 2.81 | 3.36 | 3.62 | 3.36 | 3.87 |

Every district within a row has equal weight. The samples differ by language. The adjusted proxy improves the average for two groups and can still fail locally. In Horochowski it underestimates Ukrainian and Ruthenian by 16.88 points. In Suwalski it predicts 21.26% Russian against 1.73% published. For Russian even the district share performs better on average than these alternatives.

## Evidence and calculation

1. Start with [paired abridged returns](../research/short1931/README.md) excluding residual reconstructions. Require a reported count in every stratum for the comparison religion and at least one reported field for each grouped language. The combined printed language counts and religious counts must each reconcile to a positive district total. Grouping Yiddish with Hebrew and Ukrainian with Ruthenian allows for variation in printed categories. An absent group cannot supply a zero observation.
2. Withhold urban and rural language counts during prediction. The district baseline applies the district language percentage to towns. Generic iterative proportional fitting (IPF) uses the same fixed starting table for both areas, the district language totals and the available urban and rural religion counts. For unreported or incompatible religion categories the remaining urban population is distributed proportionately within the residual.
3. The proxy applies the urban fraction of a religious population to the district count for a language group. The comparisons use Jewish religion for Yiddish and Hebrew, Evangelical for German, Greek Catholic for Ukrainian and Ruthenian, and Orthodox for Belarusian and Russian. These associations vary geographically. The results describe aggregate language reporting and cannot classify individuals.
4. For each language, hold out an entire province when estimating either calibration. The blend finds the weight between zero and one on the proxy that minimises summed absolute errors in urban shares elsewhere. It uses the weighted median of (observed − IPF) / (proxy − IPF), weighted by the absolute difference between proxy and IPF. The adjusted proxy instead learns the median difference between language and religion in log urban-to-rural odds. Add half a person to each count before taking logs. Add the learned difference to the held-out religion log odds and convert back to an urban fraction.
5. Constrain each prediction so both urban and rural language counts fit the respective populations and sum to the district count. Signed error equals prediction minus published share. The adjusted method was explored after inspecting the first comparisons. A new sample would be needed to confirm its performance.

Each group is evaluated independently. Combining predictions for different groups may exceed the urban population. These experiments therefore remain separate from the atlas identity scenarios. The [rebuild](../scripts/rebuild.py) writes the results to the GIS table `language_holdout` with keys `powiat` and `language`.
