"""Baseline AI agents: Random (M3 benchmark) and Tier 0 Greedy — strictly water-navigable."""

from __future__ import annotations

import random
from typing import TYPE_CHECKING

from ..core.entities import AIPlan, BoatPlan
from .base import BaseAI, best_water_path_to_tile, bfs_shortest_path, build_override_plan, manhattan, nearest_shelter

if TYPE_CHECKING:
    from ..core.game_state import GameState


class RandomBaselineAI(BaseAI):
    """Random agent used solely as lower-bound baseline in M3 evaluation."""

    tier = -1
    name_en = "Random Baseline"
    name_fr = "Baseline Aleatoire"

    def __init__(self, seed: int = 123) -> None:
        self._rng = random.Random(seed)

    def plan_turn(self, state: "GameState") -> AIPlan:
        grid = state.grid
        plan = AIPlan(model_tier=self.tier, model_name_en=self.name_en, model_name_fr=self.name_fr)
        occupied = grid.occupied_tiles()
        docks = grid.shelter_dock_tiles()

        for boat in state.boats:
            if boat.override_target is not None:
                plan.boat_plans[boat.boat_id] = build_override_plan(grid, boat, use_astar=False)
                continue

            path = None
            target = boat.pos
            act = "idle"
            if boat.is_full and docks and self._rng.random() < 0.55:
                dock = self._rng.choice(docks)
                p = bfs_shortest_path(grid, boat.pos, dock)
                if p:
                    path, target, act = p, dock, "shelter"
            elif occupied and self._rng.random() < 0.55:
                tile = self._rng.choice(occupied)
                p, _ = best_water_path_to_tile(grid, boat.pos, (tile.x, tile.y), use_astar=False)
                if p:
                    path, target, act = p, (tile.x, tile.y), "rescue"

            if path is None:
                cur = boat.pos
                path = [cur]
                for _ in range(boat.moves_per_turn):
                    nbs = grid.navigable_neighbors4(cur[0], cur[1])
                    if not nbs:
                        break
                    nxt = self._rng.choice(nbs)
                    cur = (nxt.x, nxt.y)
                    path.append(cur)
                target = cur
                act = "idle"

            plan.boat_plans[boat.boat_id] = BoatPlan(
                boat_id=boat.boat_id,
                target=target,
                path=path,
                urgency_score=10.0,
                action_type=act,
                reason_en=f"Random water route to {target}.",
                reason_fr=f"Trajet aleatoire sur eau vers {target}.",
            )
        return plan


class GreedyBaselineAI(BaseAI):
    """Tier 0 starter model: targets nearest water-reachable resident group (ignores flood risk)."""

    tier = 0
    name_en = "Tier 0 — Greedy Baseline"
    name_fr = "Tier 0 — Baseline Glouton"

    def plan_turn(self, state: "GameState") -> AIPlan:
        grid = state.grid
        plan = AIPlan(model_tier=self.tier, model_name_en=self.name_en, model_name_fr=self.name_fr)
        occupied = grid.occupied_tiles()

        for boat in state.boats:
            if boat.override_target is not None:
                plan.boat_plans[boat.boat_id] = build_override_plan(grid, boat, use_astar=False)
                continue

            # Find water-reachable resident groups
            reachable = []
            for tile in occupied:
                path, cost = best_water_path_to_tile(grid, boat.pos, (tile.x, tile.y), use_astar=False)
                if path is not None:
                    reachable.append((tile, path, cost))

            if boat.is_full or (boat.passengers > 0 and not reachable):
                sh_coord, path, _ = nearest_shelter(grid, boat.pos, use_astar=False)
                plan.boat_plans[boat.boat_id] = BoatPlan(
                    boat_id=boat.boat_id,
                    target=sh_coord,
                    path=path,
                    urgency_score=50.0,
                    action_type="shelter",
                    reason_en=f"Returning {boat.passengers}/{boat.capacity} to nearest shelter dock.",
                    reason_fr=f"Retour de {boat.passengers}/{boat.capacity} vers l'embarcadere le plus proche.",
                )
                continue

            if not reachable:
                plan.boat_plans[boat.boat_id] = BoatPlan(
                    boat_id=boat.boat_id,
                    target=boat.pos,
                    path=[boat.pos],
                    urgency_score=0.0,
                    action_type="idle",
                    reason_en="No flooded residents reachable by water yet (dry tiles impassable).",
                    reason_fr="Aucun habitant accessible par eau (zones seches inaccessibles en bateau).",
                )
                continue

            # Greedy choice: strictly closest water-reachable resident tile
            nearest, path, _ = min(reachable, key=lambda item: (manhattan(boat.pos, (item[0].x, item[0].y)), -item[0].residents))
            target = (nearest.x, nearest.y)
            dist = len(path) - 1
            plan.boat_plans[boat.boat_id] = BoatPlan(
                boat_id=boat.boat_id,
                target=target,
                path=path,
                urgency_score=min(99.0, max(15.0, 75.0 - dist * 4.0)),
                action_type="rescue",
                reason_en=f"Nearest water-accessible group at {target} ({dist} tiles). Ignores lethal 85% risk.",
                reason_fr=f"Groupe le plus proche par eau en {target} ({dist} cases). Ignore le seuil mortel 85%.",
            )

        return plan
