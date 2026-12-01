---
created: 2026-02-07
last_updated: 2026-12-02
tags: #protocol #strategy #efficiency #minmax #sovereign #economics
---

# Protocol 106: Min-Max Optimization

> **Core Theorem**: "Maximize the Utility Function (Indifference Curve) while Minimizing CapEx."
> **Metric**: Return on Effort (RoE).

> [!NOTE]
> This is a **working hypothesis** developed within the Athena framework. It synthesizes microeconomic utility theory (Mas-Colell et al., 1995) with practical decision-making heuristics (Gigerenzer & Goldstein, 1996). It has not been published in a peer-reviewed economics journal — treat it as a mental model, not gospel.

---

## The Diagram

![Indifference Curve](protocol_106_curve.png)

---

## How to Read This Chart

### The Axes

- **X-Axis (CapEx/Cost)**: How much money you spend.
- **Y-Axis (Utility/Value)**: How much benefit you get.

### The Black Curve

This is the **Utility Function**. It shows:

- As you spend more (move right), you get more value (move up).
- **But** the curve flattens (diminishing returns). The 883rd dollar gives you less extra value than the 30th dollar.

### The Teal Line (Max U/c)

This is a **straight line from the origin** to the curve.

- The slope of this line = `Utility / Cost` = **Value for Money**.
- The **steepest possible line** that still touches the curve = **Maximum Value for Money**.
- The point where this line is **tangent** to the curve is the **Sovereign Zone**.

### The Three Dots

| Dot | Price | What It Represents |
|-----|-------|-------------------|
| 🔴 **Red** | $19 | **The Trap**. Cheap but broken/scam. Near-zero utility despite low cost. |
| 🟢 **Green** | $30 | **Sovereign Zone**. Optimal ratio of Utility to Cost. **BUY HERE.** |
| 🟠 **Orange** | $883 | **Luxury Trap**. High cost, marginal extra utility. Diminishing returns. |

> *The diagram uses illustrative values. See each case study below for verified market prices.*

### The Light Green Shaded Area

This represents **Total Value Captured** at the Sovereign Point.

- **Area = (Utility at Sovereign Point) × (Cost at Sovereign Point) / 2** (roughly, the triangle under the tangent).
- It visualizes that you're getting the **maximum "bang for buck"** — the largest possible value extraction for the dollars spent.
- Beyond the green dot, you spend more but the *additional* value shrinks (curve flattens).

---

## The Formula: When to Stop Spending

Given a Utility function `U(c)` where `c` is CapEx (Cost):

```text
S = argmax_c (U(c) / c)
```

At this optimal point `S`, the **Marginal Utility** (the derivative) equals the **Average Utility** (the slope of the ray from the origin):

```text
U'(c) = U(c) / c
```

### What This Means in Plain English

- **Keep spending** as long as the *next dollar* gives you *more* value than your current average.
- **Stop** the moment the next dollar gives you *less* value than your average.

| Zone | Condition | Action |
|------|-----------|--------|
| **Left of S** | `U'(c) > U(c) / c` | Under-invested. Spend more. |
| **At S** | `U'(c) = U(c) / c` | **Optimal. Buy here.** |
| **Right of S** | `U'(c) < U(c) / c` | Diminishing returns. Stop. |

### Multi-Option Discrete Extension: Pareto Frontier & Kneedle Elbow

Real-world markets are discrete catalogs across many brands, not smooth single-product curves. Given candidates `(c_i, U_i)`:

1. **Non-Dominated Pareto Frontier**: Retain only candidates where no cheaper option achieves equal or higher utility (`U_i > max_{c_j <= c_i} U_j`).
2. **Normalized Kneedle Elbow (Satopaa et al., 2011)**: Normalize the usable frontier from floor `(c_min, U_min)` to ceiling `(c_max, U_max)` onto `[0, 1] x [0, 1]`, draw the floor-to-ceiling chord, and select the candidate maximizing perpendicular distance above the chord:

```text
x_norm = (c_i - c_min) / (c_max - c_min)
y_norm = (U_i - U_min) / (U_max - U_min)
d_Kneedle(i) = (y_norm - x_norm) / sqrt(2)
```

