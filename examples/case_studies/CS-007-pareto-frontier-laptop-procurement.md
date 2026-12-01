# CS-007: Multi-Brand Secondary Laptop Procurement via Python Pareto Frontier & Kneedle Elbow

> **Domain**: Decision Making (Multi-Option Secondary Market Procurement)
> **Protocols Used**: [Protocol 106 (Min-Max Optimization)](../protocols/strategy/STR-106-min-max-optimization.md) · [CS-005 (Min-Max Purchasing Framework)](CS-005-min-max-purchasing-framework.md) · [Bionic Decision Engine](../skills/decision/bionic-decision-engine/SKILL.md)

![ThinkPad Pareto Frontier](cs007_thinkpad_pareto_frontier.png)

## The Scenario

[CS-005](CS-005-min-max-purchasing-framework.md) solved the **single-brand generational** Min-Max decision (`N-1` at launch of `N`). Secondary hardware markets are messier: buyers must compare **dozens of brands, CPU generations, aspect ratios, RAM configurations, and seller conditions** at once.

In this study, **78 active secondary-market laptop listings** (17 from a single enterprise refurb dealer + 61 deduplicated search results across the broader secondary market, after stripping buyback ads, parts, docks, instalment bait, and spec-incomplete mystery listings) were evaluated from **SGD 88 to SGD 3,450** (74 enterprise/ultrabook units + 4 dedicated gaming rigs plotted separately).

## The Two-Frontier Trap: Raw Multi-Thread vs. Modern Daily Utility

Comparing laptops on a single all-core benchmark (PassMark CPU Mark) systematically misleads knowledge workers:

1. **Raw Multi-Thread Compute Frontier (PassMark)**: Rewards older 8-core Zen 2/3 AMD chips (`ThinkPad T14 Gen 2 AMD R5` at SGD 298; `T14 AMD R7` at SGD 379; `ProBook x360 G8` at SGD 419) for sustained 100%-CPU throughput.
2. **Modern Daily-Driver Utility Frontier (0–100 Unified Score)**: Weights what bottlenecks actual daily work:
   - **CPU (40%)**: `0.55 * Geekbench 6 Single-Core + 0.45 * Geekbench 6 Multi-Core` (burst UI/browser/IDE snappiness + multi-core).
   - **Display & Build (25%)**: `16:10` taller panel (+11% vertical lines vs `16:9`), enterprise chassis tier, and `<= 1.28 kg` ultrabook portability bonus.
   - **RAM & Platform Longevity (20%)**: Open SO-DIMM / 32–64GB capacity + Thunderbolt 4 / silicon age.
   - **GPU, Efficiency & Condition (15%)**: iGPU/dGPU + thermal class minus seller condition penalty (`Lightly used` -1, `Well used` -4, `Heavily used` -8).

## Programmatic Pareto & Kneedle Proof

Running programmatic non-dominated frontier extraction and computing normalized **Kneedle perpendicular distance** (chord from usable floor to ceiling) proved **`ThinkPad T14 Gen 3` (12th-Gen i5, SGD 479, Utility 77.74)** is the #1 mathematical elbow across all four test regimes:

| Regime Evaluated | Floor -> Ceiling | #1 Kneedle Elbow | Kneedle Score | Market-Wide Shift |
| :--- | :--- | :--- | :---: | :--- |
| 1. Single Dealer Only (`N = 17`) | `T480s` (279) -> `Precision 5560` (949) | **`T14 Gen 3` (SGD 479)** | `+0.3683` | Baseline anchor |
| 2. Market-Wide Enterprise (`<= SGD 1,100`) | `X13 G1 AMD` (250) -> `Precision 5560` (949) | **`T14 Gen 3` (SGD 479)** | `+0.3017` | Dealer `< 379` and `790–899` tiers wiped off frontier |
| 3. Full Market (`SGD 88 – 2,200`) | `X13 G1 AMD` (250) -> `X9-14 OLED` (2,100) | **`T14 Gen 3` (SGD 479)** | `+0.3067` | Above SGD 599, +SGD 1,621 buys only +16.5 pts |
| 4. Like-New / Brand-New Only (`<= 1,100`) | `TravelMate i5-11` (258) -> `Precision 5560` (949) | **`T14 Gen 3` (SGD 479)** | `+0.2866` | `T14 G2 AMD` (298, Well used) filtered out |

### Key Procurement Arbitrages

- **Same-Price Structural Dominator**: `E14 Gen 4` (i7-1255U, SGD 480) sits at nearly the exact same price as `T14 Gen 3` (SGD 479) yet drops to `U = 66.5` vs `77.74` due to its `16:9` panel and lower-tier chassis.
- **Clamshell Budget Sniper**: When `16:10` display and Thunderbolt 4 are unnecessary and `Well used` private-seller condition is acceptable, **`T14 Gen 2 AMD` (Ryzen 5 PRO 5650U, SGD 298)** is the strongest sub-SGD 300 compute-per-dollar outlier (`U = 62.81`).
- **"Up to 16GB" Tier-Bait Arbitrage**: Dealer listings quoting `"Up to 16GB RAM 512GB SSD"` price the 8GB/256GB base tier at SGD 479. Buying the base unit + a ~SGD 35 third-party 16GB DDR4-3200 SO-DIMM yields **24GB/32GB RAM at ~SGD 514 landed**, outperforming SGD 790–899 upper-tier dealer models.

## Pattern Codified

- **Python-First Pareto Auto-Trigger (`STR-106`)**: ASCII charts distort slopes and hide inflections. For any purchase with `N >= 5` candidates OR `>= SGD 100` across `>= 4` tiers, Athena automatically renders a Python `matplotlib` Pareto + Kneedle PNG and visually verifies zero label overlaps before recommending.

> **One-Liner**: *Single-brand generational plays (`CS-005`) find depreciation cliffs; multi-brand Pareto + Kneedle curves (`CS-007`) prove the Sovereign Zone across the entire market.*

---

> **Related**: [CS-005 (Min-Max Purchasing Framework)](CS-005-min-max-purchasing-framework.md) · [Protocol 106 (Min-Max Optimization)](../protocols/strategy/STR-106-min-max-optimization.md) · [Bionic Decision Engine](../skills/decision/bionic-decision-engine/SKILL.md)
