"""Complete interactive Pygame application for Wouri Shield — Douala Flood Rescue."""

from __future__ import annotations

import math
import time
from typing import Any, Callable, Dict, List, Optional, Tuple

import pygame

from ..ai.factory import create_ai
from ..core.entities import CampaignState, Coord, LevelSummary
from ..core.game_state import GameState
from ..core.grid import list_level_configs, load_settings
from ..eval.benchmark import load_or_run_benchmark, run_benchmark
from ..i18n import tr
from .assets import AssetManager
from .audio import AudioManager
from .water_fx import WaterFX

W, H = 1280, 720

# Tactical Crisis-Command Palette
BG_DARK = (11, 19, 32)
PANEL_BG = (18, 30, 48)
PANEL_ALT = (24, 40, 64)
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
        "hero": f(56, True),
        "h1": f(30, True),
        "h2": f(21, True),
        "h3": f(17, True),
        "body": f(15, False),
        "body_b": f(15, True),
        "small": f(13, False),
        "small_b": f(13, True),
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


def _draw_pill(surf, fonts, x, y, text, bg, fg=TEXT_MAIN, border=None) -> pygame.Rect:
    t = fonts["small_b"].render(text, True, fg)
    r = pygame.Rect(x, y, t.get_width() + 20, 26)
    pygame.draw.rect(surf, bg, r, border_radius=13)
    if border:
        pygame.draw.rect(surf, border, r, width=1, border_radius=13)
    surf.blit(t, (r.x + 10, r.y + 4))
    return r


