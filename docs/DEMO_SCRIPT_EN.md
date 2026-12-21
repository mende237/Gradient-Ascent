# Wouri Shield — Live Presentation & Demo Script (4 min + 6 min Q&A)

> *French version: [`docs/DEMO_SCRIPT.md`](DEMO_SCRIPT.md)*  
> **Team**: **Gradient Ascent** — **Dimitri Tchaheu Tchaheu** & **Ngongbi Laison Chiabi**  
> **Format**: **4 minutes** live demo & pitch + **6 minutes** jury Q&A  
> **Goal**: Deliver a crisp, lively, evenly balanced 2-speaker presentation covering all 5 required angles (local problem, live demo, AI component & baseline comparison, architecture/README/roles, reuse/limits/risks/next steps) while proving that **both teammates deeply understand the code and AI**.

---

## 0. Pre-Flight Checklist (5 Minutes Before Stage)

1. **Pre-staged windows on the laptop (instant `Alt+Tab`)**:
   - **Window 1**: Game running (`python main.py`) on the **Main Menu**, in fullscreen (`F11`) or cleanly centered `1280×720`. *(The ML model cache `flood_predictor.joblib` is already saved on disk: zero wait, **100% offline**).*
   - **Window 2**: [docs/architecture.png](architecture.png) open full-screen.
   - **Window 3**: [README.md](../README.md) and [docs/AI_MODELS.md](AI_MODELS.md) open in editor or browser (for quick visual walkthrough & Q&A code lookups).
   - **Window 4 (optional)**: Terminal ready in the repo root to run `.\.venv\Scripts\python.exe -m unittest discover -s tests -v` live if a juror asks to see the 13 automated tests execute.
2. **Audio**: Laptop volume around `35–40%` (audible rain ambiance & clear-drain/alert SFX without overpowering your voices; one-click `AUDIO` toggle in the top bar if needed).
3. **One-Click Live Demo Mode (All Options Unlocked)**:
   - Launch directly with `python main.py --demo` (or click the purple **`LIVE DEMO MODE (UNLOCK ALL)`** button on the Main Menu) to instantly unlock **all AI tiers (`T0 / T1 / T2`), 3 rescue boats, max capacity (`8` seats), `5 AP/turn`, and `2,500 CR`**!
   - You can even run `python main.py --demo --level 2` to jump straight into **Ndogpassi / Mabanda** ready to hot-swap `T0` vs `T1` vs `T2` and show the live `T+3` ML heatmap (`[M]`) on stage. Click the green button again anytime to reset back to a normal `Tier 0` campaign.

---

## 1. Minute-by-Minute Master Timeline (Exact 4:00)

| Time | Duration | Speaker | On Screen | Key Focus |
| :---: | :---: | :--- | :--- | :--- |
| **`0:00 – 0:35`** | 35 s | **Dimitri** | Main Menu (animated rain + Wouri Bridge) | Hook, real Douala flood problem, target audience |
| **`0:35 – 2:00`** | 85 s | **Dimitri** | District Select → Live `16×11` Gameplay | Playable demo: Smart Click, water physics, hover cards, `FR/EN`, live turns |
| **`2:00 – 2:55`** | 55 s | **Ngongbi** | AI Lab → AI Evaluation Benchmark Screen | Progressive AI (`T0 → T1 → T2`), ML + Hungarian intuition, quantitative comparison |
| **`2:55 – 3:25`** | 30 s | **Dimitri & Ngongbi** | `docs/architecture.png` + `README.md` | Modular architecture, tests/logging, who did what |
| **`3:25 – 4:00`** | 35 s | **Ngongbi** | `README.md` / `docs/AI_MODELS.md` | Reuse & licences, honest limits, ethical triage risk, next steps |

---

## 2. Detailed Spoken Script & On-Screen Choreography

### `0:00 – 0:35` · Local Problem & Who the Game Is For — **Dimitri Tchaheu Tchaheu**
*(Screen: **Main Menu** of Wouri Shield with animated tropical rain & Wouri Bridge)*

> **Spoken pitch**:
> "Hello everyone, we are **Team Gradient Ascent** — Dimitri Tchaheu Tchaheu and Ngongbi Laison Chiabi — and this is **Wouri Shield**.
> Every rainy season in **Douala, Cameroon**, urban flash floods paralyze neighborhoods like Makepe, Ndogpassi, and Bonabéri due to two compounding local realities: **clogged stormwater drains** overflowing into residential blocks, and **tidal surges pushing inland from the Wouri estuary**.
> Our game is built for citizens, students, and future urban planners: you step into the role of **Douala's Flood Emergency Coordinator**, managing field infrastructure while working alongside an **adaptive AI rescue dispatcher** that you upgrade as you save lives."

