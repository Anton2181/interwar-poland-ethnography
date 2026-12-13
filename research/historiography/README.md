# Later Polish estimates of nationality

[Scenario totals](scenarios.csv) · [Parameter evidence](../../docs/sources_and_parameters.md) · [Wilno evidence](../wilno/README.md)

A historical reconstruction may change the answer to two distinct questions.
Did enumerators record the answers residents gave? How would residents have
identified nationally if asked about nationality instead of mother tongue?
A difference between a historian's national estimate and the published
language count alone cannot separate those effects.

## Comparisons available now

The former Prussian part of Polish Silesia provides a regional comparison.
The eight districts in section 4 of the parameter notes exclude Bielsko,
Bielsko city and Cieszyn. The project cites F. Serafin, *Stosunki społeczne
i demograficzne*, p. 87 via A. Namysło, for a Polish research range of
130,000–210,000 Germans around 1931. It cites M. Czapliński, *Śląsk*,
p. 439 via Namysło, for a German research estimate of about 250,000.
These are secondary citations. The original pages still need checking.

| German population in the project zone | People |
|---|---:|
| German mother tongue | 68,735 |
| Central reconstruction | 170,644 |
| High minority scenario | 252,476 |

The central reconstruction adds 101,909 people. The project used these
historical estimates when choosing the conversion rates, so agreement
is a calibration check. A new independent test would require evidence
such as school enrolment by language with age and school access controls.

Nationally the model moves from 21,997,807 in the literal Polish category
to 20,792,310 (65.15%) in the central scenario. It retains 707,251 people
in the Polesian category. A reconstruction allocating all of them to
Belarusians would raise that group's share from 4.11% to 6.32% with
everything else fixed. That accounting choice alone changes the comparison
by 2.22 percentage points. It does not show how those people identified.

In the Wilno study area the central scenario lowers the Polish count by
37,064 and raises the Belarusian and Lithuanian counts by 25,628 and
13,485. The Lithuanian count ranges from 63,094 to 130,524 across
the scenarios. The four units include Wilno city, Wileńsko-Trocki,
Oszmiański and Święciański. This is a 1934 district approximation.
A figure for Wilno voivodeship or the former Republic of Central Lithuania
needs a territorial crosswalk before comparison.

## Priority Polish literature

These are bibliographic leads. No numerical correction below has been
verified against the original edition or used to train the model.

| Study | Comparison to extract |
|---|---|
| Jerzy Tomaszewski, *Rzeczpospolita wielu narodów* (1985) and *Ojczyzna nie tylko Polaków* (1985) | Start with the nationwide reconstruction. Record reference year, denominator, nationality definitions and allocation of local speakers. Check whether both books repeat one estimate. |
| Jerzy Tomaszewski, *Z dziejów Polesia 1921–1939* (1963) | Check what evidence justifies reallocating people recorded as *tutejsi* and whether the author gives a district breakdown. |
| Piotr Eberhardt, *Przemiany narodowościowe na Litwie* (1997) and *Przemiany narodowościowe na Białorusi* (1994) | Identify which tables use present-day frontiers and which reproduce earlier censuses. Separate Wilno city from its hinterland. |
| Grzegorz Hryciuk, *Przemiany narodowościowe w Galicji Wschodniej i na Wołyniu w latach 1931–1948* (2005) | Separate corrections for 1931 from projections to 1939. Compare treatment of Polish-speaking Greek Catholics and Ukrainian-speaking Roman Catholics with Kubijovyč. |

For each table retain the edition, page, geographic units, date, reported
category, denominator and the author's derivation. A national adjustment
should constrain the national comparison only. Assigning the same fraction
to every village would create unsupported local precision.

Run `python scripts/compare_historiography.py` after rebuilding v2.
The CSV sums rounded district estimates. Literal means the model's
language-based scenario, including its residual splits. The scenarios
describe assumptions and do not give statistical confidence limits.
