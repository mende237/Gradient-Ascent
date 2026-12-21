# Wouri Shield — Douala Flood Rescue (Game Design & Concept Card)

> A turn-based 2D strategy game about urban flood resilience in **Douala (Cameroon)**.  
> The player coordinates emergency response, manages flood-defense infrastructure, and **unlocks progressively stronger AI models** using their score to face increasingly extreme floods.

---

## 1. Concept Card (Hand-in at 10:00)

- **Team name / members**: **Gradient Ascent** — Dimitri Tchaheu Tchaheu, Ngongbi Laison Chiabi
- **Scenario**: **A) Flood Rescue** — adapted to the real-world context of **Douala (Cameroon)** (torrential seasonal rainfall, clogged storm drains, and rising tides from the Wouri estuary).
- **Game idea in one sentence**: A turn-based 2D tactical game where you coordinate flood rescue operations in Douala by combining field actions (sandbag dikes, drain clearing) with unlockable AI models that plan evacuations and predict rising floodwaters.
- **Goal of the player – how do you win or score?**: Evacuate as many residents as possible to high-ground shelters before the flood ends (15–20 turns per level). Each rescued resident earns **Resilience Credits** (with bonuses for vulnerable sites such as schools and clinics), which are spent between levels to unlock stronger AI models and field upgrades. You win by meeting the target survival rate (e.g., ≥ 70%) across all 3 districts.
- **AI component and why this technique**: Progression across **3 real AI model tiers** that pilot and plan rescue boats:
  1. **Tier 0 (Greedy Baseline)**: Targets the nearest group without anticipating flood propagation.
  2. **Tier 1 (Risk-Weighted A\* Planner)**: Computes safe paths avoiding deep currents and prioritizes targets by `(residents / turns until submersion)`.
  3. **Tier 2 (Predictive ML + Multi-Agent Coordinator)**: A lightweight ML model (`scikit-learn` regression trained on flood simulations) predicts a `T+3` flood risk heatmap (rain + estuary tide + clogged drains) and coordinates multiple boats without overlap, while explaining its decisions on screen (**S2**).
- **Baseline you will compare against**: **Random** agent + **Tier 0 Greedy** agent (built directly into the game), automatically benchmarked against **Tier 1** and **Tier 2** across all 3 Douala maps (metric: average % of residents rescued across multiple weather seeds).
- **Roles (name → role)**:
  - **Dimitri Tchaheu Tchaheu** → Core game engine (`core/`), flood simulation & Douala JSON maps, Pygame interface (`ui/`) & integration
  - **Ngongbi Laison Chiabi** → AI models (`ai/`: Baseline, Risk A\*, Predictive ML + Explainability S2), evaluation/benchmark script (M3), unit tests & documentation (architecture diagram/README)
- **Reuse plan (libraries, assets, models)**: Python (`pygame` 2.6 for 2D rendering, `numpy` & `scikit-learn` for the predictive model, stdlib `unittest` for unit tests), CC0 1.0 assets from **Kenney** (*Interface Sounds*, *Topdown Shooter*, *Roguelike Modern City*) and **OpenGameArt** (*Rain on Window Loop*), custom vector PNG icons via Pillow, and AI coding assistant declared in the README (full list in `assets/LICENSES.md`).
- **Biggest risk for your project today**: Overcomplicating water physics or the upgrade shop UI at the expense of the playable loop and AI evaluation. **Mitigation**: Keep a clean 16×11 widescreen grid, ship a playable M1 prototype by 11:30, then add Tier 1/2 AI and the M3 benchmark before visual polish.

---

## 2. Who Steers the Boat? & In-Game Actions

### Core Principle: **Supervised AI Piloting (Human-in-the-Loop)**
The **rescue boats / pirogues** automatically follow the **currently equipped AI model**, while the player retains strategic control of the city and can **override** the AI at any time.

This design provides two major benefits:
1. The player **directly feels the limitations of Tier 0** (rushing to the nearest group instead of the most endangered) and the tangible leap when unlocking **Tier 1** and **Tier 2**.
2. The exact same AI models can run in **autonomous mode** for automated benchmarking (**M3**).

### Turn Structure (3 Clear Phases)

#### Phase 1 — AI Plan & Explainability (Shown Before Player Input)
At the start of each turn, the equipped AI model computes and displays on the map:
- The **planned path** for each boat (dashed route + target marker).
- The **decision explanation (S2)** on hover or in the side panel:
  - *Tier 0*: "Nearest target (distance = 3)"
  - *Tier 1*: "High priority: 4 residents, submerged in 2 turns, safe route"
  - *Tier 2*: "Predicted risk T+3 = 87% (tide + clogged drain); Boat #1 assigned North, Boat #2 South" + **T+3 risk heatmap** overlay on the grid.

#### Phase 2 — Player Actions (`3 Action Points` per Turn)
The player clicks on the map to act before ending the turn:

| Action | Cost | In-Game Effect | Tactical Value |
| :--- | :---: | :--- | :--- |
| **1. Place Sandbag Dike** | 1 AP | Places a temporary barrier on a dry or shallow tile (blocks/slows incoming water for 4 turns). | Protect a low-lying neighborhood or clinic until the rescue boat arrives. |
| **2. Clear Clogged Drain** | 1 AP | Unclogs a *Blocked Drain* tile → water drains out and recedes on that tile and its neighbors. | Signature Douala mechanic: stops localized flash flooding at the source. |
| **3. Redirect Boat (Override)** | 1 AP | Forces a boat to switch to a player-chosen target for this turn (overrides the AI). | Crucial early on when using Tier 0 (greedy) or reacting to sudden emergencies. |
| **4. Inspect / Toggle Overlays** | 0 AP | Toggles elevation view, Tier 2 predictive heatmap, or AI score breakdown. | Understand *why* the AI made its choice (**S2**). |

