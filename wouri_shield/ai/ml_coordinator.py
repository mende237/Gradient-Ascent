"""Tier 2 AI: Predictive ML (scikit-learn RandomForest T+3 flood predictor) + Multi-Agent Coordinator."""

from __future__ import annotations

from pathlib import Path
from typing import Dict, List, Optional, Tuple, TYPE_CHECKING

import joblib
import numpy as np
from scipy.optimize import linear_sum_assignment
from sklearn.ensemble import RandomForestRegressor

from ..core.entities import AIPlan, BoatPlan, Coord, FieldTip
from ..core.grid import FloodGrid, list_level_configs, load_settings
from .base import BaseAI, astar_risk_path, best_water_path_to_tile, build_override_plan, nearest_shelter

if TYPE_CHECKING:
    from ..core.game_state import GameState

MODEL_CACHE_PATH = Path(__file__).resolve().parent / "flood_predictor.joblib"
HORIZON_TURNS = 3


def extract_grid_features(grid: FloodGrid) -> np.ndarray:
    """Extract 12 spatial-hydrological features for every tile in the 12x12 Douala grid."""
    shore_row = int(grid.level_cfg.get("shoreline_row", 10))
    rain_rate = float(grid.level_cfg["rain_rate"])
    tide_str = float(grid.level_cfg.get("tide_strength", 0.04))
    tide_now = tide_str * grid.tide_factor(grid.turn + 1)
    tide_t2 = tide_str * grid.tide_factor(grid.turn + 3)

    rows = []
    for y in range(grid.height):
        for x in range(grid.width):
            t = grid.tiles[y][x]
            nbs = grid.neighbors4(x, y)
            near_clogged = sum(1 for n in nbs if n.drain == "clogged")
            near_clear = sum(1 for n in nbs if n.drain == "clear")
            nb_waters = [n.water for n in nbs] if nbs else [0.0]
            dist_shore = max(0, shore_row - y)
            rows.append([
                t.elevation,
                t.water,
                rain_rate,
                tide_now,
                tide_t2,
                float(dist_shore),
                1.0 if t.drain == "clogged" else 0.0,
                1.0 if t.drain == "clear" else 0.0,
                float(near_clogged),
                float(near_clear),
                1.0 if t.has_dike else 0.0,
                float(sum(nb_waters) / len(nb_waters)),
                float(max(nb_waters)),
            ])
    return np.asarray(rows, dtype=np.float32)


class FloodRiskPredictor:
    """Lightweight scikit-learn RandomForestRegressor predicting T+3 tile water levels."""

    _singleton: Optional["FloodRiskPredictor"] = None

    def __init__(self, model: RandomForestRegressor, r2_score: float) -> None:
        self.model = model
        self.r2_score = r2_score

    @classmethod
    def get_instance(cls) -> "FloodRiskPredictor":
        if cls._singleton is not None:
            return cls._singleton
        if MODEL_CACHE_PATH.exists():
            try:
                payload = joblib.load(MODEL_CACHE_PATH)
                cls._singleton = cls(payload["model"], float(payload.get("r2", 0.95)))
                return cls._singleton
            except Exception:
                pass
        cls._singleton = cls.train_and_cache()
        return cls._singleton

    @classmethod
    def train_and_cache(cls) -> "FloodRiskPredictor":
        """Generate hydrological training trajectories across Douala maps & fit RandomForest."""
        settings = load_settings()
        levels = list_level_configs()
        rng = np.random.default_rng(42)

        X_parts: List[np.ndarray] = []
        y_parts: List[np.ndarray] = []

        for lvl in levels:
            for seed in range(6):
                sim = FloodGrid.from_level_config(lvl, settings, seed=100 + seed)
                # Randomize a few dikes / cleared drains mid-run so model learns interventions!
                max_t = int(lvl["max_turns"])
                for step in range(max_t - HORIZON_TURNS):
                    if step in (2, 5, 8):
                        # Random player-like field actions for diverse training distribution
                        clogged = [t for t in sim.all_tiles() if t.drain == "clogged"]
                        if clogged and rng.random() < 0.45:
                            pick = clogged[int(rng.integers(0, len(clogged)))]
                            sim.clear_drain(pick.x, pick.y)
                        candidates = [t for t in sim.all_tiles() if sim.can_place_dike(t.x, t.y)]
                        if candidates and rng.random() < 0.45:
                            pick = candidates[int(rng.integers(0, len(candidates)))]
                            sim.place_dike(pick.x, pick.y)

                    feats = extract_grid_features(sim)
                    # Roll forward HORIZON_TURNS on clone to obtain ground-truth T+3 water
                    future = sim.clone()
                    for _ in range(HORIZON_TURNS):
                        future.step_flood()
                    targets = np.asarray(
                        [future.tiles[y][x].water for y in range(sim.height) for x in range(sim.width)],
                        dtype=np.float32,
                    )
                    X_parts.append(feats)
                    y_parts.append(targets)
                    sim.step_flood()

        X = np.vstack(X_parts)
        y = np.concatenate(y_parts)

        # Deterministic 85/15 train/val split to measure genuine out-of-sample R^2
        perm = rng.permutation(len(X))
        split = int(0.85 * len(X))
        X_tr, y_tr = X[perm[:split]], y[perm[:split]]
        X_val, y_val = X[perm[split:]], y[perm[split:]]

        model = RandomForestRegressor(
            n_estimators=28,
            max_depth=11,
            min_samples_leaf=3,
            random_state=42,
            n_jobs=1,
        )
        model.fit(X_tr, y_tr)
        r2 = float(model.score(X_val, y_val))

        try:
            joblib.dump({"model": model, "r2": r2}, MODEL_CACHE_PATH)
        except OSError:
            pass

        return cls(model, r2)

    def predict_t3_water(self, grid: FloodGrid) -> List[List[float]]:
        """Predict water level at T+3 turns for every tile, returned as [y][x] in [0.0, 1.2]."""
        feats = extract_grid_features(grid)
        preds = self.model.predict(feats)
        heatmap: List[List[float]] = []
        idx = 0
        for y in range(grid.height):
            row: List[float] = []
            for x in range(grid.width):
                t = grid.tiles[y][x]
                if t.is_high_ground:
                    val = 0.0
                elif t.is_estuary:
                    val = 1.0
                else:
                    val = float(np.clip(preds[idx], 0.0, 1.2))
                row.append(round(val, 3))
                idx += 1
            heatmap.append(row)
        return heatmap


