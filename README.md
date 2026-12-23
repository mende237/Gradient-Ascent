# Wouri Shield — Douala Flood Rescue

> **Wouri Shield** is a bilingual (**EN / FR**) 2D tactical strategy game addressing **recurring urban flash floods, clogged stormwater drainage canals, and Wouri estuary tidal surges in Douala, Cameroon**, where players coordinate rescue boats and flood defenses while unlocking progressively smarter AI models.

- **Repository**: [https://github.com/mende237/Gradient-Ascent](https://github.com/mende237/Gradient-Ascent)
- **Team**: **Gradient Ascent** — Dimitri Tchaheu Tchaheu & Ngongbi Laison Chiabi

![Wouri Shield Live Gameplay — Ndogpassi Tier 2 Predictive ML](docs/screenshots/03_gameplay_ml.png)

---

## Screenshots

| Main Menu (Douala & Wouri Bridge) | District Select (3 Live 16×11 Maps) |
| :---: | :---: |
| ![Main Menu](docs/screenshots/01_menu.png) | ![District Select](docs/screenshots/02_districts.png) |
| **AI Lab Shop (Tier 0 → Tier 1 → Tier 2)** | **In-Game AI vs. Baseline Benchmark** |
| ![AI Lab Shop](docs/screenshots/04_ai_lab.png) | ![AI Benchmark](docs/screenshots/05_eval.png) |

---

## Setup and Controls

### Prerequisites & Installation
- **Python 3.10+** (tested on Python 3.12 with `pygame 2.6.1`)
- Clone the repository and install dependencies:
  ```bash
  git clone https://github.com/mende237/Gradient-Ascent.git
  cd Gradient-Ascent
  pip install -r requirements.txt
  ```

### Start & Verification Commands
```bash
# Play the game (trains & caches the ML flood predictor automatically on first run in ~2s)
python main.py

# Launch directly in Live Demo Mode (all AI tiers T0/T1/T2, 3 boats, 8 seats & 5 AP unlocked)
python main.py --demo
# Optional: jump straight into District 2 (Ndogpassi) with everything unlocked
python main.py --demo --level 2

# Run all 14 automated unit & UI smoke tests
python -m unittest discover -s tests -v

# Re-run the autonomous multi-seed AI vs. Baseline evaluation benchmark
python -m wouri_shield.eval.benchmark
```

### Controls

| Input | Action |
| :--- | :--- |
| **Left Click (Smart Click — default)** | Click a **clogged red drain** to clear it (`1 AP`), click a **rescue boat** then a navigable water tile to redirect it (`1 AP`), or click a **dry/shallow urban tile** to build a sandbag dike (`1 AP`). |
| **Right Click** | Cancel selected boat or return to Smart Click mode. |
| **Mouse Hover** | Displays a floating object-name card (Clinic, Shelter, Drain, Boat, Canal, Estuary) with water depth tier, `T+3` ML risk, and click action hint. |
| **`S` / `1` / `2` / `3`** | Select tool explicitly: Smart Click / Sandbag Dike / Clear Drain / Redirect Boat. |
| **`SPACE`** | Execute AI plan & advance flood immediately (resets auto-flood timer). |
| **`P`** | **Pause / Resume** the `6.5s` real-time auto-flood countdown timer. |
| **`M` / `L` / `W` / `E`** | Toggle map overlays (`0 AP`): ML `T+3` Risk Heatmap / AI Routes / Water Depth `%` / Elevation. |
| **`T0 / T1 / T2` pills** | Switch live between unlocked AI tiers mid-turn to compare decisions directly. |
| **`FR / EN` · `AUDIO` · `F11`** | Live language toggle, audio mute/unmute, and fullscreen toggle (`ESC` returns to menu, `R` restarts level). |

---

## Architecture

![Wouri Shield System Architecture](docs/architecture.png)

```mermaid
flowchart LR
    CFG["config/ + assets/\n(JSON levels, settings, SVGs, CC0 audio)"]
    UI["ui/ + i18n.py\n(Pygame 5-screen HUD, 60 FPS WaterFX, Audio)"]
    CORE["core/\n(FloodGrid 16x11, GameState, Entities)"]
    AI["ai/\n(Greedy BFS, Risk A*, RandomForest T+3 + Hungarian MA)"]
    EVAL["eval/ + tests/\n(Multi-seed Benchmark & 14 unittest checks)"]

    CFG --> UI
    CFG --> CORE
    UI <-->|"Player actions / State & FX"| CORE
    CORE <-->|"Grid & Boats / AIPlan + Heatmap"| AI
    CORE --> EVAL
    AI --> EVAL
```

### Module Breakdown (One Line per Module)
- `main.py` — Application entry point launching the Pygame window.
- `wouri_shield/config/settings.json` — Tunable flood physics thresholds (`18%` boat nav, `62%` deep current, `85%` lethal drowning), scoring, AP, and upgrade prices separated from code.
- `wouri_shield/config/levels/*.json` — Three 16×11 Douala district maps (*Makepe/Bepanda*, *Ndogpassi/Mabanda*, *Bonabéri/Wouri Estuary*) with canals, clinics, shelters, and clogged drains.
- `wouri_shield/core/entities.py` — Dataclasses for `Tile`, `Boat`, `BoatPlan`, `AIPlan`, `FieldTip`, `CampaignState`, and `LevelSummary`.
- `wouri_shield/core/grid.py` — Deterministic 16×11 hydrological simulation (rainfall, Wouri tidal surge, downhill flow, dikes, clogged vs. cleared drains, strict water-only boat navigation, and lethal casualties).
- `wouri_shield/core/game_state.py` — Turn execution loop, player field actions, curb boarding & shelter docking, credit economy, and session logging (`logs/session.log`).
- `wouri_shield/ai/base.py` — Shared `BaseAI` interface plus strictly water-navigable BFS and Risk-Weighted A\* pathfinding primitives.
- `wouri_shield/ai/baseline.py` — `RandomBaselineAI` (benchmark lower bound) and starter **Tier 0 `GreedyBaselineAI`**.
- `wouri_shield/ai/risk_planner.py` — Unlockable **Tier 1 `RiskAStarPlannerAI`** avoiding deep `2 MP` currents and ranking targets by analytical turns-to-submersion.
- `wouri_shield/ai/ml_coordinator.py` — Unlockable **Tier 2 `PredictiveMLCoordinatorAI`** combining a `scikit-learn` `RandomForestRegressor` (`T+3` flood predictor), Hungarian multi-boat assignment (`scipy`), and an ML-simulated Field Action Tip.
- `wouri_shield/ai/factory.py` — Clean factory instantiating any AI tier by ID.
- `wouri_shield/ui/app.py` — Interactive 5-screen Pygame application (Main Menu, District Select with live mini-maps, 16×11 Gameplay HUD, AI Lab Shop, Debrief & Benchmark screen).
- `wouri_shield/ui/water_fx.py` — 60-FPS procedural visual engine (4-tier water shading, physical building submersion waterlines, waves, foam, boat wakes/gliding, rain, and casualty shockwave/popup FX).
- `wouri_shield/ui/assets.py` & `audio.py` — Cached SVG/PNG asset loader and CC0 music/rain/SFX audio manager.
- `wouri_shield/i18n.py` — Complete live bilingual (**EN / FR**) localization dictionary.
- `wouri_shield/eval/benchmark.py` — Headless multi-seed autonomous evaluation comparing all 4 AI models across all 3 Douala maps.
- `tests/test_core.py` & `tests/test_ui_smoke.py` — 14 automated `unittest` checks covering flood physics, water-only navigation, lethal threshold, ML predictor accuracy, Demo Mode, and all UI screens.
- `tools/build_*.py` — Reproducible scripts generating the 21 SVG tiles/icons, 4× supersampled PNG Shelter & boat badges, custom casualty SFX, and the architecture diagram.

---

## AI Component

> For the complete technical specification of all AI models, hydrological equations, the 13 spatial-hydrological features (with measured feature importances), training dataset statistics, and benchmark diagnostics, see **[`docs/AI_MODELS.md`](docs/AI_MODELS.md)** (*Version française : [`docs/AI_MODELS_FR.md`](docs/AI_MODELS_FR.md)*).

### Techniques & Progression Design
Instead of fixed `if-else` rules, **AI progression is a core gameplay mechanic**: players start with a weak greedy model and spend earned **Resilience Credits** in the AI Lab to unlock stronger planning and ML models:

1. **Tier 0 — Greedy Baseline (`GreedyBaselineAI`)**: Unweighted water-only BFS toward the closest resident tile by Manhattan distance. Ignores flood velocity, deep-water `2 MP` delays, vulnerability bonuses, and multi-boat overlap.
2. **Tier 1 — Risk-Weighted A\* Planner (`RiskAStarPlannerAI`)**: Runs A\* over actual movement costs (`1 MP` shallow/canal vs. `2 MP` deep water `>= 62%`) and prioritizes reachable residents by `(residents × vulnerability / estimated turns until 85% lethal flood)`.
3. **Tier 2 — Predictive ML + Multi-Agent Coordinator (`PredictiveMLCoordinatorAI`)**:
   - **Predictive Model (`FloodRiskPredictor`)**: A `scikit-learn` `RandomForestRegressor` (28 trees, max depth 11) trained on simulated Douala flood trajectories across randomized drain/dike interventions. It extracts **13 spatial-hydrological features** per tile (`elevation`, `water`, `rain_rate`, `tide_now`, `tide_t+2`, `dist_to_shore`, `is_clogged`, `is_clear`, `near_clogged`, `near_clear`, `has_dike`, `neighbor_mean_water`, `neighbor_max_water`) to forecast water depth **`T+3` turns ahead** (out-of-sample **`R² = 0.9978`**).
   - **Multi-Agent Coordination**: Solves optimal non-overlapping boat-to-target assignment via the **Hungarian Algorithm** (`scipy.optimize.linear_sum_assignment`), eliminating duplicate dispatches.
   - **Explainability & Field Advisory**: Displays per-boat urgency reasoning, the `11×16` `T+3` risk heatmap, and counterfactual ML simulations recommending the single highest-impact clogged drain to clear or dike tile to fortify.

### Interface & Input / Output
- **Interface**: `BaseAI.plan_turn(state: GameState) -> AIPlan`
- **Input**: Live `GameState` (`16×11` `FloodGrid` topography/water/drains/dikes/tides, `Boat` fleet positions/capacities, remaining `residents`, remaining `turns`).
- **Output**: `AIPlan` containing per-boat `BoatPlan` (water-only path, target coord, urgency `0–100`, bilingual explanation string), optional `11×16` `risk_heatmap_t3`, and optional `FieldTip` advisory.
- **Why this choice**: Combines interpretable heuristic search (A\*), supervised machine learning (Random Forest), and combinatorial optimization (Hungarian assignment) so players **feel and see** how prediction and coordination save lives under real flood constraints.

---

## Evaluation

### Methodology
- **Baselines**: `RandomBaselineAI` (random water-navigable target/walk) and `Tier 0 GreedyBaselineAI` (nearest water-reachable target).
- **Protocol**: Automated headless runs via `python -m wouri_shield.eval.benchmark` across **12 storm seeds × 3 Douala maps = 36 episodes per model** (2 rescue boats, strict water-only navigation `>= 18%`, lethal submersion at `>= 85%`, zero human field actions).
- **Metrics**: Average resident survival rate (`%`), per-district survival (`%`), mission win rate (`%` meeting district target), and average Resilience Credits earned.

### Quantitative Results (`ML Predictor R² = 0.9978`)

![Autonomous AI Benchmark Comparison](docs/screenshots/benchmark_chart.png)

| Model | Avg Survival % | Lvl 1 (Makepe) | Lvl 2 (Ndogpassi) | Lvl 3 (Bonabéri) | Win Rate % | Avg Credits |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: |
| Random Baseline | 42.2% | 57.0% | 37.8% | 31.9% | 8.3% | 1,300 |
| Tier 0: Greedy Baseline | 64.2% | 88.9% | 56.9% | 46.7% | 33.3% | 1,956 |
| Tier 1: Risk-Weighted A\* | 71.3% | **94.5%** | 70.1% | 49.4% | 63.9% | 2,408 |
| **Tier 2: Predictive ML + Multi-Agent** | **71.6%** | 88.9% | **75.0%** | **50.9%** | **66.7%** | **2,508** |

### Key Observations
- **Doubled Win Rate**: Tier 2 doubles the autonomous win rate over the Greedy Baseline (`66.7%` vs. `33.3%`) and improves average Resilience Credits by **`+552 CR`** (`+28%`).
- **Biggest Gain Under Flash-Flood Complexity**: On Level 2 (*Ndogpassi / Mabanda*, 4 clogged drains causing asymmetric flash floods), Tier 2 saves **`+18.1` percentage points** more lives than Greedy (`75.0%` vs. `56.9%`).
- **Human-in-the-Loop Necessity**: On Level 3 (*Bonabéri*, extreme Wouri tide + 4 clogged drains), autonomous boats alone top out at `50.9%` because water rises faster than boats alone can row—demonstrating why **human infrastructure intervention** (clearing drains & building dikes guided by AI tips) is essential to reach the `>= 75%` target.

---

## Team and Roles — Gradient Ascent

- **Dimitri Tchaheu Tchaheu** — Core flood hydrology & game loop (`core/`), Douala 16×11 district JSON design (`config/`), SVG/PNG/SFX asset generators (`tools/`), 60-FPS water & casualty visual FX, bilingual Pygame UI & audio integration (`ui/`, `i18n.py`).
- **Ngongbi Laison Chiabi** — AI architecture (`ai/`: Random & Greedy baselines, Risk-Weighted A\* planner, `scikit-learn` `T+3` flood predictor, Hungarian multi-boat coordinator, explainable Field Tips), multi-seed evaluation harness (`eval/`), automated unit/smoke tests (`tests/`), and documentation/evaluation analysis.

---

## Reuse, Licences & AI Tools

### Python Libraries
| Library | Purpose | Licence |
| :--- | :--- | :--- |
| `pygame` (>=2.6) | 2D rendering, native SVG loading, input & audio mixer | LGPL-2.1 |
| `numpy` | Feature extraction & SFX synthesis | BSD-3-Clause |
| `scikit-learn` | `RandomForestRegressor` `T+3` flood risk predictor | BSD-3-Clause |
| `scipy` | `linear_sum_assignment` (Hungarian multi-boat coordinator) | BSD-3-Clause |
| `joblib` | Fast model serialization / caching | BSD-3-Clause |
| `pillow` | Supersampled PNG asset & architecture diagram generation | MIT-CMU |
| `unittest` (stdlib) | Automated unit & headless UI smoke test suite | PSF-2.0 |

### Third-Party & Project Assets (Full Registry in [`assets/LICENSES.md`](assets/LICENSES.md))
- **Kenney — Interface Sounds** (WAV mirror via Calinou): 11 UI & gameplay SFX — **CC0 1.0 Universal**.
- **OpenGameArt CC0 Audio**: *Mysterious Ambience (song21)* by Yword, *Nature Comes* by Arthur, *Loading Screen Loop* by qubodup, *Underwater Theme* by Cleyton RX / 2DPIXX, and *Rain on Window Loop* by alxl — **CC0 1.0 Universal**.
- **Original Project Assets**: 21 custom SVG tiles/entities (`tools/build_svg_assets.py`), supersampled Shelter PNG (`tools/build_shelter_sprite.py`), 7 PNG boat counter badges (`tools/build_boat_badges.py`), and `casualty.wav` (`tools/build_casualty_sfx.py`) — created by Team Gradient Ascent.

### AI Tools Declaration
- **Antigravity / Gemini AI Coding Assistant**: Used during the jam to accelerate scaffolding, Python implementation, debugging, refactoring, and test authoring. All game mechanics, hydrology equations, AI algorithms, and tests were reviewed and verified by the team.
- **AI Image Generation**: Used exclusively to create the atmospheric Main Menu hero background (`assets/images/menu_bg_douala.png`, depicting Douala & the Wouri Bridge). It is strictly cosmetic and is **not** part of the gameplay AI component.

---

## Limits, Risks, Next Steps & Extensions

### Limits
- **Simplified Hydrology**: Our 16×11 grid approximates rainfall runoff, drain clogs, and Wouri tides via discrete surface-head transfer rather than full 2D shallow-water (Saint-Venant) hydrodynamic equations or subsurface storm-sewer modeling.
- **Synthetic Training Distribution**: The Tier 2 `RandomForestRegressor` is trained on rollouts from our own simulator rather than historical Cameroon National Meteorology (DMN) rainfall logs and Douala elevation LiDAR/DEM datasets.
- **Single-Session Local Play**: Campaign state resets on exit (no persistent save file or multiplayer sync yet).

### Risks & Ethical Trade-offs
- **Triage Weighting Bias**: Giving `2×` credit weight and higher AI urgency to vulnerable clinics can cause autonomous agents to leave smaller, isolated residential homes until late in the storm—a real-world disaster-triage ethical dilemma highlighted explicitly in our explainability panel.
- **Over-Reliance on Imperfect Predictions**: Unmodeled sudden blockages or rapid storm shifts can invalidate static plans; our *Human-in-the-loop* **Override (`1 AP`)** and transparent explanations keep the human coordinator accountable.

### Next Steps & Extensions to Other Systems
- **Real Douala Geospatial & Weather Feeds**: Import real OpenStreetMap roads/drainage lines (Tongo Bassa, Mboppi, Makepe Missoke) and live rainfall forecasts via the Open-Meteo API.
- **External Alerting Interface (Telegram / Webhook Bot)**: Expose an event hook from `GameState` / `FloodRiskPredictor` to send real-time `T+3` district flood warnings and evacuation priorities to a Telegram civil-protection channel.
- **Cooperative Multiplayer Server**: Split roles over WebSockets (FastAPI/uvicorn) so one player manages Douala's drainage infrastructure while another supervises the rescue fleet.
