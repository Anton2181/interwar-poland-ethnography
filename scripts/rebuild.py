"""Rebuild v2, maps and audits from the checked-in source tables."""
from pathlib import Path
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[1]
STEPS = [
    ('model_v0.py', '--v2'),
    ('plurality_changes.py',),
    ('audit_census_sources.py',),
    ('short_national.py',),
    ('downscale_localities.py',),
    ('settlement_margins.py',),
    ('settlement_plurality.py',),
    ('shared_origins.py',),
    ('shared_candidates.py',),
    ('audit_settlements.py',),
    ('coverage_sensitivity.py',),
    ('combined_index.py',),
    ('ordered_villages.py',),
    ('clipped_labels.py',),
    ('braslaw_review.py',),
    ('check_town_rows.py',),
    ('check_seat_allocations.py',),
    ('match_settlement_index.py',),
    ('dwelling_geography.py',),
    ('dwelling_sequence.py',),
    ('estate_neighbours.py',),
    ('dwelling_collisions.py',),
    ('audit_district_matches.py',),
    ('nearby_names.py',),
    ('relocation_review.py',),
    ('validate_urban.py',),
    ('urban_holdout.py',),
    ('huber_sensitivity.py',),
    ('language_holdout.py',),
    ('map_urban_holdout.py',),
    ('town_calibration.py',),
    ('identity_trial.py',),
    ('galicia_trial.py',),  # Separate noncommercial research outputs only.
    ('galicia_scenarios.py',),
    ('galicia_coverage.py',),
    ('galicia_index.py',),
    ('galicia_growth.py',),
    ('galicia_weights.py',),
    ('galicia_towns.py',),
    ('galicia_drivers.py',),
    ('galicia_report.py',),
    ('town_population.py',),
    ('town_report.py',),
    ('map_town_calibration.py',),
    ('check_short_results.py',),
    ('check_partial_returns.py',),
    ('check_provisional.py',),
    ('compare_historiography.py',),
    ('map_validation.py',),
    ('map_area_estimates.py',),
    ('make_maps_v0.py', 'v2'),
    ('make_locality_map_1931.py',),
    ('make_silesia_map.py',),
    ('wilno.py',),
    ('wilno_table12.py',),
    ('regional_table11.py',),
    ('regional_table12.py',),
    ('urban_source_sensitivity.py',),
    ('map_wilno.py',),
    ('municipal_points.py',),
    ('settlement_municipal.py',),
    ('component_index.py',),
    ('municipal_sequence.py',),
    ('unlocated_returns.py',),
    ('unlocated_growth.py',),
    ('index_growth.py',),
    ('map_index_growth.py',),
    ('growth_holdout.py',),
    ('growth_trial.py',),
    ('growth_balance.py',),
    ('growth_stability.py',),
    ('map_growth_stability.py',),
    ('map_growth_holdout.py',),
    ('build_atlas.py',),
    ('build_geopackage.py',),
    ('coverage_guide.py',),
]


def main():
    for script, *args in STEPS:
        print(f'Building with {script}', flush=True)
        subprocess.run([sys.executable, str(ROOT / 'scripts' / script), *args],
                       cwd=ROOT, check=True)
    subprocess.run([sys.executable, '-m', 'unittest', 'discover', '-s', 'tests'],
                   cwd=ROOT, check=True)


if __name__ == '__main__':
    main()