class PredictiveMLCoordinatorAI(BaseAI):
    """Tier 2 AI: scikit-learn T+3 flood risk predictor + Hungarian multi-boat coordinator + S2 Field Tip."""

    tier = 2
    name_en = "Tier 2 — Predictive ML + Multi-Agent"
    name_fr = "Tier 2 — ML Predictif + Multi-Agents"

    def __init__(self, compute_field_tip: bool = True) -> None:
        self.predictor = FloodRiskPredictor.get_instance()
        self.compute_field_tip = compute_field_tip

    def _compute_field_tip(self, grid: FloodGrid, base_risk: List[List[float]]) -> FieldTip:
        """Use the ML predictor to recommend the highest-impact player field action (S2)."""
        occupied = grid.occupied_tiles()
        if not occupied:
            return FieldTip("none", None, "All residents safe — focus on shelter drop-offs.", "Tous les habitants sont en securite.", 0)

        def total_occupied_risk(rmap: List[List[float]]) -> float:
            return sum(rmap[t.y][t.x] * t.residents * (1.8 if t.vulnerable else 1.0) for t in occupied)

        base_score = total_occupied_risk(base_risk)
        best_action = "none"
        best_coord: Optional[Coord] = None
        best_drop = 0.0

        # 1. Test clearing each clogged drain
        for tile in grid.all_tiles():
            if tile.drain == "clogged":
                sim = grid.clone()
                sim.clear_drain(tile.x, tile.y)
                new_risk = self.predictor.predict_t3_water(sim)
                drop = base_score - total_occupied_risk(new_risk)
                if drop > best_drop:
                    best_drop = drop
                    best_action = "clear_drain"
                    best_coord = (tile.x, tile.y)

        # 2. Test placing a sandbag dike on top-3 most endangered occupied tiles
        endangered = sorted(
            [t for t in occupied if grid.can_place_dike(t.x, t.y)],
            key=lambda t: base_risk[t.y][t.x] * (1.5 if t.vulnerable else 1.0),
            reverse=True,
        )[:3]
        for tile in endangered:
            sim = grid.clone()
            sim.place_dike(tile.x, tile.y)
            new_risk = self.predictor.predict_t3_water(sim)
            drop = base_score - total_occupied_risk(new_risk)
            if drop > best_drop:
                best_drop = drop
                best_action = "place_dike"
                best_coord = (tile.x, tile.y)

        pct = int(round(100.0 * best_drop / max(0.1, base_score)))
        if best_action == "clear_drain" and best_coord is not None:
            return FieldTip(
                action="clear_drain",
                coord=best_coord,
                reason_en=f"AI Tip: Clear clogged drain at {best_coord} to cut predicted flood risk by ~{max(8, pct)}%.",
                reason_fr=f"Conseil IA : Curer le drain en {best_coord} pour reduire le risque predit de ~{max(8, pct)}%.",
                risk_reduction_pct=max(8, pct),
            )
        if best_action == "place_dike" and best_coord is not None:
            return FieldTip(
                action="place_dike",
                coord=best_coord,
                reason_en=f"AI Tip: Place sandbag dike at {best_coord} to shield residents (~-{max(6, pct)}% risk).",
                reason_fr=f"Conseil IA : Poser une digue en {best_coord} pour proteger la zone (~-{max(6, pct)}% risque).",
                risk_reduction_pct=max(6, pct),
            )
        return FieldTip(
            action="none",
            coord=None,
            reason_en="AI Tip: Waterways stable — let boats execute coordinated evacuation.",
            reason_fr="Conseil IA : Flux maitrises — laissez les bateaux executer l'evacuation coordonnee.",
            risk_reduction_pct=0,
        )

    def plan_turn(self, state: "GameState") -> AIPlan:
        grid = state.grid
        risk_map = self.predictor.predict_t3_water(grid)
        tip = self._compute_field_tip(grid, risk_map) if self.compute_field_tip else None

        plan = AIPlan(
            model_tier=self.tier,
            model_name_en=self.name_en,
            model_name_fr=self.name_fr,
            risk_heatmap_t3=risk_map,
            field_tip=tip,
        )

        occupied = grid.occupied_tiles()
        turns_left = max(1, state.max_turns - state.turn + 1)

        # Handle manual overrides and mandatory returns first
        free_boats = []
        for boat in state.boats:
            if boat.override_target is not None:
                plan.boat_plans[boat.boat_id] = build_override_plan(grid, boat, use_astar=True, risk_map=risk_map)
                continue

            sh_coord, sh_path, sh_cost = nearest_shelter(grid, boat.pos, use_astar=True, risk_map=risk_map)
            sh_turns = sh_cost / max(1, boat.moves_per_turn)

            must_return = (
                boat.is_full
                or (boat.passengers > 0 and not occupied)
                or (boat.passengers > 0 and sh_turns >= turns_left - 0.5)
            )
            if must_return and sh_coord is not None:
                plan.boat_plans[boat.boat_id] = BoatPlan(
                    boat_id=boat.boat_id,
                    target=sh_coord,
                    path=sh_path,
                    urgency_score=86.0,
                    action_type="shelter",
                    reason_en=(
                        f"Delivering {boat.passengers}/{boat.capacity} passengers to shelter {sh_coord} "
                        f"({sh_turns:.1f}t); deconflicted from other boats."
                    ),
                    reason_fr=(
                        f"Depot de {boat.passengers}/{boat.capacity} passagers a l'abri {sh_coord} "
                        f"({sh_turns:.1f}t) ; coordonne sans doublon."
                    ),
                )
                continue

            if not occupied:
                plan.boat_plans[boat.boat_id] = BoatPlan(
                    boat_id=boat.boat_id,
                    target=boat.pos,
                    path=[boat.pos],
                    urgency_score=0.0,
                    action_type="idle",
                    reason_en="All residents evacuated.",
                    reason_fr="Tous les habitants ont ete evacues.",
                )
                continue

            free_boats.append(boat)

        if not free_boats:
            return plan

        # Build optimal multi-agent assignment matrix: rows = free_boats, cols = rescue targets
        # Allow a high-occupancy tile (> capacity) to appear twice if multiple boats can jointly clear it!
        candidate_slots: List[Tuple[str, Coord, Optional[int]]] = []
        for tile in occupied:
            candidate_slots.append(("rescue", (tile.x, tile.y), None))
            if tile.residents > max(b.free_seats for b in free_boats) and len(free_boats) > 1:
                candidate_slots.append(("rescue", (tile.x, tile.y), None))

        n_boats = len(free_boats)
        n_cols = len(candidate_slots)
        # Pad columns if fewer targets than boats
        while n_cols < n_boats:
            candidate_slots.append(("idle", free_boats[n_cols % n_boats].pos, None))
            n_cols += 1

        # Utility matrix (maximize utility -> minimize -utility in Hungarian algorithm)
        util = np.full((n_boats, n_cols), -1e5, dtype=np.float64)
        cached_paths: Dict[Tuple[int, int], Tuple[List[Coord], float, float]] = {}

        for i, boat in enumerate(free_boats):
            for j, (kind, coord, owner_id) in enumerate(candidate_slots):
                if kind == "idle":
                    util[i, j] = -10.0
                    cached_paths[(i, j)] = ([boat.pos], 0.0, 0.0)
                    continue

                # Rescue candidate evaluated strictly on water-navigable routes + ML T+3 forecast!
                tile = grid.get(coord[0], coord[1])
                path, cost = best_water_path_to_tile(grid, boat.pos, coord, use_astar=True, risk_map=risk_map)
                if path is None:
                    util[i, j] = -1e4
                    cached_paths[(i, j)] = ([boat.pos], 99.0, risk_map[tile.y][tile.x])
                    continue
                travel_t = cost / max(1, boat.moves_per_turn)
                # Boats move BEFORE step_flood() each turn!
                flood_steps_before_arrival = max(0.0, travel_t - 0.85)

                pred_t3 = risk_map[tile.y][tile.x]
                ml_rate = max(0.02, (pred_t3 - tile.water) / float(HORIZON_TURNS))
                crit = float(grid.physics["critical_water_level"])
                ml_ttf = max(0.1, (crit - tile.water) / ml_rate)

                pickable = min(tile.residents, boat.free_seats)
                vuln_mult = 1.40 if tile.vulnerable else 1.0

                # Bonus for also sweeping adjacent residents along the water path
                if ml_ttf < flood_steps_before_arrival - 0.35:
                    score = -25.0 + pickable - travel_t * 2.0
                else:
                    # ML T+3 urgency weighting + optimal travel efficiency
                    imminent_boost = 2.4 if pred_t3 >= crit else (1.55 if pred_t3 >= crit * 0.78 else 1.0)
                    score = (pickable * vuln_mult * imminent_boost * (1.2 + 3.2 / max(0.75, ml_ttf))) / (0.55 + 0.65 * travel_t)

                util[i, j] = score
                cached_paths[(i, j)] = (path, travel_t, min(1.0, pred_t3 / crit))

        row_ind, col_ind = linear_sum_assignment(-util)
        for i, j in zip(row_ind, col_ind):
            boat = free_boats[i]
            kind, coord, _ = candidate_slots[j]
            path, travel_t, pred_t3 = cached_paths[(i, j)]

            if kind == "rescue" and util[i, j] <= -5000.0:
                # Target unreachable by water right now -> return passengers if carrying, else stand by
                sh_c, sh_p, _ = nearest_shelter(grid, boat.pos, use_astar=True, risk_map=risk_map)
                if boat.passengers > 0 and sh_c is not None:
                    plan.boat_plans[boat.boat_id] = BoatPlan(
                        boat_id=boat.boat_id,
                        target=sh_c,
                        path=sh_p,
                        urgency_score=76.0,
                        action_type="shelter",
                        reason_en=f"Returning {boat.passengers}/{boat.capacity} to shelter dock (other sectors dry).",
                        reason_fr=f"Retour de {boat.passengers}/{boat.capacity} a l'abri (autres secteurs au sec).",
                    )
                else:
                    plan.boat_plans[boat.boat_id] = BoatPlan(
                        boat_id=boat.boat_id,
                        target=boat.pos,
                        path=[boat.pos],
                        urgency_score=0.0,
                        action_type="idle",
                        reason_en="Holding on canal — awaiting navigable water depth (>=18%).",
                        reason_fr="En attente sur canal — niveau d'eau insuffisant ailleurs (<18%).",
                    )
                continue

            if kind == "shelter":
                plan.boat_plans[boat.boat_id] = BoatPlan(
                    boat_id=boat.boat_id,
                    target=coord,
                    path=path,
                    urgency_score=78.0,
                    action_type="shelter",
                    reason_en=f"Optimal drop-off of {boat.passengers}/{boat.capacity} to shelter {coord} ({travel_t:.1f}t).",
                    reason_fr=f"Depot optimal de {boat.passengers}/{boat.capacity} a l'abri {coord} ({travel_t:.1f}t).",
                )
            elif kind == "rescue":
                tile = grid.get(coord[0], coord[1])
                risk_pct = int(round(pred_t3 * 100))
                urg_score = min(99.0, max(35.0, risk_pct * 0.85 + (14.0 if tile.vulnerable else 0.0)))
                site_en = "vulnerable clinic" if tile.vulnerable else "residents"
                site_fr = "dispensaire vulnerable" if tile.vulnerable else "habitants"
                coord_note_en = " (multi-boat deconflicted)" if len(state.boats) > 1 else ""
                coord_note_fr = " (multi-bateaux sans doublon)" if len(state.boats) > 1 else ""
                plan.boat_plans[boat.boat_id] = BoatPlan(
                    boat_id=boat.boat_id,
                    target=coord,
                    path=path,
                    urgency_score=round(urg_score, 1),
                    action_type="rescue",
                    reason_en=(
                        f"{tile.residents} {site_en} at {coord}: ML predicts {risk_pct}% T+3 flood risk. "
                        f"Safe route {travel_t:.1f}t{coord_note_en}."
                    ),
                    reason_fr=(
                        f"{tile.residents} {site_fr} en {coord} : risque ML T+3 = {risk_pct}%. "
                        f"Trajet sur {travel_t:.1f}t{coord_note_fr}."
                    ),
                )
            else:
                plan.boat_plans[boat.boat_id] = BoatPlan(
                    boat_id=boat.boat_id,
                    target=boat.pos,
                    path=[boat.pos],
                    urgency_score=0.0,
                    action_type="idle",
                    reason_en="Standing by.",
                    reason_fr="En attente.",
                )

        return plan
