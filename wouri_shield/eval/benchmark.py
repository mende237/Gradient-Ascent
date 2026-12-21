"""M3 Automated Evaluation Benchmark: Random vs Tier 0 Greedy vs Tier 1 Risk A* vs Tier 2 Predictive ML.

Runs autonomous multi-seed simulations across all 3 Douala districts (Makepe, Ndogpassi, Bonaberi)
and records survival rate (%), vulnerable clinic rescues, and Resilience Credits earned.
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any, Dict, List

from ..ai.factory import create_ai
from ..ai.ml_coordinator import FloodRiskPredictor
from ..core.entities import CampaignState
from ..core.game_state import GameState
from ..core.grid import list_level_configs, load_settings

RESULTS_PATH = Path(__file__).resolve().parent / "benchmark_results.json"


def simulate_episode(
    level_number: int,
    ai_tier: int,
    seed: int,
    boats: int = 2,
    use_ai_field_tip: bool = False,
) -> Dict[str, Any]:
    """Run one full headless autonomous episode without human input."""
    settings = load_settings()
    campaign = CampaignState(
        equipped_ai_tier=max(0, ai_tier),
        extra_boats=max(0, boats - 1),
    )
    ai = create_ai(ai_tier, seed=seed, compute_field_tip=use_ai_field_tip)
    state = GameState(
        level_number=level_number,
        campaign=campaign,
        settings=settings,
        ai_agent=ai,
        seed=seed,
        enable_logging=False,
    )

    while not state.finished:
        # Optional: Tier 2 can also auto-execute 1 AI-recommended field action per turn when enabled
        if use_ai_field_tip and state.current_plan and state.current_plan.field_tip and state.ap > 0:
            tip = state.current_plan.field_tip
            if tip.action == "clear_drain" and tip.coord is not None:
                state.action_clear_drain(*tip.coord)
            elif tip.action == "place_dike" and tip.coord is not None:
                state.action_place_dike(*tip.coord)
        state.execute_turn()

    assert state.summary is not None
    return {
        "survival_pct": state.summary.survival_pct,
        "rescued": state.summary.rescued,
        "lost": state.summary.lost,
        "clinic_rescued": state.summary.clinic_rescued,
        "credits": state.summary.total_credits_earned,
        "won": state.summary.won,
    }


def run_benchmark(num_seeds: int = 12, boats: int = 2, save: bool = True) -> Dict[str, Any]:
    """Benchmark all 4 models across all 3 Douala levels x num_seeds weather seeds."""
    # Ensure ML predictor is trained once before timing / runs
    predictor = FloodRiskPredictor.get_instance()
    levels = list_level_configs()

    models = [
        {"tier": -1, "key": "random", "name_en": "Random Baseline", "name_fr": "Baseline Aleatoire", "tip": False},
        {"tier": 0, "key": "tier0", "name_en": "Tier 0: Greedy Baseline", "name_fr": "Tier 0 : Baseline Glouton", "tip": False},
        {"tier": 1, "key": "tier1", "name_en": "Tier 1: Risk-Weighted A*", "name_fr": "Tier 1 : A* Pondere Risque", "tip": False},
        {"tier": 2, "key": "tier2", "name_en": "Tier 2: Predictive ML + Multi-Agent", "name_fr": "Tier 2 : ML Predictif + Multi-Agents", "tip": False},
    ]

    summary_rows: List[Dict[str, Any]] = []
    for m in models:
        all_surv = []
        all_credits = []
        all_wins = []
        per_level: Dict[str, float] = {}

        for lvl in levels:
            lnum = int(lvl["number"])
            lvl_survs = []
            for s in range(num_seeds):
                res = simulate_episode(lnum, m["tier"], seed=1000 + s * 17, boats=boats, use_ai_field_tip=m["tip"])
                lvl_survs.append(res["survival_pct"])
                all_surv.append(res["survival_pct"])
                all_credits.append(res["credits"])
                all_wins.append(1.0 if res["won"] else 0.0)
            per_level[lvl["id"]] = round(sum(lvl_survs) / len(lvl_survs), 1)

        summary_rows.append(
            {
                "tier": m["tier"],
                "key": m["key"],
                "name_en": m["name_en"],
                "name_fr": m["name_fr"],
                "avg_survival_pct": round(sum(all_surv) / len(all_surv), 1),
                "avg_credits": int(round(sum(all_credits) / len(all_credits))),
                "win_rate_pct": round(100.0 * sum(all_wins) / len(all_wins), 1),
                "per_level": per_level,
            }
        )

    payload = {
        "num_seeds": num_seeds,
        "boats": boats,
        "ml_predictor_r2": round(predictor.r2_score, 4),
        "models": summary_rows,
    }
    if save:
        with open(RESULTS_PATH, "w", encoding="utf-8") as f:
            json.dump(payload, f, indent=2)
    return payload


def load_or_run_benchmark(num_seeds: int = 10) -> Dict[str, Any]:
    if RESULTS_PATH.exists():
        try:
            with open(RESULTS_PATH, "r", encoding="utf-8") as f:
                return json.load(f)
        except Exception:
            pass
    return run_benchmark(num_seeds=num_seeds, save=True)


def print_report(data: Dict[str, Any]) -> None:
    print("\n=== WOURI SHIELD — M3 AI EVALUATION BENCHMARK ===")
    print(f"Config: {data['num_seeds']} seeds x 3 Douala districts | Fleet: {data['boats']} boats | ML Predictor R^2: {data['ml_predictor_r2']:.4f}\n")
    header = f"{'Model':<38} | {'Avg Surv%':>9} | {'Lvl1':>6} | {'Lvl2':>6} | {'Lvl3':>6} | {'Win%':>6} | {'Credits':>7}"
    print(header)
    print("-" * len(header))
    for row in data["models"]:
        pl = row["per_level"]
        print(
            f"{row['name_en']:<38} | {row['avg_survival_pct']:>8.1f}% | "
            f"{pl.get('level1_makepe', 0):>5.1f}% | {pl.get('level2_ndogpassi', 0):>5.1f}% | "
            f"{pl.get('level3_bonaberi', 0):>5.1f}% | {row['win_rate_pct']:>5.1f}% | {row['avg_credits']:>7}"
        )


if __name__ == "__main__":
    report = run_benchmark(num_seeds=12, boats=2, save=True)
    print_report(report)
