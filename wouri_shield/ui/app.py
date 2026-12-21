"""Complete interactive Pygame application for Wouri Shield — Douala Flood Rescue.

Features a large 16x11 panoramic Douala map (~68% of viewport), sleek compact Command Dock,
Smart-Click ergonomics, 60-FPS water/rain FX, live FR/EN switching, CC0 audio, and F11 fullscreen.
"""

from __future__ import annotations

import math
import time
from typing import Any, Callable, Dict, List, Optional, Tuple

import pygame

from ..ai.factory import create_ai
from ..core.entities import CampaignState, Coord, LevelSummary
from ..core.game_state import GameState
from ..core.grid import FloodGrid, list_level_configs, load_settings
from ..eval.benchmark import load_or_run_benchmark, run_benchmark
from ..i18n import tr
from .assets import AssetManager
from .audio import AudioManager
from .water_fx import WaterFX

W, H = 1280, 720

# Tactical Crisis-Command Palette
BG_DARK = (10, 17, 30)
PANEL_BG = (17, 28, 46)
PANEL_ALT = (24, 39, 63)
PANEL_BORDER = (46, 74, 108)
TEXT_MAIN = (241, 245, 249)
TEXT_MUTED = (148, 163, 184)
TEXT_DIM = (100, 116, 139)

ACCENT_AMBER = (245, 158, 11)
ACCENT_ORANGE = (234, 88, 12)
ACCENT_CYAN = (34, 211, 238)
ACCENT_TEAL = (20, 184, 166)
ACCENT_GREEN = (34, 197, 94)
ACCENT_RED = (239, 68, 68)
ACCENT_PURPLE = (168, 85, 247)

BOAT_COLORS = [ACCENT_AMBER, ACCENT_CYAN, (244, 114, 182)]


def _init_fonts() -> Dict[str, pygame.font.Font]:
    def f(size: int, bold: bool = False) -> pygame.font.Font:
        for name in ("Segoe UI", "Calibri", "DejaVu Sans", "Arial"):
            path = pygame.font.match_font(name, bold=bold)
            if path:
                return pygame.font.Font(path, size)
        return pygame.font.SysFont(None, size, bold=bold)

    return {
        "hero": f(50, True),
        "h1": f(28, True),
        "h2": f(20, True),
        "h3": f(16, True),
        "body": f(14, False),
        "body_b": f(14, True),
        "small": f(12, False),
        "small_b": f(12, True),
        "tiny": f(11, True),
    }


def _draw_panel(surf, rect, bg=PANEL_BG, border=PANEL_BORDER, radius=12, border_w=2, alpha=None):
    r = pygame.Rect(rect)
    if alpha is not None:
        tmp = pygame.Surface((r.w, r.h), pygame.SRCALPHA)
        pygame.draw.rect(tmp, (*bg, alpha), (0, 0, r.w, r.h), border_radius=radius)
        if border_w > 0:
            pygame.draw.rect(tmp, (*border, min(255, alpha + 45)), (0, 0, r.w, r.h), width=border_w, border_radius=radius)
        surf.blit(tmp, r.topleft)
    else:
        pygame.draw.rect(surf, bg, r, border_radius=radius)
        if border_w > 0:
            pygame.draw.rect(surf, border, r, width=border_w, border_radius=radius)


