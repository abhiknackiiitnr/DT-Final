# AI-Driven Demand Forecasting & Automated Supply Planning
## Project Report: Architecture, Technical Design & Business Impact Analysis

**Area:** Supply Chain Optimization + Machine Learning  
**Reference Dataset:** Walmart Retail Sales (143-Week Store-Department Demand & Macro Covariates)  
**Deliverables:** Multi-Model ML Forecaster, Dynamic Auto-Reorder Engine, FastAPI Microservice, Control Tower Dashboard, Power BI/Tableau Feeds, CI/CD Pipeline  

---

## 1. Executive Summary & Problem Statement

Retail supply chains face a persistent twin-sided cost problem: **stockouts** (causing lost revenue, eroded customer loyalty, and expedited shipping penalties) and **overstocking** (tying up working capital, inflating warehouse holding costs, and driving end-of-season markdowns).

Traditional ERP replenishment relies on **static rules**—fixed safety stock (e.g., 2 weeks of trailing average sales) and manual spreadsheet overrides. These static heuristics fail during holiday surges, promotional markdowns, and seasonal transitions, leading to reactive firefighting rather than proactive planning.

This Proof-of-Concept (PoC) replaces static replenishment with a **closed-loop AI Supply Planning System** that:
1. Forecasts weekly SKU demand over a 12-week horizon using an automated **multi-model tournament** (**Holt-Winters**, **XGBoost**, and **PyTorch LSTM**).
2. Quantifies forecast uncertainty via calibrated **P10 / P50 / P90** prediction intervals.
3. Feeds probabilistic demand directly into a **Dynamic Auto-Reorder Engine** to compute **Safety Stock ($SS$)**, **Reorder Point ($ROP$)**, and **Economic Order Quantity ($EOQ$)**, triggering Purchase Orders (POs) automatically when inventory position breaches $ROP$.

---

## 2. Solution Architecture

The system follows a modular, microservice-oriented architecture designed for horizontal scalability and seamless ERP/BI integration:

```mermaid
flowchart LR
    A["Walmart Retail Sales & Inventory State"] --> B["Darts-Inspired TimeSeries & Feature Store"]
    B --> C1["Holt-Winters (Seasonal Baseline)"]
    B --> C2["XGBoost (Lags + Holidays + Markdowns)"]
    B --> C3["PyTorch LSTM (MC Dropout Intervals)"]
    C1 & C2 & C3 --> D["12-Week Backtest Tournament (Champion Selector)"]
    D -->|"P10 / P50 / P90 Forecast"| E["Auto-Reorder Engine (Dynamic SS, ROP, EOQ)"]
    E -->|"PO Triggers & Risk Scores"| F["FastAPI Microservice (/api/v1/*)"]
    F --> G["Web Control Tower Dashboard"]
    F --> H["Power BI / Tableau CSV & JSON Feeds"]
```

### Key Architectural Design Choices
- **Champion-Per-SKU Model Selection:** No single model dominates every demand archetype. By running a 12-week rolling holdout backtest per SKU and selecting the lowest-WAPE champion, the system captures linear seasonality with Holt-Winters, promotional/holiday non-linearities with XGBoost, and complex sequential dynamics with PyTorch LSTM.
- **Probabilistic Coupling (ML $\rightarrow$ OR):** Instead of passing only a point forecast (P50) to inventory optimization, the engine extracts the lead-time demand standard deviation directly from the P90–P50 spread, ensuring safety stock expands automatically ahead of volatile holiday periods.
- **Stateless REST API + BI Decoupling:** FastAPI exposes OpenAPI-documented endpoints for ERP integration alongside a live CSV/JSON feed (`/api/v1/analytics/bi-export`) for Power BI and Tableau.

---

## 3. Forecasting Methodology & Backtest Results

### 3.1 Candidate Models
1. **Holt-Winters (`statsmodels`):** Additive trend with 52-week multiplicative seasonality; serves as an interpretable statistical benchmark.
2. **XGBoost (`xgboost`):** Autoregressive gradient-boosted trees engineered with lags (`1, 2, 4, 52`), rolling mean/std (`4, 12` weeks), Fourier annual harmonics (`sin_52`, `cos_52`), and exogenous flags (`IsHoliday`, `MarkDown1`).
3. **PyTorch LSTM (`torch`):** 2-layer LSTM (`hidden_dim=32`, `dropout=0.15`) trained on 12-week normalized sliding windows with Monte Carlo Dropout (25 forward passes at inference) to generate empirical P10/P50/P90 distributions.

### 3.2 Empirical Backtest Performance (12-Week Holdout, 10 SKUs)

