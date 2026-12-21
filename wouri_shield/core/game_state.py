"""GameState: turn loop, player field actions, boat rescue resolution, scoring & logging."""

from __future__ import annotations

import logging
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

from .entities import AIPlan, Boat, BoatPlan, CampaignState, Coord, LevelSummary
from .grid import FloodGrid, load_level_config, load_settings

LOG_DIR = Path(__file__).resolve().parent.parent.parent / "logs"


def _get_logger() -> logging.Logger:
    logger = logging.getLogger("wouri_shield")
    if not logger.handlers:
        try:
            LOG_DIR.mkdir(parents=True, exist_ok=True)
            fh = logging.FileHandler(LOG_DIR / "session.log", encoding="utf-8")
            fh.setFormatter(logging.Formatter("%(asctime)s [%(levelname)s] %(message)s"))
            logger.addHandler(fh)
        except OSError:
            logger.addHandler(logging.NullHandler())
        logger.setLevel(logging.INFO)
    return logger


class GameState:
    """Manages one playable Douala district mission."""

    def __init__(
        self,
        level_number: int,
        campaign: Optional[CampaignState] = None,
        settings: Optional[Dict[str, Any]] = None,
        ai_agent: Any = None,
        seed: int = 42,
        enable_logging: bool = True,
    ) -> None:
        self.settings = settings or load_settings()
        self.level_cfg = load_level_config(level_number)
        self.campaign = campaign or CampaignState()
        self.seed = seed
        self.enable_logging = enable_logging
        self._logger = _get_logger() if enable_logging else None

        self.grid = FloodGrid.from_level_config(self.level_cfg, self.settings, seed=seed)
        self.max_turns = int(self.level_cfg["max_turns"])
        self.turn = 1
        self.max_ap = self.campaign.action_points(
            int(self.settings["game"]["base_action_points"]),
            int(self.settings["upgrades"]["extra_ap"]["increment"]),
        )
        self.ap = self.max_ap

        # Spawn boats according to campaign upgrades
        boat_count = self.campaign.boat_count(int(self.settings["game"]["base_boat_count"]))
        boat_cap = self.campaign.boat_capacity(
            int(self.settings["game"]["base_boat_capacity"]),
            int(self.settings["upgrades"]["boat_capacity"]["increment"]),
        )
        moves_pt = int(self.settings["game"]["boat_moves_per_turn"])
        spawns = self.level_cfg.get("boat_spawns", [[4, 4], [7, 4], [5, 2]])
        self.boats: List[Boat] = []
        for idx in range(boat_count):
            sx, sy = spawns[idx % len(spawns)]
            self.boats.append(
                Boat(
                    boat_id=idx + 1,
                    x=int(sx),
                    y=int(sy),
                    capacity=boat_cap,
                    moves_per_turn=moves_pt,
                )
            )

        self.total_residents = self.grid.total_remaining_residents()
        self.rescued_standard = 0
        self.rescued_clinic = 0
        self.lost_residents = 0
        self.credits_earned = 0
        self.dikes_placed = 0
        self.drains_cleared = 0
        self.overrides_used = 0
        self.finished = False
        self.summary: Optional[LevelSummary] = None
        self.last_events: List[str] = []

        self.ai_agent = ai_agent
        self.current_plan: Optional[AIPlan] = None
        if self.ai_agent is not None:
            self.refresh_ai_plan()

        self._log(
            f"START level={self.level_cfg['id']} seed={seed} boats={len(self.boats)} "
            f"cap={boat_cap} ap={self.max_ap} total_res={self.total_residents}"
        )

    def _log(self, msg: str) -> None:
        if self._logger:
            self._logger.info(msg)

    @property
    def rescued_total(self) -> int:
        return self.rescued_standard + self.rescued_clinic

    @property
    def onboard_total(self) -> int:
        return sum(b.passengers for b in self.boats)

    @property
    def survival_pct(self) -> float:
        if self.total_residents <= 0:
            return 100.0
        return 100.0 * self.rescued_total / self.total_residents

    def set_ai_agent(self, ai_agent: Any) -> None:
        self.ai_agent = ai_agent
        self.refresh_ai_plan()

    def refresh_ai_plan(self) -> Optional[AIPlan]:
        if self.ai_agent is None or self.finished:
            return None
        self.current_plan = self.ai_agent.plan_turn(self)
        return self.current_plan

    # ------------------------------------------------------------------
    # Player Field Actions (Phase 2)
    # ------------------------------------------------------------------
    def action_place_dike(self, x: int, y: int) -> Tuple[bool, str]:
        if self.finished or self.ap < 1:
            return False, "no_ap"
        if not self.grid.place_dike(x, y):
            return False, "invalid_dike"
        self.ap -= 1
        self.dikes_placed += 1
        self._log(f"TURN {self.turn} ACTION place_dike ({x},{y}) ap_left={self.ap}")
        self.refresh_ai_plan()
        return True, "ok"

    def action_clear_drain(self, x: int, y: int) -> Tuple[bool, str]:
        if self.finished or self.ap < 1:
            return False, "no_ap"
        if not self.grid.clear_drain(x, y):
            return False, "invalid_drain"
        self.ap -= 1
        self.drains_cleared += 1
        self._log(f"TURN {self.turn} ACTION clear_drain ({x},{y}) ap_left={self.ap}")
        self.refresh_ai_plan()
        return True, "ok"

    def action_override_boat(self, boat_id: int, target: Coord) -> Tuple[bool, str]:
        if self.finished or self.ap < 1:
            return False, "no_ap"
        tx, ty = target
        if not self.grid.in_bounds(tx, ty):
            return False, "oob"
        # Boats can only navigate tiles with sufficient water (or dock adjacent to a shelter/resident!)
        if not self.grid.is_boat_navigable(tx, ty):
            # Allow clicking a shelter or occupied tile if there is an adjacent navigable water tile
            t = self.grid.get(tx, ty)
            if t.is_shelter or t.residents > 0:
                access = self.grid.rescue_access_tiles(tx, ty)
                if not access:
                    return False, "no_water"
                boat_tmp = next((b for b in self.boats if b.boat_id == boat_id), None)
                if boat_tmp is None:
                    return False, "no_boat"
                target = min(access, key=lambda c: abs(c[0] - boat_tmp.x) + abs(c[1] - boat_tmp.y))
            else:
                return False, "no_water"
        boat = next((b for b in self.boats if b.boat_id == boat_id), None)
        if boat is None:
            return False, "no_boat"
        boat.override_target = target
        self.ap -= 1
        self.overrides_used += 1
        self._log(f"TURN {self.turn} ACTION override_boat id={boat_id} target={target} ap_left={self.ap}")
        self.refresh_ai_plan()
        return True, "ok"

    # ------------------------------------------------------------------
    # Turn Execution (Phase 3)
    # ------------------------------------------------------------------
    def _try_pickup_and_dropoff(self, boat: Boat) -> Tuple[int, int]:
        """Board stranded residents (on tile or curb-adjacent) or unload at adjacent high-ground shelter."""
        tile = self.grid.get(boat.x, boat.y)
        neighbors = self.grid.neighbors4(boat.x, boat.y)
        picked = 0
        dropped = 0
        econ = self.settings["economy"]

        # Unload passengers when docked next to (or on) a high-ground Shelter
        near_shelter = tile.is_shelter or any(nb.is_shelter for nb in neighbors)
        if near_shelter and boat.passengers > 0:
            dropped = boat.passengers
            self.rescued_standard += boat.passengers_standard
            self.rescued_clinic += boat.passengers_vulnerable
            earned = (
                boat.passengers_standard * int(econ["credits_per_resident"])
                + boat.passengers_vulnerable * int(econ["credits_per_clinic_resident"])
            )
            self.credits_earned += earned
            self.last_events.append(f"Boat #{boat.boat_id} delivered {dropped} (+{earned} CR)")
            boat.passengers_standard = 0
            boat.passengers_vulnerable = 0

        # Board residents on current tile first, then orthogonally adjacent flooded/curbside tiles
        candidates = [tile] + sorted(
            [nb for nb in neighbors if nb.residents > 0],
            key=lambda n: (-int(n.vulnerable), -n.water, -n.residents),
        )
        for src in candidates:
            if boat.free_seats <= 0:
                break
            if src.residents > 0:
                take = min(src.residents, boat.free_seats)
                src.residents -= take
                if src.vulnerable:
                    boat.passengers_vulnerable += take
                else:
                    boat.passengers_standard += take
                picked += take
                self.last_events.append(f"Boat #{boat.boat_id} boarded {take} at ({src.x},{src.y})")

        return picked, dropped

    def _move_boat_along_plan(self, boat: Boat, plan: Optional[BoatPlan]) -> List[Coord]:
        # Handle pickup/dropoff if already standing on/adjacent to target
        self._try_pickup_and_dropoff(boat)
        traversed: List[Coord] = [boat.pos]
        if plan is None or len(plan.path) <= 1:
            boat.override_target = None
            return traversed

        budget = boat.moves_per_turn
        step_idx = 1
        while step_idx < len(plan.path) and budget > 0:
            nx, ny = plan.path[step_idx]
            # Strict physical rule: boat CANNOT enter dry ground without enough water!
            if not self.grid.is_boat_navigable(nx, ny):
                break
            cost = self.grid.movement_cost(nx, ny)
            if cost > budget and step_idx > 1:
                break
            dx, dy = nx - boat.x, ny - boat.y
            if abs(dx) >= abs(dy):
                boat.facing = "E" if dx > 0 else "W"
            else:
                boat.facing = "S" if dy > 0 else "N"
            boat.x, boat.y = nx, ny
            traversed.append((nx, ny))
            budget -= cost
            step_idx += 1

            picked, dropped = self._try_pickup_and_dropoff(boat)
            if boat.override_target == (nx, ny):
                boat.override_target = None
            if picked > 0 and boat.is_full:
                break
            if dropped > 0 and plan.action_type == "shelter":
                break

        if boat.override_target is not None and boat.pos == boat.override_target:
            boat.override_target = None
        return traversed

    def execute_turn(self) -> Dict[str, Any]:
        """Execute AI/overridden boat movements, then advance flood physics."""
        if self.finished:
            return {"finished": True, "lost": 0, "lost_coords": [], "lost_details": [], "boat_trails": {}}

        self.last_events = []
        if self.current_plan is None and self.ai_agent is not None:
            self.refresh_ai_plan()

        # 1. Move all boats
        boat_trails: Dict[int, List[Coord]] = {}
        for boat in self.boats:
            bplan = self.current_plan.boat_plans.get(boat.boat_id) if self.current_plan else None
            boat_trails[boat.boat_id] = self._move_boat_along_plan(boat, bplan)
            # Clear single-turn override after execution
            boat.override_target = None

        # 2. Flood propagation
        lost_now, lost_coords = self.grid.step_flood()
        if lost_now > 0:
            self.lost_residents += lost_now
            self.last_events.append(f"ALERT: {lost_now} residents lost to flood!")

        self._log(
            f"TURN {self.turn} END saved={self.rescued_total}/{self.total_residents} "
            f"onboard={self.onboard_total} lost={self.lost_residents} credits={self.credits_earned}"
        )

        # 3. Check mission completion (all residents accounted for OR max turns reached)
        remaining_on_map = self.grid.total_remaining_residents()
        all_evacuated = remaining_on_map == 0 and self.onboard_total == 0
        out_of_turns = self.turn >= self.max_turns

        if all_evacuated or out_of_turns:
            self._finalize_level()
        else:
            self.turn += 1
            self.ap = self.max_ap
            self.refresh_ai_plan()

        return {
            "finished": self.finished,
            "lost": lost_now,
            "lost_coords": lost_coords,
            "lost_details": list(self.grid.last_lost_details),
            "events": list(self.last_events),
            "boat_trails": boat_trails,
        }

    def _finalize_level(self) -> None:
        """Safely count any onboard passengers at storm end, calculate bonuses & update campaign."""
        econ = self.settings["economy"]
        for boat in self.boats:
            if boat.passengers > 0:
                self.rescued_standard += boat.passengers_standard
                self.rescued_clinic += boat.passengers_vulnerable
                earned = (
                    boat.passengers_standard * int(econ["credits_per_resident"])
                    + boat.passengers_vulnerable * int(econ["credits_per_clinic_resident"])
                )
                self.credits_earned += earned
                boat.passengers_standard = 0
                boat.passengers_vulnerable = 0

        # Anyone still stranded on dry/non-submerged tiles when the storm ends also survives!
        # Wait: only residents on tiles still below critical (< 1.0) at end of storm survived the flood!
        # To keep rescue actively rewarded, stranded residents don't give evacuation credits,
        # only *evacuated* residents count toward the rescue mission target!
        target_pct = float(self.level_cfg["target_survival_pct"])
        surv_pct = round(self.survival_pct, 1)
        won = surv_pct >= target_pct
        bonus = int(econ["level_clear_bonus"]) if won else 0
        self.credits_earned += bonus

        credits_std = self.rescued_standard * int(econ["credits_per_resident"])
        credits_cli = self.rescued_clinic * int(econ["credits_per_clinic_resident"])

        self.summary = LevelSummary(
            level_id=self.level_cfg["id"],
            level_number=int(self.level_cfg["number"]),
            district_name=self.level_cfg["name_en"],
            won=won,
            rescued=self.rescued_total,
            lost=self.lost_residents,
            total_residents=self.total_residents,
            survival_pct=surv_pct,
            target_survival_pct=target_pct,
            standard_rescued=self.rescued_standard,
            clinic_rescued=self.rescued_clinic,
            credits_from_standard=credits_std,
            credits_from_clinic=credits_cli,
            completion_bonus=bonus,
            total_credits_earned=self.credits_earned,
            dikes_placed=self.dikes_placed,
            drains_cleared=self.drains_cleared,
            overrides_used=self.overrides_used,
            turns_played=self.turn,
        )
        self.finished = True
        self._log(
            f"FINISH level={self.level_cfg['id']} won={won} survival={surv_pct:.1f}% "
            f"credits=+{self.credits_earned}"
        )
