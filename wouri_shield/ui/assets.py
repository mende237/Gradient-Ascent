"""SVG and PNG asset loader with size caching for Pygame 2.6+."""

from __future__ import annotations

from pathlib import Path
from typing import Dict, Tuple

import pygame

ROOT = Path(__file__).resolve().parent.parent.parent
SVG_DIR = ROOT / "assets" / "svg"
IMG_DIR = ROOT / "assets" / "images"


class AssetManager:
    def __init__(self) -> None:
        self._cache: Dict[Tuple[str, Tuple[int, int]], pygame.Surface] = {}
        self._raw_cache: Dict[str, pygame.Surface] = {}

    def _load_raw(self, path: Path) -> pygame.Surface:
        key = str(path)
        if key not in self._raw_cache:
            surf = pygame.image.load(key)
            if pygame.display.get_surface() is not None:
                surf = surf.convert_alpha()
            self._raw_cache[key] = surf
        return self._raw_cache[key]

    def svg(self, name: str, size: Tuple[int, int]) -> pygame.Surface:
        fname = name if name.endswith(".svg") else f"{name}.svg"
        key = (f"svg:{fname}", size)
        if key not in self._cache:
            raw = self._load_raw(SVG_DIR / fname)
            self._cache[key] = pygame.transform.smoothscale(raw, size)
        return self._cache[key]

    def image(self, name: str, size: Tuple[int, int] | None = None) -> pygame.Surface:
        key = (f"img:{name}", size or (0, 0))
        if key not in self._cache:
            raw = self._load_raw(IMG_DIR / name)
            self._cache[key] = pygame.transform.smoothscale(raw, size) if size else raw
        return self._cache[key]
