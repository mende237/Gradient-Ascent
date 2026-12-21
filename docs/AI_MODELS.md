# Wouri Shield — Complete Technical Guide to AI Models, Data & Evaluation

> *French version: [`docs/AI_MODELS_FR.md`](AI_MODELS_FR.md)*  
> **Project**: *Wouri Shield — Douala Flood Rescue*  
> **Team**: **Gradient Ascent** — Dimitri Tchaheu Tchaheu & Ngongbi Laison Chiabi  
> **Scope**: Complete technical specification of the hydrological environment, training datasets, feature engineering, pathfinding algorithms, machine learning model, multi-agent optimization, explainability layer, and evaluation methodology.

---

## Table of Contents
1. [Executive Overview & Progressive AI Design](#1-executive-overview--progressive-ai-design)
2. [Decision Environment & Hydrological Physics](#2-decision-environment--hydrological-physics)
3. [Shared AI Interface & Water-Only Navigation Primitives](#3-shared-ai-interface--water-only-navigation-primitives)
4. [Model-by-Model Technical Specification](#4-model-by-model-technical-specification)
   - [4.1 Random Baseline (`RandomBaselineAI`, Tier -1)](#41-random-baseline-randombaselineai-tier--1)
   - [4.2 Tier 0 — Greedy Baseline (`GreedyBaselineAI`)](#42-tier-0--greedy-baseline-greedybaselineai)
   - [4.3 Tier 1 — Risk-Weighted A\* Planner (`RiskAStarPlannerAI`)](#43-tier-1--risk-weighted-a-planner-riskastarplannerai)
   - [4.4 Tier 2 — Predictive ML + Multi-Agent Coordinator (`PredictiveMLCoordinatorAI`)](#44-tier-2--predictive-ml--multi-agent-coordinator-predictivemlcoordinatorai)
5. [Training Data, Feature Engineering & ML Model Analysis](#5-training-data-feature-engineering--ml-model-analysis)
   - [5.1 Input Datasets (Douala District Maps & Physics Parameters)](#51-input-datasets-douala-district-maps--physics-parameters)
   - [5.2 Synthetic Trajectory Generation & Data Distribution](#52-synthetic-trajectory-generation--data-distribution)
   - [5.3 The 13 Spatial-Hydrological Features & Empirical Importances](#53-the-13-spatial-hydrological-features--empirical-importances)
   - [5.4 Hyperparameters, Validation Error & Runtime Latency](#54-hyperparameters-validation-error--runtime-latency)
6. [Counterfactual Field Action Advisory & Explainable AI (XAI)](#6-counterfactual-field-action-advisory--explainable-ai-xai)
7. [Human-in-the-Loop Interaction & Turn Timing Semantics](#7-human-in-the-loop-interaction--turn-timing-semantics)
8. [Quantitative Evaluation & Behavioral Analysis](#8-quantitative-evaluation--behavioral-analysis)
9. [Runtime Engineering, Honest Limitations & Future Roadmap](#9-runtime-engineering-honest-limitations--future-roadmap)

---

## 1. Executive Overview & Progressive AI Design

In **Wouri Shield**, artificial intelligence is neither hidden behind black-box scripts nor limited to static `if-else` triggers. Instead, **AI progression is both a core game mechanic and a live pedagogical demonstration** of how algorithmic sophistication improves urban disaster response.

Players act as **Douala's Flood Emergency Coordinator** alongside an AI dispatch assistant. They begin the campaign with **Tier 0** (a myopic Greedy planner) and spend earned **Resilience Credits** in the **AI Lab** to unlock **Tier 1** (`600 CR`) and **Tier 2** (`1,200 CR`). Once unlocked, players can hot-swap between `T0`, `T1`, and `T2` mid-turn to visually compare planned boat routes, urgency scores, `T+3` risk heatmaps, and explanations in real time.

| Tier | Class & Module | AI Paradigm | Pathfinding | Multi-Boat Coordination | Flood Forecasting | Unlock Cost |
| :---: | :--- | :--- | :--- | :--- | :--- | :---: |
| **`-1`** | `RandomBaselineAI` (`ai/baseline.py`) | Stochastic lower bound (benchmark only) | Unweighted water BFS / random walk | None | None | N/A |
| **`0`** | `GreedyBaselineAI` (`ai/baseline.py`) | Heuristic myopic baseline | Unweighted water BFS (ignores `2 MP` currents) | None (boats can duplicate targets) | None | Starter (Free) |
| **`1`** | `RiskAStarPlannerAI` (`ai/risk_planner.py`) | Informed search + analytical risk heuristic | Risk-Weighted A\* (`1 MP` shallow vs `2 MP` deep) | None (independent greedy-by-score) | Analytical local fill-rate estimate | `600 CR` |
| **`2`** | `PredictiveMLCoordinatorAI` (`ai/ml_coordinator.py`) | Supervised ML + Combinatorial Optimization | Risk-Weighted A\* guided by ML `T+3` risk map | **Hungarian Algorithm** (`linear_sum_assignment`) + joint high-occupancy slots | **`RandomForestRegressor`** forecasting `T+3` water depth (`R² = 0.9978`) + Counterfactual Field Tip | `1,200 CR` |

```mermaid
flowchart TD
    GS["GameState (16x11 FloodGrid + Fleet + Turn)"] --> F["create_ai(tier)"]
    F --> T0["Tier 0: GreedyBaselineAI\n(Water BFS + Nearest Manhattan)"]
    F --> T1["Tier 1: RiskAStarPlannerAI\n(Risk A* + Analytical TTF Urgency)"]
    F --> T2["Tier 2: PredictiveMLCoordinatorAI"]
    T2 --> RF["FloodRiskPredictor\nRandomForestRegressor (13 features -> T+3 water)"]
    RF --> HM["11x16 T+3 Risk Heatmap"]
    RF --> CF["Counterfactual Simulator\n(Best Drain / Dike FieldTip)"]
    HM --> HUNG["Hungarian Multi-Boat Assignment\n(scipy linear_sum_assignment)"]
    T0 --> PLAN["AIPlan\n(BoatPlans + Explanations + Optional Heatmap & FieldTip)"]
    T1 --> PLAN
    HUNG --> PLAN
    CF --> PLAN
```

---

## 2. Decision Environment & Hydrological Physics

Every AI agent observes and plans over the exact same deterministic 2D urban flood simulation (`wouri_shield/core/grid.py`, configured via `wouri_shield/config/settings.json`).

### Spatial Grid & Terrain Types
- **Grid Dimensions**: `16 columns × 11 rows` (`176` tiles total).
- **Terrain Classes**:
  - `highground` (rows `0–1`): Elevated north terrain (`elevation ≈ 0.88–0.94`) that stays permanently dry (`water = 0.0`). Hosts dry **Emergency Shelters**.
  - `urban`, `park`, `road_h`, `road_v`, `road_cross`: Floodable city blocks sloping downward toward the southern Wouri estuary (`elevation ∈ [0.10, 0.76]`).
  - `canal`: Douala stormwater drainage canals (*marigots*) forming persistent navigable arteries (`water >= 0.36`, `elevation ∈ [0.10, 0.26]`).
  - `shoreline` (row `9`) & `estuary` (row `10`): Wouri River waterfront (`water >= 0.85` and `1.00`, respectively).

### Critical Water-Depth Thresholds
All navigation, movement penalties, and life-or-death rules depend on four tunable constants in `settings.json`:

| Parameter | Value | Gameplay & AI Consequence |
| :--- | :---: | :--- |
| `min_boat_water` | **`0.18` (`18%`)** | **Strict boat navigability threshold.** Boats **cannot** enter dry or puddle tiles (`< 18%`), except permanent canals/estuary. |
| `deep_water_threshold` | **`0.62` (`62%`)** | **Deep current slowdown.** Entering a tile with `water >= 62%` (or estuary) costs **`2 MP`** instead of `1 MP` (out of `4 MP/turn`). |
| `max_water_for_dike` | **`0.60` (`60%`)** | Sandbag dikes can only be built on dry/shallow non-canal urban tiles (`water <= 60%`). |
| `critical_water_level` | **`0.85` (`85%`)** | **Lethal submersion threshold.** Any non-shelter tile reaching `water >= 85%` at the end of a turn drowns all remaining residents on that tile permanently. |

### Hydrological Update Equations (`FloodGrid.step_flood`)

> **Intuition**: Picture Douala as a gently tilted basin sloping down from elevated northern hills (shelters) toward the Wouri River in the south. Every turn, tropical rain pours over the entire city, the rising river pushes water inland from the southern shoreline, **clogged storm drains act like blocked kitchen sinks** overflowing onto neighboring streets, **cleared drains act like open plugs** draining water away, **sandbag dikes act like temporary mini-walls** blocking 80% of incoming flow, and water naturally spills downhill from higher water surfaces to lower ones.

At the end of each turn `t`, water depth `w_{x,y}` updates across three physical phases:

1. **Stochastic Tropical Rain & Wouri Tidal Surge**:
   - **Rainfall Pulse**: `R_t = rain_rate × U(0.88, 1.16)` (seeded deterministic PRNG per episode for reproducible benchmarks).
   - **Elevation-Adjusted Accumulation**:
     $$\Delta_{\text{rain}}(x, y) = R_t \cdot (1.20 - 0.55 \cdot e_{x,y}) \cdot m_{\text{dike,rain}}$$
     where $m_{\text{dike,rain}} = 0.55$ if a sandbag dike is active, else $1.0$.
   - **Gaussian Wouri Estuary Tide Curve**:
     $$T(t) = \text{tide\_strength} \cdot \left(0.35 + 0.65 \cdot \exp\left(-\frac{(t - t_{\text{peak}})^2}{2 \cdot 4.5^2}\right)\right)$$
     For tiles within `dist_shore = max(0, shoreline_row - y) <= 3`:
     $$\Delta_{\text{tide}}(x, y) = T(t) \cdot 0.85^{\text{dist\_shore} - 1} \cdot \max(0.25, 1.0 - e_{x,y}) \cdot m_{\text{dike,inflow}}$$
     where $m_{\text{dike,inflow}} = 0.20$ with a dike, else $1.0$.
2. **Signature Douala Drain Mechanics**:
   - **Clogged Drain**: Adds `+0.10` water on itself and `+0.042` to each of its 4 orthogonal neighbors (reduced by `×0.20` on diked neighbors).
   - **Cleared Drain**: Removes `-0.22` water on itself and `-0.09` from each orthogonal neighbor every turn (plus an immediate `-0.24` / `-0.132` drop when cleared).
3. **Downhill Surface-Head Runoff**:
   - Surface hydraulic head is $H(x,y) = e_{x,y} + w_{x,y}$.
   - For any neighbor with $\Delta H = H(x,y) - H(x',y') > 0.04$:
     $$\text{transfer} = \min(0.25 \cdot w_{x,y},\; 0.25 \cdot 0.24 \cdot \Delta H) \cdot m_{\text{dike,inflow}}$$
     The recipient gains `transfer`; the non-estuary source loses `0.65 × transfer`.
4. **Clamping & Casualty Check**:
   - Urban tiles clamp to `[0.0, 1.2]`, canals to `[0.36, 1.15]`, high ground stays `0.0`, estuary stays `1.0`.
   - Active sandbag dikes decrement `dike_turns` (duration: `4` turns).
   - Any non-shelter tile with `residents > 0` and `water >= 0.85` converts `residents` into `casualties`.

---

## 3. Shared AI Interface & Water-Only Navigation Primitives

All AI models inherit from `BaseAI` (`wouri_shield/ai/base.py`) and implement one uniform contract:

```python
class BaseAI(ABC):
    tier: int
    name_en: str
    name_fr: str

    @abstractmethod
    def plan_turn(self, state: GameState) -> AIPlan:
        """Compute water-navigable boat routes, explanations, and optional heatmap."""
```

### Input & Output Contract
- **Input (`GameState`)**: Complete observable world state — the `16×11` `FloodGrid` (tile elevations, water levels, drains, dikes, buildings, resident counts, vulnerability flags, turn counter, tide parameters), the `Boat` fleet (positions, passenger loads, capacities, `moves_per_turn = 4`, any active `override_target`), and remaining turns.
- **Output (`AIPlan`)**:
  - `boat_plans: Dict[int, BoatPlan]` — For each boat: `target`, full water-navigable `path`, `urgency_score ∈ [0, 100]`, `action_type` (`rescue | shelter | override | idle`), and bilingual explanations (`reason_en`, `reason_fr`).
  - `risk_heatmap_t3: Optional[List[List[float]]]` — `11×16` predicted `T+3` water depth grid (populated by Tier 2).
  - `field_tip: Optional[FieldTip]` — Highest-impact recommended human infrastructure action (`clear_drain | place_dike | none`) with estimated `%` risk reduction (populated by Tier 2).

### Strict Water-Only Access & Pathfinding Primitives (`wouri_shield/ai/base.py`)
1. **Curbside Rescue & Shelter Docking**:
   - **Intuition**: Real rescue boats float along flooded streets and canals—they cannot drive across dry asphalt or climb onto high-ground embankments. Instead, a boat pulls up right next to a dry shelter's edge to unload passengers, or along the flooded curb of a home to board stranded residents.
   - Because boats require `water >= 0.18` while high-ground shelters are always dry (`water = 0.0`) and some homes sit on the edge of a flooded canal, boats can board residents from their **current tile OR any orthogonally adjacent tile**, and unload passengers from any navigable water tile **orthogonally adjacent to a Shelter** (`grid.shelter_dock_tiles()`).
   - `best_water_path_to_tile(grid, start, target)` evaluates every valid access tile in `grid.rescue_access_tiles(tx, ty)` (the target tile itself if navigable plus its 4 navigable orthogonal neighbors) and returns the minimum-cost navigable route.
2. **Unweighted Water BFS (`bfs_shortest_path`)** — Used by Random & Tier 0:
   - **Intuition**: Breadth-First Search spreads outward ripple-by-ripple across flooded tiles, counting every street block as equal (`1` step). It finds the shortest path in *number of tiles*, but it is completely blind to water currents—just like a naive map app that ignores traffic jams and sends you straight into gridlock.
   - Standard FIFO queue over `grid.navigable_neighbors4(x, y)`. Minimizes tile hop count (`1` per edge), completely blind to `2 MP` deep-water current delays.
3. **Risk-Weighted A\* (`astar_risk_path`)** — Used by Tier 1 & Tier 2:
   - **Intuition**: Think of Risk-Weighted A\* as a **GPS with live traffic and flood warnings**. It uses Manhattan distance as a compass pointing toward the destination, prefers fast shallow canals (`1 MP`) over slow deep currents (`2 MP`), and uses a tiny tie-breaker (`+0.04 × risk`) so that between two equally fast routes, the boat smoothly chooses the safer channel without wasting time on unnecessary detours.
   - Priority queue minimizing $f(n) = g(n) + h(n)$ over navigable tiles only, where $h(n) = |x_n - x_g| + |y_n - y_g|$ (Manhattan distance, strictly admissible because every real step costs $\ge 1\text{ MP}$).
   - Edge transition cost:
     $$c(u \to v) = \text{movement\_cost}(v) + \begin{cases} 0.04 \cdot \text{risk\_map}[v] & \text{if Tier 2 risk map provided and } v \neq \text{goal} \\ 0 & \text{otherwise} \end{cases}$$
   - **Design insight**: The `0.04` risk tie-breaker steers Tier 2 boats onto safer channels among equally fast paths *without* causing wasteful detours around safe shortcuts. Once the path is reconstructed, `astar_risk_path` returns the **exact physical MP cost** $\sum_{v \in \text{path}[1:]} \text{movement\_cost}(v)$ so travel-time calculations are never distorted by tie-breaker weights.

---

## 4. Model-by-Model Technical Specification

### 4.1 Random Baseline (`RandomBaselineAI`, Tier -1)

> **Intuition**: Imagine a blindfolded dispatcher throwing darts at a map of Douala—half the time sending a boat toward a random flooded home or shelter, and half the time letting it drift randomly along canals. This gives us an honest scientific **"floor"**: if our smarter AIs beat it by a wide margin, we know they are genuinely making intelligent decisions rather than just getting lucky.

- **Role**: Pure lower-bound reference in the evaluation suite (never playable in campaign).
- **Behavior**:
  - With probability `0.55`, picks a uniformly random shelter dock (if full) or uniformly random occupied tile and computes an unweighted water BFS path.
  - Otherwise (or if no water path exists), executes a random walk of up to `moves_per_turn` steps across random navigable neighbors.
- **Purpose**: Proves that the rescue task is non-trivial under water-only constraints and quantifies how much structured search adds over random navigation (`42.2%` average survival, `8.3%` win rate).

---

### 4.2 Tier 0 — Greedy Baseline (`GreedyBaselineAI`)

> **Intuition**: Picture an impatient rookie dispatcher staring only at the distance ruler: *"Don't overthink it—just drive to whoever is closest right now!"* That simple rule works reasonably well when flooding is mild, but in a real crisis it makes three costly mistakes: it rescues safe houses right next door while a flooded clinic across the canal drowns, it plows straight through slow deep-water currents, and if you have two boats, both race to the exact same house.

- **Role**: Starter AI equipped at the beginning of the campaign; intentionally exposes the failure modes of myopic heuristics.
- **Decision Policy** (evaluated independently per boat):
  1. If the coordinator issued a manual `override_target`, route directly there via BFS.
  2. Enumerate all currently water-reachable occupied tiles via `best_water_path_to_tile(..., use_astar=False)`.
  3. If `boat.is_full` or (`boat.passengers > 0` and no resident tile is water-reachable), route via BFS to the nearest shelter dock.
  4. Otherwise, greedily pick the reachable tile minimizing:
     $$\arg\min_{\text{tile}} \big(\text{Manhattan}(\text{boat}, \text{tile}),\; -\text{residents}\big)$$
- **Deliberate Weaknesses (Why Players Want to Upgrade)**:
  - **Risk-blind**: Rescues nearby low-risk homes while distant clinics near clogged drains drown at `85%`.
  - **Current-blind**: Uses unweighted BFS, repeatedly sailing straight through `2 MP` deep-water zones (`>= 62%`) and losing half its speed.
  - **Uncoordinated**: With 2+ boats, both boats independently pick the same closest group, wasting entire turns on duplicate dispatches.

---

### 4.3 Tier 1 — Risk-Weighted A\* Planner (`RiskAStarPlannerAI`)

> **Intuition**: Think of Tier 1 as an **experienced field officer carrying a stopwatch and a flood gauge**. Instead of blindly heading for the nearest roof, it asks three practical questions for every group of residents: *(1) How many turns until the water here hits the lethal `85%` mark? (2) How fast can my boat get there if I steer around slow `2 MP` currents using A\*? (3) Can I actually arrive before they drown, and is this a high-priority clinic?* It only returns to shelter when full, done, or right before the storm clock runs out.

- **Role**: First unlockable AI (`600 CR`). Introduces **movement-cost-aware routing**, **end-of-storm shelter timing**, and **analytical submersion-urgency triage**.
- **Analytical Fill-Rate Estimator (`estimate_fill_rate`)**:
  - **Intuition**: Estimates how fast a single tile's water is rising *right now* by adding up the local faucet (rain + nearby tide + clogged drains) and subtracting local drainage (cleared drains + dikes), then dividing the remaining safety margin (`0.85 - water`) by that fill speed to get an approximate countdown in turns.
  Computes an analytical one-step water-rise estimate $\hat{r}(x,y)$ directly from local elevation, `rain_rate`, next-turn Wouri tide push (`dist_shore <= 3`), local & neighbor drain states, and active dike multipliers (clamped to $\ge 0.015$). From this, it derives **Estimated Turns to Lethal Submersion (TTF)**:
  $$\text{TTF}(x,y) = \min\!\left(20.0,\; \frac{\max(0,\; 0.85 - w_{x,y})}{\hat{r}(x,y)}\right)$$
- **Shelter Return Logic**:
  Returns to the lowest-MP shelter dock via A\* only when:
  - `boat.is_full`, **OR**
  - `boat.passengers > 0` and no residents remain on the map, **OR**
  - `boat.passengers > 0` and `sh_turns >= turns_left - 0.5` (guarantees onboard passengers are safely docked before the storm ends without wasteful premature trips).
- **Rescue Target Utility Function**:
  For every water-reachable occupied tile, let $\tau = \text{cost}_{\text{A*}} / \text{moves\_per\_turn}$ be travel turns and $\tau_{\text{flood}} = \max(0,\; \tau - 0.85)$ be the number of flood steps occurring before arrival (because boats move *before* `step_flood()`):
  - If $\text{TTF} < \tau_{\text{flood}}$ (likely drowned before arrival):
    $$U_{\text{T1}} = -30.0 + \text{pickable} - 2.0 \cdot \tau$$
  - Otherwise (savable):
    $$U_{\text{T1}} = \frac{\text{pickable} \cdot m_{\text{vuln}} \cdot m_{\text{imminent}} \cdot \left(1.2 + \frac{3.0}{\max(0.8,\; \text{TTF})}\right)}{0.60 + 0.65 \cdot \tau}$$
    where:
    - $\text{pickable} = \min(\text{residents}, \text{boat.free\_seats})$
    - $m_{\text{vuln}} = 1.35$ for vulnerable clinics, $1.0$ for standard houses
    - $m_{\text{imminent}} = 2.2$ if $\text{TTF} \le 3.5$, $1.4$ if $\text{TTF} \le 6.0$, else $1.0$
- **Remaining Limitation**:
  - Local analytical `estimate_fill_rate` **ignores nonlinear downhill runoff cascades** from uphill neighbors and multi-turn tidal peaks.
  - Still plans each boat independently (no multi-boat deconfliction).

---

### 4.4 Tier 2 — Predictive ML + Multi-Agent Coordinator (`PredictiveMLCoordinatorAI`)

> **Intuition**: Picture a **modern crisis-command center** combining a meteorologist with a fleet air-traffic controller. First, instead of guessing flood speed from local rules alone, a trained Machine Learning model looks 3 turns into the future across the entire city—capturing downhill water cascades and rising tides before they strike. Second, instead of letting boats pick targets selfishly and overlap, the coordinator views the whole fleet at once and splits assignments like a puzzle so every boat covers a distinct high-risk zone (or teams up deliberately when a clinic has more patients than one boat can carry).

- **Role**: Top unlockable AI (`1,200 CR`). Combines **supervised Machine Learning (`T+3` flood forecasting)**, **exact combinatorial multi-agent coordination (Hungarian Algorithm)**, and **counterfactual infrastructure advisory**.
- **Step-by-Step Execution in `plan_turn(state)`**:
  1. **ML `T+3` Flood Risk Forecast**: Extracts the `176 × 13` feature matrix for the current grid and runs `FloodRiskPredictor.predict_t3_water(grid)` to generate the full `11 × 16` `risk_heatmap_t3` (water depth `3` turns into the future, clamped to `[0.0, 1.2]` to preserve flood velocity above `100%`).
  2. **Counterfactual Field Action Advisory**: When enabled (always on during interactive play), runs `_compute_field_tip` (Section 6) to recommend the single highest-impact drain to clear or dike to place.
  3. **Fixed-Role Filtering**: Boats with manual `override_target` or mandatory shelter returns (`is_full`, map clear, or `sh_turns >= turns_left - 0.5`) are routed first via Risk-Weighted A\* using `risk_map`. Remaining boats enter `free_boats`.
  4. **Joint High-Occupancy Slot Construction**:
     - Every occupied tile creates one rescue candidate slot.
     - **Multi-boat joint clearing**: If a high-occupancy tile (e.g., a 4-resident clinic when remaining free seats are `< 4`) has `tile.residents > max(b.free_seats for b in free_boats)` and `len(free_boats) > 1`, a **second slot** is added so two boats can cooperatively evacuate it in one coordinated wave instead of leaving survivors behind.
     - If fewer candidate slots exist than free boats, idle standby slots are padded to form a valid assignment matrix.
  5. **ML-Driven Utility Matrix (`n_boats × n_cols`)**:
     For each boat $i$ and rescue slot $j$, compute water-only Risk-Weighted A\* path with `risk_map` (`travel_t = cost / moves_per_turn`) and derive ML-predicted flood velocity and turns-to-submersion:
     $$\hat{r}_{\text{ML}} = \max\!\left(0.02,\; \frac{\hat{w}_{t+3} - w_t}{3}\right), \qquad \text{TTF}_{\text{ML}} = \max\!\left(0.1,\; \frac{0.85 - w_t}{\hat{r}_{\text{ML}}}\right)$$
     With $\tau_{\text{flood}} = \max(0,\; \tau - 0.85)$:
     - If unreachable by water: $U_{i,j} = -10{,}000$.
     - If $\text{TTF}_{\text{ML}} < \tau_{\text{flood}} - 0.35$:
       $$U_{i,j} = -25.0 + \text{pickable} - 2.0 \cdot \tau$$
     - Otherwise:
       $$U_{i,j} = \frac{\text{pickable} \cdot m_{\text{vuln}} \cdot m_{\text{imminent,ML}} \cdot \left(1.2 + \frac{3.2}{\max(0.75,\; \text{TTF}_{\text{ML}})}\right)}{0.55 + 0.65 \cdot \tau}$$
       where $m_{\text{vuln}} = 1.40$ for clinics, and $m_{\text{imminent,ML}} = 2.4$ if $\hat{w}_{t+3} \ge 0.85$, $1.55$ if $\hat{w}_{t+3} \ge 0.663$ (`0.78 × 0.85`), else $1.0$.
  6. **Global Optimal Assignment via Hungarian Algorithm**:
     - **Intuition**: Suppose Boat #1 is great at reaching Clinic A (`score 90`) and okay at House B (`score 60`), while Boat #2 is great at Clinic A (`score 85`) but terrible at House B (`score 10`). If each boat acts independently, both pile onto Clinic A and House B is abandoned. The **Hungarian Algorithm** inspects the whole score table simultaneously and discovers the team-optimal pairing—sending Boat #2 to Clinic A (`85`) and Boat #1 to House B (`60`, total `145`)—saving *both* groups without duplication.
     Solves the maximum-weight bipartite matching problem in polynomial time $O(N^3)$ via `scipy.optimize.linear_sum_assignment(-util)`:
     $$\pi^* = \arg\max_{\pi} \sum_{i=1}^{|B_{\text{free}}|} U_{i,\pi(i)}$$
     Guarantees **zero duplicate boat dispatches** across distinct targets while globally maximizing total expected lives saved per turn across the entire fleet.

---

## 5. Training Data, Feature Engineering & ML Model Analysis

### 5.1 Input Datasets (Douala District Maps & Physics Parameters)
All gameplay scenarios and ML training trajectories are driven by clean JSON configuration datasets separated from code:
- **`wouri_shield/config/settings.json`**: Global physics thresholds, boat specs, economy, and upgrade pricing.
- **Three `16×11` Douala District Maps (`wouri_shield/config/levels/*.json`)**:

| Level | District | Storm Hazard Profile | Max Turns | Target Survival | Base `rain_rate` | `tide_strength` (Peak Turn) | Clogged / Clear Drains | Residents (Clinics) |
| :---: | :--- | :--- | :---: | :---: | :---: | :---: | :---: | :---: |
| **1** | **Makepe / Bepanda** | Seasonal Heavy Rain | `15` | `>= 65%` | `0.052` | `0.032` (`t=11`) | `2` / `1` | `18` (`1` clinic, `4` vuln) |
| **2** | **Ndogpassi / Mabanda** | Flash Storm + Clogged Drains | `18` | `>= 70%` | `0.062` | `0.052` (`t=13`) | `4` / `1` | `24` (`2` clinics, `8` vuln) |
| **3** | **Bonabéri / Wouri Estuary** | Wouri High Tide + Extreme Storm | `20` | `>= 75%` | `0.068` | `0.115` (`t=12`) | `4` / `2` | `30` (`3` clinics, `12` vuln) |

### 5.2 Synthetic Trajectory Generation & Data Distribution

> **Intuition**: To teach an AI how Douala floods *3 turns in advance*—and how human actions change that future—we let the simulator play out dozens of full storm "rehearsals" across all three districts while randomly clearing drains and building sandbag dikes along the way. At every turn, we take a snapshot of the city today (`X`), fast-forward 3 turns to see what actually happened (`y`), and record thousands of `(today -> 3 turns later)` training flashcards.

Because no public high-resolution street-level minute-by-minute flood-depth telemetry exists for Makepe, Ndogpassi, and Bonabéri during a live jam, `FloodRiskPredictor.train_and_cache()` generates a **domain-grounded synthetic hydrological dataset** directly from `FloodGrid`:

- **Sampling Protocol**:
  - Iterates over all **3 Douala districts** × **6 independent weather seeds** (`seeds 100..105`, distinct from the benchmark evaluation seeds `1000, 1017, ..., 1187` to prevent weather-sequence memorization).
  - For every simulation turn $t \in [0,\; \text{max\_turns} - 3)$:
    - At turns $t \in \{2, 5, 8\}$, applies **randomized player-like interventions** (`45%` probability of clearing a random clogged drain, `45%` probability of placing a sandbag dike on a valid tile) so the model learns *interventional dynamics* rather than only passive flooding.
    - Extracts the `176 × 13` spatial-hydrological feature matrix at turn $t$.
    - Clones the grid and rolls forward **`HORIZON_TURNS = 3`** steps via `future.step_flood()` to record the exact ground-truth target water depth $y = w_{x,y}(t + 3)$ for all 176 tiles.
- **Exact Dataset Dimensions**:
  - Horizons per seed: `(15 - 3) + (18 - 3) + (20 - 3) = 12 + 15 + 17 = 44` snapshots.
  - Total snapshots: `44 × 6 seeds = 264` grid states.
  - **Total Supervised Samples**: `264 × 176 tiles = 46,464` tile-step samples.
  - **Train / Validation Split** (`85% / 15%`, deterministic permutation with `np.random.default_rng(42)`):
    - **Training set**: **`39,494`** samples
    - **Held-out Validation set**: **`6,970`** samples
  - **Target Distribution**: $y \in [0.000,\; 1.200]$, mean $= 0.687$.
  - **Intervention Presence in Dataset**: `713` clogged-drain tile-steps (`1.53%`), `565` cleared-drain tile-steps (`1.22%`), `108` active sandbag-dike tile-steps (`0.23%`).

### 5.3 The 13 Spatial-Hydrological Features & Empirical Importances

> **Intuition**: Knowing a street's current water depth alone is not enough to predict whether it will drown in 3 turns. You also need to know whether it sits in a low bowl (`elevation`), whether it sits near the rising Wouri waterfront (`dist_shore`, `tide_now`, `tide_t2`), whether water is pooling right next door ready to spill over (`nb_mean_water`, `nb_max_water`), and whether local or neighboring drains are blocked, cleared, or walled off (`is_clogged`, `is_clear`, `near_clogged`, `near_clear`, `has_dike`). These 13 numbers give the ML model full local spatial awareness for every tile.

Each tile `(x, y)` at turn `t` is represented by a `float32` vector of **13 domain-engineered features** (`extract_grid_features` in `wouri_shield/ai/ml_coordinator.py`). Below are all 13 features alongside their **actual measured Gini feature importances** from the trained Random Forest:

| # | Feature Name | Formula / Definition | Range | Measured Importance | Hydrological Role |
| :-: | :--- | :--- | :---: | :---: | :--- |
| 1 | `water` | Current tile water depth $w_{x,y}(t)$ | `[0.0, 1.2]` | **`0.9722`** | Primary autoregressive state ($w_{t+3} = w_t + \Delta_{3}$) |
| 2 | `elevation` | Tile topographic elevation $e_{x,y}$ | `[0.0, 1.0]` | **`0.0078`** | Governs rainfall retention & downhill runoff basin |
| 3 | `dist_shore` | $\max(0,\; \text{shoreline\_row} - y)$ | `[0, 9]` | **`0.0059`** | Distance to Wouri tidal surge zone (`<= 3` tiles) |
| 4 | `is_clear` | `1.0` if `tile.drain == "clear"` else `0.0` | `{0, 1}` | **`0.0031`** | Active local stormwater evacuation (`-0.22/turn`) |
| 5 | `near_clear` | Count of 4-neighbors with `drain == "clear"` | `[0, 4]` | **`0.0031`** | Neighboring stormwater drainage suction (`-0.09/turn`) |
| 6 | `near_clogged` | Count of 4-neighbors with `drain == "clogged"` | `[0, 4]` | **`0.0016`** | Spillover flash-flood surge from nearby blocked drains |
| 7 | `is_clogged` | `1.0` if `tile.drain == "clogged"` else `0.0` | `{0, 1}` | **`0.0015`** | Direct blocked-drain surge epicenter (`+0.10/turn`) |
| 8 | `nb_mean_water` | Mean water depth across 4 orthogonal neighbors | `[0.0, 1.2]` | **`0.0013`** | Captures surrounding surface-head pressure |
| 9 | `nb_max_water` | Maximum water depth among 4 orthogonal neighbors | `[0.0, 1.2]` | **`0.0011`** | Detects adjacent flooded canals / surge fronts |
| 10 | `rain_rate` | District base storm rainfall intensity | `[0.052, 0.068]` | **`0.0010`** | Distinguishes seasonal rain vs. extreme storm |
| 11 | `tide_t2` | $\text{tide\_strength} \cdot \text{tide\_factor}(t + 3)$ | `[0.01, 0.12]` | **`0.0007`** | Forward-looking Wouri estuary tide peak at horizon |
| 12 | `tide_now` | $\text{tide\_strength} \cdot \text{tide\_factor}(t + 1)$ | `[0.01, 0.12]` | **`0.0006`** | Immediate next-turn Wouri tidal push |
| 13 | `has_dike` | `1.0` if `tile.dike_turns > 0` else `0.0` | `{0, 1}` | **`< 0.0001`** | Sandbag barrier flag (see Section 9 sparsity analysis) |

### 5.4 Hyperparameters, Validation Error & Runtime Latency

> **Intuition**: A **Random Forest** works like a committee of **28 independent hydrological experts** (decision trees). Each tree learns its own set of simple `if/then` thresholds from a slightly different subset of past storms (e.g., *"if water > 45% AND near a clogged drain AND close to the shoreline -> expect 89% in 3 turns"*). At prediction time, all 28 trees vote on each tile and we average their answers—canceling out individual noise and smoothly capturing nonlinear interactions between rain, drains, elevation, and tide in under 7 milliseconds.

- **Algorithm**: `sklearn.ensemble.RandomForestRegressor`
- **Hyperparameters**:
  - `n_estimators = 28` — Balanced ensemble size avoiding variance while ensuring fast real-time CPU inference.
  - `max_depth = 11` — Captures nonlinear multi-feature interactions (`elevation × tide × drain × neighbor water`) without overfitting individual weather noise pulses.
  - `min_samples_leaf = 3` — Smooths leaf predictions under the `±15%` stochastic rain jitter.
  - `random_state = 42` — 100% deterministic, reproducible training.
  - `n_jobs = 1` — Single-threaded execution avoids `joblib` threadpool dispatch overhead on tiny 176-row live inference matrices (**6× faster** than `n_jobs=-1` during gameplay and benchmarks).
- **Measured Validation Performance (on `6,970` held-out samples)**:
  - **Coefficient of Determination ($R^2$)**: **`0.9978`**
  - **Mean Absolute Error (MAE)**: **`0.0086`** (`< 0.9` percentage points on the `0–120%` water scale)
  - **Root Mean Squared Error (RMSE)**: **`0.0190`** (`1.9` percentage points)
  - **Max Absolute Error**: `0.3545` (rare boundary jumps when stochastic rain coincides with sudden drain transitions)
- **Runtime & Storage Footprint**:
  - **First-run training time**: `~2 seconds` on CPU; automatically serialized to `wouri_shield/ai/flood_predictor.joblib` (`~4.65 MB`, gitignored).
  - **Live inference latency**: **`~6.91 ms`** per full `16×11` grid (`176` tiles), allowing smooth 60-FPS rendering and multiple counterfactual evaluations per turn without perceptible UI lag.

---

## 6. Counterfactual Field Action Advisory & Explainable AI (XAI)

Tier 2 does not merely move boats—it acts as a **transparent decision-support co-pilot** for the human player:

1. **Counterfactual ML Field Action Tip (`_compute_field_tip`)**:
   - **Intuition**: Before the human player spends an Action Point, Tier 2 runs a **rapid "what-if" mental rehearsal**. It imagines unclogging each red drain one by one—and placing sandbags on the 3 most endangered occupied tiles—then asks the trained Random Forest: *"In 3 turns, how much total danger to residents disappears under each option?"* It then recommends the single action that shrinks predicted population risk the most.
   - Defines an occupied population-weighted risk objective over the current ML `T+3` risk map:
     $$R_{\text{pop}}(\hat{W}) = \sum_{t \in \text{occupied}} \hat{W}[t] \cdot \text{residents}(t) \cdot \begin{cases} 1.8 & \text{if } t \text{ is a vulnerable clinic} \\ 1.0 & \text{otherwise} \end{cases}$$
   - Simulates counterfactual candidate interventions on cloned grids:
     - **Every clogged drain** on the map (`sim.clear_drain(x, y)`), and
     - **Top-3 most endangered occupied tiles** eligible for a sandbag dike (`sim.place_dike(x, y)`).
   - Runs `predictor.predict_t3_water(sim)` on each candidate and computes the risk reduction $\Delta R = R_{\text{pop}}(\hat{W}_{\text{base}}) - R_{\text{pop}}(\hat{W}_{\text{sim}})$.
   - Recommends the single intervention maximizing $\Delta R$, displaying exact tile coordinates and estimated `%` risk reduction in the HUD (e.g., *"AI Tip: Clear clogged drain at (7, 6) to cut predicted flood risk by ~19%."*).
2. **Per-Boat Explainability Panel**:
   - Every tier emits bilingual (`EN / FR`) human-readable justifications per boat (`urgency_score`, target coordinates, resident count, clinic status, predicted `T+3` risk `%` or analytical turns to submersion, travel turns, and multi-boat deconfliction status).
3. **Interactive Visual Inspection (`0 AP`)**:
   - Players can toggle the **`[M]` ML `T+3` Risk Heatmap**, **`[L]` AI Planned Routes**, **`[W]` Water Depth `%`**, and **`[E]` Elevation** overlays, plus hover any tile for a live object card showing current water tier, ML `T+3` forecast, and recommended action.

---

## 7. Human-in-the-Loop Interaction & Turn Timing Semantics

A subtle domain detail that proved crucial during AI engineering is the **exact turn execution sequence** in `GameState.execute_turn()`:

1. **Phase 1 — Planning & Inspection**: The active AI produces an `AIPlan` for the current grid state.
2. **Phase 2 — Human Field Interventions (`3–5 AP`)**: The player can clear clogged drains (`1 AP`), build sandbag dikes (`1 AP`), or **Override** any boat's destination (`1 AP`). Every action immediately calls `state.refresh_ai_plan()`, so the AI dynamically re-optimizes around the player's choices in real time.
3. **Phase 3 — Boat Execution *BEFORE* Flood Step**: Boats sail up to `4 MP`, boarding curbside residents and unloading at shelter docks **before** `grid.step_flood()` advances rainfall, tide, and lethal drowning checks.
   - **Why this matters for AI math**: A boat whose path takes `1.0` turn arrives *before* the end-of-turn flood step (`0` flood steps elapsed prior to boarding, not `1`). Accounting for this via `flood_steps_before_arrival = max(0.0, travel_turns - 0.85)` prevents Tier 1 and Tier 2 from falsely abandoning savable critical clinics one turn too early.
4. **End-of-Storm Accounting**: Passengers already safely aboard a rescue boat when `turn == max_turns` count as rescued; residents still stranded on un-evacuated tiles do not earn evacuation credits.

---

## 8. Quantitative Evaluation & Behavioral Analysis

### Experimental Protocol (`wouri_shield/eval/benchmark.py`)

> **Intuition**: To prove fairly that each AI tier truly outperforms the previous one—without cherry-picking one lucky game—we run an automated **blind tournament** across 12 brand-new storm weather sequences never seen during ML training, on all 3 Douala maps, with identical boats and zero human help. Every model faces the exact same storms so differences in survival rate come purely from AI quality.

- **Command**: `python -m wouri_shield.eval.benchmark`
- **Setup**: **12 weather seeds** (`1000, 1017, ..., 1187`, completely disjoint from ML training seeds `100..105`) × **3 Douala districts** = **36 full autonomous episodes per model** (`144` total episodes).
- **Controlled Conditions**: Fleet of `2` rescue boats (`capacity = 4`, `4 MP/turn`), strict water-only navigation (`>= 18%`), lethal threshold `>= 85%`, **zero human field actions** (`use_ai_field_tip=False`) to isolate pure navigation, forecasting, and fleet coordination performance.

### Results (`wouri_shield/eval/benchmark_results.json`)

| Model | Avg Survival % | Lvl 1: Makepe | Lvl 2: Ndogpassi | Lvl 3: Bonabéri | Mission Win Rate % | Avg Credits |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: |
| **Random Baseline** | `42.2%` | `57.0%` | `37.8%` | `31.9%` | `8.3%` | `1,300` |
| **Tier 0: Greedy Baseline** | `64.2%` | `88.9%` | `56.9%` | `46.7%` | `33.3%` | `1,956` |
| **Tier 1: Risk-Weighted A\*** | `71.3%` | **`94.5%`** | `70.1%` | `49.4%` | `63.9%` | `2,408` |
| **Tier 2: Predictive ML + Multi-Agent** | **`71.6%`** | `88.9%` | **`75.0%`** | **`50.9%`** | **`66.7%`** | **`2,508`** |

### Diagnostic Interpretation of Each District
1. **Strict Monotonic Progression Overall**: Average survival rises cleanly across every tier (`42.2% < 64.2% < 71.3% < 71.6%`), mission win rate **doubles** from Tier 0 to Tier 2 (`33.3%` → **`66.7%`**), and average Resilience Credits increase by **`+552 CR` (`+28.2%`)**.
2. **Level 1 (*Makepe / Bepanda* — Simple Rain, 2 Drains)**: Why does Tier 1 (`94.5%`) slightly outperform Tier 2 (`88.9%`) on this easiest map? Because Makepe has mild rain (`0.052`) and only 18 residents—almost every group is easily savable. Tier 1's independent greedy-by-score routing occasionally allows two boats to converge quickly on the central clinic `(7, 7)` and clear nearby blocks faster, whereas Tier 2's strict Hungarian deconfliction forces one boat onto peripheral tiles earlier. This demonstrates a classic multi-agent trade-off: coordination shines most under **high complexity and resource scarcity**.
3. **Level 2 (*Ndogpassi / Mabanda* — 4 Clogged Drains, 2 Clinics)**: Here Tier 2 achieves a massive **`+18.1` percentage-point leap over Greedy** (`75.0%` vs `56.9%`) and **`+4.9` percentage points over Tier 1** (`75.0%` vs `70.1%`). The Random Forest predicts compounding runoff from the 4 clogged drains 3 turns ahead while the Hungarian assignment splits the two boats across separate flash-flood hotspots without duplicating trips.
4. **Level 3 (*Bonabéri / Wouri Estuary* — Extreme Tide + 3 Clinics)**: Tier 2 again achieves the highest autonomous score (`50.9%`), yet **no pure-boat AI reaches the `75%` victory threshold alone**. Physically, `tide_strength = 0.115` plus `4` clogged drains submerges waterfront blocks faster than 2 boats can complete round-trips. This quantitatively proves the game's core civic message: **AI dispatch optimization alone is insufficient against extreme urban flooding—human infrastructure action (unclogging drains & building dikes guided by AI alerts) is indispensable.**

---

## 9. Runtime Engineering, Honest Limitations & Future Roadmap

### Key Engineering Optimizations Implemented
- **Inference Acceleration (`6×` speedup)**: Switching `RandomForestRegressor` from `n_jobs=-1` to `n_jobs=1` with `n_estimators=28` eliminated multiprocessing overhead on small `176`-row live batches, dropping inference to `~6.9 ms`.
- **Headless Benchmark Toggle**: `PredictiveMLCoordinatorAI(compute_field_tip=False)` skips counterfactual drain/dike simulations when human actions are disabled during automated benchmarks, cutting 36-episode benchmark runtime dramatically without changing boat decisions.
- **Unclipped Forecast Velocity**: Allowing `predict_t3_water` to output up to `1.20` (instead of clipping at `1.0`) preserves differentiation between moderately rising (`0.85 → 0.98`) and catastrophically surging (`0.85 → 1.20`) tiles.

### Honest Limitations & Technical Self-Critique
1. **Autoregressive Dominance & `has_dike` Sparsity**:
   - As revealed by our empirical feature-importance audit (Section 5.3), `water` accounts for `97.22%` of split gain because predicting absolute $w_{t+3}$ is dominated by the baseline $w_t$, while `has_dike` occurs in only `108 / 46,464` (`0.23%`) rows and therefore receives `< 0.0001` importance.
   - **Practical effect**: The ML predictor accurately captures drain clearing (`is_clear` + `near_clear` = `0.0062`), elevation, shoreline tide, and neighbor runoff, but underestimates the protective impact of newly placed dikes inside counterfactual `_compute_field_tip` comparisons (favoring drain-clearing tips, which also happen to be stronger in Douala hydrology).
   - **Clean Next Improvement**: Train the Random Forest on **residual water change** $\Delta w = w_{t+3} - w_t$ (instead of absolute $w_{t+3}$) and oversample active-dike trajectories (`3–5×`) so dike attenuation receives accurate split importance.
2. **Myopic Single-Turn Fleet Assignment**:
   - The Hungarian algorithm optimizes *this turn's* boat-to-target matching, rather than full multi-turn vehicle routing with pickup-and-delivery sequences (VRP / MCTS / Deep RL).
3. **Synthetic Training Domain vs. Real Douala Hydrology**:
   - Training trajectories come from our simplified 2D surface-head simulator rather than calibrated Saint-Venant shallow-water solvers or historical Cameroon National Meteorology (DMN) rainfall logs.
4. **Ethical Triage Trade-off**:
   - Assigning a `1.35×` (Tier 1) / `1.40×` (Tier 2) urgency multiplier to vulnerable clinics saves higher-priority patients and doubles credits, but can defer smaller isolated residential homes during peak surge. Keeping this bias explicit in the Explainability panel—and giving the human coordinator a `1 AP` Override—keeps ethical accountability with the human operator.

### Roadmap Toward Real-World Douala Urban Resilience
- **Real Geospatial Data Ingestion**: Replace synthetic JSON districts with **OpenStreetMap** building footprints & drainage waterways (*Tongo Bassa*, *Mboppi*, *Makepe Missoke*), **SRTM / Copernicus 30m DEM** elevation rasters, and live rainfall APIs (**Open-Meteo** / DMN).
- **Residual & Spatio-Temporal Models**: Upgrade from tabular Random Forest to residual Gradient Boosted Trees (**LightGBM / XGBoost**) or a lightweight **Graph Neural Network (GNN) / ConvLSTM** to capture multi-hop drainage-network propagation across city blocks.
- **Multi-Step Planning**: Combine the `T+3` surrogate predictor with **Monte Carlo Tree Search (MCTS)** or **Multi-Agent Reinforcement Learning (MAPPO / QMIX)** for joint multi-turn pickup + shelter + drain scheduling.