This turns the theoretical tangent point into a **deterministic, scale-invariant elbow** across heterogeneous brands, tiers, and conditions.

---

## Real-World Example: Fans

| Product | CapEx | Utility | U/c Ratio | Verdict |
|---------|-------|---------|-----------|---------|
| **$19 KDK (Fake)** | $19 | ~0 (Breaks instantly) | 0 | ❌ **Trap** |
| **$30 Mistral** | $30 | ~80 (Solid airflow, 8yr motor warranty, 4.9★) | **2.67** | ✅ **Sovereign** |
| **$883 Dyson** | $883 | ~100 (Quieter, bladeless, air purifier) | 0.11 | ⚠️ **Luxury Trap** |

**Verdict**: Buy the Mistral. The Dyson gives you +20 utility for +$853. That's $42.65/utility point. The Mistral gives you 80 utility for $30. That's $0.38/utility point. **112x more efficient.**

> *Prices verified via Shopee SG (Apr 2026). Mistral MSF1603 at S$29.52–33.34 on flash sale; Dyson TP12 at S$883.*

---

## Real-World Example: Car Buying (2026 Singapore)

> **Context**: Analyzing 250+ used Toyota listings (Sienta Hybrid, Corolla Altis, Camry) to find maximum utility per dollar invested.

### The MCDA Model

**Utility Function Inputs:**

- **Depreciation** (40% weight) — Annual operating cost.
- **Price** (30% weight) — CapEx/Cash outlay.
- **COE Remaining** (20% weight) — Useful lifespan.
- **Mileage/Owners** (10% weight) — Reliability risk.

### The Results

| Model | CapEx | OpEx (Depre/yr) | COE Left | MCDA Score | Verdict |
|-------|-------|-----------------|----------|------------|---------|
| **Corolla 1.6A (COE 2035)** | $102k | **$11,450** | 8y 10m | **0.71** | ✅ **Sovereign** |
| **Corolla 1.6A (2009)** | $36k | $11,110 | 3y 2m | 0.64 | ✅ Cash King |
| **Sienta Hybrid (New)** | $153k | $14,940 | 9y 4m | 0.54 | ⚠️ Premium Tax |
| **Camry 2.5A (2017)** | $36k | $16,920 | 1y 1m | 0.49 | ❌ Status Trap |
| **Camry Hybrid (2021)** | $137k | $21,400 | 5y 10m | 0.37 | ❌ Luxury Trap |

### The Anomaly: Curve Inversion

> [!IMPORTANT]
> In this specific market (Feb 2026), the standard depreciation curve was **inverted**.
> **1-year-old "New" cars** had similar or lower annual depreciation than **4-7 year-old "Used" cars**.

**Implication**: The conventional wisdom ("Buy used to avoid depreciation") was **wrong** in this cycle. The "Sovereign Zone" shifted to newer cars due to inflated used car prices.

### The Math

- **New Sienta (2025)**: $152k ÷ 9.3yr COE = **$16,300/yr total cost**.
- **Old Sienta (2016, COE renewed)**: $72.8k ÷ 5yr = **$14,550/yr** BUT with 141,000 km of wear and 10-year-old hybrid batteries. **Risk-adjusted cost > $16k/yr.**

**Verdict**: Always calculate **Forward Depreciation + Risk**, not just sticker price.

### Multi-Listing Catalog Audit Extension (152-Vehicle Market Screen)

When scaling from 5 examples to a 152-listing automotive search dump, Gate 1 negative screening must strip hidden mechanical/regulatory cliffs before MCDA scoring:
- **Disguised Fleet/PHV Screening**: Hard-veto units averaging `>30,000 km/yr` (even with clean exteriors) and flag potential odometer resets.
- **Regulatory & Runway Cliffs**: Separate short-runway scrap traps (`<= 13 months` remaining), `+50%` age road-tax surcharges on renewed COEs, and non-compliant conversions.
- **Model-Level Pareto Elbow**: Cat A (`<= 1,600cc`) 2–5 year PARF or clean 10-year COE-renewed Japanese sedans/hybrids (`SGD 12K–17K/yr` depreciation) strictly dominate COE-peak status crossovers (`SGD 19.7K+/yr`) and short-runway beaters.

