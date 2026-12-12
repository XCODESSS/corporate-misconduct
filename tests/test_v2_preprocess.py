import numpy as np
import pytest
from src.evaluation.v2_preprocess import FoldPreprocessor


def test_log_impute_and_clip_are_learned_from_training_rows_only():
    train = np.array(
        [[0.0, 1.0], [9.0, np.nan], [99.0, 3.0], [999.0, 5.0]],
    )
    pre = FoldPreprocessor(log_columns=[0], quantiles=(0.0, 1.0)).fit(train)
    assert pre.medians_[1] == 3.0
    out = pre.transform(np.array([[99999.0, np.nan], [-5.0, 100.0]]))
    assert out[0, 0] == pytest.approx(np.log1p(999.0))
    assert out[0, 1] == 3.0
    assert out[1, 0] == 0.0
    assert out[1, 1] == 5.0


def test_percentile_clipping_limits_outliers():
    train = np.arange(101, dtype=float).reshape(-1, 1)
    pre = FoldPreprocessor(log_columns=[], quantiles=(0.01, 0.99)).fit(train)
    assert pre.transform(np.array([[-50.0], [500.0]])).ravel().tolist() == [1.0, 99.0]


def test_all_missing_training_column_is_filled_with_zero():
    train = np.array([[1.0, np.nan], [2.0, np.nan]])
    pre = FoldPreprocessor(log_columns=[], quantiles=(0.0, 1.0)).fit(train)
    assert pre.transform(np.array([[1.5, np.nan]])).tolist() == [[1.5, 0.0]]


def test_infinite_values_are_rejected():
    with pytest.raises(ValueError, match="infinite"):
        FoldPreprocessor(log_columns=[]).fit(np.array([[np.inf]]))