---

### `0:35 – 2:00` · Live Game Demo — **Dimitri Tchaheu Tchaheu**
*(Exact mouse & keyboard choreography)*

1. **`0:35` — Click `PLAY`** → **District Select Screen**:
   - Point out the **3 real Douala districts** with **data-driven `16×11` mini-maps** generated straight from JSON configs (*Makepe / Bepanda*, *Ndogpassi / Mabanda*, *Bonabéri / Wouri Estuary*).
   - Click **Level 2 — Ndogpassi / Mabanda** *(or Level 1 Makepe for a calmer pace; Ndogpassi is visually compelling right away because of its 4 clogged drains and 2 vulnerable clinics)*.
2. **`0:45` — Press `[P]` (Pause auto-flood)** for 15 seconds of clear explanation:
   - **Click the `FR / EN` toggle** in the top bar *(instant live bilingual switch)*.
   - **Hover the mouse over 3 objects** to show floating object-name cards:
     - a **Vulnerable Clinic** (`2×` credits & priority),
     - a **Red Clogged Drain**,
     - a **Dry High-Ground Shelter** in the north.
   - **Press `[W]`** (`H2O%` water depth overlay):
     > "Water follows real hydrological constraints: rescue boats **can only sail where water is at least 18% deep** (they never drive on dry ground), they slow down in deep currents (`>= 62%`, costing 2 movement points), and **if water hits 85%, stranded residents drown permanently**."
   - Press `[W]` again to return to the clean map view.
3. **`1:10` — Execute 2 Smart Click field actions** (`3 AP/turn`):
   - **Left-click a red clogged drain** (`1 AP`) → immediate local water drop + animated drain swirl + the AI plan recalculates live!
   - **Left-click an endangered house** (`1 AP`) → builds a sandbag dike blocking 80% of incoming flow.
   - *(Optional, 5s)* **Click a boat then a navigable water tile** (`1 AP`) → **Manual Override** (*Human-in-the-loop*: the coordinator always keeps final authority over the AI).
4. **`1:25` — Resume `[P]` or press `[SPACE]` (2–3 turns)**:
   - Let the jury watch the **`6.5s` real-time auto-flood bar**, **60-FPS boat gliding & wakes**, **physical rising waterlines submerging buildings**, **shelter drop-offs (+Resilience Credits)**, and—if a tile hits `85%`—the crimson casualty shockwave FX.
   - **Smooth handoff to Ngongbi (`1:55`)**:
     > "Notice the flaw in our starter Tier 0 AI: it just chases the nearest roof, ignoring deep-water slowdowns and which clinics are about to drown in 3 turns. I'll hand over to Ngongbi to explain how our AI models solve this and how they compare quantitatively."

---

### `2:00 – 2:55` · AI Component, Intuition & Benchmark — **Ngongbi Laison Chiabi**
*(Screen: `[ESC]` → **AI Lab**, then **AI Evaluation / Benchmark**)*

1. **`2:00` — Open the `AI LAB` (15 s)**:
   - Walk through the unlockable progression funded by **Resilience Credits**:
     - **Tier 0 — Greedy BFS** *(starter)*: *Intuition* = "a rookie dispatcher racing to whoever is closest right now, blind to `2 MP` deep currents and drowning risk."
     - **Tier 1 — Risk-Weighted A\*** (`600 CR`): *Intuition* = "a GPS that avoids slow deep currents paired with a stopwatch estimating turns until each tile hits `85%`."
     - **Tier 2 — Predictive ML + Multi-Agent** (`1,200 CR`): *Intuition* = "a modern crisis command center combining a **28-tree Random Forest** (trained on **46,464 tile-step samples** and **13 spatial-hydrological features** to forecast **`T+3` water depth** with **`R² = 0.9978`** in **`6.9 ms`**), the **Hungarian Algorithm** (`scipy`) to assign boats globally with zero duplicates, and a **counterfactual 'what-if' Field Action Tip** that tests every clogged drain and dike to tell the player which move cuts predicted risk the most."
   - *(If Tier 2 is pre-unlocked in your stage session: jump back to the map for 10 s, press `[M]` to display the **ML `T+3` Risk Heatmap** + **AI Field Tip**, and click `T0` vs `T2` pills to show boat routes transform live!)*
