"""End-to-end test suite for data, forecasting, auto-reorder engine, and FastAPI."""

from __future__ import annotations

from fastapi.testclient import TestClient

from src.api.main import app
from src.data.walmart_loader import generate_walmart_synthetic_dataset
from src.models.forecasters import ForecastEngine
from src.reorder.engine import compute_reorder_decision


def test_synthetic_walmart_dataset_schema():
    df, inv = generate_walmart_synthetic_dataset(seed=42, n_weeks=143)
    assert len(inv) == 10
    assert len(df) == 10 * 143
    expected_cols = {
        "Store",
        "Dept",
        "SKU_ID",
        "Date",
        "Unit_Demand",
        "Weekly_Sales",
        "IsHoliday",
        "MarkDown1",
    }
    assert expected_cols.issubset(set(df.columns))
    assert (df["Unit_Demand"] > 0).all()


def test_forecast_engine_and_reorder_math():
    df, inv = generate_walmart_synthetic_dataset(seed=42, n_weeks=143)
    sku_inv = inv[0]
    sku_id = sku_inv["SKU_ID"]
    df_sku = df[df["SKU_ID"] == sku_id].copy()

    engine = ForecastEngine(backtest_weeks=12)
    fc = engine.evaluate_and_forecast(df_sku, sku_id=sku_id, horizon=12)

    assert fc["champion_model"] in {"Holt-Winters", "XGBoost", "PyTorch-LSTM"}
    assert len(fc["forecast"]["p50"]) == 12
    for p10, p50, p90 in zip(fc["forecast"]["p10"], fc["forecast"]["p50"], fc["forecast"]["p90"]):
        assert p10 <= p50 <= p90

    decision = compute_reorder_decision(sku_inv, fc)
    assert decision["reorder_point"] >= decision["safety_stock"]
    assert decision["eoq"] > 0
    if decision["trigger_po"]:
        assert decision["recommended_order_qty"] >= sku_inv["MOQ"]


def test_fastapi_endpoints():
    client = TestClient(app)

    r_health = client.get("/health")
    assert r_health.status_code == 200
    assert r_health.json()["status"] == "healthy"

    r_skus = client.get("/api/v1/skus")
    assert r_skus.status_code == 200
    skus = r_skus.json()["skus"]
    assert len(skus) == 10

    r_fc = client.post(
        "/api/v1/forecast",
        json={"sku_id": "WM-S01-D01", "horizon_weeks": 8, "model_preference": "XGBoost"},
    )
    assert r_fc.status_code == 200
    assert r_fc.json()["champion_model"] == "XGBoost"
    assert len(r_fc.json()["forecast"]["p50"]) == 8

    r_re = client.post("/api/v1/reorder/evaluate", json={"sku_ids": ["WM-S01-D01"], "horizon_weeks": 12})
    assert r_re.status_code == 200
    assert len(r_re.json()["decisions"]) == 1

    r_bi = client.get("/api/v1/analytics/bi-export?format=csv")
    assert r_bi.status_code == 200
    assert "sku_id" in r_bi.text