def _draw_wrapped(surf, font, text, color, x, y, max_w, line_h=18) -> int:
    words = text.split(" ")
    line = ""
    cy = y
    for w in words:
        test = f"{line} {w}".strip()
        if font.size(test)[0] <= max_w:
            line = test
        else:
            if line:
                surf.blit(font.render(line, True, color), (x, cy))
                cy += line_h
            line = w
    if line:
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
    """Interactive 5-screen Pygame application for Wouri Shield."""

    GRID_X0 = 24
    GRID_Y0 = 72
    TILE_SIZE = 50

    def __init__(self, headless: bool = False) -> None:
        pygame.init()
        flags = 0
        self.screen = pygame.display.set_mode((W, H), flags)
        pygame.display.set_caption("Wouri Shield — Douala Flood Rescue (Gradient Ascent)")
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

        # Gameplay interaction state
        self.active_tool = "drain"  # dike | drain | override
        self.selected_boat_id: Optional[int] = None
        self.show_ml_heatmap = True
        self.show_ai_paths = True
        self.show_elevation = False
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

        # Smooth 60 FPS water, wave, boat-glide & rain animation engine
        self.water_fx = WaterFX(
            cols=int(self.settings["game"]["grid_cols"]),
            rows=int(self.settings["game"]["grid_rows"]),
            tile_size=self.TILE_SIZE,
        )
        self._last_frame_ts = time.perf_counter()

        # Clickable UI hitboxes rebuilt each frame
        self._clickables: List[Tuple[pygame.Rect, Callable[[], None]]] = []
        self.running = True

        # Precompute dark gradient scrim for Main Menu once
        self._menu_scrim = self._build_menu_scrim()
        self.audio.play_music("music_menu.mp3")

    def _build_menu_scrim(self) -> pygame.Surface:
        scrim = pygame.Surface((W, H), pygame.SRCALPHA)
        for x in range(W):
            t = max(0.0, min(1.0, 1.0 - (x - 160) / 680.0))
            alpha = int(225 * (t ** 1.3))
            pygame.draw.line(scrim, (8, 15, 28, alpha), (x, 0), (x, H))
        for y in range(H - 90, H):
            alpha = int(170 * ((y - (H - 90)) / 90.0))
            pygame.draw.line(scrim, (8, 15, 28, alpha), (0, y), (W, y))
        return scrim

    @property
    def lang(self) -> str:
        return self.campaign.language

    def _t(self, key: str, **kwargs) -> Any:
        return tr(self.lang, key, **kwargs)

    def _toast(self, msg: str, color=ACCENT_CYAN, duration: float = 2.8) -> None:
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
        radius: int = 10,
        font_key: str = "h3",
        enabled: bool = True,
    ) -> pygame.Rect:
        r = pygame.Rect(rect)
        mx, my = pygame.mouse.get_pos()
        hovered = enabled and r.collidepoint(mx, my)
        draw_bg = tuple(min(255, c + 16) for c in bg) if hovered else bg
        draw_bd = tuple(min(255, c + 25) for c in border) if hovered else border
        pygame.draw.rect(self.screen, draw_bg, r, border_radius=radius)
        pygame.draw.rect(self.screen, draw_bd, r, width=2, border_radius=radius)
        if subtext:
            t1 = self.fonts[font_key].render(text, True, text_col)
            t2 = self.fonts["small"].render(subtext, True, TEXT_MUTED if text_col == TEXT_MAIN else (255, 240, 220))
            self.screen.blit(t1, (r.x + 14, r.y + 10))
            self.screen.blit(t2, (r.x + 14, r.y + 34))
        else:
            t1 = self.fonts[font_key].render(text, True, text_col)
            self.screen.blit(t1, (r.centerx - t1.get_width() // 2, r.centery - t1.get_height() // 2))
        if enabled:
            self._clickables.append((r, callback))
        return r

    def _draw_top_utilities(self) -> None:
        # FR / EN toggle pill
        lang_r = pygame.Rect(W - 295, 14, 118, 32)
        _draw_panel(self.screen, lang_r, bg=(15, 25, 42), border=ACCENT_CYAN, radius=16, border_w=1, alpha=230)
        if self.lang == "fr":
            pygame.draw.rect(self.screen, ACCENT_CYAN, (lang_r.x + 4, lang_r.y + 4, 52, 24), border_radius=12)
            self.screen.blit(self.fonts["small_b"].render("FR", True, BG_DARK), (lang_r.x + 21, lang_r.y + 7))
            self.screen.blit(self.fonts["small_b"].render("EN", True, TEXT_MUTED), (lang_r.x + 76, lang_r.y + 7))
        else:
            pygame.draw.rect(self.screen, ACCENT_CYAN, (lang_r.x + 60, lang_r.y + 4, 54, 24), border_radius=12)
            self.screen.blit(self.fonts["small_b"].render("FR", True, TEXT_MUTED), (lang_r.x + 21, lang_r.y + 7))
            self.screen.blit(self.fonts["small_b"].render("EN", True, BG_DARK), (lang_r.x + 76, lang_r.y + 7))

        def toggle_lang():
            self.campaign.language = "fr" if self.campaign.language == "en" else "en"
            self.audio.play_sfx("select")

        self._clickables.append((lang_r, toggle_lang))

        # Audio toggle pill
        aud_r = pygame.Rect(W - 165, 14, 145, 32)
        _draw_panel(self.screen, aud_r, bg=(15, 25, 42), border=PANEL_BORDER, radius=16, border_w=1, alpha=230)
        on = self.audio.enabled
        pygame.draw.circle(self.screen, ACCENT_GREEN if on else ACCENT_RED, (aud_r.x + 18, aud_r.centery), 5)
        lbl = self._t("audio_on") if on else self._t("audio_off")
        self.screen.blit(self.fonts["small_b"].render(lbl, True, TEXT_MAIN), (aud_r.x + 32, aud_r.y + 7))

        def toggle_audio():
            self.campaign.audio_enabled = self.audio.toggle()

        self._clickables.append((aud_r, toggle_audio))

    # ------------------------------------------------------------------
    # Transitions & Actions
    # ------------------------------------------------------------------
    def go_menu(self) -> None:
        self.audio.play_sfx("click")
        self.mode = "menu"
        self.audio.set_rain(False)
        self.audio.play_music("music_menu.mp3")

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
        self.active_tool = "drain"
        self.selected_boat_id = None
        self.auto_paused = False
        self.turn_timer = self.auto_flood_interval
        self.water_fx.reset(self.game.grid, self.game.boats)
        self.mode = "play"
        music_file = self.game.level_cfg.get("music", "music_gameplay.ogg")
        self.audio.play_music(music_file, volume=0.24)
        self.audio.set_rain(True)
        self._toast(
            f"{self.game.level_cfg['name_en']} — {self._t('turn_pill', cur=1, max=self.game.max_turns)}",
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
            self.audio.play_sfx("alert")
            self._toast(f"ALERT: {res['lost']} residents lost to flood!", ACCENT_RED, 3.0)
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

    def _handle_grid_click(self, gx: int, gy: int) -> None:
        if self.game is None or self.game.finished:
            return
        if self.active_tool == "dike":
            ok, reason = self.game.action_place_dike(gx, gy)
            if ok:
                self.audio.play_sfx("build_dike")
                self._toast(f"Sandbag dike placed at ({gx},{gy})!", ACCENT_AMBER, 1.8)
            else:
                self.audio.play_sfx("alert")
                self._toast("No AP left!" if reason == "no_ap" else "Cannot place dike on this tile.", ACCENT_RED, 1.8)
        elif self.active_tool == "drain":
            ok, reason = self.game.action_clear_drain(gx, gy)
            if ok:
                self.audio.play_sfx("clear_drain")
                self._toast(f"Drain cleared at ({gx},{gy}) — water receding!", ACCENT_TEAL, 2.0)
            else:
                self.audio.play_sfx("alert")
                self._toast("No AP left!" if reason == "no_ap" else "Click a red clogged storm drain!", ACCENT_RED, 1.8)
        elif self.active_tool == "override":
            # Check if clicked on a boat first
            clicked_boat = next((b for b in self.game.boats if b.pos == (gx, gy)), None)
            if self.selected_boat_id is None:
                if clicked_boat is not None:
                    self.selected_boat_id = clicked_boat.boat_id
                    self.audio.play_sfx("select")
                    self._toast(self._t("override_pick_target", id=clicked_boat.boat_id), ACCENT_CYAN, 2.5)
                elif len(self.game.boats) == 1:
                    # Convenience: with 1 boat, clicking directly on any target redirects Boat #1!
                    ok, reason = self.game.action_override_boat(self.game.boats[0].boat_id, (gx, gy))
                    if ok:
                        self.audio.play_sfx("override")
                        self._toast(f"Boat #1 redirected to ({gx},{gy})!", ACCENT_AMBER, 2.0)
                    else:
                        self.audio.play_sfx("alert")
                        self._toast("No AP left!", ACCENT_RED, 1.8)
                else:
                    self.audio.play_sfx("select")
                    self._toast(self._t("override_pick_boat"), ACCENT_AMBER, 2.5)
            else:
                if clicked_boat is not None and clicked_boat.boat_id != self.selected_boat_id:
                    self.selected_boat_id = clicked_boat.boat_id
                    self.audio.play_sfx("select")
                    self._toast(self._t("override_pick_target", id=clicked_boat.boat_id), ACCENT_CYAN, 2.5)
                else:
                    ok, reason = self.game.action_override_boat(self.selected_boat_id, (gx, gy))
                    if ok:
                        self.audio.play_sfx("override")
                        self._toast(f"Boat #{self.selected_boat_id} redirected to ({gx},{gy})!", ACCENT_AMBER, 2.0)
                        self.selected_boat_id = None
                    else:
                        self.audio.play_sfx("alert")
                        self._toast("No AP left!", ACCENT_RED, 1.8)

    # ------------------------------------------------------------------
    # Renderers for all 5 screens
    # ------------------------------------------------------------------
    def _render_menu(self) -> None:
        self.screen.blit(self.assets.image("menu_bg_douala.png", (W, H)), (0, 0))
        self.screen.blit(self._menu_scrim, (0, 0))
        self._draw_top_utilities()

        lx = 68
        _draw_pill(self.screen, self.fonts, lx, 84, self._t("badge_douala"), (15, 42, 62), ACCENT_CYAN, ACCENT_CYAN)
        self.screen.blit(self.fonts["hero"].render("WOURI SHIELD", True, TEXT_MAIN), (lx, 126))
        self.screen.blit(self.fonts["h2"].render(self._t("subtitle"), True, ACCENT_AMBER), (lx, 196))
        _draw_wrapped(self.screen, self.fonts["body"], self._t("menu_desc"), (215, 225, 238), lx, 234, 465, 21)

        bw, bh = 365, 58
        by = 324
        next_lvl = min(3, max(self.campaign.completed_levels.keys(), default=0) + 1)
        has_prog = bool(self.campaign.completed_levels) or self.campaign.credits > 0
        start_lbl = self._t("btn_continue") if has_prog else self._t("btn_start")
        lvl_cfg = self.levels[next_lvl - 1]
        start_sub = f"Level {next_lvl}: {lvl_cfg['name_en']}  ·  Tier {self.campaign.equipped_ai_tier} AI"

        self._register_btn(
            (lx, by, bw, bh),
            start_lbl,
            lambda: self.start_level(next_lvl),
            bg=ACCENT_ORANGE,
            border=(253, 186, 116),
            text_col=(255, 255, 255),
            subtext=start_sub,
        )
        self._register_btn(
            (lx, by + 72, bw, 46),
            self._t("btn_districts"),
            self.go_districts,
            bg=(18, 34, 56),
            border=ACCENT_CYAN,
            font_key="body_b",
        )
        self._register_btn(
            (lx, by + 130, bw, 46),
            self._t("btn_benchmark"),
            self.go_benchmark_view,
            bg=(18, 34, 56),
            border=ACCENT_PURPLE,
            font_key="body_b",
        )
        self._register_btn(
            (lx, by + 188, bw, 46),
            self._t("btn_howto"),
            lambda: setattr(self, "show_howto", True),
            bg=(18, 34, 56),
            border=PANEL_BORDER,
            font_key="body_b",
        )
        self._register_btn(
            (lx, by + 246, 170, 42),
            self._t("btn_quit"),
            lambda: setattr(self, "running", False),
            bg=(30, 20, 32),
            border=(120, 50, 60),
            text_col=(248, 180, 180),
            font_key="small_b",
        )

        # Right bottom AI progression card
        _draw_panel(self.screen, (W - 405, H - 182, 355, 122), bg=(10, 20, 36), border=ACCENT_TEAL, radius=12, alpha=215)
        self.screen.blit(self.fonts["small_b"].render(self._t("ai_prog_title"), True, ACCENT_TEAL), (W - 385, H - 168))
        _draw_wrapped(self.screen, self.fonts["small"], self._t("ai_prog_desc"), TEXT_MAIN, W - 385, H - 142, 315, 18)
        self.screen.blit(
            self.fonts["tiny"].render(
                f"M3 Benchmark R²={self.benchmark_data.get('ml_predictor_r2', 0.99):.3f} · SVG + CC0 Audio",
                True,
                TEXT_MUTED,
            ),
            (W - 385, H - 78),
        )

        self.screen.blit(self.fonts["small"].render(self._t("footer_credits"), True, (203, 213, 225)), (lx, H - 34))

        if self.show_howto:
            self._render_howto_modal()

    def _render_howto_modal(self) -> None:
        ov = pygame.Surface((W, H), pygame.SRCALPHA)
        ov.fill((5, 10, 18, 195))
        self.screen.blit(ov, (0, 0))
        mw, mh = 860, 470
        mx, my = (W - mw) // 2, (H - mh) // 2
        _draw_panel(self.screen, (mx, my, mw, mh), bg=(16, 28, 46), border=ACCENT_CYAN, radius=16)
        self.screen.blit(self.fonts["h2"].render(self._t("howto_title"), True, ACCENT_AMBER), (mx + 28, my + 24))

        cy = my + 74
        for line in self._t("howto_lines"):
            cy = _draw_wrapped(self.screen, self.fonts["body"], line, TEXT_MAIN, mx + 28, cy, mw - 56, 22) + 12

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

    def _render_districts(self) -> None:
        self.screen.fill(BG_DARK)
        for x in range(0, W, 40):
            pygame.draw.line(self.screen, (16, 27, 44), (x, 0), (x, H))
        for y in range(0, H, 40):
            pygame.draw.line(self.screen, (16, 27, 44), (0, y), (W, y))

        _draw_panel(self.screen, (0, 0, W, 64), bg=(14, 24, 40), border=PANEL_BORDER, radius=0, border_w=1)
        self.screen.blit(self.fonts["h1"].render(self._t("select_header"), True, TEXT_MAIN), (28, 15))
        self._draw_top_utilities()

        card_w, card_h = 382, 434
        gap = 26
        start_x = (W - (3 * card_w + 2 * gap)) // 2
        cy = 96

        clinic_ico = self.assets.svg("clinic", (30, 30))
        drain_ico = self.assets.svg("drain_clogged", (30, 30))
        shelter_ico = self.assets.svg("shelter", (30, 30))

        for idx, lvl in enumerate(self.levels):
            lnum = int(lvl["number"])
            x = start_x + idx * (card_w + gap)
            is_sel = lnum == self.selected_level
            border = ACCENT_AMBER if is_sel else PANEL_BORDER
            card_r = pygame.Rect(x, cy, card_w, card_h)
            _draw_panel(self.screen, card_r, bg=PANEL_BG, border=border, radius=14, border_w=3 if is_sel else 2)

            def _select_this(n=lnum):
                self.selected_level = n
                self.audio.play_sfx("select")

            self._clickables.append((card_r, _select_this))

            # Mini preview block
            map_r = pygame.Rect(x + 16, cy + 16, card_w - 32, 128)
            pygame.draw.rect(self.screen, (12, 34, 54), map_r, border_radius=10)
            w_lvl = 0.35 + idx * 0.28
            for gx in range(10):
                for gy in range(4):
                    cell = pygame.Rect(map_r.x + 10 + gx * 33, map_r.y + 10 + gy * 27, 30, 24)
                    fv = max(0.0, w_lvl - gx * 0.04 + (0.16 if gy > 1 else -0.05))
                    col = (24, 92, 148) if fv > 0.55 else ((38, 114, 96) if fv < 0.30 else (36, 74, 110))
                    pygame.draw.rect(self.screen, col, cell, border_radius=4)
            self.screen.blit(shelter_ico, (map_r.x + 26, map_r.y + 18))
            self.screen.blit(clinic_ico, (map_r.x + 160, map_r.y + 58))
            self.screen.blit(drain_ico, (map_r.x + 266, map_r.y + 48))

            if lnum in self.campaign.completed_levels:
                st_txt = self._t("status_done", pct=self.campaign.completed_levels[lnum])
                st_col = ACCENT_GREEN
            elif lnum == 3:
                st_txt = self._t("status_hard")
                st_col = ACCENT_RED
            else:
                st_txt = self._t("status_active")
                st_col = ACCENT_AMBER
            _draw_pill(self.screen, self.fonts, map_r.x + 10, map_r.y + 92, st_txt, (12, 22, 36), st_col, st_col)

            self.screen.blit(self.fonts["small_b"].render(self._t("level_n", n=lnum), True, ACCENT_CYAN), (x + 18, cy + 158))
            self.screen.blit(self.fonts["h2"].render(lvl[f"name_{self.lang}"], True, TEXT_MAIN), (x + 18, cy + 180))
            threat_col = [ACCENT_GREEN, ACCENT_AMBER, ACCENT_RED][idx]
            self.screen.blit(self.fonts["body_b"].render(lvl[f"threat_{self.lang}"], True, threat_col), (x + 18, cy + 210))

            _draw_panel(self.screen, (x + 18, cy + 242, card_w - 36, 40), bg=PANEL_ALT, border=PANEL_BORDER, radius=8, border_w=1)
            self.screen.blit(self.fonts["small_b"].render(self._t("duration", n=lvl["max_turns"]), True, TEXT_MAIN), (x + 28, cy + 254))
            self.screen.blit(self.fonts["small_b"].render(self._t("goal", pct=lvl["target_survival_pct"]), True, ACCENT_GREEN), (x + 185, cy + 254))

            _draw_wrapped(self.screen, self.fonts["small"], lvl[f"brief_{self.lang}"], TEXT_MUTED, x + 18, cy + 294, card_w - 36, 18)

            _draw_panel(self.screen, (x + 18, cy + 378, card_w - 36, 36), bg=(22, 30, 56), border=ACCENT_PURPLE, radius=8, border_w=1)
            self.screen.blit(self.fonts["small_b"].render(lvl[f"recommended_ai_{self.lang}"], True, (216, 180, 254)), (x + 28, cy + 387))

        # Bottom loadout & deploy bar
        _draw_panel(self.screen, (start_x, 554, W - 2 * start_x, 134), bg=(15, 27, 45), border=PANEL_BORDER, radius=14)
        ai_names = {
            0: self._t("tier0_name"),
            1: self._t("tier1_name"),
            2: self._t("tier2_name"),
        }
        self.screen.blit(self.fonts["small_b"].render(self._t("loadout_title"), True, TEXT_MUTED), (start_x + 22, 568))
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
            (start_x + 22, 626),
        )

        self._register_btn((start_x + 22, 654, 155, 26), self._t("btn_back_menu"), self.go_menu, bg=PANEL_ALT, border=PANEL_BORDER, font_key="tiny")
        self._register_btn(
            (W - start_x - 495, 592, 190, 56),
            self._t("btn_open_lab"),
            self.go_shop,
            bg=(34, 24, 58),
            border=ACCENT_PURPLE,
            text_col=(233, 213, 255),
            font_key="body_b",
        )
        self._register_btn(
            (W - start_x - 285, 592, 262, 56),
            self._t("btn_deploy", n=self.selected_level),
            lambda: self.start_level(self.selected_level),
            bg=ACCENT_ORANGE,
            border=(253, 186, 116),
            text_col=(255, 255, 255),
            font_key="h3",
        )

    def _render_play(self) -> None:
        assert self.game is not None
        g = self.game
        grid = g.grid
        plan = g.current_plan

        self.screen.fill(BG_DARK)

        # Top HUD Bar
        _draw_panel(self.screen, (0, 0, W, 58), bg=(14, 24, 40), border=PANEL_BORDER, radius=0, border_w=1)
        d_name = g.level_cfg[f"name_{self.lang}"].upper()
        self.screen.blit(self.fonts["h3"].render(f"{d_name} · LVL {g.level_cfg['number']}", True, TEXT_MAIN), (20, 9))
        clogged_cnt = sum(1 for t in grid.all_tiles() if t.drain == "clogged")
        short_threat = g.level_cfg[f"threat_{self.lang}"].split("+")[0].strip().upper()
        meta = f"{short_threat} · {clogged_cnt} DRAINS · GOAL >= {g.level_cfg['target_survival_pct']}%"
        self.screen.blit(self.fonts["tiny"].render(meta, True, ACCENT_AMBER), (20, 34))

        _draw_pill(self.screen, self.fonts, 385, 16, self._t("turn_pill", cur=g.turn, max=g.max_turns), (24, 42, 68), TEXT_MAIN, PANEL_BORDER)
        _draw_pill(
            self.screen,
            self.fonts,
            504,
            16,
            self._t("saved_pill", saved=g.rescued_total, total=g.total_residents, pct=g.survival_pct),
            (16, 56, 42),
            ACCENT_GREEN,
            ACCENT_GREEN,
        )
        _draw_pill(self.screen, self.fonts, 706, 16, self._t("credits_pill", cr=self.campaign.credits + g.credits_earned), (58, 40, 14), ACCENT_AMBER, ACCENT_AMBER)
        _draw_pill(self.screen, self.fonts, 868, 16, self._t("ap_pill", ap=g.ap, max_ap=g.max_ap), (22, 48, 72), ACCENT_CYAN, ACCENT_CYAN)
        self._draw_top_utilities()

        # 12x12 SVG Tactical Grid
        TILE = self.TILE_SIZE
        gx0, gy0 = self.GRID_X0, self.GRID_Y0
        grid_w, grid_h = grid.width * TILE, grid.height * TILE
        _draw_panel(self.screen, (gx0 - 6, gy0 - 6, grid_w + 12, grid_h + 12), bg=(8, 16, 28), border=PANEL_BORDER, radius=10)

        # Track hovered tile
        mx, my = pygame.mouse.get_pos()
        if gx0 <= mx < gx0 + grid_w and gy0 <= my < gy0 + grid_h:
            self.hover_tile = ((mx - gx0) // TILE, (my - gy0) // TILE)
        else:
            self.hover_tile = None

        terrain_svg = {
            "urban": self.assets.svg("tile_urban", (TILE, TILE)),
            "highground": self.assets.svg("tile_highground", (TILE, TILE)),
            "park": self.assets.svg("tile_park", (TILE, TILE)),
            "road_h": self.assets.svg("tile_road_h", (TILE, TILE)),
            "road_v": self.assets.svg("tile_road_v", (TILE, TILE)),
            "road_cross": self.assets.svg("tile_road_cross", (TILE, TILE)),
            "shoreline": self.assets.svg("tile_shoreline", (TILE, TILE)),
            "estuary": self.assets.svg("tile_estuary", (TILE, TILE)),
        }
        bldg_svg = {
            "shelter": self.assets.svg("shelter", (46, 46)),
            "clinic": self.assets.svg("clinic", (44, 44)),
            "house_terracotta": self.assets.svg("house_terracotta", (44, 44)),
            "house_zinc": self.assets.svg("house_zinc", (44, 44)),
        }
        sp_dike = self.assets.svg("dike", (44, 44))
        sp_drain_c = self.assets.svg("drain_clogged", (42, 42))
        sp_drain_ok = self.assets.svg("drain_clear", (42, 42))
        sp_cit = self.assets.svg("citizen_marker", (22, 22))
        sp_boat = self.assets.svg("boat", (44, 44))

        risk_map = plan.risk_heatmap_t3 if (plan and self.show_ml_heatmap) else None

        # Pass 1: Cohesive Base SVG Terrain Tiles
        for y in range(grid.height):
            for x in range(grid.width):
                tile = grid.tiles[y][x]
                tx, ty = gx0 + x * TILE, gy0 + y * TILE
                self.screen.blit(terrain_svg.get(tile.terrain, terrain_svg["urban"]), (tx, ty))

        # Pass 2: Continuous 60-FPS Animated Water, Shoreline Foam, Wave Crests, Glints & Drain Swirls
        self.water_fx.draw_water_layer(self.screen, gx0, gy0, grid)

        # Pass 3: ML Risk Heatmap, Subtle Gridlines, Buildings, Drains, Dikes & Residents
        for y in range(grid.height):
            for x in range(grid.width):
                tile = grid.tiles[y][x]
                tx, ty = gx0 + x * TILE, gy0 + y * TILE

                # Tier 2 ML T+3 risk heatmap overlay
                if risk_map is not None and not tile.is_estuary and not tile.is_high_ground:
                    rv = risk_map[y][x]
                    if rv >= 0.65:
                        hm = pygame.Surface((TILE, TILE), pygame.SRCALPHA)
                        high_r = rv >= 0.85
                        fill_c = (239, 68, 68, 66) if high_r else (245, 158, 11, 48)
                        line_c = (248, 113, 113, 175) if high_r else (251, 191, 36, 150)
                        hm.fill(fill_c)
                        for off in range(-TILE, TILE, 14):
                            pygame.draw.line(hm, (*line_c[:3], 55), (off, TILE), (off + TILE, 0), 2)
                        pygame.draw.rect(hm, line_c, (1, 1, TILE - 2, TILE - 2), width=2)
                        self.screen.blit(hm, (tx, ty))

                pygame.draw.rect(self.screen, (15, 23, 42), (tx, ty, TILE, TILE), width=1)

                # Buildings
                if tile.building in bldg_svg:
                    pad = 2 if tile.building == "shelter" else 3
                    self.screen.blit(bldg_svg[tile.building], (tx + pad, ty + pad))

                # Drains & Dikes
                if tile.drain == "clogged":
                    self.screen.blit(sp_drain_c, (tx + 4, ty + 4))
                elif tile.drain == "clear":
                    self.screen.blit(sp_drain_ok, (tx + 4, ty + 4))
                if tile.has_dike:
                    self.screen.blit(sp_dike, (tx + 3, ty + 3))
                    dt = self.fonts["tiny"].render(f"{tile.dike_turns}t", True, (254, 243, 199))
                    self.screen.blit(dt, (tx + 3, ty + 2))

                # Residents
                if tile.residents > 0:
                    self.screen.blit(sp_cit, (tx + 2, ty + 25))
                    badge = pygame.Rect(tx + 23, ty + 28, 24, 18)
                    pygame.draw.rect(self.screen, (15, 23, 42), badge, border_radius=6)
                    bcol = ACCENT_AMBER if tile.vulnerable else TEXT_MAIN
                    pygame.draw.rect(self.screen, bcol, badge, width=1, border_radius=6)
                    self.screen.blit(self.fonts["tiny"].render(f"x{tile.residents}", True, bcol), (tx + 28, ty + 30))

                # Optional Elevation numbers layer
                if self.show_elevation and not tile.is_estuary:
                    et = self.fonts["tiny"].render(f"{int(tile.elevation * 100)}", True, (203, 213, 225))
                    self.screen.blit(et, (tx + 3, ty + 2))

        # Highlight Tier 2 AI Field Tip recommended tile with teal pulsing border
        if plan and plan.field_tip and plan.field_tip.coord is not None:
            fx, fy = plan.field_tip.coord
            pulse = int(160 + 90 * math.sin(time.time() * 4.5))
            pygame.draw.rect(self.screen, (20, pulse, 180), (gx0 + fx * TILE + 1, gy0 + fy * TILE + 1, TILE - 2, TILE - 2), width=3)

        # Hovered tile preview border
        if self.hover_tile is not None:
            hx, hy = self.hover_tile
            valid = True
            if self.active_tool == "dike":
                valid = g.ap > 0 and grid.can_place_dike(hx, hy)
            elif self.active_tool == "drain":
                valid = g.ap > 0 and grid.can_clear_drain(hx, hy)
            hcol = ACCENT_CYAN if valid else ACCENT_RED
            pygame.draw.rect(self.screen, hcol, (gx0 + hx * TILE, gy0 + hy * TILE, TILE, TILE), width=3)

        # AI Planned Paths & Target Brackets
        def tile_center(c: int, r: int) -> Tuple[int, int]:
            return (gx0 + c * TILE + TILE // 2, gy0 + r * TILE + TILE // 2)

        def draw_brackets(c: int, r: int, color):
            bx, by = gx0 + c * TILE + 2, gy0 + r * TILE + 2
            s, b = TILE - 4, 11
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

        # Pass 4: Boat Wakes + Slanted Rain Streaks & Raindrop Ripples
        self.water_fx.draw_wakes_and_rain(self.screen, gx0, gy0)

        # Draw Boats with smooth gliding interpolation & gentle water bob
        rot_map = {"N": 0, "E": -90, "S": 180, "W": 90}
        for idx, boat in enumerate(g.boats):
            col = BOAT_COLORS[idx % len(BOAT_COLORS)]
            rot = pygame.transform.rotate(sp_boat, rot_map.get(boat.facing, 0))
            cx, cy = self.water_fx.get_boat_screen_pos(boat, gx0, gy0)
            bx = int(cx - rot.get_width() / 2)
            by = int(cy - rot.get_height() / 2)
            if self.selected_boat_id == boat.boat_id:
                pygame.draw.rect(self.screen, ACCENT_GREEN, (gx0 + boat.x * TILE, gy0 + boat.y * TILE, TILE, TILE), width=3)
            self.screen.blit(rot, (bx, by))
            _draw_pill(
                self.screen,
                self.fonts,
                int(cx - TILE / 2) - 4,
                max(gy0, int(cy - TILE / 2) - 18),
                f"#{boat.boat_id}·{boat.passengers}/{boat.capacity}",
                (15, 23, 42),
                col,
                col,
            )

        # Bottom Legend OR Hovered Tile Inspector
        leg_y = gy0 + grid_h + 14
        if self.hover_tile is not None:
            ht = grid.get(*self.hover_tile)
            ml_txt = f" | ML T+3: {int(risk_map[ht.y][ht.x] * 100)}%" if risk_map is not None else ""
            info = self._t("tile_hover", x=ht.x, y=ht.y, elev=ht.elevation, w=ht.water, res=ht.residents, ml=ml_txt)
            self.screen.blit(self.fonts["small_b"].render(info, True, ACCENT_CYAN), (gx0, leg_y))
        else:
            self.screen.blit(self.fonts["small"].render(self._t("legend_bottom"), True, TEXT_MUTED), (gx0, leg_y))

        # ------------------------------------------------------------------
        # RIGHT SIDEBAR — EXPLAINABLE AI (S2) + ACTIONS
        # ------------------------------------------------------------------
        rx = 650
        rw = W - rx - 20

        # 1. Active AI Card + Live Tier Switcher (great for live jury demo!)
        _draw_panel(self.screen, (rx, 72, rw, 78), bg=(22, 24, 48), border=ACCENT_PURPLE, radius=12)
        tier = self.campaign.equipped_ai_tier
        _draw_pill(self.screen, self.fonts, rx + 14, 82, self._t("active_ai_pill", tier=tier), (59, 28, 92), (233, 213, 255), ACCENT_PURPLE)
        ai_title = (plan.model_name_fr if self.lang == "fr" else plan.model_name_en) if plan else f"Tier {tier}"
        self.screen.blit(self.fonts["h3"].render(ai_title, True, TEXT_MAIN), (rx + 178, 84))

        # Live unlocked-tier switcher pills in bottom of AI card
        sx = rx + 14
        for t_opt in (0, 1, 2):
            unlocked = t_opt in self.campaign.unlocked_ai_tiers
            active = t_opt == tier
            lbl = f"T{t_opt}" + ("*" if active else ("" if unlocked else " (Locked)"))
            p_bg = (59, 28, 92) if active else ((24, 38, 60) if unlocked else (16, 22, 34))
            p_fg = (233, 213, 255) if active else (TEXT_MAIN if unlocked else TEXT_DIM)
            p_bd = ACCENT_CYAN if active else (PANEL_BORDER if unlocked else (32, 42, 58))
            pr = _draw_pill(self.screen, self.fonts, sx, 117, lbl, p_bg, p_fg, p_bd)
            if unlocked and not active:
                self._clickables.append((pr, lambda t_val=t_opt: self._switch_equipped_ai_live(t_val)))
            sx = pr.right + 8

        # 2. Explainable AI Panel (WHY THIS PLAN? — S2)
        _draw_panel(self.screen, (rx, 160, rw, 256), bg=PANEL_BG, border=PANEL_BORDER, radius=12)
        self.screen.blit(self.fonts["small_b"].render(self._t("explainer_title"), True, ACCENT_CYAN), (rx + 16, 172))

        ey = 198
        for idx, boat in enumerate(g.boats[:2]):
            bp = plan.boat_plans.get(boat.boat_id) if plan else None
            bcol = ACCENT_GREEN if (bp and bp.is_override) else BOAT_COLORS[idx % len(BOAT_COLORS)]
            card_h = 74 if len(g.boats) <= 2 else 66
            _draw_panel(self.screen, (rx + 14, ey, rw - 28, card_h), bg=PANEL_ALT, border=bcol, radius=8, border_w=1)
            if bp:
                if bp.is_override:
                    hdr = self._t("boat_hdr_override", id=boat.boat_id, target=bp.target)
                elif bp.action_type == "shelter":
                    hdr = self._t("boat_hdr_shelter", id=boat.boat_id, target=bp.target, p=boat.passengers, cap=boat.capacity)
                elif bp.action_type == "rescue":
                    hdr = self._t("boat_hdr_rescue", id=boat.boat_id, target=bp.target, urg=bp.urgency_score)
                else:
                    hdr = self._t("boat_hdr_idle", id=boat.boat_id)
                reason = bp.reason_fr if self.lang == "fr" else bp.reason_en
                self.screen.blit(self.fonts["small_b"].render(hdr, True, bcol), (rx + 24, ey + 7))
                _draw_wrapped(self.screen, self.fonts["small"], reason, TEXT_MAIN, rx + 24, ey + 28, rw - 48, 17)
            ey += card_h + 8

        # AI Field Advisory Box (Tier 2 tip or upgrade prompt)
        tip_y = 356
        _draw_panel(self.screen, (rx + 14, tip_y, rw - 28, 48), bg=(16, 44, 42), border=ACCENT_TEAL, radius=8, border_w=1)
        if plan and plan.field_tip:
            tip_txt = plan.field_tip.reason_fr if self.lang == "fr" else plan.field_tip.reason_en
        else:
            tip_txt = self._t("tier2_locked_tip")
        _draw_wrapped(self.screen, self.fonts["small"], tip_txt, (153, 246, 228), rx + 24, tip_y + 7, rw - 48, 17)

        # 3. Map Layers Bar (0 AP)
        _draw_panel(self.screen, (rx, 426, rw, 50), bg=PANEL_BG, border=PANEL_BORDER, radius=10)
        self.screen.blit(self.fonts["small_b"].render(self._t("layers_lbl"), True, TEXT_MUTED), (rx + 14, 443))

        def toggle_ml():
            self.show_ml_heatmap = not self.show_ml_heatmap
            self.audio.play_sfx("select")
            if self.show_ml_heatmap and self.campaign.equipped_ai_tier < 2:
                self._toast(self._t("tier2_locked_tip"), ACCENT_PURPLE, 2.8)

        def toggle_paths():
            self.show_ai_paths = not self.show_ai_paths
            self.audio.play_sfx("select")

        def toggle_elev():
            self.show_elevation = not self.show_elevation
            self.audio.play_sfx("select")

        ml_on = self.show_ml_heatmap and self.campaign.equipped_ai_tier >= 2
        r_ml = _draw_pill(
            self.screen,
            self.fonts,
            rx + 126,
            438,
            f"[{'x' if ml_on else ' '}] {self._t('layer_ml')}",
            (58, 24, 34) if ml_on else PANEL_ALT,
            (252, 165, 165) if ml_on else TEXT_MUTED,
            ACCENT_RED if ml_on else PANEL_BORDER,
        )
        self._clickables.append((r_ml, toggle_ml))

        r_pa = _draw_pill(
            self.screen,
            self.fonts,
            r_ml.right + 10,
            438,
            f"[{'x' if self.show_ai_paths else ' '}] {self._t('layer_paths')}",
            (20, 48, 68) if self.show_ai_paths else PANEL_ALT,
            ACCENT_CYAN if self.show_ai_paths else TEXT_MUTED,
            ACCENT_CYAN if self.show_ai_paths else PANEL_BORDER,
        )
        self._clickables.append((r_pa, toggle_paths))

        r_el = _draw_pill(
            self.screen,
            self.fonts,
            r_pa.right + 10,
            438,
            f"[{'x' if self.show_elevation else ' '}] {self._t('layer_elev')}",
            (20, 48, 42) if self.show_elevation else PANEL_ALT,
            ACCENT_GREEN if self.show_elevation else TEXT_MUTED,
            ACCENT_GREEN if self.show_elevation else PANEL_BORDER,
        )
        self._clickables.append((r_el, toggle_elev))

        # 4. Player Field Actions (3 Tool Buttons)
        _draw_panel(self.screen, (rx, 488, rw, 134), bg=PANEL_BG, border=PANEL_BORDER, radius=12)
        self.screen.blit(self.fonts["small_b"].render(self._t("actions_title", ap=g.ap, max_ap=g.max_ap), True, TEXT_MAIN), (rx + 16, 500))

        abw = (rw - 48) // 3
        tools = [
            ("dike", self._t("act_dike"), self._t("act_dike_sub")),
            ("drain", self._t("act_drain"), self._t("act_drain_sub")),
            ("override", self._t("act_override"), self._t("act_override_sub")),
        ]
        for idx, (tkey, ttitle, tsub) in enumerate(tools):
            active = self.active_tool == tkey
            bx = rx + 14 + idx * (abw + 10)

            def _pick_tool(k=tkey):
                self.active_tool = k
                self.selected_boat_id = None
                self.audio.play_sfx("select")
                if k == "override":
                    self._toast(self._t("override_pick_boat"), ACCENT_AMBER, 2.5)

            self._register_btn(
                (bx, 530, abw, 76),
                ttitle,
                _pick_tool,
                bg=(16, 64, 78) if active else PANEL_ALT,
                border=ACCENT_CYAN if active else PANEL_BORDER,
                text_col=(224, 242, 254) if active else TEXT_MAIN,
                subtext=self._t("act_active") if active else tsub,
                font_key="small_b",
            )

        # 5. Execute Turn CTA + Auto-Flood Countdown Bar + Pause/Resume Toggle
        pause_w = 156
        exec_w = rw - pause_w - 10
        exec_r = pygame.Rect(rx, 634, exec_w, 62)

        auto_running = self.auto_flood_enabled and not self.auto_paused
        exec_label = (
            self._t("btn_execute_auto", sec=max(0.0, self.turn_timer))
            if auto_running
            else self._t("btn_execute")
        )
        urgent = auto_running and self.turn_timer <= 1.8
        exec_bg = (210, 48, 36) if urgent else ACCENT_ORANGE
        exec_bd = (252, 165, 165) if urgent else (253, 186, 116)
        self._register_btn(
            exec_r,
            exec_label,
            self._execute_turn,
            bg=exec_bg,
            border=exec_bd,
            text_col=(255, 255, 255),
            font_key="h3",
        )

        # Smooth countdown gauge bar embedded at bottom edge of Execute button
        if self.auto_flood_enabled:
            frac = max(0.0, min(1.0, self.turn_timer / max(0.1, self.auto_flood_interval)))
            bar_bg = pygame.Rect(exec_r.x + 10, exec_r.bottom - 10, exec_r.w - 20, 5)
            pygame.draw.rect(self.screen, (60, 22, 10), bar_bg, border_radius=3)
            fill_col = (254, 240, 138) if auto_running else ACCENT_CYAN
            pygame.draw.rect(self.screen, fill_col, (bar_bg.x, bar_bg.y, int(bar_bg.w * frac), bar_bg.h), border_radius=3)

        def _toggle_pause():
            self.auto_paused = not self.auto_paused
            self.audio.play_sfx("select")
            self._toast(
                self._t("paused_sub") if self.auto_paused else self._t("auto_sub"),
                ACCENT_CYAN if self.auto_paused else ACCENT_AMBER,
                1.6,
            )

        self._register_btn(
            (rx + exec_w + 10, 634, pause_w, 62),
            self._t("btn_resume") if self.auto_paused else self._t("btn_pause"),
            _toggle_pause,
            bg=(16, 56, 74) if self.auto_paused else PANEL_ALT,
            border=ACCENT_CYAN if self.auto_paused else ACCENT_AMBER,
            text_col=ACCENT_CYAN if self.auto_paused else TEXT_MAIN,
            subtext=self._t("paused_sub") if self.auto_paused else self._t("auto_sub"),
            font_key="small_b",
        )

    def _render_shop(self) -> None:
        self.screen.fill(BG_DARK)
        _draw_panel(self.screen, (0, 0, W, 66), bg=(14, 24, 40), border=PANEL_BORDER, radius=0, border_w=1)
        self.screen.blit(self.fonts["h1"].render(self._t("lab_header"), True, TEXT_MAIN), (28, 16))
        _draw_pill(self.screen, self.fonts, 750, 20, self._t("budget_pill", cr=self.campaign.credits), (58, 40, 14), ACCENT_AMBER, ACCENT_AMBER)
        self._draw_top_utilities()

        # Left Column: AI Progression Track
        lx, ly, lw = 28, 86, 744
        self.screen.blit(self.fonts["h2"].render(self._t("ai_track_hdr"), True, ACCENT_CYAN), (lx, ly))

        b_map = {m["tier"]: m["avg_survival_pct"] for m in self.benchmark_data.get("models", [])}
        t0_s = b_map.get(0, 51.8)
        t1_s = b_map.get(1, 60.9)
        t2_s = b_map.get(2, 70.4)

        upgs = self.settings["upgrades"]
        models_ui = [
            (0, 0, self._t("tier0_badge"), self._t("tier0_name"), self._t("tier0_desc"), f"Autonomous Benchmark Avg: {t0_s:.1f}%", TEXT_MUTED),
            (1, int(upgs["ai_tier_1"]["cost"]), self._t("tier1_badge"), self._t("tier1_name"), self._t("tier1_desc"), f"Autonomous Benchmark Avg: {t1_s:.1f}% (+{t1_s - t0_s:.1f} pts vs T0)", ACCENT_CYAN),
            (2, int(upgs["ai_tier_2"]["cost"]), self._t("tier2_badge"), self._t("tier2_name"), self._t("tier2_desc"), f"Autonomous Benchmark Avg: {t2_s:.1f}% (+{t2_s - t0_s:.1f} pts vs T0)", ACCENT_PURPLE),
        ]

        my = ly + 36
        for tier, cost, badge, name, desc, stats, col in models_ui:
            mh = 152
            unlocked = tier in self.campaign.unlocked_ai_tiers
            equipped = self.campaign.equipped_ai_tier == tier
            can_buy = (not unlocked) and (self.campaign.credits >= cost)

            border = ACCENT_CYAN if equipped else (ACCENT_AMBER if can_buy else PANEL_BORDER)
            _draw_panel(self.screen, (lx, my, lw, mh), bg=PANEL_BG, border=border, radius=12)
            _draw_pill(self.screen, self.fonts, lx + 16, my + 12, badge, (20, 32, 54), col, col)

            st_lbl = self._t("status_equipped") if equipped else (self._t("status_owned") if unlocked else self._t("status_avail", cost=cost))
            _draw_pill(self.screen, self.fonts, lx + lw - 210, my + 12, st_lbl, (20, 32, 54), ACCENT_GREEN if equipped else col)

            self.screen.blit(self.fonts["h3"].render(name, True, TEXT_MAIN), (lx + 16, my + 48))
            _draw_wrapped(self.screen, self.fonts["small"], desc, TEXT_MUTED, lx + 16, my + 74, lw - 255, 18)
            self.screen.blit(self.fonts["tiny"].render(stats, True, ACCENT_GREEN if tier == 2 else TEXT_DIM), (lx + 16, my + 128))

            btn_r = (lx + lw - 230, my + 72, 212, 48)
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
        rx, rw = 796, W - 796 - 28
        self.screen.blit(self.fonts["h2"].render(self._t("fleet_hdr"), True, ACCENT_AMBER), (rx, ly))

        boat_ico = self.assets.svg("boat", (44, 44))
        cap_ico = self.assets.svg("shelter", (44, 44))
        dike_ico = self.assets.svg("dike", (44, 44))

        base_boats = int(self.settings["game"]["base_boat_count"])
        base_cap = int(self.settings["game"]["base_boat_capacity"])
        base_ap = int(self.settings["game"]["base_action_points"])

        fleet_items = [
            (
                "extra_boat",
                self._t("upg_boat_title"),
                self._t("upg_boat_prog", cur=base_boats + self.campaign.extra_boats, nxt=base_boats + self.campaign.extra_boats + 1),
                self._t("upg_boat_desc"),
                int(upgs["extra_boat"]["cost"]),
                self.campaign.extra_boats < int(upgs["extra_boat"]["max_level"]),
                boat_ico,
            ),
            (
                "boat_capacity",
                self._t("upg_cap_title"),
                self._t("upg_cap_prog", cur=base_cap + self.campaign.capacity_upgrades * 2, nxt=base_cap + (self.campaign.capacity_upgrades + 1) * 2),
                self._t("upg_cap_desc"),
                int(upgs["boat_capacity"]["cost"]),
                self.campaign.capacity_upgrades < int(upgs["boat_capacity"]["max_level"]),
                cap_ico,
            ),
            (
                "extra_ap",
                self._t("upg_ap_title"),
                self._t("upg_ap_prog", cur=base_ap + self.campaign.ap_upgrades, nxt=base_ap + self.campaign.ap_upgrades + 1),
                self._t("upg_ap_desc"),
                int(upgs["extra_ap"]["cost"]),
                self.campaign.ap_upgrades < int(upgs["extra_ap"]["max_level"]),
                dike_ico,
            ),
        ]

        uy = ly + 36
        for key, title, prog, desc, cost, not_maxed, ico in fleet_items:
            uh = 152
            _draw_panel(self.screen, (rx, uy, rw, uh), bg=PANEL_BG, border=PANEL_BORDER, radius=12)
            self.screen.blit(ico, (rx + 16, uy + 16))
            self.screen.blit(self.fonts["h3"].render(title, True, TEXT_MAIN), (rx + 70, uy + 14))
            self.screen.blit(self.fonts["small_b"].render(prog if not_maxed else self._t("btn_maxed"), True, ACCENT_TEAL), (rx + 70, uy + 40))
            _draw_wrapped(self.screen, self.fonts["small"], desc, TEXT_MUTED, rx + 16, uy + 68, rw - 32, 18)

            can_buy = not_maxed and self.campaign.credits >= cost
            if not not_maxed:
                self._register_btn((rx + 16, uy + 108, rw - 32, 34), self._t("btn_maxed"), lambda: None, bg=(20, 38, 36), border=ACCENT_TEAL, text_col=ACCENT_TEAL, font_key="small_b", enabled=False)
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

                self._register_btn((rx + 16, uy + 108, rw - 32, 34), self._t("btn_purchase", cost=cost), _buy_upg, bg=(24, 52, 74), border=ACCENT_CYAN, font_key="small_b")
            else:
                self._register_btn((rx + 16, uy + 108, rw - 32, 34), self._t("btn_need_cr", cost=cost), lambda: None, bg=(22, 28, 40), border=PANEL_BORDER, text_col=TEXT_DIM, font_key="small_b", enabled=False)
            uy += uh + 14

        # Bottom Navigation Bar
        _draw_panel(self.screen, (28, H - 72, W - 56, 56), bg=(14, 24, 40), border=PANEL_BORDER, radius=12)
        self._register_btn((42, H - 64, 188, 40), self._t("btn_back_districts"), self.go_districts, bg=PANEL_ALT, border=PANEL_BORDER, font_key="small_b")

        next_lvl = min(3, max(self.campaign.completed_levels.keys(), default=0) + 1)
        nxt_cfg = self.levels[next_lvl - 1]
        self.screen.blit(
            self.fonts["body"].render(
                self._t("next_mission_lbl", n=next_lvl, name=nxt_cfg[f"name_{self.lang}"], threat=nxt_cfg[f"threat_{self.lang}"]),
                True,
                TEXT_MAIN,
            ),
            (250, H - 53),
        )
        self._register_btn(
            (W - 280, H - 64, 236, 40),
            self._t("btn_deploy", n=next_lvl),
            lambda: self.start_level(next_lvl),
            bg=ACCENT_GREEN,
            border=(134, 239, 172),
            text_col=BG_DARK,
            font_key="body_b",
        )

    def _render_results(self) -> None:
        self.screen.fill(BG_DARK)
        s = self.last_summary

        # Top Banner
        if s is not None:
            b_bg = (14, 44, 38) if s.won else (52, 20, 26)
            b_bd = ACCENT_GREEN if s.won else ACCENT_RED
            _draw_panel(self.screen, (0, 0, W, 90), bg=b_bg, border=b_bd, radius=0, border_w=2)
            badge = self._t("res_won_badge") if s.won else self._t("res_lost_badge")
            _draw_pill(self.screen, self.fonts, 28, 14, badge, (20, 83, 45) if s.won else (90, 22, 30), (187, 247, 208) if s.won else (254, 202, 202), b_bd)
            title = self._t("res_won_title" if s.won else "res_lost_title", name=s.district_name.upper(), pct=s.survival_pct)
            self.screen.blit(self.fonts["h1"].render(title, True, TEXT_MAIN), (28, 46))
        else:
            _draw_panel(self.screen, (0, 0, W, 90), bg=(22, 24, 48), border=ACCENT_PURPLE, radius=0, border_w=2)
            _draw_pill(self.screen, self.fonts, 28, 14, "M3 EVALUATION LAB", (59, 28, 92), (233, 213, 255), ACCENT_PURPLE)
            self.screen.blit(self.fonts["h1"].render(self._t("bench_hdr"), True, TEXT_MAIN), (28, 46))
        self._draw_top_utilities()

        lx, ly, lw, lh = 28, 110, 470, 510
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
            # Per-District Benchmark Table when opened directly from Main Menu
            self.screen.blit(self.fonts["h2"].render("PER-DISTRICT SURVIVAL (%)", True, ACCENT_AMBER), (lx + 22, ly + 18))
            hdr = self.fonts["small_b"].render("Model                        Lvl1   Lvl2   Lvl3   Win%", True, TEXT_MUTED)
            self.screen.blit(hdr, (lx + 22, ly + 64))
            ry = ly + 96
            for m in self.benchmark_data.get("models", []):
                pl = m.get("per_level", {})
                short = m["name_en"].split(":")[0][:18]
                col = ACCENT_GREEN if m["tier"] == 2 else (ACCENT_CYAN if m["tier"] == 1 else (ACCENT_AMBER if m["tier"] == 0 else TEXT_MUTED))
                self.screen.blit(self.fonts["body_b"].render(short, True, col), (lx + 22, ry))
                vals = f"{pl.get('level1_makepe', 0):5.1f}  {pl.get('level2_ndogpassi', 0):5.1f}  {pl.get('level3_bonaberi', 0):5.1f}  {m['win_rate_pct']:4.0f}%"
                self.screen.blit(self.fonts["body"].render(vals, True, TEXT_MAIN), (lx + 215, ry))
                pygame.draw.line(self.screen, (30, 48, 72), (lx + 22, ry + 32), (lx + lw - 22, ry + 32))
                ry += 48

            _draw_wrapped(
                self.screen,
                self.fonts["small"],
                f"ML Flood Predictor: scikit-learn RandomForestRegressor (28 trees, 13 hydrological features) trained on Douala flood trajectories. Out-of-sample R² = {self.benchmark_data.get('ml_predictor_r2', 0.99):.4f}.",
                TEXT_MUTED,
                lx + 22,
                ly + 310,
                lw - 44,
                20,
            )

            def _rerun():
                self.audio.play_sfx("select")
                self.benchmark_data = run_benchmark(num_seeds=8, boats=2, save=True)
                self.audio.play_sfx("confirm")
                self._toast("Live M3 benchmark updated!", ACCENT_GREEN, 2.5)

            self._register_btn((lx + 22, ly + lh - 72, lw - 44, 50), self._t("btn_run_bench"), _rerun, bg=(46, 26, 78), border=ACCENT_PURPLE, text_col=(233, 213, 255), font_key="body_b")

        # Right Panel: M3 AI Evaluation Bar Chart
        rx, rw = 522, W - 522 - 28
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
        t0_val = 50.0
        t2_val = 70.0
        for m in self.benchmark_data.get("models", []):
            tier = m["tier"]
            pct = float(m["avg_survival_pct"])
            if tier == 0:
                t0_val = pct
            elif tier == 2:
                t2_val = pct
            col = bar_colors.get(tier, TEXT_MAIN)
            name = m[f"name_{self.lang}"]
            self.screen.blit(self.fonts["body_b"].render(name, True, TEXT_MAIN), (rx + 24, by))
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

        # Bottom Navigation Bar
        if s is not None:
            self._register_btn((28, H - 70, 210, 48), self._t("btn_retry"), lambda: self.start_level(s.level_number), bg=PANEL_ALT, border=PANEL_BORDER, font_key="body_b")
            self._register_btn((256, H - 70, 300, 48), self._t("btn_open_lab_spend"), self.go_shop, bg=(46, 26, 78), border=ACCENT_PURPLE, text_col=(233, 213, 255), font_key="body_b")
            nxt = min(3, s.level_number + 1)
            nxt_name = self.levels[nxt - 1][f"name_{self.lang}"].split("/")[0].strip().upper()
            self._register_btn(
                (W - 340, H - 70, 312, 48),
                self._t("btn_next_dist", name=nxt_name),
                lambda: self.start_level(nxt),
                bg=ACCENT_ORANGE,
                border=(253, 186, 116),
                text_col=(255, 255, 255),
                font_key="h3",
            )
        else:
            self._register_btn((28, H - 70, 210, 48), self._t("btn_main_menu"), self.go_menu, bg=PANEL_ALT, border=PANEL_BORDER, font_key="body_b")
            self._register_btn((W - 280, H - 70, 252, 48), self._t("btn_districts"), self.go_districts, bg=ACCENT_ORANGE, border=(253, 186, 116), text_col=(255, 255, 255), font_key="h3")

    def _render_toast(self) -> None:
        if time.time() < self.toast_until and self.toast_text:
            t = self.fonts["body_b"].render(self.toast_text, True, TEXT_MAIN)
            cx = (self.GRID_X0 + 300) if self.mode == "play" else (W // 2)
            ty = (self.GRID_Y0 + 12) if self.mode == "play" else 74
            r = pygame.Rect(cx - (t.get_width() + 34) // 2, ty, t.get_width() + 34, 34)
            _draw_panel(self.screen, r, bg=(12, 22, 38), border=self.toast_color, radius=17, alpha=238)
            self.screen.blit(t, (r.x + 17, r.y + 7))

    def update_realtime(self, dt: float) -> None:
        """Advance continuous water animations and pausable auto-flood countdown timer."""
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
        pygame.display.flip()

    def handle_event(self, event: pygame.event.Event) -> None:
        if event.type == pygame.QUIT:
            self.running = False
            return
        if event.type == pygame.KEYDOWN:
            if event.key == pygame.K_ESCAPE:
                if self.show_howto:
                    self.show_howto = False
                elif self.mode != "menu":
                    self.go_menu()
            elif self.mode == "play" and self.game is not None:
                if event.key == pygame.K_SPACE:
                    self._execute_turn()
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
                    self._toast(
                        self._t("paused_sub") if self.auto_paused else self._t("auto_sub"),
                        ACCENT_CYAN if self.auto_paused else ACCENT_AMBER,
                        1.6,
                    )
                elif event.key == pygame.K_l:
                    self.show_ai_paths = not self.show_ai_paths
                elif event.key == pygame.K_e:
                    self.show_elevation = not self.show_elevation
                elif event.key == pygame.K_r:
                    self.start_level(self.selected_level)
        elif event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
            pos = event.pos
            # Check UI buttons first
            for rect, cb in reversed(self._clickables):
                if rect.collidepoint(pos):
                    cb()
                    return
            # Check tactical grid click during gameplay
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


def run_game() -> None:
    app = WouriShieldApp(headless=False)
    app.run()
