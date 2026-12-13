# 1931 religion by district and area

In the [atlas](../outputs/maps/settlements.html), choose **District estimates → 1931 · Religion**, select a district such as Augustowski and expand **Table 11 · Religion by area**. The main map uses harmonised district counts. The panel preserves the regional publication's geography and denominations.

The [source table](../outputs/validation/regional_table11_counts.csv) contains 245 rows for 101 districts in nine volumes. Seventy-two districts have total, town and rural rows. Another 28 have a total alone. Zdołbunowski has only a balanced town row. Select one area before aggregating. The separate urban population over 20,000 category is excluded to prevent double counting.

## Reading the evidence

[The script](../scripts/regional_table11.py) selects combined-sex rows with a complete population and 12 mutually exclusive categories, including all four Evangelical columns. It accepts 242 balanced OCR rows and three rows derived by addition or subtraction. Each category must also balance across areas in complete districts. Arithmetic consistency cannot identify every OCR error. The volume and source page filename are preserved. The match field distinguishes exact population links from 17 rows assigned by approximate population or name.

Seven of the 100 district totals differ from the harmonised population. The signed difference in `base_pop_delta` is detailed minus harmonised. Fractional counts arise when the district geography changes. No source counts are rescaled.

## Comparison with the abridged census

The [abridged returns](../research/short1931/README.md) provide 133 area rows with matching populations under the paired, non-residual district crosswalk. A delta is detailed minus abridged. Blank means the field could not be compared. All 333 comparisons for Roman Catholic, Greek Catholic, Orthodox, Evangelical and Jewish counts agree. The four detailed Evangelical columns are summed for this comparison.

Other Christian requires a separate check. In Augustowski towns the detailed table reports 43 other Christians, 17 Greek Catholics and 106 Evangelicals. The last two groups lack separate abridged counts. Together the three groups equal the abridged 166. In 11 of 12 comparable rows, adding the unlisted denominations explains the difference exactly. In Zdołbunowski towns the ungrouped count already agrees and adding 63 Greek Catholics would overstate it. The columns `ochr_delta`, `xc_omitted` and `xc_grouped_delta` retain both comparisons. An arithmetic match alone cannot establish the original column definition.

Run `python scripts/regional_table11.py` after updating the source transcriptions or national returns. Rebuild the atlas and GeoPackage to publish the results. This audit leaves the model scenarios unchanged.
