"""Generate crisp backup gameplay screenshots, benchmark chart, and the 8-slide
16:9 PowerPoint presentation for Wouri Shield (Team Gradient Ascent).

Output:
  - docs/screenshots/01_menu.png
  - docs/screenshots/02_districts.png
  - docs/screenshots/03_gameplay_ml.png
  - docs/screenshots/04_ai_lab.png
  - docs/screenshots/05_eval.png
  - docs/screenshots/benchmark_chart.png
  - docs/Wouri_Shield_Presentation.pptx
"""

from __future__ import annotations

import json
import os
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

import pygame
from PIL import Image, ImageDraw, ImageFont
from pptx import Presentation
from pptx.dml.color import RGBColor
from pptx.enum.shapes import MSO_SHAPE
from pptx.enum.text import MSO_ANCHOR, PP_ALIGN
from pptx.util import Inches, Pt

DOCS_DIR = ROOT / "docs"
SHOTS_DIR = DOCS_DIR / "screenshots"
SHOTS_DIR.mkdir(parents=True, exist_ok=True)
PPTX_OUT = DOCS_DIR / "Wouri_Shield_Presentation.pptx"

# Palette matching Wouri Shield UI
C_BG = RGBColor(11, 19, 32)
C_PANEL = RGBColor(18, 30, 48)
C_PANEL_ALT = RGBColor(24, 39, 63)
C_BORDER = RGBColor(46, 74, 108)
C_TEXT = RGBColor(241, 245, 249)
C_MUTED = RGBColor(148, 163, 184)
C_DIM = RGBColor(100, 116, 139)

C_CYAN = RGBColor(34, 211, 238)
C_AMBER = RGBColor(245, 158, 11)
C_ORANGE = RGBColor(234, 88, 12)
C_PURPLE = RGBColor(168, 85, 247)
C_GREEN = RGBColor(34, 197, 94)
C_RED = RGBColor(239, 68, 68)
C_TEAL = RGBColor(20, 184, 166)


def capture_game_screenshots() -> None:
    """Render live 1280x720 screenshots of all 5 screens directly from WouriShieldApp."""
    os.environ["SDL_VIDEODRIVER"] = "dummy"
    os.environ["SDL_AUDIODRIVER"] = "dummy"

    from wouri_shield.ui.app import WouriShieldApp

    app = WouriShieldApp(headless=True)
    app.campaign.language = "en"

    # 1. Main Menu
    app.mode = "menu"
    for _ in range(4):
        app.render_frame()
    pygame.image.save(app.screen, str(SHOTS_DIR / "01_menu.png"))

    # 2. District Select (with real 16x11 mini-maps)
    app.mode = "districts"
    for _ in range(3):
        app.render_frame()
    pygame.image.save(app.screen, str(SHOTS_DIR / "02_districts.png"))

    # 3. Live Gameplay — Ndogpassi / Mabanda with Tier 2 ML unlocked, 2 boats, T+3 heatmap & hover card
    app.campaign.credits = 1800
    app.campaign.unlocked_ai_tiers = [0, 1, 2]
    app.campaign.equipped_ai_tier = 2
    app.campaign.extra_boats = 1
    app.start_level(2)
    app.auto_paused = True
    app.show_ml_heatmap = True
    app.show_ai_paths = True
    # Advance 2 turns so water, wakes & ML T+3 heatmap look rich and dynamic
    for _ in range(2):
        app._execute_turn()
    app.toast_until = 0.0
    # Position virtual mouse over the vulnerable clinic at (6, 6) so the hover object card shows cleanly
    cx = app.GRID_X0 + 6 * app.TILE_SIZE + app.TILE_SIZE // 2
    cy = app.GRID_Y0 + 6 * app.TILE_SIZE + app.TILE_SIZE // 2
    app._mouse_canvas_pos = lambda _p=None: (cx, cy)
    for _ in range(4):
        app.render_frame()
    pygame.image.save(app.screen, str(SHOTS_DIR / "03_gameplay_ml.png"))

    # 4. AI Lab
    app._mouse_canvas_pos = lambda _p=None: (10, 10)
    app.mode = "shop"
    for _ in range(3):
        app.render_frame()
    pygame.image.save(app.screen, str(SHOTS_DIR / "04_ai_lab.png"))

    # 5. Evaluation Screen
    app.mode = "results"
    for _ in range(3):
        app.render_frame()
    pygame.image.save(app.screen, str(SHOTS_DIR / "05_eval.png"))

    pygame.quit()
    print(f"Captured 5 live 1280x720 screenshots in {SHOTS_DIR}")


