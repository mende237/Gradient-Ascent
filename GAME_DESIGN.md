# Wouri Shield — Douala Flood Rescue (Game Design & Concept Card)

> A bilingual (**EN / FR**) 2D tactical strategy game about urban flood resilience in **Douala (Cameroon)**.  
> The player coordinates rescue operations across flooded drainage canals, manages flood-defense infrastructure under real-time auto-flood pressure, and **unlocks progressively stronger AI models** using Resilience Credits to face increasingly extreme storms.

---

## 1. Concept Card

- **Team name / members**: **Gradient Ascent** — Dimitri Tchaheu Tchaheu, Ngongbi Laison Chiabi
- **Scenario**: **A) Flood Rescue** — grounded in the real-world hydrology of **Douala (Cameroon)**: seasonal downpours, overflowing drainage canals (*marigots*), clogged storm drains, and rising tides from the Wouri estuary.
- **Game idea in one sentence**: A 2D crisis-command game on a panoramic 16×11 Douala grid where rescue boats navigate strictly on flooded waterways (`>= 18%` water) to evacuate residents before floodwater reaches the lethal `85%` threshold, powered by unlockable AI models you purchase with your score.
- **Goal of the player – how do you win or score?**: Evacuate as many residents as possible to high-ground shelter landing docks before the storm ends (15–20 turns per district). Each rescued resident earns **Resilience Credits** (`+100 CR` standard, `+200 CR` for vulnerable clinics, `+300 CR` completion bonus), spent in the **AI Lab** between districts to unlock stronger AI tiers and fleet upgrades. You win each district by meeting its target survival rate (`65% / 70% / 75%`).
- **AI component and why this technique**: Progression across **3 real water-navigating AI model tiers**:
  1. **Tier 0 — Greedy Baseline**: Unweighted BFS to the nearest water-accessible resident group; ignores rising flood risk, deep-current slowdowns (`2 MP`), and multi-boat overlap.
  2. **Tier 1 — Risk-Weighted A\* Planner**: Computes minimum-MP safe water routes avoiding deep currents and prioritizes endangered residents by analytical turns-until-submersion (`< 85%`) and vulnerability.
  3. **Tier 2 — Predictive ML + Multi-Agent Coordinator**: Uses a **`scikit-learn` `RandomForestRegressor`** (28 trees, 13 spatial-hydrological features, out-of-sample **`R² = 0.9978`**) to predict `T+3` flood risk heatmaps, assigns multiple boats without overlap using the **Hungarian algorithm (`scipy.optimize.linear_sum_assignment`)**, and recommends the highest-impact drain/dike player action on screen (**S2**).
- **Baseline you will compare against**: **Random Baseline** + **Tier 0 Greedy Baseline** benchmarked autonomously across all 3 Douala maps × 12 weather seeds (`wouri_shield/eval/benchmark.py`).
- **Roles (name → role)**:
  - **Dimitri Tchaheu Tchaheu** → Core simulation engine (`core/`), Douala 16×11 JSON maps, SVG/PNG vector assets, 60-FPS water FX, bilingual Pygame UI (`ui/`) & integration
  - **Ngongbi Laison Chiabi** → AI models (`ai/`: Random, Greedy, Risk A\*, Predictive ML + Hungarian Multi-Agent + S2 Explainability), M3 benchmark (`eval/`), unit tests (`tests/`) & documentation
- **Reuse plan (libraries, assets, models)**: Python (`pygame` 2.6 with native SVG loading, `numpy`, `scikit-learn`, `scipy`, `joblib`, `pillow`, stdlib `unittest`), CC0 1.0 audio from **Kenney** (*Interface Sounds*) and **OpenGameArt** (4 CC0 background music loops + *Rain on Window Loop*), original SVG tileset & high-DPI PNG boat counter badges built via scripts (`tools/`), plus AI-generated menu hero art & coding assistant declared in `assets/LICENSES.md` and README.
- **Biggest risk & mitigation**: Balancing strict water-only boat navigation with engaging flood urgency. **Mitigation**: Authentic Douala stormwater drainage canals (*marigots*) connect the Wouri estuary to northern high-ground shelter docks from Turn 1, while smart-click UX and a pausable 6.5s auto-flood timer keep gameplay responsive and demo-ready.

---

## 2. Core Rules, Water Physics & Controls

