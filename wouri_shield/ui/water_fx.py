"""Realistic 60-FPS procedural water, depth-tiered shading, building submersion, waves, wakes & rain FX."""

from __future__ import annotations

import math
import random
from typing import Dict, List, Tuple

import pygame

from ..core.entities import Boat, Coord
from ..core.grid import FloodGrid


class WaterFX:
    """Manages smooth water interpolation, depth-tiered rendering, building submersion, wakes & rain."""

    def __init__(self, cols: int = 16, rows: int = 11, tile_size: int = 54) -> None:
        self.cols = cols
        self.rows = rows
        self.tile_size = tile_size
        self.width = cols * tile_size
        self.height = rows * tile_size

        self.time = 0.0
        self.visual_water: List[List[float]] = [[0.0] * cols for _ in range(rows)]
        self._water_surf = pygame.Surface((self.width, self.height), pygame.SRCALPHA)
        self._submerge_surf = pygame.Surface((self.width, self.height), pygame.SRCALPHA)
        self._fx_surf = pygame.Surface((self.width, self.height), pygame.SRCALPHA)

        # Smooth boat step-by-step glide state: boat_id -> (trail_coords, progress)
        self._boat_trails: Dict[int, List[Coord]] = {}
        self._boat_progress: Dict[int, float] = {}
        self._boat_visual_pos: Dict[int, Tuple[float, float]] = {}

        # Rain particles: [x, y, length, speed]
        self._rng = random.Random(2026)
        self._rain_drops: List[List[float]] = []
        # Concentric splash ripples on water: [px, py, radius, max_radius]
        self._ripples: List[List[float]] = []
        # Boat wake rings: [px, py, radius, max_radius]
        self._wakes: List[List[float]] = []
        self._wake_timer = 0.0

        # Dramatic casualty/drowning FX: shockwave rings, burst particles, floating popups, shake & red flash
        # shockwave: [px, py, age, duration, max_radius]
        self._casualty_rings: List[List[float]] = []
        # particle: [px, py, vx, vy, age, duration, color_idx]
        self._casualty_particles: List[List[float]] = []
        # popup: [px, py, count, age, duration]
        self._casualty_popups: List[List[float]] = []
        self._shake_timer = 0.0
        self._flash_timer = 0.0

        self._init_rain(85)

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
        self._casualty_rings.clear()
        self._casualty_particles.clear()
        self._casualty_popups.clear()
        self._shake_timer = 0.0
        self._flash_timer = 0.0
        rain_rate = float(grid.level_cfg.get("rain_rate", 0.06))
        drop_count = int(60 + min(95, rain_rate * 950))
        self._init_rain(drop_count)

    def trigger_boat_trails(self, trails: Dict[int, List[Coord]]) -> None:
        for bid, path in trails.items():
            if len(path) >= 2:
                self._boat_trails[bid] = list(path)
                self._boat_progress[bid] = 0.0

    def trigger_casualties(self, lost_details: List[Tuple[int, int, int]]) -> None:
        """Spawn shockwave rings, splash burst particles, floating -N popup, shake & flash on drowning."""
        if not lost_details:
            return
        self._shake_timer = 0.38
        self._flash_timer = 0.65
        for gx, gy, count in lost_details:
            px = (gx + 0.5) * self.tile_size
            py = (gy + 0.5) * self.tile_size
            # Two staggered crimson shockwaves radiating from the submerged house
            self._casualty_rings.append([px, py, 0.0, 1.35, self.tile_size * 1.45])
            self._casualty_rings.append([px, py, -0.18, 1.35, self.tile_size * 1.15])
            # Floating "-N" casualty callout
            self._casualty_popups.append([px, py - 10.0, float(count), 0.0, 2.0])
            # Burst of crimson alert + white water-splash droplets
            for i in range(16):
                ang = (2.0 * math.pi * i / 16.0) + self._rng.uniform(-0.18, 0.18)
                spd = self._rng.uniform(42.0, 108.0)
                col_idx = 0 if i % 3 != 0 else 1  # 0 = crimson, 1 = splash foam white/cyan
                self._casualty_particles.append([
                    px,
                    py,
                    math.cos(ang) * spd,
                    math.sin(ang) * spd - 14.0,
                    0.0,
                    self._rng.uniform(0.55, 0.95),
                    float(col_idx),
                ])

    def get_shake_offset(self) -> Tuple[int, int]:
        """Return subtle decaying camera shake (dx, dy) during a casualty impact."""
        if self._shake_timer <= 0.0:
            return 0, 0
        mag = 5.0 * (self._shake_timer / 0.38)
        dx = int(round(math.sin(self.time * 62.0) * mag))
        dy = int(round(math.cos(self.time * 54.0) * mag))
        return dx, dy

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
                self._boat_progress[bid] += dt * 7.0
                prog = self._boat_progress[bid]
                if prog >= segs:
                    self._boat_visual_pos[bid] = (float(b.x), float(b.y))
                    del self._boat_trails[bid]
                    del self._boat_progress[bid]
                else:
                    idx = int(prog)
                    frac = prog - idx
                    smooth = frac * frac * (3.0 - 2.0 * frac)
                    x0, y0 = trail[idx]
                    x1, y1 = trail[idx + 1]
                    vx = x0 + (x1 - x0) * smooth
                    vy = y0 + (y1 - y0) * smooth
                    self._boat_visual_pos[bid] = (vx, vy)
                    if self._rng.random() < dt * 16.0:
                        self._wakes.append([(vx + 0.5) * self.tile_size, (vy + 0.5) * self.tile_size, 5.0, 23.0])
            else:
                self._boat_visual_pos[bid] = (float(b.x), float(b.y))

        # Idle wakes for boats floating on water
        self._wake_timer += dt
        if self._wake_timer >= 0.45:
            self._wake_timer = 0.0
            for b in boats:
                if self.visual_water[b.y][b.x] >= 0.18:
                    vx, vy = self._boat_visual_pos.get(b.boat_id, (float(b.x), float(b.y)))
                    self._wakes.append([(vx + 0.5) * self.tile_size, (vy + 0.5) * self.tile_size, 7.0, 24.0])

        self._wakes = [[w[0], w[1], w[2] + dt * 26.0, w[3]] for w in self._wakes if w[2] + dt * 26.0 < w[3]]

        # 3. Slanted Douala rain streaks & water impact rings
        wind_x = -0.26
        for drop in self._rain_drops:
            drop[0] += wind_x * drop[3] * dt
            drop[1] += drop[3] * dt
            if drop[1] > self.height or drop[0] < -20:
                gx = int(drop[0] // self.tile_size)
                gy = int((drop[1] - 4) // self.tile_size)
                if 0 <= gx < self.cols and 0 <= gy < self.rows:
                    if self.visual_water[gy][gx] >= 0.18 and len(self._ripples) < 40 and self._rng.random() < 0.35:
                        self._ripples.append([
                            max(4.0, min(self.width - 4.0, drop[0])),
                            max(4.0, min(self.height - 4.0, drop[1] - 6)),
                            1.5,
                            self._rng.uniform(7.5, 13.5),
                        ])
                drop[0] = self._rng.uniform(-10, self.width + 80)
                drop[1] = self._rng.uniform(-40, -5)

        self._ripples = [[rp[0], rp[1], rp[2] + dt * 18.0, rp[3]] for rp in self._ripples if rp[2] + dt * 18.0 < rp[3]]

        # 4. Update casualty shockwaves, splash burst particles, floating popups & screen flash/shake
        if self._shake_timer > 0.0:
            self._shake_timer = max(0.0, self._shake_timer - dt)
        if self._flash_timer > 0.0:
            self._flash_timer = max(0.0, self._flash_timer - dt)

        self._casualty_rings = [
            [r[0], r[1], r[2] + dt, r[3], r[4]]
            for r in self._casualty_rings
            if r[2] + dt < r[3]
        ]
        alive_p = []
        for p in self._casualty_particles:
            age = p[4] + dt
            if age < p[5]:
                drag = max(0.0, 1.0 - dt * 2.8)
                p[0] += p[2] * dt
                p[1] += p[3] * dt
                p[2] *= drag
                p[3] = p[3] * drag + 45.0 * dt  # subtle gravity arc
                p[4] = age
                alive_p.append(p)
        self._casualty_particles = alive_p
        self._casualty_popups = [
            [pop[0], pop[1] - dt * 22.0, pop[2], pop[3] + dt, pop[4]]
            for pop in self._casualty_popups
            if pop[3] + dt < pop[4]
        ]

    def get_boat_screen_pos(self, boat: Boat, gx0: int, gy0: int) -> Tuple[float, float]:
        vx, vy = self._boat_visual_pos.get(boat.boat_id, (float(boat.x), float(boat.y)))
        bob = 0.0
        bx_i = max(0, min(self.cols - 1, int(round(vx))))
        by_i = max(0, min(self.rows - 1, int(round(vy))))
        w = self.visual_water[by_i][bx_i]
        if w >= 0.18:
            # Stronger choppy bobbing in deep flood currents!
            amp = 2.6 if w >= 0.62 else 1.5
            bob = math.sin(self.time * (4.4 if w >= 0.62 else 3.2) + boat.boat_id * 1.7) * amp
        return gx0 + (vx + 0.5) * self.tile_size, gy0 + (vy + 0.5) * self.tile_size + bob

    @staticmethod
    def _depth_rgba(w: float, min_nav: float, deep_thr: float, crit_thr: float) -> Tuple[int, int, int, int]:
        """4 unmistakable visual water depth tiers matching exact gameplay physics."""
        if w < min_nav:
            # Damp puddles only (< 18%, NOT navigable)
            return (125, 211, 252, int(24 + 26 * (w / max(0.01, min_nav))))
        if w < deep_thr:
            # Shallow Navigable (18% .. 61%, 1 MP) -> bright translucent turquoise-azure
            u = (w - min_nav) / max(0.01, deep_thr - min_nav)
            r = int(42 * (1 - u) + 14 * u)
            g = int(184 * (1 - u) + 132 * u)
            b = int(228 * (1 - u) + 198 * u)
            a = int(86 + 52 * u)
            return (r, g, b, a)
        if w < crit_thr:
            # Deep Surging Current (62% .. 84%, 2 MP slow) -> deep stormy cobalt-indigo
            u = (w - deep_thr) / max(0.01, crit_thr - deep_thr)
            r = int(12 * (1 - u) + 10 * u)
            g = int(88 * (1 - u) + 46 * u)
            b = int(166 * (1 - u) + 124 * u)
            a = int(152 + 38 * u)
            return (r, g, b, a)
        # Lethal Submerged (>= 85%, FATAL) -> dark abyssal navy with subtle crimson warning depth
        return (16, 26, 86, 206)

    def draw_water_layer(
        self,
        screen: pygame.Surface,
        gx0: int,
        gy0: int,
        grid: FloodGrid,
        highlight_navigable: bool = False,
    ) -> None:
        """Render 4-tier water depth shading, puddles, foam, directional deep currents & drain FX."""
        surf = self._water_surf
        surf.fill((0, 0, 0, 0))
        ts = self.tile_size
        t = self.time
        vw = self.visual_water

        min_nav = grid.min_boat_water()
        deep_thr = float(grid.physics["deep_water_threshold"])
        crit_thr = float(grid.physics["critical_water_level"])

        for y in range(grid.height):
            for x in range(grid.width):
                tile = grid.tiles[y][x]
                w = vw[y][x]
                tx, ty = x * ts, y * ts

                # --- A. Wouri Estuary & Shoreline living tide waves ---
                if tile.is_estuary:
                    shimmer = int(16 + 12 * math.sin(t * 2.1 + x * 0.75 + y * 1.3))
                    pygame.draw.rect(surf, (14, 116, 178, shimmer), (tx, ty, ts, ts))
                    for row_off, spd, amp, alpha in ((14, 24.0, 2.5, 95), (30, -18.0, 2.0, 75), (44, 15.0, 1.8, 65)):
                        pts = []
                        for i in range(6):
                            px = tx + (i * ts) // 5
                            py = ty + row_off + math.sin((px + t * spd) * 0.09 + y * 1.9) * amp
                            pts.append((px, py))
                        pygame.draw.lines(surf, (125, 211, 252, alpha), False, pts, 2)
                    if tile.terrain == "shoreline":
                        lap = math.sin(t * 2.6 + x * 0.9) * 3.4
                        foam_y = int(ty + 13 + lap)
                        foam_a = int(145 + 55 * math.sin(t * 2.6 + x * 0.9))
                        pygame.draw.line(surf, (224, 242, 254, foam_a), (tx, foam_y), (tx + ts, foam_y), 2)
                        pygame.draw.line(surf, (186, 230, 253, foam_a // 2), (tx + 4, foam_y + 3), (tx + ts - 4, foam_y + 3), 2)
                    continue

                # --- B. Damp Puddles (< 18%: visibly wet, clearly NOT deep enough for a boat) ---
                if 0.06 <= w < min_nav and not tile.is_canal:
                    puddle_r = int(5 + 9 * (w / min_nav))
                    pa = int(42 + 38 * (w / min_nav))
                    pygame.draw.ellipse(surf, (125, 211, 252, pa), (tx + ts // 2 - puddle_r, ty + ts - puddle_r - 6, puddle_r * 2, max(6, puddle_r)))
                    pygame.draw.ellipse(surf, (186, 230, 253, pa // 2), (tx + 10, ty + 14, max(8, puddle_r), max(5, puddle_r // 2)))
                    continue

                # --- C. Navigable / Deep / Lethal Floodwater (>= 18% or Canal) ---
                if w >= min_nav or tile.is_canal:
                    r_c, g_c, b_c, base_a = self._depth_rgba(w, min_nav, deep_thr, crit_thr)
                    if tile.is_canal and w < deep_thr:
                        base_a = min(base_a, 92)
                    pulse_a = int(6 * math.sin(t * 2.4 + x * 0.8 + y * 0.6))
                    pad = 4 if tile.is_canal else 0
                    pygame.draw.rect(
                        surf,
                        (r_c, g_c, b_c, max(25, min(220, base_a + pulse_a))),
                        (tx + pad, ty + pad, ts - pad * 2, ts - pad * 2),
                    )

                    # Animated wave crests scaled sharply by water depth
                    if w >= crit_thr:
                        # LETHAL (>= 85%): Heavy churning whitecaps + subtle crimson undertow pulse
                        for wi in range(3):
                            base_y = ty + 11 + wi * 15
                            pts = [
                                (tx + 3 + i * ((ts - 6) // 4), base_y + math.sin((tx + i * 12 + t * 48.0) * 0.14 + y + wi * 2.0) * 2.8)
                                for i in range(5)
                            ]
                            pygame.draw.lines(surf, (224, 242, 254, 155), False, pts, 2)
                        warn_a = int(32 + 24 * math.sin(t * 4.5 + x + y))
                        pygame.draw.rect(surf, (239, 68, 68, warn_a), (tx + 1, ty + 1, ts - 2, ts - 2), width=2)
                    elif w >= deep_thr:
                        # DEEP CURRENT (62%..84%, 2 MP): Fast choppy twin wave crests + flowing current streaks
                        for wi in range(2):
                            base_y = ty + 16 + wi * 20
                            pts = [
                                (tx + 4 + i * ((ts - 8) // 4), base_y + math.sin((tx + i * 11 + t * 36.0) * 0.13 + y * 1.4 + wi * 2.1) * 2.4)
                                for i in range(5)
                            ]
                            pygame.draw.lines(surf, (186, 230, 253, 130), False, pts, 2)
                        # Animated directional surge glints
                        gx_off = int(((t * 26.0 + x * 17 + y * 11) % (ts - 16)) + 4)
                        pygame.draw.line(surf, (224, 242, 254, 115), (tx + gx_off, ty + 8), (tx + gx_off + 11, ty + 8), 2)
                    else:
                        # SHALLOW NAVIGABLE (18%..61%, 1 MP): Gentle turquoise ripples
                        base_y = ty + 27
                        pts = [
                            (tx + 6 + i * ((ts - 12) // 4), base_y + math.sin((tx + i * 10 + t * 18.0) * 0.11 + y * 1.3) * 1.4)
                            for i in range(5)
                        ]
                        pygame.draw.lines(surf, (186, 230, 253, 82), False, pts, 2)

                    # Animated shoreline foam along edges bordering dry/non-navigable tiles (< 18%)
                    edge_a = int(110 + 50 * math.sin(t * 3.0 + x + y))
                    foam_col = (224, 242, 254, edge_a)
                    lap_px = int(round(math.sin(t * 2.8 + x * 1.1 + y * 0.9) * 1.3))
                    if y > 0 and vw[y - 1][x] < min_nav and not grid.tiles[y - 1][x].is_canal:
                        pygame.draw.line(surf, foam_col, (tx + 2, ty + 2 + max(0, lap_px)), (tx + ts - 2, ty + 2 + max(0, lap_px)), 2)
                    if y < grid.height - 1 and not grid.tiles[y + 1][x].is_estuary and vw[y + 1][x] < min_nav and not grid.tiles[y + 1][x].is_canal:
                        pygame.draw.line(surf, foam_col, (tx + 2, ty + ts - 3 - max(0, lap_px)), (tx + ts - 2, ty + ts - 3 - max(0, lap_px)), 2)
                    if x > 0 and vw[y][x - 1] < min_nav and not grid.tiles[y][x - 1].is_canal:
                        pygame.draw.line(surf, foam_col, (tx + 2 + max(0, lap_px), ty + 2), (tx + 2 + max(0, lap_px), ty + ts - 2), 2)
                    if x < grid.width - 1 and vw[y][x + 1] < min_nav and not grid.tiles[y][x + 1].is_canal:
                        pygame.draw.line(surf, foam_col, (tx + ts - 3 - max(0, lap_px), ty + 2), (tx + ts - 3 - max(0, lap_px), ty + ts - 2), 2)

                    # When player is selecting a boat destination, outline navigable water boundary in glowing cyan!
                    if highlight_navigable:
                        pygame.draw.rect(surf, (56, 189, 248, 70), (tx + 1, ty + 1, ts - 2, ts - 2), width=1)

                # --- D. Living Drain FX ---
                if tile.drain == "clear":
                    cx, cy = tx + ts // 2, ty + ts // 2
                    phase = 1.0 - ((t * 0.9 + x * 0.3) % 1.0)
                    rad = max(3, int(phase * 20))
                    a = int(150 * math.sin(phase * math.pi))
                    pygame.draw.circle(surf, (125, 211, 252, a), (cx, cy), rad, 2)
                elif tile.drain == "clogged" and w >= 0.18:
                    cx, cy = tx + ts // 2, ty + ts // 2
                    phase = (t * 0.75 + x * 0.4) % 1.0
                    rad = max(4, int(5 + phase * 22))
                    a = int(135 * (1.0 - phase))
                    pygame.draw.circle(surf, (251, 146, 60, a), (cx, cy), rad, 2)

        screen.blit(surf, (gx0, gy0))

    def draw_casualty_effects(
        self,
        screen: pygame.Surface,
        gx0: int,
        gy0: int,
        font: pygame.font.Font,
        lang: str = "en",
    ) -> None:
        """Render crimson drowning shockwaves, splash bursts, floating -N popups & warning flash."""
        if not (self._casualty_rings or self._casualty_particles or self._casualty_popups or self._flash_timer > 0.0):
            return

        surf = self._fx_surf
        surf.fill((0, 0, 0, 0))

        # 1. Brief translucent crimson edge vignette flash around the flooded map
        if self._flash_timer > 0.0:
            fa = int(95 * (self._flash_timer / 0.65))
            pygame.draw.rect(surf, (220, 38, 38, fa), (0, 0, self.width, self.height), width=10, border_radius=8)
            pygame.draw.rect(surf, (185, 28, 28, fa // 3), (0, 0, self.width, self.height))

        # 2. Expanding crimson shockwave rings
        for px, py, age, dur, max_r in self._casualty_rings:
            if age < 0.0:
                continue
            u = min(1.0, age / dur)
            ease = 1.0 - (1.0 - u) ** 2
            rad = max(4, int(8 + ease * max_r))
            alpha = int(230 * (1.0 - u))
            width = max(2, int(6 * (1.0 - u * 0.7)))
            pygame.draw.circle(surf, (239, 68, 68, alpha), (int(px), int(py)), rad, width)
            pygame.draw.circle(surf, (254, 202, 202, alpha // 2), (int(px), int(py)), max(2, rad - 3), 2)

        # 3. Splash & danger droplets
        for px, py, _, _, age, dur, col_idx in self._casualty_particles:
            u = min(1.0, age / dur)
            alpha = int(235 * (1.0 - u))
            rad = max(2, int(4.5 * (1.0 - u * 0.5)))
            col = (248, 113, 113, alpha) if col_idx == 0 else (224, 242, 254, alpha)
            pygame.draw.circle(surf, col, (int(px), int(py)), rad)

        # 4. Floating animated "-N MORTS!" / "-N LOST!" callout banners
        label_word = "MORTS !" if lang == "fr" else "LOST!"
        for px, py, count, age, dur in self._casualty_popups:
            u = min(1.0, age / dur)
            alpha = 255 if u < 0.65 else int(255 * (1.0 - (u - 0.65) / 0.35))
            txt_str = f"-{int(count)} {label_word}"
            txt = font.render(txt_str, True, (255, 255, 255))
            bw, bh = txt.get_width() + 16, txt.get_height() + 8
            bx = max(4, min(self.width - bw - 4, int(px - bw / 2)))
            by = max(4, min(self.height - bh - 4, int(py - bh / 2)))
            pill = pygame.Surface((bw, bh), pygame.SRCALPHA)
            pygame.draw.rect(pill, (153, 27, 27, min(240, alpha)), (0, 0, bw, bh), border_radius=8)
            pygame.draw.rect(pill, (254, 202, 202, alpha), (0, 0, bw, bh), width=2, border_radius=8)
            txt.set_alpha(alpha)
            pill.blit(txt, (8, 4))
            surf.blit(pill, (bx, by))

        screen.blit(surf, (gx0, gy0))

    def draw_building_submersion(self, screen: pygame.Surface, gx0: int, gy0: int, grid: FloodGrid) -> None:
        """Render rising floodwater physically lapping UP building walls + vertical micro depth gauges."""
        surf = self._submerge_surf
        surf.fill((0, 0, 0, 0))
        ts = self.tile_size
        t = self.time
        vw = self.visual_water

        min_nav = grid.min_boat_water()
        deep_thr = float(grid.physics["deep_water_threshold"])
        crit_thr = float(grid.physics["critical_water_level"])

        for y in range(grid.height):
            for x in range(grid.width):
                tile = grid.tiles[y][x]
                w = vw[y][x]
                if w < min_nav or tile.is_high_ground or tile.is_estuary:
                    continue
                tx, ty = x * ts, y * ts

                # 1. Partial Building Submersion Waterline rising from foundation to roof!
                if tile.building in ("house_terracotta", "house_zinc", "clinic"):
                    # Fraction of building height submerged (0.20 at 18% water -> 0.88 at 90% water)
                    sub_frac = min(0.88, max(0.14, (w - 0.08) / 0.92))
                    sub_h = int((ts - 8) * sub_frac)
                    water_top = ty + ts - 4 - sub_h
                    r_c, g_c, b_c, _ = self._depth_rgba(w, min_nav, deep_thr, crit_thr)
                    sub_alpha = int(105 + 80 * sub_frac)
                    pygame.draw.rect(surf, (r_c, g_c, b_c, sub_alpha), (tx + 4, water_top, ts - 8, sub_h), border_radius=4)

                    # Animated crisp white waterline foam cutting across the submerged building!
                    wave_pts = []
                    for i in range(6):
                        px = tx + 4 + i * ((ts - 8) // 5)
                        py = water_top + math.sin((px + t * 24.0) * 0.16 + x + y) * 1.4
                        wave_pts.append((px, py))
                    foam_col = (254, 202, 202, 185) if w >= crit_thr else (224, 242, 254, 170)
                    pygame.draw.lines(surf, foam_col, False, wave_pts, 2)

                # 2. Vertical Micro Water-Level Gauge on flooded buildings & occupied tiles!
                if tile.residents > 0 or tile.building in ("house_terracotta", "house_zinc", "clinic"):
                    gx_bar = tx + ts - 7
                    gy_top = ty + 6
                    gh = ts - 12
                    pygame.draw.rect(surf, (8, 15, 28, 185), (gx_bar, gy_top, 4, gh), border_radius=2)
                    fill_ratio = min(1.0, w / 1.0)
                    fh = max(2, int(gh * fill_ratio))
                    if w >= crit_thr:
                        gcol = (239, 68, 68, 240)
                    elif w >= deep_thr:
                        gcol = (245, 158, 11, 235)
                    else:
                        gcol = (56, 189, 248, 225)
                    pygame.draw.rect(surf, gcol, (gx_bar, gy_top + gh - fh, 4, fh), border_radius=2)
                    # Tiny horizontal lethal 85% tick mark on the gauge
                    tick_y = gy_top + gh - int(gh * crit_thr)
                    pygame.draw.line(surf, (254, 140, 140, 230), (gx_bar - 1, tick_y), (gx_bar + 4, tick_y), 1)

        screen.blit(surf, (gx0, gy0))

    def draw_casualty_effects(
        self,
        screen: pygame.Surface,
        gx0: int,
        gy0: int,
        font: pygame.font.Font,
        lang: str = "en",
    ) -> None:
        """Render crimson drowning shockwaves, splash bursts, floating -N popups & warning flash."""
        if not (self._casualty_rings or self._casualty_particles or self._casualty_popups or self._flash_timer > 0.0):
            return

        surf = self._fx_surf
        surf.fill((0, 0, 0, 0))

        # 1. Brief translucent crimson edge vignette flash around the flooded map
        if self._flash_timer > 0.0:
            fa = int(95 * (self._flash_timer / 0.65))
            pygame.draw.rect(surf, (220, 38, 38, fa), (0, 0, self.width, self.height), width=10, border_radius=8)
            pygame.draw.rect(surf, (185, 28, 28, fa // 3), (0, 0, self.width, self.height))

        # 2. Expanding crimson shockwave rings
        for px, py, age, dur, max_r in self._casualty_rings:
            if age < 0.0:
                continue
            u = min(1.0, age / dur)
            ease = 1.0 - (1.0 - u) ** 2
            rad = max(4, int(8 + ease * max_r))
            alpha = int(230 * (1.0 - u))
            width = max(2, int(6 * (1.0 - u * 0.7)))
            pygame.draw.circle(surf, (239, 68, 68, alpha), (int(px), int(py)), rad, width)
            pygame.draw.circle(surf, (254, 202, 202, alpha // 2), (int(px), int(py)), max(2, rad - 3), 2)

        # 3. Splash & danger droplets
        for px, py, _, _, age, dur, col_idx in self._casualty_particles:
            u = min(1.0, age / dur)
            alpha = int(235 * (1.0 - u))
            rad = max(2, int(4.5 * (1.0 - u * 0.5)))
            col = (248, 113, 113, alpha) if col_idx == 0 else (224, 242, 254, alpha)
            pygame.draw.circle(surf, col, (int(px), int(py)), rad)

        # 4. Floating animated "-N MORTS!" / "-N LOST!" callout banners
        label_word = "MORTS !" if lang == "fr" else "LOST!"
        for px, py, count, age, dur in self._casualty_popups:
            u = min(1.0, age / dur)
            alpha = 255 if u < 0.65 else int(255 * (1.0 - (u - 0.65) / 0.35))
            txt_str = f"-{int(count)} {label_word}"
            txt = font.render(txt_str, True, (255, 255, 255))
            bw, bh = txt.get_width() + 16, txt.get_height() + 8
            bx = max(4, min(self.width - bw - 4, int(px - bw / 2)))
            by = max(4, min(self.height - bh - 4, int(py - bh / 2)))
            pill = pygame.Surface((bw, bh), pygame.SRCALPHA)
            pygame.draw.rect(pill, (153, 27, 27, min(240, alpha)), (0, 0, bw, bh), border_radius=8)
            pygame.draw.rect(pill, (254, 202, 202, alpha), (0, 0, bw, bh), width=2, border_radius=8)
            txt.set_alpha(alpha)
            pill.blit(txt, (8, 4))
            surf.blit(pill, (bx, by))

        screen.blit(surf, (gx0, gy0))

    def draw_wakes_and_rain(self, screen: pygame.Surface, gx0: int, gy0: int) -> None:
        """Draw boat wake ripples, water raindrop impact rings, and tropical rain streaks."""
        surf = self._fx_surf
        surf.fill((0, 0, 0, 0))

        for px, py, rad, max_r in self._wakes:
            a = int(135 * max(0.0, 1.0 - rad / max_r))
            if a > 4:
                pygame.draw.circle(surf, (224, 242, 254, a), (int(px), int(py)), int(rad), 2)

        for px, py, rad, max_r in self._ripples:
            a = int(145 * max(0.0, 1.0 - rad / max_r))
            if a > 4:
                pygame.draw.circle(surf, (186, 230, 253, a), (int(px), int(py)), int(rad), 1)

        for rx, ry, length, _ in self._rain_drops:
            x1, y1 = int(rx), int(ry)
            x2, y2 = int(rx - length * 0.26), int(ry + length)
            pygame.draw.line(surf, (186, 230, 253, 50), (x1, y1), (x2, y2), 1)

        screen.blit(surf, (gx0, gy0))

    def draw_casualty_effects(
        self,
        screen: pygame.Surface,
        gx0: int,
        gy0: int,
        font: pygame.font.Font,
        lang: str = "en",
    ) -> None:
        """Render crimson drowning shockwaves, splash bursts, floating -N popups & warning flash."""
        if not (self._casualty_rings or self._casualty_particles or self._casualty_popups or self._flash_timer > 0.0):
            return

        surf = self._fx_surf
        surf.fill((0, 0, 0, 0))

        # 1. Brief translucent crimson edge vignette flash around the flooded map
        if self._flash_timer > 0.0:
            fa = int(95 * (self._flash_timer / 0.65))
            pygame.draw.rect(surf, (220, 38, 38, fa), (0, 0, self.width, self.height), width=10, border_radius=8)
            pygame.draw.rect(surf, (185, 28, 28, fa // 3), (0, 0, self.width, self.height))

        # 2. Expanding crimson shockwave rings
        for px, py, age, dur, max_r in self._casualty_rings:
            if age < 0.0:
                continue
            u = min(1.0, age / dur)
            ease = 1.0 - (1.0 - u) ** 2
            rad = max(4, int(8 + ease * max_r))
            alpha = int(230 * (1.0 - u))
            width = max(2, int(6 * (1.0 - u * 0.7)))
            pygame.draw.circle(surf, (239, 68, 68, alpha), (int(px), int(py)), rad, width)
            pygame.draw.circle(surf, (254, 202, 202, alpha // 2), (int(px), int(py)), max(2, rad - 3), 2)

        # 3. Splash & danger droplets
        for px, py, _, _, age, dur, col_idx in self._casualty_particles:
            u = min(1.0, age / dur)
            alpha = int(235 * (1.0 - u))
            rad = max(2, int(4.5 * (1.0 - u * 0.5)))
            col = (248, 113, 113, alpha) if col_idx == 0 else (224, 242, 254, alpha)
            pygame.draw.circle(surf, col, (int(px), int(py)), rad)

        # 4. Floating animated "-N MORTS!" / "-N LOST!" callout banners
        label_word = "MORTS !" if lang == "fr" else "LOST!"
        for px, py, count, age, dur in self._casualty_popups:
            u = min(1.0, age / dur)
            alpha = 255 if u < 0.65 else int(255 * (1.0 - (u - 0.65) / 0.35))
            txt_str = f"-{int(count)} {label_word}"
            txt = font.render(txt_str, True, (255, 255, 255))
            bw, bh = txt.get_width() + 16, txt.get_height() + 8
            bx = max(4, min(self.width - bw - 4, int(px - bw / 2)))
            by = max(4, min(self.height - bh - 4, int(py - bh / 2)))
            pill = pygame.Surface((bw, bh), pygame.SRCALPHA)
            pygame.draw.rect(pill, (153, 27, 27, min(240, alpha)), (0, 0, bw, bh), border_radius=8)
            pygame.draw.rect(pill, (254, 202, 202, alpha), (0, 0, bw, bh), width=2, border_radius=8)
            txt.set_alpha(alpha)
            pill.blit(txt, (8, 4))
            surf.blit(pill, (bx, by))

        screen.blit(surf, (gx0, gy0))
