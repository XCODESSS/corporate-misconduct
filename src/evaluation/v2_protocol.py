"""Pre-registered v2 baseline protocol: constants only, no fitting.

Every choice here is fixed before any v2 model result exists. Changing
a value after results are seen requires a new contract name and a new
decision record.
"""

from configs.dataset_v2 import V2_FEATURE_COLUMNS
from configs.settings import MODEL_FEATURE_COLUMNS

FILING_DATE_FORMAT = "%d-%m-%Y"

COUNT_FEATURES = (
    "mda_char_count",
    "mda_word_count",
    "mda_sentence_count",
    "mda_table_count",
)

MODELS = ("dummy", "logistic")

DELAY_FEATURE = "filing_delay_log_days"

RUNS: dict[str, dict] = {
    "A": {"features": tuple(MODEL_FEATURE_COLUMNS), "exclude_serial": True},
    "A_serial": {"features": tuple(MODEL_FEATURE_COLUMNS), "exclude_serial": False},
    "B": {"features": tuple(V2_FEATURE_COLUMNS), "exclude_serial": True},
    # D-014 follow-ups, fixed before either run exists.
    "B_no_delay": {
        "features": tuple(c for c in V2_FEATURE_COLUMNS if c != DELAY_FEATURE),
        "exclude_serial": True,
    },
    "B_no_late": {
        "features": tuple(V2_FEATURE_COLUMNS),
        "exclude_serial": True,
        "max_filing_delay_days": 365,
    },
}

# Fold-year ranges reported separately in comparisons (D-014).
ERAS = {"1998-2006": (1998, 2006), "2010-2018": (2010, 2018)}

POLICY = {
    "contract": "v2-baselines-v1",
    "seed": 52,
    "queue_fraction": 0.05,
    "min_test_positives": 30,
    "min_single_year_folds": 10,
    "fallback_window_years": 2,
    "clip_quantiles": [0.01, 0.99],
    "log1p_features": list(COUNT_FEATURES),
    "imputation": "training_fold_median",
    "logistic": {
        "C": 1.0,
        "solver": "lbfgs",
        "class_weight": None,
        "max_iter": 1000,
        "random_state": 52,
    },
    "calibration": {
        "method": "sigmoid",
        "holdout_fraction": 0.20,
        "scoring_model": "model_fitted_before_calibration_years",
    },
    "serial_case_key": ["cik", "matched_fraud_start", "matched_fraud_end"],
    "tie_break": "seeded_uniform_per_fold",
    "claim_scope": "retrospective_recorded_case_ranking",
    "execution_owner": "user",
}
