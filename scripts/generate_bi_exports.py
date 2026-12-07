"""Run full pipeline and export Power BI / Tableau CSV feeds & summary JSON."""

from __future__ import annotations

import json
from pathlib import Path
import sys

import pandas as pd

PROJECT_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PROJECT_ROOT))

from src.data.walmart_loader import load_or_create_dataset
from src.models.forecasters import ForecastEngine
from src.reorder.engine import compute_portfolio_summary, compute_reorder_decision


def main() -> None:
    exports_dir = PROJECT_ROOT / "exports"
    exports_dir.mkdir(parents=True, exist_ok=True)

    df, inv_list = load_or_create_dataset()
    engine = ForecastEngine(backtest_weeks=12)

    forecasts = {}
    decisions = []
    forecast_rows = []
    model_rows = []

    for inv in inv_list:
        sku_id = inv["SKU_ID"]
        df_sku = df[df["SKU_ID"] == sku_id].copy()
        fc = engine.evaluate_and_forecast(df_sku, sku_id=sku_id, horizon=12)
        forecasts[sku_id] = fc
        decisions.append(compute_reorder_decision(inv, fc))

        for i, dt in enumerate(fc["forecast"]["dates"]):
            forecast_rows.append(
                {
                    "SKU_ID": sku_id,
                    "SKU_Name": inv["SKU_Name"],
                    "Category": inv["Category"],
                    "Champion_Model": fc["champion_model"],
                    "Date": dt,
                    "P10": fc["forecast"]["p10"][i],
                    "P50": fc["forecast"]["p50"][i],
                    "P90": fc["forecast"]["p90"][i],
                }
            )
        for m_name, metrics in fc["model_comparison"].items():
            model_rows.append(
                {
                    "SKU_ID": sku_id,
                    "Model": m_name,
                    "Is_Champion": m_name == fc["champion_model"],
                    **metrics,
                }
            )

    summary = compute_portfolio_summary(decisions, forecasts)

    pd.DataFrame(decisions).to_csv(exports_dir / "powerbi_supply_plan.csv", index=False)
    pd.DataFrame(forecast_rows).to_csv(exports_dir / "powerbi_forecast_feed.csv", index=False)
    pd.DataFrame(model_rows).to_csv(exports_dir / "model_backtest_results.csv", index=False)

    with open(exports_dir / "portfolio_summary.json", "w", encoding="utf-8") as f:
        json.dump(summary, f, indent=2)

    cache_path = PROJECT_ROOT / "data" / "processed" / "forecasts_cache.json"
    with open(cache_path, "w", encoding="utf-8") as f:
        json.dump(forecasts, f)

    print("Portfolio Summary:")
    print(json.dumps(summary, indent=2))
    print("\nModel Averages:")
    print(pd.DataFrame(model_rows).groupby("Model")[["WAPE", "MAPE", "RMSE", "MAE"]].mean().round(2))


if __name__ == "__main__":
    main()
