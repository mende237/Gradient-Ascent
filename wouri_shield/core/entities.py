"""Core data structures for Wouri Shield (Douala Flood Rescue)."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Dict, List, Optional, Tuple

Coord = Tuple[int, int]


@dataclass
class Tile:
    x: int
    y: int
    terrain: str  # highground, urban, park, road_h, road_v, road_cross, shoreline, estuary
    elevation: float  # 0.0 (lowest) .. 1.0 (high ground)
    water: float = 0.0  # 0.0 (dry) .. 1.2 (submerged; >= 1.0 is critical)
    building: Optional[str] = None  # None, shelter, clinic, house_terracotta, house_zinc
    drain: Optional[str] = None  # None, clogged, clear
    dike_turns: int = 0
    residents: int = 0
    vulnerable: bool = False  # True for clinics/schools (2x credits & higher urgency)
    casualties: int = 0  # Residents drowned when water >= critical_water_level

    @property
    def has_dike(self) -> bool:
        return self.dike_turns > 0

    @property
    def is_shelter(self) -> bool:
        return self.building == "shelter"

    @property
    def is_estuary(self) -> bool:
        return self.terrain in ("estuary", "shoreline")

    @property
    def is_canal(self) -> bool:
        return self.terrain == "canal"

    @property
    def is_high_ground(self) -> bool:
        return self.terrain == "highground" or self.is_shelter

    def clone(self) -> "Tile":
        return Tile(
            x=self.x,
            y=self.y,
            terrain=self.terrain,
            elevation=self.elevation,
            water=self.water,
            building=self.building,
            drain=self.drain,
            dike_turns=self.dike_turns,
            residents=self.residents,
            vulnerable=self.vulnerable,
            casualties=self.casualties,
        )


@dataclass
class Boat:
    boat_id: int
    x: int
    y: int
    capacity: int = 4
    moves_per_turn: int = 3
    passengers_standard: int = 0
    passengers_vulnerable: int = 0
    facing: str = "N"  # N, S, E, W
    override_target: Optional[Coord] = None

    @property
    def pos(self) -> Coord:
        return (self.x, self.y)

    @property
    def passengers(self) -> int:
        return self.passengers_standard + self.passengers_vulnerable

    @property
    def free_seats(self) -> int:
        return max(0, self.capacity - self.passengers)

    @property
    def is_full(self) -> bool:
        return self.passengers >= self.capacity

    def clone(self) -> "Boat":
        return Boat(
            boat_id=self.boat_id,
            x=self.x,
            y=self.y,
            capacity=self.capacity,
            moves_per_turn=self.moves_per_turn,
            passengers_standard=self.passengers_standard,
            passengers_vulnerable=self.passengers_vulnerable,
            facing=self.facing,
            override_target=self.override_target,
        )


@dataclass
class BoatPlan:
    boat_id: int
    target: Optional[Coord]
    path: List[Coord] = field(default_factory=list)
    urgency_score: float = 0.0  # 0..100
    action_type: str = "idle"  # rescue, shelter, override, idle
    reason_en: str = ""
    reason_fr: str = ""
    is_override: bool = False


@dataclass
class FieldTip:
    action: str  # clear_drain | place_dike | none
    coord: Optional[Coord]
    reason_en: str
    reason_fr: str
    risk_reduction_pct: int = 0


@dataclass
class AIPlan:
    model_tier: int  # -1=Random, 0=Greedy, 1=RiskA*, 2=ML+MultiAgent
    model_name_en: str
    model_name_fr: str
    boat_plans: Dict[int, BoatPlan] = field(default_factory=dict)
    risk_heatmap_t3: Optional[List[List[float]]] = None  # [y][x] in 0..1
    field_tip: Optional[FieldTip] = None


@dataclass
class LevelSummary:
    level_id: str
    level_number: int
    district_name: str
    won: bool
    rescued: int
    lost: int
    total_residents: int
    survival_pct: float
    target_survival_pct: float
    standard_rescued: int
    clinic_rescued: int
    credits_from_standard: int
    credits_from_clinic: int
    completion_bonus: int
    total_credits_earned: int
    dikes_placed: int
    drains_cleared: int
    overrides_used: int
    turns_played: int


@dataclass
class CampaignState:
    credits: int = 0
    unlocked_ai_tiers: List[int] = field(default_factory=lambda: [0])
    equipped_ai_tier: int = 0
    extra_boats: int = 0
    capacity_upgrades: int = 0
    ap_upgrades: int = 0
    completed_levels: Dict[int, float] = field(default_factory=dict)  # level_num -> best survival %
    language: str = "en"
    audio_enabled: bool = True

    def boat_count(self, base: int = 1) -> int:
        return base + self.extra_boats

    def boat_capacity(self, base: int = 4, inc: int = 2) -> int:
        return base + self.capacity_upgrades * inc

    def action_points(self, base: int = 3, inc: int = 1) -> int:
        return base + self.ap_upgrades * inc
