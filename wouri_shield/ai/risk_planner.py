"""Tier 1 AI: Risk-Weighted A* Planner with analytical submersion-urgency scoring."""

from __future__ import annotations

from typing import TYPE_CHECKING

from ..core.entities import AIPlan, BoatPlan, Tile
from .base import BaseAI, best_water_path_to_tile, build_override_plan, nearest_shelter

if TYPE_CHECKING:
    from ..core.game_state import GameState
    from ..core.grid import FloodGrid


def estimate_fill_rate(grid: "FloodGrid", tile: Tile) -> float:
    """Analytical per-turn water rise estimate from rain, elevation, drains & shore proximity."""
    if tile.is_high_ground:
        return 0.0
    p = grid.physics
    rain = float(grid.level_cfg["rain_rate"]) * (1.20 - 0.55 * tile.elevation)
    if tile.has_dike:
        rain *= float(p["dike_rain_multiplier"])

    rate = rain
    shore_row = int(grid.level_cfg.get("shoreline_row", 10))
    dist_shore = max(0, shore_row - tile.y)
    if dist_shore <= 3:
        tide = float(grid.level_cfg.get("tide_strength", 0.04)) * grid.tide_factor(grid.turn + 1)
        tide_push = tide * (0.85 ** (dist_shore - 1)) * max(0.25, 1.0 - tile.elevation)
        if tile.has_dike:
            tide_push *= float(p["dike_inflow_multiplier"])
        rate += tide_push

    if tile.drain == "clogged":
        rate += float(p["clogged_drain_surge"])
    elif tile.drain == "clear":
        rate -= float(p["clear_drain_reduction"])

    for nb in grid.neighbors4(tile.x, tile.y):
        if nb.drain == "clogged":
            rate += float(p["clogged_drain_neighbor_surge"]) * (0.25 if tile.has_dike else 1.0)
        elif nb.drain == "clear":
            rate -= float(p["clear_drain_neighbor_reduction"])

    return max(0.015, rate)


def estimate_turns_to_submersion(grid: "FloodGrid", tile: Tile) -> float:
    crit = float(grid.physics["critical_water_level"])
    margin = max(0.0, crit - tile.water)
    rate = estimate_fill_rate(grid, tile)
    return min(20.0, margin / rate)


