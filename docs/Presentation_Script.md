# 15-Minute Presentation Script (Simple Words + Easy Examples)
## AI-Driven Demand Forecasting & Automated Supply Planning

**Total Time:** 15 Minutes (10 Slides)  
**Speaking Style:** Everyday, conversational English with small, relatable supermarket examples on every slide so anyone in the room understands immediately.  
**Slide Deck:** [Corporate_Presentation.pptx](file:///d:/DT/docs/Corporate_Presentation.pptx)

---

## Slide-by-Slide Spoken Script

---

### Slide 1 — Title Slide
**Time:** `0:00 – 1:00` (1 minute)

> "Good morning / Good afternoon everyone. Thank you for being here today.
>
> Imagine walking into a big supermarket right before Christmas. You go to buy a popular coffee maker, and the shelf is completely empty—the store lost a sale, and you walk out unhappy. Then you walk one aisle over, and you see hundreds of summer beach chairs stacked to the ceiling with a huge '50% OFF' clearance sign—because the store ordered way too many.
>
> Every single week, retail companies lose millions of dollars from these exact two mistakes happening at the same time: **running out of fast-selling items**, and **buying too much of slow-selling items**.
>
> Today, I am excited to share our **AI-Driven Demand Forecasting and Automated Supply Planning** project. Using real Walmart Retail Sales patterns, we built a complete, working system running in Docker that predicts what customers will buy and prepares supplier orders automatically."

*(Next Slide -> Slide 2)*

---

### Slide 2 — 1. The Supply Chain Challenge
**Time:** `1:00 – 2:30` (1.5 minutes)

> "Let’s start with a simple question: **Why do traditional inventory systems get this wrong?**
>
> Imagine you manage one product in a supermarket:
> - On normal weeks, you sell **100 units**.
> - During Christmas week, sales jump to **500 units**.
> - Right after Christmas, sales drop to **50 units**.
>
> Most older ERP software uses fixed rules based only on **past average sales**—like *'always keep two weeks of past sales in the back room.'* Because it only looks backward:
> - **Before Christmas**, it looks at normal weeks, orders only 100 units, and shelves go empty.
> - **After Christmas**, it sees the 500-unit holiday week, orders way too much, and packs the warehouse with extra stock nobody wants in January.
>
> Because traditional software cannot adjust on its own, human planners have to fix its mistakes manually. Out of a 40-hour work week, planners spend about **70% of their time—nearly 28 hours a week**—opening Excel sheets, checking numbers, and fixing orders by hand, leaving very little time to negotiate better deals with suppliers.
>
> Traditional systems force **humans** to adapt to software limitations. Our AI system makes the **software** adapt to changing business conditions."

*(Next Slide -> Slide 3)*

---

### Slide 3 — 2. Executive Impact Snapshot
**Time:** `2:30 – 4:00` (1.5 minutes)  
*(Point across the 4 cards at the top)*

> "Before I show how we built it, let’s ask: **Does our AI system actually make better buying decisions and save money?**  
> We tested our pilot on **10 Walmart Store-Department products** using **143 weeks** of historical sales data. Look at the four cards on screen:
>
> 1. **Card 1 — 92.94% Forecast Accuracy (7.06% WAPE):**  
>    WAPE simply measures how far our prediction was from real sales. Practically speaking, if Walmart actually sold **10,000 units**, our system was off by only **706 units** across the entire 12-week test—giving us **92.94% accuracy**, beating every standalone model we tested.
>
> 2. **Card 2 — 5 out of 10 Auto-POs Triggered:**  
>    A **PO**, or Purchase Order, is an official order sent to a supplier. Imagine we have **100 bottles** of shampoo left, delivery takes **10 days**, and our AI predicts customers will buy **150 bottles** in those 10 days. Instead of waiting for an empty shelf, our system spotted **5 products** needing orders early—including **4 critical stockout risks**.
>
> 3. **Card 3 — \$222,654 Automated PO Value:**  
>    Knowing stock is low is only half the job—we also have to order the right amount. Respecting supplier **Minimum Order Quantities** and cost-saving batch sizes, our system generated **8,110 units** of ready-to-send orders worth **\$222,654**. *(Note: \$222,654 is the value of goods being purchased to keep shelves full.)*
>
> 4. **Card 4 — \$68,243 Working Capital Freed:**  
>    This is our biggest financial win. Working capital is cash available to run the business. Imagine Walmart normally keeps **1,000 extra units** as a safety cushion, but our AI proves only **700 units** are needed. We don't lock up cash in those **300 unnecessary boxes**. Across just 10 pilot products, that freed up **\$68,243 in cash**—a **14% cut** in extra inventory."

*(Next Slide -> Slide 4)*

---

### Slide 4 — 3. System Architecture & Design Choices
**Time:** `4:00 – 5:45` (1 minute 45 seconds)  
*(Point across the 4 dark boxes from left to right)*

> "Now let’s look at how the system works end-to-end. Think of our architecture as an **automated inventory manager** working in four connected stages:
>
> - **Stage 1 prepares the data (Data & Feature Layer):**  
>   We load 143 weeks of Walmart sales. But past sales alone don't explain *why* sales jumped. Suppose a \$20 item goes on a 25% discount to \$15—customers buy more! So we also feed in **holiday flags**, **price markdowns**, **weather temperature**, and **fuel prices**. Then we organize everything in exact weekly order using a **Darts-style TimeSeries**—so the AI sees a connected timeline rather than random spreadsheet rows.
>
> - **Stage 2 predicts demand (ML Tournament):**  
>   Different products have different rhythms—milk sells steadily, ice cream peaks in summer, and electronics jump during sales. So we let three models compete—**Holt-Winters**, **XGBoost**, and **PyTorch LSTM**—and pick a **Champion-per-SKU** (the best model for each individual product).
>
> - **Stage 3 decides how much to buy (Auto-Reorder Engine):**  
>   Our system doesn't stop at a forecast chart. It converts predictions straight into **Safety Stock**, **Reorder Point**, and **Economic Order Quantity**.
>
> - **Stage 4 delivers decisions (FastAPI, Docker & BI):**  
>   Everything is packaged inside a **Docker** container running **FastAPI**, returning results in **under 50 milliseconds** to our live web Control Tower and **Power BI / Tableau** feeds, with **GitHub Actions CI/CD** testing every code update automatically."

*(Next Slide -> Slide 5)*

---

### Slide 5 — 4. Multi-Model Forecasting Tournament
**Time:** `5:45 – 7:30` (1 minute 45 seconds)  
*(Point to the benchmark bar chart on the left)*

> "Let’s zoom into Stage 2 on Slide 5: **Why run a tournament of three models instead of picking just one?**
>
> Imagine hiring one coach to train swimmers, runners, and chess players—no single specialist is best at everything. Retail products are the exact same.
>
> We hid the last 12 weeks of real sales and tested all three models head-to-head (lower bar = lower error):
> - **Holt-Winters (`7.60%` average error — won 7 of 10 products):**  
>   This is a classic seasonal model. For steady everyday items like *Breakfast Cereal* or our *Countertop Air Fryer* (where error was just **3.23%**), yearly seasonal patterns repeat cleanly, and Holt-Winters is fast and super accurate.
> - **XGBoost (`8.32%` average error — won 2 of 10 products):**  
>   Holt-Winters cannot read price discount tags, but XGBoost decision trees can! On promo-heavy items like the *4K Smart Home Hub*, XGBoost cut forecast error from 9.51% down to **7.19%**, and also won on *Winter Parkas*.
> - **PyTorch LSTM (`9.61%` average error — won 1 of 10 products):**  
>   This deep learning neural network won on volatile *Holiday Thermal Bedding*, beating Holt-Winters (**9.01% vs. 11.42%**).
>
> By automatically picking the winning model for each product, our **Champion Tournament drops total error to 7.06%**—outperforming every model on its own."

*(Next Slide -> Slide 6)*

---

### Slide 6 — 5. Probabilistic Demand Forecasting
**Time:** `7:30 – 9:00` (1.5 minutes)  
*(Point to the green shaded forecast fan on the chart)*

> "Slide 6 explains one of our smartest design choices: **predicting a range instead of a single number.**
>
> Why? Suppose I tell a store manager, *'Next week you will sell 1,400 packs of groceries.'*  
> Think about two very different situations:
> - **Situation A:** Sales are super steady—always between **1,380 and 1,420**. You barely need any extra safety stock.
> - **Situation B:** A snowstorm or holiday is coming—sales could be **1,000**, or they could spike to **1,900**! If you only stock 1,400, you will run out!
>
> A single average line hides that risk. So every model in our system predicts three lines—shown by the green shaded fan on this chart:
> - **P50** (dashed line): Our most likely middle forecast.
> - **P10** (bottom edge): The quiet, low-demand case.
> - **P90** (top edge): The busy, high-demand spike case.
>
> Look at how the green fan naturally widens further into the future because week-12 is harder to predict than week-1. Our reorder engine measures the exact gap between **P90 and P50**: wider gap means higher risk, so safety stock grows automatically; narrow gap means low risk, so safety stock shrinks and saves cash."

*(Next Slide -> Slide 7)*

---

### Slide 7 — 6. Automated Supply Planning & Reorder Engine
**Time:** `9:00 – 10:45` (1 minute 45 seconds)  
*(Point to the red, amber, and green bars on the chart)*

> "Now let’s see how Stage 3 turns that range into actual Purchase Orders on Slide 7.
>
> Think of how you refill gas in your car: you don't wait until the tank hits zero—you refill when the warning light comes on, and you buy enough to make the trip worthwhile.
>
> Our engine calculates two key numbers for every product:
> 1. **Reorder Point (the 'warning light'):** Expected sales during supplier delivery time *plus* our AI Safety Stock. If delivery takes 2 weeks and we sell 1,200 a week, plus 200 safety cushion, our warning light turns on at **2,600 units**.
> 2. **Order Quantity (how much to buy):** It uses **EOQ (Economic Order Quantity)** to balance the **\$85 fee** of placing an order against the **22% yearly warehouse storage cost**, while obeying the supplier's **MOQ** (for example, if a supplier only ships boxes of at least 100 units, it never orders 50).
>
> Look at the chart on the left—the system sorts all 10 products into three simple traffic-light colors:
> - **Red (`CRITICAL_REORDER` — 4 items):** Stock is so low we will likely run empty before the delivery truck arrives—like *Winter Parkas*, triggering an urgent **\$60,078 order**.
> - **Yellow (`AUTO_REORDER` — 1 item):** *Premium Coffee* dipped into its safety cushion, triggering a smooth routine order of **2,060 units**.
> - **Green (`HEALTHY` — 5 items):** Plenty of stock left, so the system orders **\$0**—preventing overstock."

*(Next Slide -> Slide 8)*

---

### Slide 8 — 7. Control Tower, FastAPI & Power BI / Tableau
**Time:** `10:45 – 12:30` (1 minute 45 seconds)  
*(Optional 35s Live Demo: Switch to `http://localhost:8080/`, pick a product from the dropdown, click **Approve PO**, and return to Slide 8)*

> "Even the smartest AI fails if business teams have to run Python code to use it. So on Slide 8, we connected our Docker service to three everyday business tools:
>
> - **First, for Supply Planners — Live Web Control Tower:**  
>   When a planner opens our dashboard in their browser, they see all KPIs, forecast fan charts, and the reorder queue in one place. Next to any red or yellow item, there is a one-click **'Approve PO'** button. For example, when a planner clicks Approve on *Organic Pantry Staples*, those **2,520 ordered units** immediately move into 'In-Transit' stock, stockout risk drops from **99.9% down to 0%**, and the badge turns green—in less than 50 milliseconds!
>
> - **Second, for IT & ERP Software — FastAPI + Swagger (`/docs`):**  
>   Company ERP software like SAP or NetSuite can call our 7 clean REST APIs directly to fetch forecasts or push orders automatically.
>
> - **Third, for Executives — Power BI & Tableau Export:**  
>   Leadership can click one link to pull a live CSV table straight into Power BI or Tableau to track budgets and service levels."

*(Next Slide -> Slide 9)*

---

### Slide 9 — 8. Business Impact & Financial ROI
**Time:** `12:30 – 14:00` (1.5 minutes)

> "Slide 9 answers the big executive question: **What happens when we scale this across the whole company?**
>
> Remember, in our small **10-product pilot** alone:
> - We freed up **\$68,243 in working capital** (a 14% reduction in extra buffer stock), and
> - We caught **4 critical stockouts** early enough to protect sales without paying emergency air-shipping fees.
>
> Now, imagine rolling this out across a mid-sized retail division with **1,000 active products**:
> - **\$6.8 million+ in freed cash:** Money that used to sit trapped in extra cardboard boxes in a warehouse goes right back into the company's bank account to open new stores or invest in growth.
> - **\$1.5 million saved every year in storage costs:** Because storing, insuring, and cooling extra inventory costs about 22% a year, leaner warehouses save huge recurring expenses.
> - **2% to 4% higher holiday sales:** Simply because popular items are actually on the shelf when customers walk in.
> - **60%+ less Excel busywork:** Turning that 28 hours a week of manual spreadsheet fixing into strategic supplier work.
>
> And because our entire stack uses free, open-source tools—Python, PyTorch, XGBoost, FastAPI, and Docker—there are **zero expensive software license fees**, giving a full return on investment in **under 3 months**."

*(Next Slide -> Slide 10)*

---

### Slide 10 — 9. Implementation Roadmap & Next Steps
**Time:** `14:00 – 15:00` (1 minute)

> "Finally, on Slide 10, how do we take this from today’s working pilot to full company rollout safely in 8 weeks?
>
> - **Phase 1 (Completed Today):** Our 10-product pilot is built, tested with automated `pytest` checks, running live in Docker, and connected to our Control Tower and Power BI feeds.
> - **Phase 2 (Weeks 1 to 4 — 'Shadow Mode'):** We connect live warehouse ERP data across all 45 Walmart stores. For the first month, the AI runs quietly *beside* human planners—showing what it *would* order compared to what humans order—so the team sees the accuracy firsthand and builds 100% trust.
> - **Phase 3 (Weeks 5 to 8 — Smart Automation with Guardrails):** We factor in suppliers who sometimes deliver late, and turn on automatic ordering with safe dollar limits. For example: routine orders under **\$25,000** are sent automatically, while larger orders pop up on the planner's Control Tower for one-click approval.
>
> **In one sentence:** Stage 1 prepares the data, Stage 2 predicts demand, Stage 3 calculates the smartest order, and Stage 4 delivers it live to planners and executives.
>
> Thank you very much—I would be happy to take your questions or walk through our live dashboard!"
