"""Generate a clean, presentation-grade 1280x720 Architecture Diagram PNG for Wouri Shield."""

from pathlib import Path
from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "docs" / "architecture.png"
OUT.parent.mkdir(parents=True, exist_ok=True)

W, H = 1280, 720
SCALE = 2

BG = (11, 19, 32)
GRID_LINE = (18, 30, 48)
TEXT_MAIN = (241, 245, 249)
TEXT_MUTED = (148, 163, 184)

COL_UI = (34, 211, 238)       # Cyan
COL_CORE = (245, 158, 11)     # Amber
COL_AI = (168, 85, 247)       # Purple
COL_DATA = (20, 184, 166)     # Teal
COL_EVAL = (34, 197, 94)      # Emerald


def S(val):
    return int(round(val * SCALE))


def load_font(size: int, bold: bool = False):
    candidates = (
        ["C:/Windows/Fonts/segoeuib.ttf", "C:/Windows/Fonts/arialbd.ttf"]
        if bold
        else ["C:/Windows/Fonts/segoeui.ttf", "C:/Windows/Fonts/arial.ttf"]
    )
    for p in candidates:
        if Path(p).exists():
            return ImageFont.truetype(p, S(size))
    return ImageFont.load_default()


def draw_box(d, rect, title, lines, accent, fill=(18, 30, 48), title_f=None, body_f=None):
    x0, y0, x1, y1 = [S(v) for v in rect]
    # Subtle drop shadow
    d.rounded_rectangle([x0 + S(3), y0 + S(5), x1 + S(3), y1 + S(5)], radius=S(14), fill=(5, 10, 20))
    # Main card
    d.rounded_rectangle([x0, y0, x1, y1], radius=S(14), fill=fill, outline=accent, width=S(2.5))
    # Top accent bar
    d.rounded_rectangle([x0 + S(16), y0, x0 + S(96), y0 + S(5)], radius=S(2), fill=accent)
    d.text((x0 + S(16), y0 + S(14)), title, fill=accent, font=title_f)
    cy = y0 + S(44)
    for ln in lines:
        d.text((x0 + S(16), cy), ln, fill=TEXT_MAIN if ln.startswith("•") else TEXT_MUTED, font=body_f)
        cy += S(22)