class RiskAStarPlannerAI(BaseAI):
    """Tier 1 AI: Avoids deep water currents via Risk-Weighted A* and prioritizes endangered groups."""

    tier = 1
    name_en = "Tier 1 — Risk-Weighted A* Planner"
    name_fr = "Tier 1 — Planificateur A* Risque"

    def plan_turn(self, state: "GameState") -> AIPlan:
        grid = state.grid
        plan = AIPlan(model_tier=self.tier, model_name_en=self.name_en, model_name_fr=self.name_fr)
        occupied = grid.occupied_tiles()
        turns_left = max(1, state.max_turns - state.turn + 1)

        for boat in state.boats:
            if boat.override_target is not None:
                plan.boat_plans[boat.boat_id] = build_override_plan(grid, boat, use_astar=True)
                continue

            sh_coord, sh_path, sh_cost = nearest_shelter(grid, boat.pos, use_astar=True)
            sh_turns = sh_cost / max(1, boat.moves_per_turn)

            # Only return to shelter when full, no residents left, or storm almost over
            should_return = False
            if boat.is_full:
                should_return = True
            elif boat.passengers > 0 and not occupied:
                should_return = True
            elif boat.passengers > 0 and sh_turns >= turns_left - 0.5:
                should_return = True

            if should_return and sh_coord is not None:
                plan.boat_plans[boat.boat_id] = BoatPlan(
                    boat_id=boat.boat_id,
                    target=sh_coord,
                    path=sh_path,
                    urgency_score=82.0,
                    action_type="shelter",
                    reason_en=(
                        f"Returning {boat.passengers}/{boat.capacity} passengers via safe A* route "
                        f"({sh_turns:.1f}t to shelter)."
                    ),
                    reason_fr=(
                        f"Retour de {boat.passengers}/{boat.capacity} passagers par trajet A* sur "
                        f"({sh_turns:.1f}t vers abri)."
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
                    reason_en="Sector clear — no residents remaining.",
                    reason_fr="Secteur securise — plus d'habitants en attente.",
                )
                continue

            # Rank all water-reachable occupied tiles by urgency & reachability before lethal submersion
            best_tile = None
            best_path = [boat.pos]
            best_score = -1e9
            best_ttf = 10.0
            best_travel = 1.0

            for tile in occupied:
                target = (tile.x, tile.y)
                path, cost = best_water_path_to_tile(grid, boat.pos, target, use_astar=True)
                if path is None:
                    continue
                travel_turns = cost / max(1, boat.moves_per_turn)
                # Boats move BEFORE step_flood() each turn!
                flood_steps_before_arrival = max(0.0, travel_turns - 0.85)
                ttf = estimate_turns_to_submersion(grid, tile)

                pickable = min(tile.residents, boat.free_seats)
                vuln_mult = 1.35 if tile.vulnerable else 1.0

                if ttf < flood_steps_before_arrival:
                    score = -30.0 + pickable - travel_turns * 2.0
                else:
                    # Strong urgency boost when water is rising fast toward 85% lethal threshold
                    imminent = 2.2 if ttf <= 3.5 else (1.4 if ttf <= 6.0 else 1.0)
                    score = (pickable * vuln_mult * imminent * (1.2 + 3.0 / max(0.8, ttf))) / (0.6 + 0.65 * travel_turns)

                if score > best_score:
                    best_score = score
                    best_tile = tile
                    best_path = path
                    best_ttf = ttf
                    best_travel = travel_turns

            if best_tile is None:
                if boat.passengers > 0 and sh_coord is not None:
                    plan.boat_plans[boat.boat_id] = BoatPlan(
                        boat_id=boat.boat_id,
                        target=sh_coord,
                        path=sh_path,
                        urgency_score=75.0,
                        action_type="shelter",
                        reason_en=f"Remaining residents on dry land — returning {boat.passengers}/{boat.capacity} to shelter.",
                        reason_fr=f"Autres zones encore seches — depot de {boat.passengers}/{boat.capacity} a l'abri.",
                    )
                else:
                    plan.boat_plans[boat.boat_id] = BoatPlan(
                        boat_id=boat.boat_id,
                        target=boat.pos,
                        path=[boat.pos],
                        urgency_score=0.0,
                        action_type="idle",
                        reason_en="Standing by on navigable canal — remaining homes still dry.",
                        reason_fr="En veille sur le canal — les autres maisons sont encore au sec.",
                    )
                continue
            target = (best_tile.x, best_tile.y)
            urg_pct = min(99.0, max(25.0, 100.0 * (1.0 - min(best_ttf, 8.0) / 9.0) + (12.0 if best_tile.vulnerable else 0.0)))
            site_en = "vulnerable clinic" if best_tile.vulnerable else "residents"
            site_fr = "dispensaire vulnerable" if best_tile.vulnerable else "habitants"
            plan.boat_plans[boat.boat_id] = BoatPlan(
                boat_id=boat.boat_id,
                target=target,
                path=best_path,
                urgency_score=round(urg_pct, 1),
                action_type="rescue",
                reason_en=(
                    f"{best_tile.residents} {site_en} at {target}: ~{best_ttf:.1f}t before submersion. "
                    f"Safe A* route ({best_travel:.1f}t, avoids deep currents)."
                ),
                reason_fr=(
                    f"{best_tile.residents} {site_fr} en {target} : ~{best_ttf:.1f}t avant submersion. "
                    f"Trajet A* sur ({best_travel:.1f}t, evite les courants forts)."
                ),
            )

        return plan
