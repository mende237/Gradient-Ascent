"""CC0 Audio manager for background music, rain ambiance, and UI/gameplay SFX."""

from __future__ import annotations

from pathlib import Path
from typing import Dict, Optional

import pygame

AUDIO_DIR = Path(__file__).resolve().parent.parent.parent / "assets" / "audio"


class AudioManager:
    def __init__(self, enabled: bool = True) -> None:
        self.enabled = enabled
        self.ready = False
        self.sfx: Dict[str, pygame.mixer.Sound] = {}
        self.rain_channel: Optional[pygame.mixer.Channel] = None
        self.rain_sound: Optional[pygame.mixer.Sound] = None
        self.current_music: Optional[str] = None

        try:
            if not pygame.mixer.get_init():
                pygame.mixer.init(frequency=44100, size=-16, channels=2, buffer=512)
            self.ready = True
            self._load_sounds()
        except Exception:
            self.ready = False

    def _load_sounds(self) -> None:
        sfx_names = [
            "click",
            "select",
            "confirm",
            "build_dike",
            "clear_drain",
            "override",
            "turn_end",
            "alert",
            "casualty",
            "upgrade",
            "victory",
            "defeat",
        ]
        for name in sfx_names:
            p = AUDIO_DIR / f"{name}.wav"
            if p.exists():
                try:
                    snd = pygame.mixer.Sound(str(p))
                    snd.set_volume(0.68 if name == "casualty" else 0.45)
                    self.sfx[name] = snd
                except Exception:
                    pass
        rain_p = AUDIO_DIR / "rain_ambient.wav"
        if rain_p.exists():
            try:
                self.rain_sound = pygame.mixer.Sound(str(rain_p))
                self.rain_sound.set_volume(0.18)
            except Exception:
                pass

    def toggle(self) -> bool:
        self.enabled = not self.enabled
        if not self.ready:
            return self.enabled
        if not self.enabled:
            try:
                pygame.mixer.music.pause()
                if self.rain_channel:
                    self.rain_channel.pause()
            except Exception:
                pass
        else:
            try:
                if self.current_music:
                    pygame.mixer.music.unpause()
                if self.rain_channel:
                    self.rain_channel.unpause()
            except Exception:
                pass
        return self.enabled

    def play_sfx(self, name: str) -> None:
        if not self.enabled or not self.ready:
            return
        snd = self.sfx.get(name)
        if snd:
            try:
                snd.play()
            except Exception:
                pass

    def play_music(self, filename: str, volume: float = 0.28) -> None:
        if not self.ready:
            return
        if self.current_music == filename:
            return
        p = AUDIO_DIR / filename
        if not p.exists():
            return
        try:
            pygame.mixer.music.load(str(p))
            pygame.mixer.music.set_volume(volume)
            pygame.mixer.music.play(-1)
            self.current_music = filename
            if not self.enabled:
                pygame.mixer.music.pause()
        except Exception:
            pass

    def set_rain(self, active: bool) -> None:
        if not self.ready or self.rain_sound is None:
            return
        try:
            if active:
                if self.rain_channel is None or not self.rain_channel.get_busy():
                    self.rain_channel = self.rain_sound.play(loops=-1)
                if self.rain_channel and not self.enabled:
                    self.rain_channel.pause()
            else:
                if self.rain_channel:
                    self.rain_channel.stop()
        except Exception:
            pass
