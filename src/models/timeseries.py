"""Lightweight Darts-inspired TimeSeries container and evaluation metrics."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Dict, Optional, Tuple

import numpy as np
import pandas as pd


@dataclass
class TimeSeries:
    """Darts-inspired univariate time series with optional future/past covariates."""

    dates: pd.DatetimeIndex
    values: np.ndarray
    covariates: Optional[pd.DataFrame] = None
    sku_id: str = "UNKNOWN"

    @classmethod
    def from_dataframe(
        cls,
        df: pd.DataFrame,
        time_col: str = "Date",
        value_col: str = "Unit_Demand",
        covariate_cols: Optional[list[str]] = None,
        sku_id: str = "UNKNOWN",
    ) -> "TimeSeries":
        ordered = df.sort_values(time_col).reset_index(drop=True)
        dates = pd.DatetimeIndex(ordered[time_col])
        values = ordered[value_col].to_numpy(dtype=float)
        covs = ordered[covariate_cols].copy() if covariate_cols else None
        return cls(dates=dates, values=values, covariates=covs, sku_id=sku_id)

    def __len__(self) -> int:
        return len(self.values)

    def split_after_idx(self, idx: int) -> Tuple["TimeSeries", "TimeSeries"]:
        """Split series into train [:idx] and validation [idx:]."""
        train_cov = self.covariates.iloc[:idx].reset_index(drop=True) if self.covariates is not None else None
        val_cov = self.covariates.iloc[idx:].reset_index(drop=True) if self.covariates is not None else None
        return (
            TimeSeries(self.dates[:idx], self.values[:idx], train_cov, self.sku_id),
            TimeSeries(self.dates[idx:], self.values[idx:], val_cov, self.sku_id),
        )


def compute_metrics(y_true: np.ndarray, y_pred: np.ndarray) -> Dict[str, float]:
    """Compute standard retail demand forecasting metrics."""
    y_true = np.asarray(y_true, dtype=float)
    y_pred = np.asarray(y_pred, dtype=float)
    eps = 1e-6

    abs_err = np.abs(y_true - y_pred)
    mae = float(np.mean(abs_err))
    rmse = float(np.sqrt(np.mean((y_true - y_pred) ** 2)))
    mape = float(np.mean(abs_err / np.maximum(np.abs(y_true), eps)) * 100.0)
    wape = float(np.sum(abs_err) / np.maximum(np.sum(np.abs(y_true)), eps) * 100.0)
    bias = float(np.sum(y_pred - y_true) / np.maximum(np.sum(np.abs(y_true)), eps) * 100.0)

    return {
        "WAPE": round(wape, 2),
        "MAPE": round(mape, 2),
        "RMSE": round(rmse, 2),
        "MAE": round(mae, 2),
        "Bias_Pct": round(bias, 2),
    }