---

## Real-World Example: Headphones (2026)

![Headphones Curve](protocol_106_headphones.png)

> **Context**: Evaluating noise-cancelling headphones. AirPods Max 2 (S$749) vs UGREEN Studio Max5c (S$31 after voucher).

| Product | CapEx | Utility | U/c Ratio | Verdict |
|---------|-------|---------|-----------|---------|
| **UGREEN Studio Max5c** | S$31 | ~80 (ANC, Hi-Res, 75hr battery, 4.9★) | **2.58** | ✅ **Sovereign** |
| **AirPods Max 2** | S$749 | ~100 (H2 chip ANC, Spatial Audio, Apple ecosystem) | 0.13 | ⚠️ **Luxury Trap** |

**The Math**: The UGREEN delivers ~80% of functional utility at **4% of the price**. The AirPods Max 2 charges S$718 extra for +20 utility points — that's **S$35.90/utility point** vs UGREEN's **S$0.39/utility point**. **92x more efficient.** <!-- pds:allow -->

> [!TIP]
> The UGREEN reviews consistently state: "better than midrange JBL" and "can't find a better headphone at this price." This is the Sovereign Zone in action — the knee of the diminishing returns curve sits around S$30–80 for headphones.

---

## Real-World Example: Laptops — MacBook Pro (Late 2026 Singapore)

![Laptops Curve](protocol_106_laptops.png)

> **Context**: Evaluating 226 secondary-market 14-inch MacBook Pro listings against new retail Apple Silicon pricing. Demonstrates **Rolling N-2 Arbitrage**, **RAM/Bandwidth Discontinuities**, the **Reseller Dead Zone**, and the **Hardware Barbell**.

### The Late-2026 Depreciation & Spec Landscape

| Tier / Generation | Chip & Specs | Original Retail | Late-2026 Market | Discount | Verdict |
|:---|:---|---:|---:|---:|:---|
| Flagship Retail | M5 Pro (24GB / 1TB) | SGD 3,499 | SGD 3,499 | 0% | ⚠️ Luxury Plateau (hits N-2 ~SGD 1,600–1,800 in 2028) |
| Base Retail (N) | Base M6 (16GB, 1 fan) | SGD 2,699 | SGD 2,699 | 0% | ❌ Retail Cliff (~SGD 1,200 24-month depreciation drop) |
| **Barbell Armor Anchor** | **M4 Pro (24GB, 273 GB/s + AppleCare+)** | ~SGD 2,899+ | **SGD 2,150–2,299** | ~25–30% | ✅ **Armor Anchor** (next N-2 elbow once M6 Pro ships) |
| **Reseller Dead Zone** | Base M4 (16GB, flippers, no warranty) | ~SGD 2,199 | SGD 1,749–1,950 | ~10–15% | ❌ **Negative EV** (85% retail price + 100% lemon risk) |
| Memory-Heavy N-2 | M3 Pro (36GB, dual fan) | ~SGD 3,200+ | SGD 1,799 | ~44% | ✅ Strong pro-memory option |
| **N-2 Sovereign Elbow** | **M3 Pro (18GB, Dual Fan, 150 GB/s, XDR)** | ~SGD 3,000+ | **SGD 1,500–1,550** | **~50–57%** | ✅ **PARETO ELBOW** (`U/c = 5.42`, Kneedle `+0.388`) |
| **Capital Anchor** | Base M4 (16GB, verifiable 1st owner) | ~SGD 2,199 | SGD 1,450–1,550 | ~25–30% | ✅ Clean budget alternative (`U = 77`) |
| **Spec-Discontinuity Trap** | Base M3 (8GB, 1 fan, 100 GB/s) | SGD 2,299 | SGD 1,188–1,299 | ~46% | ⚠️ **Trap** (8GB swap thrashing + 1 ext. display limit) |

### Key Mechanics & Decision Rules

