"""Build a cohesive, scalable SVG vector asset library for Wouri Shield (Douala Flood Rescue).
All SVGs are designed for direct loading in Pygame 2.6+ (SDL_image nanosvg compatible).
"""

from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SVG_DIR = ROOT / "assets" / "svg"
SVG_DIR.mkdir(parents=True, exist_ok=True)


def wrap_svg(body: str, size: int = 128) -> str:
    return (
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{size}" height="{size}" '
        f'viewBox="0 0 {size} {size}">\n{body}\n</svg>\n'
    )


ASSETS = {
    # ------------------------------------------------------------------
    # TERRAIN TILES (Harmonious Douala Cartographic Strategy Palette)
    # ------------------------------------------------------------------
    "tile_urban.svg": wrap_svg("""
  <rect width="128" height="128" fill="#2c3a4b"/>
  <rect x="4" y="4" width="120" height="120" rx="8" fill="#344458"/>
  <rect x="8" y="8" width="112" height="112" rx="6" fill="none" stroke="#42556d" stroke-width="2" opacity="0.6"/>
  <path d="M 16 112 L 112 112" stroke="#222e3d" stroke-width="2" opacity="0.5"/>
  <circle cx="20" cy="20" r="2.5" fill="#475b75" opacity="0.6"/>
  <circle cx="108" cy="108" r="2.5" fill="#475b75" opacity="0.6"/>
"""),

    "tile_highground.svg": wrap_svg("""
  <rect width="128" height="128" fill="#24473d"/>
  <rect x="4" y="4" width="120" height="120" rx="10" fill="#2c594c"/>
  <rect x="12" y="12" width="104" height="104" rx="14" fill="#356b5b" opacity="0.85"/>
  <rect x="22" y="22" width="84" height="84" rx="16" fill="#3f7c6a" opacity="0.7"/>
  <path d="M 52 34 L 64 24 L 76 34" fill="none" stroke="#86efac" stroke-width="3" stroke-linecap="round" stroke-linejoin="round" opacity="0.45"/>
"""),

    "tile_park.svg": wrap_svg("""
  <rect width="128" height="128" fill="#234538"/>
  <rect x="4" y="4" width="120" height="120" rx="8" fill="#295242"/>
  <!-- Palm tree 1 shadow & canopy -->
  <circle cx="42" cy="46" r="22" fill="#132920" opacity="0.45"/>
  <g transform="translate(38,40)">
    <ellipse cx="0" cy="-14" rx="6" ry="15" fill="#228b5a"/>
    <ellipse cx="0" cy="14" rx="6" ry="15" fill="#1d7a4e"/>
    <ellipse cx="-14" cy="0" rx="15" ry="6" fill="#1e8052"/>
    <ellipse cx="14" cy="0" rx="15" ry="6" fill="#2ea069"/>
    <ellipse cx="-10" cy="-10" rx="12" ry="5" transform="rotate(45 -10 -10)" fill="#34b375"/>
    <ellipse cx="10" cy="10" rx="12" ry="5" transform="rotate(45 10 10)" fill="#1c7349"/>
    <ellipse cx="10" cy="-10" rx="12" ry="5" transform="rotate(-45 10 -10)" fill="#3bc482"/>
    <ellipse cx="-10" cy="10" rx="12" ry="5" transform="rotate(-45 -10 10)" fill="#228b5a"/>
    <circle cx="0" cy="0" r="5" fill="#7c4a26"/>
  </g>
  <!-- Palm tree 2 shadow & canopy -->
  <circle cx="94" cy="92" r="18" fill="#132920" opacity="0.45"/>
  <g transform="translate(90,87)">
    <ellipse cx="0" cy="-11" rx="5" ry="12" fill="#2ea069"/>
    <ellipse cx="0" cy="11" rx="5" ry="12" fill="#1c7349"/>
    <ellipse cx="-11" cy="0" rx="12" ry="5" fill="#228b5a"/>
    <ellipse cx="11" cy="0" rx="12" ry="5" fill="#34b375"/>
    <circle cx="0" cy="0" r="4" fill="#7c4a26"/>
  </g>
  <!-- Small tropical shrub -->
  <circle cx="92" cy="34" r="10" fill="#1c6e47" opacity="0.8"/>
  <circle cx="89" cy="31" r="6" fill="#34b375" opacity="0.7"/>
"""),

    "tile_road_h.svg": wrap_svg("""
  <rect width="128" height="128" fill="#3c4d63"/>
  <!-- Sidewalk curbs -->
  <rect x="0" y="12" width="128" height="104" fill="#1e293b"/>
  <rect x="0" y="10" width="128" height="6" fill="#52657d"/>
  <rect x="0" y="112" width="128" height="6" fill="#52657d"/>
  <!-- Lane edge lines -->
  <line x1="0" y1="22" x2="128" y2="22" stroke="#64748b" stroke-width="2" opacity="0.5"/>
  <line x1="0" y1="106" x2="128" y2="106" stroke="#64748b" stroke-width="2" opacity="0.5"/>
  <!-- Warm dashed centerline -->
  <rect x="10" y="61" width="24" height="6" rx="2" fill="#eab308" opacity="0.85"/>
  <rect x="52" y="61" width="24" height="6" rx="2" fill="#eab308" opacity="0.85"/>
  <rect x="94" y="61" width="24" height="6" rx="2" fill="#eab308" opacity="0.85"/>
"""),

    "tile_road_v.svg": wrap_svg("""
  <rect width="128" height="128" fill="#3c4d63"/>
  <rect x="12" y="0" width="104" height="128" fill="#1e293b"/>
  <rect x="10" y="0" width="6" height="128" fill="#52657d"/>
  <rect x="112" y="0" width="6" height="128" fill="#52657d"/>
  <line x1="22" y1="0" x2="22" y2="128" stroke="#64748b" stroke-width="2" opacity="0.5"/>
  <line x1="106" y1="0" x2="106" y2="128" stroke="#64748b" stroke-width="2" opacity="0.5"/>
  <rect x="61" y="10" width="6" height="24" rx="2" fill="#eab308" opacity="0.85"/>
  <rect x="61" y="52" width="6" height="24" rx="2" fill="#eab308" opacity="0.85"/>
  <rect x="61" y="94" width="6" height="24" rx="2" fill="#eab308" opacity="0.85"/>
"""),

    "tile_road_cross.svg": wrap_svg("""
  <rect width="128" height="128" fill="#3c4d63"/>
  <rect x="12" y="0" width="104" height="128" fill="#1e293b"/>
  <rect x="0" y="12" width="128" height="104" fill="#1e293b"/>
  <!-- Corner sidewalk radii -->
  <rect x="0" y="0" width="14" height="14" fill="#52657d"/>
  <rect x="114" y="0" width="14" height="14" fill="#52657d"/>
  <rect x="0" y="114" width="14" height="14" fill="#52657d"/>
  <rect x="114" y="114" width="14" height="14" fill="#52657d"/>
  <!-- Crosswalk stripes -->
  <rect x="26" y="8" width="10" height="14" rx="1" fill="#cbd5e1" opacity="0.45"/>
  <rect x="48" y="8" width="10" height="14" rx="1" fill="#cbd5e1" opacity="0.45"/>
  <rect x="70" y="8" width="10" height="14" rx="1" fill="#cbd5e1" opacity="0.45"/>
  <rect x="92" y="8" width="10" height="14" rx="1" fill="#cbd5e1" opacity="0.45"/>
  <rect x="26" y="106" width="10" height="14" rx="1" fill="#cbd5e1" opacity="0.45"/>
  <rect x="48" y="106" width="10" height="14" rx="1" fill="#cbd5e1" opacity="0.45"/>
  <rect x="70" y="106" width="10" height="14" rx="1" fill="#cbd5e1" opacity="0.45"/>
  <rect x="92" y="106" width="10" height="14" rx="1" fill="#cbd5e1" opacity="0.45"/>
  <circle cx="64" cy="64" r="6" fill="#334155"/>
"""),

    "tile_estuary.svg": wrap_svg("""
  <defs>
    <linearGradient id="wgrad" x1="0" y1="0" x2="0" y2="1">
      <stop offset="0%" stop-color="#0d4a70"/>
      <stop offset="100%" stop-color="#083352"/>
    </linearGradient>
  </defs>
  <rect width="128" height="128" fill="url(#wgrad)"/>
  <path d="M 10 30 Q 32 22 54 30 T 98 30" fill="none" stroke="#38bdf8" stroke-width="3" stroke-linecap="round" opacity="0.35"/>
  <path d="M 28 68 Q 52 60 76 68 T 120 68" fill="none" stroke="#7dd3fc" stroke-width="2.5" stroke-linecap="round" opacity="0.28"/>
  <path d="M 6 102 Q 30 94 54 102 T 102 102" fill="none" stroke="#38bdf8" stroke-width="3" stroke-linecap="round" opacity="0.32"/>
"""),

    "tile_shoreline.svg": wrap_svg("""
  <defs>
    <linearGradient id="sgrad" x1="0" y1="0" x2="0" y2="1">
      <stop offset="0%" stop-color="#0f5c87"/>
      <stop offset="100%" stop-color="#0b4366"/>
    </linearGradient>
  </defs>
  <rect width="128" height="128" fill="url(#sgrad)"/>
  <!-- Concrete Wouri riverbank quay along top edge -->
  <rect x="0" y="0" width="128" height="28" fill="#475569"/>
  <rect x="0" y="24" width="128" height="8" fill="#334155"/>
  <line x1="0" y1="22" x2="128" y2="22" stroke="#94a3b8" stroke-width="2" opacity="0.55"/>
  <!-- Quay bollards -->
  <circle cx="24" cy="12" r="5" fill="#cbd5e1"/>
  <circle cx="104" cy="12" r="5" fill="#cbd5e1"/>
  <!-- Shoreline foam ripples -->
  <path d="M 4 40 Q 28 34 52 40 T 100 40 T 126 40" fill="none" stroke="#bae6fd" stroke-width="3" stroke-linecap="round" opacity="0.55"/>
  <path d="M 16 74 Q 44 66 72 74 T 118 74" fill="none" stroke="#38bdf8" stroke-width="2.5" stroke-linecap="round" opacity="0.32"/>
  <path d="M 10 106 Q 36 98 62 106 T 112 106" fill="none" stroke="#38bdf8" stroke-width="2.5" stroke-linecap="round" opacity="0.28"/>
"""),

    "tile_canal.svg": wrap_svg("""
  <!-- Douala concrete stormwater drainage canal (navigable waterway) -->
  <rect width="128" height="128" fill="#3c4f65"/>
  <rect x="6" y="6" width="116" height="116" rx="10" fill="#1e3a52"/>
  <rect x="11" y="11" width="106" height="106" rx="8" fill="#0c547a"/>
  <!-- Inner wet channel sheen -->
  <rect x="16" y="16" width="96" height="96" rx="6" fill="#0f6996" opacity="0.72"/>
  <!-- Subtle concrete rim bevels -->
  <rect x="6" y="6" width="116" height="116" rx="10" fill="none" stroke="#64748b" stroke-width="3" opacity="0.7"/>
  <!-- Gentle current lines -->
  <path d="M 26 40 Q 48 34 70 40 T 104 40" fill="none" stroke="#7dd3fc" stroke-width="3" stroke-linecap="round" opacity="0.45"/>
  <path d="M 24 86 Q 48 80 72 86 T 106 86" fill="none" stroke="#bae6fd" stroke-width="2.5" stroke-linecap="round" opacity="0.35"/>
"""),

    "casualty.svg": wrap_svg("""
  <!-- Drowning casualty alert marker (when water >= lethal 85% threshold) -->
  <circle cx="64" cy="64" r="50" fill="#7f1d1d" opacity="0.68"/>
  <circle cx="64" cy="64" r="40" fill="#991b1b" stroke="#fca5a5" stroke-width="5"/>
  <!-- Crisp stark X / skull-cross emblem -->
  <line x1="44" y1="44" x2="84" y2="84" stroke="#ffffff" stroke-width="11" stroke-linecap="round"/>
  <line x1="84" y1="44" x2="44" y2="84" stroke="#ffffff" stroke-width="11" stroke-linecap="round"/>
"""),

    # ------------------------------------------------------------------
    # BUILDINGS & LANDMARKS (Douala Architecture + Tactical Landmarks)
    # ------------------------------------------------------------------
    "house_terracotta.svg": wrap_svg("""
  <!-- Soft drop shadow -->
  <rect x="20" y="26" width="94" height="86" rx="10" fill="#09111e" opacity="0.45"/>
  <!-- House wall base -->
  <rect x="16" y="18" width="94" height="86" rx="9" fill="#7c2d12"/>
  <!-- Upper sunlit corrugated terracotta roof -->
  <path d="M 20 22 L 106 22 L 106 61 L 20 61 Z" fill="#d96b38"/>
  <!-- Lower shaded roof slope -->
  <path d="M 20 61 L 106 61 L 106 100 L 20 100 Z" fill="#b44d24"/>
  <!-- Corrugated metal ribs -->
  <g stroke="#7c2d12" stroke-width="2" opacity="0.45">
    <line x1="34" y1="22" x2="34" y2="100"/>
    <line x1="48" y1="22" x2="48" y2="100"/>
    <line x1="62" y1="22" x2="62" y2="100"/>
    <line x1="76" y1="22" x2="76" y2="100"/>
    <line x1="90" y1="22" x2="90" y2="100"/>
  </g>
  <!-- Crisp roof ridge -->
  <rect x="18" y="57" width="90" height="8" rx="3" fill="#f59e6c"/>
  <rect x="18" y="61" width="90" height="4" rx="2" fill="#7c2d12" opacity="0.6"/>
  <!-- Outline -->
  <rect x="18" y="20" width="90" height="82" rx="8" fill="none" stroke="#431407" stroke-width="4"/>
"""),

    "house_zinc.svg": wrap_svg("""
  <!-- Soft drop shadow -->
  <rect x="22" y="24" width="90" height="88" rx="10" fill="#09111e" opacity="0.45"/>
  <!-- Modern Douala multi-unit flat/zinc roof -->
  <rect x="18" y="18" width="90" height="86" rx="8" fill="#475569" stroke="#1e293b" stroke-width="4"/>
  <rect x="25" y="25" width="76" height="72" rx="5" fill="#64748b"/>
  <!-- Roof ribs -->
  <g stroke="#475569" stroke-width="2" opacity="0.55">
    <line x1="38" y1="25" x2="38" y2="97"/>
    <line x1="51" y1="25" x2="51" y2="97"/>
    <line x1="64" y1="25" x2="64" y2="97"/>
    <line x1="77" y1="25" x2="77" y2="97"/>
    <line x1="90" y1="25" x2="90" y2="97"/>
  </g>
  <!-- Water tank & rooftop skylight -->
  <circle cx="84" cy="44" r="11" fill="#0ea5e9" stroke="#0c4a6e" stroke-width="3"/>
  <circle cx="81" cy="41" r="4" fill="#7dd3fc" opacity="0.7"/>
  <rect x="34" y="64" width="26" height="20" rx="3" fill="#334155" stroke="#94a3b8" stroke-width="2"/>
  <rect x="38" y="68" width="18" height="12" rx="2" fill="#fef08a" opacity="0.65"/>
"""),

    "clinic.svg": wrap_svg("""
  <!-- Drop shadow -->
  <rect x="18" y="24" width="96" height="90" rx="12" fill="#09111e" opacity="0.5"/>
  <!-- Main crisp white hospital/dispensary building -->
  <rect x="14" y="16" width="96" height="92" rx="12" fill="#e2e8f0" stroke="#334155" stroke-width="4"/>
  <rect x="22" y="24" width="80" height="76" rx="8" fill="#f8fafc"/>
  <!-- Red emergency roof trim -->
  <rect x="14" y="16" width="96" height="12" rx="6" fill="#dc2626"/>
  <!-- Bold Red Cross Emblem -->
  <circle cx="62" cy="64" r="28" fill="#fee2e2" stroke="#fca5a5" stroke-width="2"/>
  <rect x="53" y="44" width="18" height="40" rx="3" fill="#dc2626"/>
  <rect x="42" y="55" width="40" height="18" rx="3" fill="#dc2626"/>
"""),

    "shelter.svg": wrap_svg("""
  <!-- Safe green ambient halo -->
  <circle cx="64" cy="64" r="58" fill="#10b981" opacity="0.18"/>
  <!-- Concrete terrace shadow & foundation + dock pier -->
  <rect x="16" y="19" width="100" height="96" rx="10" fill="#061614" opacity="0.5"/>
  <rect x="14" y="14" width="100" height="96" rx="8" fill="#475569" stroke="#1e293b" stroke-width="3"/>
  <rect x="46" y="102" width="36" height="16" rx="3" fill="#94a3b8" stroke="#1e293b" stroke-width="2.5"/>
  <!-- Main pitched emerald shelter roof -->
  <rect x="21" y="21" width="86" height="62" rx="6" fill="#064e3b" stroke="#022c22" stroke-width="3"/>
  <rect x="24" y="24" width="80" height="28" rx="4" fill="#10b981"/>
  <rect x="24" y="51" width="80" height="29" rx="4" fill="#059669"/>
  <rect x="23" y="49" width="82" height="6" rx="2" fill="#6ee7b7"/>
  <!-- Off-grid rooftop solar panel -->
  <rect x="29" y="28" width="26" height="18" rx="2" fill="#0284c7" stroke="#e0f2fe" stroke-width="1.8"/>
  <!-- Relief entrance canopy -->
  <rect x="35" y="85" width="58" height="17" rx="4" fill="#f1f5f9" stroke="#0f766e" stroke-width="2.5"/>
  <!-- Safe Haven Emblem -->
  <circle cx="79" cy="54" r="17" fill="#064e3b" stroke="#ecfdf5" stroke-width="2.5"/>
  <path d="M 79 44 L 89 52 L 86 52 L 86 63 L 72 63 L 72 52 L 69 52 Z" fill="#ffffff"/>
  <rect x="76" y="56" width="6" height="7" fill="#10b981"/>
  <!-- Dock beacons -->
  <circle cx="38" cy="103" r="4" fill="#fde047" stroke="#92400e" stroke-width="1.5"/>
  <circle cx="90" cy="103" r="4" fill="#fde047" stroke="#92400e" stroke-width="1.5"/>
"""),

    "icon_smart.svg": wrap_svg("""
  <!-- Sleek tactical Smart-Click crosshair/pointer icon -->
  <circle cx="64" cy="64" r="52" fill="#0e7490" opacity="0.28"/>
  <circle cx="64" cy="64" r="42" fill="none" stroke="#22d3ee" stroke-width="5" stroke-dasharray="14 8"/>
  <path d="M 42 32 L 92 60 L 68 68 L 60 94 Z" fill="#e0f2fe" stroke="#083344" stroke-width="4" stroke-linejoin="round"/>
  <circle cx="92" cy="34" r="9" fill="#facc15" stroke="#083344" stroke-width="3"/>
"""),

    "icon_capacity.svg": wrap_svg("""
  <!-- Boat Passenger Capacity +2 icon (twin life-vest seats) -->
  <rect x="14" y="20" width="100" height="88" rx="16" fill="#0f2942" stroke="#38bdf8" stroke-width="4"/>
  <circle cx="46" cy="48" r="12" fill="#fde047"/>
  <path d="M 28 84 C 28 69 36 63 46 63 C 56 63 64 69 64 84 Z" fill="#f59e0b"/>
  <circle cx="82" cy="48" r="12" fill="#fecaca"/>
  <path d="M 64 84 C 64 69 72 63 82 63 C 92 63 100 69 100 84 Z" fill="#ef4444"/>
  <circle cx="98" cy="30" r="16" fill="#10b981" stroke="#ffffff" stroke-width="3"/>
  <rect x="95" y="21" width="6" height="18" rx="2" fill="#ffffff"/>
  <rect x="89" y="27" width="18" height="6" rx="2" fill="#ffffff"/>
"""),

    # ------------------------------------------------------------------
    # ENTITIES & INFRASTRUCTURE (Boat, Dike, Drains, Citizens)
    # ------------------------------------------------------------------
    "boat.svg": wrap_svg("""
  <!-- Subtle water wake behind stern -->
  <path d="M 42 104 L 28 124 M 86 104 L 100 124" stroke="#bae6fd" stroke-width="4" stroke-linecap="round" opacity="0.65"/>
  <path d="M 52 110 L 46 124 M 76 110 L 82 124" stroke="#e0f2fe" stroke-width="3" stroke-linecap="round" opacity="0.5"/>
  <!-- Drop shadow -->
  <ellipse cx="67" cy="64" rx="34" ry="48" fill="#082032" opacity="0.45"/>
  <!-- Inflatable orange zodiac hull -->
  <path d="M 64 10 C 86 14 98 34 98 56 L 96 96 C 96 106 86 112 76 112 L 52 112 C 42 112 32 106 32 96 L 30 56 C 30 34 42 14 64 10 Z"
        fill="#f97316" stroke="#431407" stroke-width="4.5"/>
  <!-- Highlight along left pontoon -->
  <path d="M 40 52 C 40 36 48 24 60 19" fill="none" stroke="#fdba74" stroke-width="4" stroke-linecap="round" opacity="0.8"/>
  <!-- Inner deck -->
  <path d="M 64 24 C 78 27 84 40 84 56 L 84 94 L 44 94 L 44 56 C 44 40 50 27 64 24 Z"
        fill="#f8fafc" stroke="#334155" stroke-width="3"/>
  <!-- Benches -->
  <rect x="47" y="49" width="34" height="10" rx="3" fill="#b45309" stroke="#451a03" stroke-width="2"/>
  <rect x="47" y="75" width="34" height="10" rx="3" fill="#b45309" stroke="#451a03" stroke-width="2"/>
  <!-- Rescue cross at bow -->
  <rect x="60" y="30" width="8" height="16" rx="1.5" fill="#dc2626"/>
  <rect x="56" y="34" width="16" height="8" rx="1.5" fill="#dc2626"/>
  <!-- Outboard engine -->
  <rect x="54" y="102" width="20" height="16" rx="4" fill="#334155" stroke="#0f172a" stroke-width="3"/>
"""),

    "dike.svg": wrap_svg("""
  <!-- Ground shadow -->
  <ellipse cx="64" cy="96" rx="52" ry="18" fill="#09111e" opacity="0.45"/>
  <!-- Bottom row sandbags -->
  <rect x="12" y="68" width="52" height="28" rx="13" fill="#b88948" stroke="#5c3d18" stroke-width="4"/>
  <rect x="64" y="68" width="52" height="28" rx="13" fill="#c69856" stroke="#5c3d18" stroke-width="4"/>
  <!-- Middle row sandbags -->
  <rect x="24" y="46" width="48" height="27" rx="12" fill="#d4a96a" stroke="#5c3d18" stroke-width="4"/>
  <rect x="56" y="46" width="48" height="27" rx="12" fill="#c99b59" stroke="#5c3d18" stroke-width="4"/>
  <!-- Top capstone sandbag -->
  <rect x="38" y="25" width="52" height="26" rx="12" fill="#e2bc82" stroke="#5c3d18" stroke-width="4"/>
  <!-- Seam highlights -->
  <line x1="48" y1="36" x2="80" y2="36" stroke="#fef3c7" stroke-width="3" stroke-linecap="round" opacity="0.6"/>
  <line x1="34" y1="58" x2="62" y2="58" stroke="#fef3c7" stroke-width="2.5" stroke-linecap="round" opacity="0.45"/>
  <line x1="24" y1="81" x2="52" y2="81" stroke="#fef3c7" stroke-width="2.5" stroke-linecap="round" opacity="0.35"/>
"""),

    "drain_clogged.svg": wrap_svg("""
  <!-- Shadow & recessed pit -->
  <rect x="18" y="20" width="92" height="92" rx="14" fill="#0f172a" stroke="#475569" stroke-width="4"/>
  <!-- Grate bars -->
  <g fill="#334155">
    <rect x="30" y="30" width="9" height="72" rx="3"/>
    <rect x="48" y="30" width="9" height="72" rx="3"/>
    <rect x="66" y="30" width="9" height="72" rx="3"/>
    <rect x="84" y="30" width="9" height="72" rx="3"/>
  </g>
  <!-- Debris & silt blockage -->
  <ellipse cx="48" cy="70" rx="24" ry="20" fill="#78350f" stroke="#451a03" stroke-width="3.5"/>
  <ellipse cx="78" cy="76" rx="22" ry="18" fill="#4d7c0f" stroke="#1a2e05" stroke-width="3.5"/>
  <ellipse cx="64" cy="52" rx="22" ry="17" fill="#b45309" stroke="#451a03" stroke-width="3.5"/>
  <!-- Plastic bottle / trash specks -->
  <rect x="52" y="48" width="14" height="7" rx="3" transform="rotate(-25 52 48)" fill="#cbd5e1"/>
  <rect x="70" y="68" width="12" height="6" rx="3" transform="rotate(20 70 68)" fill="#f87171"/>
  <!-- Bright Red Hazard Alert Badge -->
  <circle cx="98" cy="28" r="21" fill="#ef4444" stroke="#ffffff" stroke-width="4"/>
  <rect x="94" y="16" width="8" height="15" rx="3" fill="#ffffff"/>
  <circle cx="98" cy="38" r="4.5" fill="#ffffff"/>
"""),

    "drain_clear.svg": wrap_svg("""
  <!-- Recessed storm drain frame -->
  <rect x="18" y="20" width="92" height="92" rx="14" fill="#0c4a6e" stroke="#64748b" stroke-width="4"/>
  <!-- Flowing clean cyan water inside -->
  <rect x="26" y="28" width="76" height="76" rx="8" fill="#0284c7"/>
  <path d="M 32 52 Q 48 44 64 52 T 96 52" fill="none" stroke="#7dd3fc" stroke-width="4" stroke-linecap="round"/>
  <path d="M 32 76 Q 48 68 64 76 T 96 76" fill="none" stroke="#bae6fd" stroke-width="4" stroke-linecap="round"/>
  <!-- Clean metal grate bars over flowing water -->
  <g fill="#1e293b" opacity="0.88">
    <rect x="34" y="28" width="7" height="76" rx="2"/>
    <rect x="52" y="28" width="7" height="76" rx="2"/>
    <rect x="70" y="28" width="7" height="76" rx="2"/>
    <rect x="88" y="28" width="7" height="76" rx="2"/>
  </g>
  <!-- Emerald Check Badge -->
  <circle cx="98" cy="28" r="20" fill="#10b981" stroke="#ffffff" stroke-width="4"/>
  <path d="M 88 29 L 95 36 L 109 20" fill="none" stroke="#ffffff" stroke-width="5" stroke-linecap="round" stroke-linejoin="round"/>
"""),

    "citizen_marker.svg": wrap_svg("""
  <!-- High-visibility golden beacon halo -->
  <circle cx="64" cy="64" r="54" fill="#f59e0b" opacity="0.28"/>
  <circle cx="64" cy="64" r="42" fill="#0f172a" stroke="#fbbf24" stroke-width="5"/>
  <!-- Stylized resident figure -->
  <circle cx="64" cy="46" r="14" fill="#fef3c7"/>
  <path d="M 38 90 C 38 71 49 64 64 64 C 79 64 90 71 90 90 Z" fill="#f59e0b"/>
"""),
}


def main():
    for fname, content in ASSETS.items():
        (SVG_DIR / fname).write_text(content, encoding="utf-8")
    print(f"Generated {len(ASSETS)} SVG assets in {SVG_DIR}")

    # Verify Pygame 2.6 native SVG loading on every generated file!
    import os
    os.environ["SDL_VIDEODRIVER"] = "dummy"
    import pygame

    pygame.init()
    pygame.display.set_mode((1, 1))
    for fname in sorted(ASSETS):
        surf = pygame.image.load(str(SVG_DIR / fname)).convert_alpha()
        assert surf.get_size() == (128, 128), f"Unexpected size for {fname}: {surf.get_size()}"
    pygame.quit()
    print(f"Verified ALL {len(ASSETS)} SVG files load natively in Pygame 2.6!")


if __name__ == "__main__":
    main()