| Model | Avg WAPE (%) | Avg MAPE (%) | Avg RMSE (Units) | Avg MAE (Units) | SKUs Won |
| :--- | :---: | :---: | :---: | :---: | :---: |
| **Holt-Winters** | 7.60% | 7.47% | 70.16 | 55.20 | 7 / 10 |
| **XGBoost** | 8.32% | 8.17% | 73.59 | 61.83 | 2 / 10 |
| **PyTorch-LSTM** | 9.61% | 9.14% | 93.95 | 71.54 | 1 / 10 |
| **Champion Tournament (Portfolio)** | **7.06%** | — | — | — | **10 / 10** |

**Key Finding:** Automated champion selection achieves **92.94% portfolio forecast accuracy (7.06% WAPE)**, outperforming every individual model family. Notably, XGBoost outperforms Holt-Winters on Electronics & Outerwear (`WM-S01-D02`: 7.19% vs. 9.51%; `WM-S04-D03`: 8.79% vs. 9.45%), while PyTorch-LSTM wins on seasonal Home & Bedding (`WM-S02-D03`: 9.01% vs. 11.42%).

---

## 4. Automated Supply Planning & Reorder Engine

### 4.1 Mathematical Formulation
For each SKU with supplier lead time $L$ (weeks) and target service level $\alpha \in [0.95, 0.98]$:

- **Lead-Time Demand:** $\hat{D}_L = \sum_{t=1}^{L} \text{P50}_t$
- **Lead-Time Uncertainty:** $\sigma_t = \frac{\text{P90}_t - \text{P50}_t}{1.28155}, \quad \sigma_L = \sqrt{\sum_{t=1}^{L} \sigma_t^2}$
- **Dynamic Safety Stock:** $SS = \lceil z_{\alpha} \cdot \sigma_L \rceil$, where $z_{\alpha} = \Phi^{-1}(\alpha)$
- **Reorder Point:** $ROP = \lceil \hat{D}_L + SS \rceil$
- **Economic Order Quantity:** $EOQ = \left\lceil \sqrt{\frac{2 \cdot (52 \cdot \bar{D}_{\text{weekly}}) \cdot K}{c_{\text{unit}} \cdot h}} \right\rceil$
- **Trigger Logic:** When Inventory Position $IP = \text{OnHand} + \text{InTransit} \le ROP$, an automated PO is generated for $\max(\text{MOQ}, EOQ + \max(0, ROP - IP))$ rounded to pallet multiples of 10.

### 4.2 PoC Replenishment Snapshot

| SKU ID | Product | Champion | Inv Pos | ROP | Safety Stock | Stockout Risk | Status | Order Qty | PO Value (USD) |
| :--- | :--- | :--- | :---: | :---: | :---: | :---: | :--- | :---: | :---: |
| `WM-S01-D01` | Organic Pantry Staples | Holt-Winters | 2,058 | 2,594 | 211 | 99.9% | `CRITICAL_REORDER` | 2,520 | \$38,278.80 |
| `WM-S01-D03` | All-Season Fleece Jacket | Holt-Winters | 1,279 | 1,890 | 99 | 100.0% | `CRITICAL_REORDER` | 1,630 | \$48,508.80 |
| `WM-S02-D03` | Holiday Thermal Bedding | PyTorch-LSTM | 788 | 940 | 86 | 90.8% | `CRITICAL_REORDER` | 880 | \$34,918.40 |
| `WM-S04-D03` | Winter Parka & Outerwear | XGBoost | 1,086 | 1,556 | 75 | 100.0% | `CRITICAL_REORDER` | 1,020 | \$60,078.00 |
| `WM-S02-D01` | Premium Coffee Case | Holt-Winters | 1,455 | 1,575 | 167 | 27.9% | `AUTO_REORDER` | 2,060 | \$40,870.40 |
| *5 Healthy SKUs* | *Various* | *HW / XGB* | *—* | *—* | *—* | *0.0%* | `HEALTHY` | *0* | *\$0.00* |

---

## 5. Business Impact & ROI Analysis

Across the 10-SKU pilot portfolio:
- **Proactive Stockout Prevention:** The engine flagged **4 critical** and **1 auto-reorder** SKUs before stockout occurred, automating **8,110 units** (**\$222,654.40** in replenishment value) while avoiding emergency air-freight expediting fees.
- **Working Capital Optimization:** By replacing static 2-week safety buffers with uncertainty-calibrated dynamic safety stock, the portfolio projects **\$68,243.00 in freed working capital** (~14% inventory reduction on over-buffered items) while maintaining 95%–98% target service levels.
- **Planner Productivity:** Eliminates manual weekly spreadsheet reconciliation; supply planners shift from data entry to exception-based approval via the Control Tower or Power BI.

---

## 6. Production Readiness & Next Steps

- **CI/CD & Containerization:** Verified via `pytest` unit/API integration tests, GitHub Actions workflow (`.github/workflows/ci.yml`), and `Dockerfile`.
- **Phase 2 Roadmap:** Scale to full 45-store × 81-department Walmart hierarchy using Darts global `TFTModel` / `LightGBMModel`, integrate live ERP webhook callbacks (SAP/NetSuite), and add supplier lead-time variability modeling.
