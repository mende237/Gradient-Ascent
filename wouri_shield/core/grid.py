"""2D Douala flood grid loader and deterministic hydrological simulation."""

from __future__ import annotations

import json
import math
import random
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

from .entities import Coord, Tile

CONFIG_DIR = Path(__file__).resolve().parent.parent / "config"
LEVELS_DIR = CONFIG_DIR / "levels"


def load_settings() -> Dict[str, Any]:
    with open(CONFIG_DIR / "settings.json", "r", encoding="utf-8") as f:
        return json.load(f)


def list_level_configs() -> List[Dict[str, Any]]:
    settings = load_settings()
    levels = []
    for fname in settings["levels"]:
        with open(LEVELS_DIR / fname, "r", encoding="utf-8") as f:
            levels.append(json.load(f))
    return levels


def load_level_config(level_number: int) -> Dict[str, Any]:
    for cfg in list_level_configs():
        if cfg["number"] == level_number:
            return cfg
    raise ValueError(f"Unknown level number: {level_number}")


class FloodGrid:
    """12x12 urban grid modeling Douala topography, rain, clogged drains, dikes, and Wouri tide."""

    def __init__(
        self,
        width: int,
        height: int,
        tiles: List[List[Tile]],
        level_cfg: Dict[str, Any],
        physics: Dict[str, Any],
        seed: int = 42,
    ) -> None:
        self.width = width
        self.height = height
        self.tiles = tiles  # tiles[y][x]
        self.level_cfg = level_cfg
        self.physics = physics
        self.seed = seed
        self._rng = random.Random(seed)
        self.turn = 0
        self.last_rain_intensity = float(level_cfg["rain_rate"])
        self.last_tide_level = 0.0
        self.last_lost_details: List[Tuple[int, int, int]] = []

    @classmethod
    def from_level_config(
        cls,
        level_cfg: Dict[str, Any],
        settings: Optional[Dict[str, Any]] = None,
        seed: int = 42,
    ) -> "FloodGrid":
        settings = settings or load_settings()
        w = int(settings["game"]["grid_cols"])
        h = int(settings["game"]["grid_rows"])
        physics = settings["flood_physics"]

        road_rows = set(level_cfg.get("road_rows", []))
        road_cols = set(level_cfg.get("road_cols", []))
        canal_tiles = {tuple(p) for p in level_cfg.get("canals", [])}
        high_rows = set(level_cfg.get("high_ground_rows", [0, 1]))
        shore_row = int(level_cfg.get("shoreline_row", 10))
        estuary_rows = set(level_cfg.get("estuary_rows", [11]))
        parks = {tuple(p) for p in level_cfg.get("parks", [])}
        shelters = {tuple(p) for p in level_cfg.get("shelters", [])}
        clinics = {tuple(p) for p in level_cfg.get("clinics", [])}
        houses_t = {tuple(p) for p in level_cfg.get("houses_terracotta", [])}
        houses_z = {tuple(p) for p in level_cfg.get("houses_zinc", [])}
        clogged = {tuple(p) for p in level_cfg.get("clogged_drains", [])}
        clear = {tuple(p) for p in level_cfg.get("clear_drains", [])}
        elev_overrides = {(e["x"], e["y"]): float(e["elev"]) for e in level_cfg.get("elevation_overrides", [])}
        residents_map = {(r["x"], r["y"]): (int(r["count"]), bool(r.get("vulnerable", False))) for r in level_cfg.get("residents", [])}

        canal_min = float(physics.get("canal_min_water", 0.36))

        tiles: List[List[Tile]] = []
        for y in range(h):
            row: List[Tile] = []
            for x in range(w):
                pos = (x, y)
                # Terrain classification
                if y in estuary_rows:
                    terrain = "estuary"
                    elev = 0.0
                elif y == shore_row:
                    terrain = "shoreline"
                    elev = 0.05
                elif pos in canal_tiles:
                    terrain = "canal"
                    elev = max(0.10, 0.30 - y * 0.02)
                elif x in road_cols and y in road_rows:
                    terrain = "road_cross"
                    elev = max(0.20, 0.72 - y * 0.055)
                elif y in road_rows:
                    terrain = "road_h"
                    elev = max(0.20, 0.72 - y * 0.055)
                elif x in road_cols and y < shore_row:
                    terrain = "road_v"
                    elev = max(0.18, 0.76 - y * 0.062)
                elif y in high_rows:
                    terrain = "highground"
                    elev = 0.92 - y * 0.04
                elif pos in parks:
                    terrain = "park"
                    elev = max(0.18, 0.72 - y * 0.062)
                else:
                    terrain = "urban"
                    elev = max(0.15, 0.75 - y * 0.065)

                if pos in elev_overrides:
                    elev = elev_overrides[pos]

                building = None
                if pos in shelters:
                    building = "shelter"
                    elev = max(elev, 0.94)
                elif pos in clinics:
                    building = "clinic"
                elif pos in houses_t:
                    building = "house_terracotta"
                elif pos in houses_z:
                    building = "house_zinc"

                drain = None
                if pos in clogged:
                    drain = "clogged"
                elif pos in clear:
                    drain = "clear"

                res_count, vuln = residents_map.get(pos, (0, False))
                if building == "clinic":
                    vuln = True

                # Initial water state (flooded canals + low-lying streets near estuary/drains)
                water = 0.0
                if terrain == "estuary":
                    water = 1.0
                elif terrain == "shoreline":
                    water = 0.88
                elif terrain == "canal":
                    water = canal_min
                elif terrain != "highground" and building != "shelter":
                    if y >= shore_row - 2:
                        water = max(water, 0.20 + 0.30 * float(level_cfg.get("tide_strength", 0.04)))
                    if drain == "clogged":
                        water = max(water, 0.28)
                    else:
                        for cx, cy in clogged:
                            if abs(cx - x) + abs(cy - y) == 1:
                                water = max(water, 0.20)
                        for kx, ky in canal_tiles:
                            if abs(kx - x) + abs(ky - y) == 1 and y >= 2:
                                water = max(water, 0.19)

                row.append(
                    Tile(
                        x=x,
                        y=y,
                        terrain=terrain,
                        elevation=round(elev, 3),
                        water=round(water, 3),
                        building=building,
                        drain=drain,
                        residents=res_count,
                        vulnerable=vuln,
                    )
                )
            tiles.append(row)

        return cls(w, h, tiles, level_cfg, physics, seed=seed)

    def in_bounds(self, x: int, y: int) -> bool:
        return 0 <= x < self.width and 0 <= y < self.height

    def get(self, x: int, y: int) -> Tile:
        return self.tiles[y][x]

    def neighbors4(self, x: int, y: int) -> List[Tile]:
        out = []
        for dx, dy in ((0, -1), (1, 0), (0, 1), (-1, 0)):
            nx, ny = x + dx, y + dy
            if self.in_bounds(nx, ny):
                out.append(self.tiles[ny][nx])
        return out

    def all_tiles(self) -> List[Tile]:
        return [t for row in self.tiles for t in row]

    def shelters(self) -> List[Tile]:
        return [t for t in self.all_tiles() if t.is_shelter]

    def occupied_tiles(self) -> List[Tile]:
        return [t for t in self.all_tiles() if t.residents > 0]

    def total_remaining_residents(self) -> int:
        return sum(t.residents for t in self.all_tiles())

    def min_boat_water(self) -> float:
        return float(self.physics.get("min_boat_water", 0.18))

    def is_boat_navigable(self, x: int, y: int) -> bool:
        """A rescue boat can ONLY sail where water depth >= min_boat_water (cannot drive on dry land!)."""
        if not self.in_bounds(x, y):
            return False
        t = self.tiles[y][x]
        if t.is_high_ground:
            return False
        return t.water >= self.min_boat_water() or t.is_canal or t.is_estuary

    def navigable_neighbors4(self, x: int, y: int) -> List[Tile]:
        return [nb for nb in self.neighbors4(x, y) if self.is_boat_navigable(nb.x, nb.y)]

    def shelter_dock_tiles(self) -> List[Coord]:
        """Navigable water tiles orthogonally adjacent to a dry high-ground Shelter."""
        docks: List[Coord] = []
        seen = set()
        for sh in self.shelters():
            for nb in self.neighbors4(sh.x, sh.y):
                pos = (nb.x, nb.y)
                if pos not in seen and self.is_boat_navigable(nb.x, nb.y):
                    seen.add(pos)
                    docks.append(pos)
        return docks

    def rescue_access_tiles(self, tx: int, ty: int) -> List[Coord]:
        """Navigable water tiles from which a boat can rescue residents at (tx, ty) (on-tile or curb-adjacent)."""
        pts: List[Coord] = []
        if self.is_boat_navigable(tx, ty):
            pts.append((tx, ty))
        for nb in self.neighbors4(tx, ty):
            if self.is_boat_navigable(nb.x, nb.y):
                pts.append((nb.x, nb.y))
        return pts

    def movement_cost(self, x: int, y: int) -> int:
        """Movement points required to enter navigable tile (x, y). Deep floodwaters slow boats (cost 2)."""
        t = self.get(x, y)
        if t.terrain == "estuary":
            return 2
        if t.water >= float(self.physics["deep_water_threshold"]):
            return 2
        return 1

    def clone(self) -> "FloodGrid":
        new_tiles = [[t.clone() for t in row] for row in self.tiles]
        g = FloodGrid(
            self.width,
            self.height,
            new_tiles,
            self.level_cfg,
            self.physics,
            seed=self.seed,
        )
        g.turn = self.turn
        g.last_rain_intensity = self.last_rain_intensity
        g.last_tide_level = self.last_tide_level
        g._rng.setstate(self._rng.getstate())
        return g

    def tide_factor(self, turn_num: int) -> float:
        """Smooth tidal surge curve peaking near tide_peak_turn (Wouri estuary cycle)."""
        peak = float(self.level_cfg.get("tide_peak_turn", 12))
        sigma = 4.5
        return 0.35 + 0.65 * math.exp(-0.5 * ((turn_num - peak) / sigma) ** 2)

    def step_flood(self) -> Tuple[int, List[Coord]]:
        """Advance hydrological simulation by 1 turn.
        Returns (residents_lost_this_turn, lost_tile_coords).
        """
        self.turn += 1
        p = self.physics
        base_rain = float(self.level_cfg["rain_rate"])
        # Small deterministic weather pulse (+/- 15%) for realistic storm bursts
        rain_pulse = 0.88 + 0.28 * self._rng.random()
        rain = base_rain * rain_pulse
        self.last_rain_intensity = rain

        tide_strength = float(self.level_cfg.get("tide_strength", 0.04))
        tide_wave = tide_strength * self.tide_factor(self.turn)
        self.last_tide_level = tide_wave

        shore_row = int(self.level_cfg.get("shoreline_row", 10))
        deltas = [[0.0 for _ in range(self.width)] for _ in range(self.height)]

        # 1. Direct rainfall + Wouri tidal push + drain effects
        for y in range(self.height):
            for x in range(self.width):
                t = self.tiles[y][x]
                if t.is_estuary:
                    continue
                if t.is_high_ground:
                    # High ground naturally sheds rainwater
                    deltas[y][x] -= 0.04
                    continue

                # Rainfall accumulates faster in lower elevations
                rain_add = rain * (1.20 - 0.55 * t.elevation)
                if t.has_dike:
                    rain_add *= float(p["dike_rain_multiplier"])
                deltas[y][x] += rain_add

                # Tidal surge pushing north from Wouri shoreline
                dist_shore = max(0, shore_row - y)
                if dist_shore <= 3:
                    tide_push = tide_wave * (0.85 ** (dist_shore - 1)) * max(0.25, 1.0 - t.elevation)
                    if t.has_dike:
                        tide_push *= float(p["dike_inflow_multiplier"])
                    deltas[y][x] += tide_push

                # Storm drain mechanics (signature Douala hydrology)
                if t.drain == "clogged":
                    deltas[y][x] += float(p["clogged_drain_surge"])
                    for nb in self.neighbors4(x, y):
                        if not nb.is_high_ground and not nb.is_estuary:
                            n_add = float(p["clogged_drain_neighbor_surge"])
                            if nb.has_dike:
                                n_add *= float(p["dike_inflow_multiplier"])
                            deltas[nb.y][nb.x] += n_add
                elif t.drain == "clear":
                    deltas[y][x] -= float(p["clear_drain_reduction"])
                    for nb in self.neighbors4(x, y):
                        if not nb.is_high_ground and not nb.is_estuary:
                            deltas[nb.y][nb.x] -= float(p["clear_drain_neighbor_reduction"])

        # 2. Downhill water flow between neighboring tiles (surface head = elevation + water)
        flow_rate = float(p["flow_rate"])
        for y in range(self.height):
            for x in range(self.width):
                t = self.tiles[y][x]
                if t.water <= 0.05 or t.is_high_ground:
                    continue
                head_t = t.elevation + t.water
                for nb in self.neighbors4(x, y):
                    if nb.is_high_ground or nb.is_estuary:
                        continue
                    head_nb = nb.elevation + nb.water
                    diff = head_t - head_nb
                    if diff > 0.04:
                        transfer = min(t.water * 0.25, diff * flow_rate * 0.25)
                        if nb.has_dike:
                            transfer *= float(p["dike_inflow_multiplier"])
                        deltas[nb.y][nb.x] += transfer
                        if not t.is_estuary:
                            deltas[y][x] -= transfer * 0.65

        # 3. Apply deltas, clamp water, tick dikes, check critical lethal submersion
        crit = float(p["critical_water_level"])
        canal_min = float(p.get("canal_min_water", 0.36))
        lost_total = 0
        lost_coords: List[Coord] = []
        lost_details: List[Tuple[int, int, int]] = []
        for y in range(self.height):
            for x in range(self.width):
                t = self.tiles[y][x]
                if t.terrain == "estuary":
                    t.water = 1.0
                elif t.terrain == "shoreline":
                    t.water = min(1.15, max(0.85, 0.88 + tide_wave * 1.4))
                elif t.is_high_ground:
                    t.water = 0.0
                elif t.is_canal:
                    t.water = round(max(canal_min, min(1.15, t.water + deltas[y][x] * 0.65)), 3)
                else:
                    t.water = round(max(0.0, min(1.2, t.water + deltas[y][x])), 3)

                if t.dike_turns > 0:
                    t.dike_turns -= 1

                if t.residents > 0 and not t.is_shelter and t.water >= crit:
                    cnt = t.residents
                    lost_total += cnt
                    t.casualties += cnt
                    t.residents = 0
                    lost_coords.append((x, y))
                    lost_details.append((x, y, cnt))

        self.last_lost_details = lost_details
        return lost_total, lost_coords

    def can_place_dike(self, x: int, y: int) -> bool:
        if not self.in_bounds(x, y):
            return False
        t = self.get(x, y)
        if t.is_estuary or t.is_high_ground or t.is_canal or t.has_dike:
            return False
        if t.water > float(self.physics["max_water_for_dike"]):
            return False
        return True

    def place_dike(self, x: int, y: int) -> bool:
        if not self.can_place_dike(x, y):
            return False
        t = self.get(x, y)
        t.dike_turns = int(self.physics["dike_duration_turns"])
        # Sandbags push back a small amount of standing surface water
        t.water = round(max(0.0, t.water - 0.12), 3)
        return True

    def can_clear_drain(self, x: int, y: int) -> bool:
        if not self.in_bounds(x, y):
            return False
        return self.get(x, y).drain == "clogged"

    def clear_drain(self, x: int, y: int) -> bool:
        if not self.can_clear_drain(x, y):
            return False
        t = self.get(x, y)
        t.drain = "clear"
        drop = float(self.physics["clear_drain_instant_drop"])
        t.water = round(max(0.0, t.water - drop), 3)
        for nb in self.neighbors4(x, y):
            if not nb.is_estuary and not nb.is_high_ground:
                nb.water = round(max(0.0, nb.water - drop * 0.55), 3)
        return True
