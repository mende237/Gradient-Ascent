"""Baseline AI agents: Random (for M3 benchmark) and Tier 0 Greedy (starter model)."""

from __future__ import annotations

import random
from typing import TYPE_CHECKING

from ..core.entities import AIPlan, BoatPlan
from .base import BaseAI, bfs_shortest_path, build_override_plan, manhattan, nearest_shelter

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
        shelters = grid.shelters()

        for boat in state.boats:
            if boat.override_target is not None:
                plan.boat_plans[boat.boat_id] = build_override_plan(grid, boat, use_astar=False)
                continue

            # Random wandering or random target selection (weak lower bound)
            if boat.is_full and shelters and self._rng.random() < 0.55:
                sh = self._rng.choice(shelters)
                target = (sh.x, sh.y)
                path = bfs_shortest_path(grid, boat.pos, target)
                act = "shelter"
            elif occupied and self._rng.random() < 0.55:
                tile = self._rng.choice(occupied)
                target = (tile.x, tile.y)
                path = bfs_shortest_path(grid, boat.pos, target)
                act = "rescue"
            else:
                # Random 3-step walk
                cur = boat.pos
                path = [cur]
                for _ in range(boat.moves_per_turn):
                    nbs = grid.neighbors4(cur[0], cur[1])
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
                reason_en=f"Random target {target}.",
                reason_fr=f"Cible aleatoire {target}.",
            )
        return plan


class GreedyBaselineAI(BaseAI):
    """Tier 0 starter model: always goes to the nearest resident group (ignores flood risk)."""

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

            if boat.is_full or (boat.passengers > 0 and not occupied):
                sh_coord, path, _ = nearest_shelter(grid, boat.pos, use_astar=False)
                plan.boat_plans[boat.boat_id] = BoatPlan(
                    boat_id=boat.boat_id,
                    target=sh_coord,
                    path=path,
                    urgency_score=50.0,
                    action_type="shelter",
                    reason_en=f"Boat full ({boat.passengers}/{boat.capacity}): heading straight to nearest shelter.",
                    reason_fr=f"Bateau plein ({boat.passengers}/{boat.capacity}) : retour direct vers l'abri le plus proche.",
                )
                continue

            if not occupied:
                plan.boat_plans[boat.boat_id] = BoatPlan(
                    boat_id=boat.boat_id,
                    target=boat.pos,
                    path=[boat.pos],
                    urgency_score=0.0,
                    action_type="idle",
                    reason_en="All residents rescued or accounted for.",
                    reason_fr="Tous les habitants ont ete evacues.",
                )
                continue

            # Greedy choice: strictly closest occupied tile by Manhattan distance
            nearest = min(occupied, key=lambda t: (manhattan(boat.pos, (t.x, t.y)), -t.residents))
            target = (nearest.x, nearest.y)
            dist = manhattan(boat.pos, target)
            path = bfs_shortest_path(grid, boat.pos, target)
            plan.boat_plans[boat.boat_id] = BoatPlan(
                boat_id=boat.boat_id,
                target=target,
                path=path,
                urgency_score=min(99.0, max(15.0, 75.0 - dist * 5.0)),
                action_type="rescue",
                reason_en=(
                    f"Nearest group at {target} (dist={dist}, {nearest.residents} res). "
                    f"Ignores rising flood risk & deep-water delays."
                ),
                reason_fr=(
                    f"Groupe le plus proche en {target} (dist={dist}, {nearest.residents} hab). "
                    f"Ignore la montee des eaux et les courants profonds."
                ),
            )

        return plan