1. **Decouple Generation from Die Tier (The 8GB & Keyword-Stuffing Trap)**:
   - Secondary sellers routinely label **8GB Base M3** units (SGD 1,188–1,299) alongside Pro search keywords. Despite sharing the M3 generation, Base M3 (8GB, 100 GB/s, single fan, 1 external display) falls below the modern memory floor, whereas **M3 Pro (18GB, 150 GB/s, dual fan, 120Hz Mini-LED XDR, dual 6K displays)** at SGD 1,500–1,550 delivers the steepest `U/c` peak (`5.42`) and max Kneedle elbow (`+0.388`).
2. **Reject the Reseller Dead Zone (10%–15% Off Without Warranty)**:
   - Auditing 226 listings exposed high-volume flippers charging SGD 1,749–1,950 for bare used Base M4 units while offloading 100% of undisclosed liquid-damage (LCI) and battery risk onto the buyer. Never buy the muddy middle — execute the **Hardware Barbell**:
     - **Sovereign Elbow / Capital Anchor**: **M3 Pro 18GB** (SGD 1,500–1,550) or **direct 1st-owner Base M4 16GB** (SGD 1,450–1,550).
     - **Barbell Armor Anchor**: **M4 Pro 24GB + transferable AppleCare+** (SGD 2,150–2,299), strictly dominating a retail Base M6 (SGD 2,699).
3. **Rolling N-2 Sliding Window vs. Freeze-and-Wait Trap**:
   - The Pareto elbow moves in a 24-month corporate-lease wave: `M3 Pro` is today's N-2 elbow; `M4 Pro` becomes the ~SGD 1,600 N-2 elbow once M6 Pro ships; `M5 Pro` reaches N-2 in late 2028.
   - Waiting 2–3 years on a swap-thrashing 8GB machine incurs 700+ days of unpriced cognitive drag while residual value decays. **Rolling N-2** (buy `M3 Pro` at SGD 1,550 -> liquidate old 8GB unit -> resell `M3 Pro` 24 months later -> step into `M4 Pro`/`M5 Pro` at N-2 clearing floor) keeps net hardware depreciation at ~SGD 250–300/yr while operating on pro-grade silicon continuously.
4. **5-Point In-Person MacBook Terminal Gate (Pre-Payment)**:
   - *True Silicon & RAM*: Apple menu -> *About This Mac* (confirm `M3 Pro` / `18GB+`, rejecting 8GB Base M3).
   - *Corporate MDM / DEP Fleet Lock*: `sudo profiles status -type enrollment` (both DEP and MDM must return `No`).
   - *Activation Lock*: `system_profiler SPHardwareDataType | grep "Activation Lock"` (must return `Disabled`).
   - *Battery Health*: Maximum capacity `>= 88%`, cycle count `< 150`.
   - *Apple Diagnostics*: Hold power button on boot -> `Command+D` (must return `ADP000`).

---

## Real-World Example: Enterprise Laptops — Market-Wide Pareto & Kneedle Audit

![ThinkPad Pareto Frontier](../../case_studies/cs007_thinkpad_pareto_frontier.png)

> **Context**: Evaluating 78 active enterprise laptop listings (17 from a single refurb dealer + 61 deduplicated listings across the broader secondary market, SGD 88 to SGD 3,450). Full write-up: [CS-007](../../case_studies/CS-007-pareto-frontier-laptop-procurement.md).

- **Two-Frontier Divergence**: A pure multi-thread PassMark curve picks older 8-core AMD units (`SGD 298–419`), whereas a **Modern Daily-Driver Utility Frontier** (40% GB6 SC/MC CPU + 25% `16:10` display/build + 20% open SO-DIMM/TB4 longevity + 15% efficiency/condition) locks onto **`ThinkPad T14 Gen 3` (12th-Gen i5, SGD 479)** as the #1 Kneedle elbow (`+0.302` to `+0.368`) across all four test regimes (single dealer, market-wide `<= SGD 1,100`, full market to SGD 2,100, and Like-New only).
- **Slope Collapse Above the Elbow**: From `T14 Gen 3` (SGD 479) up to SGD 2,100, marginal utility flattens to `+0.4 to +1.7 pts per SGD 100` — spending `+SGD 1,621` captures only `+16.5` utility points.
- **Same-Price Structural Trap**: Entry-series `16:9` laptops (`E14 Gen 4` at SGD 480) cost the same as `T14 Gen 3` (SGD 479) while dropping >11 utility points in build and screen ratio.

