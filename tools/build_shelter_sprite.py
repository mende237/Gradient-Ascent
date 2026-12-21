"""Generate a detailed, 4x supersampled top-down Civil Protection Shelter PNG (512->128px)."""

from pathlib import Path
from PIL import Image, ImageDraw

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "assets" / "images" / "shelter.png"


def main():
    S = 512
    img = Image.new("RGBA", (S, S), (0, 0, 0, 0))

    # 1. Soft emerald safe-zone ambient glow under the compound
    glow = Image.new("RGBA", (S, S), (0, 0, 0, 0))
    gd = ImageDraw.Draw(glow)
    gd.ellipse([24, 24, S - 24, S - 24], fill=(16, 185, 129, 44))
    gd.ellipse([52, 52, S - 52, S - 52], fill=(52, 211, 153, 40))
    img = Image.alpha_composite(img, glow)

    # 2. Ground drop shadow + elevated concrete courtyard pad
    base = Image.new("RGBA", (S, S), (0, 0, 0, 0))
    bd = ImageDraw.Draw(base)
    bd.rounded_rectangle([62, 76, 466, 468], radius=38, fill=(6, 20, 18, 165))
    # Concrete terrace foundation with crisp stone border
    bd.rounded_rectangle([54, 58, 454, 444], radius=32, fill=(51, 65, 85, 255), outline=(30, 41, 59, 255), width=8)
    bd.rounded_rectangle([68, 72, 440, 430], radius=24, fill=(71, 85, 105, 255))
    # Wooden/concrete boarding pier steps facing south toward the rescue canal dock
    bd.rounded_rectangle([188, 416, 320, 470], radius=12, fill=(148, 163, 184, 255), outline=(30, 41, 59, 255), width=6)
    for sy in (430, 444, 456):
        bd.line([(198, sy), (310, sy)], fill=(71, 85, 105, 255), width=4)
    img = Image.alpha_composite(img, base)

    # 3. Main Architectural Emergency Shelter Hall (pitched corrugated emerald-teal roof)
    hall = Image.new("RGBA", (S, S), (0, 0, 0, 0))
    hd = ImageDraw.Draw(hall)
    # Shadow of main roof
    hd.rounded_rectangle([94, 104, 424, 344], radius=24, fill=(6, 32, 24, 150))
    # Main building walls / eaves
    hd.rounded_rectangle([84, 88, 420, 332], radius=24, fill=(6, 78, 59, 255), outline=(4, 47, 46, 255), width=10)
    # Upper sunlit roof slope (bright emerald)
    hd.rounded_rectangle([94, 98, 410, 214], radius=16, fill=(16, 185, 129, 255))
    # Lower shaded roof slope (deep emerald)
    hd.rounded_rectangle([94, 206, 410, 322], radius=16, fill=(5, 150, 105, 255))
    # Subtle corrugated metal roof ribs
    for rx in range(118, 400, 26):
        hd.line([(rx, 102), (rx, 318)], fill=(4, 108, 78, 120), width=4)
    # Crisp sunlit metal roof ridge cap
    hd.rounded_rectangle([92, 198, 412, 220], radius=8, fill=(110, 231, 183, 255), outline=(6, 95, 70, 255), width=4)

    # Off-grid blue Solar Panel array mounted on upper-left roof slope (resilient city detail!)
    hd.rounded_rectangle([112, 114, 214, 184], radius=8, fill=(14, 116, 178, 255), outline=(224, 242, 254, 230), width=4)
    for sx in (146, 180):
        hd.line([(sx, 116), (sx, 182)], fill=(125, 211, 252, 200), width=3)
    hd.line([(114, 149), (212, 149)], fill=(125, 211, 252, 200), width=3)

    # Crisp White Civil Protection Relief Canopy / Entrance Porch (south front)
    hd.rounded_rectangle([140, 336, 368, 408], radius=16, fill=(241, 245, 249, 255), outline=(15, 118, 110, 255), width=7)
    hd.line([(148, 372), (360, 372)], fill=(203, 213, 225, 255), width=4)
    hd.line([(254, 342), (254, 402)], fill=(203, 213, 225, 255), width=4)
    img = Image.alpha_composite(img, hall)

    # 4. Crisp High-Contrast Civil Protection Safe Shield Emblem on the main roof
    emb = Image.new("RGBA", (S, S), (0, 0, 0, 0))
    ed = ImageDraw.Draw(emb)
    # Circular white helipad/safe emblem medallion on right/center roof
    cx, cy = 316, 222
    ed.ellipse([cx - 64, cy - 64, cx + 64, cy + 64], fill=(6, 78, 59, 235), outline=(240, 253, 244, 255), width=8)
    # Clean bold shield-house inside medallion
    ed.polygon(
        [(cx, cy - 38), (cx + 38, cy - 8), (cx + 28, cy - 8), (cx + 28, cy + 32), (cx - 28, cy + 32), (cx - 28, cy - 8), (cx - 38, cy - 8)],
        fill=(255, 255, 255, 255),
    )
    ed.rounded_rectangle([cx - 10, cy + 6, cx + 10, cy + 32], radius=4, fill=(16, 185, 129, 255))

    # Glowing amber landing-dock beacon lights on south quay corners
    for bx in (152, 356):
        ed.ellipse([bx - 18, 412 - 18, bx + 18, 412 + 18], fill=(250, 204, 21, 95))
        ed.ellipse([bx - 9, 412 - 9, bx + 9, 412 + 9], fill=(254, 240, 138, 255), outline=(146, 64, 14, 255), width=3)

    img = Image.alpha_composite(img, emb)

    # Downsample cleanly 4x -> 128x128 crisp anti-aliased PNG
    final = img.resize((128, 128), Image.Resampling.LANCZOS)
    OUT.parent.mkdir(parents=True, exist_ok=True)
    final.save(OUT)
    print(f"Generated architectural Shelter PNG: {OUT} ({OUT.stat().st_size} bytes)")


if __name__ == "__main__":
    main()