### Realistic Water-Only Navigation & Lethal Threshold
- **Navigable water rule (`water >= 18%`)**: Rescue boats can **only sail on tiles with sufficient water** (drainage canals, Wouri estuary, and flooded urban streets). Dry ground (`< 18%`) is strictly impassable to boats; attempting to redirect a boat onto dry land triggers an explicit warning.
- **Boarding & Shelter Docking**: Boats float up to flooded doorsteps to board residents on their tile or orthogonally adjacent tiles, and automatically disembark passengers when docking adjacent to a dry **High-Ground Shelter**.
- **Deep Flood Currents (`>= 62%`)**: Deep surging floodwater costs `2 MP` instead of `1 MP`, making Risk-Weighted A\* route planning genuinely faster than greedy routing.
- **Lethal Submersion Threshold (`>= 85%`)**:
  - At `>= 60%` water, occupied tiles flash a pulsing red danger frame with a critical water-level gauge.
  - At **`>= 85%` water**, stranded residents **drown**: the tile marks visible casualties (`X -N`), plays an emergency alert, and increments the top-bar **`LOST`** counter.

### Supervised AI Piloting & Pausable Auto-Flood (`6.5s`)
1. **Phase 1 — Live AI Plan & Explainability (S2)**: Every turn, the equipped AI displays dashed water routes, target brackets, per-boat urgency explanations, and (at Tier 2) the **`T+3` ML Risk Heatmap** + a pulsing teal **AI Field Tip**. Unlocked AI tiers can also be switched **live (`T0 / T1 / T2`)** mid-turn to compare decisions directly.
2. **Phase 2 — Ergonomic Player Field Actions (`3 AP` / turn + Smart Click)**:
   - **Smart Click (`[S]`, default)**: One-click contextual controls — click a **clogged drain** to clear it (`1 AP`), click a **boat** then a water target to override (`1 AP`), or click a **dry/shallow urban tile** to place a sandbag dike (`1 AP`). **Right-Click** cancels selection.
   - Explicit tool buttons (`[1] Dike`, `[2] Drain`, `[3] Redirect`) with SVG icons + live hover action preview under the map.
   - Zero-AP map layers (`[M]` ML `T+3` Heatmap, `[L]` AI Routes, `[E]` Elevation) + bilingual `FR / EN` toggle + `F11` Fullscreen.
3. **Phase 3 — Real-Time Auto-Flood & Resolution (`SPACE` / `[P]` Pause)**:
   - A visible **6.5-second countdown bar** automatically triggers the next flood surge & boat movement so the flood evolves continuously under real pressure.
   - Press **`[P]`** (or click **`PAUSE`**) anytime to freeze the flood timer while inspecting AI explanations or presenting to the jury.

---

## 3. Game Progression (3 Douala Districts + AI Lab)

### Economy & Scoring
- **`+100 CR`** per standard resident delivered to a shelter dock.
- **`+200 CR`** per vulnerable resident evacuated from a clinic.
- **`+300 CR`** district completion bonus when survival rate meets the target threshold.

### Between-Level Shop ("Crisis Center — AI Lab")

| Category | Upgrade | Cost | Concrete Effect |
| :--- | :--- | :---: | :--- |
| **AI Model** | **Tier 1 — Risk-Weighted A\* Planner** | 600 CR | Avoids deep-water `2 MP` currents, ranks by turns before lethal 85% flood, explains urgency. |
| **AI Model** | **Tier 2 — Predictive ML + Multi-Agent** | 1,200 CR | `scikit-learn` `T+3` risk heatmap, Hungarian multi-boat deconfliction, and AI Field Tips. |
| **Fleet** | **+1 Rescue Boat** (up to 3) | 500 CR | Adds an extra unit on the canals; pairs directly with Tier 2 multi-boat coordination. |
| **Fleet** | **Boat Capacity +2** (up to 8) | 400 CR | Increases seats from 4 → 6 → 8 per boat (fewer trips to shelters). |
| **Field Ops** | **Response Crew (+1 AP)** (up to 5) | 500 CR | Grants additional dikes/drain clears/overrides every turn. |

### The 3 Douala Districts (`16×11` Panoramic JSON Maps — S1 & S3)
1. **Level 1 — Makepe / Bepanda *(Seasonal Heavy Rain)***: 15 turns, 18 residents, 1 clinic, 2 clogged drains, target `>= 65%`.
2. **Level 2 — Ndogpassi / Mabanda *(Flash Storm + Clogged Drains)***: 18 turns, 24 residents, 2 clinics, 4 clogged drains triggering fast lethal pockets, target `>= 70%`.
3. **Level 3 — Bonabéri / Wouri Estuary *(Wouri High Tide + Extreme Storm)***: 20 turns, 30 residents, 3 clinics, 4 clogged drains + strong northward estuary tidal surge, target `>= 75%`.