---

## Real-World Example: Bicycles — Catalog Hardware Forensics

> **Context**: Filtering a 59-listing urban bicycle storefront down to undominated finalists across all-weather tarmac riding and multimodal MRT/bus commuting.

1. **Gate 1 Hardware Vetoes**: Strip unbranded coil dual-suspension bikes ("pogo-stick" pedal bob dissipates 20–30% of pedaling energy + adds 3–4 kg), solid cast mag wheels (high rotational inertia, cannot be trued after curb hits), proprietary shaft-drive frames (zero local spares), and cheap steel folders (tropical corrosion + hinge play).
2. **The Sovereign Elbow**: A 6061-alloy hardtail with **Shimano cassette freehub + mineral-oil hydraulic disc brakes** under **SGD 400** (exploiting a ~40% arbitrage vs traditional retail bike shops at SGD 600–800+), paired with conditional **biomechanical height vetoes** (`155–168 cm` step-through geometry vs `>= 170 cm` standard frame) and a separate multimodal **LTA folding-dimension regime** (`120 x 70 x 40 cm` trifold) when MRT/bus portability is required.

---

## Secondary Market Microstructure Laws

Across electronics, bicycles, and automotive catalogs, five repeatable market-structure laws govern Min-Max procurement:

1. **Base-Model Upgrade Arbitrage**: Buy modular base-chassis enterprise hardware and install third-party consumer RAM/SSD (`~SGD 35` for 16GB DDR4 SO-DIMM) instead of paying `150%+` dealer configuration markups.
2. **Reseller Dead Zone & Barbell**: Reject bare flipper inventory priced 10–15% below retail; either capture `25%+` first-owner discounts or pay for transferable OEM warranty armor.
3. **Reputation-Adjusted Floor (The SGD 50 Insurance Spread)**: Paying a small spread (`~SGD 50`) to an established dealer with physical collection and high verified review volume over an unverified private listing is positive-EV tail-risk insurance on `>SGD 300` electronics.
4. **Stale-Listing Carry Friction (Flow vs Stock)**: High-turnover dealers run a constant velocity spread (~SGD 180–220/unit) on corporate off-lease pallets. When outdated festival tags (`6.6 SALE`, `Relocation Sale`) linger months later, inventory carry drag converts rigid pricing into negotiation leverage.
5. **Two-Frontier Divergence**: Never optimize a single proxy benchmark (e.g., PassMark alone or horsepower alone) when ergonomics, display ratio, battery age, or condition drive daily utility.

---

## The Four Pillars of Application

### 1. Procurement (Buying Stuff)

- **Goal**: Maximize Utility per Dollar.
- **Application**: $30 Mistral fan > $883 Dyson fan. S$31 UGREEN headphones > S$749 AirPods Max. M3 Pro (18GB) at N-2 pricing > retail base M6; ThinkPad T14 Gen 3 at SGD 479 > SGD 899 Gen 4.

### 2. Operations (Doing Work)

- **Goal**: Maximize Output per Keystroke.
- **Application**: Use Athena to draft emails instead of writing manually.

### 3. Energy (Living Life)

- **Goal**: Maximize Impact per Calorie.
- **Application**: 80/20 Rule — "Good enough" at 20% effort beats "perfect" at 100% effort (when stakes are low).

### 4. Business Strategy (Building Businesses)

- **Goal**: Maximize Revenue per CapEx Dollar.
- **Application**: Build at the Sovereign Point — choose ventures that score high on the **5 Business Fundamentals**:

