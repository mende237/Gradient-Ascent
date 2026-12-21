"""Generate crisp, supersampled PNG sprites for rescue boat passenger counter badges."""

from pathlib import Path
from PIL import Image, ImageDraw

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "assets" / "images" / "boat_badges"
OUT.mkdir(parents=True, exist_ok=True)


def make_badge_frame(filename: str, accent_rgb, is_full: bool = False):
    # 4x supersampled (256 x 84 -> 64 x 21 crisp anti-aliased PNG with proper alpha compositing!)
    W, H = 256, 84
    img = Image.new("RGBA", (W, H), (0, 0, 0, 0))

    # 1. Soft drop shadow layer
    shadow = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    ImageDraw.Draw(shadow).rounded_rectangle([6, 12, W - 4, H - 2], radius=24, fill=(4, 10, 20, 165))
    img = Image.alpha_composite(img, shadow)

    # 2. Main dark metallic capsule body + colored accent border
    body = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    bd = ImageDraw.Draw(body)
    body_col = (12, 44, 34, 244) if is_full else (12, 21, 36, 242)
    border_col = (52, 211, 153, 255) if is_full else (*accent_rgb, 255)
    bd.rounded_rectangle([4, 4, W - 8, H - 10], radius=22, fill=body_col, outline=border_col, width=6)
    # Left colored ID tab
    bd.rounded_rectangle([10, 10, 74, H - 16], radius=15, fill=(*accent_rgb, 255))
    img = Image.alpha_composite(img, body)

    # 3. Subtle translucent glass top sheen (alpha-composited!)
    sheen = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    sd = ImageDraw.Draw(sheen)
    sd.rounded_rectangle([14, 11, W - 18, 28], radius=9, fill=(255, 255, 255, 34))
    img = Image.alpha_composite(img, sheen)

    img = img.resize((64, 21), Image.Resampling.LANCZOS)
    img.save(OUT / filename)


def make_pip(filename: str, fill_rgba, rim_rgba):
    S = 32
    img = Image.new("RGBA", (S, S), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    d.ellipse([3, 3, S - 3, S - 3], fill=fill_rgba, outline=rim_rgba, width=3)
    shine = Image.new("RGBA", (S, S), (0, 0, 0, 0))
    ImageDraw.Draw(shine).ellipse([8, 7, 17, 15], fill=(255, 255, 255, 115))
    img = Image.alpha_composite(img, shine)
    img = img.resize((8, 8), Image.Resampling.LANCZOS)
    img.save(OUT / filename)


def main():
    make_badge_frame("boat_badge_1.png", (245, 158, 11), is_full=False)   # Boat #1 Amber
    make_badge_frame("boat_badge_2.png", (34, 211, 238), is_full=False)   # Boat #2 Cyan
    make_badge_frame("boat_badge_3.png", (244, 114, 182), is_full=False)  # Boat #3 Rose
    make_badge_frame("boat_badge_full.png", (34, 197, 94), is_full=True)  # Full Emerald glow

    make_pip("pip_empty.png", (30, 41, 59, 255), (71, 85, 105, 255))
    make_pip("pip_std.png", (250, 204, 21, 255), (254, 249, 195, 255))
    make_pip("pip_vuln.png", (248, 113, 113, 255), (254, 226, 226, 255))
    print(f"Generated 7 high-DPI alpha-composited PNG boat badges in {OUT}")


if __name__ == "__main__":
    main()