2. **`2:30` — Open the `EVALUATION` screen (25 s)**:
   - Present the automated benchmark across **12 unseen storm seeds × 3 Douala districts = 36 autonomous episodes per model** (`2` boats, zero human input):
     - **Random Baseline**: `42.2%` survival (`8.3%` win rate)
     - **Tier 0 Greedy**: `64.2%` survival (`33.3%` win rate)
     - **Tier 1 Risk-Weighted A\***: `71.3%` survival (`63.9%` win rate)
     - **Tier 2 Predictive ML + Multi-Agent**: **`71.6%` survival**, **`66.7%` win rate (2× Greedy)**, **`+18.1` percentage points on Ndogpassi** (`75.0%` vs `56.9%`), and **`+552 CR`** average earnings.
   - **High-impact civic takeaway (jury favorite)**:
     > "Look closely at Level 3 (*Bonabéri*): even our best autonomous AI tops out at `50.9%` against the Wouri high tide. That quantitatively proves the core message of our game: **AI dispatch alone cannot save a flooding city—human infrastructure action on drains and dikes, guided by AI forecasts, is indispensable.**"

---

### `2:55 – 3:25` · Architecture, README & Teamwork — **Dimitri & Ngongbi**
*(Alt+Tab to `docs/architecture.png`, then quick scroll through `README.md`)*

- **Dimitri (`2:55 – 3:10`)**:
  > "Here is our 5-layer decoupled architecture: **Presentation & 60-FPS FX** (`ui/`, `water_fx.py`, `i18n.py`), **Core Hydrology & Turn Engine** (`core/`), **AI Planning & ML Layer** behind one clean `BaseAI.plan_turn()` interface (`ai/`), **Data & Assets cleanly separated from code** (`config/*.json`, 21 SVGs, CC0 audio), and **Headless Evaluation + 13 automated `unittest` checks** (`eval/`, `tests/`).
  > I built the hydrological engine and game loop, the three `16×11` Douala district JSON maps, the procedural SVG/PNG/SFX asset generators, the 60-FPS water & casualty FX, and the bilingual Pygame HUD."
- **Ngongbi (`3:10 – 3:25`)**:
  > "I designed and implemented the AI pipeline (Random/Greedy baselines, Risk A\*, the `scikit-learn` `T+3` flood predictor, Hungarian multi-boat coordination, and counterfactual Field Tips), the multi-seed evaluation harness, the unit & UI smoke tests, and our technical documentation in `README.md` and `docs/AI_MODELS.md`."

---

### `3:25 – 4:00` · Reuse, Honest Limits, Ethical Risks & Next Steps — **Ngongbi Laison Chiabi**
*(Screen: `README.md` Reuse & Limits sections)*

> "For **reuse**, we leveraged `pygame`, `scikit-learn`, `scipy`, `numpy`, `pillow`, plus **CC0 1.0** audio packs from Kenney and OpenGameArt—all fully attributed in `assets/LICENSES.md`. We also transparently declare our use of an AI coding assistant for rapid scaffolding/testing and one cosmetic AI-generated hero image for the Main Menu backdrop.
>
> Regarding **limits and risks**:
> 1. Our `16×11` grid simplifies urban runoff rather than solving Saint-Venant hydrodynamic equations, and our ML model trains on simulated storms—in fact, inspecting feature importances showed that random dikes were too rare (`0.23%` of rows), so our clean next technical upgrade is training on **residual water change `Δwater`**.
> 2. **Ethical triage bias**: weighting clinics at `1.4×` saves vulnerable patients first, but can delay rescues for smaller isolated homes—which is why our HUD explains every dispatch explicitly and preserves the human `1 AP` **Override**.
>
> For **next steps**, we want to plug in real **OpenStreetMap drainage lines, SRTM elevation DEMs, and Open-Meteo rainfall forecasts** for Douala, connect a **Telegram civil-protection alert webhook** to our `T+3` predictions, and add **cooperative multiplayer** splitting drainage and fleet command. Thank you—we're ready for your questions!"

---

## 3. Jury Q&A Playbook (6 Minutes — 10 High-Probability Questions)

