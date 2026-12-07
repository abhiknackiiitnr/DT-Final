# 15-Minute Corporate Presentation Script
## AI-Driven Demand Forecasting & Automated Supply Planning

**Target Duration:** 15 Minutes (~1,950 spoken words at an executive pace of ~130 words/min, including a 90-second live Docker Control Tower walkthrough on Slide 8)  
**Companion Deck:** [Corporate_Presentation.pptx](file:///d:/DT/docs/Corporate_Presentation.pptx) (10 Slides — full speaker notes are also embedded directly in PowerPoint Presenter View)  
**Assessment Focus:** Business Value & System Design Choices (40% Weight)

---

## Pacing Overview

| Slide | Title | Time Window | Duration | Primary Focus |
| :---: | :--- | :---: | :---: | :--- |
| **1** | Title & Opening Hook | `0:00 – 1:00` | 1 min | Executive hook & mission |
| **2** | The Supply Chain Challenge | `1:00 – 2:30` | 1.5 min | Business pain & cost of static rules |
| **3** | Executive Impact Snapshot | `2:30 – 4:00` | 1.5 min | Bottom-line KPIs & headline ROI |
| **4** | System Architecture & Design Choices | `4:00 – 5:45` | 1.75 min | Why this stack & architectural trade-offs |
| **5** | Multi-Model Forecasting Tournament | `5:45 – 7:30` | 1.75 min | Why Champion-per-SKU beats any single model |
| **6** | Probabilistic Demand Forecasting | `7:30 – 9:00` | 1.5 min | P10/P50/P90 uncertainty & tail-risk math |
| **7** | Automated Supply Planning & Reorder Engine | `9:00 – 10:45` | 1.75 min | Dynamic Safety Stock, ROP, EOQ & PO triggers |
| **8** | Live Control Tower, FastAPI & BI Demo | `10:45 – 12:30` | 1.75 min | Live Docker demo (`localhost:8080`) & Power BI |
| **9** | Business Impact & Financial ROI | `12:30 – 14:00` | 1.5 min | Working capital freed & 1,000-SKU scale-up |
| **10** | Implementation Roadmap & Closing | `14:00 – 15:00` | 1 min | Phased rollout & executive call-to-action |

---

## Slide-by-Slide Verbatim Script

---

### Slide 1 — Title Slide: AI-Driven Demand Forecasting & Automated Supply Planning
**Time:** `0:00 – 1:00` (60 seconds)  
**Visual Cue:** Navy title slide on screen. Pause 2 seconds before speaking.

> "Good morning/afternoon everyone. Thank you for your time today.
>
> Every week in retail, supply chain leaders lose millions of dollars on two completely opposite mistakes—occurring at the exact same time, often in the exact same warehouse. On one aisle, a high-velocity item stocks out right before a holiday surge, costing revenue and customer trust. Two aisles over, slow-moving inventory sits stacked to the ceiling, locking up working capital until it has to be cleared out at a steep markdown.
>
> Today, I’m excited to walk you through our **AI-Driven Demand Forecasting and Automated Supply Planning** system—a fully runnable, containerized Proof-of-Concept built on Walmart Retail Sales data. Over the next fifteen minutes, we’ll focus on two things: **the system design choices** that make this architecture reliable in production, and **the measurable business value** of moving from reactive spreadsheets to autonomous inventory replenishment."

*[Transition: Advance to Slide 2]*

---

### Slide 2 — 1. The Supply Chain Challenge
**Time:** `1:00 – 2:30` (90 seconds)  
**Visual Cue:** Gesture toward the first two bullets when contrasting stockouts vs. overstocking.

> "Let’s start with why traditional replenishment breaks down.
>
> Most legacy ERP systems still rely on static heuristics—rules like *'keep two weeks of trailing average sales as safety stock.'* That rule looks reasonable on paper during a quiet week in April. But retail demand isn’t flat. When you hit 52-week annual seasonality, promotional markdown events, or Q4 Thanksgiving and Christmas spikes, trailing averages are always looking in the rearview mirror. Before a peak, a trailing average under-orders and causes stockouts. Right after a peak, that same trailing average over-orders and leaves you bloated with excess stock.
>
> To compensate, supply planners spend over 70 percent of their week manually exporting CSVs, overriding numbers in spreadsheets, and chasing purchase orders—leaving almost no time for strategic supplier management.
>
> Our objective was clear: replace static rules with a **closed-loop decision engine** that forecasts demand probabilistically and translates forecast uncertainty directly into automated, financially optimal Purchase Orders."

*[Transition: "Before we dive into how we built it, let’s look at the bottom-line results from our pilot." — Advance to Slide 3]*

---

### Slide 3 — 2. Executive Impact Snapshot
**Time:** `2:30 – 4:00` (90 seconds)  
**Visual Cue:** Walk left-to-right across the four KPI cards at the top of the slide.

> "Here are the actual, observed numbers from our ten-SKU Walmart Store-Department pilot across a 143-week history.
>
> First, on the far left: **92.94 percent portfolio forecast accuracy**—that’s a Weighted Absolute Percentage Error, or WAPE, of just **7.06 percent** on a strict 12-week holdout backtest. Importantly, our automated tournament beat every single standalone model we tested.
>
> Second: out of ten monitored SKUs across Grocery, Electronics, Apparel, and Home, the engine automatically flagged **five SKUs requiring immediate replenishment**—four critical stockout risks where inventory would have depleted before supplier delivery, and one automated safety-stock reorder.
>
> Third: the engine generated **8,110 units** of recommended orders totaling **\$222,654** in Purchase Order value, pre-validated against supplier Minimum Order Quantities and Economic Order Quantities.
>
> And fourth—the CFO metric: by right-sizing safety stock dynamically instead of holding static two-week buffers on stable SKUs, the system projects **\$68,243 in freed working capital** across just these ten SKUs—roughly a **14 percent reduction in unproductive inventory** without sacrificing service levels."

*[Transition: "Let’s look under the hood at the architectural choices that produced these numbers." — Advance to Slide 4]*

---

### Slide 4 — 3. System Architecture & Design Choices
**Time:** `4:00 – 5:45` (105 seconds)  
**Visual Cue:** Point across the four dark-slate architecture blocks from left to right.

> "When designing this system, we deliberately avoided building a fragile, notebook-only data science experiment. Instead, we structured the platform into four decoupled production layers.
>
> **Layer 1 is the Data and Feature Layer.** It ingests 143 weeks of Walmart store-department demand alongside holiday indicators, promotional markdowns, fuel prices, CPI, and temperature, wrapped in a clean, Darts-inspired `TimeSeries` abstraction.
>
> **Layer 2 is our Multi-Model ML Tournament.** Rather than betting the entire catalog on a single algorithm, we run three distinct model families in parallel: statistical **Holt-Winters**, gradient-boosted **XGBoost**, and deep learning **PyTorch LSTM**.
>
> **Layer 3 is the Auto-Reorder Operations Research Engine.** This is our most important design choice. Most ML projects stop at outputting a forecast line and hand it back to a human with a spreadsheet. We coupled ML directly to inventory math: taking the P10, P50, and P90 prediction intervals to compute dynamic Safety Stock, Reorder Point, and Economic Order Quantity automatically.
>
> **Layer 4 is Delivery and BI.** Everything is served through a containerized **FastAPI microservice** with sub-50-millisecond cached response times, powering both an operational Web Control Tower and a direct CSV/JSON connector for **Power BI and Tableau**, backed by automated GitHub Actions CI/CD."

*[Transition: "You might ask: why run three models instead of just picking deep learning for everything? Slide 5 shows why." — Advance to Slide 5]*

---

### Slide 5 — 4. Multi-Model Forecasting Tournament
**Time:** `5:45 – 7:30` (105 seconds)  
**Visual Cue:** Point to the green bar on the far right (`Champion Tournament: 7.06%`) vs. the three individual model bars.

> "In retail supply chains, there is no 'one-size-fits-all' forecasting algorithm. A staple breakfast cereal behaves nothing like a promotional 4K Smart Home Hub or a seasonal winter parka.
>
> Look at the benchmark chart on the left, evaluated over a 12-week out-of-sample holdout window where lower WAPE is better:
> - **Holt-Winters** averaged **7.60 percent WAPE** and won **7 out of 10 SKUs**. On steady, strongly seasonal staples and kitchen items—like our Countertop Air Fryer at 3.23 percent WAPE—classical 52-week multiplicative seasonality is fast, interpretable, and extraordinarily hard to beat.
> - **XGBoost** averaged **8.32 percent** overall, *but* it decisively beat Holt-Winters on **2 SKUs**—Electronics and Winter Outerwear—cutting error from 9.51 percent down to **7.19 percent** because gradient-boosted trees capture non-linear promotional markdowns and holiday interactions.
> - **PyTorch LSTM** won on volatile **Holiday Thermal Bedding**, beating Holt-Winters by nearly two and a half percentage points (**9.01 percent vs. 11.42 percent**) while generating Monte Carlo Dropout uncertainty paths.
>
> By automating a per-SKU backtest tournament, our **Champion Selector drops portfolio WAPE to 7.06 percent**—giving us the reliability of statistical models on staples and the power of ML on complex, promo-driven SKUs."

*[Transition: "Getting an accurate point forecast is half the battle. The other half is quantifying how wrong we might be." — Advance to Slide 6]*

---

### Slide 6 — 5. Probabilistic Demand Forecasting
**Time:** `7:30 – 9:00` (90 seconds)  
**Visual Cue:** Trace the blue historical line into the green dashed P50 forecast and shaded P10–P90 fan on the chart.

> "Here’s a critical supply chain truth: **you don’t stock out at the average; you stock out in the tail.**
>
> If an ML model tells a planner, *'You’ll sell 1,400 units next week,'* the planner still doesn’t know whether demand could realistically swing to 1,450 or spike to 1,900. Without uncertainty bounds, planners fall right back to guesswork.
>
> That’s why every model in our pipeline outputs a full probabilistic fan—**P10, P50, and P90**—over the 12-week horizon, as you can see here for Organic Pantry Staples. Notice how the green uncertainty band widens naturally as we project further into the future.
>
> Even better, we use that exact spread mathematically. By dividing the gap between **P90 and P50 by 1.2816**—the standard normal z-score for the 90th percentile—we extract a calibrated weekly demand standard deviation $\sigma_t$ over the supplier’s exact lead time. When forecast uncertainty rises ahead of a holiday, safety stock expands automatically. When demand stabilizes, safety stock contracts and frees up cash."

*[Transition: "Let’s see how that uncertainty turns into concrete Purchase Orders." — Advance to Slide 7]*

---

### Slide 7 — 6. Automated Supply Planning & Reorder Engine
**Time:** `9:00 – 10:45` (105 seconds)  
**Visual Cue:** Reference the horizontal bar chart showing red (`CRITICAL REORDER`), amber (`AUTO REORDER`), and green (`HEALTHY`) SKUs.

> "Slide 7 shows our Auto-Reorder Engine in action across all ten SKUs.
>
> For every SKU, the engine combines our ML lead-time demand forecast with operational constraints: supplier lead times ranging from 1 to 4 weeks, target service levels between **95 and 98 percent**, a **22 percent annual holding cost rate**, an **\$85 fixed order processing cost**, and supplier **Minimum Order Quantities**.
>
> Using those inputs, it computes three numbers in real time:
> 1. **Dynamic Safety Stock** scaled to the target service level z-score and lead-time forecast variance;
> 2. **Reorder Point (ROP)**—equal to lead-time forecasted demand plus dynamic safety stock; and
> 3. **Economic Order Quantity (EOQ)**—balancing ordering costs against warehouse holding costs, rounded cleanly to case/pallet multiples.
>
> We then classify every SKU into three actionable tiers so planners only focus where needed:
> - **Red (`CRITICAL_REORDER` — 4 SKUs):** Current inventory position—on-hand plus in-transit—is below expected lead-time demand itself, meaning stockout risk exceeds 90 percent unless ordered today. For example, Winter Parka Outerwear triggers an immediate \$60,078 PO.
> - **Amber (`AUTO_REORDER` — 1 SKU):** Premium Coffee has dipped into its safety stock buffer at 27.9 percent risk, triggering a routine automated replenishment of 2,060 units.
> - **Green (`HEALTHY` — 5 SKUs):** Zero action needed—preventing unnecessary capital lockup."

*[Transition: "Let’s briefly look at how planners and executives actually interact with this live in Docker." — Advance to Slide 8]*

---

### Slide 8 — 7. Control Tower, FastAPI & Power BI / Tableau
**Time:** `10:45 – 12:30` (105 seconds — *Optional 45-second screen switch to `http://localhost:8080/`*)  
**Visual Cue:** If presenting live, switch window briefly to `http://localhost:8080/` to show SKU switching and clicking "Approve PO", then return to Slide 8. If slide-only, walk through the four bullets.

> "Architecture only delivers value if business users adopt it. So we designed two tailored interfaces on top of a single FastAPI microservice running in Docker.
>
> *(Optional Live Demo Cue: Switch to browser at `http://localhost:8080/`)*  
> First, for **operational supply planners**, our web **Control Tower** gives an instant cockpit view. Planners can select any SKU to inspect its 12-week P10/P50/P90 fan chart, compare model backtest WAPE side-by-side, and execute **one-click PO approval**—which immediately updates in-transit inventory and recalculates stockout risk in under 50 milliseconds.
>
> Second, for **ERP and IT integration**, FastAPI exposes seven Pydantic-validated REST endpoints documented automatically via OpenAPI/Swagger at `/docs`, so SAP or NetSuite can query forecasts or receive PO webhooks programmatically.
>
> Third, for **executive leadership**, `/api/v1/analytics/bi-export?format=csv` streams a live feed straight into **Power BI or Tableau**, complete with pre-authored DAX measures for Forecast Accuracy, Critical SKU count, and Auto-PO exposure. And every commit is protected by **GitHub Actions CI/CD** running automated `pytest` verification and Docker builds."

*[Transition: "Now let’s translate this technical execution into enterprise financial impact." — Advance to Slide 9]*

---

### Slide 9 — 8. Business Impact & Financial ROI
**Time:** `12:30 – 14:00` (90 seconds)  
**Visual Cue:** Emphasize the transition from the 10-SKU pilot numbers to the 1,000-SKU enterprise extrapolation.

> "Let’s zoom out and look at what this means financially for the business.
>
> Even on our compact 10-SKU pilot, replacing static buffers with ML-calibrated dynamic safety stock freed **\$68,243 in working capital**—a **14 percent reduction** in excess inventory investment—while proactively catching **four imminent stockouts** across \$222,000 of high-velocity merchandise before a single lost sale or air-freight expediting fee occurred.
>
> Now extrapolate that conservatively across a mid-sized retail division of **1,000 active SKUs**:
> - That translates to **over \$6.8 million in freed working capital** returned directly to the balance sheet, plus approximately **\$1.5 million in annual holding cost savings** at a 22 percent carrying rate.
> - On the revenue side, cutting stockout frequency on holiday and promotional items typically recovers **2 to 4 percent of top-line category sales**.
> - And operationally, automating routine EOQ reorders cuts manual planner spreadsheet effort by **over 60 percent**.
>
> Because our entire stack is built on open-source Python, PyTorch, XGBoost, and FastAPI inside Docker—with zero per-seat SaaS forecasting license fees—total payback on engineering investment is achieved in **less than one quarter**."

*[Transition: "Finally, how do we take this from today’s working PoC to full production rollout?" — Advance to Slide 10]*

---

### Slide 10 — 9. Implementation Roadmap & Next Steps
**Time:** `14:00 – 15:00` (60 seconds)  
**Visual Cue:** Step cleanly through Phases 1, 2, and 3, then pause confidently for Q&A.

> "We’ve structured a low-risk, eight-week path to scale.
>
> **Phase 1 is complete today:** a tested, Dockerized Proof-of-Concept with our three-model tournament, dynamic reorder engine, live Control Tower, Power BI export feed, and CI/CD pipeline.
>
> **In Phase 2—Weeks 1 through 4—** we connect live ERP and Warehouse Management feeds and scale across all 45 Walmart stores using global cross-learning models in Darts, such as LightGBM and Temporal Fusion Transformers, running in parallel shadow mode alongside existing planners to build trust.
>
> **In Phase 3—Weeks 5 through 8—** we add stochastic supplier lead-time variance—modeling vendors who deliver late—and enable automated EDI purchase order dispatch with human-in-the-loop dollar thresholds: routine reorders under \$25,000 auto-execute, while high-value exceptions route to planners for one-click approval.
>
> In short: accurate probabilistic ML, rigorous inventory math, and a production-ready microservice architecture. Thank you—I’d be happy to open the floor for your questions or jump into a live demo of any SKU."

---

## Executive Q&A Cheat Sheet (Anticipated Questions)

1. **"Why didn't Deep Learning (LSTM) beat Holt-Winters on every SKU?"**
   - *Answer:* Weekly retail data has 143 observations per SKU (~2.7 years) with strong 52-week annual periodicity. On clean seasonal staples without heavy promo shocks, parametric seasonal models (Holt-Winters) have high data efficiency and low variance, whereas deep networks shine when non-linear dynamics or volatility dominate (like Holiday Thermal Bedding, where LSTM beat Holt-Winters by 2.4% WAPE). That empirical reality is *exactly* why we designed an automated Champion Tournament rather than forcing one model on every SKU.

2. **"What happens if a supplier's lead time fluctuates instead of staying fixed at 2 or 3 weeks?"**
   - *Answer:* Great question. In Phase 1, lead time $L$ is deterministic per vendor contract, and demand variance $\sigma_L$ drives safety stock. Our reorder engine architecture extends cleanly to stochastic lead times using the combined variance formula: $\sigma_{\text{total}} = \sqrt{L \cdot \sigma_D^2 + \bar{D}^2 \cdot \sigma_L^2}$, which is scheduled for Phase 3 using historical PO-to-receipt timestamps.

3. **"How do you prevent a bad AI forecast from automatically spending \$500,000 on a rogue Purchase Order?"**
   - *Answer:* Guardrails at two levels: (1) EOQ + MOQ caps order sizing mathematically based on holding cost penalties, and (2) human-in-the-loop approval thresholds—low-value routine `AUTO_REORDER` POs can auto-dispatch, while `CRITICAL_REORDER` or high-dollar POs queue in the Control Tower (`POST /api/v1/reorder/approve`) for one-click planner sign-off.

4. **"Why FastAPI instead of batch cron scripts?"**
   - *Answer:* Batch exports (`scripts/generate_bi_exports.py`) handle overnight planning runs for Power BI, while FastAPI enables **event-driven** replanning—for example, when an unexpected POS spike or warehouse inventory adjustment occurs mid-week, the ERP can hit `/api/v1/reorder/evaluate` in 50ms and trigger an immediate replenishment alert rather than waiting until Monday's batch run.
