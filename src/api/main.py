"""FastAPI application for AI-Driven Demand Forecasting & Automated Supply Planning."""

from __future__ import annotations

import io
import json
from pathlib import Path
from typing import Dict, List, Optional

import pandas as pd
from fastapi import FastAPI, HTTPException, Query
from fastapi.responses import HTMLResponse, JSONResponse, StreamingResponse

from src.api.schemas import ApprovePORequest, ForecastRequest, ReorderRequest
from src.data.walmart_loader import load_or_create_dataset
from src.models.forecasters import ForecastEngine
from src.reorder.engine import compute_portfolio_summary, compute_reorder_decision

DASHBOARD_PATH = Path(__file__).resolve().parents[1] / "dashboard" / "index.html"

app = FastAPI(
    title="SupplyChain AI — Demand Forecasting & Auto-Reorder API",
    description=(
        "Production PoC combining Holt-Winters, XGBoost, and PyTorch LSTM demand forecasting "
        "with dynamic Safety Stock, ROP, EOQ, and automated Purchase Order triggers."
    ),
    version="1.0.0",
)


class _AppState:
    def __init__(self) -> None:
        self.df: Optional[pd.DataFrame] = None
        self.inventory: Dict[str, Dict] = {}
        self.forecasts_cache: Dict[str, Dict] = {}
        self.engine = ForecastEngine(backtest_weeks=12)

    def ensure_loaded(self) -> None:
        if self.df is None:
            df, inv_list = load_or_create_dataset()
            self.df = df
            self.inventory = {item["SKU_ID"]: dict(item) for item in inv_list}
            cache_file = Path(__file__).resolve().parents[2] / "data" / "processed" / "forecasts_cache.json"
            if cache_file.exists() and not self.forecasts_cache:
                try:
                    self.forecasts_cache = json.loads(cache_file.read_text(encoding="utf-8-sig"))
                except Exception:
                    pass

    def get_forecast(
        self,
        sku_id: str,
        horizon_weeks: int = 12,
        model_preference: Optional[str] = None,
    ) -> Dict:
        self.ensure_loaded()
        if sku_id not in self.inventory:
            raise HTTPException(status_code=404, detail=f"SKU '{sku_id}' not found.")

        if horizon_weeks == 12 and model_preference is None and sku_id in self.forecasts_cache:
            return self.forecasts_cache[sku_id]

        df_sku = self.df[self.df["SKU_ID"] == sku_id].copy()
        res = self.engine.evaluate_and_forecast(
            df_sku=df_sku,
            sku_id=sku_id,
            horizon=horizon_weeks,
            model_preference=model_preference,
        )
        if horizon_weeks == 12 and model_preference is None:
            self.forecasts_cache[sku_id] = res
        return res

    def ensure_all_forecasts(self, horizon_weeks: int = 12) -> Dict[str, Dict]:
        self.ensure_loaded()
        for sku_id in self.inventory:
            if horizon_weeks != 12 or sku_id not in self.forecasts_cache:
                self.get_forecast(sku_id, horizon_weeks=horizon_weeks)
        return self.forecasts_cache


state = _AppState()


@app.get("/", response_class=HTMLResponse, include_in_schema=False)
def serve_dashboard() -> HTMLResponse:
    if not DASHBOARD_PATH.exists():
        return HTMLResponse("<h1>Dashboard not found</h1>", status_code=404)
    return HTMLResponse(DASHBOARD_PATH.read_text(encoding="utf-8"))


@app.get("/health")
def health_check() -> Dict[str, str]:
    state.ensure_loaded()
    return {
        "status": "healthy",
        "service": "supply-chain-ai",
        "skus_loaded": str(len(state.inventory)),
    }


@app.get("/api/v1/skus")
def list_skus() -> Dict[str, List[Dict]]:
    state.ensure_loaded()
    return {"skus": list(state.inventory.values())}


@app.post("/api/v1/forecast")
def generate_forecast(req: ForecastRequest) -> Dict:
    return state.get_forecast(
        sku_id=req.sku_id,
        horizon_weeks=req.horizon_weeks,
        model_preference=req.model_preference,
    )


@app.post("/api/v1/reorder/evaluate")
def evaluate_reorders(req: ReorderRequest) -> Dict:
    state.ensure_loaded()
    target_skus = req.sku_ids if req.sku_ids else list(state.inventory.keys())
    decisions = []
    forecasts_used = {}
    for sku_id in target_skus:
        fc = state.get_forecast(sku_id, horizon_weeks=req.horizon_weeks)
        forecasts_used[sku_id] = fc
        decisions.append(compute_reorder_decision(state.inventory[sku_id], fc))

    summary = compute_portfolio_summary(decisions, forecasts_used)
    return {"summary": summary, "decisions": decisions}


@app.post("/api/v1/reorder/approve")
def approve_purchase_order(req: ApprovePORequest) -> Dict:
    state.ensure_loaded()
    if req.sku_id not in state.inventory:
        raise HTTPException(status_code=404, detail=f"SKU '{req.sku_id}' not found.")

    inv = state.inventory[req.sku_id]
    inv["In_Transit_Units"] = int(inv["In_Transit_Units"]) + int(req.order_qty)
    fc = state.get_forecast(req.sku_id, horizon_weeks=12)
    updated_decision = compute_reorder_decision(inv, fc)
    return {
        "message": f"PO approved for {req.order_qty} units of {req.sku_id}.",
        "updated_decision": updated_decision,
    }


@app.get("/api/v1/metrics/models")
def get_model_metrics() -> Dict:
    forecasts = state.ensure_all_forecasts(horizon_weeks=12)
    rows = []
    for sku_id, fc in forecasts.items():
        for model_name, metrics in fc["model_comparison"].items():
            rows.append(
                {
                    "sku_id": sku_id,
                    "model": model_name,
                    "is_champion": model_name == fc["champion_model"],
                    **metrics,
                }
            )
    df_m = pd.DataFrame(rows)
    agg = (
        df_m.groupby("model")[["WAPE", "MAPE", "RMSE", "MAE"]]
        .mean()
        .round(2)
        .reset_index()
        .to_dict(orient="records")
    )
    return {"aggregate_by_model": agg, "per_sku": rows}


@app.get("/api/v1/analytics/bi-export")
def export_for_bi(
    format: str = Query(default="json", pattern="^(json|csv)$"),
):
    """Export supply plan & reorder recommendations for Power BI / Tableau."""
    forecasts = state.ensure_all_forecasts(horizon_weeks=12)
    decisions = [
        compute_reorder_decision(state.inventory[sku_id], forecasts[sku_id])
        for sku_id in state.inventory
    ]
    if format == "csv":
        df_out = pd.DataFrame(decisions)
        buf = io.StringIO()
        df_out.to_csv(buf, index=False)
        buf.seek(0)
        return StreamingResponse(
            iter([buf.getvalue()]),
            media_type="text/csv",
            headers={"Content-Disposition": "attachment; filename=supply_plan_bi_feed.csv"},
        )
    return JSONResponse({"records": decisions})
