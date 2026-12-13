# Source register and Central Lithuania

[1931 regional religion counts and comparisons](REGIONAL_TABLE11.md) ·
[Later Polish estimates and model comparisons](../research/historiography/README.md) ·
[National 1931 town and rural returns](../research/short1931/README.md) ·
[1897 Vilna and 1931 Wilno](../research/wilno/README.md) · [1939 Galicia comparison](../research/galicia1939/README.md)

[Polish geographic names register, validation and corrections](PRNG.md)

## Why the Wilno area is sparse

In the [atlas](../outputs/maps/settlements.html), choose **Central Lithuania · place index**.
The study area uses three surrounding 1934 districts and Wilno city.
Those boundaries do not reconstruct the exact 1920–22 territory.
The 1921 Polish census missed much of this area. Later administrative
changes also brought some enumerated territory into these districts.

| 1934 district | 1931 municipal rows | Municipal index population | Harmonised district estimate | Modern reference entries | 1921 leads |
|---|---:|---:|---:|---:|---:|
| Wileńsko-Trocki | 17 | 214,070 | 214,866 | 2,138 | 64 |
| Święciański | 17 | 136,305 | 136,476 | 1,561 | 64 |
| Oszmiański | 10 | 104,633 | 104,219 | 630 | 84 |
| Wilno city | separate city point | — | 195,073 | 39 | 0 |

District coverage near 100% measures population assigned to points.
The rural identity shares are uniform within each district. No local
evidence in this model establishes village-level language boundaries.

- [1931 municipalities](../outputs/coverage/wilno_municipalities.csv) link
  the printed index rows to their seats. Differences from harmonised
  estimates are retained. The position of Polany remains uncertain.
  Nine Oszmiański rows carry retrospective counts in the 1921 column.
  Wilno-Troki and Święciany have none. The [index notes](gmin1931.md)
  distinguish 1919 footnotes from 1921 returns.
- [1921 review records](../outputs/coverage/wilno_1921_review.csv) preserve
  the original district, municipality, volume, page and row. Coordinates
  falling inside a later polygon can reflect a genuine transfer, a boundary
  error or a namesake. Check Koniawa, Dukszty and Siedlisko first.
- [Modern references](../outputs/coverage/wilno_reference.csv) use Wikidata
  via Geomelon 1.0.0, CC0. Language variants are search aids. The names
  and coordinates establish neither historical existence nor ethnicity.
  The three layers overlap. Never sum their populations.

### Comparing historical and modern names

Select a place in the Central Lithuania index. Buttons under **Possible
name links** navigate between source records and the corresponding modern
place. Searching a Wikidata ID shows records on both sides. For instance,
Q8304493 connects Stare Daugieliszki to the rural seat listed as Daugieliszki.
The atlas preserves each source coordinate. The distance shown is between
the two points in metres, not an estimate of positional accuracy.

The 212 historical leads yield 46 candidate links to 37 modern places.
The 44 municipal records yield 41 links to 37 places. A town and its
surrounding rural municipality may share a seat. The three ambiguous
records have no automatic link. Hoduciszki and Szemetowszczyzna are the
two ambiguous seats. Nowa Wilejka lacks a nearby matching entry.

The CSV and GIS fields `candidate_id`, `matched_alias`, `match_basis`,
`offset_m` and `link_status` preserve the evidence. A normalized historical
name of at least four characters must resolve to one modern item within
5 km, up to 2 km from the original point in the same 1934 district.
Four seats use an alternative GeoNames seat name with a 1 km limit when
the historical spelling finds no nearby match. These comparisons depend
on the initial geocoding. They cannot establish a historical administrative
transfer or independent population count. None changes the model.

The [regional Table 12 audit](REGIONAL_TABLE12.md) reconciles 70 districts outside Wilno. Ten have provisional changes or new row links. Grudziądzki and Kobryński retain discrepancies between detailed and abridged returns.

## Proposed sources by collection status