#### Phase 3 — Resolution (`Space` / "Next Turn" Button)
1. **Movement & Rescue**: Each boat moves `2–3` tiles toward its target, picks up residents (up to its capacity, e.g., `4` people), and automatically drops off passengers upon reaching a **Shelter (high ground)** tile → immediate **Resilience Credits** reward.
2. **Water Rise & Propagation**:
   - Rainfall adds water across the entire grid.
   - The Wouri estuary pushes water in from the river/coastal edge (with a tidal cycle in Level 3).
   - Water flows downhill from higher tiles to lower tiles, **except** where slowed by dikes, and pools around **clogged drains**.
3. **Turn Summary**: If water reaches the critical threshold (`≥ 1.0`) on a tile still holding residents, those residents are lost. Play continues until the storm ends.

---

## 3. Game Progression (3 Douala Districts + AI Lab)

### Economy & Scoring
- **+100 Credits** per resident evacuated to a shelter.
- **+200 Credits** per resident evacuated from a vulnerable site (school / clinic).
- **+300 Credits** level completion bonus if survival rate ≥ level target.

### Between-Level Shop ("Crisis Center — AI Lab")

| Category | Upgrade | Suggested Cost | Concrete Effect |
| :--- | :--- | :---: | :--- |
| **AI Model** | **Tier 1 — Risk-Weighted A\* Planner** | 600 | Replaces greedy logic: avoids deep currents, prioritizes by submersion urgency, displays reasoning. |
| **AI Model** | **Tier 2 — Predictive ML + Multi-Agent AI** | 1200 | Adds **T+3 flood risk heatmap** (ML model), coordinates multiple boats without overlap, and suggests dike placements. |
| **Fleet** | **+1 Rescue Boat / Pirogue** | 500 | Deploys an additional boat (helpful in Level 2, essential in Level 3). |
| **Fleet** | **Boat Capacity +2** | 400 | Increases capacity from 4 to 6 residents per trip (fewer round trips to shelters). |
| **Field Ops** | **Response Team (+1 AP/turn)** | 500 | Increases player Action Points from 3 to 4 per turn. |

### The 3 Levels (Separate JSON Data Files → **S1** & **S3**)

1. **Level 1 — Makepe / Bepanda *(Seasonal Rain)***
   - *Challenge*: 15 turns, moderate rainfall, 1 boat, starts with **Tier 0** model.
   - *Target*: ≥ 65% rescued. Teaches core mechanics and earns ~700–1000 credits to unlock **Tier 1**.
2. **Level 2 — Ndogpassi / Mabanda *(Storm + Clogged Drains)***
   - *Challenge*: 18 turns, heavy rain + multiple **clogged drains** causing rapid localized flooding.
   - *Target*: ≥ 70% rescued. Tier 0 quickly gets trapped; **Tier 1** + drain clearing makes a huge difference and funds **Tier 2**.
3. **Level 3 — Bonabéri / Deido *(Wouri High Tide + Extreme Storm)***
   - *Challenge*: 20 turns, dual threat (heavy rain + rising estuary tide from the Wouri) and distant vulnerable sites.
   - *Target*: ≥ 75% rescued. **Tier 2 AI** (T+3 predictive heatmap + multi-boat coordination) becomes decisive.

---

## 4. Planned Modular Architecture (for M4 & S1–S3)

```text
wouri_shield/
├── config/
│   ├── settings.json          # Costs, water thresholds, action points (S3)
│   └── levels/
│       ├── level1_makepe.json
│       ├── level2_ndogpassi.json
│       └── level3_bonaberi.json
├── core/
│   ├── grid.py                # 2D grid, elevation, water, drains, dikes, propagation
│   ├── entities.py            # Boats, residents, shelters, vulnerable buildings
│   └── game_state.py          # Turn loop, scoring, win/lose, player actions
├── ai/
│   ├── base.py                # Shared AgentAI interface (plan + explanations)
│   ├── baseline.py            # Random agent + Tier 0 Greedy agent
│   ├── risk_planner.py        # Tier 1: Risk-weighted A* + urgency scoring
│   └── ml_coordinator.py      # Tier 2: ML T+3 flood predictor + multi-boat assignment
├── ui/
│   ├── renderer.py            # Pygame UI (grid, water, heatmap, paths, explainable HUD)
│   └── shop.py                # AI Lab & Upgrades screen between levels
├── eval/
│   └── benchmark.py           # M3 evaluation: Random vs Tier 0 vs Tier 1 vs Tier 2
├── tests/
│   └── test_core.py           # Unit tests for core logic & water physics (S1)
└── main.py                    # Game entry point
```

---

## 5. Recommended Schedule

- **09:15 – 09:55**: Finalize Concept Card + build project skeleton and minimal playable `core/` engine.
- **10:00**: Hand in Concept Card.
- **10:00 – 11:30**: **Playable M1** (Douala Level 1 grid, rising water, 1 boat + dike/drain/override actions, win/lose loop).
- **11:30 – 13:00**: **M2 + S2** (Tier 0, Tier 1 Risk A\*, Tier 2 Predictive ML + heatmap/explanations + upgrade shop).
- **13:00 – 14:00**: **M3 + S1** (Douala Levels 2 & 3, automated AI vs Baseline benchmark with quantitative metrics, `unittest` suite).
- **14:00 – 14:45**: Visual polish, clean logging (**S3**), backup screenshots/recording.
- **14:45 – 15:00**: Code freeze, architecture diagram (**M4**), **README.md** (**M5**), 4-minute live demo rehearsal.
