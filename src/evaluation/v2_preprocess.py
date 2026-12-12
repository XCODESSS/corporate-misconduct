"""Training-fold-only feature preparation for v2 baselines; no model fitting."""

import numpy as np


class FoldPreprocessor:
    """
    log1p on count columns, median imputation and percentile clipping,
    all learned from the training fold only.
    """

    def __init__(
        self, log_columns: list[int], quantiles: tuple[float, float] = (0.01, 0.99)
    ) -> None:
        self.log_columns = list(log_columns)
        self.quantiles = quantiles

    def _prepare(self, x: np.ndarray) -> np.ndarray:
        x = np.array(x, dtype=float, copy=True)
        if np.isinf(x).any():
            raise ValueError("features contain infinite values")
        if self.log_columns:
            x[:, self.log_columns] = np.log1p(np.clip(x[:, self.log_columns], 0, None))
        return x

    def fit(self, x: np.ndarray) -> "FoldPreprocessor":
        x = self._prepare(x)
        observed = ~np.isnan(x)
        medians = np.zeros(x.shape[1])
        for column in range(x.shape[1]):
            if observed[:, column].any():
                medians[column] = np.median(x[observed[:, column], column])
        self.medians_ = medians
        x = np.where(observed, x, medians)
        self.lower_, self.upper_ = np.quantile(x, self.quantiles, axis=0)
        return self

    def transform(self, x: np.ndarray) -> np.ndarray:
        x = self._prepare(x)
        x = np.where(np.isnan(x), self.medians_, x)
        return np.clip(x, self.lower_, self.upper_)