This inventory describes files and evidence in the project. A reference
in the research notes alone does not count as a collected dataset.

| Source | Current use | Remaining work |
|---|---|---|
| Kiljański district database | Harmonised 1921 and 1931 margins and 1934 polygons | Reconcile changing boundaries locally |
| GUS 1921 gazetteer | Settlement OCR, religion, nationality and coordinates | Resolve rejected OCR and pending locations. Silesian volume XVI still missing |
| GUS 1931 municipal index | Municipal totals and growth | Reconcile local changes and incomplete retrospective counts |
| GUS 1931 Tables 10–12 | Partial regional and district fits | No extracted regional pages for Krakowskie, Lubelskie, Warszawskie, Łódzkie or Śląskie. Recover separate Wilno city volume. Check the [eight-district Table 12 reconstruction](../research/wilno/README.md#table-12-reconstruction) against scans, especially the Oszmiana sex counts and Wilno-Troki Lithuanian discrepancy |
| Russian census 1897 | Language by historical district and nine towns in [Vilna governorate](../research/wilno/README.md) | Align units before comparing changing populations |
| Upper Silesia 1910 language, 1921 plebiscite and 1930 election | Municipal evidence in the Silesian model | Check Polish-speaking Evangelicals in Cieszyn separately |
| Kubijovyč 1939 | Transcribed settlement tables and [comparison map](../research/galicia1939/README.md) | Check discrepancies against original scans |
| Wilno 1919 counts | District figures in index footnotes only | Locate original local returns and establish their territorial scope |
| Lithuanian 1923 claims and Belarusian interwar estimates | No structured series | Record definitions, dates and boundaries before comparison |
| Greek Catholic diocesan schematisms | No parish dataset | Collect parish counts for eastern Galicia and crosswalk parish boundaries |
| Minority-school enrolments | No structured series | Start with 1924–26 Silesian tables. Retain age and enrolment denominators |
| EWZ German resettlement, 1939–41 | No structured series | Separate departure dates and origins for Volhynia, Galicia and Chełm |
| Population exchange registrations, 1944–46 | No structured series | Evaluate coverage and wartime selection before any retrospective use |

The priority for the Wilno area is a historical locality register with
municipal membership and dates, followed by local census or parish counts.
School language, voting, religion and postwar registrations each measure
different populations. None can directly substitute for village identity.

See [regional extraction inventory](../outputs/coverage/census1931_sources.csv),
[parameter evidence](sources_and_parameters.md), [model proposals](model_v0.md#known-limitations--next-steps)
and [research leads](HANDOFF.md#open-questions-and-leads).

## Non-Polish research leads still requiring verification

- **Lithuanian.** Petras Gaučas, *Etnolingvistinė Rytų Lietuvos gyventojų
  raida XVII a. antroji pusė – 1939 m.* Search for the village and parish
  evidence behind the eastern Lithuanian language boundary. Check the
  author's dates, definitions and source pages before assigning a locality.
  Lithuania's 1923 census did not enumerate Polish-administered Wilno.
  A Lithuanian estimate of that territory needs its own attribution.
- **Belarusian.** Arkadź Smolič, *Географія Беларусі* (1919), and Yefim
  Karsky's ethnographic map of the Belarusian linguistic area (1903).
  Compare the extent of speech areas with parish evidence. A boundary
  alone does not quantify the residents of mixed villages.
- **German occupation.** Seek the 1916 Wilna city return and distinguish
  its city limits, wartime population and classification from surrounding
  rural districts. Do not mix it with the 1919 Polish administration counts.
- **Jewish local evidence.** Look for dated community statistics in
  *Pinkas Hakehillot* and YIVO collections. Check whether each count refers
  to a town, congregation or wider community. Language and religion differ.

These are bibliographic leads only. The direct archive checks for
ePaveldas, Demoscope, Internet Archive and the Ukrainian monograph returned
HTTP 403. The two linked research folders document the transcriptions
actually inspected and the changes made from them.