| # | Fundamental | Sovereign (Green) | Trap (Orange) |
|---|---|---|---|
| 1 | **High organic demand** | Evergreen need (people always need X) | Novelty-driven (fad that fades) |
| 2 | **Low CapEx/OpEx** | Equipment + software only | $500K+ per physical location |
| 3 | **Easily scalable** | Digital delivery, project-based | Linear (more locations = more rent) |
| 4 | **Easy customer reach** | Online discovery, referrals | Depends on foot traffic |
| 5 | **Digital/service in nature** | Location-independent | Physical retail, location-dependent |

> **Heuristic**: If a business scores ≤ 2/5, it's in the Orange Zone regardless of revenue. Revenue ≠ Profit.

---

## Min-Max Gate v2 & 5-Step Catalog Procurement Pipeline (v3.0)

> **v2 (Mandatory Gate)**: All purchasing decisions run Min-Max automatically (`Athena` analysis cost = `0`). **v3.0 (2026-12-02)**: Adds Python-first Pareto/Kneedle auto-trigger, catalog microstructure vetoes, and multi-domain empirical validation.

### Why No Threshold

| Actor | Analysis Cost | Threshold Needed? |
|:------|:-------------|:------------------|
| Human (solo) | 15–30 min manual comparison | Yes — skip below ~SGD 50 |
| **Athena (delegated)** | **~0 user marginal cost** | **No — scale depth silently** |

### Depth Scaling & Pareto Auto-Plot Rule

| Purchase Size / Scope | Athena's Internal Depth | User Sees |
|:-------------|:-----------------------|:----------|
| `< SGD 50` AND `< 5` options | Quick unit-cost gut check + 1 search if needed | Direct verdict or 3-row table (skip plot ceremony) |
| `SGD 50 – SGD 500` (or `N >= 5` candidates) | Full MCDA + Python Pareto/Kneedle curve + bulk/timing arbitrage | MCDA table + Python Pareto PNG + Sovereign Zone ID |
| `>= SGD 100` across `>= 4` tiers | Full MCDA + Python Pareto/Kneedle curve (`dU/dCapEx` slopes) | MCDA table + Python Pareto PNG + Kneedle elbow proof |
| `SGD 500+` | Full MCDA + Python Pareto/Kneedle curve + depreciation + sleep-on-it gate | Full analysis + Python Pareto PNG + physical inspection checklist |

### The Three Pre-Flight Questions

1. **Am I in the Sovereign Zone?** — Maximum `U(c)/c` at the Kneedle elbow, not cheapest and not prestige.
2. **Is there a bulk/timing arbitrage?** — Generational launch dump (`CS-005`), stale festival-tag inventory carry, or modular base-unit + DIY upgrade.
3. **Is there a quality-floor discontinuity?** — A hard spec threshold below which "cheap" becomes broken (e.g., 8GB base RAM, un-damped coil suspension, 4GB Windows laptops).
   - *Decoupling Rule*: Decouple **Generation (Age)** from **Configuration (Specs)**. Buy at the intersection of maximum generational depreciation and configurations strictly above the quality floor.

### The 5-Step Catalog Procurement Pipeline (Pareto Elbow Protocol)

When evaluating a multi-item storefront, classifieds dump, or catalog (`N >= 5` candidates), run these 5 gates in order before recommending:

1. **Gate 1 — Hard-Filter Vetoes**: Eliminate non-viable and strictly dominated candidates upfront:
   - Sub-quality-floor e-waste (e.g., 4GB RAM Windows machines, steel freewheel frames).
   - Structurally defective or proprietary traps (e.g., un-damped dual-suspension frames, shaft-drive lock-in, cast mag wheels).
   - Category/scheme mismatches (e.g., desktops/mini PCs in laptop searches, gaming rigs mixed into ultrabook baselines, non-compliant conversions).
   - Provenance red flags (e.g., `>30,000 km/yr` disguised fleet/PHV units, odometer resets, Reseller Dead Zone bare flippers).
   - Prestige margin traps where marginal price spikes yield `<10%` functional utility.
