# Detailed 1931 language counts in five regional volumes

[Counts](../outputs/validation/regional_table12_counts.csv) · [Proposed changes](../outputs/validation/regional_table12_changes.csv) · [Model sensitivity](../outputs/validation/regional_table12_trial.csv)

Open **District estimates** in the [offline atlas](../outputs/maps/settlements.html), choose 1931 model scenarios, search for Łuniniecki and expand the Table 12 panel. The census figures stay the same when the model scenario changes. The trial panel compares only the central scenario with a refit.

Together with the [Wilno reconstruction](../research/wilno/README.md#table-12-reconstruction), the atlas now exposes detailed source counts for 78 districts. The five volumes below supply 70 of those districts, covering 5,696,479 residents. Of these, 61 districts have separate town and countryside rows and nine have only a district total in this comparison. Sum the 70 total rows alone to avoid double counting.

| Volume | Districts | Including provisional reconstructions |
|---|---:|---:|
| Białostockie | 11 | 3 |
| Nowogródzkie | 4 | 0 |
| Poleskie | 8 | 2 |
| Pomorskie | 17 | 4 |
| Poznańskie | 30 | 1 |

## Evidence

The [reconstruction script](../scripts/regional_table12.py) starts from the [processed all-sex Table 12 rows](../data/processed/tabl12). The page column identifies an OCR file under `data/interim/census1931` in the corresponding volume. The status column preserves the source processing status, including rows previously obtained by subtraction. The provisional flag identifies the ten districts with new links or proposed corrections. The source files are unchanged.

Every row sums to its population. Each town and rural pair reproduces all district categories. Eight language counts and a grouped residual must reconcile to the harmonised district base. Nowogródzki is excluded because the population changed during boundary harmonisation. Unassigned OCR blocks remain excluded except for these two documented links.

- Ostrołęcki uses the detached town row labelled Ostrołęka and rural row 50 of p060.json, counting from zero. The two rows match the district language totals as well as the population and Polish counts on abridged page 303.
- Nowotomyski uses the two detached Nowy Tomyśl rows in page order. Both population and German speakers in the first row are short by 1,000. The district balance and page 480 agree on 24,521 residents and 1,708 German speakers.

The change file lists 30 cell proposals relative to the processed transcription. Some rows already add up despite a category problem. In Wąbrzeski, all three Belarusian speakers in the district were recorded outside towns. The town row assigns 700 to Belarusian and 417 to German. The district minus rural counts and page 567 support zero and 1,117 respectively. In Łuniniecki the rural counts of 51 Czech and four unstated become one and 54, with 27 unstated in each sex row.

For Poleskie, `tut` records the local or tutejszy category and there is no separate Ruthenian column. Elsewhere `rus` denotes Ruthenian and `ru` Russian. A blank comparison means the category was unavailable or incomparable. The detailed table includes a not-stated column.

## Disagreements and interpretation

The script also compares available fields against [abridged returns](../research/short1931/README.md). Differences are detailed minus abridged counts. Of 321 comparisons, 318 agree. The three differences below remain open. Both publications can share upstream census data, so agreement is an arithmetic check.

| District | Area and language | Detailed | Abridged |
|---|---|---:|---:|
| Grudziądzki | Urban Polish | 3,849 | 3,839 |
| Grudziądzki | Rural Polish | 31,053 | 31,063 |
| Kobryński | Urban Russian | 609 | 607 |

The ten experimental refits preserve the existing religion margins and district language constraints. The reconstructed Table 12 proportions divide the grouped residual and distribute languages between towns and countryside before fitting. The largest central identity change is in Łuniniecki, with approximately 167 more people assigned Polish, 95 fewer Belarusian and 80 fewer German. The result measures sensitivity to the proposed inputs. The trial stays separate from all main scenarios pending comparison with original scans.

Run `python scripts/regional_table12.py` to regenerate the tables. The full rebuild packages them in the GIS file and atlas.

### Urban Polish validation

[Refitting the 217-district comparison](../outputs/validation/urban_source_sensitivity.csv) with the detailed Grudziądzki split raises its urban Polish share from 86.17% to 86.40%. The regional regression holds out its entire province, so this substitution changes its own observed error without changing its own prediction. Predictions elsewhere move by at most 0.013 percentage points. Mean absolute error falls from 2.708 to 2.706 points. The Huber trial changes by at most 0.030 points elsewhere and its mean absolute error falls from 2.510 to 2.508. The ordering of the four methods stays the same. The benchmark retains the abridged source pending verification. Run `python scripts/urban_source_sensitivity.py` after regenerating the regional tables.
