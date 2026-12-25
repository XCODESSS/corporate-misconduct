"""D-015 check 1: delay-only run, decision rule and ranking diagnostics."""

import pandas as pd
import pytest
from src.evaluation.v2_baselines import (
    compare_runs,
    delay_only_verdict,
    delay_ranking_diagnostics,
    run_baseline,
)
from src.evaluation.v2_protocol import DELAY_ONLY_MARGIN, RUNS
from tests.test_v2_baselines import (
    _v2_files,
    fake_scorer,
    prohibit_fitting,  # noqa: F401
)


def test_delay_only_run_is_registered_as_pre_registered():
    assert RUNS["B_delay_only"] == {
        "features": ("filing_delay_log_days",),
        "exclude_serial": True,
    }
    assert DELAY_ONLY_MARGIN == 0.029


@pytest.mark.parametrize(
    ("interval", "verdict"),
    [
        ([-0.02, 0.028], "delay_is_enough"),
        ([0.005, 0.028], "delay_is_enough"),  # rule order: margin comes first
        ([0.005, 0.029], "other_features_add_value"),
        ([0.0, 0.05], "inconclusive"),
        ([-0.01, 0.05], "inconclusive"),
    ],
)
def test_verdict_applies_the_rules_in_order(interval, verdict):
    assert delay_only_verdict(interval) == verdict


def test_delay_only_scores_one_feature_and_compare_adds_the_verdict(tmp_path):
    features, manifest = _v2_files(tmp_path)
    results = tmp_path / "results"
    widths = []

    def recording_scorer(x_train, y_train, years, x_test, log_columns):
        widths.append((x_train.shape[1], x_test.shape[1], log_columns))
        return fake_scorer(x_train, y_train, years, x_test, log_columns)

    only = run_baseline(
        "B_delay_only", features, manifest, results, 10, scorer=recording_scorer
    )
    full = run_baseline("B", features, manifest, results, 10, scorer=fake_scorer)
    assert set(map(str, widths)) == {"(1, 1, [])"}
    result = compare_runs(only, full, replicates=10)
    check = result["d015_check_1"]
    assert check["verdict"] == delay_only_verdict(
        result["intervals_95"]["recall_at_5_percent"]
    )
    assert [r["fold"] for r in check["delay_only_folds"]] == [2002, 2004]
    assert "d015_check_1" not in compare_runs(full, only, replicates=10)


def test_diagnostics_report_direction_and_cutoff_ties():
    def fold(year, scores):
        filed = pd.Timestamp(f"{year}-03-01") + pd.to_timedelta(range(40), unit="D")
        return pd.DataFrame(
            {
                "fold": year,
                "target_row": range(40),
                "filing_date": filed.strftime("%d-%m-%Y"),
                "reporting_date": pd.Timestamp(f"{year - 1}-12-31"),
                "logistic_score": scores,
            }
        )

    rising = [i / 100 for i in range(36)] + [0.9] * 4  # 4 tie for 2 places
    falling = [(40 - i) / 100 for i in range(40)]
    first, second = delay_ranking_diagnostics(
        pd.concat([fold(2002, rising), fold(2004, falling)], ignore_index=True)
    )
    assert first == {
        "fold": 2002,
        "later_ranks_riskier": True,
        "tied_at_cutoff_n": 4,
        "tied_at_cutoff_reviewed_n": 2,
    }
    assert second["later_ranks_riskier"] is False
    assert second["tied_at_cutoff_n"] == 1
