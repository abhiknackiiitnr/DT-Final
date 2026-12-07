"""Walmart Retail Sales dataset loader and synthetic generator.

Supports loading raw Kaggle Walmart Retail Sales CSVs from `data/raw/`
(train.csv, features.csv, stores.csv) or generating a deterministic,
schema-compatible synthetic dataset for out-of-the-box PoC execution.
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Dict, List, Tuple

import numpy as np
import pandas as pd

PROJECT_ROOT = Path(__file__).resolve().parents[2]
RAW_DIR = PROJECT_ROOT / "data" / "raw"
PROCESSED_DIR = PROJECT_ROOT / "data" / "processed"

SKU_CATALOG = [
    {"Store": 1, "Dept": 1, "SKU_ID": "WM-S01-D01", "SKU_Name": "Organic Pantry Staples Pack", "Category": "Grocery", "Unit_Price": 24.50, "Base_Demand": 920, "Lead_Time_Weeks": 2, "MOQ": 200, "Service_Level": 0.98, "Supplier": "Heartland Foods Co."},
    {"Store": 1, "Dept": 2, "SKU_ID": "WM-S01-D02", "SKU_Name": "4K Smart Home Hub", "Category": "Electronics", "Unit_Price": 149.00, "Base_Demand": 280, "Lead_Time_Weeks": 3, "MOQ": 50, "Service_Level": 0.95, "Supplier": "Apex Tech Logistics"},
    {"Store": 1, "Dept": 3, "SKU_ID": "WM-S01-D03", "SKU_Name": "All-Season Fleece Jacket", "Category": "Apparel", "Unit_Price": 48.00, "Base_Demand": 410, "Lead_Time_Weeks": 3, "MOQ": 100, "Service_Level": 0.95, "Supplier": "Pacific Textile Group"},
    {"Store": 2, "Dept": 1, "SKU_ID": "WM-S02-D01", "SKU_Name": "Premium Coffee & Beverage Case", "Category": "Grocery", "Unit_Price": 32.00, "Base_Demand": 1150, "Lead_Time_Weeks": 1, "MOQ": 250, "Service_Level": 0.98, "Supplier": "Heartland Foods Co."},
    {"Store": 2, "Dept": 2, "SKU_ID": "WM-S02-D02", "SKU_Name": "Wireless Noise-Canceling Earbuds", "Category": "Electronics", "Unit_Price": 89.00, "Base_Demand": 360, "Lead_Time_Weeks": 3, "MOQ": 75, "Service_Level": 0.95, "Supplier": "Apex Tech Logistics"},
    {"Store": 2, "Dept": 3, "SKU_ID": "WM-S02-D03", "SKU_Name": "Holiday Thermal Bedding Set", "Category": "Home & Seasonal", "Unit_Price": 64.00, "Base_Demand": 310, "Lead_Time_Weeks": 2, "MOQ": 80, "Service_Level": 0.96, "Supplier": "Midwest Home Goods"},
    {"Store": 3, "Dept": 1, "SKU_ID": "WM-S03-D01", "SKU_Name": "Family-Size Breakfast Cereal", "Category": "Grocery", "Unit_Price": 14.20, "Base_Demand": 1340, "Lead_Time_Weeks": 1, "MOQ": 300, "Service_Level": 0.98, "Supplier": "Heartland Foods Co."},
    {"Store": 3, "Dept": 2, "SKU_ID": "WM-S03-D02", "SKU_Name": "Countertop Air Fryer Pro", "Category": "Home & Kitchen", "Unit_Price": 119.00, "Base_Demand": 240, "Lead_Time_Weeks": 4, "MOQ": 60, "Service_Level": 0.95, "Supplier": "Midwest Home Goods"},
    {"Store": 4, "Dept": 1, "SKU_ID": "WM-S04-D01", "SKU_Name": "Household Cleaning Bundle", "Category": "Consumables", "Unit_Price": 28.00, "Base_Demand": 870, "Lead_Time_Weeks": 2, "MOQ": 150, "Service_Level": 0.97, "Supplier": "CleanSweep Supply"},
    {"Store": 4, "Dept": 3, "SKU_ID": "WM-S04-D03", "SKU_Name": "Winter Parka & Outerwear", "Category": "Apparel", "Unit_Price": 95.00, "Base_Demand": 260, "Lead_Time_Weeks": 4, "MOQ": 60, "Service_Level": 0.95, "Supplier": "Pacific Textile Group"},
]


def _is_walmart_holiday(dates: pd.DatetimeIndex) -> np.ndarray:
    """Flag Super Bowl (Feb), Labor Day (Sep), Thanksgiving (Nov), Christmas (Dec)."""
    flags = np.zeros(len(dates), dtype=int)
    for i, d in enumerate(dates):
        if (d.month == 2 and 6 <= d.day <= 12) or (
            d.month == 9 and 4 <= d.day <= 10
        ) or (d.month == 11 and 20 <= d.day <= 28) or (
            d.month == 12 and 20 <= d.day <= 31
        ):
            flags[i] = 1
    return flags


def generate_walmart_synthetic_dataset(
    seed: int = 42,
    n_weeks: int = 143,
) -> Tuple[pd.DataFrame, List[Dict]]:
    """Generate a 143-week Walmart-schema retail sales dataset and inventory state."""
    rng = np.random.default_rng(seed)
    dates = pd.date_range(start="2010-02-05", periods=n_weeks, freq="W-FRI")
    is_holiday = _is_walmart_holiday(dates)

    # Macro covariates shared across stores with slight store-level jitter
    t = np.arange(n_weeks)
    base_temp = 58 + 22 * np.sin(2 * np.pi * (t - 10) / 52.0)
    base_fuel = 2.75 + 0.008 * t + 0.15 * np.sin(2 * np.pi * t / 52.0)
    base_cpi = 211.0 + 0.08 * t
    base_unemp = 8.1 - 0.005 * t

    rows = []
    inventory_records = []

    for idx, sku in enumerate(SKU_CATALOG):
        store = sku["Store"]
        dept = sku["Dept"]
        base = sku["Base_Demand"]
        price = sku["Unit_Price"]

        # Store-specific macro noise
        temp = base_temp + rng.normal(0, 3.0, n_weeks) + (store - 2) * 2.5
        fuel = np.clip(base_fuel + rng.normal(0, 0.04, n_weeks), 2.2, 4.5)
        cpi = base_cpi + (store * 0.4) + rng.normal(0, 0.1, n_weeks)
        unemp = np.clip(base_unemp + (store - 2) * 0.25 + rng.normal(0, 0.05, n_weeks), 5.0, 11.0)

        # Promotional markdowns (occasional spikes)
        promo_prob = 0.18 if sku["Category"] in ("Electronics", "Apparel") else 0.12
        markdown_active = rng.random(n_weeks) < promo_prob
        markdown1 = np.where(markdown_active, rng.uniform(1500, 9500, n_weeks), 0.0)

        # Demand drivers: trend + 52-week seasonality + Q4 peak + holiday + promo lift + noise
        trend = 1.0 + 0.0012 * t
        season_amp = 0.28 if sku["Category"] in ("Apparel", "Home & Seasonal") else 0.14
        seasonality = 1.0 + season_amp * np.sin(2 * np.pi * (t - 36) / 52.0)

        # Black Friday / Christmas surge
        q4_surge = np.array([
            1.35 if (d.month == 11 and d.day >= 20) else (1.42 if d.month == 12 and d.day >= 10 else 1.0)
            for d in dates
        ])
        holiday_lift = np.where(is_holiday == 1, 1.18, 1.0)
        promo_lift = 1.0 + 0.16 * (markdown1 > 0)
        noise = rng.normal(1.0, 0.065, n_weeks)

        unit_demand = np.maximum(
            20,
            np.round(base * trend * seasonality * q4_surge * holiday_lift * promo_lift * noise),
        ).astype(int)
        weekly_sales = np.round(unit_demand * price, 2)

        for w in range(n_weeks):
            rows.append(
                {
                    "Store": store,
                    "Dept": dept,
                    "SKU_ID": sku["SKU_ID"],
                    "SKU_Name": sku["SKU_Name"],
                    "Category": sku["Category"],
                    "Date": dates[w].strftime("%Y-%m-%d"),
                    "Unit_Demand": int(unit_demand[w]),
                    "Weekly_Sales": float(weekly_sales[w]),
                    "Unit_Price": price,
                    "IsHoliday": int(is_holiday[w]),
                    "Temperature": round(float(temp[w]), 2),
                    "Fuel_Price": round(float(fuel[w]), 3),
                    "MarkDown1": round(float(markdown1[w]), 2),
                    "CPI": round(float(cpi[w]), 2),
                    "Unemployment": round(float(unemp[w]), 2),
                }
            )

        # Create realistic current inventory snapshot (some healthy, some at risk of stockout!)
        recent_avg = float(np.mean(unit_demand[-8:]))
        # Intentionally vary Days of Supply across SKUs so the reorder engine triggers realistic POs
        dos_multipliers = [0.65, 1.8, 0.9, 0.55, 2.4, 1.1, 0.75, 2.8, 1.4, 0.8]
        mult = dos_multipliers[idx % len(dos_multipliers)]
        on_hand = int(round(recent_avg * sku["Lead_Time_Weeks"] * mult))
        in_transit = int(round(recent_avg * 0.5)) if idx % 3 == 0 else 0

        inventory_records.append(
            {
                "SKU_ID": sku["SKU_ID"],
                "SKU_Name": sku["SKU_Name"],
                "Store": store,
                "Dept": dept,
                "Category": sku["Category"],
                "Supplier": sku["Supplier"],
                "On_Hand_Units": on_hand,
                "In_Transit_Units": in_transit,
                "Lead_Time_Weeks": sku["Lead_Time_Weeks"],
                "Unit_Price": price,
                "Unit_Cost": round(price * 0.62, 2),
                "Holding_Cost_Rate": 0.22,  # 22% annual holding cost
                "Order_Cost": 85.0,         # $85 fixed PO processing cost
                "MOQ": sku["MOQ"],
                "Service_Level_Target": sku["Service_Level"],
            }
        )

    df = pd.DataFrame(rows)
    return df, inventory_records


def load_or_create_dataset(force_regenerate: bool = False) -> Tuple[pd.DataFrame, List[Dict]]:
    """Load processed Walmart dataset or raw Kaggle files, else generate synthetic."""
    PROCESSED_DIR.mkdir(parents=True, exist_ok=True)
    sales_path = PROCESSED_DIR / "walmart_sales.csv"
    inv_path = PROCESSED_DIR / "inventory_state.json"

    if not force_regenerate and sales_path.exists() and inv_path.exists():
        df = pd.read_csv(sales_path, parse_dates=["Date"])
        with open(inv_path, "r", encoding="utf-8") as f:
            inv = json.load(f)
        return df, inv

    # Check if user placed real Kaggle train.csv in data/raw/
    raw_train = RAW_DIR / "train.csv"
    if not force_regenerate and raw_train.exists():
        raw_df = pd.read_csv(raw_train)
        raw_df["Date"] = pd.to_datetime(raw_df["Date"])
        # Filter to top 10 Store-Dept pairs for fast PoC execution
        top_pairs = (
            raw_df.groupby(["Store", "Dept"])["Weekly_Sales"]
            .sum()
            .nlargest(10)
            .index.tolist()
        )
        filtered = raw_df[
            raw_df.set_index(["Store", "Dept"]).index.isin(top_pairs)
        ].copy()
        filtered["SKU_ID"] = filtered.apply(
            lambda r: f"WM-S{int(r['Store']):02d}-D{int(r['Dept']):02d}", axis=1
        )
        filtered["SKU_Name"] = filtered["SKU_ID"]
        filtered["Category"] = "Retail"
        filtered["Unit_Price"] = 25.0
        filtered["Unit_Demand"] = np.maximum(
            1, (filtered["Weekly_Sales"] / filtered["Unit_Price"]).round().astype(int)
        )
        filtered["IsHoliday"] = filtered["IsHoliday"].astype(int)
        for col, default in [("Temperature", 65.0), ("Fuel_Price", 3.2), ("MarkDown1", 0.0), ("CPI", 215.0), ("Unemployment", 7.5)]:
            if col not in filtered.columns:
                filtered[col] = default
        df = filtered.sort_values(["SKU_ID", "Date"]).reset_index(drop=True)
        _, inv = generate_walmart_synthetic_dataset()
        # Align inventory SKUs with Kaggle top pairs
        inv = [
            {
                "SKU_ID": f"WM-S{s:02d}-D{d:02d}",
                "SKU_Name": f"Store {s} Dept {d}",
                "Store": int(s),
                "Dept": int(d),
                "Category": "Retail",
                "Supplier": "Walmart DC Partner",
                "On_Hand_Units": int(df[df["SKU_ID"] == f"WM-S{s:02d}-D{d:02d}"]["Unit_Demand"].tail(4).mean() * 1.1),
                "In_Transit_Units": 0,
                "Lead_Time_Weeks": 2,
                "Unit_Price": 25.0,
                "Unit_Cost": 15.5,
                "Holding_Cost_Rate": 0.22,
                "Order_Cost": 85.0,
                "MOQ": 100,
                "Service_Level_Target": 0.95,
            }
            for s, d in top_pairs
        ]
    else:
        df, inv = generate_walmart_synthetic_dataset()

    df.to_csv(sales_path, index=False)
    with open(inv_path, "w", encoding="utf-8") as f:
        json.dump(inv, f, indent=2)

    df["Date"] = pd.to_datetime(df["Date"])
    return df, inv
