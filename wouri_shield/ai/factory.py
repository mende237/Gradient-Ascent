"""Factory for instantiating AI models by tier."""

from __future__ import annotations

from .base import BaseAI
from .baseline import GreedyBaselineAI, RandomBaselineAI
from .ml_coordinator import PredictiveMLCoordinatorAI
from .risk_planner import RiskAStarPlannerAI


def create_ai(tier: int, seed: int = 42, compute_field_tip: bool = True) -> BaseAI:
    if tier == -1:
        return RandomBaselineAI(seed=seed)
    if tier == 0:
        return GreedyBaselineAI()
    if tier == 1:
        return RiskAStarPlannerAI()
    if tier == 2:
        return PredictiveMLCoordinatorAI(compute_field_tip=compute_field_tip)
    raise ValueError(f"Unsupported AI tier: {tier}")