| # | Likely Jury Question | Crisp, Winning Answer | Exact File to Open if Asked |
| :-: | :--- | :--- | :--- |
| **1** | *"Why Random Forest + Hungarian Algorithm instead of Deep RL?"* | In a 6-hour jam, `RandomForestRegressor` trains in **2 seconds**, predicts an entire grid in **6.9 ms**, achieves **`R² = 0.9978`**, and stays **100% explainable** (live `T+3` heatmap + feature importances + counterfactual *"what-if"* tips)—whereas a black-box RL policy is opaque and brittle across map changes. | [ml_coordinator.py](../wouri_shield/ai/ml_coordinator.py) |
| **2** | *"Why does Tier 1 (`94.5%`) slightly beat Tier 2 (`88.9%`) on Level 1 (Makepe)?"* | Makepe has gentle rain (`0.052`) and only 18 residents—almost everyone is easily savable. Tier 1's independent scoring sometimes lets 2 boats clear the central cluster fast, while Tier 2's strict Hungarian deconfliction splits a boat to peripheral tiles earlier. As soon as flash-flood complexity rises (Level 2 Ndogpassi, 4 clogged drains), Tier 2 jumps **`+4.9 pp` ahead of Tier 1** and **`+18.1 pp` ahead of Greedy**. | [benchmark_results.json](../wouri_shield/eval/benchmark_results.json) |
| **3** | *"How did you prevent data leakage in your ML evaluation?"* | The Random Forest trains exclusively on weather seeds `100..105` (with a held-out `85/15` split of `6,970` validation samples, `MAE = 0.0086`), while the evaluation benchmark runs on **12 completely disjoint seeds** (`1000, 1017, ..., 1187`). | [ml_coordinator.py](../wouri_shield/ai/ml_coordinator.py#L93-L139) & [benchmark.py](../wouri_shield/eval/benchmark.py#L90) |
| **4** | *"How does your AI visibly change gameplay?"* | Players can hot-swap `T0`, `T1`, and `T2` mid-turn and watch planned routes, target priorities, textual explanations, the `T+3` heatmap, and the Field Tip transform immediately—and autonomous win rate **doubles** from `33.3%` to `66.7%`. | [app.py](../wouri_shield/ui/app.py) |
| **5** | *"What if a 4-person clinic needs 2 partially-full boats at once under Hungarian assignment?"* | Whenever `tile.residents > max(free_seats)` with multiple free boats, we dynamically **duplicate that rescue slot** in the assignment matrix (`ml_coordinator.py`, line 319) so two boats can cooperatively evacuate the clinic while still eliminating wasteful duplicate dispatches everywhere else. | [ml_coordinator.py](../wouri_shield/ai/ml_coordinator.py#L316-L321) |
| **6** | *"What happens when the ML forecast is wrong or the human disagrees?"* | It is strictly *Human-in-the-loop*: every AI decision displays a bilingual explanation, and the player can issue a `1 AP` **Override** to redirect any boat—triggering an immediate fleet-wide replan around the human order. | [game_state.py](../wouri_shield/core/game_state.py#L153-L181) |
| **7** | *"Why did your audit show low feature importance for `has_dike`?"* | Measuring `model.feature_importances_` revealed that random dikes appear in only `108 / 46,464` rows (`0.23%`) while autoregressive `water(t)` absorbs `97.2%` of variance in `water(t+3)`. Training on **residual `Δwater`** and oversampling dike states cleanly solves this. | [AI_MODELS.md](AI_MODELS.md#53-the-13-spatial-hydrological-features--empirical-importances) |
| **8** | *"How did you use AI coding assistants while keeping ownership of the code?"* | We designed the architecture, Douala flood mechanics, and evaluation methodology ourselves, used the assistant to accelerate implementation, asset scripts, and tests, then audited and fixed real engineering issues (turn timing `boats before flood`, `6×` ML inference speedup via `n_jobs=1`, HUD alignment) verified by **13 automated tests**. | [tests/test_core.py](../tests/test_core.py) & [tests/test_ui_smoke.py](../tests/test_ui_smoke.py) |
| **9** | *"How is configuration separated from code?"* | All physics thresholds (`18%`, `62%`, `85%`), credits, AP, and upgrade costs live in `settings.json`, and each Douala district is an independent JSON map in `config/levels/`. Adding a 4th neighborhood (*Akwa* or *Deido*) requires zero Python edits. | [settings.json](../wouri_shield/config/settings.json) & [level2_ndogpassi.json](../wouri_shield/config/levels/level2_ndogpassi.json) |
| **10** | *"How could this extend to real-world emergency systems?"* | Because `FloodRiskPredictor` and `GameState` are decoupled from Pygame, we can attach a **Telegram / SMS alert webhook** firing whenever predicted `T+3` risk exceeds `70%` on real OSM + DEM + Open-Meteo feeds. | [AI_MODELS.md](AI_MODELS.md#9-runtime-engineering-honest-limitations--future-roadmap) |

---

## 4. Emergency Fallback Plan

- **Zero internet dependency**: The game, SVG/PNG/CC0 assets, ML cache (`flood_predictor.joblib`), and benchmark (`benchmark_results.json`) all run 100% locally.
- **If projector scaling clips the window**: Press **`F11`** (adaptive letterboxed fullscreen) or drag any window corner (built-in proportional canvas scaling).
- **If a juror asks to verify tests live**: Run in 2.5 seconds:
  ```powershell
  .\.venv\Scripts\python.exe -m unittest discover -s tests -v
  ```