def render_benchmark_chart() -> Path:
    """Render a crisp 2x supersampled benchmark comparison chart PNG."""
    with open(ROOT / "wouri_shield" / "eval" / "benchmark_results.json", "r", encoding="utf-8") as f:
        data = json.load(f)

    W, H = 960, 540
    S = 2
    img = Image.new("RGB", (W * S, H * S), (15, 25, 42))
    d = ImageDraw.Draw(img)

    def lf(sz: int, bold: bool = False):
        cands = (
            ["C:/Windows/Fonts/segoeuib.ttf", "C:/Windows/Fonts/arialbd.ttf"]
            if bold
            else ["C:/Windows/Fonts/segoeui.ttf", "C:/Windows/Fonts/arial.ttf"]
        )
        for p in cands:
            if Path(p).exists():
                return ImageFont.truetype(p, sz * S)
        return ImageFont.load_default()

    f_title = lf(19, True)
    f_sub = lf(13, False)
    f_lbl = lf(13, True)
    f_val = lf(12, True)
    f_axis = lf(12, False)

    # Card frame
    d.rounded_rectangle([8 * S, 8 * S, (W - 8) * S, (H - 8) * S], radius=14 * S, fill=(18, 30, 48), outline=(46, 74, 108), width=2 * S)
    d.text((28 * S, 20 * S), "AUTONOMOUS BENCHMARK (36 EPISODES PER MODEL · 0 HUMAN ACTIONS)", fill=(241, 245, 249), font=f_title)
    d.text((28 * S, 47 * S), "12 unseen storm seeds x 3 Douala districts | 2 boats | Water-only >=18% | Lethal >=85%", fill=(148, 163, 184), font=f_sub)

    # Legend
    legend = [
        ("Avg Survival %", (34, 211, 238)),
        ("Lvl 2 Ndogpassi %", (245, 158, 11)),
        ("Mission Win Rate %", (168, 85, 247)),
    ]
    lx = 28 * S
    ly = 76 * S
    for name, col in legend:
        d.rounded_rectangle([lx, ly + 2 * S, lx + 16 * S, ly + 16 * S], radius=4 * S, fill=col)
        d.text((lx + 24 * S, ly), name, fill=(226, 232, 240), font=f_lbl)
        bbox = d.textbbox((0, 0), name, font=f_lbl)
        lx += (bbox[2] - bbox[0]) + 54 * S

    # Plot region
    px0, py0, px1, py1 = 70 * S, 118 * S, (W - 32) * S, (H - 76) * S
    ph = py1 - py0

    # Horizontal gridlines (0..100%)
    for pct in (0, 20, 40, 60, 80, 100):
        gy = py1 - int(ph * pct / 100.0)
        d.line([(px0, gy), (px1, gy)], fill=(35, 55, 82) if pct > 0 else (71, 102, 140), width=S if pct > 0 else 2 * S)
        lbl = f"{pct}%"
        bb = d.textbbox((0, 0), lbl, font=f_axis)
        d.text((px0 - (bb[2] - bb[0]) - 10 * S, gy - (bb[3] - bb[1]) // 2 - 2 * S), lbl, fill=(148, 163, 184), font=f_axis)

    short_names = [
        "Random\nBaseline",
        "Tier 0\nGreedy BFS",
        "Tier 1\nRisk A*",
        "Tier 2\nML + Hungarian",
    ]
    n_groups = len(data["models"])
    group_w = (px1 - px0) / n_groups
    bar_w = int(42 * S)
    bar_gap = int(10 * S)

    for idx, row in enumerate(data["models"]):
        cx = px0 + int(group_w * (idx + 0.5))
        vals = [
            (row["avg_survival_pct"], (34, 211, 238)),
            (row["per_level"]["level2_ndogpassi"], (245, 158, 11)),
            (row["win_rate_pct"], (168, 85, 247)),
        ]
        total_w = 3 * bar_w + 2 * bar_gap
        start_x = cx - total_w // 2

        # Subtle highlight column behind Tier 2
        if idx == 3:
            d.rounded_rectangle(
                [start_x - 14 * S, py0 - 6 * S, start_x + total_w + 14 * S, py1 + 58 * S],
                radius=10 * S,
                fill=(30, 24, 58),
                outline=(168, 85, 247),
                width=2 * S,
            )

        for j, (v, col) in enumerate(vals):
            bx0 = start_x + j * (bar_w + bar_gap)
            bh = int(ph * max(0.0, min(100.0, v)) / 100.0)
            by0 = py1 - bh
            d.rounded_rectangle([bx0, by0, bx0 + bar_w, py1], radius=5 * S, fill=col)
            vtxt = f"{v:.1f}%"
            bb = d.textbbox((0, 0), vtxt, font=f_val)
            tw, th = bb[2] - bb[0], bb[3] - bb[1]
            d.text((bx0 + (bar_w - tw) // 2, by0 - th - 6 * S), vtxt, fill=(241, 245, 249), font=f_val)

        # X-axis labels
        lines = short_names[idx].split("\n")
        for li, ln in enumerate(lines):
            bb = d.textbbox((0, 0), ln, font=f_lbl)
            tw = bb[2] - bb[0]
            col_txt = (216, 180, 254) if idx == 3 else (226, 232, 240)
            d.text((cx - tw // 2, py1 + 12 * S + li * 18 * S), ln, fill=col_txt, font=f_lbl)

    out = SHOTS_DIR / "benchmark_chart.png"
    img.resize((W, H), Image.Resampling.LANCZOS).save(out)
    print(f"Generated benchmark chart: {out}")
    return out


# ---------------------------------------------------------------------------
# PowerPoint Helper Functions
# ---------------------------------------------------------------------------
def set_slide_bg(slide, color=C_BG):
    bg = slide.background
    fill = bg.fill
    fill.solid()
    fill.fore_color.rgb = color


def add_rect(slide, x, y, w, h, fill_rgb=C_PANEL, border_rgb=C_BORDER, border_pt=1.5, rounded=True):
    shape_type = MSO_SHAPE.ROUNDED_RECTANGLE if rounded else MSO_SHAPE.RECTANGLE
    shp = slide.shapes.add_shape(shape_type, Inches(x), Inches(y), Inches(w), Inches(h))
    if rounded:
        try:
            shp.adjustments[0] = 0.06
        except Exception:
            pass
    shp.fill.solid()
    shp.fill.fore_color.rgb = fill_rgb
    if border_rgb is not None:
        shp.line.color.rgb = border_rgb
        shp.line.width = Pt(border_pt)
    else:
        shp.line.fill.background()
    return shp


def add_text(
    slide,
    x,
    y,
    w,
    h,
    text,
    size=15,
    bold=False,
    color=C_TEXT,
    align=PP_ALIGN.LEFT,
    valign=MSO_ANCHOR.TOP,
    font_name="Segoe UI",
):
    tb = slide.shapes.add_textbox(Inches(x), Inches(y), Inches(w), Inches(h))
    tf = tb.text_frame
    tf.word_wrap = True
    tf.vertical_anchor = valign
    tf.margin_left = Inches(0.04)
    tf.margin_right = Inches(0.04)
    tf.margin_top = Inches(0.02)
    tf.margin_bottom = Inches(0.02)
    p = tf.paragraphs[0]
    p.alignment = align
    r = p.add_run()
    r.text = text
    r.font.name = font_name
    r.font.size = Pt(size)
    r.font.bold = bold
    r.font.color.rgb = color
    return tb


def add_bullets(slide, x, y, w, h, items, size=13.5, color=C_TEXT, bullet_color=C_CYAN, space_after=6):
    tb = slide.shapes.add_textbox(Inches(x), Inches(y), Inches(w), Inches(h))
    tf = tb.text_frame
    tf.word_wrap = True
    tf.margin_left = Inches(0.04)
    tf.margin_right = Inches(0.04)
    tf.margin_top = Inches(0.02)
    tf.margin_bottom = Inches(0.02)
    for idx, item in enumerate(items):
        p = tf.paragraphs[0] if idx == 0 else tf.add_paragraph()
        p.space_after = Pt(space_after)
        p.line_spacing = 1.15
        if isinstance(item, tuple):
            lead, body = item
            r0 = p.add_run()
            r0.text = "▸ "
            r0.font.name = "Segoe UI"
            r0.font.size = Pt(size)
            r0.font.bold = True
            r0.font.color.rgb = bullet_color

            r1 = p.add_run()
            r1.text = lead + " "
            r1.font.name = "Segoe UI"
            r1.font.size = Pt(size)
            r1.font.bold = True
            r1.font.color.rgb = C_TEXT

            r2 = p.add_run()
            r2.text = body
            r2.font.name = "Segoe UI"
            r2.font.size = Pt(size)
            r2.font.color.rgb = C_MUTED
        else:
            r0 = p.add_run()
            r0.text = "▸ "
            r0.font.name = "Segoe UI"
            r0.font.size = Pt(size)
            r0.font.bold = True
            r0.font.color.rgb = bullet_color
            r1 = p.add_run()
            r1.text = item
            r1.font.name = "Segoe UI"
            r1.font.size = Pt(size)
            r1.font.color.rgb = color
    return tb


def add_header(slide, kicker, title, accent=C_CYAN, slide_num=2, total_slides=8):
    # Top subtle bar
    add_rect(slide, 0, 0, 13.333, 1.05, fill_rgb=RGBColor(14, 24, 40), border_rgb=None, rounded=False)
    add_rect(slide, 0, 1.04, 13.333, 0.03, fill_rgb=C_BORDER, border_rgb=None, rounded=False)
    add_rect(slide, 0.55, 0.16, 0.08, 0.72, fill_rgb=accent, border_rgb=None, rounded=False)

    add_text(slide, 0.74, 0.14, 11.8, 0.28, kicker.upper(), size=10.5, bold=True, color=accent)
    add_text(slide, 0.74, 0.39, 12.1, 0.52, title, size=21.5, bold=True, color=C_TEXT)

    # Footer
    add_text(
        slide,
        0.55,
        7.12,
        9.5,
        0.28,
        "WOURI SHIELD — Douala Flood Rescue  |  Team Gradient Ascent (Dimitri Tchaheu Tchaheu & Ngongbi Laison Chiabi)",
        size=9.5,
        color=C_DIM,
    )
    add_text(slide, 11.8, 7.12, 1.0, 0.28, f"{slide_num} / {total_slides}", size=10, bold=True, color=C_MUTED, align=PP_ALIGN.RIGHT)


def set_notes(slide, text: str):
    notes = slide.notes_slide
    tf = notes.notes_text_frame
    tf.text = text


def add_framed_image(slide, img_path: Path, x, y, w, h, border_rgb=C_BORDER):
    add_rect(slide, x - 0.04, y - 0.04, w + 0.08, h + 0.08, fill_rgb=RGBColor(8, 14, 24), border_rgb=border_rgb, border_pt=1.5, rounded=False)
    slide.shapes.add_picture(str(img_path), Inches(x), Inches(y), width=Inches(w), height=Inches(h))


def build_deck(chart_path: Path, out_path: Path = PPTX_OUT) -> None:
    prs = Presentation()
    prs.slide_width = Inches(13.333)
    prs.slide_height = Inches(7.5)
    blank_layout = prs.slide_layouts[6]

    # =========================================================================
    # SLIDE 1 — COVER (Hero Douala Wouri Bridge Artwork)
    # =========================================================================
    s1 = prs.slides.add_slide(blank_layout)
    set_slide_bg(s1, C_BG)

    hero_img = ROOT / "assets" / "images" / "menu_bg_douala.png"
    if hero_img.exists():
        # Create darkened left-faded backdrop so cover text has razor-sharp contrast
        bg_pil = Image.open(hero_img).convert("RGBA").resize((1920, 1080), Image.Resampling.LANCZOS)
        overlay = Image.new("RGBA", bg_pil.size, (0, 0, 0, 0))
        od = ImageDraw.Draw(overlay)
        for col_x in range(1920):
            # Strong dark veil on left (~88% opacity), translucent on right (~45%)
            t = min(1.0, col_x / 1350.0)
            alpha = int(230 - 115 * t)
            od.line([(col_x, 0), (col_x, 1080)], fill=(9, 16, 28, alpha))
        comp = Image.alpha_composite(bg_pil, overlay).convert("RGB")
        cover_bg_path = SHOTS_DIR / "cover_bg_composite.jpg"
        comp.save(cover_bg_path, quality=92)
        s1.shapes.add_picture(str(cover_bg_path), Inches(0), Inches(0), width=Inches(13.333), height=Inches(7.5))

    # Top badge pill
    add_rect(s1, 0.72, 0.85, 4.35, 0.42, fill_rgb=RGBColor(18, 36, 58), border_rgb=C_CYAN, border_pt=1.5)
    add_text(s1, 0.72, 0.88, 4.35, 0.36, "AI GAME JAM 2026/27  ·  GAMES FOR RESILIENT CITIES", size=11, bold=True, color=C_CYAN, align=PP_ALIGN.CENTER, valign=MSO_ANCHOR.MIDDLE)

    # Main Title
    add_text(s1, 0.70, 1.55, 8.2, 1.1, "WOURI SHIELD", size=58, bold=True, color=C_TEXT)
    add_text(s1, 0.72, 2.58, 7.8, 0.55, "Douala Flood Rescue & Adaptive AI Command", size=24, bold=True, color=C_AMBER)

    add_rect(s1, 0.72, 3.30, 2.2, 0.06, fill_rgb=C_CYAN, border_rgb=None, rounded=False)

    add_text(
        s1,
        0.72,
        3.50,
        7.8,
        1.25,
        "A bilingual (EN / FR) 2D tactical strategy game tackling recurring urban flash floods, "
        "clogged stormwater drains, and Wouri estuary tidal surges in Douala, Cameroon — where "
        "players coordinate flood infrastructure alongside progressively smarter AI models.",
        size=14.5,
        color=RGBColor(226, 232, 240),
    )

    # Bottom KPI badges
    badges = [
        ("3 Douala Districts", "Makepe · Ndogpassi · Bonabéri", C_CYAN),
        ("3 AI Tiers + ML", "BFS → Risk A* → RandomForest + Hungarian", C_PURPLE),
        ("R² = 0.9978  |  2× Wins", "46,464 samples · 36-episode benchmark", C_GREEN),
    ]
    bx = 0.72
    for title_b, sub_b, col_b in badges:
        add_rect(s1, bx, 4.95, 3.85, 0.92, fill_rgb=RGBColor(14, 24, 42), border_rgb=col_b, border_pt=1.5)
        add_text(s1, bx + 0.18, 5.04, 3.55, 0.36, title_b, size=14.5, bold=True, color=col_b)
        add_text(s1, bx + 0.18, 5.42, 3.55, 0.34, sub_b, size=11.5, color=C_MUTED)
        bx += 4.02

    # Team strip
    add_rect(s1, 0.72, 6.22, 11.89, 0.72, fill_rgb=RGBColor(14, 24, 40), border_rgb=C_BORDER, border_pt=1.2)
    add_text(
        s1,
        0.95,
        6.35,
        11.4,
        0.46,
        "TEAM GRADIENT ASCENT   |   Dimitri Tchaheu Tchaheu  &  Ngongbi Laison Chiabi   |   Python · Pygame · scikit-learn · SciPy",
        size=13.5,
        bold=True,
        color=C_TEXT,
        valign=MSO_ANCHOR.MIDDLE,
    )
    set_notes(
        s1,
        "[0:00-0:15 | Speaker: Dimitri Tchaheu Tchaheu]\n"
        "Introduce Team Gradient Ascent (Dimitri Tchaheu Tchaheu & Ngongbi Laison Chiabi) and Wouri Shield: "
        "a bilingual 2D tactical game built for Douala's urban flooding crisis.",
    )

    # =========================================================================
    # SLIDE 2 — THE LOCAL PROBLEM IN DOUALA
    # =========================================================================
    s2 = prs.slides.add_slide(blank_layout)
    set_slide_bg(s2)
    add_header(s2, "01 · Local Context & Motivation", "Recurring Flash Floods & Tidal Surges in Douala", C_AMBER, 2)

    cards = [
        (
            "Clogged Stormwater Drains (Makepe & Ndogpassi)",
            "Blocked canals and urban drains trigger rapid localized flash floods that isolate clinics and homes in minutes.",
            C_RED,
        ),
        (
            "Wouri Estuary High Tides (Bonabéri)",
            "Tidal surges push water inland from the southern waterfront, compounding tropical downpours across low-lying blocks.",
            C_CYAN,
        ),
        (
            "Human + AI Coordination Challenge",
            "Rescue boats cannot out-row extreme surges alone. Players must clear drains, build dikes, and upgrade AI dispatchers.",
            C_GREEN,
        ),
    ]
    cy = 1.32
    for t_c, b_c, col_c in cards:
        add_rect(s2, 0.55, cy, 5.55, 1.48, fill_rgb=C_PANEL, border_rgb=col_c, border_pt=1.5)
        add_rect(s2, 0.55, cy, 0.12, 1.48, fill_rgb=col_c, border_rgb=None, rounded=False)
        add_text(s2, 0.82, cy + 0.14, 5.15, 0.38, t_c, size=14.5, bold=True, color=col_c)
        add_text(s2, 0.82, cy + 0.56, 5.15, 0.82, b_c, size=12.5, color=C_MUTED)
        cy += 1.66

    # Target audience strip
    add_rect(s2, 0.55, 6.26, 5.55, 0.66, fill_rgb=C_PANEL_ALT, border_rgb=C_AMBER, border_pt=1.2)
    add_text(
        s2,
        0.74,
        6.34,
        5.2,
        0.50,
        "WHO IT'S FOR: Citizens, students & civic planners — learn why drain maintenance + predictive AI save lives.",
        size=11.5,
        bold=True,
        color=C_TEXT,
        valign=MSO_ANCHOR.MIDDLE,
    )

    # Right side: Live District Select screenshot
    add_text(s2, 6.40, 1.24, 6.4, 0.30, "3 REAL DOUALA DISTRICTS (DATA-DRIVEN 16×11 JSON MAPS)", size=11, bold=True, color=C_CYAN)
    add_framed_image(s2, SHOTS_DIR / "02_districts.png", 6.40, 1.60, 6.38, 3.59, border_rgb=C_CYAN)

    # Quick district comparison strip under image
    dists = [
        ("Lvl 1 · Makepe", "Rain 0.052 · 2 clogged\n18 res (1 clinic) · >=65%", C_GREEN),
        ("Lvl 2 · Ndogpassi", "Rain 0.062 · 4 clogged\n24 res (2 clinics) · >=70%", C_AMBER),
        ("Lvl 3 · Bonabéri", "Tide 0.115 · 4 clogged\n30 res (3 clinics) · >=75%", C_RED),
    ]
    dx = 6.40
    for dt, ds, dc in dists:
        add_rect(s2, dx, 5.42, 2.04, 1.50, fill_rgb=C_PANEL, border_rgb=dc, border_pt=1.3)
        add_text(s2, dx + 0.12, 5.54, 1.82, 0.34, dt, size=12.5, bold=True, color=dc)
        add_text(s2, dx + 0.12, 5.92, 1.82, 0.88, ds, size=11, color=C_MUTED)
        dx += 2.17

    set_notes(
        s2,
        "[0:15-0:35 | Speaker: Dimitri Tchaheu Tchaheu]\n"
        "Explain the real local challenge in Douala: blocked stormwater drains in Makepe/Ndogpassi plus Wouri "
        "estuary tidal surges in Bonaberi. Highlight who the game is for and our 3 progressive JSON maps.",
    )

    # =========================================================================
    # SLIDE 3 — LIVE GAMEPLAY DEMO & CORE MECHANICS
    # =========================================================================
    s3 = prs.slides.add_slide(blank_layout)
    set_slide_bg(s3)
    add_header(s3, "02 · Live Demo & Core Mechanics", "Playable Tactical Simulation & Human-in-the-Loop Command", C_CYAN, 3)

    # Large live gameplay screenshot (also acts as backup screenshot!)
    add_framed_image(s3, SHOTS_DIR / "03_gameplay_ml.png", 0.55, 1.32, 8.20, 4.61, border_rgb=C_CYAN)
    add_text(
        s3,
        0.55,
        6.02,
        8.20,
        0.34,
        "Live capture: Ndogpassi / Mabanda — Tier 2 ML T+3 Risk Heatmap, coordinated boat routes, hover card & AI Field Tip.",
        size=10.5,
        color=C_MUTED,
    )

    # Bottom water depth bar under screenshot
    tiers_w = [
        ("< 18% Dry/Puddle", "Boats impassable", RGBColor(71, 85, 105)),
        ("18–61% Navigable", "Fast channel (1 MP)", C_CYAN),
        ("62–84% Deep Surge", "Slow current (2 MP)", RGBColor(59, 130, 246)),
        (">= 85% Lethal", "Residents drown!", C_RED),
    ]
    wx = 0.55
    for wt, ws, wc in tiers_w:
        add_rect(s3, wx, 6.38, 1.98, 0.58, fill_rgb=C_PANEL, border_rgb=wc, border_pt=1.3)
        add_text(s3, wx + 0.10, 6.42, 1.80, 0.25, wt, size=10.5, bold=True, color=wc)
        add_text(s3, wx + 0.10, 6.66, 1.80, 0.24, ws, size=9.8, color=C_MUTED)
        wx += 2.07

    # Right column: 4 crisp mechanic cards
    mechs = [
        ("Smart Click Ergonomics (3 AP)", "1-click clear clogged drain (-24% water), build sandbag dike (-80% inflow), or override any boat.", C_AMBER),
        ("Real-Time Auto-Flood (6.5s)", "Flood advances continuously with pausable [P] timer, 60-FPS waves, wakes, rain & casualty shockwaves.", C_CYAN),
        ("Explainable HUD & Overlays", "Hover object cards + [M] ML Risk, [L] AI Paths, [W] Water %, [E] Elevation overlays (0 AP).", C_PURPLE),
        ("Bilingual EN/FR & Fullscreen", "Live FR/EN switch, CC0 music/SFX, F11 adaptive fullscreen & automatic session logging.", C_GREEN),
    ]
    my = 1.32
    for mt, mb, mc in mechs:
        add_rect(s3, 9.02, my, 3.76, 1.32, fill_rgb=C_PANEL, border_rgb=mc, border_pt=1.4)
        add_text(s3, 9.18, my + 0.10, 3.46, 0.32, mt, size=13, bold=True, color=mc)
        add_text(s3, 9.18, my + 0.44, 3.46, 0.80, mb, size=11.3, color=C_MUTED)
        my += 1.44

    set_notes(
        s3,
        "[0:35-2:00 | Speaker: Dimitri Tchaheu Tchaheu — SWITCH TO LIVE GAME!]\n"
        "Switch to the live Pygame window here. Show District Select -> Ndogpassi -> [P] pause -> FR/EN toggle -> "
        "hover clinic/drain/shelter -> [W] water depth -> clear clogged drain + place dike + override boat -> run 2-3 turns.\n"
        "If anything ever goes wrong live, stay on this slide: the full live capture is right here.",
    )

    # =========================================================================
    # SLIDE 4 — PROGRESSIVE AI ARCHITECTURE (T0 -> T1 -> T2)
    # =========================================================================
    s4 = prs.slides.add_slide(blank_layout)
    set_slide_bg(s4)
    add_header(s4, "03 · AI Component Design", "Progressive AI Tiers: From Myopic Greedy to Predictive Multi-Agent ML", C_PURPLE, 4)

    ai_tiers = [
        (
            "TIER 0 · STARTER (FREE)",
            "Greedy Baseline AI",
            C_AMBER,
            "Intuition: \"Rookie dispatcher racing to whoever is closest right now.\"",
            [
                ("Routing:", "Unweighted water-only BFS (ignores 2 MP deep currents)."),
                ("Selection:", "Nearest reachable tile by Manhattan distance."),
                ("Weaknesses:", "Risk-blind to 85% drowning; multiple boats duplicate the same target."),
            ],
        ),
        (
            "TIER 1 · UNLOCK (600 CR)",
            "Risk-Weighted A* Planner",
            C_CYAN,
            "Intuition: \"Field officer with a traffic-aware GPS and a flood stopwatch.\"",
            [
                ("Routing:", "Admissible Risk-Weighted A* avoiding slow 2 MP currents."),
                ("Triage:", "Analytical fill-rate estimates turns-to-submersion + 1.35× clinic priority."),
                ("Limit:", "Ignores multi-turn runoff cascades; no multi-boat coordination."),
            ],
        ),
        (
            "TIER 2 · UNLOCK (1,200 CR)",
            "Predictive ML + Multi-Agent",
            C_PURPLE,
            "Intuition: \"Crisis center pairing a T+3 forecaster with a fleet controller.\"",
            [
                ("Forecast:", "28-tree Random Forest predicting T+3 water depth (R² = 0.9978)."),
                ("Fleet Optim:", "Hungarian Algorithm (scipy) assigns boats globally with zero duplicates."),
                ("Advisory:", "Counterfactual 'what-if' Field Tip recommends best drain or dike."),
            ],
        ),
    ]

    tx = 0.55
    for badge_t, name_t, col_t, intuit_t, bullets_t in ai_tiers:
        add_rect(s4, tx, 1.30, 3.92, 4.42, fill_rgb=C_PANEL, border_rgb=col_t, border_pt=1.8)
        add_rect(s4, tx, 1.30, 3.92, 0.42, fill_rgb=col_t, border_rgb=None, rounded=False)
        add_text(s4, tx + 0.14, 1.35, 3.64, 0.32, badge_t, size=11, bold=True, color=RGBColor(10, 17, 30))
        add_text(s4, tx + 0.16, 1.82, 3.60, 0.40, name_t, size=17, bold=True, color=C_TEXT)

        # Intuition callout box
        add_rect(s4, tx + 0.14, 2.28, 3.64, 0.78, fill_rgb=C_PANEL_ALT, border_rgb=col_t, border_pt=1.0)
        add_text(s4, tx + 0.24, 2.34, 3.44, 0.66, intuit_t, size=11.5, bold=True, color=RGBColor(226, 232, 240))

        add_bullets(s4, tx + 0.14, 3.18, 3.64, 2.42, bullets_t, size=12, bullet_color=col_t, space_after=8)
        tx += 4.15

    # Bottom shared interface & timing bar
    add_rect(s4, 0.55, 5.92, 12.23, 1.02, fill_rgb=C_PANEL_ALT, border_rgb=C_BORDER, border_pt=1.4)
    add_text(s4, 0.76, 6.00, 11.8, 0.30, "UNIFORM INTERFACE & HUMAN-IN-THE-LOOP CONTRACT", size=11, bold=True, color=C_CYAN)
    add_text(
        s4,
        0.76,
        6.30,
        11.8,
        0.56,
        "BaseAI.plan_turn(GameState) -> AIPlan (water-navigable BoatPlans + bilingual reasons + T+3 Heatmap + FieldTip).  "
        "Players can hot-swap T0 / T1 / T2 live mid-turn, and any 1 AP field action or boat Override triggers instant AI replanning.",
        size=12,
        color=C_TEXT,
    )

    set_notes(
        s4,
        "[2:00-2:30 | Speaker: Ngongbi Laison Chiabi]\n"
        "Walk through the plain-English intuition of Tier 0 -> Tier 1 -> Tier 2. Emphasize why AI progression is "
        "playable gameplay rather than hidden if-else rules, and highlight hot-swapping T0/T1/T2 live.",
    )

    # =========================================================================
    # SLIDE 5 — ML PREDICTOR: DATA, 13 FEATURES & VALIDATION
    # =========================================================================
    s5 = prs.slides.add_slide(blank_layout)
    set_slide_bg(s5)
    add_header(s5, "04 · Machine Learning Deep Dive", "Tier 2 Flood Predictor: Dataset, 13 Features & Counterfactual Advisory", C_PURPLE, 5)

    # Top KPI row (4 crisp metric boxes)
    kpis = [
        ("46,464", "Tile-Step Samples\n39,494 train / 6,970 val", C_CYAN),
        ("R² = 0.9978", "Held-Out Validation\nMAE 0.0086 · RMSE 0.0190", C_GREEN),
        ("6.91 ms", "Live CPU Inference\n176 tiles (28 trees, depth 11)", C_AMBER),
        ("0 Leakage", "Disjoint Weather Seeds\nTrain 100–105 vs Eval 1000+", C_PURPLE),
    ]
    kx = 0.55
    for kval, ksub, kcol in kpis:
        add_rect(s5, kx, 1.28, 2.91, 1.24, fill_rgb=C_PANEL, border_rgb=kcol, border_pt=1.6)
        add_text(s5, kx + 0.16, 1.38, 2.60, 0.48, kval, size=25, bold=True, color=kcol)
        add_text(s5, kx + 0.16, 1.90, 2.60, 0.54, ksub, size=11, color=C_MUTED)
        kx += 3.10

    # Left panel: Synthetic Trajectory Generation + Counterfactual Advisory
    add_rect(s5, 0.55, 2.72, 5.95, 4.22, fill_rgb=C_PANEL, border_rgb=C_BORDER, border_pt=1.4)
    add_text(s5, 0.76, 2.86, 5.55, 0.34, "TRAINING PIPELINE & COUNTERFACTUAL 'WHAT-IF' ENGINE", size=12.5, bold=True, color=C_CYAN)
    add_bullets(
        s5,
        0.76,
        3.28,
        5.55,
        3.52,
        [
            ("Interventional Rollouts:", "3 Douala districts × 6 storm seeds (44 horizons/seed = 264 snapshots × 176 tiles). Random drain clearing & dikes injected at turns 2, 5, 8."),
            ("Supervised Target:", "Exact ground-truth water depth y = water(t + 3) ∈ [0.0, 1.2], preserving flood velocity above 100%."),
            ("6× Inference Speedup:", "n_jobs=1 avoids threadpool overhead on 176-row live matrices; auto-cached to flood_predictor.joblib in ~2s."),
            ("Counterfactual Field Tip:", "Clones live grid, tests clearing each clogged drain & top-3 dikes via Random Forest, and recommends the highest risk-drop move."),
            ("Honest Audit Finding:", "water(t) takes 97.2% split gain while sparse dikes (0.23% rows) score <0.01% — next upgrade: residual Δwater target."),
        ],
        size=12,
        bullet_color=C_PURPLE,
        space_after=8,
    )

    # Right panel: The 13 Spatial-Hydrological Features grouped cleanly
    add_rect(s5, 6.72, 2.72, 6.06, 4.22, fill_rgb=C_PANEL, border_rgb=C_PURPLE, border_pt=1.4)
    add_text(s5, 6.92, 2.86, 5.66, 0.34, "THE 13 ENGINEERED SPATIAL-HYDROLOGICAL FEATURES", size=12.5, bold=True, color=C_PURPLE)

    feat_groups = [
        ("Local State & Topography (2)", "water (0.9722)  ·  elevation (0.0078)", C_CYAN),
        ("Wouri Tide & Storm Forcing (4)", "dist_shore (0.0059)  ·  rain_rate (0.0010)  ·  tide_t2 (0.0007)  ·  tide_now (0.0006)", C_AMBER),
        ("Douala Drain & Dike Interventions (5)", "is_clear (0.0031)  ·  near_clear (0.0031)  ·  near_clogged (0.0016)  ·  is_clogged (0.0015)  ·  has_dike (<0.0001)", C_GREEN),
        ("Spatial Runoff Context (2)", "nb_mean_water (0.0013)  ·  nb_max_water (0.0011)", C_PURPLE),
    ]
    fy = 3.32
    for fg_t, fg_b, fg_c in feat_groups:
        add_rect(s5, 6.92, fy, 5.66, 0.78, fill_rgb=C_PANEL_ALT, border_rgb=fg_c, border_pt=1.0)
        add_text(s5, 7.08, fy + 0.07, 5.36, 0.26, fg_t, size=11.5, bold=True, color=fg_c)
        add_text(s5, 7.08, fy + 0.35, 5.36, 0.38, fg_b, size=11, color=C_TEXT)
        fy += 0.88

    set_notes(
        s5,
        "[2:30-2:45 | Speaker: Ngongbi Laison Chiabi]\n"
        "Summarize how the Random Forest learns Douala flooding: 46,464 tile-step samples with randomized "
        "drain/dike interventions, 13 engineered spatial features, R2 = 0.9978 in 6.91 ms, and disjoint seeds "
        "for zero data leakage. Briefly mention the counterfactual 'what-if' Field Tip.",
    )

    # =========================================================================
    # SLIDE 6 — QUANTITATIVE EVALUATION VS BASELINES
    # =========================================================================
    s6 = prs.slides.add_slide(blank_layout)
    set_slide_bg(s6)
    add_header(s6, "05 · Quantitative Evaluation", "Multi-Seed Benchmark: Random vs. Greedy vs. Risk A* vs. Predictive ML", C_GREEN, 6)

    # Left: Crisp 2x supersampled grouped bar chart
    add_framed_image(s6, chart_path, 0.55, 1.30, 7.90, 4.44, border_rgb=C_GREEN)

    # Compact exact numbers table strip beneath chart
    add_rect(s6, 0.55, 5.88, 7.90, 1.06, fill_rgb=C_PANEL, border_rgb=C_BORDER, border_pt=1.2)
    add_text(
        s6,
        0.72,
        5.94,
        7.60,
        0.26,
        "PER-DISTRICT SURVIVAL & CREDITS  (Makepe / Ndogpassi / Bonabéri · Avg Credits)",
        size=10,
        bold=True,
        color=C_CYAN,
    )
    add_text(
        s6,
        0.72,
        6.22,
        7.60,
        0.66,
        "Random: 57.0% / 37.8% / 31.9% (1,300 CR)  ·  Tier 0 Greedy: 88.9% / 56.9% / 46.7% (1,956 CR)\n"
        "Tier 1 Risk A*: 94.5% / 70.1% / 49.4% (2,408 CR)  ·  Tier 2 ML+MA: 88.9% / 75.0% / 50.9% (2,508 CR)",
        size=10.2,
        bold=True,
        color=C_TEXT,
    )

    # Right column: 3 headline insights
    insights = [
        ("2× MISSION WIN RATE", "66.7% vs. 33.3%", "Tier 2 doubles autonomous wins over Greedy Baseline and earns +552 CR (+28.2%) on average.", C_PURPLE),
        ("+18.1 pp ON FLASH FLOODS", "75.0% vs. 56.9%", "Biggest leap on Level 2 (Ndogpassi, 4 clogged drains): T+3 prediction + Hungarian coordination prevent duplicate trips.", C_AMBER),
        ("HUMAN ACTION ESSENTIAL", "50.9% Max Alone", "On Level 3 (Bonabéri extreme Wouri tide), no boat-only AI reaches 75% — proving human drain clearing & dikes are vital!", C_RED),
    ]
    iy = 1.30
    for ititle, ibig, idesc, icol in insights:
        add_rect(s6, 8.70, iy, 4.08, 1.74, fill_rgb=C_PANEL, border_rgb=icol, border_pt=1.6)
        add_text(s6, 8.88, iy + 0.12, 3.74, 0.28, ititle, size=10.5, bold=True, color=icol)
        add_text(s6, 8.88, iy + 0.38, 3.74, 0.44, ibig, size=24, bold=True, color=C_TEXT)
        add_text(s6, 8.88, iy + 0.88, 3.74, 0.78, idesc, size=11.3, color=C_MUTED)
        iy += 1.94

    set_notes(
        s6,
        "[2:45-3:05 | Speaker: Ngongbi Laison Chiabi]\n"
        "Present the 36-episode blind tournament results: monotonic rise from 42.2% -> 64.2% -> 71.3% -> 71.6%, "
        "doubled win rate (66.7% vs 33.3%), +18.1pp gain on Ndogpassi, and the civic punchline on Bonaberi: "
        "autonomous AI alone caps at 50.9%, proving human drainage intervention is essential.",
    )

    # =========================================================================
    # SLIDE 7 — SYSTEM ARCHITECTURE & TEAM ROLES
    # =========================================================================
    s7 = prs.slides.add_slide(blank_layout)
    set_slide_bg(s7)
    add_header(s7, "06 · Engineering Architecture & Teamwork", "5-Layer Modular Architecture, Automated Tests & Role Split", C_TEAL, 7)

    # Embedded 2x supersampled architecture diagram
    arch_img = DOCS_DIR / "architecture.png"
    add_framed_image(s7, arch_img, 1.72, 1.18, 7.68, 4.32, border_rgb=C_TEAL)

    # Right side compact QA & SE discipline box
    add_rect(s7, 9.65, 1.18, 3.13, 4.32, fill_rgb=C_PANEL, border_rgb=C_GREEN, border_pt=1.4)
    add_text(s7, 9.82, 1.32, 2.80, 0.34, "SOFTWARE ENGINEERING", size=12, bold=True, color=C_GREEN)
    add_bullets(
        s7,
        9.82,
        1.74,
        2.80,
        3.62,
        [
            ("Data != Code:", "All physics & 3 Douala maps live in JSON (config/)."),
            ("13 Automated Tests:", "unittest covers water-only nav, 85% lethal rule, drains, ML R², FR/EN UI, auto-flood & casualty FX."),
            ("Session Logging:", "Structured turn & action logs in logs/session.log."),
            ("Reproducible Tools:", "5 Python scripts generate SVGs, PNG badges, SFX & diagrams."),
        ],
        size=11.3,
        bullet_color=C_GREEN,
        space_after=8,
    )

    # Bottom 2 Team Role cards
    add_rect(s7, 0.55, 5.66, 6.00, 1.32, fill_rgb=C_PANEL_ALT, border_rgb=C_CYAN, border_pt=1.5)
    add_text(s7, 0.74, 5.75, 5.65, 0.32, "DIMITRI TCHAHEU TCHAHEU", size=13.5, bold=True, color=C_CYAN)
    add_text(
        s7,
        0.74,
        6.10,
        5.65,
        0.80,
        "Core hydrology & turn engine (core/) · 3 Douala 16×11 JSON maps (config/) · "
        "SVG/PNG/SFX asset generators (tools/) · 60-FPS water & casualty FX · Bilingual Pygame HUD & audio (ui/, i18n.py).",
        size=11.2,
        color=C_TEXT,
    )

    add_rect(s7, 6.78, 5.66, 6.00, 1.32, fill_rgb=C_PANEL_ALT, border_rgb=C_PURPLE, border_pt=1.5)
    add_text(s7, 6.96, 5.75, 5.65, 0.32, "NGONGBI LAISON CHIABI", size=13.5, bold=True, color=C_PURPLE)
    add_text(
        s7,
        6.96,
        6.10,
        5.65,
        0.80,
        "AI architecture (ai/: Random/Greedy, Risk A*, RandomForest T+3 predictor, Hungarian multi-boat coordinator, "
        "counterfactual Field Tips) · Multi-seed benchmark (eval/) · 13 unit/UI tests (tests/) · README & AI technical docs.",
        size=11.2,
        color=C_TEXT,
    )

    set_notes(
        s7,
        "[3:05-3:30 | Shared: Dimitri 12s + Ngongbi 13s]\n"
        "Dimitri explains the 5 decoupled layers, JSON separation, and his ownership (hydrology, Douala maps, "
        "asset pipeline, 60-FPS water/casualty FX, bilingual Pygame UI).\n"
        "Ngongbi explains his ownership (all AI tiers, ML predictor, benchmark harness, 13 automated tests, technical docs).",
    )

    # =========================================================================
    # SLIDE 8 — REUSE, LIMITS, ETHICS & NEXT STEPS
    # =========================================================================
    s8 = prs.slides.add_slide(blank_layout)
    set_slide_bg(s8)
    add_header(s8, "07 · Reflection, Transparency & Impact", "Reuse & Licences, Honest Limits, Ethics & Real-World Roadmap", C_AMBER, 8)

    cols = [
        (
            "REUSE & TRANSPARENCY",
            C_CYAN,
            [
                ("Python Stack:", "pygame (LGPL-2.1), scikit-learn & scipy & numpy (BSD-3), joblib, pillow (MIT-CMU), unittest."),
                ("CC0 1.0 Audio:", "11 Kenney Interface SFX + 5 OpenGameArt music/rain loops — fully credited in assets/LICENSES.md."),
                ("Original Assets:", "21 custom SVGs, supersampled Shelter & boat badges, custom casualty SFX."),
                ("AI Tools Declared:", "AI coding assistant for scaffolding/tests (team-reviewed & verified); 1 cosmetic AI hero backdrop for Main Menu."),
            ],
        ),
        (
            "HONEST LIMITS & ETHICAL RISKS",
            C_RED,
            [
                ("Simplified Hydrology:", "Surface-head 16×11 grid approximates runoff rather than 2D Saint-Venant hydrodynamics."),
                ("Synthetic Data & Sparsity:", "Trained on simulator rollouts; rare dikes (0.23% rows) yield low feature gain → next fix: residual Δwater target."),
                ("Single-Turn Assignment:", "Hungarian optimizes current turn rather than multi-turn VRP/MCTS trajectories."),
                ("Ethical Triage Bias:", "Clinic 1.4× priority saves vulnerable groups first but can delay isolated homes → mitigated by XAI HUD + human Override."),
            ],
        ),
        (
            "NEXT STEPS & EXTENSIONS",
            C_GREEN,
            [
                ("Real Douala Geospatial:", "Ingest OpenStreetMap drainage (Tongo Bassa, Mboppi, Makepe Missoke), SRTM 30m DEM & Open-Meteo / DMN rainfall APIs."),
                ("Residual GNN / LightGBM:", "Predict Δwater across real multi-hop drainage graphs with balanced dike oversampling."),
                ("Telegram Alert Webhook:", "Push automated civil-protection warnings when predicted T+3 flood risk exceeds 70%."),
                ("Co-op Multiplayer Server:", "WebSocket (FastAPI) split-role mode: Drainage Ops vs. Rescue Fleet Commander."),
            ],
        ),
    ]

    cx = 0.55
    for ctitle, ccol, citems in cols:
        add_rect(s8, cx, 1.32, 3.92, 4.78, fill_rgb=C_PANEL, border_rgb=ccol, border_pt=1.6)
        add_rect(s8, cx, 1.32, 3.92, 0.42, fill_rgb=ccol, border_rgb=None, rounded=False)
        add_text(s8, cx + 0.14, 1.37, 3.64, 0.32, ctitle, size=11.5, bold=True, color=RGBColor(10, 17, 30))
        add_bullets(s8, cx + 0.14, 1.88, 3.64, 4.08, citems, size=11.8, bullet_color=ccol, space_after=10)
        cx += 4.15

    # Closing Q&A banner
    add_rect(s8, 0.55, 6.26, 12.23, 0.68, fill_rgb=RGBColor(16, 32, 52), border_rgb=C_AMBER, border_pt=1.5)
    add_text(
        s8,
        0.75,
        6.34,
        11.83,
        0.52,
        "THANK YOU!   ·   github.com/mende237/Gradient-Ascent   ·   Ready for Live Demo Questions (6 min Q&A)",
        size=14,
        bold=True,
        color=C_AMBER,
        align=PP_ALIGN.CENTER,
        valign=MSO_ANCHOR.MIDDLE,
    )

    set_notes(
        s8,
        "[3:30-4:00 | Speaker: Ngongbi Laison Chiabi]\n"
        "Wrap up cleanly with reuse & licences (assets/LICENSES.md), transparent declaration of AI tools, "
        "honest self-critique (simplified hydrology, has_dike sparsity -> residual delta-water, clinic triage ethics), "
        "and real-world Douala extensions (OSM/DEM/Open-Meteo, Telegram alerts, co-op multiplayer). Open Q&A!",
    )

    prs.save(out_path)
    tmp_cover = SHOTS_DIR / "cover_bg_composite.jpg"
    if tmp_cover.exists():
        tmp_cover.unlink()
    print(f"Generated PowerPoint Deck: {out_path} ({out_path.stat().st_size} bytes, {len(prs.slides)} slides)")


def main() -> None:
    out_path = Path(sys.argv[1]) if len(sys.argv) > 1 else PPTX_OUT
    capture_game_screenshots()
    chart_path = render_benchmark_chart()
    build_deck(chart_path, out_path=out_path)


if __name__ == "__main__":
    main()
