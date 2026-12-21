"""Shared AI interface and water-only pathfinding primitives (BFS + Risk-Weighted A*)."""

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


def bfs_shortest_path(grid: "FloodGrid", start: Coord, goal: Coord) -> Optional[List[Coord]]:
    """Unweighted BFS path restricted strictly to water-navigable tiles."""
    if start == goal:
        return [start]
    if not grid.is_boat_navigable(goal[0], goal[1]):
        return None
    q: deque[Coord] = deque([start])
    came_from: Dict[Coord, Optional[Coord]] = {start: None}
    while q:
        cur = q.popleft()
        if cur == goal:
            break
        for nb in grid.navigable_neighbors4(cur[0], cur[1]):
            npos = (nb.x, nb.y)
            if npos not in came_from:
                came_from[npos] = cur
                q.append(npos)
    if goal not in came_from:
        return None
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
) -> Tuple[Optional[List[Coord]], float]:
    """Risk-Weighted A* over water-navigable tiles only (deep currents cost 2 MP)."""
    if start == goal:
        return [start], 0.0
    if not grid.is_boat_navigable(goal[0], goal[1]):
        return None, float("inf")

    pq: List[Tuple[float, float, Coord]] = [(float(manhattan(start, goal)), 0.0, start)]
    g_score: Dict[Coord, float] = {start: 0.0}
    came_from: Dict[Coord, Optional[Coord]] = {start: None}

    while pq:
        _, g_cur, cur = heapq.heappop(pq)
        if cur == goal:
            break
        if g_cur > g_score.get(cur, float("inf")) + 1e-9:
            continue
        for nb in grid.navigable_neighbors4(cur[0], cur[1]):
            npos = (nb.x, nb.y)
            step_cost = float(grid.movement_cost(nb.x, nb.y))
            # Tiny risk tie-breaker so A* prefers safer equally-fast channels without wasting real MP
            if risk_map is not None and npos != goal:
                step_cost += 0.04 * risk_map[nb.y][nb.x]
            tentative = g_cur + step_cost
            if tentative < g_score.get(npos, float("inf")):
                g_score[npos] = tentative
                came_from[npos] = cur
                f_val = tentative + float(manhattan(npos, goal))
                heapq.heappush(pq, (f_val, tentative, npos))

    if goal not in came_from:
        return None, float("inf")

    path: List[Coord] = []
    node: Optional[Coord] = goal
    while node is not None:
        path.append(node)
        node = came_from[node]
    path.reverse()
    true_cost = float(sum(grid.movement_cost(x, y) for x, y in path[1:]))
    return path, true_cost


def best_water_path_to_tile(
    grid: "FloodGrid",
    start: Coord,
    target_tile: Coord,
    use_astar: bool = True,
    risk_map: Optional[List[List[float]]] = None,
) -> Tuple[Optional[List[Coord]], float]:
    """Find best navigable water path to (or orthogonally adjacent to) target_tile."""
    access = grid.rescue_access_tiles(target_tile[0], target_tile[1])
    if not access:
        return None, float("inf")
    best_path: Optional[List[Coord]] = None
    best_cost = float("inf")
    for dock in access:
        if use_astar:
            path, cost = astar_risk_path(grid, start, dock, risk_map=risk_map)
        else:
            path = bfs_shortest_path(grid, start, dock)
            cost = float(len(path) - 1) if path is not None else float("inf")
        if path is not None and cost < best_cost:
            best_cost = cost
            best_path = path
    return best_path, best_cost


def nearest_shelter(
    grid: "FloodGrid",
    pos: Coord,
    use_astar: bool = False,
    risk_map: Optional[List[List[float]]] = None,
) -> Tuple[Optional[Coord], List[Coord], float]:
    """Route strictly on navigable water to the closest shelter landing dock."""
    docks = grid.shelter_dock_tiles()
    if not docks:
        return None, [pos], float("inf")
    best_coord = None
    best_path: List[Coord] = [pos]
    best_cost = float("inf")
    for dock in docks:
        if use_astar:
            path, cost = astar_risk_path(grid, pos, dock, risk_map=risk_map)
        else:
            path = bfs_shortest_path(grid, pos, dock)
            cost = float(len(path) - 1) if path is not None else float("inf")
        if path is not None and cost < best_cost:
            best_cost = cost
            best_coord = dock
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
    path, _ = best_water_path_to_tile(grid, boat.pos, target, use_astar=use_astar, risk_map=risk_map)
    if path is None:
        path = [boat.pos]
    return BoatPlan(
        boat_id=boat.boat_id,
        target=target,
        path=path,
        urgency_score=100.0,
        action_type="override",
        reason_en=f"Manual coordinator override via water to {target}.",
        reason_fr=f"Redirection manuelle par voie navigable vers {target}.",
        is_override=True,
    )


class BaseAI(ABC):
    tier: int = 0
    name_en: str = "Base AI"
    name_fr: str = "IA de Base"

    @abstractmethod
    def plan_turn(self, state: "GameState") -> AIPlan:
        """Compute water-navigable boat routes, explanations, and optional heatmap."""
