# Power BI & Tableau Integration Guide

This PoC provides both **live API feeds** and **pre-exported CSV datasets** so enterprise BI teams can connect Power BI or Tableau in under 2 minutes.

## Option A: Live FastAPI Web Connector
1. Start the API server: `uvicorn src.api.main:app --host 0.0.0.0 --port 8000`
2. In **Power BI Desktop**: `Get Data` -> `Web` -> `http://localhost:8000/api/v1/analytics/bi-export?format=csv`
3. In **Tableau Desktop**: Connect via Web Data Connector or download the CSV feed from the endpoint.

## Option B: Pre-Generated Export Files
Run `python scripts/generate_bi_exports.py` to generate:
- `exports/powerbi_supply_plan.csv` — SKU-level Inventory Position, Safety Stock, ROP, EOQ, Stockout Risk %, and Auto-PO Recommendations.
- `exports/powerbi_forecast_feed.csv` — 12-week P10 / P50 / P90 probabilistic demand forecasts per SKU.
- `exports/model_backtest_results.csv` — Backtest WAPE, MAPE, RMSE, MAE, and Bias across Holt-Winters, XGBoost, and PyTorch LSTM.

## Recommended Power BI DAX Measures
```dax
Forecast Accuracy % = 1 - AVERAGE(model_backtest_results[WAPE]) / 100
Total Auto-PO Value = CALCULATE(SUM(powerbi_supply_plan[estimated_po_value_usd]), powerbi_supply_plan[trigger_po] = TRUE())
Critical SKUs = CALCULATE(COUNTROWS(powerbi_supply_plan), powerbi_supply_plan[status] = "CRITICAL_REORDER")
```
