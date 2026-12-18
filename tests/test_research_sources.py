from pathlib import Path
import sys
import unittest
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'scripts'))
import galicia1939
import wilno_history


class HistoricalSources(unittest.TestCase):
    def test_vilna_governorate(self):
        areas = wilno_history.historical()
        self.assertEqual(len(areas), 7)
        self.assertEqual(areas['pop'].sum(), 1591207)
        self.assertTrue(areas.is_valid.all())

    def test_wilno_short_results(self):
        d = pd.read_csv(ROOT / 'data/processed/model_v2_identity.csv')
        city = d[d.powiat == 'WILNO (MIASTO)'].set_index('group')
        self.assertEqual(city.at['lit', 'literal'], 1579)
        self.assertEqual(city.at['pl', 'literal'], 128628)
        self.assertEqual(city.literal.sum(), 195071)

    def test_galicia_scenarios(self):
        from galicia_scenarios import pairs, compare, OUT, ALL
        data = pairs()
        self.assertTrue(data.record.is_unique)
        self.assertFalse(data.duplicated(['povit_id','hromada_id']).any())
        self.assertTrue(data.distance_m.le(2000).all())
        self.assertTrue(data.model_pop.gt(0).all())
        pd.testing.assert_frame_equal(data.reset_index(drop=True).round(6),
                                      pd.read_csv(OUT/'scenario_pairs.csv'))
        report = compare(data)
        self.assertEqual(set(report.scenario),set(ALL))
        self.assertTrue(report.outside_pp.le(report.gap_including_pp+1e-8).all())
        self.assertTrue(report.outside_pp.le(report.gap_excluding_pp+1e-8).all())
        jewish = report[report.group.eq('jew')]
        self.assertTrue(jewish.gap_excluding_pp.eq(jewish.gap_including_pp).all())
        pd.testing.assert_frame_equal(report.round(6),pd.read_csv(OUT/'scenario_comparison.csv'))

    def test_galicia_coverage(self):
        from galicia_coverage import audit, estate_pairs, OUT
        data = audit()
        self.assertEqual(len(data),3754)
        self.assertEqual(data.pop_total.sum(),5824015)
        base = pd.read_csv(OUT/'scenario_pairs.csv')
        keys = ['povit_id','hromada_id']
        self.assertCountEqual(data[data.matched][keys].itertuples(index=False,name=None),
                              base[keys].itertuples(index=False,name=None))
        extra = estate_pairs(data)
        pd.testing.assert_frame_equal(extra.round(6),pd.read_csv(OUT/'estate_pairs.csv'))
        combined = pd.concat([base,extra])
        self.assertFalse(combined.duplicated(keys).any())
        self.assertTrue(pd.concat([combined.record,extra.record_estate]).is_unique)
        source = pd.read_csv(galicia1939.DATA/'localities_1931_downscaled.csv',usecols=['pop21','kind'])
        for r in extra.itertuples():
            a,b = source.iloc[r.record-1],source.iloc[r.record_estate-1]
            self.assertEqual((a.kind,b.kind),('gmina','estate'))
            self.assertEqual(a.pop21+b.pop21,r.pop21)
            self.assertLessEqual(max(r.distance,r.distance_estate),2000)

    def test_galicia_town_sets(self):
        from galicia_towns import town_sets, results, OUT
        data = town_sets()
        self.assertTrue(data.powiat.is_unique)
        self.assertEqual(data.towns.sum(),101)
        valid = data[data.status.eq('included')]
        self.assertEqual(len(valid),27)
        self.assertEqual(valid.towns.sum(),58)
        self.assertTrue(valid.towns.eq(valid.index_towns).all())
        self.assertTrue((valid.index_pop/valid.model_pop).between(.98,1.02).all())
        lwow = valid.set_index('powiat').loc['LWÓW (MIASTO)']
        self.assertEqual((round(lwow.model_pop),lwow.index_pop,lwow.pop_total),(312231,316177,320300))
        self.assertAlmostEqual(lwow.ref_jew,100*102200/320300)
        saved = pd.read_csv(OUT/'town_sets.csv',keep_default_na=False)
        self.assertEqual(saved.status.tolist(),data.status.tolist())
        pd.testing.assert_frame_equal(results(data).round(6),pd.read_csv(OUT/'town_comparison.csv'))

    def test_community_report(self):
        from galicia_report import GUIDE, render
        text = GUIDE.read_text()
        self.assertEqual(render(text), text)

    def test_galicia_drivers(self):
        from galicia_drivers import OUT, drivers
        frame = pd.read_csv(OUT/'town_drivers.csv')
        pd.testing.assert_frame_equal(frame, drivers().reset_index(drop=True), atol=1e-8)
        self.assertFalse(frame.duplicated(['powiat', 'rel', 'lang']).any())
        recomputed = 100 * frame.fitted * (frame.minority_max_weight-frame.best_weight) / frame.urban
        self.assertTrue((recomputed-frame.change_pp).abs().lt(1e-8).all())

    def test_galicia_trial(self):
        from galicia_trial import matched, scores, OUT
        pairs = matched()
        self.assertTrue(pairs.record.is_unique)
        self.assertFalse(pairs.duplicated(['povit_id','hromada_id']).any())
        self.assertTrue(pairs.distance_m.le(2000).all())
        strict = pairs[pairs.strict]
        self.assertTrue(strict.marks.isna().all())
        self.assertTrue(strict.distance_m.le(1000).all())
        self.assertTrue(strict.pop_ratio.between(.8,1.25).all())
        pd.testing.assert_frame_equal(pairs.round(6).reset_index(drop=True),
                                      pd.read_csv(OUT/'identity_pairs.csv'))
        report = scores(pairs)
        pd.testing.assert_frame_equal(report.round(6),pd.read_csv(OUT/'identity_comparison.csv'))
        self.assertTrue(report.closer.le(report.records).all())
        self.assertFalse(report[report.group.eq('jew')].include_latyn.any())

    def test_galicia_checks(self):
        frames = [galicia1939.read_source(s) for s in galicia1939.BLOBS]
        issues = galicia1939.check(pd.concat(frames))
        source = pd.read_csv(galicia1939.OUT / 'upstream_checks.csv')
        fields = ['errorType','error_row','error_col','value','expected']
        self.assertEqual(set(issues.scope), {'within'})
        self.assertCountEqual(issues[fields].itertuples(index=False,name=None),
                              source[fields].itertuples(index=False,name=None))

    def test_rural_index_selection(self):
        from galicia_index import compare, selection, summarize, OUT, IDS
        pairs = compare()
        self.assertFalse(pairs.duplicated(IDS).any())
        self.assertFalse(pairs.duplicated(['powiat','name']).any())
        self.assertTrue(pairs[['pop21','pop31','pop_total']].gt(0).all().all())
        example = pairs[pairs.name.eq('Kamionka Wołoska')].iloc[0]
        self.assertEqual((example.pop21,example.pop31,example.pop_total),(9379,10549,11330))
        self.assertTrue(pd.isna(example.qid))
        districts = selection(pairs)
        self.assertTrue(districts[['index_only','compared']].gt(0).all().all())
        for file, data in [('rural_index',pairs.round(4)), ('rural_selection',districts.round(4)),
                           ('rural_index_summary',summarize(pairs).round(2).reset_index())]:
            pd.testing.assert_frame_equal(data,pd.read_csv(OUT/(file+'.csv')),check_dtype=False)

    def test_rural_weights(self):
        from galicia_weights import weights, scores, OUT
        rows, cells = weights()
        for method, keys in [('district',['powiat']), ('district_size',['powiat','size'])]:
            expected = cells[cells.method.eq(method) & cells.pairs.gt(0)].set_index(keys)
            sums = rows.groupby(keys,observed=True)[method].sum()
            self.assertEqual(len(expected),len(sums))
            self.assertTrue((sums-expected.target).abs().lt(.001).all())
            self.assertTrue(rows[method].ge(rows.pop31-.001).all())
        result = scores(rows).round(5)
        self.assertTrue(result.signed_pp.abs().le(result.outside_pp).all())
        self.assertTrue(result.effective_n.between(1,len(rows)).all())
        pd.testing.assert_frame_equal(result,pd.read_csv(OUT/'rural_weights.csv'))
