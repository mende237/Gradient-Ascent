"""Realistic 60-FPS procedural water, wave, foam, drain, boat-wake, and tropical rain animations."""

from __future__ import annotations

import math
import random
from typing import Dict, List, Tuple

import pygame

from ..core.entities import Boat, Coord
from ..core.grid import FloodGrid


class WaterFX:
    """Manages smooth floodwater interpolation, waves, shoreline foam, wakes, and Douala rain FX."""

    def __init__(self, cols: int = 12, rows: int = 12, tile_size: int = 50) -> None:
        self.cols = cols
        self.rows = rows
        self.tile_size = tile_size
        self.width = cols * tile_size
        self.height = rows * tile_size

        self.time = 0.0
        self.visual_water: List[List[float]] = [[0.0] * cols for _ in range(rows)]
        self._water_surf = pygame.Surface((self.width, self.height), pygame.SRCALPHA)
        self._fx_surf = pygame.Surface((self.width, self.height), pygame.SRCALPHA)

        # Smooth boat step-by-step glide state: boat_id -> (trail_coords, progress_0_to_len)
        self._boat_trails: Dict[int, List[Coord]] = {}
        self._boat_progress: Dict[int, float] = {}
        self._boat_visual_pos: Dict[int, Tuple[float, float]] = {}

        # Rain particles: [x, y, length, speed]
        self._rng = random.Random(2026)
        self._rain_drops: List[List[float]] = []
        # Concentric splash ripples on water: [px, py, radius, max_radius, alpha]
        self._ripples: List[List[float]] = []
        # Boat wake rings: [px, py, radius, max_radius]
        self._wakes: List[List[float]] = []
        self._wake_timer = 0.0
        self._init_rain(75)

    def _init_rain(self, count: int) -> None:
        self._rain_drops = [
            [
                self._rng.uniform(0, self.width),
                self._rng.uniform(0, self.height),
                self._rng.uniform(10.0, 20.0),
                self._rng.uniform(340.0, 520.0),
            ]
            for _ in range(count)
        ]

    def reset(self, grid: FloodGrid, boats: List[Boat]) -> None:
        self.visual_water = [[grid.tiles[y][x].water for x in range(grid.width)] for y in range(grid.height)]
        self._boat_trails.clear()
        self._boat_progress.clear()
        self._boat_visual_pos = {b.boat_id: (float(b.x), float(b.y)) for b in boats}
        self._ripples.clear()
        self._wakes.clear()
        # Scale rain density to district storm severity
        rain_rate = float(grid.level_cfg.get("rain_rate", 0.06))
        drop_count = int(55 + min(90, rain_rate * 900))
        self._init_rain(drop_count)

    def trigger_boat_trails(self, trails: Dict[int, List[Coord]]) -> None:
        for bid, path in trails.items():
            if len(path) >= 2:
                self._boat_trails[bid] = list(path)
                self._boat_progress[bid] = 0.0

    def update(self, dt: float, grid: FloodGrid, boats: List[Boat]) -> None:
        dt = min(dt, 0.05)
        self.time += dt

        # 1. Smoothly interpolate water depth toward true hydrological level
        lerp_rate = min(1.0, dt * 4.5)
        for y in range(grid.height):
            for x in range(grid.width):
                target_w = grid.tiles[y][x].water
                cur_w = self.visual_water[y][x]
                self.visual_water[y][x] = cur_w + (target_w - cur_w) * lerp_rate

        # 2. Smooth boat glide along traversed turn path
        for b in boats:
            bid = b.boat_id
            if bid in self._boat_trails:
                trail = self._boat_trails[bid]
                segs = len(trail) - 1
                # Glide at ~6.5 tiles/sec
                self._boat_progress[bid] += dt * 6.5
                prog = self._boat_progress[bid]
                if prog >= segs:
                    self._boat_visual_pos[bid] = (float(b.x), float(b.y))
                    del self._boat_trails[bid]
                    del self._boat_progress[bid]
                else:
                    idx = int(prog)
                    frac = prog - idx
                    # Ease-in-out cubic per step
                    smooth = frac * frac * (3.0 - 2.0 * frac)
                    x0, y0 = trail[idx]
                    x1, y1 = trail[idx + 1]
                    vx = x0 + (x1 - x0) * smooth
                    vy = y0 + (y1 - y0) * smooth
                    self._boat_visual_pos[bid] = (vx, vy)
                    # Spawn wake behind gliding boat
                    if self._rng.random() < dt * 16.0:
                        px = (vx + 0.5) * self.tile_size
                        py = (vy + 0.5) * self.tile_size
                        self._wakes.append([px, py, 5.0, 22.0])
            else:
                self._boat_visual_pos[bid] = (float(b.x), float(b.y))

        # Idle wakes for boats floating on water
        self._wake_timer += dt
        if self._wake_timer >= 0.45:
            self._wake_timer = 0.0
            for b in boats:
                if self.visual_water[b.y][b.x] >= 0.22:
                    vx, vy = self._boat_visual_pos.get(b.boat_id, (float(b.x), float(b.y)))
                    self._wakes.append([(vx + 0.5) * self.tile_size, (vy + 0.5) * self.tile_size, 7.0, 24.0])

        # 3. Update expanding boat wake rings
        alive_wakes = []
        for w in self._wakes:
            w[2] += dt * 26.0
            if w[2] < w[3]:
                alive_wakes.append(w)
        self._wakes = alive_wakes

        # 4. Update slanted tropical rain streaks & spawn splash ripples on wet tiles
        wind_x = -0.26
        for drop in self._rain_drops:
            drop[0] += wind_x * drop[3] * dt
            drop[1] += drop[3] * dt
            if drop[1] > self.height or drop[0] < -20:
                # Spawn a water impact ring if drop landed on a flooded or estuary tile
                gx = int(drop[0] // self.tile_size)
                gy = int((drop[1] - 4) // self.tile_size)
                if 0 <= gx < self.cols and 0 <= gy < self.rows:
                    if self.visual_water[gy][gx] >= 0.25 and len(self._ripples) < 36 and self._rng.random() < 0.35:
                        self._ripples.append([
                            max(4.0, min(self.width - 4.0, drop[0])),
                            max(4.0, min(self.height - 4.0, drop[1] - 6)),
                            1.5,
                            self._rng.uniform(7.5, 13.0),
                        ])
                drop[0] = self._rng.uniform(-10, self.width + 80)
                drop[1] = self._rng.uniform(-40, -5)

        alive_ripples = []
        for rp in self._ripples:
            rp[2] += dt * 18.0
            if rp[2] < rp[3]:
                alive_ripples.append(rp)
        self._ripples = alive_ripples

    def get_boat_screen_pos(self, boat: Boat, gx0: int, gy0: int) -> Tuple[float, float]:
        """Return smoothly interpolated top-left tile center + gentle water bob offset."""
        vx, vy = self._boat_visual_pos.get(boat.boat_id, (float(boat.x), float(boat.y)))
        bob = 0.0
        bx_i = max(0, min(self.cols - 1, int(round(vx))))
        by_i = max(0, min(self.rows - 1, int(round(vy))))
        if self.visual_water[by_i][bx_i] >= 0.20:
            bob = math.sin(self.time * 3.6 + boat.boat_id * 1.7) * 1.8
        cx = gx0 + (vx + 0.5) * self.tile_size
        cy = gy0 + (vy + 0.5) * self.tile_size + bob
        return cx, cy

    def draw_water_layer(self, screen: pygame.Surface, gx0: int, gy0: int, grid: FloodGrid) -> None:
        """Render realistic animated floodwater body, shoreline foam, waves, glints & drain swirls."""
        surf = self._water_surf
        surf.fill((0, 0, 0, 0))
        ts = self.tile_size
        t = self.time
        vw = self.visual_water

        for y in range(grid.height):
            for x in range(grid.width):
                tile = grid.tiles[y][x]
                w = vw[y][x]
                tx, ty = x * ts, y * ts

                # --- A. Wouri Estuary & Shoreline living tide waves (rows 10-11) ---
                if tile.is_estuary:
                    # Subtle undulating depth shimmer
                    shimmer = int(16 + 12 * math.sin(t * 2.1 + x * 0.75 + y * 1.3))
                    pygame.draw.rect(surf, (14, 116, 178, shimmer), (tx, ty, ts, ts))

                    # Scrolling translucent wave ribbons
                    for row_off, spd, amp, alpha in ((14, 24.0, 2.5, 95), (30, -18.0, 2.0, 75), (42, 15.0, 1.8, 65)):
                        pts = []
                        for i in range(6):
                            px = tx + (i * ts) // 5
                            phase = (px + t * spd) * 0.09 + y * 1.9
                            py = ty + row_off + math.sin(phase) * amp
                            pts.append((px, py))
                        pygame.draw.lines(surf, (125, 211, 252, alpha), False, pts, 2)

                    # Animated tidal foam lapping against the concrete Wouri quay (shoreline row)
                    if tile.terrain == "shoreline":
                        lap = math.sin(t * 2.6 + x * 0.9) * 3.2
                        foam_y = int(ty + 13 + lap)
                        foam_a = int(135 + 55 * math.sin(t * 2.6 + x * 0.9))
                        pygame.draw.line(surf, (224, 242, 254, foam_a), (tx, foam_y), (tx + ts, foam_y), 2)
                        pygame.draw.line(surf, (186, 230, 253, foam_a // 2), (tx + 4, foam_y + 3), (tx + ts - 4, foam_y + 3), 2)
                    continue

                # --- B. Urban Floodwater depth shading & currents ---
                if w > 0.10:
                    # Continuous color ramp from shallow translucent turquoise -> mid azure -> deep stormy cobalt
                    depth_t = min(1.0, (w - 0.10) / 0.90)
                    r_col = int(56 * (1.0 - depth_t) + 7 * depth_t)
                    g_col = int(186 * (1.0 - depth_t) + 68 * depth_t)
                    b_col = int(242 * (1.0 - depth_t) + 134 * depth_t)
                    base_a = int(42 + 148 * (depth_t ** 0.85))
                    if tile.is_canal:
                        base_a = min(base_a, 95)
                    # Gentle breathing water surface luminescence
                    pulse_a = int(6 * math.sin(t * 2.4 + x * 0.8 + y * 0.6))
                    pad = 4 if tile.is_canal else 0
                    pygame.draw.rect(surf, (r_col, g_col, b_col, max(20, min(205, base_a + pulse_a))), (tx + pad, ty + pad, ts - pad * 2, ts - pad * 2))

                    # Animated wave crests & current flow lines (denser/faster in deeper water!)
                    if w >= 0.30:
                        speed = 18.0 + 22.0 * depth_t
                        crest_a = int(60 + 75 * depth_t)
                        num_waves = 2 if w >= 0.65 else 1
                        for wi in range(num_waves):
                            base_y = ty + (16 + wi * 20 if num_waves == 2 else 25)
                            pts = []
                            for i in range(5):
                                px = tx + 4 + i * ((ts - 8) // 4)
                                py = base_y + math.sin((px + t * speed) * 0.12 + y * 1.4 + wi * 2.1) * (2.2 if w >= 0.65 else 1.5)
                                pts.append((px, py))
                            pygame.draw.lines(surf, (186, 230, 253, crest_a), False, pts, 2)

                    # Specular glint shimmer in deep flood currents (signals 2 MP slow zone!)
                    if w >= 0.65:
                        glint = 0.5 + 0.5 * math.sin(t * 3.8 + x * 2.3 + y * 1.7)
                        if glint > 0.55:
                            ga = int(110 * (glint - 0.55) / 0.45)
                            gx_off = int(10 + 24 * (0.5 + 0.5 * math.sin(t * 1.4 + x + y)))
                            pygame.draw.line(surf, (224, 242, 254, ga), (tx + gx_off, ty + 9), (tx + gx_off + 10, ty + 9), 2)

                    # Soft animated shoreline meniscus / foam along edges touching drier tiles
                    if w >= 0.24:
                        edge_a = int(95 + 45 * math.sin(t * 3.0 + x + y))
                        foam_col = (224, 242, 254, edge_a)
                        lap_px = int(round(math.sin(t * 2.8 + x * 1.1 + y * 0.9) * 1.3))
                        # Top edge
                        if y > 0 and vw[y - 1][x] < 0.16:
                            pygame.draw.line(surf, foam_col, (tx + 2, ty + 2 + max(0, lap_px)), (tx + ts - 2, ty + 2 + max(0, lap_px)), 2)
                        # Bottom edge
                        if y < grid.height - 1 and not grid.tiles[y + 1][x].is_estuary and vw[y + 1][x] < 0.16:
                            pygame.draw.line(surf, foam_col, (tx + 2, ty + ts - 3 - max(0, lap_px)), (tx + ts - 2, ty + ts - 3 - max(0, lap_px)), 2)
                        # Left edge
                        if x > 0 and vw[y][x - 1] < 0.16:
                            pygame.draw.line(surf, foam_col, (tx + 2 + max(0, lap_px), ty + 2), (tx + 2 + max(0, lap_px), ty + ts - 2), 2)
                        # Right edge
                        if x < grid.width - 1 and vw[y][x + 1] < 0.16:
                            pygame.draw.line(surf, foam_col, (tx + ts - 3 - max(0, lap_px), ty + 2), (tx + ts - 3 - max(0, lap_px), ty + ts - 2), 2)

                # --- C. Living Drain Water FX ---
                if tile.drain == "clear":
                    # Contracting cyan drainage vortex rings
                    cx, cy = tx + ts // 2, ty + ts // 2
                    phase = 1.0 - ((t * 0.9 + x * 0.3) % 1.0)
                    rad = max(3, int(phase * 20))
                    a = int(145 * math.sin(phase * math.pi))
                    pygame.draw.circle(surf, (125, 211, 252, a), (cx, cy), rad, 2)
                elif tile.drain == "clogged" and w >= 0.20:
                    # Expanding murky flood-surge ring pulsing outward from clogged drain!
                    cx, cy = tx + ts // 2, ty + ts // 2
                    phase = (t * 0.75 + x * 0.4) % 1.0
                    rad = max(4, int(5 + phase * 22))
                    a = int(130 * (1.0 - phase))
                    pygame.draw.circle(surf, (251, 146, 60, a), (cx, cy), rad, 2)

        screen.blit(surf, (gx0, gy0))

    def draw_wakes_and_rain(self, screen: pygame.Surface, gx0: int, gy0: int) -> None:
        """Draw boat wake ripples, water raindrop impact rings, and tropical rain streaks."""
        surf = self._fx_surf
        surf.fill((0, 0, 0, 0))

        # 1. Expanding boat wake rings
        for px, py, rad, max_r in self._wakes:
            a = int(130 * max(0.0, 1.0 - rad / max_r))
            if a > 4:
                pygame.draw.circle(surf, (224, 242, 254, a), (int(px), int(py)), int(rad), 2)

        # 2. Raindrop splash rings on flooded/estuary water
        for px, py, rad, max_r in self._ripples:
            a = int(140 * max(0.0, 1.0 - rad / max_r))
            if a > 4:
                pygame.draw.circle(surf, (186, 230, 253, a), (int(px), int(py)), int(rad), 1)

        # 3. Slanted Douala tropical rain streaks (crisp, subtle so map stays 100% legible)
        for rx, ry, length, _ in self._rain_drops:
            x1, y1 = int(rx), int(ry)
            x2, y2 = int(rx - length * 0.26), int(ry + length)
            pygame.draw.line(surf, (186, 230, 253, 52), (x1, y1), (x2, y2), 1)

        screen.blit(surf, (gx0, gy0))
