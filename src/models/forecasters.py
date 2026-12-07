"""Multi-model demand forecasting engine: Holt-Winters, XGBoost, and PyTorch LSTM.

Produces deterministic point forecasts (P50) and uncertainty bands (P10, P90)
for downstream safety stock and reorder optimization.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Dict, List, Optional
import warnings

import numpy as np
import pandas as pd
import torch
import torch.nn as nn
from statsmodels.tsa.holtwinters import ExponentialSmoothing
from xgboost import XGBRegressor

from src.models.timeseries import TimeSeries, compute_metrics

warnings.filterwarnings("ignore", category=UserWarning)
warnings.filterwarnings("ignore", category=FutureWarning)


@dataclass
class ForecastOutput:
    sku_id: str
    model_name: str
    dates: List[str]
    p10: List[float]
    p50: List[float]
    p90: List[float]
    backtest_metrics: Dict[str, float]


def _build_future_covariates(last_date: pd.Timestamp, horizon: int) -> pd.DataFrame:
    """Generate future calendar & holiday covariates for horizon weeks."""
    future_dates = pd.date_range(
        start=last_date + pd.Timedelta(days=7), periods=horizon, freq="W-FRI"
    )
    holidays = []
    for d in future_dates:
        is_h = int(
            (d.month == 2 and 6 <= d.day <= 12)
            or (d.month == 9 and 4 <= d.day <= 10)
            or (d.month == 11 and 20 <= d.day <= 28)
            or (d.month == 12 and 20 <= d.day <= 31)
        )
        holidays.append(is_h)
    return pd.DataFrame(
        {
            "Date": future_dates,
            "IsHoliday": holidays,
            "MarkDown1": [0.0] * horizon,
        }
    )


class HoltWintersForecaster:
    """Seasonal Exponential Smoothing baseline (52-week retail seasonality)."""

    name = "Holt-Winters"

    def __init__(self, seasonal_periods: int = 52):
        self.seasonal_periods = seasonal_periods
        self._fit = None
        self._resid_std = 0.0

    def fit(self, ts: TimeSeries) -> "HoltWintersForecaster":
        use_seasonal = len(ts) >= 2 * self.seasonal_periods
        model = ExponentialSmoothing(
            ts.values,
            trend="add",
            seasonal="mul" if use_seasonal else None,
            seasonal_periods=self.seasonal_periods if use_seasonal else None,
            initialization_method="estimated",
        )
        self._fit = model.fit(optimized=True)
        resid = ts.values - self._fit.fittedvalues
        self._resid_std = float(np.std(resid)) if len(resid) > 1 else float(np.std(ts.values) * 0.1)
        return self

    def predict(self, horizon: int) -> Dict[str, np.ndarray]:
        p50 = np.maximum(1.0, self._fit.forecast(horizon))
        # Uncertainty grows with sqrt(h)
        h_scale = np.sqrt(np.arange(1, horizon + 1))
        sigma = self._resid_std * (0.8 + 0.15 * h_scale)
        p10 = np.maximum(1.0, p50 - 1.2816 * sigma)
        p90 = np.maximum(p50, p50 + 1.2816 * sigma)
        return {"p10": p10, "p50": p50, "p90": p90}


class XGBoostForecaster:
    """Gradient-boosted autoregressive forecaster with lag, rolling, and holiday features."""

    name = "XGBoost"

    def __init__(self, random_state: int = 42):
        self.random_state = random_state
        self.model = XGBRegressor(
            n_estimators=160,
            max_depth=4,
            learning_rate=0.06,
            subsample=0.85,
            colsample_bytree=0.85,
            random_state=random_state,
            n_jobs=1,
            verbosity=0,
        )
        self._history_vals: np.ndarray = np.array([])
        self._history_dates: pd.DatetimeIndex = pd.DatetimeIndex([])
        self._resid_std: float = 0.0

    @staticmethod
    def _make_features(
        values: np.ndarray,
        dates: pd.DatetimeIndex,
        is_holiday: np.ndarray,
        markdown: np.ndarray,
    ) -> pd.DataFrame:
        s = pd.Series(values)
        woy = dates.isocalendar().week.astype(int).to_numpy()
        df = pd.DataFrame(
            {
                "lag_1": s.shift(1).bfill(),
                "lag_2": s.shift(2).bfill(),
                "lag_4": s.shift(4).bfill(),
                "lag_52": s.shift(52).bfill(),
                "roll_mean_4": s.shift(1).rolling(4, min_periods=1).mean().bfill(),
                "roll_mean_12": s.shift(1).rolling(12, min_periods=1).mean().bfill(),
                "roll_std_4": s.shift(1).rolling(4, min_periods=1).std().fillna(0.0),
                "sin_52": np.sin(2 * np.pi * woy / 52.0),
                "cos_52": np.cos(2 * np.pi * woy / 52.0),
                "is_holiday": is_holiday,
                "has_markdown": (markdown > 0).astype(float),
            }
        )
        return df

    def fit(self, ts: TimeSeries) -> "XGBoostForecaster":
        is_hol = (
            ts.covariates["IsHoliday"].to_numpy(dtype=float)
            if ts.covariates is not None and "IsHoliday" in ts.covariates
            else np.zeros(len(ts))
        )
        md = (
            ts.covariates["MarkDown1"].to_numpy(dtype=float)
            if ts.covariates is not None and "MarkDown1" in ts.covariates
            else np.zeros(len(ts))
        )
        X = self._make_features(ts.values, ts.dates, is_hol, md)
        # Drop first 4 rows for cleaner lags if series is long enough
        start = 4 if len(ts) > 20 else 0
        self.model.fit(X.iloc[start:], ts.values[start:])
        preds = self.model.predict(X.iloc[start:])
        self._resid_std = float(np.std(ts.values[start:] - preds))
        self._history_vals = ts.values.copy()
        self._history_dates = ts.dates.copy()
        return self

    def predict(
        self, horizon: int, future_cov: Optional[pd.DataFrame] = None
    ) -> Dict[str, np.ndarray]:
        if future_cov is None:
            future_cov = _build_future_covariates(self._history_dates[-1], horizon)

        buf_vals = list(self._history_vals)
        p50_list = []

        for step in range(horizon):
            d = pd.Timestamp(future_cov["Date"].iloc[step])
            woy = int(d.isocalendar().week)
            n = len(buf_vals)
            lag_1 = buf_vals[-1]
            lag_2 = buf_vals[-2] if n >= 2 else lag_1
            lag_4 = buf_vals[-4] if n >= 4 else lag_1
            lag_52 = buf_vals[-52] if n >= 52 else float(np.mean(buf_vals[-4:]))
            roll_4 = float(np.mean(buf_vals[-4:]))
            roll_12 = float(np.mean(buf_vals[-12:]))
            roll_std_4 = float(np.std(buf_vals[-4:])) if n >= 4 else 0.0

            row = pd.DataFrame(
                [
                    {
                        "lag_1": lag_1,
                        "lag_2": lag_2,
                        "lag_4": lag_4,
                        "lag_52": lag_52,
                        "roll_mean_4": roll_4,
                        "roll_mean_12": roll_12,
                        "roll_std_4": roll_std_4,
                        "sin_52": np.sin(2 * np.pi * woy / 52.0),
                        "cos_52": np.cos(2 * np.pi * woy / 52.0),
                        "is_holiday": float(future_cov["IsHoliday"].iloc[step]),
                        "has_markdown": float(future_cov["MarkDown1"].iloc[step] > 0),
                    }
                ]
            )
            yhat = max(1.0, float(self.model.predict(row)[0]))
            p50_list.append(yhat)
            buf_vals.append(yhat)

        p50 = np.array(p50_list, dtype=float)
        h_scale = np.sqrt(np.arange(1, horizon + 1))
        sigma = max(self._resid_std, float(np.mean(p50) * 0.05)) * (0.85 + 0.12 * h_scale)
        p10 = np.maximum(1.0, p50 - 1.2816 * sigma)
        p90 = np.maximum(p50, p50 + 1.2816 * sigma)
        return {"p10": p10, "p50": p50, "p90": p90}


class _LSTMNet(nn.Module):
    def __init__(self, input_dim: int = 4, hidden_dim: int = 32, dropout: float = 0.15):
        super().__init__()
        self.lstm = nn.LSTM(
            input_size=input_dim,
            hidden_size=hidden_dim,
            num_layers=2,
            batch_first=True,
            dropout=dropout,
        )
        self.drop = nn.Dropout(dropout)
        self.head = nn.Linear(hidden_dim, 1)

    def forward(self, x: torch.Tensor) -> torch.Tensor:
        out, _ = self.lstm(x)
        out = self.drop(out[:, -1, :])
        return self.head(out).squeeze(-1)


class LSTMForecaster:
    """PyTorch LSTM forecaster with MC Dropout probabilistic intervals."""

    name = "PyTorch-LSTM"

    def __init__(self, lookback: int = 12, epochs: int = 65, seed: int = 42):
        self.lookback = lookback
        self.epochs = epochs
        self.seed = seed
        self.net: Optional[_LSTMNet] = None
        self._mean = 0.0
        self._std = 1.0
        self._last_window: Optional[np.ndarray] = None
        self._last_date: Optional[pd.Timestamp] = None
        self._resid_std = 0.0

    def _build_feature_matrix(self, ts: TimeSeries) -> np.ndarray:
        vals_norm = (ts.values - self._mean) / self._std
        woy = ts.dates.isocalendar().week.astype(float).to_numpy()
        sin_52 = np.sin(2 * np.pi * woy / 52.0)
        cos_52 = np.cos(2 * np.pi * woy / 52.0)
        is_hol = (
            ts.covariates["IsHoliday"].to_numpy(dtype=float)
            if ts.covariates is not None and "IsHoliday" in ts.covariates
            else np.zeros(len(ts))
        )
        return np.column_stack([vals_norm, sin_52, cos_52, is_hol]).astype(np.float32)

    def fit(self, ts: TimeSeries) -> "LSTMForecaster":
        torch.manual_seed(self.seed)
        np.random.seed(self.seed)

        self._mean = float(np.mean(ts.values))
        self._std = max(float(np.std(ts.values)), 1.0)
        feats = self._build_feature_matrix(ts)

        X_list, y_list = [], []
        for i in range(self.lookback, len(ts)):
            X_list.append(feats[i - self.lookback : i])
            y_list.append(feats[i, 0])

        X_tensor = torch.tensor(np.array(X_list), dtype=torch.float32)
        y_tensor = torch.tensor(np.array(y_list), dtype=torch.float32)

        self.net = _LSTMNet(input_dim=feats.shape[1], hidden_dim=32, dropout=0.15)
        optimizer = torch.optim.Adam(self.net.parameters(), lr=0.012)
        loss_fn = nn.MSELoss()

        self.net.train()
        for _ in range(self.epochs):
            optimizer.zero_grad()
            pred = self.net(X_tensor)
            loss = loss_fn(pred, y_tensor)
            loss.backward()
            optimizer.step()

        self.net.eval()
        with torch.no_grad():
            fitted_norm = self.net(X_tensor).numpy()
        fitted = fitted_norm * self._std + self._mean
        actual = ts.values[self.lookback :]
        self._resid_std = float(np.std(actual - fitted))

        self._last_window = feats[-self.lookback :].copy()
        self._last_date = ts.dates[-1]
        return self

    def predict(
        self, horizon: int, future_cov: Optional[pd.DataFrame] = None, mc_samples: int = 25
    ) -> Dict[str, np.ndarray]:
        if future_cov is None:
            future_cov = _build_future_covariates(self._last_date, horizon)

        # MC Dropout sampling for uncertainty estimation
        self.net.train()  # keeps dropout active
        all_paths = np.zeros((mc_samples, horizon), dtype=float)

        with torch.no_grad():
            for s in range(mc_samples):
                win = self._last_window.copy()
                for step in range(horizon):
                    x_in = torch.tensor(win[np.newaxis, :, :], dtype=torch.float32)
                    pred_norm = float(self.net(x_in).item())
                    pred_val = max(1.0, pred_norm * self._std + self._mean)
                    all_paths[s, step] = pred_val

                    d = pd.Timestamp(future_cov["Date"].iloc[step])
                    woy = float(d.isocalendar().week)
                    next_row = np.array(
                        [
                            pred_norm,
                            np.sin(2 * np.pi * woy / 52.0),
                            np.cos(2 * np.pi * woy / 52.0),
                            float(future_cov["IsHoliday"].iloc[step]),
                        ],
                        dtype=np.float32,
                    )
                    win = np.vstack([win[1:], next_row])

        p50 = np.median(all_paths, axis=0)
        mc_std = np.std(all_paths, axis=0)
        combined_sigma = np.sqrt(mc_std**2 + (self._resid_std * 0.85) ** 2)
        p10 = np.maximum(1.0, p50 - 1.2816 * combined_sigma)
        p90 = np.maximum(p50, p50 + 1.2816 * combined_sigma)
        return {"p10": p10, "p50": p50, "p90": p90}


class ForecastEngine:
    """Backtests candidate models per SKU, selects champion by WAPE, and forecasts."""

    def __init__(self, backtest_weeks: int = 12):
        self.backtest_weeks = backtest_weeks

    def evaluate_and_forecast(
        self,
        df_sku: pd.DataFrame,
        sku_id: str,
        horizon: int = 12,
        model_preference: Optional[str] = None,
    ) -> Dict:
        ts = TimeSeries.from_dataframe(
            df_sku,
            time_col="Date",
            value_col="Unit_Demand",
            covariate_cols=["IsHoliday", "MarkDown1"],
            sku_id=sku_id,
        )
        split_idx = len(ts) - self.backtest_weeks
        train_ts, val_ts = ts.split_after_idx(split_idx)

        val_cov = pd.DataFrame(
            {
                "Date": val_ts.dates,
                "IsHoliday": val_ts.covariates["IsHoliday"].to_numpy(),
                "MarkDown1": val_ts.covariates["MarkDown1"].to_numpy(),
            }
        )

        candidates = [
            HoltWintersForecaster(),
            XGBoostForecaster(),
            LSTMForecaster(epochs=60),
        ]

        model_scores: Dict[str, Dict[str, float]] = {}
        for m in candidates:
            m.fit(train_ts)
            if isinstance(m, HoltWintersForecaster):
                preds = m.predict(self.backtest_weeks)
            else:
                preds = m.predict(self.backtest_weeks, future_cov=val_cov)
            model_scores[m.name] = compute_metrics(val_ts.values, preds["p50"])

        # Select champion by lowest WAPE (or honor explicit preference)
        if model_preference and model_preference in model_scores:
            champion_name = model_preference
        else:
            champion_name = min(model_scores, key=lambda k: model_scores[k]["WAPE"])

        # Refit champion on full history for forward forecast
        champion_map = {
            "Holt-Winters": HoltWintersForecaster(),
            "XGBoost": XGBoostForecaster(),
            "PyTorch-LSTM": LSTMForecaster(epochs=70),
        }
        champion = champion_map[champion_name].fit(ts)
        future_cov = _build_future_covariates(ts.dates[-1], horizon)

        if isinstance(champion, HoltWintersForecaster):
            fc = champion.predict(horizon)
        else:
            fc = champion.predict(horizon, future_cov=future_cov)

        return {
            "sku_id": sku_id,
            "champion_model": champion_name,
            "model_comparison": model_scores,
            "history": {
                "dates": [d.strftime("%Y-%m-%d") for d in ts.dates[-26:]],
                "actual": [round(float(v), 1) for v in ts.values[-26:]],
            },
            "forecast": {
                "dates": [d.strftime("%Y-%m-%d") for d in future_cov["Date"]],
                "p10": [round(float(v), 1) for v in fc["p10"]],
                "p50": [round(float(v), 1) for v in fc["p50"]],
                "p90": [round(float(v), 1) for v in fc["p90"]],
            },
        }