def draw_arrow(d, p1, p2, color, label=None, label_offset=(0, -18), font=None):
    x1, y1 = S(p1[0]), S(p1[1])
    x2, y2 = S(p2[0]), S(p2[1])
    d.line([(x1, y1), (x2, y2)], fill=color, width=S(3))
    # Arrowhead
    import math
    ang = math.atan2(y2 - y1, x2 - x1)
    size = S(11)
    a1 = (x2 - size * math.cos(ang - 0.45), y2 - size * math.sin(ang - 0.45))
    a2 = (x2 - size * math.cos(ang + 0.45), y2 - size * math.sin(ang + 0.45))
    d.polygon([(x2, y2), a1, a2], fill=color)
    if label and font:
        mx = (x1 + x2) // 2 + S(label_offset[0])
        my = (y1 + y2) // 2 + S(label_offset[1])
        bbox = d.textbbox((0, 0), label, font=font)
        tw, th = bbox[2] - bbox[0], bbox[3] - bbox[1]
        pad_x, pad_y = S(8), S(5)
        rx0, ry0 = mx - tw // 2 - pad_x, my - th // 2 - pad_y
        rx1, ry1 = mx + tw // 2 + pad_x, my + th // 2 + pad_y
        rad = min(S(8), (ry1 - ry0) // 2)
        d.rounded_rectangle([rx0, ry0, rx1, ry1], radius=rad, fill=(11, 19, 32), outline=color, width=S(1.5))
        d.text((mx - tw // 2 - bbox[0], my - th // 2 - bbox[1]), label, fill=TEXT_MAIN, font=font)


def main():
    img = Image.new("RGB", (S(W), S(H)), BG)
    d = ImageDraw.Draw(img)

    # Subtle background blueprint grid
    for x in range(0, W, 40):
        d.line([(S(x), 0), (S(x), S(H))], fill=GRID_LINE, width=S(1))
    for y in range(0, H, 40):
        d.line([(0, S(y)), (S(W), S(y))], fill=GRID_LINE, width=S(1))

    f_h1 = load_font(29, bold=True)
    f_sub = load_font(15, bold=False)
    f_title = load_font(16, bold=True)
    f_body = load_font(13.5, bold=False)
    f_lbl = load_font(11.5, bold=True)

    # Header
    d.rectangle([0, 0, S(W), S(74)], fill=(14, 24, 40))
    d.line([(0, S(74)), (S(W), S(74))], fill=(46, 74, 108), width=S(2))
    d.text((S(28), S(12)), "WOURI SHIELD — SYSTEM ARCHITECTURE", fill=TEXT_MAIN, font=f_h1)
    d.text((S(28), S(47)), "Douala Flood Rescue & Adaptive AI Command  |  Team Gradient Ascent (Dimitri Tchaheu Tchaheu & Ngongbi Laison Chiabi)", fill=TEXT_MUTED, font=f_sub)

    # 1. Presentation & UI Layer (Left Column)
    draw_box(
        d,
        (24, 98, 344, 428),
        "PRESENTATION & UI (ui/ + i18n.py)",
        [
            "• app.py — 5 Interactive Screens",
            "  Menu, Districts, Gameplay, AI Lab, Eval",
            "  Smart Click, F11 Fullscreen, Auto-Flood",
            "• water_fx.py — 60 FPS Visual Engine",
            "  4-tier depth, building submersion,",
            "  waves, wakes, rain & casualty FX",
            "• assets.py — SVG/PNG Cache Loader",
            "• audio.py — CC0 Music, Rain & SFX",
            "• i18n.py — Live Bilingual FR / EN",
            "  Explainable HUD + Object Hover Cards",
        ],
        COL_UI,
        title_f=f_title,
        body_f=f_body,
    )

    # 2. Core Simulation Engine (Center Top)
    draw_box(
        d,
        (456, 98, 792, 372),
        "CORE GAME ENGINE (core/)",
        [
            "• game_state.py — Turn Loop & Rules",
            "  Player Actions (Dike, Drain, Override)",
            "  Pickup/Shelter Scoring, Session Logs",
            "• grid.py — 16x11 Douala Hydrology",
            "  Rainfall, Wouri Tide, Canals, Dikes,",
            "  Clogged vs Cleared Drains, Flow",
            "  Water-Only Nav (>=18%), Lethal (>=85%)",
            "• entities.py — Tile, Boat, AIPlan,",
            "  FieldTip, CampaignState, Summary",
        ],
        COL_CORE,
        title_f=f_title,
        body_f=f_body,
    )

    # 3. AI Decision & Prediction Layer (Right Column)
    draw_box(
        d,
        (924, 98, 1256, 444),
        "AI PLANNING & ML LAYER (ai/)",
        [
            "• base.py — Shared BaseAI Interface",
            "  Water-only BFS & Risk-Weighted A*",
            "• baseline.py — Baselines",
            "  RandomBaselineAI (benchmark)",
            "  Tier 0: GreedyBaselineAI (nearest)",
            "• risk_planner.py — Tier 1 AI",
            "  Risk A* (avoids 2 MP deep water)",
            "  Submersion urgency scoring",
            "• ml_coordinator.py — Tier 2 AI",
            "  scikit-learn RandomForest (T+3)",
            "  13 hydro features (R² = 0.9978)",
            "  Hungarian Multi-Boat Assignment",
            "  Live Heatmap + Field Action Tip",
        ],
        COL_AI,
        title_f=f_title,
        body_f=f_body,
    )

    # 4. Data, Config & Asset Pipeline (Bottom Left)
    draw_box(
        d,
        (24, 504, 412, 688),
        "CONFIG & ASSET PIPELINE",
        [
            "• config/settings.json — Physics, Costs, AP",
            "• config/levels/*.json — 3 Douala Maps",
            "  Makepe · Ndogpassi · Bonaberi (16x11)",
            "• assets/ — 21 SVGs, PNG Badges, CC0 Audio",
            "• tools/ — Reproducible SVG/PNG/SFX Scripts",
        ],
        COL_DATA,
        title_f=f_title,
        body_f=f_body,
    )

    # 5. Evaluation & Quality Assurance (Bottom Center-Right)
    draw_box(
        d,
        (468, 504, 1256, 688),
        "EVALUATION & AUTOMATED TESTING (eval/ + tests/)",
        [
            "• eval/benchmark.py — Headless Multi-Seed Evaluation (12 seeds x 3 Douala maps, 2 boats)",
            "  Random (42.2%)  ->  Tier 0 Greedy (64.2%)  ->  Tier 1 Risk A* (71.3%)  ->  Tier 2 ML+MA (71.6%, 66.7% wins)",
            "• eval/benchmark_results.json — Cached Quantitative Metrics Displayed Live in UI",
            "• tests/test_core.py & tests/test_ui_smoke.py — 13 Automated unittest Checks",
            "  Verifies water-only nav, 85% lethal threshold, drains/dikes, ML R², FR/EN UI, auto-flood & casualty FX",
        ],
        COL_EVAL,
        title_f=f_title,
        body_f=f_body,
    )

    # Clean Arrows Connecting All Layers (with breathing room around every pill)
    # UI <-> Core (gap 344..456 = 112px)
    draw_arrow(d, (346, 198), (454, 198), COL_UI, "Actions / Turn", (0, -24), f_lbl)
    draw_arrow(d, (454, 286), (346, 286), COL_CORE, "State & FX", (0, 24), f_lbl)

    # Core <-> AI (gap 792..924 = 132px)
    draw_arrow(d, (794, 198), (922, 198), COL_CORE, "Grid & Boats", (0, -24), f_lbl)
    draw_arrow(d, (922, 286), (794, 286), COL_AI, "AIPlan + Heatmap", (0, 24), f_lbl)

    # Config/Assets -> UI & Core
    draw_arrow(d, (184, 502), (184, 430), COL_DATA, "SVG / Audio", (58, 0), f_lbl)
    draw_arrow(d, (414, 524), (534, 374), COL_DATA, "JSON Maps", (-50, -6), f_lbl)

    # Core & AI -> Eval/Tests
    draw_arrow(d, (640, 374), (640, 502), COL_EVAL, "Headless Sim", (62, 0), f_lbl)
    draw_arrow(d, (1090, 446), (1090, 502), COL_EVAL, "4 AI Tiers", (52, 0), f_lbl)

    final_img = img.resize((W, H), Image.Resampling.LANCZOS)
    final_img.save(OUT)
    print(f"Generated Architecture Diagram: {OUT} ({OUT.stat().st_size} bytes)")


if __name__ == "__main__":
    main()