def _draw_pill(surf, fonts, x, y, text, bg, fg=TEXT_MAIN, border=None, h=26) -> pygame.Rect:
    t = fonts["small_b"].render(text, True, fg)
    r = pygame.Rect(x, y, t.get_width() + 18, h)
    pygame.draw.rect(surf, bg, r, border_radius=h // 2)
    if border:
        pygame.draw.rect(surf, border, r, width=1, border_radius=h // 2)
    surf.blit(t, (r.x + 9, r.centery - t.get_height() // 2))
    return r


def _draw_wrapped(surf, font, text, color, x, y, max_w, line_h=16, max_lines=10) -> int:
    words = text.split(" ")
    line = ""
    cy = y
    lines = 0
    for w in words:
        test = f"{line} {w}".strip()
        if font.size(test)[0] <= max_w:
            line = test
        else:
            if line:
                surf.blit(font.render(line, True, color), (x, cy))
                cy += line_h
                lines += 1
                if lines >= max_lines:
                    return cy
            line = w
    if line and lines < max_lines:
        surf.blit(font.render(line, True, color), (x, cy))
        cy += line_h
    return cy


def _draw_dashed_line(surf, color, p1, p2, width=4, dash=8, gap=6):
    dx, dy = p2[0] - p1[0], p2[1] - p1[1]
    dist = math.hypot(dx, dy)
    if dist < 1:
        return
    ux, uy = dx / dist, dy / dist
    steps = int(dist / (dash + gap)) + 1
    for i in range(steps):
        s = i * (dash + gap)
        e = min(dist, s + dash)
        if s >= dist:
            break
        pygame.draw.line(surf, color, (p1[0] + ux * s, p1[1] + uy * s), (p1[0] + ux * e, p1[1] + uy * e), width)


class WouriShieldApp:
    """Interactive 5-screen Pygame application with panoramic 16x11 map and smart ergonomics."""

    # Large panoramic 16x11 map: 864 x 594 px (~68% of 1280px viewport!)
    GRID_X0 = 16
    GRID_Y0 = 62
    TILE_SIZE = 54

    def __init__(self, headless: bool = False, demo_mode: bool = False, start_level: Optional[int] = None) -> None:
        pygame.init()
        self.headless = headless
        self.demo_mode = False
        self.is_fullscreen = False
        flags = 0 if headless else pygame.RESIZABLE
        self.window = pygame.display.set_mode((W, H), flags)
        self.screen = pygame.Surface((W, H))  # Fixed crisp 1280x720 virtual canvas
        pygame.display.set_caption("Wouri Shield — Douala Flood Rescue (Gradient Ascent)")

        self._view_rect = pygame.Rect(0, 0, W, H)
        self.clock = pygame.time.Clock()
        self.fonts = _init_fonts()
        self.assets = AssetManager()
        self.settings = load_settings()
        self.levels = list_level_configs()
        self.campaign = CampaignState(
            credits=int(self.settings["economy"]["starting_credits"]),
            language="en",
            audio_enabled=True,
        )
        self.audio = AudioManager(enabled=not headless)
        if headless:
            self.campaign.audio_enabled = False

        # Navigation state: menu | districts | play | shop | results
        self.mode = "menu"
        self.show_howto = False
        self.selected_level = 1
        self.game: Optional[GameState] = None
        self.last_summary: Optional[LevelSummary] = None
        self.benchmark_data: Dict[str, Any] = load_or_run_benchmark(num_seeds=10)

        # Gameplay interaction state (defaults to SMART CLICK for effortless ergonomics!)
        self.active_tool = "smart"  # smart | dike | drain | override
        self.selected_boat_id: Optional[int] = None
        self.show_ml_heatmap = True
        self.show_ai_paths = True
        self.show_elevation = False
        self.show_water_pct = False
        self.hover_tile: Optional[Coord] = None

        # Auto-Flood real-time pressure timer (pausable via [P] or Pause button)
        self.auto_flood_interval = float(self.settings["game"].get("auto_flood_interval_sec", 6.5))
        self.auto_flood_enabled = bool(self.settings["game"].get("auto_flood_enabled_default", True))
        self.auto_paused = False
        self.turn_timer = self.auto_flood_interval

        # Transient feedback toast
        self.toast_text = ""
        self.toast_color = ACCENT_CYAN
        self.toast_until = 0.0

        # Smooth 60-FPS procedural water, wave, boat-glide & Douala rain animation engine
        self.water_fx = WaterFX(
            cols=int(self.settings["game"]["grid_cols"]),
            rows=int(self.settings["game"]["grid_rows"]),
            tile_size=self.TILE_SIZE,
        )
        self._last_frame_ts = time.perf_counter()

        # Clickable UI hitboxes rebuilt each frame
        self._clickables: List[Tuple[pygame.Rect, Callable[[], None]]] = []
        self.running = True
        self._menu_scrim = self._build_menu_scrim()
        self._submenu_bg = self._build_submenu_bg()
        self._district_minimaps = self._build_district_minimaps()
        self._menu_time = 0.0
        self._menu_rain = [
            [(i * 73) % W, (i * 47) % H, 14 + (i % 9), 340 + (i % 5) * 40]
            for i in range(65)
        ]
        self.audio.play_music("music_menu.mp3")
        if demo_mode:
            self.activate_demo_mode(silent=True)
        if start_level is not None:
            self.start_level(start_level)

    def activate_demo_mode(self, silent: bool = False) -> None:
        """Unlock all AI tiers (T0/T1/T2) and max fleet/AP upgrades for live stage demos."""
        upg = self.settings["upgrades"]
        self.demo_mode = True
        self.campaign.unlocked_ai_tiers = [0, 1, 2]
        self.campaign.equipped_ai_tier = 2
        self.campaign.extra_boats = int(upg["extra_boat"]["max_level"])
        self.campaign.capacity_upgrades = int(upg["boat_capacity"]["max_level"])
        self.campaign.ap_upgrades = int(upg["extra_ap"]["max_level"])
        self.campaign.credits = max(self.campaign.credits, 2500)
        self.selected_level = 2  # Ndogpassi showcases clogged drains, 2 clinics & T+3 heatmap immediately
        if not silent:
            self.audio.play_sfx("upgrade")
            self._toast(self._t("toast_demo_on"), ACCENT_GREEN, 3.0)

    def reset_campaign(self, silent: bool = False) -> None:
        """Reset progression back to normal starting Tier 0 campaign."""
        lang = self.campaign.language
        audio_on = self.campaign.audio_enabled
        self.demo_mode = False
        self.selected_level = 1
        self.campaign = CampaignState(
            credits=int(self.settings["economy"]["starting_credits"]),
            language=lang,
            audio_enabled=audio_on,
        )
        if not silent:
            self.audio.play_sfx("click")
            self._toast(self._t("toast_demo_off"), ACCENT_CYAN, 2.2)

    def toggle_demo_mode(self) -> None:
        if self.demo_mode:
            self.reset_campaign()
        else:
            self.activate_demo_mode()

    def _build_menu_scrim(self) -> pygame.Surface:
        scrim = pygame.Surface((W, H), pygame.SRCALPHA)
        for x in range(W):
            t = max(0.0, min(1.0, 1.0 - (x - 140) / 620.0))
            alpha = int(210 * (t ** 1.25))
            pygame.draw.line(scrim, (7, 13, 24, alpha), (x, 0), (x, H))
        for y in range(H - 85, H):
            alpha = int(175 * ((y - (H - 85)) / 85.0))
            pygame.draw.line(scrim, (7, 13, 24, alpha), (0, y), (W, y))
        return scrim

    def _build_submenu_bg(self) -> pygame.Surface:
        """Atmospheric dark navy Douala backdrop shared across District Select, AI Lab & Benchmark."""
        bg = pygame.Surface((W, H))
        hero = self.assets.image("menu_bg_douala.png", (W, H))
        bg.blit(hero, (0, 0))
        veil = pygame.Surface((W, H), pygame.SRCALPHA)
        veil.fill((9, 16, 29, 224))
        for x in range(0, W, 48):
            pygame.draw.line(veil, (36, 62, 94, 28), (x, 0), (x, H))
        for y in range(0, H, 48):
            pygame.draw.line(veil, (36, 62, 94, 28), (0, y), (W, y))
        bg.blit(veil, (0, 0))
        return bg

    def _build_district_minimaps(self) -> Dict[int, pygame.Surface]:
        """Pre-render genuine data-driven 16x11 miniature maps for each Douala district card."""
        minimaps: Dict[int, pygame.Surface] = {}
        mw, mh = 354, 136
        cw, ch = 20, 11
        ox = (mw - 16 * cw) // 2
        oy = (mh - 11 * ch) // 2

        sh_ic = self.assets.image("shelter.png", (16, 16))
        cl_ic = self.assets.svg("clinic", (14, 14))
        dr_ic = self.assets.svg("drain_clogged", (13, 13))

        for lvl in self.levels:
            grid = FloodGrid.from_level_config(lvl, self.settings, seed=42)
            surf = pygame.Surface((mw, mh), pygame.SRCALPHA)
            pygame.draw.rect(surf, (9, 20, 36, 255), (0, 0, mw, mh), border_radius=10)
            for y in range(grid.height):
                for x in range(grid.width):
                    t = grid.tiles[y][x]
                    rx, ry = ox + x * cw, oy + y * ch
                    if t.terrain == "estuary":
                        col = (10, 56, 92)
                    elif t.terrain == "shoreline":
                        col = (16, 86, 130)
                    elif t.terrain == "canal":
                        col = (18, 122, 172)
                    elif t.terrain == "highground":
                        col = (34, 94, 76)
                    elif t.terrain == "park":
                        col = (32, 80, 62)
                    elif t.terrain.startswith("road"):
                        col = (32, 44, 62)
                    else:
                        col = (46, 62, 84)
                    pygame.draw.rect(surf, col, (rx, ry, cw - 2, ch - 2), border_radius=2)
                    if t.building in ("house_terracotta", "house_zinc"):
                        hcol = (194, 98, 56) if t.building == "house_terracotta" else (112, 136, 162)
                        pygame.draw.rect(surf, hcol, (rx + 4, ry + 2, cw - 10, ch - 6), border_radius=1)

            # Overlay crisp landmark mini-icons
            for t in grid.all_tiles():
                rx, ry = ox + t.x * cw, oy + t.y * ch
                if t.building == "shelter":
                    surf.blit(sh_ic, (rx + 1, ry - 3))
                elif t.building == "clinic":
                    surf.blit(cl_ic, (rx + 2, ry - 2))
                elif t.drain == "clogged":
                    surf.blit(dr_ic, (rx + 2, ry - 1))

            pygame.draw.rect(surf, (46, 74, 108, 190), (0, 0, mw, mh), width=1, border_radius=10)
            minimaps[int(lvl["number"])] = surf
        return minimaps

    # ------------------------------------------------------------------
    # Display Scaling & Coordinate Mapping (Resizable + F11 Fullscreen)
    # ------------------------------------------------------------------
    def _update_viewport(self) -> None:
        ww, wh = self.window.get_size()
        scale = min(ww / W, wh / H)
        vw, vh = max(1, int(W * scale)), max(1, int(H * scale))
        self._view_rect = pygame.Rect((ww - vw) // 2, (wh - vh) // 2, vw, vh)

    def _mouse_canvas_pos(self, raw_pos: Optional[Tuple[int, int]] = None) -> Tuple[int, int]:
        mx, my = raw_pos if raw_pos is not None else pygame.mouse.get_pos()
        vr = self._view_rect
        if vr.w <= 0 or vr.h <= 0:
            return mx, my
        cx = int((mx - vr.x) * W / vr.w)
        cy = int((my - vr.y) * H / vr.h)
        return cx, cy

    def toggle_fullscreen(self) -> None:
        if self.headless:
            return
        self.is_fullscreen = not self.is_fullscreen
        if self.is_fullscreen:
            self.window = pygame.display.set_mode((0, 0), pygame.FULLSCREEN)
        else:
            self.window = pygame.display.set_mode((W, H), pygame.RESIZABLE)
        self._update_viewport()

    @property
    def lang(self) -> str:
        return self.campaign.language

    def _t(self, key: str, **kwargs) -> Any:
        return tr(self.lang, key, **kwargs)

    def _toast(self, msg: str, color=ACCENT_CYAN, duration: float = 2.6) -> None:
        self.toast_text = msg
        self.toast_color = color
        self.toast_until = time.time() + duration

    def _register_btn(
        self,
        rect,
        text: str,
        callback: Callable[[], None],
        bg=PANEL_ALT,
        border=PANEL_BORDER,
        text_col=TEXT_MAIN,
        subtext: Optional[str] = None,
        icon: Optional[pygame.Surface] = None,
        radius: int = 10,
        font_key: str = "h3",
        enabled: bool = True,
    ) -> pygame.Rect:
        r = pygame.Rect(rect)
        mx, my = self._mouse_canvas_pos()
        hovered = enabled and r.collidepoint(mx, my)
        draw_r = r.move(0, -1) if hovered else r

        # Subtle tactile drop shadow
        sh = pygame.Surface((draw_r.w, draw_r.h), pygame.SRCALPHA)
        pygame.draw.rect(sh, (3, 8, 16, 135 if hovered else 95), (0, 0, draw_r.w, draw_r.h), border_radius=radius)
        self.screen.blit(sh, (draw_r.x, draw_r.y + (4 if hovered else 2)))

        draw_bg = tuple(min(255, c + 18) for c in bg) if hovered else bg
        draw_bd = tuple(min(255, c + 35) for c in border) if hovered else border
        pygame.draw.rect(self.screen, draw_bg, draw_r, border_radius=radius)

        # Crisp top glass bevel highlight
        if draw_r.h >= 28:
            sheen = pygame.Surface((draw_r.w - 8, 2), pygame.SRCALPHA)
            sheen.fill((255, 255, 255, 42 if hovered else 24))
            self.screen.blit(sheen, (draw_r.x + 4, draw_r.y + 2))

        pygame.draw.rect(self.screen, draw_bd, draw_r, width=2, border_radius=radius)

        text_x = draw_r.x + 12
        if icon is not None:
            ix = draw_r.x + 10
            iy = draw_r.centery - icon.get_height() // 2
            self.screen.blit(icon, (ix, iy))
            text_x = ix + icon.get_width() + 10

        if subtext:
            t1 = self.fonts[font_key].render(text, True, text_col)
            t2 = self.fonts["small"].render(subtext, True, TEXT_MUTED if text_col == TEXT_MAIN else (255, 240, 220))
            total_h = t1.get_height() + t2.get_height() + 2
            top_y = draw_r.centery - total_h // 2
            self.screen.blit(t1, (text_x, top_y))
            self.screen.blit(t2, (text_x, top_y + t1.get_height() + 2))
        else:
            t1 = self.fonts[font_key].render(text, True, text_col)
            if icon is not None:
                self.screen.blit(t1, (text_x, draw_r.centery - t1.get_height() // 2))
            else:
                self.screen.blit(t1, (draw_r.centerx - t1.get_width() // 2, draw_r.centery - t1.get_height() // 2))

        if enabled:
            self._clickables.append((r, callback))
        return r

    def _draw_top_utilities(self) -> None:
        # FR / EN toggle pill
        lang_r = pygame.Rect(W - 324, 12, 108, 30)
        _draw_panel(self.screen, lang_r, bg=(14, 24, 40), border=ACCENT_CYAN, radius=15, border_w=1, alpha=235)
        if self.lang == "fr":
            pygame.draw.rect(self.screen, ACCENT_CYAN, (lang_r.x + 3, lang_r.y + 3, 49, 24), border_radius=12)
            self.screen.blit(self.fonts["small_b"].render("FR", True, BG_DARK), (lang_r.x + 20, lang_r.y + 7))
            self.screen.blit(self.fonts["small_b"].render("EN", True, TEXT_MUTED), (lang_r.x + 71, lang_r.y + 7))
        else:
            pygame.draw.rect(self.screen, ACCENT_CYAN, (lang_r.x + 54, lang_r.y + 3, 51, 24), border_radius=12)
            self.screen.blit(self.fonts["small_b"].render("FR", True, TEXT_MUTED), (lang_r.x + 20, lang_r.y + 7))
            self.screen.blit(self.fonts["small_b"].render("EN", True, BG_DARK), (lang_r.x + 71, lang_r.y + 7))

        def toggle_lang():
            self.campaign.language = "fr" if self.campaign.language == "en" else "en"
            self.audio.play_sfx("select")

        self._clickables.append((lang_r, toggle_lang))

        # Audio toggle pill
        aud_r = pygame.Rect(W - 208, 12, 134, 30)
        _draw_panel(self.screen, aud_r, bg=(14, 24, 40), border=PANEL_BORDER, radius=15, border_w=1, alpha=235)
        on = self.audio.enabled
        pygame.draw.circle(self.screen, ACCENT_GREEN if on else ACCENT_RED, (aud_r.x + 16, aud_r.centery), 5)
        lbl = self._t("audio_on") if on else self._t("audio_off")
        self.screen.blit(self.fonts["small_b"].render(lbl, True, TEXT_MAIN), (aud_r.x + 28, aud_r.y + 7))

        def toggle_audio():
            self.campaign.audio_enabled = self.audio.toggle()

        self._clickables.append((aud_r, toggle_audio))

        # Fullscreen [F11] toggle pill
        fs_r = pygame.Rect(W - 66, 12, 50, 30)
        _draw_panel(self.screen, fs_r, bg=(14, 24, 40), border=ACCENT_AMBER if self.is_fullscreen else PANEL_BORDER, radius=15, border_w=1, alpha=235)
        ft = self.fonts["tiny"].render(self._t("btn_full"), True, ACCENT_AMBER if self.is_fullscreen else TEXT_MUTED)
        self.screen.blit(ft, (fs_r.centerx - ft.get_width() // 2, fs_r.centery - ft.get_height() // 2))
        self._clickables.append((fs_r, self.toggle_fullscreen))

    # ------------------------------------------------------------------
    # Navigation & Gameplay Actions
    # ------------------------------------------------------------------
    def go_menu(self) -> None:
        self.audio.play_sfx("click")
        self.mode = "menu"
        self.audio.set_rain(False)
        self.audio.play_music("music_menu.mp3")
        if demo_mode:
            self.activate_demo_mode(silent=True)
        if start_level is not None:
            self.start_level(start_level)

    def activate_demo_mode(self, silent: bool = False) -> None:
        """Unlock all AI tiers (T0/T1/T2) and max fleet/AP upgrades for live stage demos."""
        upg = self.settings["upgrades"]
        self.demo_mode = True
        self.campaign.unlocked_ai_tiers = [0, 1, 2]
        self.campaign.equipped_ai_tier = 2
        self.campaign.extra_boats = int(upg["extra_boat"]["max_level"])
        self.campaign.capacity_upgrades = int(upg["boat_capacity"]["max_level"])
        self.campaign.ap_upgrades = int(upg["extra_ap"]["max_level"])
        self.campaign.credits = max(self.campaign.credits, 2500)
        self.selected_level = 2  # Ndogpassi showcases clogged drains, 2 clinics & T+3 heatmap immediately
        if not silent:
            self.audio.play_sfx("upgrade")
            self._toast(self._t("toast_demo_on"), ACCENT_GREEN, 3.0)

    def reset_campaign(self, silent: bool = False) -> None:
        """Reset progression back to normal starting Tier 0 campaign."""
        lang = self.campaign.language
        audio_on = self.campaign.audio_enabled
        self.demo_mode = False
        self.selected_level = 1
        self.campaign = CampaignState(
            credits=int(self.settings["economy"]["starting_credits"]),
            language=lang,
            audio_enabled=audio_on,
        )
        if not silent:
            self.audio.play_sfx("click")
            self._toast(self._t("toast_demo_off"), ACCENT_CYAN, 2.2)

    def toggle_demo_mode(self) -> None:
        if self.demo_mode:
            self.reset_campaign()
        else:
            self.activate_demo_mode()

    def go_districts(self) -> None:
        self.audio.play_sfx("click")
        self.mode = "districts"
        self.audio.set_rain(False)
        self.audio.play_music("music_ai_lab.wav", volume=0.22)

    def go_shop(self) -> None:
        self.audio.play_sfx("click")
        self.mode = "shop"
        self.audio.set_rain(False)
        self.audio.play_music("music_ai_lab.wav", volume=0.22)

    def go_benchmark_view(self) -> None:
        self.audio.play_sfx("click")
        self.last_summary = None
        self.mode = "results"
        self.audio.set_rain(False)
        self.audio.play_music("music_ai_lab.wav", volume=0.22)

    def start_level(self, level_number: int) -> None:
        self.audio.play_sfx("confirm")
        self.selected_level = level_number
        ai = create_ai(self.campaign.equipped_ai_tier, seed=42)
        self.game = GameState(
            level_number=level_number,
            campaign=self.campaign,
            settings=self.settings,
            ai_agent=ai,
            seed=42 + level_number * 100,
        )
        self.active_tool = "smart"
        self.selected_boat_id = None
        self.auto_paused = False
        self.turn_timer = self.auto_flood_interval
        self.water_fx.reset(self.game.grid, self.game.boats)
        self.mode = "play"
        music_file = self.game.level_cfg.get("music", "music_gameplay.ogg")
        self.audio.play_music(music_file, volume=0.24)
        self.audio.set_rain(True)
        self._toast(
            f"{self.game.level_cfg[f'name_{self.lang}']} — {self._t('turn_pill', cur=1, max=self.game.max_turns)}",
            ACCENT_CYAN,
            2.2,
        )

    def _switch_equipped_ai_live(self, tier: int) -> None:
        if tier not in self.campaign.unlocked_ai_tiers:
            return
        self.campaign.equipped_ai_tier = tier
        if self.game and not self.game.finished:
            self.game.set_ai_agent(create_ai(tier))
            self.audio.play_sfx("select")
            self._toast(f"Switched live to Tier {tier} AI!", ACCENT_PURPLE, 2.0)

    def _execute_turn(self) -> None:
        if self.game is None or self.game.finished:
            return
        self.audio.play_sfx("turn_end")
        self.turn_timer = self.auto_flood_interval
        prev_saved = self.game.rescued_total
        res = self.game.execute_turn()
        self.water_fx.trigger_boat_trails(res.get("boat_trails", {}))
        self.selected_boat_id = None

        if res["lost"] > 0:
            self.audio.play_sfx("casualty")
            self.water_fx.trigger_casualties(res.get("lost_details", []))
            self._toast(self._t("toast_drowned", n=res["lost"]), ACCENT_RED, 3.2)
        elif self.game.rescued_total > prev_saved:
            self.audio.play_sfx("confirm")
            gained = self.game.rescued_total - prev_saved
            self._toast(f"+{gained} residents safely delivered to shelter!", ACCENT_GREEN, 2.5)

        if self.game.finished and self.game.summary is not None:
            s = self.game.summary
            self.last_summary = s
            self.campaign.credits += s.total_credits_earned
            if s.won:
                prev_best = self.campaign.completed_levels.get(s.level_number, 0.0)
                self.campaign.completed_levels[s.level_number] = max(prev_best, s.survival_pct)
                self.audio.play_sfx("victory")
            else:
                self.audio.play_sfx("defeat")
            self.audio.set_rain(False)
            self.mode = "results"

    def _preview_tile_action(self, gx: int, gy: int) -> Tuple[str, Optional[int], bool, str]:
        """Determine what clicking (gx, gy) will do under the active tool (for crisp live UX feedback).
        Returns (action_kind, boat_id_or_None, is_valid, hint_text).
        """
        assert self.game is not None
        g = self.game
        grid = g.grid
        clicked_boat = next((b for b in g.boats if b.pos == (gx, gy)), None)

        def _boat_can_target(x: int, y: int) -> bool:
            if grid.is_boat_navigable(x, y):
                return True
            t = grid.get(x, y)
            return (t.is_shelter or t.residents > 0) and bool(grid.rescue_access_tiles(x, y))

        if self.active_tool == "smart":
            if self.selected_boat_id is not None:
                if clicked_boat is not None and clicked_boat.boat_id != self.selected_boat_id:
                    return "select_boat", clicked_boat.boat_id, True, self._t("hint_select_boat", id=clicked_boat.boat_id)
                if not _boat_can_target(gx, gy):
                    return "no_water", self.selected_boat_id, False, self._t("hint_no_water")
                ok = g.ap > 0
                return "redirect", self.selected_boat_id, ok, self._t("hint_redirect_boat", id=self.selected_boat_id)
            if clicked_boat is not None:
                return "select_boat", clicked_boat.boat_id, True, self._t("hint_select_boat", id=clicked_boat.boat_id)
            if grid.can_clear_drain(gx, gy):
                return "drain", None, g.ap > 0, self._t("hint_clear_drain")
            if grid.can_place_dike(gx, gy):
                return "dike", None, g.ap > 0, self._t("hint_place_dike")
            return "none", None, False, self._t("hint_invalid")

        if self.active_tool == "dike":
            ok = g.ap > 0 and grid.can_place_dike(gx, gy)
            return "dike", None, ok, self._t("hint_place_dike") if ok else self._t("hint_invalid")

        if self.active_tool == "drain":
            ok = g.ap > 0 and grid.can_clear_drain(gx, gy)
            return "drain", None, ok, self._t("hint_clear_drain") if ok else self._t("hint_invalid")

        # override tool
        if self.selected_boat_id is not None:
            if clicked_boat is not None and clicked_boat.boat_id != self.selected_boat_id:
                return "select_boat", clicked_boat.boat_id, True, self._t("hint_select_boat", id=clicked_boat.boat_id)
            if not _boat_can_target(gx, gy):
                return "no_water", self.selected_boat_id, False, self._t("hint_no_water")
            return "redirect", self.selected_boat_id, g.ap > 0, self._t("hint_redirect_boat", id=self.selected_boat_id)
        if clicked_boat is not None:
            return "select_boat", clicked_boat.boat_id, True, self._t("hint_select_boat", id=clicked_boat.boat_id)
        if len(g.boats) == 1:
            if not _boat_can_target(gx, gy):
                return "no_water", g.boats[0].boat_id, False, self._t("hint_no_water")
            return "redirect", g.boats[0].boat_id, g.ap > 0, self._t("hint_redirect_boat", id=g.boats[0].boat_id)
        return "none", None, False, self._t("override_pick_boat")

    def _describe_tile_objects(self, gx: int, gy: int) -> Tuple[str, str]:
        """Return (primary_object_name, secondary_tags) for the hovered map tile (EN/FR)."""
        assert self.game is not None
        g = self.game
        tile = g.grid.get(gx, gy)
        names: List[str] = []

        boat = next((b for b in g.boats if b.pos == (gx, gy)), None)
        if boat is not None:
            names.append(self._t("obj_boat", id=boat.boat_id, p=boat.passengers, cap=boat.capacity))

        if tile.building == "shelter":
            names.append(self._t("obj_shelter"))
        elif tile.building == "clinic":
            names.append(self._t("obj_clinic"))
        elif tile.building in ("house_terracotta", "house_zinc"):
            names.append(self._t("obj_house"))

        if tile.drain == "clogged":
            names.append(self._t("obj_drain_clogged"))
        elif tile.drain == "clear":
            names.append(self._t("obj_drain_clear"))

        if tile.has_dike:
            names.append(self._t("obj_dike", t=tile.dike_turns))

        if not names:
            tmap = {
                "canal": "obj_canal",
                "estuary": "obj_estuary",
                "shoreline": "obj_shoreline",
                "highground": "obj_highground",
                "park": "obj_park",
                "road_h": "obj_road",
                "road_v": "obj_road",
                "road_cross": "obj_road",
                "urban": "obj_urban",
            }
            names.append(self._t(tmap.get(tile.terrain, "obj_urban")))

        primary = names[0]
        extras = names[1:]
        if tile.residents > 0:
            extras.append(self._t("obj_residents", n=tile.residents))
        elif tile.casualties > 0:
            extras.append(self._t("obj_casualties", n=tile.casualties))
        return primary, " · ".join(extras)

    def _draw_hover_tooltip(
        self,
        gx0: int,
        gy0: int,
        grid_w: int,
        grid_h: int,
        risk_map: Optional[List[List[float]]],
        hover_valid: bool,
        hover_hint: str,
    ) -> None:
        """Render a crisp floating tooltip card displaying the hovered object's name & water status."""
        if self.hover_tile is None or self.game is None:
            return
        hx, hy = self.hover_tile
        tile = self.game.grid.get(hx, hy)
        primary, extra = self._describe_tile_objects(hx, hy)

        # Water depth tier tag
        w = tile.water
        crit = float(self.game.grid.physics["critical_water_level"])
        deep = float(self.game.grid.physics["deep_water_threshold"])
        min_nav = self.game.grid.min_boat_water()
        if w >= crit:
            w_tag, w_col = self._t("water_state_fatal"), ACCENT_RED
        elif w >= deep:
            w_tag, w_col = self._t("water_state_deep"), ACCENT_AMBER
        elif w >= min_nav or tile.is_canal or tile.is_estuary:
            w_tag, w_col = self._t("water_state_nav"), ACCENT_CYAN
        else:
            w_tag, w_col = self._t("water_state_dry"), TEXT_MUTED

        water_lbl = "Eau" if self.lang == "fr" else "Water"
        ml_part = f"  |  ML T+3: {int(risk_map[hy][hx] * 100)}%" if (risk_map is not None and not tile.is_estuary) else ""
        stat_line = f"{water_lbl}: {int(round(w * 100))}% ({w_tag}){ml_part}"

        t_title = self.fonts["body_b"].render(primary, True, TEXT_MAIN)
        t_extra = self.fonts["small_b"].render(extra, True, ACCENT_AMBER) if extra else None
        t_stat = self.fonts["small"].render(stat_line, True, w_col)
        t_hint = self.fonts["tiny"].render(hover_hint, True, ACCENT_CYAN if hover_valid else (252, 165, 165))

        lines_w = [t_title.get_width(), t_stat.get_width(), t_hint.get_width()]
        if t_extra:
            lines_w.append(t_extra.get_width())
        tw = max(lines_w) + 24
        th = 66 + (18 if t_extra else 0)

        # Anchor cleanly beside the hovered tile, flipping automatically near edges!
        tile_px = gx0 + hx * self.TILE_SIZE
        tile_py = gy0 + hy * self.TILE_SIZE
        tip_x = tile_px + self.TILE_SIZE + 10
        if tip_x + tw > gx0 + grid_w - 4:
            tip_x = tile_px - tw - 10
        tip_x = max(gx0 + 4, min(gx0 + grid_w - tw - 4, tip_x))
        tip_y = tile_py - 4
        if tip_y + th > gy0 + grid_h - 4:
            tip_y = gy0 + grid_h - th - 4
        tip_y = max(gy0 + 4, tip_y)

        _draw_panel(self.screen, (tip_x, tip_y, tw, th), bg=(10, 18, 34), border=ACCENT_CYAN if hover_valid else ACCENT_AMBER, radius=10, border_w=2, alpha=242)
        cy = tip_y + 8
        self.screen.blit(t_title, (tip_x + 12, cy))
        cy += 20
        if t_extra:
            self.screen.blit(t_extra, (tip_x + 12, cy))
            cy += 17
        self.screen.blit(t_stat, (tip_x + 12, cy))
        cy += 17
        self.screen.blit(t_hint, (tip_x + 12, cy))

    def _handle_grid_click(self, gx: int, gy: int) -> None:
        if self.game is None or self.game.finished:
            return
        kind, bid, valid, _ = self._preview_tile_action(gx, gy)
        if kind == "select_boat" and bid is not None:
            self.selected_boat_id = bid
            self.audio.play_sfx("select")
            self._toast(self._t("override_pick_target", id=bid), ACCENT_CYAN, 2.4)
        elif kind == "no_water":
            self.audio.play_sfx("alert")
            self._toast(self._t("toast_no_water"), ACCENT_RED, 2.2)
        elif kind == "redirect" and bid is not None:
            ok, reason = self.game.action_override_boat(bid, (gx, gy))
            if ok:
                self.audio.play_sfx("override")
                self._toast(f"Boat #{bid} -> ({gx},{gy})!", ACCENT_AMBER, 2.0)
                self.selected_boat_id = None
            else:
                self.audio.play_sfx("alert")
                msg = self._t("toast_no_water") if reason == "no_water" else ("No AP left!" if reason == "no_ap" else "Invalid target.")
                self._toast(msg, ACCENT_RED, 2.0)
        elif kind == "drain":
            ok, reason = self.game.action_clear_drain(gx, gy)
            if ok:
                self.audio.play_sfx("clear_drain")
                self._toast(f"Drain cleared at ({gx},{gy})!", ACCENT_TEAL, 2.0)
            else:
                self.audio.play_sfx("alert")
                self._toast("No AP left!" if reason == "no_ap" else "Click a red clogged drain!", ACCENT_RED, 1.8)
        elif kind == "dike":
            ok, reason = self.game.action_place_dike(gx, gy)
            if ok:
                self.audio.play_sfx("build_dike")
                self._toast(f"Sandbag dike placed at ({gx},{gy})!", ACCENT_AMBER, 1.8)
            else:
                self.audio.play_sfx("alert")
                self._toast("No AP left!" if reason == "no_ap" else "Cannot place dike here.", ACCENT_RED, 1.8)
        else:
            self.audio.play_sfx("alert")
            self._toast(self._t("hint_invalid"), ACCENT_RED, 1.4)

    # ------------------------------------------------------------------
    # 1. IMPROVED MAIN MENU (Glass Command Card + Direct Shortcuts)
    # ------------------------------------------------------------------
    def _render_menu(self) -> None:
        self.screen.blit(self.assets.image("menu_bg_douala.png", (W, H)), (0, 0))

        # Subtle living Douala rain & pulsing rescue boat searchlight over the Wouri Bridge hero art
        fx = pygame.Surface((W, H), pygame.SRCALPHA)
        for rx, ry, length, _ in self._menu_rain:
            pygame.draw.line(fx, (186, 230, 253, 44), (int(rx), int(ry)), (int(rx - length * 0.25), int(ry + length)), 1)
        beam_a = int(28 + 18 * math.sin(self._menu_time * 2.2))
        pygame.draw.ellipse(fx, (254, 240, 138, beam_a), (945, 368, 175, 58))
        self.screen.blit(fx, (0, 0))

        self.screen.blit(self._menu_scrim, (0, 0))
        self._draw_top_utilities()

        # Sleek frosted glass Left Command Panel
        px, py, pw, ph = 46, 52, 448, 614
        _draw_panel(self.screen, (px, py, pw, ph), bg=(10, 19, 34), border=(56, 94, 134), radius=18, border_w=2, alpha=222)
        # Subtle glowing top accent stripe
        pygame.draw.rect(self.screen, ACCENT_AMBER, (px + 28, py, 96, 4), border_radius=2)

        lx = px + 28
        cw = pw - 56
        _draw_pill(self.screen, self.fonts, lx, py + 22, self._t("badge_douala"), (15, 44, 66), ACCENT_CYAN, ACCENT_CYAN)
        self.screen.blit(self.fonts["hero"].render("WOURI SHIELD", True, TEXT_MAIN), (lx, py + 58))
        self.screen.blit(self.fonts["h3"].render(self._t("subtitle"), True, ACCENT_AMBER), (lx, py + 120))
        _draw_wrapped(self.screen, self.fonts["body"], self._t("menu_desc"), (215, 225, 238), lx, py + 150, cw, 20)

        # Compact Campaign Progress Strip inside glass card
        next_lvl = self.selected_level if self.demo_mode else min(3, max(self.campaign.completed_levels.keys(), default=0) + 1)
        has_prog = bool(self.campaign.completed_levels) or self.campaign.credits > 0
        strip_border = ACCENT_GREEN if self.demo_mode else PANEL_BORDER
        _draw_panel(self.screen, (lx, py + 226, cw, 44), bg=(16, 30, 50), border=strip_border, radius=10, border_w=1)
        if self.demo_mode:
            boats_n = self.campaign.boat_count(int(self.settings["game"]["base_boat_count"]))
            ap_n = self.campaign.action_points(int(self.settings["game"]["base_action_points"]), int(self.settings["upgrades"]["extra_ap"]["increment"]))
            if self.lang == "fr":
                stat_txt = f"DEMO TOUT DEBLOQUE · T0/T1/T2 · {boats_n} Bateaux · {ap_n} PA"
            else:
                stat_txt = f"DEMO ALL UNLOCKED · T0/T1/T2 · {boats_n} Boats · {ap_n} AP"
            stat_col = ACCENT_GREEN
        else:
            stat_txt = f"AI: Tier {self.campaign.equipped_ai_tier}  ·  Districts: {len(self.campaign.completed_levels)}/3  ·  {self.campaign.credits:,} CR"
            stat_col = ACCENT_TEAL
        self.screen.blit(self.fonts["small_b"].render(stat_txt, True, stat_col), (lx + 14, py + 240))

        # Clean Ergonomic Menu Buttons with upgraded custom icons
        boat_ic = self.assets.svg("boat", (28, 28))
        shelter_ic = self.assets.image("shelter.png", (26, 26))
        dike_ic = self.assets.svg("dike", (24, 24))

        by = py + 290
        lvl_cfg = self.levels[next_lvl - 1]
        start_lbl = self._t("btn_start_demo") if self.demo_mode else (self._t("btn_continue") if has_prog else self._t("btn_start"))
        start_sub = f"Lvl {next_lvl}: {lvl_cfg[f'name_{self.lang}']}  ·  Tier {self.campaign.equipped_ai_tier} AI"

        self._register_btn(
            (lx, by, cw, 62),
            start_lbl,
            lambda: self.start_level(next_lvl),
            bg=ACCENT_ORANGE,
            border=(253, 186, 116),
            text_col=(255, 255, 255),
            subtext=start_sub,
            icon=boat_ic,
            font_key="h3",
        )

        # Paired 2-column row: District Select + AI Lab Shop
        half = (cw - 12) // 2
        self._register_btn(
            (lx, by + 76, half, 50),
            self._t("btn_districts"),
            self.go_districts,
            bg=(18, 36, 58),
            border=ACCENT_CYAN,
            icon=shelter_ic,
            font_key="small_b",
        )
        self._register_btn(
            (lx + half + 12, by + 76, half, 50),
            self._t("btn_ai_lab"),
            self.go_shop,
            bg=(34, 24, 58),
            border=ACCENT_PURPLE,
            text_col=(233, 213, 255),
            icon=dike_ic,
            font_key="small_b",
        )

        # Full-width AI Benchmark button (1-click access)
        self._register_btn(
            (lx, by + 138, cw, 48),
            self._t("btn_benchmark"),
            self.go_benchmark_view,
            bg=(22, 32, 56),
            border=ACCENT_TEAL,
            text_col=(153, 246, 228),
            font_key="body_b",
        )

        # Paired bottom utility row: How to Play + Quit
        self._register_btn(
            (lx, by + 198, cw - 120, 44),
            self._t("btn_howto"),
            lambda: setattr(self, "show_howto", True),
            bg=(18, 32, 52),
            border=PANEL_BORDER,
            font_key="small_b",
        )
        self._register_btn(
            (lx + cw - 108, by + 198, 108, 44),
            self._t("btn_quit"),
            lambda: setattr(self, "running", False),
            bg=(38, 18, 28),
            border=(140, 54, 68),
            text_col=(252, 165, 165),
            font_key="small_b",
        )

        # One-click Live Demo Mode (Unlock All) button positioned cleanly above the right bottom card
        if self.demo_mode:
            self._register_btn(
                (W - 404, H - 238, 364, 54),
                self._t("btn_demo_active"),
                self.toggle_demo_mode,
                bg=(14, 56, 42),
                border=ACCENT_GREEN,
                text_col=(187, 247, 208),
                subtext=self._t("btn_demo_active_sub"),
                font_key="small_b",
            )
        else:
            self._register_btn(
                (W - 404, H - 238, 364, 54),
                self._t("btn_demo_enable"),
                self.toggle_demo_mode,
                bg=(34, 22, 62),
                border=ACCENT_PURPLE,
                text_col=(233, 213, 255),
                subtext=self._t("btn_demo_enable_sub"),
                font_key="small_b",
            )

        # Right bottom translucent AI Progression & Benchmark Summary Card
        _draw_panel(self.screen, (W - 404, H - 172, 364, 118), bg=(10, 20, 36), border=ACCENT_TEAL, radius=14, alpha=212)
        self.screen.blit(self.fonts["small_b"].render(self._t("ai_prog_title"), True, ACCENT_TEAL), (W - 384, H - 158))
        _draw_wrapped(self.screen, self.fonts["small"], self._t("ai_prog_desc"), TEXT_MAIN, W - 384, H - 134, 324, 17)
        self.screen.blit(
            self.fonts["tiny"].render(
                f"AI Benchmark ML R² = {self.benchmark_data.get('ml_predictor_r2', 0.99):.3f} · 16x11 SVG Map · CC0 Audio",
                True,
                TEXT_MUTED,
            ),
            (W - 384, H - 74),
        )

        self.screen.blit(self.fonts["small"].render(self._t("footer_credits"), True, (203, 213, 225)), (px, H - 34))

        if self.show_howto:
            self._render_howto_modal()

    def _render_howto_modal(self) -> None:
        ov = pygame.Surface((W, H), pygame.SRCALPHA)
        ov.fill((5, 10, 18, 200))
        self.screen.blit(ov, (0, 0))
        mw, mh = 860, 470
        mx, my = (W - mw) // 2, (H - mh) // 2
        _draw_panel(self.screen, (mx, my, mw, mh), bg=(16, 28, 46), border=ACCENT_CYAN, radius=16)
        self.screen.blit(self.fonts["h2"].render(self._t("howto_title"), True, ACCENT_AMBER), (mx + 28, my + 24))

        cy = my + 72
        for line in self._t("howto_lines"):
            cy = _draw_wrapped(self.screen, self.fonts["body"], line, TEXT_MAIN, mx + 28, cy, mw - 56, 21) + 12

        self._clickables.clear()
        self._register_btn(
            (mx + mw - 168, my + mh - 62, 140, 42),
            self._t("btn_close"),
            lambda: setattr(self, "show_howto", False),
            bg=ACCENT_ORANGE,
            border=(253, 186, 116),
            text_col=(255, 255, 255),
            font_key="body_b",
        )

    # ------------------------------------------------------------------
    # 2. DISTRICT SELECT & MISSION BRIEFING
    # ------------------------------------------------------------------
    def _render_districts(self) -> None:
        self.screen.blit(self._submenu_bg, (0, 0))

        _draw_panel(self.screen, (0, 0, W, 58), bg=(12, 22, 38), border=PANEL_BORDER, radius=0, border_w=1, alpha=240)
        self._register_btn((18, 13, 120, 32), self._t("btn_back_menu"), self.go_menu, bg=PANEL_ALT, border=PANEL_BORDER, radius=8, font_key="tiny")
        self.screen.blit(self.fonts["h1"].render(self._t("select_header"), True, TEXT_MAIN), (154, 13))
        self._draw_top_utilities()

        card_w, card_h = 386, 446
        gap = 24
        start_x = (W - (3 * card_w + 2 * gap)) // 2
        cy = 82

        for idx, lvl in enumerate(self.levels):
            lnum = int(lvl["number"])
            x = start_x + idx * (card_w + gap)
            is_sel = lnum == self.selected_level
            card_r = pygame.Rect(x, cy, card_w, card_h)
            _draw_panel(self.screen, card_r, bg=(15, 26, 44), border=ACCENT_AMBER if is_sel else PANEL_BORDER, radius=14, border_w=3 if is_sel else 2, alpha=238)

            def _select_this(n=lnum):
                self.selected_level = n
                self.audio.play_sfx("select")

            self._clickables.append((card_r, _select_this))

            # Genuine data-driven 16x11 miniature Douala map!
            map_r = pygame.Rect(x + 16, cy + 16, 354, 136)
            self.screen.blit(self._district_minimaps[lnum], map_r.topleft)

            if lnum in self.campaign.completed_levels:
                st_txt, st_col = self._t("status_done", pct=self.campaign.completed_levels[lnum]), ACCENT_GREEN
            elif lnum == 3:
                st_txt, st_col = self._t("status_hard"), ACCENT_RED
            else:
                st_txt, st_col = self._t("status_active"), ACCENT_AMBER
            _draw_pill(self.screen, self.fonts, map_r.x + 10, map_r.bottom - 32, st_txt, (10, 18, 32), st_col, st_col)

            self.screen.blit(self.fonts["small_b"].render(self._t("level_n", n=lnum), True, ACCENT_CYAN), (x + 18, cy + 164))
            self.screen.blit(self.fonts["h2"].render(lvl[f"name_{self.lang}"], True, TEXT_MAIN), (x + 18, cy + 186))
            self.screen.blit(self.fonts["body_b"].render(lvl[f"threat_{self.lang}"], True, [ACCENT_GREEN, ACCENT_AMBER, ACCENT_RED][idx]), (x + 18, cy + 216))

            _draw_panel(self.screen, (x + 18, cy + 248, card_w - 36, 38), bg=PANEL_ALT, border=PANEL_BORDER, radius=8, border_w=1)
            self.screen.blit(self.fonts["small_b"].render(self._t("duration", n=lvl["max_turns"]), True, TEXT_MAIN), (x + 28, cy + 259))
            self.screen.blit(self.fonts["small_b"].render(self._t("goal", pct=lvl["target_survival_pct"]), True, ACCENT_GREEN), (x + 185, cy + 259))

            _draw_wrapped(self.screen, self.fonts["small"], lvl[f"brief_{self.lang}"], TEXT_MUTED, x + 18, cy + 300, card_w - 36, 18)

            _draw_panel(self.screen, (x + 18, cy + 388, card_w - 36, 36), bg=(24, 28, 56), border=ACCENT_PURPLE, radius=8, border_w=1)
            self.screen.blit(self.fonts["small_b"].render(lvl[f"recommended_ai_{self.lang}"], True, (216, 180, 254)), (x + 28, cy + 397))

        # Bottom loadout & deploy bar
        _draw_panel(self.screen, (start_x, 550, W - 2 * start_x, 140), bg=(14, 24, 42), border=PANEL_BORDER, radius=14, alpha=240)
        ai_names = {0: self._t("tier0_name"), 1: self._t("tier1_name"), 2: self._t("tier2_name")}
        self.screen.blit(self.fonts["small_b"].render(self._t("loadout_title"), True, TEXT_MUTED), (start_x + 22, 566))
        self.screen.blit(
            self.fonts["h3"].render(
                self._t("ai_equipped_lbl", name=f"Tier {self.campaign.equipped_ai_tier} — {ai_names[self.campaign.equipped_ai_tier]}"),
                True,
                ACCENT_CYAN,
            ),
            (start_x + 22, 594),
        )
        self.screen.blit(
            self.fonts["body"].render(
                self._t(
                    "loadout_stats",
                    boats=self.campaign.boat_count(int(self.settings["game"]["base_boat_count"])),
                    cap=self.campaign.boat_capacity(int(self.settings["game"]["base_boat_capacity"])),
                    ap=self.campaign.action_points(int(self.settings["game"]["base_action_points"])),
                    cr=self.campaign.credits,
                ),
                True,
                TEXT_MAIN,
            ),
            (start_x + 22, 628),
        )

        self._register_btn(
            (W - start_x - 495, 592, 190, 58),
            self._t("btn_open_lab"),
            self.go_shop,
            bg=(34, 24, 58),
            border=ACCENT_PURPLE,
            text_col=(233, 213, 255),
            font_key="body_b",
        )
        self._register_btn(
            (W - start_x - 285, 592, 262, 58),
            self._t("btn_deploy", n=self.selected_level),
            lambda: self.start_level(self.selected_level),
            bg=ACCENT_ORANGE,
            border=(253, 186, 116),
            text_col=(255, 255, 255),
            icon=self.assets.svg("boat", (26, 26)),
            font_key="h3",
        )

    # ------------------------------------------------------------------
    # 3. LARGE PANORAMIC MAP (864x594) + COMPACT ZERO-WASTE COMMAND DOCK
    # ------------------------------------------------------------------
    def _render_play(self) -> None:
        assert self.game is not None
        g = self.game
        grid = g.grid
        plan = g.current_plan

        self.screen.fill(BG_DARK)

        # Top HUD Bar (54px)
        _draw_panel(self.screen, (0, 0, W, 54), bg=(14, 24, 40), border=PANEL_BORDER, radius=0, border_w=1)
        d_name = g.level_cfg[f"name_{self.lang}"].upper()
        self.screen.blit(self.fonts["h3"].render(f"{d_name} · LVL {g.level_cfg['number']}", True, TEXT_MAIN), (18, 7))
        clogged_cnt = sum(1 for t in grid.all_tiles() if t.drain == "clogged")
        short_threat = g.level_cfg[f"threat_{self.lang}"].split("+")[0].strip().upper()
        self.screen.blit(
            self.fonts["tiny"].render(f"{short_threat} · {clogged_cnt} DRAINS · GOAL >= {g.level_cfg['target_survival_pct']}%", True, ACCENT_AMBER),
            (18, 31),
        )

        # Status pills neatly aligned in top bar (with visible LOST counter!)
        p1 = _draw_pill(self.screen, self.fonts, 315, 14, self._t("turn_pill", cur=g.turn, max=g.max_turns), (24, 42, 68), TEXT_MAIN, PANEL_BORDER)
        p2 = _draw_pill(
            self.screen,
            self.fonts,
            p1.right + 8,
            14,
            self._t("saved_pill", saved=g.rescued_total, total=g.total_residents, pct=g.survival_pct),
            (16, 56, 42),
            ACCENT_GREEN,
            ACCENT_GREEN,
        )
        lost_active = g.lost_residents > 0
        p_lost = _draw_pill(
            self.screen,
            self.fonts,
            p2.right + 8,
            14,
            self._t("lost_pill", lost=g.lost_residents),
            (92, 18, 26) if lost_active else (22, 32, 48),
            (254, 202, 202) if lost_active else TEXT_DIM,
            ACCENT_RED if lost_active else PANEL_BORDER,
        )
        p3 = _draw_pill(
            self.screen,
            self.fonts,
            p_lost.right + 8,
            14,
            self._t("credits_pill", cr=self.campaign.credits + g.credits_earned),
            (58, 40, 14),
            ACCENT_AMBER,
            ACCENT_AMBER,
        )
        _draw_pill(self.screen, self.fonts, p3.right + 8, 14, self._t("ap_pill", ap=g.ap, max_ap=g.max_ap), (22, 48, 72), ACCENT_CYAN, ACCENT_CYAN)
        self._draw_top_utilities()

        # ------------------------------------------------------------------
        # LARGE 16x11 PANORAMIC DOUALA MAP (864 x 594 px!)
        # ------------------------------------------------------------------
        TILE = self.TILE_SIZE
        shx, shy = self.water_fx.get_shake_offset()
        gx0, gy0 = self.GRID_X0 + shx, self.GRID_Y0 + shy
        grid_w, grid_h = grid.width * TILE, grid.height * TILE
        _draw_panel(self.screen, (gx0 - 4, gy0 - 4, grid_w + 8, grid_h + 8), bg=(8, 16, 28), border=PANEL_BORDER, radius=10)

        mx, my = self._mouse_canvas_pos()
        if gx0 <= mx < gx0 + grid_w and gy0 <= my < gy0 + grid_h:
            self.hover_tile = ((mx - gx0) // TILE, (my - gy0) // TILE)
        else:
            self.hover_tile = None

        terrain_svg = {
            "urban": self.assets.svg("tile_urban", (TILE, TILE)),
            "highground": self.assets.svg("tile_highground", (TILE, TILE)),
            "park": self.assets.svg("tile_park", (TILE, TILE)),
            "canal": self.assets.svg("tile_canal", (TILE, TILE)),
            "road_h": self.assets.svg("tile_road_h", (TILE, TILE)),
            "road_v": self.assets.svg("tile_road_v", (TILE, TILE)),
            "road_cross": self.assets.svg("tile_road_cross", (TILE, TILE)),
            "shoreline": self.assets.svg("tile_shoreline", (TILE, TILE)),
            "estuary": self.assets.svg("tile_estuary", (TILE, TILE)),
        }
        bldg_svg = {
            "shelter": self.assets.image("shelter.png", (52, 52)),
            "clinic": self.assets.svg("clinic", (48, 48)),
            "house_terracotta": self.assets.svg("house_terracotta", (48, 48)),
            "house_zinc": self.assets.svg("house_zinc", (48, 48)),
        }
        sp_dike = self.assets.svg("dike", (46, 46))
        sp_drain_c = self.assets.svg("drain_clogged", (44, 44))
        sp_drain_ok = self.assets.svg("drain_clear", (44, 44))
        sp_cit = self.assets.svg("citizen_marker", (24, 24))
        sp_casualty = self.assets.svg("casualty", (32, 32))
        sp_boat = self.assets.svg("boat", (46, 46))

        risk_map = plan.risk_heatmap_t3 if (plan and self.show_ml_heatmap) else None

        # Pass 1: Cohesive SVG Terrain
        for y in range(grid.height):
            for x in range(grid.width):
                tile = grid.tiles[y][x]
                self.screen.blit(terrain_svg.get(tile.terrain, terrain_svg["urban"]), (gx0 + x * TILE, gy0 + y * TILE))

        # Pass 2: 4-Tier Depth-Colored Animated Water, Puddles, Foam, Deep Currents & Drain Swirls
        highlight_nav = self.selected_boat_id is not None or self.active_tool == "override"
        self.water_fx.draw_water_layer(self.screen, gx0, gy0, grid, highlight_navigable=highlight_nav)

        # Pass 3A: ML Risk Heatmap, Subtle Gridlines, Buildings, Drains & Dikes
        for y in range(grid.height):
            for x in range(grid.width):
                tile = grid.tiles[y][x]
                tx, ty = gx0 + x * TILE, gy0 + y * TILE

                if risk_map is not None and not tile.is_estuary and not tile.is_high_ground:
                    rv = risk_map[y][x]
                    if rv >= 0.65:
                        hm = pygame.Surface((TILE, TILE), pygame.SRCALPHA)
                        high_r = rv >= 0.85
                        fill_c = (239, 68, 68, 56) if high_r else (245, 158, 11, 42)
                        line_c = (248, 113, 113, 165) if high_r else (251, 191, 36, 140)
                        hm.fill(fill_c)
                        for off in range(-TILE, TILE, 14):
                            pygame.draw.line(hm, (*line_c[:3], 48), (off, TILE), (off + TILE, 0), 2)
                        pygame.draw.rect(hm, line_c, (1, 1, TILE - 2, TILE - 2), width=2)
                        self.screen.blit(hm, (tx, ty))

                pygame.draw.rect(self.screen, (15, 23, 42), (tx, ty, TILE, TILE), width=1)

                if tile.building in bldg_svg:
                    pad = 2 if tile.building == "shelter" else 3
                    self.screen.blit(bldg_svg[tile.building], (tx + pad, ty + pad))

                if tile.drain == "clogged":
                    self.screen.blit(sp_drain_c, (tx + 5, ty + 5))
                elif tile.drain == "clear":
                    self.screen.blit(sp_drain_ok, (tx + 5, ty + 5))

                if tile.has_dike:
                    self.screen.blit(sp_dike, (tx + 4, ty + 4))
                    self.screen.blit(self.fonts["tiny"].render(f"{tile.dike_turns}t", True, (254, 243, 199)), (tx + 4, ty + 2))

        # Pass 3B: Rising Floodwater Submersion Overlay ON Buildings + Vertical Micro Water-Level Gauges!
        self.water_fx.draw_building_submersion(self.screen, gx0, gy0, grid)

        # Pass 3C: Crisp Residents, Lethal Warnings, Casualties & Optional Depth%/Elevation Numbers ON TOP
        for y in range(grid.height):
            for x in range(grid.width):
                tile = grid.tiles[y][x]
                tx, ty = gx0 + x * TILE, gy0 + y * TILE

                if tile.residents > 0:
                    crit = float(grid.physics["critical_water_level"])
                    danger = float(grid.physics.get("danger_water_level", 0.60))
                    if tile.water >= danger:
                        pulse_r = int(170 + 85 * math.sin(time.time() * 8.0))
                        pygame.draw.rect(self.screen, (pulse_r, 38, 38), (tx + 1, ty + 1, TILE - 2, TILE - 2), width=3)
                        ratio = min(1.0, tile.water / max(0.1, crit))
                        pygame.draw.rect(self.screen, (20, 10, 14), (tx + 4, ty + 3, TILE - 13, 5), border_radius=2)
                        bar_c = (239, 68, 68) if ratio >= 0.82 else (245, 158, 11)
                        pygame.draw.rect(self.screen, bar_c, (tx + 4, ty + 3, int((TILE - 13) * ratio), 5), border_radius=2)

                    self.screen.blit(sp_cit, (tx + 2, ty + 27))
                    badge = pygame.Rect(tx + 23, ty + 31, 24, 19)
                    pygame.draw.rect(self.screen, (15, 23, 42), badge, border_radius=6)
                    bcol = ACCENT_RED if tile.water >= danger else (ACCENT_AMBER if tile.vulnerable else TEXT_MAIN)
                    pygame.draw.rect(self.screen, bcol, badge, width=1, border_radius=6)
                    self.screen.blit(self.fonts["tiny"].render(f"x{tile.residents}", True, bcol), (tx + 28, ty + 33))
                elif tile.casualties > 0:
                    self.screen.blit(sp_casualty, (tx + 11, ty + 8))
                    cbadge = pygame.Rect(tx + 14, ty + 34, 26, 16)
                    pygame.draw.rect(self.screen, (127, 29, 29), cbadge, border_radius=5)
                    pygame.draw.rect(self.screen, (252, 165, 165), cbadge, width=1, border_radius=5)
                    ct = self.fonts["tiny"].render(f"-{tile.casualties}", True, (255, 255, 255))
                    self.screen.blit(ct, (cbadge.centerx - ct.get_width() // 2, cbadge.y + 1))

                if self.show_water_pct and not tile.is_estuary and tile.water >= 0.05:
                    pct_w = int(round(tile.water * 100))
                    wcol = ACCENT_RED if pct_w >= 85 else (ACCENT_AMBER if pct_w >= 62 else (186, 230, 253))
                    self.screen.blit(self.fonts["tiny"].render(f"{pct_w}%", True, wcol), (tx + 3, ty + 2))
                elif self.show_elevation and not tile.is_estuary:
                    self.screen.blit(self.fonts["tiny"].render(f"{int(tile.elevation * 100)}", True, (203, 213, 225)), (tx + 3, ty + 2))

        # Pulsing teal highlight on Tier 2 AI Field Tip recommended tile
        if plan and plan.field_tip and plan.field_tip.coord is not None:
            fx, fy = plan.field_tip.coord
            pulse = int(165 + 85 * math.sin(time.time() * 4.5))
            pygame.draw.rect(self.screen, (20, pulse, 180), (gx0 + fx * TILE + 1, gy0 + fy * TILE + 1, TILE - 2, TILE - 2), width=3)

        # Smart Hovered Tile Preview Border
        hover_hint = ""
        hover_valid = True
        if self.hover_tile is not None:
            hx, hy = self.hover_tile
            _, _, hover_valid, hover_hint = self._preview_tile_action(hx, hy)
            hcol = ACCENT_CYAN if hover_valid else ACCENT_RED
            pygame.draw.rect(self.screen, hcol, (gx0 + hx * TILE, gy0 + hy * TILE, TILE, TILE), width=3)

        # AI Planned Paths & Target Brackets
        def tile_center(c: int, r: int) -> Tuple[int, int]:
            return (gx0 + c * TILE + TILE // 2, gy0 + r * TILE + TILE // 2)

        def draw_brackets(c: int, r: int, color):
            bx, by = gx0 + c * TILE + 2, gy0 + r * TILE + 2
            s, b = TILE - 4, 12
            for px, py, dx, dy in (
                (bx, by, b, 0), (bx, by, 0, b),
                (bx + s, by, -b, 0), (bx + s, by, 0, b),
                (bx, by + s, b, 0), (bx, by + s, 0, -b),
                (bx + s, by + s, -b, 0), (bx + s, by + s, 0, -b),
            ):
                pygame.draw.line(self.screen, color, (px, py), (px + dx, py + dy), 3)

        if self.show_ai_paths and plan:
            for idx, boat in enumerate(g.boats):
                bp = plan.boat_plans.get(boat.boat_id)
                if not bp or len(bp.path) <= 1:
                    continue
                col = ACCENT_GREEN if bp.is_override else BOAT_COLORS[idx % len(BOAT_COLORS)]
                for i in range(len(bp.path) - 1):
                    _draw_dashed_line(self.screen, col, tile_center(*bp.path[i]), tile_center(*bp.path[i + 1]), width=4)
                if bp.target:
                    draw_brackets(bp.target[0], bp.target[1], col)

        # Pass 4: Boat Wakes, Raindrop Splash Rings & Tropical Rain Streaks
        self.water_fx.draw_wakes_and_rain(self.screen, gx0, gy0)

        # Draw Boats with smooth glide + water bobbing + crisp PNG seat-pip counter badges!
        rot_map = {"N": 0, "E": -90, "S": 180, "W": 90}
        pip_empty = self.assets.image("boat_badges/pip_empty.png")
        pip_std = self.assets.image("boat_badges/pip_std.png")
        pip_vuln = self.assets.image("boat_badges/pip_vuln.png")

        for idx, boat in enumerate(g.boats):
            rot = pygame.transform.rotate(sp_boat, rot_map.get(boat.facing, 0))
            cx, cy = self.water_fx.get_boat_screen_pos(boat, gx0, gy0)
            if self.selected_boat_id == boat.boat_id:
                pygame.draw.rect(self.screen, ACCENT_GREEN, (gx0 + boat.x * TILE, gy0 + boat.y * TILE, TILE, TILE), width=3)
            self.screen.blit(rot, (int(cx - rot.get_width() / 2), int(cy - rot.get_height() / 2)))

            # High-DPI PNG Boat Counter Badge (B1 + seat pips + count!)
            badge_name = "boat_badges/boat_badge_full.png" if boat.is_full else f"boat_badges/boat_badge_{((boat.boat_id - 1) % 3) + 1}.png"
            badge_img = self.assets.image(badge_name)
            bw_px, bh_px = badge_img.get_size()
            bx_badge = max(gx0, min(gx0 + grid_w - bw_px, int(cx - bw_px // 2)))
            by_badge = max(gy0, int(cy - TILE // 2 - bh_px + 3))
            self.screen.blit(badge_img, (bx_badge, by_badge))

            # Boat ID inside left colored tab (x=3..18)
            id_txt = self.fonts["tiny"].render(f"B{boat.boat_id}", True, (12, 18, 30))
            self.screen.blit(id_txt, (bx_badge + 10 - id_txt.get_width() // 2, by_badge + 3))

            # Seat pip LEDs (up to 4 shown cleanly in compact row; if cap > 4, show crisp numeral)
            if boat.capacity <= 4:
                px_start = bx_badge + 21
                for slot in range(boat.capacity):
                    if slot < boat.passengers_vulnerable:
                        pimg = pip_vuln
                    elif slot < boat.passengers:
                        pimg = pip_std
                    else:
                        pimg = pip_empty
                    self.screen.blit(pimg, (px_start + slot * 10, by_badge + 6))
            else:
                cnt_col = (187, 247, 208) if boat.is_full else TEXT_MAIN
                ct = self.fonts["tiny"].render(f"{boat.passengers}/{boat.capacity}", True, cnt_col)
                self.screen.blit(ct, (bx_badge + 40 - ct.get_width() // 2, by_badge + 3))

        # Pass 5: Dramatic Casualty Shockwaves, Splash Bursts & Floating "-N LOST!" Popups ON TOP
        self.water_fx.draw_casualty_effects(self.screen, gx0, gy0, self.fonts["small_b"], lang=self.lang)

        # Pass 6: Floating Object-Name Hover Tooltip right beside hovered tile
        self._draw_hover_tooltip(gx0, gy0, grid_w, grid_h, risk_map, hover_valid, hover_hint)

        # Bottom Map Footer Strip (anchored cleanly at unshaken GRID_X0/GRID_Y0)
        bar_y = self.GRID_Y0 + grid_h + 10
        _draw_panel(self.screen, (self.GRID_X0 - 4, bar_y, grid_w + 8, 42), bg=PANEL_BG, border=PANEL_BORDER, radius=10, border_w=1)

        if self.hover_tile is not None:
            ht = grid.get(*self.hover_tile)
            obj_name, _ = self._describe_tile_objects(ht.x, ht.y)
            info = f"{obj_name} ({ht.x},{ht.y})  ·  {hover_hint}"
            self.screen.blit(self.fonts["small_b"].render(info, True, ACCENT_CYAN if hover_valid else ACCENT_RED), (self.GRID_X0 + 8, bar_y + 13))
        else:
            # Visual 4-Tier Water Depth Color Scale Legend right under the map!
            legend_items = [
                ((52, 68, 88), "Dry <18%" if self.lang == "en" else "Sec <18%"),
                ((28, 160, 215), "Boat 18%" if self.lang == "en" else "Nav. 18%"),
                ((12, 74, 152), "Deep 62%" if self.lang == "en" else "Fort 62%"),
                ((138, 28, 56), "Fatal 85%" if self.lang == "en" else "Mortel 85%"),
            ]
            lx_cur = gx0 + 10
            for sw_col, sw_lbl in legend_items:
                pygame.draw.rect(self.screen, sw_col, (lx_cur, bar_y + 14, 14, 14), border_radius=3)
                pygame.draw.rect(self.screen, (148, 163, 184), (lx_cur, bar_y + 14, 14, 14), width=1, border_radius=3)
                st = self.fonts["small_b"].render(sw_lbl, True, TEXT_MUTED)
                self.screen.blit(st, (lx_cur + 19, bar_y + 13))
                lx_cur += 19 + st.get_width() + 14

        # 0-AP Layer toggle pills docked cleanly on the right of the map footer
        def toggle_ml():
            self.show_ml_heatmap = not self.show_ml_heatmap
            self.audio.play_sfx("select")
            if self.show_ml_heatmap and self.campaign.equipped_ai_tier < 2:
                self._toast(self._t("tier2_locked_tip"), ACCENT_PURPLE, 2.8)

        def toggle_paths():
            self.show_ai_paths = not self.show_ai_paths
            self.audio.play_sfx("select")

        def toggle_water_pct():
            self.show_water_pct = not self.show_water_pct
            if self.show_water_pct:
                self.show_elevation = False
            self.audio.play_sfx("select")

        def toggle_elev():
            self.show_elevation = not self.show_elevation
            if self.show_elevation:
                self.show_water_pct = False
            self.audio.play_sfx("select")

        ml_on = self.show_ml_heatmap and self.campaign.equipped_ai_tier >= 2
        lx_end = gx0 + grid_w - 4
        r_el = _draw_pill(self.screen, self.fonts, lx_end - 76, bar_y + 8, f"[{'x' if self.show_elevation else ' '}] Elev", (20, 48, 42) if self.show_elevation else PANEL_ALT, ACCENT_GREEN if self.show_elevation else TEXT_MUTED, ACCENT_GREEN if self.show_elevation else PANEL_BORDER)
        self._clickables.append((r_el, toggle_elev))
        r_wp = _draw_pill(self.screen, self.fonts, r_el.x - 94, bar_y + 8, f"[{'x' if self.show_water_pct else ' '}] Eau%" if self.lang == "fr" else f"[{'x' if self.show_water_pct else ' '}] H2O%", (14, 52, 78) if self.show_water_pct else PANEL_ALT, ACCENT_CYAN if self.show_water_pct else TEXT_MUTED, ACCENT_CYAN if self.show_water_pct else PANEL_BORDER)
        self._clickables.append((r_wp, toggle_water_pct))
        r_pa = _draw_pill(self.screen, self.fonts, r_wp.x - 96, bar_y + 8, f"[{'x' if self.show_ai_paths else ' '}] Routes", (20, 48, 68) if self.show_ai_paths else PANEL_ALT, ACCENT_CYAN if self.show_ai_paths else TEXT_MUTED, ACCENT_CYAN if self.show_ai_paths else PANEL_BORDER)
        self._clickables.append((r_pa, toggle_paths))
        r_ml = _draw_pill(self.screen, self.fonts, r_pa.x - 100, bar_y + 8, f"[{'x' if ml_on else ' '}] ML T+3", (58, 24, 34) if ml_on else PANEL_ALT, (252, 165, 165) if ml_on else TEXT_MUTED, ACCENT_RED if ml_on else PANEL_BORDER)
        self._clickables.append((r_ml, toggle_ml))

        # ------------------------------------------------------------------
        # SLEEK COMPACT RIGHT COMMAND DOCK (x = 896..1264, width = 368px!)
        # ------------------------------------------------------------------
        rx = 896
        rw = W - rx - 16

        # 1. Active AI Model + Live T0/T1/T2 Switcher + Quick AI Lab link
        _draw_panel(self.screen, (rx, 62, rw, 74), bg=(22, 24, 48), border=ACCENT_PURPLE, radius=12)
        tier = self.campaign.equipped_ai_tier
        ai_short = {0: "Greedy Baseline", 1: "Risk-A* Planner", 2: "Predictive ML + MA"}[tier]
        self.screen.blit(self.fonts["h3"].render(f"AI TIER {tier}: {ai_short}", True, TEXT_MAIN), (rx + 12, 70))

        sx = rx + 12
        for t_opt in (0, 1, 2):
            unlocked = t_opt in self.campaign.unlocked_ai_tiers
            active = t_opt == tier
            lbl = f"T{t_opt}*" if active else (f"T{t_opt}" if unlocked else f"T{t_opt} -")
            p_bg = (68, 32, 108) if active else ((24, 38, 60) if unlocked else (16, 22, 34))
            p_fg = (233, 213, 255) if active else (TEXT_MAIN if unlocked else TEXT_DIM)
            p_bd = ACCENT_CYAN if active else (PANEL_BORDER if unlocked else (32, 42, 58))
            pr = _draw_pill(self.screen, self.fonts, sx, 100, lbl, p_bg, p_fg, p_bd, h=26)
            if unlocked and not active:
                self._clickables.append((pr, lambda t_val=t_opt: self._switch_equipped_ai_live(t_val)))
            sx = pr.right + 6

        self._register_btn((rx + rw - 92, 99, 80, 28), self._t("btn_ai_lab"), self.go_shop, bg=(42, 26, 72), border=ACCENT_PURPLE, text_col=(233, 213, 255), radius=8, font_key="tiny")

        # 2. Explainable AI Inspector — Tight, dynamic, zero empty void!
        _draw_panel(self.screen, (rx, 144, rw, 246), bg=PANEL_BG, border=PANEL_BORDER, radius=12)
        self.screen.blit(self.fonts["small_b"].render(self._t("explainer_title"), True, ACCENT_CYAN), (rx + 12, 154))

        ey = 176
        max_cards = min(len(g.boats), 2)
        card_h = 72 if max_cards == 2 else 104
        for idx, boat in enumerate(g.boats[:max_cards]):
            bp = plan.boat_plans.get(boat.boat_id) if plan else None
            bcol = ACCENT_GREEN if (bp and bp.is_override) else BOAT_COLORS[idx % len(BOAT_COLORS)]
            _draw_panel(self.screen, (rx + 10, ey, rw - 20, card_h), bg=PANEL_ALT, border=bcol, radius=8, border_w=1)
            if bp:
                if bp.is_override:
                    hdr = f"Boat #{boat.boat_id} -> {bp.target} [OVERRIDE]"
                elif bp.action_type == "shelter":
                    hdr = f"Boat #{boat.boat_id} -> Shelter ({boat.passengers}/{boat.capacity})"
                elif bp.action_type == "rescue":
                    hdr = f"Boat #{boat.boat_id} -> {bp.target}  [Urg {bp.urgency_score:.0f}%]"
                else:
                    hdr = f"Boat #{boat.boat_id} [Idle]"
                reason = bp.reason_fr if self.lang == "fr" else bp.reason_en
                self.screen.blit(self.fonts["small_b"].render(hdr, True, bcol), (rx + 18, ey + 6))
                _draw_wrapped(self.screen, self.fonts["small"], reason, TEXT_MAIN, rx + 18, ey + 24, rw - 36, 15, max_lines=3 if max_cards == 2 else 4)
            ey += card_h + 7

        # AI Field Tip / Upgrade Prompt cleanly anchored at bottom of explainer
        tip_y = 330
        _draw_panel(self.screen, (rx + 10, tip_y, rw - 20, 52), bg=(16, 44, 42), border=ACCENT_TEAL, radius=8, border_w=1)
        tip_txt = (plan.field_tip.reason_fr if self.lang == "fr" else plan.field_tip.reason_en) if (plan and plan.field_tip) else self._t("tier2_locked_tip")
        _draw_wrapped(self.screen, self.fonts["small"], tip_txt, (153, 246, 228), rx + 18, tip_y + 6, rw - 36, 15, max_lines=3)

        # 3. Ergonomic 2x2 Field Actions Toolbar WITH SVG ICONS (Smart + 1/2/3)
        _draw_panel(self.screen, (rx, 398, rw, 198), bg=PANEL_BG, border=PANEL_BORDER, radius=12)
        self.screen.blit(self.fonts["small_b"].render(self._t("actions_title", ap=g.ap, max_ap=g.max_ap), True, TEXT_MAIN), (rx + 12, 408))

        ico_smart = self.assets.svg("icon_smart", (26, 26))
        ico_dike = self.assets.svg("dike", (26, 26))
        ico_drain = self.assets.svg("drain_clear", (26, 26))
        ico_boat = self.assets.svg("boat", (26, 26))

        bw2 = (rw - 30) // 2
        bh2 = 72
        tool_grid = [
            ("smart", self._t("act_smart"), self._t("act_smart_sub"), ico_smart, 0, 0),
            ("dike", self._t("act_dike"), self._t("act_dike_sub"), ico_dike, 1, 0),
            ("drain", self._t("act_drain"), self._t("act_drain_sub"), ico_drain, 0, 1),
            ("override", self._t("act_override"), self._t("act_override_sub"), ico_boat, 1, 1),
        ]
        for tkey, ttitle, tsub, tico, col_i, row_i in tool_grid:
            active = self.active_tool == tkey
            tx = rx + 10 + col_i * (bw2 + 10)
            ty = 434 + row_i * (bh2 + 10)

            def _pick(k=tkey):
                self.active_tool = k
                self.selected_boat_id = None
                self.audio.play_sfx("select")

            self._register_btn(
                (tx, ty, bw2, bh2),
                ttitle,
                _pick,
                bg=(16, 62, 78) if active else PANEL_ALT,
                border=ACCENT_CYAN if active else PANEL_BORDER,
                text_col=(224, 242, 254) if active else TEXT_MAIN,
                subtext=self._t("act_active") if active else tsub,
                icon=tico,
                font_key="small_b",
            )

        # 4. Execute Surge CTA + Embedded Auto-Flood Countdown Bar + Bottom Quick Bar
        exec_r = pygame.Rect(rx, 606, rw, 54)
        auto_running = self.auto_flood_enabled and not self.auto_paused
        exec_label = self._t("btn_execute_auto", sec=max(0.0, self.turn_timer)) if auto_running else self._t("btn_execute")
        urgent = auto_running and self.turn_timer <= 1.8
        self._register_btn(
            exec_r,
            exec_label,
            self._execute_turn,
            bg=(210, 48, 36) if urgent else ACCENT_ORANGE,
            border=(252, 165, 165) if urgent else (253, 186, 116),
            text_col=(255, 255, 255),
            font_key="h3",
        )
        if self.auto_flood_enabled:
            frac = max(0.0, min(1.0, self.turn_timer / max(0.1, self.auto_flood_interval)))
            bar_bg = pygame.Rect(exec_r.x + 10, exec_r.bottom - 9, exec_r.w - 20, 4)
            pygame.draw.rect(self.screen, (60, 22, 10), bar_bg, border_radius=2)
            pygame.draw.rect(self.screen, (254, 240, 138) if auto_running else ACCENT_CYAN, (bar_bg.x, bar_bg.y, int(bar_bg.w * frac), bar_bg.h), border_radius=2)

        # Bottom quick controls: Pause [P] | Retry [R] | Menu
        def _toggle_pause():
            self.auto_paused = not self.auto_paused
            self.audio.play_sfx("select")
            self._toast(self._t("paused_sub") if self.auto_paused else self._t("auto_sub"), ACCENT_CYAN if self.auto_paused else ACCENT_AMBER, 1.6)

        self._register_btn(
            (rx, 668, 174, 40),
            self._t("btn_resume") if self.auto_paused else self._t("btn_pause"),
            _toggle_pause,
            bg=(16, 56, 74) if self.auto_paused else PANEL_ALT,
            border=ACCENT_CYAN if self.auto_paused else ACCENT_AMBER,
            text_col=ACCENT_CYAN if self.auto_paused else TEXT_MAIN,
            font_key="small_b",
        )
        self._register_btn((rx + 182, 668, 88, 40), self._t("btn_restart_short"), lambda: self.start_level(self.selected_level), bg=PANEL_ALT, border=PANEL_BORDER, font_key="small_b")
        self._register_btn((rx + 278, 668, rw - 278, 40), self._t("btn_menu_short"), self.go_menu, bg=PANEL_ALT, border=PANEL_BORDER, font_key="small_b")

    # ------------------------------------------------------------------
    # 4. AI LAB & UPGRADE SHOP
    # ------------------------------------------------------------------
    def _render_shop(self) -> None:
        self.screen.blit(self._submenu_bg, (0, 0))
        _draw_panel(self.screen, (0, 0, W, 58), bg=(12, 22, 38), border=PANEL_BORDER, radius=0, border_w=1, alpha=240)
        self._register_btn((18, 13, 118, 32), self._t("btn_back_menu"), self.go_menu, bg=PANEL_ALT, border=PANEL_BORDER, radius=8, font_key="tiny")
        self.screen.blit(self.fonts["h2"].render(self._t("lab_header"), True, TEXT_MAIN), (150, 17))
        _draw_pill(self.screen, self.fonts, 755, 16, self._t("budget_pill", cr=self.campaign.credits), (58, 40, 14), ACCENT_AMBER, ACCENT_AMBER)
        self._draw_top_utilities()

        lx, ly, lw = 26, 78, 746
        self.screen.blit(self.fonts["h2"].render(self._t("ai_track_hdr"), True, ACCENT_CYAN), (lx, ly))

        b_map = {m["tier"]: m["avg_survival_pct"] for m in self.benchmark_data.get("models", [])}
        t0_s, t1_s, t2_s = b_map.get(0, 51.8), b_map.get(1, 60.9), b_map.get(2, 68.3)

        upgs = self.settings["upgrades"]
        models_ui = [
            (0, 0, self._t("tier0_badge"), self._t("tier0_name"), self._t("tier0_desc"), f"Autonomous Benchmark Avg: {t0_s:.1f}%", TEXT_MUTED),
            (1, int(upgs["ai_tier_1"]["cost"]), self._t("tier1_badge"), self._t("tier1_name"), self._t("tier1_desc"), f"Autonomous Benchmark Avg: {t1_s:.1f}% (+{t1_s - t0_s:.1f} pts vs T0)", ACCENT_CYAN),
            (2, int(upgs["ai_tier_2"]["cost"]), self._t("tier2_badge"), self._t("tier2_name"), self._t("tier2_desc"), f"Autonomous Benchmark Avg: {t2_s:.1f}% (+{t2_s - t0_s:.1f} pts vs T0)", ACCENT_PURPLE),
        ]

        my = ly + 34
        for tier, cost, badge, name, desc, stats, col in models_ui:
            mh = 154
            unlocked = tier in self.campaign.unlocked_ai_tiers
            equipped = self.campaign.equipped_ai_tier == tier
            can_buy = (not unlocked) and (self.campaign.credits >= cost)

            border = ACCENT_CYAN if equipped else (ACCENT_AMBER if can_buy else PANEL_BORDER)
            _draw_panel(self.screen, (lx, my, lw, mh), bg=PANEL_BG, border=border, radius=12)
            _draw_pill(self.screen, self.fonts, lx + 16, my + 12, badge, (20, 32, 54), col, col)

            st_lbl = self._t("status_equipped") if equipped else (self._t("status_owned") if unlocked else self._t("status_avail", cost=cost))
            _draw_pill(self.screen, self.fonts, lx + lw - 210, my + 12, st_lbl, (20, 32, 54), ACCENT_GREEN if equipped else col)

            self.screen.blit(self.fonts["h3"].render(name, True, TEXT_MAIN), (lx + 16, my + 48))
            _draw_wrapped(self.screen, self.fonts["small"], desc, TEXT_MUTED, lx + 16, my + 74, lw - 255, 17)
            self.screen.blit(self.fonts["tiny"].render(stats, True, ACCENT_GREEN if tier == 2 else TEXT_DIM), (lx + 16, my + 130))

            btn_r = (lx + lw - 230, my + 74, 212, 48)
            if equipped:
                self._register_btn(btn_r, self._t("btn_equipped"), lambda: None, bg=(14, 52, 70), border=ACCENT_CYAN, text_col=ACCENT_CYAN, font_key="small_b", enabled=False)
            elif unlocked:
                def _eq(t_val=tier):
                    self.campaign.equipped_ai_tier = t_val
                    self.audio.play_sfx("select")
                    self._toast(f"Equipped Tier {t_val} AI!", ACCENT_CYAN, 2.0)

                self._register_btn(btn_r, self._t("btn_equip"), _eq, bg=(22, 48, 72), border=ACCENT_CYAN, font_key="small_b")
            elif can_buy:
                def _buy_ai(t_val=tier, c_val=cost):
                    self.campaign.credits -= c_val
                    self.campaign.unlocked_ai_tiers.append(t_val)
                    self.campaign.equipped_ai_tier = t_val
                    self.audio.play_sfx("upgrade")
                    self._toast(f"Unlocked & Equipped Tier {t_val} AI!", ACCENT_GREEN, 2.5)

                self._register_btn(btn_r, self._t("btn_unlock", cost=cost), _buy_ai, bg=ACCENT_ORANGE, border=(253, 186, 116), text_col=(255, 255, 255), font_key="small_b")
            else:
                self._register_btn(btn_r, self._t("btn_need_cr", cost=cost), lambda: None, bg=(22, 28, 40), border=PANEL_BORDER, text_col=TEXT_DIM, font_key="small_b", enabled=False)

            my += mh + 14

        # Right Column: Fleet & Field Ops Upgrades
        rx, rw = 796, W - 796 - 26
        self.screen.blit(self.fonts["h2"].render(self._t("fleet_hdr"), True, ACCENT_AMBER), (rx, ly))

        boat_ico = self.assets.svg("boat", (44, 44))
        cap_ico = self.assets.svg("icon_capacity", (44, 44))
        dike_ico = self.assets.svg("dike", (44, 44))

        base_boats = int(self.settings["game"]["base_boat_count"])
        base_cap = int(self.settings["game"]["base_boat_capacity"])
        base_ap = int(self.settings["game"]["base_action_points"])

        fleet_items = [
            ("extra_boat", self._t("upg_boat_title"), self._t("upg_boat_prog", cur=base_boats + self.campaign.extra_boats, nxt=base_boats + self.campaign.extra_boats + 1), self._t("upg_boat_desc"), int(upgs["extra_boat"]["cost"]), self.campaign.extra_boats, int(upgs["extra_boat"]["max_level"]), boat_ico),
            ("boat_capacity", self._t("upg_cap_title"), self._t("upg_cap_prog", cur=base_cap + self.campaign.capacity_upgrades * 2, nxt=base_cap + (self.campaign.capacity_upgrades + 1) * 2), self._t("upg_cap_desc"), int(upgs["boat_capacity"]["cost"]), self.campaign.capacity_upgrades, int(upgs["boat_capacity"]["max_level"]), cap_ico),
            ("extra_ap", self._t("upg_ap_title"), self._t("upg_ap_prog", cur=base_ap + self.campaign.ap_upgrades, nxt=base_ap + self.campaign.ap_upgrades + 1), self._t("upg_ap_desc"), int(upgs["extra_ap"]["cost"]), self.campaign.ap_upgrades, int(upgs["extra_ap"]["max_level"]), dike_ico),
        ]

        uy = ly + 34
        for key, title, prog, desc, cost, cur_lvl, max_lvl, ico in fleet_items:
            not_maxed = cur_lvl < max_lvl
            uh = 154
            _draw_panel(self.screen, (rx, uy, rw, uh), bg=(15, 26, 44), border=PANEL_BORDER, radius=12, alpha=238)
            self.screen.blit(ico, (rx + 16, uy + 16))
            self.screen.blit(self.fonts["h3"].render(title, True, TEXT_MAIN), (rx + 70, uy + 14))
            self.screen.blit(self.fonts["small_b"].render(prog if not_maxed else self._t("btn_maxed"), True, ACCENT_TEAL), (rx + 70, uy + 40))
            # Upgrade tier progress dots on top-right of each card
            for d_i in range(max_lvl):
                filled = d_i < cur_lvl
                pygame.draw.circle(self.screen, ACCENT_GREEN if filled else (46, 62, 86), (rx + rw - 24 - (max_lvl - 1 - d_i) * 16, uy + 24), 5)
            _draw_wrapped(self.screen, self.fonts["small"], desc, TEXT_MUTED, rx + 16, uy + 68, rw - 32, 17)

            can_buy = not_maxed and self.campaign.credits >= cost
            if not not_maxed:
                self._register_btn((rx + 16, uy + 110, rw - 32, 34), self._t("btn_maxed"), lambda: None, bg=(20, 38, 36), border=ACCENT_TEAL, text_col=ACCENT_TEAL, font_key="small_b", enabled=False)
            elif can_buy:
                def _buy_upg(k=key, c_val=cost):
                    self.campaign.credits -= c_val
                    if k == "extra_boat":
                        self.campaign.extra_boats += 1
                    elif k == "boat_capacity":
                        self.campaign.capacity_upgrades += 1
                    elif k == "extra_ap":
                        self.campaign.ap_upgrades += 1
                    self.audio.play_sfx("upgrade")
                    self._toast("Upgrade purchased!", ACCENT_GREEN, 2.0)

                self._register_btn((rx + 16, uy + 110, rw - 32, 34), self._t("btn_purchase", cost=cost), _buy_upg, bg=(24, 52, 74), border=ACCENT_CYAN, font_key="small_b")
            else:
                self._register_btn((rx + 16, uy + 110, rw - 32, 34), self._t("btn_need_cr", cost=cost), lambda: None, bg=(22, 28, 40), border=PANEL_BORDER, text_col=TEXT_DIM, font_key="small_b", enabled=False)
            uy += uh + 14

        _draw_panel(self.screen, (26, H - 70, W - 52, 54), bg=(14, 24, 40), border=PANEL_BORDER, radius=12)
        self._register_btn((40, H - 62, 188, 38), self._t("btn_back_districts"), self.go_districts, bg=PANEL_ALT, border=PANEL_BORDER, font_key="small_b")

        next_lvl = min(3, max(self.campaign.completed_levels.keys(), default=0) + 1)
        nxt_cfg = self.levels[next_lvl - 1]
        self.screen.blit(
            self.fonts["body"].render(
                self._t("next_mission_lbl", n=next_lvl, name=nxt_cfg[f"name_{self.lang}"], threat=nxt_cfg[f"threat_{self.lang}"]),
                True,
                TEXT_MAIN,
            ),
            (248, H - 51),
        )
        self._register_btn(
            (W - 278, H - 62, 236, 38),
            self._t("btn_deploy", n=next_lvl),
            lambda: self.start_level(next_lvl),
            bg=ACCENT_GREEN,
            border=(134, 239, 172),
            text_col=BG_DARK,
            font_key="body_b",
        )

    # ------------------------------------------------------------------
    # 5. MISSION DEBRIEF & AI EVALUATION BENCHMARK
    # ------------------------------------------------------------------
    def _render_results(self) -> None:
        self.screen.blit(self._submenu_bg, (0, 0))
        s = self.last_summary

        if s is not None:
            b_bg = (14, 44, 38) if s.won else (52, 20, 26)
            b_bd = ACCENT_GREEN if s.won else ACCENT_RED
            _draw_panel(self.screen, (0, 0, W, 86), bg=b_bg, border=b_bd, radius=0, border_w=2)
            badge = self._t("res_won_badge") if s.won else self._t("res_lost_badge")
            _draw_pill(self.screen, self.fonts, 26, 12, badge, (20, 83, 45) if s.won else (90, 22, 30), (187, 247, 208) if s.won else (254, 202, 202), b_bd)
            title = self._t("res_won_title" if s.won else "res_lost_title", name=s.district_name.upper(), pct=s.survival_pct)
            self.screen.blit(self.fonts["h1"].render(title, True, TEXT_MAIN), (26, 44))
        else:
            _draw_panel(self.screen, (0, 0, W, 86), bg=(22, 24, 48), border=ACCENT_PURPLE, radius=0, border_w=2)
            _draw_pill(self.screen, self.fonts, 26, 12, "AI EVALUATION LAB", (59, 28, 92), (233, 213, 255), ACCENT_PURPLE)
            self.screen.blit(self.fonts["h1"].render(self._t("bench_hdr"), True, TEXT_MAIN), (26, 44))
        self._draw_top_utilities()

        lx, ly, lw, lh = 26, 106, 470, 514
        _draw_panel(self.screen, (lx, ly, lw, lh), bg=PANEL_BG, border=PANEL_BORDER, radius=14)

        if s is not None:
            self.screen.blit(self.fonts["h2"].render(self._t("debrief_hdr"), True, ACCENT_AMBER), (lx + 22, ly + 18))
            rows = [
                (self._t("row_rescued"), f"{s.rescued} / {s.total_residents} ({s.survival_pct:.1f}%)", ACCENT_GREEN if s.won else ACCENT_RED),
                (self._t("row_target"), f">= {s.target_survival_pct:.0f}%  ({self._t('passed' if s.won else 'failed')})", ACCENT_TEAL if s.won else ACCENT_RED),
                (self._t("row_std", n=s.standard_rescued), f"+{s.credits_from_standard:,} CR", TEXT_MAIN),
                (self._t("row_cli", n=s.clinic_rescued), f"+{s.credits_from_clinic:,} CR", ACCENT_AMBER),
                (self._t("row_bonus"), f"+{s.completion_bonus:,} CR", ACCENT_CYAN),
                (self._t("row_drains"), f"{s.drains_cleared}", TEXT_MUTED),
                (self._t("row_dikes"), f"{s.dikes_placed}", TEXT_MUTED),
                (self._t("row_overrides"), f"{s.overrides_used}", TEXT_MUTED),
            ]
            ry = ly + 62
            for label, val, col in rows:
                pygame.draw.line(self.screen, (30, 48, 72), (lx + 22, ry + 34), (lx + lw - 22, ry + 34))
                self.screen.blit(self.fonts["body"].render(label, True, TEXT_MUTED), (lx + 22, ry + 6))
                tv = self.fonts["body_b"].render(val, True, col)
                self.screen.blit(tv, (lx + lw - 22 - tv.get_width(), ry + 6))
                ry += 44

            _draw_panel(self.screen, (lx + 22, ly + lh - 74, lw - 44, 56), bg=(46, 32, 12), border=ACCENT_AMBER, radius=10)
            self.screen.blit(self.fonts["h3"].render(self._t("total_earned"), True, ACCENT_AMBER), (lx + 36, ly + lh - 56))
            tc = self.fonts["h2"].render(f"+{s.total_credits_earned:,} CR", True, (254, 240, 138))
            self.screen.blit(tc, (lx + lw - 36 - tc.get_width(), ly + lh - 59))
        else:
            self.screen.blit(self.fonts["h2"].render("PER-DISTRICT SURVIVAL (%)", True, ACCENT_AMBER), (lx + 22, ly + 18))
            self.screen.blit(self.fonts["small_b"].render("Model                        Lvl1   Lvl2   Lvl3   Win%", True, TEXT_MUTED), (lx + 22, ly + 64))
            ry = ly + 96
            for m in self.benchmark_data.get("models", []):
                pl = m.get("per_level", {})
                short = m["name_en"].split(":")[0][:18]
                col = ACCENT_GREEN if m["tier"] == 2 else (ACCENT_CYAN if m["tier"] == 1 else (ACCENT_AMBER if m["tier"] == 0 else TEXT_MUTED))
                self.screen.blit(self.fonts["body_b"].render(short, True, col), (lx + 22, ry))
                vals = f"{pl.get('level1_makepe', 0):5.1f}  {pl.get('level2_ndogpassi', 0):5.1f}  {pl.get('level3_bonaberi', 0):5.1f}  {m['win_rate_pct']:4.0f}%"
                self.screen.blit(self.fonts["body"].render(vals, True, TEXT_MAIN), (lx + 210, ry))
                pygame.draw.line(self.screen, (30, 48, 72), (lx + 22, ry + 32), (lx + lw - 22, ry + 32))
                ry += 48

            _draw_wrapped(
                self.screen,
                self.fonts["small"],
                f"ML Flood Predictor: scikit-learn RandomForestRegressor (28 trees, 13 hydrological features) trained on Douala 16x11 flood trajectories. Out-of-sample R² = {self.benchmark_data.get('ml_predictor_r2', 0.99):.4f}.",
                TEXT_MUTED,
                lx + 22,
                ly + 312,
                lw - 44,
                19,
            )

            def _rerun():
                self.audio.play_sfx("select")
                self.benchmark_data = run_benchmark(num_seeds=8, boats=2, save=True)
                self.audio.play_sfx("confirm")
                self._toast("Live AI benchmark updated!", ACCENT_GREEN, 2.5)

            self._register_btn((lx + 22, ly + lh - 72, lw - 44, 50), self._t("btn_run_bench"), _rerun, bg=(46, 26, 78), border=ACCENT_PURPLE, text_col=(233, 213, 255), font_key="body_b")

        rx, rw = 520, W - 520 - 26
        _draw_panel(self.screen, (rx, ly, rw, lh), bg=PANEL_BG, border=ACCENT_PURPLE, radius=14)
        _draw_pill(
            self.screen,
            self.fonts,
            rx + 22,
            ly + 16,
            self._t("bench_badge", seeds=self.benchmark_data.get("num_seeds", 10), r2=self.benchmark_data.get("ml_predictor_r2", 0.99)),
            (46, 22, 74),
            (233, 213, 255),
            ACCENT_PURPLE,
        )
        self.screen.blit(self.fonts["h2"].render(self._t("bench_hdr"), True, TEXT_MAIN), (rx + 22, ly + 52))
        self.screen.blit(self.fonts["small"].render(self._t("bench_sub"), True, TEXT_MUTED), (rx + 22, ly + 82))

        bar_colors = {-1: (148, 163, 184), 0: ACCENT_AMBER, 1: ACCENT_CYAN, 2: ACCENT_GREEN}
        notes = {
            -1: "Random target selection / wandering baseline",
            0: "Nearest group only; ignores rising water & deep currents",
            1: "Risk-weighted A* + analytical submersion urgency",
            2: "scikit-learn T+3 flood forecast + Hungarian multi-boat coordination",
        }
        by = ly + 118
        track_w = rw - 48
        t0_val, t2_val = 50.0, 70.0
        for m in self.benchmark_data.get("models", []):
            tier = m["tier"]
            pct = float(m["avg_survival_pct"])
            if tier == 0:
                t0_val = pct
            elif tier == 2:
                t2_val = pct
            col = bar_colors.get(tier, TEXT_MAIN)
            self.screen.blit(self.fonts["body_b"].render(m[f"name_{self.lang}"], True, TEXT_MAIN), (rx + 24, by))
            ptxt = self.fonts["body_b"].render(f"{pct:.1f}%", True, col)
            self.screen.blit(ptxt, (rx + rw - 24 - ptxt.get_width(), by))

            track = pygame.Rect(rx + 24, by + 24, track_w, 20)
            pygame.draw.rect(self.screen, (22, 34, 54), track, border_radius=6)
            pygame.draw.rect(self.screen, col, (track.x, track.y, max(6, int(track_w * pct / 100.0)), track.h), border_radius=6)
            self.screen.blit(self.fonts["small"].render(notes.get(tier, ""), True, TEXT_MUTED), (rx + 24, by + 48))
            by += 76

        _draw_panel(self.screen, (rx + 22, ly + lh - 64, rw - 44, 46), bg=(16, 44, 42), border=ACCENT_TEAL, radius=8)
        self.screen.blit(
            self.fonts["small_b"].render(self._t("bench_finding", gain=max(0.0, t2_val - t0_val)), True, (153, 246, 228)),
            (rx + 34, ly + lh - 49),
        )

        if s is not None:
            self._register_btn((26, H - 68, 210, 48), self._t("btn_retry"), lambda: self.start_level(s.level_number), bg=PANEL_ALT, border=PANEL_BORDER, font_key="body_b")
            self._register_btn((254, H - 68, 300, 48), self._t("btn_open_lab_spend"), self.go_shop, bg=(46, 26, 78), border=ACCENT_PURPLE, text_col=(233, 213, 255), font_key="body_b")
            nxt = min(3, s.level_number + 1)
            nxt_name = self.levels[nxt - 1][f"name_{self.lang}"].split("/")[0].strip().upper()
            self._register_btn((W - 338, H - 68, 312, 48), self._t("btn_next_dist", name=nxt_name), lambda: self.start_level(nxt), bg=ACCENT_ORANGE, border=(253, 186, 116), text_col=(255, 255, 255), font_key="h3")
        else:
            self._register_btn((26, H - 68, 210, 48), self._t("btn_main_menu"), self.go_menu, bg=PANEL_ALT, border=PANEL_BORDER, font_key="body_b")
            self._register_btn((W - 278, H - 68, 252, 48), self._t("btn_districts"), self.go_districts, bg=ACCENT_ORANGE, border=(253, 186, 116), text_col=(255, 255, 255), font_key="h3")

    def _render_toast(self) -> None:
        if time.time() < self.toast_until and self.toast_text:
            t = self.fonts["body_b"].render(self.toast_text, True, TEXT_MAIN)
            cx = (self.GRID_X0 + (16 * self.TILE_SIZE) // 2) if self.mode == "play" else (W // 2)
            ty = (self.GRID_Y0 + 12) if self.mode == "play" else 70
            r = pygame.Rect(cx - (t.get_width() + 34) // 2, ty, t.get_width() + 34, 34)
            _draw_panel(self.screen, r, bg=(12, 22, 38), border=self.toast_color, radius=17, alpha=238)
            self.screen.blit(t, (r.x + 17, r.y + 7))

    def update_realtime(self, dt: float) -> None:
        """Advance continuous water animations, menu ambient rain, and auto-flood countdown."""
        self._menu_time += dt
        if self.mode == "menu":
            for drop in self._menu_rain:
                drop[0] -= 0.25 * drop[3] * dt
                drop[1] += drop[3] * dt
                if drop[1] > H or drop[0] < -20:
                    drop[0] = (drop[0] + W + 160) % (W + 120)
                    drop[1] = -18
        if self.mode == "play" and self.game is not None and not self.game.finished:
            self.water_fx.update(dt, self.game.grid, self.game.boats)
            if self.auto_flood_enabled and not self.auto_paused:
                self.turn_timer -= dt
                if self.turn_timer <= 0.0:
                    self._execute_turn()

    def render_frame(self) -> None:
        now = time.perf_counter()
        dt = max(0.001, min(0.05, now - self._last_frame_ts))
        self._last_frame_ts = now
        self.update_realtime(dt)

        self._clickables.clear()
        if self.mode == "menu":
            self._render_menu()
        elif self.mode == "districts":
            self._render_districts()
        elif self.mode == "play":
            self._render_play()
        elif self.mode == "shop":
            self._render_shop()
        elif self.mode == "results":
            self._render_results()
        self._render_toast()

        # Present virtual 1280x720 canvas cleanly onto actual (resizable/fullscreen) display
        self._update_viewport()
        if self._view_rect.size == (W, H) and self._view_rect.topleft == (0, 0):
            self.window.blit(self.screen, (0, 0))
        else:
            self.window.fill((6, 10, 18))
            scaled = pygame.transform.smoothscale(self.screen, self._view_rect.size)
            self.window.blit(scaled, self._view_rect.topleft)
        pygame.display.flip()

    def handle_event(self, event: pygame.event.Event) -> None:
        if event.type == pygame.QUIT:
            self.running = False
            return
        if event.type == pygame.VIDEORESIZE and not self.is_fullscreen and not self.headless:
            self.window = pygame.display.set_mode((max(960, event.w), max(540, event.h)), pygame.RESIZABLE)
            self._update_viewport()
            return
        if event.type == pygame.KEYDOWN:
            if event.key == pygame.K_F11:
                self.toggle_fullscreen()
                return
            if event.key == pygame.K_ESCAPE:
                if self.show_howto:
                    self.show_howto = False
                elif self.selected_boat_id is not None:
                    self.selected_boat_id = None
                elif self.mode != "menu":
                    self.go_menu()
            elif self.mode == "play" and self.game is not None:
                if event.key == pygame.K_SPACE:
                    self._execute_turn()
                elif event.key == pygame.K_s:
                    self.active_tool = "smart"
                    self.selected_boat_id = None
                    self.audio.play_sfx("select")
                elif event.key == pygame.K_1:
                    self.active_tool = "dike"
                    self.selected_boat_id = None
                    self.audio.play_sfx("select")
                elif event.key == pygame.K_2:
                    self.active_tool = "drain"
                    self.selected_boat_id = None
                    self.audio.play_sfx("select")
                elif event.key == pygame.K_3:
                    self.active_tool = "override"
                    self.selected_boat_id = None
                    self.audio.play_sfx("select")
                elif event.key == pygame.K_m:
                    self.show_ml_heatmap = not self.show_ml_heatmap
                elif event.key == pygame.K_p:
                    self.auto_paused = not self.auto_paused
                    self.audio.play_sfx("select")
                    self._toast(self._t("paused_sub") if self.auto_paused else self._t("auto_sub"), ACCENT_CYAN if self.auto_paused else ACCENT_AMBER, 1.6)
                elif event.key == pygame.K_l:
                    self.show_ai_paths = not self.show_ai_paths
                elif event.key == pygame.K_e:
                    self.show_elevation = not self.show_elevation
                    if self.show_elevation:
                        self.show_water_pct = False
                elif event.key == pygame.K_w:
                    self.show_water_pct = not self.show_water_pct
                    if self.show_water_pct:
                        self.show_elevation = False
                elif event.key == pygame.K_r:
                    self.start_level(self.selected_level)
        elif event.type == pygame.MOUSEBUTTONDOWN:
            if event.button == 3 and self.mode == "play":
                # Right-click cancels boat selection or returns to Smart Click
                if self.selected_boat_id is not None:
                    self.selected_boat_id = None
                    self.audio.play_sfx("click")
                elif self.active_tool != "smart":
                    self.active_tool = "smart"
                    self.audio.play_sfx("select")
                return
            if event.button == 1:
                pos = self._mouse_canvas_pos(event.pos)
                for rect, cb in reversed(self._clickables):
                    if rect.collidepoint(pos):
                        cb()
                        return
                if self.mode == "play" and self.game is not None:
                    gx0, gy0 = self.GRID_X0, self.GRID_Y0
                    gw = self.game.grid.width * self.TILE_SIZE
                    gh = self.game.grid.height * self.TILE_SIZE
                    if gx0 <= pos[0] < gx0 + gw and gy0 <= pos[1] < gy0 + gh:
                        gx = (pos[0] - gx0) // self.TILE_SIZE
                        gy = (pos[1] - gy0) // self.TILE_SIZE
                        self._handle_grid_click(gx, gy)

    def run(self) -> None:
        while self.running:
            for event in pygame.event.get():
                self.handle_event(event)
            self.render_frame()
            self.clock.tick(60)
        pygame.quit()


def run_game(demo_mode: bool = False, start_level: Optional[int] = None) -> None:
    app = WouriShieldApp(headless=False, demo_mode=demo_mode, start_level=start_level)
    app.run()
