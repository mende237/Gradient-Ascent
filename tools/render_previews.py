"""Generate high-resolution 1280x720 UI & menu previews for Wouri Shield (Douala Flood Rescue)."""

import os
import math
from pathlib import Path

os.environ.setdefault("SDL_VIDEODRIVER", "dummy")

import pygame

ROOT = Path(__file__).resolve().parent.parent
IMG_DIR = ROOT / "assets" / "images"
SVG_DIR = ROOT / "assets" / "svg"
OUT_DIR = ROOT / "previews"
OUT_DIR.mkdir(parents=True, exist_ok=True)

W, H = 1280, 720

# Palette — Dark Tactical Crisis Command + Douala Warm Accents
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


def init_fonts():
    def f(size, bold=False):
        for name in ["Segoe UI", "Calibri", "DejaVu Sans", "Arial"]:
            path = pygame.font.match_font(name, bold=bold)
            if path:
                return pygame.font.Font(path, size)
        return pygame.font.SysFont(None, size, bold=bold)

    return {
        "hero": f(56, True),
        "h1": f(32, True),
        "h2": f(22, True),
        "h3": f(18, True),
        "body": f(15, False),
        "body_b": f(15, True),
        "small": f(13, False),
        "small_b": f(13, True),
        "tiny": f(11, True),
    }


def load_img(name: str, size=None):
    p = IMG_DIR / name
    img = pygame.image.load(str(p)).convert_alpha()
    if size:
        img = pygame.transform.smoothscale(img, size)
    return img


def load_svg(name: str, size=None):
    p = SVG_DIR / name
    img = pygame.image.load(str(p)).convert_alpha()
    if size:
        img = pygame.transform.smoothscale(img, size)
    return img


def draw_panel(surf, rect, bg=PANEL_BG, border=PANEL_BORDER, radius=12, border_w=2, alpha=None):
    r = pygame.Rect(rect)
    if alpha is not None:
        tmp = pygame.Surface((r.w, r.h), pygame.SRCALPHA)
        pygame.draw.rect(tmp, (*bg, alpha), (0, 0, r.w, r.h), border_radius=radius)
        if border_w > 0:
            pygame.draw.rect(tmp, (*border, min(255, alpha + 40)), (0, 0, r.w, r.h), width=border_w, border_radius=radius)
        surf.blit(tmp, r.topleft)
    else:
        pygame.draw.rect(surf, bg, r, border_radius=radius)
        if border_w > 0:
            pygame.draw.rect(surf, border, r, width=border_w, border_radius=radius)