---

## 4. Quantitative M3 Benchmark Results

Autonomous evaluation across **12 weather seeds × 3 Douala districts** (2 rescue boats, water-only navigation, no human interventions; ML `RandomForestRegressor` out-of-sample **`R² = 0.9978`**):

| Model | Avg Survival % | Lvl 1 (Makepe) | Lvl 2 (Ndogpassi) | Lvl 3 (Bonabéri) | Win Rate | Avg Credits |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: |
| Random Baseline | 42.2% | 57.0% | 37.8% | 31.9% | 8.3% | 1,300 |
| Tier 0: Greedy Baseline | 64.2% | 88.9% | 56.9% | 46.7% | 33.3% | 1,956 |
| Tier 1: Risk-Weighted A\* | 71.3% | 94.5% | 70.1% | 49.4% | 63.9% | 2,408 |
| **Tier 2: Predictive ML + Multi-Agent** | **71.6%** | **88.9%** | **75.0%** | **50.9%** | **66.7%** | **2,508** |

> **Key Reflection**: Tier 2 doubles the autonomous win rate over the Greedy Baseline (`66.7%` vs `33.3%`) and gains `+18.1` survival points on Ndogpassi's clogged-drain flash floods. At the same time, autonomous boats alone still cap around `~51%` on Bonabéri's extreme tide—demonstrating why **human-in-the-loop urban infrastructure defense** (clearing drains & building dikes guided by AI tips) is essential in real resilient cities.

---

## 5. Implemented Project Structure

```text
Gradient-Ascent/
├── main.py                              # Application entry point
├── requirements.txt                     # Python dependencies
├── GAME_DESIGN.md / GAME_DESIGN_FR.md   # Bilingual design docs & Concept Card
├── assets/
│   ├── LICENSES.md                      # Complete CC0 & AI-tool reuse registry
│   ├── audio/                           # 4 CC0 music loops, rain loop, 11 Kenney SFX
│   ├── images/
│   │   ├── menu_bg_douala.png           # Stylized Douala / Wouri Bridge menu art
│   │   └── boat_badges/                 # 7 supersampled PNG boat counter badges & seat pips
│   └── svg/                             # 19 custom SVG vector tiles & tactical entities
├── tools/
│   ├── build_svg_assets.py              # Reproducible SVG tileset generator (S4)
│   └── build_boat_badges.py             # Reproducible PNG boat badge generator (S4)
├── tests/
│   ├── test_core.py                     # Core hydrology, water-nav, lethal & AI unit tests
│   └── test_ui_smoke.py                 # 5-screen Pygame UI, FR/EN & auto-flood tests
└── wouri_shield/
    ├── i18n.py                          # Full EN / FR localization dictionary
    ├── config/
    │   ├── settings.json                # Tunable physics, economy & upgrade config (S3)
    │   └── levels/                      # 3 Douala 16x11 district JSON maps (S1, S3)
    ├── core/
    │   ├── entities.py                  # Tile, Boat, AIPlan, FieldTip, CampaignState
    │   ├── grid.py                      # FloodGrid hydrology, canals, water-nav & casualties
    │   └── game_state.py                # Turn resolution, player actions, scoring & logs
    ├── ai/
    │   ├── base.py                      # BaseAI interface, water-only BFS & Risk-A*
    │   ├── baseline.py                  # RandomBaselineAI + Tier 0 GreedyBaselineAI
    │   ├── risk_planner.py              # Tier 1 RiskAStarPlannerAI
    │   ├── ml_coordinator.py            # Tier 2 RandomForest T+3 predictor + Hungarian MA
    │   └── factory.py                   # AI tier factory
    ├── eval/
    │   ├── benchmark.py                 # Automated M3 multi-seed evaluation harness
    │   └── benchmark_results.json       # Cached M3 results displayed in-game
    └── ui/
        ├── app.py                       # 5-screen Pygame app (16x11 map, Smart Click, F11)
        ├── assets.py                    # Cached SVG/PNG asset loader
        ├── audio.py                     # Music, rain ambiance & SFX manager
        └── water_fx.py                  # 60-FPS waves, shoreline foam, wakes & rain FX
```
