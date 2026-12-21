"""Shared AI interface and pathfinding primitives (BFS + Risk-Weighted A*)."""

from __future__ import annotations

import heapq
from abc import ABC, abstractmethod
from collections import deque
from typing import Dict, List, Optional, Tuple, TYPE_CHECKING

from ..core.entities import AIPlan, Boat, BoatPlan, Coord

if TYPE_CHECKING:
    from ..core.game_state import GameState
    from ..core.grid import FloodGrid


def manhattan(a: Coord, b: Coord) -> int:
    return abs(a[0] - b[0]) + abs(a[1] - b[1])


def bfs_shortest_path(grid: "FloodGrid", start: Coord, goal: Coord) -> List[Coord]:
    """Unweighted BFS path ignoring flood depth/currents (used by Greedy Baseline)."""
    if start == goal:
        return [start]
    q: deque[Coord] = deque([start])
    came_from: Dict[Coord, Optional[Coord]] = {start: None}
    while q:
        cur = q.popleft()
        if cur == goal:
            break
        for nb in grid.neighbors4(cur[0], cur[1]):
            npos = (nb.x, nb.y)
            if npos not in came_from:
                came_from[npos] = cur
                q.append(npos)
    if goal not in came_from:
        return [start]
    path: List[Coord] = []
    node: Optional[Coord] = goal
    while node is not None:
        path.append(node)
        node = came_from[node]
    path.reverse()
    return path


def astar_risk_path(
    grid: "FloodGrid",
    start: Coord,
    goal: Coord,
    risk_map: Optional[List[List[float]]] = None,
) -> Tuple[List[Coord], float]:
    """Risk-Weighted A* minimizing actual movement cost (deep water = 2 MP) + risk penalty."""
    if start == goal:
        return [start], 0.0

    pq: List[Tuple[float, float, Coord]] = [(float(manhattan(start, goal)), 0.0, start)]
    g_score: Dict[Coord, float] = {start: 0.0}
    came_from: Dict[Coord, Optional[Coord]] = {start: None}

    while pq:
        _, g_cur, cur = heapq.heappop(pq)
        if cur == goal:
            break
        if g_cur > g_score.get(cur, float("inf")) + 1e-9:
            continue
        for nb in grid.neighbors4(cur[0], cur[1]):
            npos = (nb.x, nb.y)
            step_cost = float(grid.movement_cost(nb.x, nb.y))
            # Mild extra penalty for navigating across near-critical or high-risk water
            if nb.water >= 0.85 and npos != goal:
                step_cost += 0.45
            if risk_map is not None and npos != goal:
                step_cost += 0.30 * risk_map[nb.y][nb.x]
            tentative = g_cur + step_cost
            if tentative < g_score.get(npos, float("inf")):
                g_score[npos] = tentative
                came_from[npos] = cur
                f_val = tentative + float(manhattan(npos, goal))
                heapq.heappush(pq, (f_val, tentative, npos))

    if goal not in came_from:
        return [start], float("inf")

    path: List[Coord] = []
    node: Optional[Coord] = goal
    while node is not None:
        path.append(node)
        node = came_from[node]
    path.reverse()
    return path, g_score[goal]


def nearest_shelter(
    grid: "FloodGrid",
    pos: Coord,
    use_astar: bool = False,
    risk_map: Optional[List[List[float]]] = None,
) -> Tuple[Optional[Coord], List[Coord], float]:
    shelters = grid.shelters()
    if not shelters:
        return None, [pos], float("inf")
    best_coord = None
    best_path: List[Coord] = [pos]
    best_cost = float("inf")
    for sh in shelters:
        sc = (sh.x, sh.y)
        if use_astar:
            path, cost = astar_risk_path(grid, pos, sc, risk_map=risk_map)
        else:
            path = bfs_shortest_path(grid, pos, sc)
            cost = float(len(path) - 1)
        if cost < best_cost:
            best_cost = cost
            best_coord = sc
            best_path = path
    return best_coord, best_path, best_cost


def build_override_plan(
    grid: "FloodGrid",
    boat: Boat,
    use_astar: bool = True,
    risk_map: Optional[List[List[float]]] = None,
) -> BoatPlan:
    assert boat.override_target is not None
    target = boat.override_target
    if use_astar:
        path, _ = astar_risk_path(grid, boat.pos, target, risk_map=risk_map)
    else:
        path = bfs_shortest_path(grid, boat.pos, target)
    return BoatPlan(
        boat_id=boat.boat_id,
        target=target,
        path=path,
        urgency_score=100.0,
        action_type="override",
        reason_en=f"Manual coordinator override to {target}.",
        reason_fr=f"Redirection manuelle du coordinateur vers {target}.",
        is_override=True,
    )


class BaseAI(ABC):
    tier: int = 0
    name_en: str = "Base AI"
    name_fr: str = "IA de Base"

    @abstractmethod
    def plan_turn(self, state: "GameState") -> AIPlan:
        """Compute boat routes, explanations, and optional heatmap for the current turn."""