def draw_button(surf, fonts, rect, text, bg=PANEL_ALT, border=PANEL_BORDER, text_col=TEXT_MAIN, subtext=None, radius=10, font_key="h3"):
    r = pygame.Rect(rect)
    pygame.draw.rect(surf, bg, r, border_radius=radius)
    pygame.draw.rect(surf, border, r, width=2, border_radius=radius)
    if subtext:
        t1 = fonts[font_key].render(text, True, text_col)
        t2 = fonts["small"].render(subtext, True, TEXT_MUTED if text_col == TEXT_MAIN else (255, 240, 220))
        surf.blit(t1, (r.x + 18, r.y + 10))
        surf.blit(t2, (r.x + 18, r.y + 34))
    else:
        t1 = fonts[font_key].render(text, True, text_col)
        surf.blit(t1, (r.centerx - t1.get_width() // 2, r.centery - t1.get_height() // 2))


def draw_pill(surf, fonts, x, y, text, bg, fg=TEXT_MAIN, border=None):
    t = fonts["small_b"].render(text, True, fg)
    r = pygame.Rect(x, y, t.get_width() + 22, 28)
    pygame.draw.rect(surf, bg, r, border_radius=14)
    if border:
        pygame.draw.rect(surf, border, r, width=1, border_radius=14)
    surf.blit(t, (r.x + 11, r.y + 5))
    return r


def draw_wrapped(surf, font, text, color, x, y, max_w, line_h=19):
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


def draw_top_utility_pills(surf, fonts):
    # Bilingual FR / EN toggle + Audio status pill
    draw_panel(surf, (W - 295, 16, 118, 34), bg=(15, 25, 42), border=ACCENT_CYAN, radius=17, border_w=1, alpha=220)
    t_fr = fonts["small_b"].render("FR", True, TEXT_MUTED)
    t_en = fonts["small_b"].render("EN", True, BG_DARK)
    pygame.draw.rect(surf, ACCENT_CYAN, (W - 235, 20, 52, 26), border_radius=13)
    surf.blit(t_fr, (W - 273, 24))
    surf.blit(t_en, (W - 218, 24))

    draw_panel(surf, (W - 165, 16, 145, 34), bg=(15, 25, 42), border=PANEL_BORDER, radius=17, border_w=1, alpha=220)
    pygame.draw.circle(surf, ACCENT_GREEN, (W - 146, 33), 5)
    surf.blit(fonts["small_b"].render("AUDIO: ON", True, TEXT_MAIN), (W - 132, 24))


# ---------------------------------------------------------------------------
# 1. MAIN MENU PREVIEW
# ---------------------------------------------------------------------------
def render_main_menu(fonts):
    surf = pygame.Surface((W, H))
    bg = load_img("menu_bg_douala.png", (W, H))
    surf.blit(bg, (0, 0))

    # Left dark gradient scrim for crisp typography
    scrim = pygame.Surface((W, H), pygame.SRCALPHA)
    for x in range(W):
        t = max(0.0, min(1.0, 1.0 - (x - 160) / 680.0))
        alpha = int(225 * (t ** 1.3))
        pygame.draw.line(scrim, (8, 15, 28, alpha), (x, 0), (x, H))
    # Bottom vignette
    for y in range(H - 90, H):
        alpha = int(170 * ((y - (H - 90)) / 90.0))
        pygame.draw.line(scrim, (8, 15, 28, alpha), (0, y), (W, y))
    surf.blit(scrim, (0, 0))

    draw_top_utility_pills(surf, fonts)

    # Left Hero Column
    lx = 68
    draw_pill(surf, fonts, lx, 86, "DOUALA, CAMEROON  ·  RESILIENT CITIES", (15, 42, 62), ACCENT_CYAN, ACCENT_CYAN)

    title = fonts["hero"].render("WOURI SHIELD", True, TEXT_MAIN)
    surf.blit(title, (lx, 128))
    subtitle = fonts["h2"].render("Douala Flood Rescue & Adaptive AI Command", True, ACCENT_AMBER)
    surf.blit(subtitle, (lx, 198))
    draw_wrapped(
        surf,
        fonts["body"],
        "Coordinate rescue boats, build sandbag dikes, clear clogged storm drains, and unlock progressively smarter AI models to protect Douala's districts.",
        (215, 225, 238),
        lx,
        238,
        460,
        line_h=22,
    )

    # Menu Buttons
    bw, bh = 360, 56
    by = 326
    draw_button(surf, fonts, (lx, by, bw, bh), "START CAMPAIGN", bg=ACCENT_ORANGE, border=(253, 186, 116), text_col=(255, 255, 255), subtext="Level 1: Makepe / Bepanda  ·  Tier 0 AI")
    draw_button(surf, fonts, (lx, by + 70, bw, 48), "DISTRICT SELECT (3 MAPS)", bg=(18, 34, 56), border=ACCENT_CYAN, font_key="body_b")
    draw_button(surf, fonts, (lx, by + 130, bw, 48), "AI BENCHMARK LAB (M3)", bg=(18, 34, 56), border=ACCENT_PURPLE, font_key="body_b")
    draw_button(surf, fonts, (lx, by + 190, bw, 48), "HOW TO PLAY / CONTROLS", bg=(18, 34, 56), border=PANEL_BORDER, font_key="body_b")
    draw_button(surf, fonts, (lx, by + 250, 170, 42), "QUIT", bg=(30, 20, 32), border=(120, 50, 60), text_col=(248, 180, 180), font_key="small_b")

    # Right bottom live feature callout card
    draw_panel(surf, (W - 395, H - 185, 345, 125), bg=(10, 20, 36), border=ACCENT_TEAL, radius=12, alpha=210)
    surf.blit(fonts["small_b"].render("AI PROGRESSION SYSTEM", True, ACCENT_TEAL), (W - 375, H - 170))
    draw_wrapped(
        surf,
        fonts["small"],
        "Tier 0: Greedy Baseline  ->  Tier 1: Risk A* Planner  ->  Tier 2: Predictive ML (T+3 Heatmap) + Multi-Agent Coordination.",
        TEXT_MAIN,
        W - 375,
        H - 144,
        305,
        line_h=18,
    )
    surf.blit(fonts["tiny"].render("Music: CC0 Ambient + Rain Loop  ·  Sprites: Kenney CC0", True, TEXT_MUTED), (W - 375, H - 80))

    # Footer
    footer = fonts["small"].render("Team Gradient Ascent — Dimitri Tchaheu Tchaheu & Ngongbi Laison Chiabi  |  AI Game Jam 2026/27", True, (203, 213, 225))
    surf.blit(footer, (lx, H - 36))

    pygame.image.save(surf, str(OUT_DIR / "01_main_menu.png"))


# ---------------------------------------------------------------------------
# 2. DISTRICT SELECT & MISSION BRIEFING PREVIEW
# ---------------------------------------------------------------------------
def render_district_briefing(fonts):
    surf = pygame.Surface((W, H))
    surf.fill(BG_DARK)

    # Subtle background grid pattern
    for x in range(0, W, 40):
        pygame.draw.line(surf, (16, 27, 44), (x, 0), (x, H))
    for y in range(0, H, 40):
        pygame.draw.line(surf, (16, 27, 44), (0, y), (W, y))

    # Top header
    draw_panel(surf, (0, 0, W, 68), bg=(14, 24, 40), border=PANEL_BORDER, radius=0, border_w=1)
    surf.blit(fonts["h1"].render("DOUALA CRISIS COMMAND — SELECT DISTRICT", True, TEXT_MAIN), (32, 16))
    draw_top_utility_pills(surf, fonts)

    districts = [
        {
            "num": "LEVEL 1",
            "name": "Makepe / Bepanda",
            "threat": "Seasonal Heavy Rain",
            "badge_col": ACCENT_GREEN,
            "status": "COMPLETED · 81% SAVED",
            "turns": "15 Turns",
            "target": ">= 65% Rescued",
            "hazards": "Moderate rain · Low-lying central basin · 1 Clogged Drain",
            "ai_rec": "Tier 0 Greedy / Tier 1 Risk A*",
            "selected": False,
            "water_lvl": 0.40,
        },
        {
            "num": "LEVEL 2",
            "name": "Ndogpassi / Mabanda",
            "threat": "Flash Storm + Clogged Drains",
            "badge_col": ACCENT_AMBER,
            "status": "ACTIVE MISSION",
            "turns": "18 Turns",
            "target": ">= 70% Rescued",
            "hazards": "Heavy storm · 4 Clogged Drains creating rapid flash-flood pockets · 2 Clinics",
            "ai_rec": "Recommended: Tier 1 Risk A*",
            "selected": True,
            "water_lvl": 0.68,
        },
        {
            "num": "LEVEL 3",
            "name": "Bonaberi / Wouri Estuary",
            "threat": "Wouri High Tide + Extreme Storm",
            "badge_col": ACCENT_RED,
            "status": "HIGH SEVERITY",
            "turns": "20 Turns",
            "target": ">= 75% Rescued",
            "hazards": "Dual threat: rising estuary tide + torrential rain · Distant vulnerable zones",
            "ai_rec": "Recommended: Tier 2 Predictive ML",
            "selected": False,
            "water_lvl": 0.92,
        },
    ]

    card_w, card_h = 382, 430
    gap = 26
    start_x = (W - (3 * card_w + 2 * gap)) // 2
    cy = 104

    clinic_ico = load_svg("clinic.svg", (30, 30))
    drain_ico = load_svg("drain_clogged.svg", (30, 30))
    shelter_ico = load_svg("shelter.svg", (30, 30))

    for idx, d in enumerate(districts):
        x = start_x + idx * (card_w + gap)
        border = ACCENT_AMBER if d["selected"] else PANEL_BORDER
        bw = 3 if d["selected"] else 2
        draw_panel(surf, (x, cy, card_w, card_h), bg=PANEL_BG, border=border, radius=14, border_w=bw)

        # Mini stylized tactical map header preview
        map_r = pygame.Rect(x + 16, cy + 16, card_w - 32, 130)
        pygame.draw.rect(surf, (12, 34, 54), map_r, border_radius=10)
        # Simulated elevation contours / flood tint
        for gx in range(10):
            for gy in range(4):
                cell = pygame.Rect(map_r.x + 10 + gx * 33, map_r.y + 10 + gy * 28, 30, 25)
                flood_val = max(0.0, d["water_lvl"] - (gx * 0.04) + (0.15 if gy > 1 else -0.05))
                col = (24, 92, 148) if flood_val > 0.55 else ((38, 114, 96) if flood_val < 0.3 else (36, 74, 110))
                pygame.draw.rect(surf, col, cell, border_radius=4)
        surf.blit(shelter_ico, (map_r.x + 26, map_r.y + 18))
        surf.blit(clinic_ico, (map_r.x + 160, map_r.y + 62))
        surf.blit(drain_ico, (map_r.x + 268, map_r.y + 52))
        draw_pill(surf, fonts, map_r.x + 10, map_r.y + 92, d["status"], (12, 22, 36), d["badge_col"], d["badge_col"])

        # Text details
        surf.blit(fonts["small_b"].render(d["num"], True, ACCENT_CYAN), (x + 18, cy + 162))
        surf.blit(fonts["h2"].render(d["name"], True, TEXT_MAIN), (x + 18, cy + 184))
        surf.blit(fonts["body_b"].render(d["threat"], True, d["badge_col"]), (x + 18, cy + 216))

        # Key stats strip
        draw_panel(surf, (x + 18, cy + 248, card_w - 36, 44), bg=PANEL_ALT, border=PANEL_BORDER, radius=8, border_w=1)
        surf.blit(fonts["small_b"].render(f"Duration: {d['turns']}", True, TEXT_MAIN), (x + 30, cy + 262))
        surf.blit(fonts["small_b"].render(f"Goal: {d['target']}", True, ACCENT_GREEN), (x + 200, cy + 262))

        draw_wrapped(surf, fonts["small"], d["hazards"], TEXT_MUTED, x + 18, cy + 306, card_w - 36, line_h=19)

        # AI recommendation pill
        draw_panel(surf, (x + 18, cy + 372, card_w - 36, 38), bg=(22, 30, 56), border=ACCENT_PURPLE, radius=8, border_w=1)
        surf.blit(fonts["small_b"].render(d["ai_rec"], True, (216, 180, 254)), (x + 30, cy + 382))

    # Bottom Fleet / Equipped AI Status Bar + Deploy Button
    draw_panel(surf, (start_x, 560, W - 2 * start_x, 128), bg=(15, 27, 45), border=PANEL_BORDER, radius=14)
    surf.blit(fonts["small_b"].render("CURRENT TASK FORCE LOADOUT", True, TEXT_MUTED), (start_x + 24, 576))
    surf.blit(fonts["h3"].render("AI Equipped: Tier 1 — Risk-Weighted A* Planner", True, ACCENT_CYAN), (start_x + 24, 602))
    surf.blit(fonts["body"].render("Fleet: 2 Rescue Boats (Cap 4)   |   Action Points: 3 AP / turn   |   Budget: 850 Resilience Credits", True, TEXT_MAIN), (start_x + 24, 636))

    draw_button(surf, fonts, (W - start_x - 510, 594, 195, 58), "OPEN AI LAB", bg=(34, 24, 58), border=ACCENT_PURPLE, text_col=(233, 213, 255), font_key="body_b")
    draw_button(surf, fonts, (W - start_x - 295, 594, 270, 58), "DEPLOY LEVEL 2 ->", bg=ACCENT_ORANGE, border=(253, 186, 116), text_col=(255, 255, 255), font_key="h3")

    pygame.image.save(surf, str(OUT_DIR / "02_district_briefing.png"))


# ---------------------------------------------------------------------------
# 3. GAMEPLAY TACTICAL MAP & EXPLAINABLE AI HUD (S2)
# ---------------------------------------------------------------------------
def draw_dashed_line(surf, color, p1, p2, width=3, dash=8, gap=6):
    dx, dy = p2[0] - p1[0], p2[1] - p1[1]
    dist = math.hypot(dx, dy)
    if dist < 1:
        return
    steps = int(dist / (dash + gap)) + 1
    ux, uy = dx / dist, dy / dist
    for i in range(steps):
        s = i * (dash + gap)
        e = min(dist, s + dash)
        if s >= dist:
            break
        pygame.draw.line(surf, color, (p1[0] + ux * s, p1[1] + uy * s), (p1[0] + ux * e, p1[1] + uy * e), width)


def render_gameplay_hud(fonts):
    surf = pygame.Surface((W, H))
    surf.fill(BG_DARK)

    # Top HUD bar (58px)
    draw_panel(surf, (0, 0, W, 58), bg=(14, 24, 40), border=PANEL_BORDER, radius=0, border_w=1)
    surf.blit(fonts["h3"].render("NDOGPASSI / MABANDA · LEVEL 2", True, TEXT_MAIN), (20, 10))
    surf.blit(fonts["tiny"].render("HEAVY RAIN  ·  2 CLOGGED DRAINS  ·  TARGET >= 70%", True, ACCENT_AMBER), (20, 34))

    draw_pill(surf, fonts, 355, 15, "TURN 7 / 18", (24, 42, 68), TEXT_MAIN, PANEL_BORDER)
    draw_pill(surf, fonts, 480, 15, "SAVED: 14 / 24 (58%)", (16, 56, 42), ACCENT_GREEN, ACCENT_GREEN)
    draw_pill(surf, fonts, 678, 15, "CREDITS: 950 CR", (58, 40, 14), ACCENT_AMBER, ACCENT_AMBER)
    draw_pill(surf, fonts, 845, 15, "AP: 2 / 3", (22, 48, 72), ACCENT_CYAN, ACCENT_CYAN)
    draw_top_utility_pills(surf, fonts)

    # 12x12 Tactical Grid (left area)
    COLS, ROWS = 12, 12
    TILE = 50
    gx0, gy0 = 24, 72
    grid_w, grid_h = COLS * TILE, ROWS * TILE

    draw_panel(surf, (gx0 - 6, gy0 - 6, grid_w + 12, grid_h + 12), bg=(8, 16, 28), border=PANEL_BORDER, radius=10)

    # Load cohesive SVG vector tile & entity library
    sp_urban = load_svg("tile_urban.svg", (TILE, TILE))
    sp_high = load_svg("tile_highground.svg", (TILE, TILE))
    sp_park = load_svg("tile_park.svg", (TILE, TILE))
    sp_road_h = load_svg("tile_road_h.svg", (TILE, TILE))
    sp_road_v = load_svg("tile_road_v.svg", (TILE, TILE))
    sp_road_x = load_svg("tile_road_cross.svg", (TILE, TILE))
    sp_shore = load_svg("tile_shoreline.svg", (TILE, TILE))
    sp_estuary = load_svg("tile_estuary.svg", (TILE, TILE))

    sp_boat = load_svg("boat.svg", (44, 44))
    sp_dike = load_svg("dike.svg", (44, 44))
    sp_drain_c = load_svg("drain_clogged.svg", (42, 42))
    sp_drain_ok = load_svg("drain_clear.svg", (42, 42))
    sp_shelter = load_svg("shelter.svg", (46, 46))
    sp_clinic = load_svg("clinic.svg", (44, 44))
    sp_house_a = load_svg("house_terracotta.svg", (44, 44))
    sp_house_b = load_svg("house_zinc.svg", (44, 44))
    sp_cit = load_svg("citizen_marker.svg", (22, 22))

    # Realistic cohesive Douala District layout (Ndogpassi / Mabanda)
    high_ground = {(c, r) for r in (0, 1) for c in range(COLS) if c != 5}
    parks = {(0, 2), (1, 2), (10, 2), (11, 2), (0, 5), (0, 6), (11, 4), (11, 5), (1, 9), (11, 8)}
    shelters = {(1, 1), (10, 1)}
    clinics = {(5, 6), (9, 8)}
    houses_terra = {(3, 4), (4, 7), (7, 5), (8, 9), (2, 8), (10, 6)}
    houses_zinc = {(2, 2), (7, 2), (8, 4), (3, 7), (6, 9), (10, 4)}
    clogged_drains = {(6, 6), (8, 7)}
    clear_drains = {(3, 5)}
    dikes = {(4, 6), (5, 5)}
    residents = {(5, 6): 4, (3, 4): 2, (8, 9): 3, (2, 8): 3, (10, 6): 2, (7, 5): 2}

    # Precompute cohesive flood depth & Tier 2 ML predicted risk T+3
    for r in range(ROWS):
        for c in range(COLS):
            tx, ty = gx0 + c * TILE, gy0 + r * TILE

            # 1. Cohesive Base Terrain SVG
            if r == 11:
                surf.blit(sp_estuary, (tx, ty))
                water = 1.0
            elif r == 10:
                surf.blit(sp_shore, (tx, ty))
                water = 0.95
            elif c == 5 and r == 3:
                surf.blit(sp_road_x, (tx, ty))
                water = 0.08
            elif r == 3:
                surf.blit(sp_road_h, (tx, ty))
                water = 0.08
            elif c == 5 and r < 10:
                surf.blit(sp_road_v, (tx, ty))
                water = max(0.0, min(0.85, (r - 4) * 0.14 + (0.20 if r == 6 else 0.0)))
            elif (c, r) in high_ground:
                surf.blit(sp_high, (tx, ty))
                water = 0.0
            elif (c, r) in parks:
                surf.blit(sp_park, (tx, ty))
                water = max(0.0, min(0.75, (r - 5) * 0.14))
            else:
                surf.blit(sp_urban, (tx, ty))
                # Realistic low-lying flood basin near south & clogged drains
                dist_drain1 = math.hypot(c - 6, r - 6)
                dist_drain2 = math.hypot(c - 8, r - 7)
                pocket = max(0.0, 0.42 - dist_drain1 * 0.18) + max(0.0, 0.36 - dist_drain2 * 0.18)
                water = max(0.0, min(0.92, (r - 5) * 0.14 + pocket))

            if (c, r) in shelters or (c, r) in high_ground:
                water = 0.0
            if (c, r) in dikes:
                water = min(water, 0.15)

            # 2. Translucent stylized floodwater overlay + wave ripples
            if water > 0.18 and r < 10:
                ov = pygame.Surface((TILE, TILE), pygame.SRCALPHA)
                if water >= 0.68:
                    ov.fill((8, 92, 148, 165))
                    pygame.draw.arc(ov, (125, 211, 252, 120), (6, 12, 22, 10), 0.2, 2.9, 2)
                    pygame.draw.arc(ov, (125, 211, 252, 110), (22, 30, 22, 10), 0.2, 2.9, 2)
                elif water >= 0.40:
                    ov.fill((14, 128, 186, 120))
                    pygame.draw.arc(ov, (186, 230, 253, 100), (10, 20, 24, 10), 0.2, 2.9, 2)
                else:
                    ov.fill((56, 189, 248, 65))
                surf.blit(ov, (tx, ty))

            # 3. Tier 2 ML Predictive Heatmap (T+3 risk >= 75%) — crisp hatched warning tint
            risk_t3 = 0.0
            if r < 10 and (c, r) not in shelters and (c, r) not in high_ground:
                if abs(c - 6) <= 1 and abs(r - 6) <= 1 and (c, r) != (4, 6):
                    risk_t3 = 0.89
                elif abs(c - 8) <= 1 and abs(r - 7) <= 1:
                    risk_t3 = 0.82
                elif r == 9 and 2 <= c <= 9:
                    risk_t3 = 0.76
            if risk_t3 >= 0.75:
                hm = pygame.Surface((TILE, TILE), pygame.SRCALPHA)
                high_r = risk_t3 >= 0.85
                fill_c = (239, 68, 68, 62) if high_r else (245, 158, 11, 48)
                line_c = (248, 113, 113, 165) if high_r else (251, 191, 36, 145)
                hm.fill(fill_c)
                # Subtle diagonal hazard stripes
                for offset in range(-TILE, TILE, 14):
                    pygame.draw.line(hm, (*line_c[:3], 55), (offset, TILE), (offset + TILE, 0), 2)
                pygame.draw.rect(hm, line_c, (1, 1, TILE - 2, TILE - 2), width=2)
                surf.blit(hm, (tx, ty))

            # Subtle grid hairline
            pygame.draw.rect(surf, (15, 23, 42, 90), (tx, ty, TILE, TILE), width=1)

            # 4. Structures & Landmarks
            if (c, r) in shelters:
                surf.blit(sp_shelter, (tx + 2, ty + 2))
            elif (c, r) in clinics:
                surf.blit(sp_clinic, (tx + 3, ty + 3))
            elif (c, r) in houses_terra:
                surf.blit(sp_house_a, (tx + 3, ty + 3))
            elif (c, r) in houses_zinc:
                surf.blit(sp_house_b, (tx + 3, ty + 3))

            if (c, r) in dikes:
                surf.blit(sp_dike, (tx + 3, ty + 3))
            if (c, r) in clogged_drains:
                surf.blit(sp_drain_c, (tx + 4, ty + 4))
            if (c, r) in clear_drains:
                surf.blit(sp_drain_ok, (tx + 4, ty + 4))

            # 5. Residents badge (high-contrast SVG marker + pill)
            if (c, r) in residents:
                cnt = residents[(c, r)]
                surf.blit(sp_cit, (tx + 2, ty + 25))
                badge = pygame.Rect(tx + 23, ty + 28, 24, 18)
                pygame.draw.rect(surf, (15, 23, 42), badge, border_radius=6)
                pygame.draw.rect(surf, ACCENT_AMBER if (c, r) in clinics else TEXT_MAIN, badge, width=1, border_radius=6)
                surf.blit(fonts["tiny"].render(f"x{cnt}", True, ACCENT_AMBER if (c, r) in clinics else TEXT_MAIN), (tx + 28, ty + 30))

    # Highlight selected tile (Drain at 6,6 ready to clear!)
    sel_rect = pygame.Rect(gx0 + 6 * TILE, gy0 + 6 * TILE, TILE, TILE)
    pygame.draw.rect(surf, ACCENT_CYAN, sel_rect, width=3)

    # AI Planned Paths (Boat #1 -> Clinic (5,6), Boat #2 -> Shelter (1,1))
    def center(c, r):
        return (gx0 + c * TILE + TILE // 2, gy0 + r * TILE + TILE // 2)

    def draw_target_brackets(c, r, color):
        x, y = gx0 + c * TILE + 2, gy0 + r * TILE + 2
        s = TILE - 4
        b = 11
        for (px, py, dx, dy) in [
            (x, y, b, 0), (x, y, 0, b),
            (x + s, y, -b, 0), (x + s, y, 0, b),
            (x, y + s, b, 0), (x, y + s, 0, -b),
            (x + s, y + s, -b, 0), (x + s, y + s, 0, -b),
        ]:
            pygame.draw.line(surf, color, (px, py), (px + dx, py + dy), 3)

    path1 = [(3, 6), (4, 6), (5, 6)]
    for i in range(len(path1) - 1):
        draw_dashed_line(surf, ACCENT_AMBER, center(*path1[i]), center(*path1[i + 1]), width=4)
    draw_target_brackets(5, 6, ACCENT_AMBER)

    path2 = [(2, 4), (2, 3), (2, 2), (1, 2), (1, 1)]
    for i in range(len(path2) - 1):
        draw_dashed_line(surf, ACCENT_CYAN, center(*path2[i]), center(*path2[i + 1]), width=4)
    draw_target_brackets(1, 1, ACCENT_CYAN)

    # Boats (oriented toward their planned movement!)
    boat_east = pygame.transform.rotate(sp_boat, -90)
    b1_x, b1_y = gx0 + 3 * TILE + 3, gy0 + 6 * TILE + 3
    surf.blit(boat_east, (b1_x, b1_y))
    draw_pill(surf, fonts, b1_x - 4, b1_y - 20, "#1 · 0/4", (15, 23, 42), ACCENT_AMBER, ACCENT_AMBER)

    b2_x, b2_y = gx0 + 2 * TILE + 3, gy0 + 4 * TILE + 3
    surf.blit(sp_boat, (b2_x, b2_y))
    draw_pill(surf, fonts, b2_x - 4, b2_y - 20, "#2 · 3/4", (15, 23, 42), ACCENT_CYAN, ACCENT_CYAN)

    # Bottom mini legend under map
    leg_y = gy0 + grid_h + 16
    surf.blit(fonts["small"].render("WOURI WATERFRONT (SOUTH) · RED/AMBER = ML RISK (T+3) · DASHED = AI ROUTES", True, TEXT_MUTED), (gx0, leg_y))

    # ------------------------------------------------------------------
    # RIGHT SIDEBAR (X = 650 .. 1258) — EXPLAINABLE AI + ACTIONS
    # ------------------------------------------------------------------
    rx = 650
    rw = W - rx - 20

    # 1. Active AI Model Card
    draw_panel(surf, (rx, 74, rw, 78), bg=(22, 24, 48), border=ACCENT_PURPLE, radius=12)
    draw_pill(surf, fonts, rx + 14, 84, "ACTIVE AI: TIER 2", (59, 28, 92), (233, 213, 255), ACCENT_PURPLE)
    surf.blit(fonts["h3"].render("Predictive ML + Multi-Agent Coordinator", True, TEXT_MAIN), (rx + 185, 86))
    surf.blit(fonts["small"].render("Model: RandomForest T+3 Risk Predictor + Deconflicted Risk-A* Planner", True, TEXT_MUTED), (rx + 14, 122))

    # 2. Explainable AI Panel ("WHY THIS PLAN?" — S2!)
    draw_panel(surf, (rx, 164, rw, 250), bg=PANEL_BG, border=PANEL_BORDER, radius=12)
    surf.blit(fonts["small_b"].render("AI DECISION EXPLAINER (WHY THIS PLAN? — S2)", True, ACCENT_CYAN), (rx + 16, 176))

    # Boat #1 explanation card
    draw_panel(surf, (rx + 14, 204, rw - 28, 72), bg=PANEL_ALT, border=ACCENT_AMBER, radius=8, border_w=1)
    surf.blit(fonts["body_b"].render("Boat #1  ->  Clinic (5, 6)   [Urgency Score: 94 / 100]", True, ACCENT_AMBER), (rx + 26, 212))
    draw_wrapped(
        surf,
        fonts["small"],
        "Reason: 4 vulnerable residents (+800 CR). ML predicts 89% flood risk in T+3 due to clogged drain at (6,6). Safe 2-tile A* route avoids deep water.",
        TEXT_MAIN,
        rx + 26,
        234,
        rw - 52,
        line_h=17,
    )

    # Boat #2 explanation card
    draw_panel(surf, (rx + 14, 286, rw - 28, 56), bg=PANEL_ALT, border=ACCENT_CYAN, radius=8, border_w=1)
    surf.blit(fonts["body_b"].render("Boat #2  ->  North Shelter (1, 1)   [Returning 3/4]", True, ACCENT_CYAN), (rx + 26, 294))
    surf.blit(fonts["small"].render("Reason: Drop off 3 passengers (+300 CR) before redeploying to East sector.", True, TEXT_MAIN), (rx + 26, 316))

    # AI Field Advisory (Dike/Drain hint)
    draw_panel(surf, (rx + 14, 352, rw - 28, 50), bg=(16, 44, 42), border=ACCENT_TEAL, radius=8, border_w=1)
    surf.blit(fonts["small_b"].render("AI Field Tip: Clear clogged drain at (6, 6) [selected] to cut Clinic flood risk by -38%.", True, (153, 246, 228)), (rx + 26, 368))

    # 3. Map Overlay Toggles (0 AP)
    draw_panel(surf, (rx, 426, rw, 52), bg=PANEL_BG, border=PANEL_BORDER, radius=10)
    surf.blit(fonts["small_b"].render("LAYERS (0 AP):", True, TEXT_MUTED), (rx + 14, 444))
    draw_pill(surf, fonts, rx + 125, 438, "[x] ML Risk T+3", (58, 24, 34), (252, 165, 165), ACCENT_RED)
    draw_pill(surf, fonts, rx + 272, 438, "[x] AI Paths", (20, 48, 68), ACCENT_CYAN, ACCENT_CYAN)
    draw_pill(surf, fonts, rx + 390, 438, "[ ] Elevation", PANEL_ALT, TEXT_MUTED, PANEL_BORDER)

    # 4. Player Field Actions (3 Buttons)
    draw_panel(surf, (rx, 490, rw, 134), bg=PANEL_BG, border=PANEL_BORDER, radius=12)
    surf.blit(fonts["small_b"].render("PLAYER FIELD ACTIONS  (2 / 3 AP REMAINING)", True, TEXT_MAIN), (rx + 16, 502))

    abw = (rw - 48) // 3
    draw_button(surf, fonts, (rx + 14, 532, abw, 76), "1. SANDBAG DIKE", bg=PANEL_ALT, border=PANEL_BORDER, subtext="1 AP · Slows water", font_key="small_b")
    draw_button(surf, fonts, (rx + 24 + abw, 532, abw, 76), "2. CLEAR DRAIN", bg=(16, 64, 78), border=ACCENT_CYAN, text_col=(224, 242, 254), subtext="1 AP · ACTIVE TOOL", font_key="small_b")
    draw_button(surf, fonts, (rx + 34 + 2 * abw, 532, abw, 76), "3. OVERRIDE BOAT", bg=PANEL_ALT, border=PANEL_BORDER, subtext="1 AP · Redirect AI", font_key="small_b")

    # 5. Execute Turn CTA
    draw_button(surf, fonts, (rx, 636, rw, 62), "EXECUTE AI PLAN & NEXT TURN   [SPACE]", bg=ACCENT_ORANGE, border=(253, 186, 116), text_col=(255, 255, 255), font_key="h3")

    pygame.image.save(surf, str(OUT_DIR / "03_gameplay_hud.png"))


# ---------------------------------------------------------------------------
# 4. AI LAB & UPGRADE SHOP (BETWEEN LEVELS)
# ---------------------------------------------------------------------------
def render_ai_lab_shop(fonts):
    surf = pygame.Surface((W, H))
    surf.fill(BG_DARK)

    draw_panel(surf, (0, 0, W, 68), bg=(14, 24, 40), border=PANEL_BORDER, radius=0, border_w=1)
    surf.blit(fonts["h1"].render("CRISIS CENTER — AI LAB & FLEET UPGRADES", True, TEXT_MAIN), (32, 16))
    draw_pill(surf, fonts, 740, 20, "BUDGET: 1,450 CREDITS", (58, 40, 14), ACCENT_AMBER, ACCENT_AMBER)
    draw_top_utility_pills(surf, fonts)

    # Left Column: AI Model Progression Track
    lx, ly, lw = 32, 92, 740
    surf.blit(fonts["h2"].render("AI MODEL PROGRESSION (PILOT & PREDICTION ENGINE)", True, ACCENT_CYAN), (lx, ly))

    models = [
        {
            "tier": "TIER 0 · BASELINE",
            "name": "Greedy Nearest-Target Model",
            "status": "OWNED",
            "col": TEXT_MUTED,
            "border": PANEL_BORDER,
            "desc": "Always sends boats to the closest resident group. Ignores flood propagation, deep water currents, and multi-boat overlap.",
            "stats": "Avg Benchmark Survival: 51%   |   Explainability: Basic distance only",
            "btn": ("EQUIPPED (FALLBACK)", PANEL_ALT, PANEL_BORDER, TEXT_MUTED),
        },
        {
            "tier": "TIER 1 · PLANNING AI",
            "name": "Risk-Weighted A* Planner",
            "status": "UNLOCKED · EQUIPPED",
            "col": ACCENT_CYAN,
            "border": ACCENT_CYAN,
            "desc": "Computes safe A* routes avoiding deep currents and ranks targets by (residents x vulnerability / estimated turns until submersion).",
            "stats": "Avg Benchmark Survival: 72% (+21%)   |   Explainability: Urgency & route reasons",
            "btn": ("CURRENTLY EQUIPPED", (14, 52, 70), ACCENT_CYAN, ACCENT_CYAN),
        },
        {
            "tier": "TIER 2 · PREDICTIVE ML + MULTI-AGENT",
            "name": "WouriML T+3 Forecaster + Coordinator",
            "status": "AVAILABLE · 1,200 CR",
            "col": ACCENT_PURPLE,
            "border": ACCENT_AMBER,
            "desc": "Uses a scikit-learn flood predictor trained on Douala hydro-sims to display a T+3 risk heatmap, deconflicts multiple boats, and recommends dike/drain actions.",
            "stats": "Avg Benchmark Survival: 86% (+35%)   |   Explainability: Heatmap + Factor breakdown",
            "btn": ("UNLOCK & EQUIP — 1,200 CR", ACCENT_ORANGE, (253, 186, 116), (255, 255, 255)),
        },
    ]

    my = ly + 38
    for m in models:
        mh = 152
        draw_panel(surf, (lx, my, lw, mh), bg=PANEL_BG, border=m["border"], radius=12, border_w=2)
        draw_pill(surf, fonts, lx + 16, my + 14, m["tier"], (20, 32, 54), m["col"], m["col"])
        draw_pill(surf, fonts, lx + lw - 210, my + 14, m["status"], (20, 32, 54), m["col"])
        surf.blit(fonts["h3"].render(m["name"], True, TEXT_MAIN), (lx + 16, my + 50))
        draw_wrapped(surf, fonts["small"], m["desc"], TEXT_MUTED, lx + 16, my + 78, lw - 255, line_h=18)
        surf.blit(fonts["tiny"].render(m["stats"], True, ACCENT_GREEN if "86%" in m["stats"] else TEXT_DIM), (lx + 16, my + 126))
        b_txt, b_bg, b_bd, b_fg = m["btn"]
        draw_button(surf, fonts, (lx + lw - 230, my + 72, 212, 48), b_txt, bg=b_bg, border=b_bd, text_col=b_fg, font_key="small_b")
        my += mh + 16

    # Right Column: Fleet & Field Ops Upgrades
    rx, rw = 796, W - 796 - 32
    surf.blit(fonts["h2"].render("FLEET & FIELD OPS", True, ACCENT_AMBER), (rx, ly))

    boat_ico = load_svg("boat.svg", (44, 44))
    dike_ico = load_svg("dike.svg", (44, 44))
    cap_ico = load_svg("shelter.svg", (44, 44))

    upgrades = [
        ("Deploy +1 Rescue Boat", "Fleet: 1 -> 2 Boats", "Doubles evacuation throughput; pairs with Tier 2 Multi-Agent AI.", "500 CR", boat_ico, True),
        ("Upgrade Boat Capacity +2", "Seats: 4 -> 6 / Boat", "Evacuate an entire clinic in a single rescue trip.", "400 CR", cap_ico, True),
        ("Field Response Crew (+1 AP)", "Actions: 3 -> 4 AP / Turn", "Build more dikes and clear more clogged drains every turn.", "500 CR", dike_ico, True),
    ]

    uy = ly + 38
    for title, prog, desc, cost, ico, affordable in upgrades:
        uh = 152
        draw_panel(surf, (rx, uy, rw, uh), bg=PANEL_BG, border=PANEL_BORDER, radius=12)
        surf.blit(ico, (rx + 16, uy + 18))
        surf.blit(fonts["h3"].render(title, True, TEXT_MAIN), (rx + 70, uy + 16))
        surf.blit(fonts["small_b"].render(prog, True, ACCENT_TEAL), (rx + 70, uy + 42))
        draw_wrapped(surf, fonts["small"], desc, TEXT_MUTED, rx + 16, uy + 72, rw - 32, line_h=18)
        draw_button(surf, fonts, (rx + 16, uy + 108, rw - 32, 34), f"PURCHASE  ({cost})", bg=(24, 52, 74) if affordable else PANEL_ALT, border=ACCENT_CYAN if affordable else PANEL_BORDER, text_col=TEXT_MAIN, font_key="small_b")
        uy += uh + 16

    # Bottom Navigation Bar
    draw_panel(surf, (32, H - 76, W - 64, 58), bg=(14, 24, 40), border=PANEL_BORDER, radius=12)
    draw_button(surf, fonts, (46, H - 67, 190, 40), "<- DISTRICT SELECT", bg=PANEL_ALT, border=PANEL_BORDER, font_key="small_b")
    surf.blit(fonts["body"].render("Next Mission: Level 3 — Bonaberi / Wouri Estuary (High Tide + Extreme Storm)", True, TEXT_MAIN), (260, H - 56))
    draw_button(surf, fonts, (W - 280, H - 67, 234, 40), "DEPLOY LEVEL 3 ->", bg=ACCENT_GREEN, border=(134, 239, 172), text_col=BG_DARK, font_key="body_b")

    pygame.image.save(surf, str(OUT_DIR / "04_ai_lab_shop.png"))


# ---------------------------------------------------------------------------
# 5. MISSION RESULTS & M3 AI BENCHMARK SCREEN
# ---------------------------------------------------------------------------
def render_results_benchmark(fonts):
    surf = pygame.Surface((W, H))
    surf.fill(BG_DARK)

    # Top Victory Banner
    draw_panel(surf, (0, 0, W, 92), bg=(14, 44, 38), border=ACCENT_GREEN, radius=0, border_w=2)
    draw_pill(surf, fonts, 32, 16, "MISSION ACCOMPLISHED", (20, 83, 45), (187, 247, 208), ACCENT_GREEN)
    surf.blit(fonts["h1"].render("NDOGPASSI / MABANDA SECURED — 83.3% SURVIVAL", True, TEXT_MAIN), (32, 46))
    draw_top_utility_pills(surf, fonts)

    # Left Panel: Mission Score Breakdown
    lx, ly, lw, lh = 32, 114, 470, 506
    draw_panel(surf, (lx, ly, lw, lh), bg=PANEL_BG, border=PANEL_BORDER, radius=14)
    surf.blit(fonts["h2"].render("OPERATION DEBRIEF", True, ACCENT_AMBER), (lx + 22, ly + 20))

    rows = [
        ("Residents Rescued", "20 / 24 (83.3%)", ACCENT_GREEN),
        ("Target Survival Threshold", ">= 70.0%  (PASSED)", ACCENT_TEAL),
        ("Standard Evacuations (16 x 100)", "+1,600 CR", TEXT_MAIN),
        ("Clinic Vulnerable Evacuations (4 x 200)", "+800 CR", ACCENT_AMBER),
        ("District Completion Bonus", "+300 CR", ACCENT_CYAN),
        ("Clogged Drains Cleared", "3 Drains", TEXT_MUTED),
        ("Sandbag Dikes Placed", "4 Dikes", TEXT_MUTED),
        ("Manual Overrides Used", "2 Overrides", TEXT_MUTED),
    ]
    ry = ly + 66
    for label, val, col in rows:
        pygame.draw.line(surf, (30, 48, 72), (lx + 22, ry + 34), (lx + lw - 22, ry + 34))
        surf.blit(fonts["body"].render(label, True, TEXT_MUTED), (lx + 22, ry + 6))
        tv = fonts["body_b"].render(val, True, col)
        surf.blit(tv, (lx + lw - 22 - tv.get_width(), ry + 6))
        ry += 44

    draw_panel(surf, (lx + 22, ly + lh - 78, lw - 44, 58), bg=(46, 32, 12), border=ACCENT_AMBER, radius=10)
    surf.blit(fonts["h3"].render("TOTAL CREDITS EARNED", True, ACCENT_AMBER), (lx + 38, ly + lh - 61))
    tc = fonts["h2"].render("+2,700 CR", True, (254, 240, 138))
    surf.blit(tc, (lx + lw - 38 - tc.get_width(), ly + lh - 64))

    # Right Panel: Automated M3 AI Evaluation Chart
    rx, rw = 526, W - 526 - 32
    draw_panel(surf, (rx, ly, rw, lh), bg=PANEL_BG, border=ACCENT_PURPLE, radius=14)
    draw_pill(surf, fonts, rx + 22, ly + 18, "M3 EVALUATION · 20 SEEDS x 3 DOUALA MAPS", (46, 22, 74), (233, 213, 255), ACCENT_PURPLE)
    surf.blit(fonts["h2"].render("AI vs BASELINE BENCHMARK (AUTONOMOUS RUNS)", True, TEXT_MAIN), (rx + 22, ly + 56))
    surf.blit(fonts["small"].render("Metric: Average % of Douala residents evacuated before flood ends (no human overrides).", True, TEXT_MUTED), (rx + 22, ly + 88))

    # Bar Chart
    bars = [
        ("Random Baseline", 28.4, (148, 163, 184), "No pathfinding / random moves"),
        ("Tier 0: Greedy Baseline", 51.2, ACCENT_AMBER, "Nearest group only; trapped by rising water"),
        ("Tier 1: Risk-Weighted A*", 72.6, ACCENT_CYAN, "+21.4 pts vs Greedy; prioritizes endangered zones"),
        ("Tier 2: Predictive ML + Multi-Agent", 86.1, ACCENT_GREEN, "+34.9 pts vs Greedy; anticipates T+3 tide & drains"),
    ]

    by = ly + 122
    bar_max_w = rw - 110
    for name, pct, col, note in bars:
        surf.blit(fonts["body_b"].render(name, True, TEXT_MAIN), (rx + 24, by))
        ptxt = fonts["body_b"].render(f"{pct:.1f}%", True, col)
        surf.blit(ptxt, (rx + rw - 24 - ptxt.get_width(), by))

        # Track
        track = pygame.Rect(rx + 24, by + 24, bar_max_w + 62, 20)
        pygame.draw.rect(surf, (22, 34, 54), track, border_radius=6)
        fill_w = int((bar_max_w + 62) * (pct / 100.0))
        pygame.draw.rect(surf, col, (track.x, track.y, fill_w, track.h), border_radius=6)
        surf.blit(fonts["small"].render(note, True, TEXT_MUTED), (rx + 24, by + 48))
        by += 74

    # Key reflection callout
    draw_panel(surf, (rx + 22, ly + lh - 64, rw - 44, 46), bg=(16, 44, 42), border=ACCENT_TEAL, radius=8)
    surf.blit(fonts["small_b"].render("Key Finding: Anticipating T+3 flood risk & deconflicting boats cuts losses by >65% on Level 3.", True, (153, 246, 228)), (rx + 36, ly + lh - 50))

    # Bottom action bar
    draw_button(surf, fonts, (32, H - 72, 220, 50), "RETRY DISTRICT", bg=PANEL_ALT, border=PANEL_BORDER, font_key="body_b")
    draw_button(surf, fonts, (272, H - 72, 300, 50), "OPEN AI LAB (SPEND CREDITS)", bg=(46, 26, 78), border=ACCENT_PURPLE, text_col=(233, 213, 255), font_key="body_b")
    draw_button(surf, fonts, (W - 332, H - 72, 300, 50), "NEXT DISTRICT: BONABERI ->", bg=ACCENT_ORANGE, border=(253, 186, 116), text_col=(255, 255, 255), font_key="h3")

    pygame.image.save(surf, str(OUT_DIR / "05_results_benchmark.png"))


def main():
    pygame.init()
    pygame.display.set_mode((1, 1))
    fonts = init_fonts()
    render_main_menu(fonts)
    render_district_briefing(fonts)
    render_gameplay_hud(fonts)
    render_ai_lab_shop(fonts)
    render_results_benchmark(fonts)
    pygame.quit()
    print("Rendered 5 UI previews in:", OUT_DIR)


if __name__ == "__main__":
    main()
