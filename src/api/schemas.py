"""Pydantic schemas for the Supply Chain AI FastAPI service."""

from __future__ import annotations

from typing import Dict, List, Optional
from pydantic import BaseModel, Field


class ForecastRequest(BaseModel):
    sku_id: str = Field(..., example="WM-S01-D01")
    horizon_weeks: int = Field(default=12, ge=1, le=52)
    model_preference: Optional[str] = Field(
        default=None,
        description="Optional override: 'Holt-Winters', 'XGBoost', or 'PyTorch-LSTM'",
    )


class ReorderRequest(BaseModel):
    sku_ids: Optional[List[str]] = Field(
        default=None, description="List of SKU IDs to evaluate; None evaluates all SKUs."
    )
    horizon_weeks: int = Field(default=12, ge=4, le=52)


class ApprovePORequest(BaseModel):
    sku_id: str
    order_qty: int = Field(..., gt=0)