2. **Gate 2 — Hidden TCO & Tier-Bait Decode**: Normalize sticker prices to **True All-In TCO**:
   - Compute real holding cost (depreciation, `+50%` age road-tax surcharges, repair reserve, minus realistic resale floor and stackable vouchers).
   - Strip `"Up to X"` tier-bait listings (price the verified base or target spec explicitly).
   - Value grey-market preloaded software and restrictive dealer warranties at `0` unless backed by verifiable OEM/written terms.
3. **Gate 3 — Weighted MCDA & Python Pareto Curve**: Score undominated candidates on explicit criteria weights summing to `100%`, extract the non-dominated frontier, and compute marginal slopes + normalized **Kneedle elbow** programmatically in Python. Flag hard regime or biomechanical forks (e.g., height fit bounds, folding transit dimensions, clamshell vs mobile display needs).
4. **Gate 4 — Pairwise Condorcet Tournament**: Run head-to-head comparisons across top finalists to confirm the undefeated Condorcet winner and codify explicit switch rules for conditional runner-ups.
5. **Gate 5 — Stale-Listing & Physical Inspection Gate**:
   - Extract negotiation leverage from stale shelf-age markers (`6.6 SALE` months later, relocation sales).
   - Output a mandatory pre-payment physical verification checklist (`powercfg /batteryreport` + BIOS/Computrace check on laptops; sizing, drivetrain tier, and brake wear on bicycles; official registry + independent mechanical + OBD-II SoH scan on cars).

### Mandatory Visualization Standard (Python-First)

- **Auto-Trigger Gate**: Automatically render a Python `matplotlib` Pareto Frontier PNG without asking whenever `N >= 5` candidates are evaluated OR purchase size is `>= SGD 100` across `>= 4` tiers. Skip plotting ceremony when `< SGD 50` and `< 5` options.
- **No ASCII Art**: Never render Pareto Frontier curves in ASCII art (distorts proportions and hides slope inflections). Save the PNG, inspect it visually via `read_file` for zero label collisions, and compute marginal slopes (`dU/dCapEx`) + Kneedle distance in the same Python script.
- **Case Studies**: See [CS-005](../../case_studies/CS-005-min-max-purchasing-framework.md) (1-brand generational depreciation) and [CS-007](../../case_studies/CS-007-pareto-frontier-laptop-procurement.md) (multi-brand `N = 78` Pareto/Kneedle proof).

### Anti-Patterns

| Don't | Why |
|:------|:----|
| Skip Min-Max on small buys | Delegated AI cost is ~0; scale depth silently instead of skipping. |
| Default to cheapest | Cheapskate != Sovereign; sub-floor junk raises lifetime TCO. |
| Default to flagship/latest | Prestige ego tax sits on the flat `<2%` marginal utility plateau. |
| Buy the Reseller Dead Zone | 10–15% off retail with zero warranty offloads lemon risk onto you. |
| Optimize a single proxy metric | Raw PassMark/horsepower alone misses display ratio, ergonomics, and battery/platform longevity. |
| Accept `"Up to X"` tier-bait | Sticker price reflects base tier; price DIY upgrades separately. |
| Plot Pareto curves in ASCII art | Distorts geometry and hides elbow knees; always render a verified Python PNG. |

---

## The Sovereign Standard

> **Amateur**: Maximizes Output at *any* cost (Burnout).
> **Sovereign**: Maximizes Output at *minimum* cost (Sustainability).

*"The ultimate sophistication is getting the result without doing the work."*

---

## References

For full APA citations, see the [central reference list](../../../docs/REFERENCES.md).

- Gigerenzer, G., & Goldstein, D. G. (1996). Reasoning the fast and frugal way. *Psychological Review, 103*(4), 650–669.
- Koch, R. (1998). *The 80/20 principle*. Nicholas Brealey Publishing.
- Mas-Colell, A., Whinston, M. D., & Green, J. R. (1995). *Microeconomic theory*. Oxford University Press.
- Saaty, T. L. (1980). *The analytic hierarchy process*. McGraw-Hill.
- Satopaa, V., Albrecht, J., Irwin, D., & Raghavan, B. (2011). Finding a "kneedle" in a haystack: Detecting knee points in system behavior. *31st International Conference on Distributed Computing Systems Workshops (ICDCSW)*, 166–171.
