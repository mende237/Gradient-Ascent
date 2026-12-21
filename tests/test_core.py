"""Unit tests for Wouri Shield core flood physics, game state, AI planners, and ML predictor (S1)."""

import unittest

from wouri_shield.ai.factory import create_ai
from wouri_shield.ai.ml_coordinator import FloodRiskPredictor
from wouri_shield.core.entities import CampaignState
from wouri_shield.core.game_state import GameState
from wouri_shield.core.grid import FloodGrid, list_level_configs, load_level_config, load_settings


class TestCoreAndAI(unittest.TestCase):
    def test_levels_and_settings_load(self):
        settings = load_settings()
        levels = list_level_configs()
        self.assertEqual(len(levels), 3)
        self.assertEqual(settings["game"]["grid_cols"], 16)
        self.assertEqual(settings["game"]["grid_rows"], 11)
        for lvl in levels:
            grid = FloodGrid.from_level_config(lvl, settings)
            self.assertEqual(grid.width, 16)
            self.assertEqual(grid.height, 11)
            self.assertGreater(len(grid.shelters()), 0)
            self.assertGreater(grid.total_remaining_residents(), 10)

    def test_water_rises_and_high_ground_stays_dry(self):
        lvl = load_level_config(2)
        grid = FloodGrid.from_level_config(lvl, seed=7)
        initial_water = sum(t.water for t in grid.all_tiles() if not t.is_estuary)
        for _ in range(5):
            grid.step_flood()
        later_water = sum(t.water for t in grid.all_tiles() if not t.is_estuary)
        self.assertGreater(later_water, initial_water)
        for sh in grid.shelters():
            self.assertEqual(sh.water, 0.0)

    def test_dike_slows_flood_accumulation(self):
        lvl = load_level_config(2)
        g_no_dike = FloodGrid.from_level_config(lvl, seed=99)
        g_diked = FloodGrid.from_level_config(lvl, seed=99)

        # Pick a low urban tile without a dike
        tx, ty = 6, 6
        self.assertTrue(g_diked.place_dike(tx, ty))
        for _ in range(3):
            g_no_dike.step_flood()
            g_diked.step_flood()
        self.assertLess(g_diked.get(tx, ty).water, g_no_dike.get(tx, ty).water)

    def test_clear_drain_reduces_local_water(self):
        lvl = load_level_config(2)
        g_clogged = FloodGrid.from_level_config(lvl, seed=55)
        g_cleared = FloodGrid.from_level_config(lvl, seed=55)

        dx, dy = 7, 6  # Clogged drain in Level 2
        self.assertEqual(g_clogged.get(dx, dy).drain, "clogged")
        self.assertTrue(g_cleared.clear_drain(dx, dy))
        self.assertEqual(g_cleared.get(dx, dy).drain, "clear")

        for _ in range(4):
            g_clogged.step_flood()
            g_cleared.step_flood()
        self.assertLess(g_cleared.get(dx, dy).water, g_clogged.get(dx, dy).water)

    def test_player_actions_consume_ap_and_override_works(self):
        ai = create_ai(0)
        state = GameState(level_number=2, ai_agent=ai, seed=42, enable_logging=False)
        self.assertEqual(state.ap, 3)

        ok, _ = state.action_clear_drain(7, 6)
        self.assertTrue(ok)
        self.assertEqual(state.ap, 2)

        ok, _ = state.action_place_dike(6, 6)
        self.assertTrue(ok)
        self.assertEqual(state.ap, 1)

        ok, _ = state.action_override_boat(1, (12, 7))
        self.assertTrue(ok)
        self.assertEqual(state.ap, 0)
        self.assertIsNotNone(state.current_plan)
        self.assertTrue(state.current_plan.boat_plans[1].is_override)

        # No AP left
        ok, code = state.action_place_dike(4, 5)
        self.assertFalse(ok)
        self.assertEqual(code, "no_ap")

    def test_boat_cannot_enter_dry_land(self):
        ai = create_ai(1)
        state = GameState(level_number=2, ai_agent=ai, seed=42, enable_logging=False)
        # Dry urban/highground tile far from water
        dry_tile = state.grid.get(5, 0)
        self.assertLess(dry_tile.water, state.grid.min_boat_water())
        self.assertFalse(state.grid.is_boat_navigable(5, 0))
        ok, reason = state.action_override_boat(1, (5, 0))
        self.assertFalse(ok)
        self.assertEqual(reason, "no_water")

        # Verify every step in AI planned paths is strictly water-navigable
        for bp in state.current_plan.boat_plans.values():
            for (px, py) in bp.path:
                self.assertTrue(state.grid.is_boat_navigable(px, py))

    def test_residents_die_at_lethal_water_threshold(self):
        lvl = load_level_config(2)
        grid = FloodGrid.from_level_config(lvl, seed=42)
        t = grid.get(6, 6)  # Clinic with 4 residents
        self.assertGreater(t.residents, 0)
        t.water = 0.90  # Above lethal 0.85 threshold
        lost, coords = grid.step_flood()
        self.assertGreaterEqual(lost, 4)
        self.assertIn((6, 6), coords)
        self.assertEqual(t.residents, 0)
        self.assertGreaterEqual(t.casualties, 4)

    def test_full_game_loop_completes_and_scores(self):
        ai = create_ai(1)
        state = GameState(level_number=1, ai_agent=ai, seed=10, enable_logging=False)
        while not state.finished:
            state.execute_turn()
        self.assertIsNotNone(state.summary)
        self.assertGreater(state.summary.rescued, 0)
        self.assertGreater(state.summary.total_credits_earned, 0)

    def test_ml_predictor_r2_and_tier2_plan_explainability(self):
        predictor = FloodRiskPredictor.get_instance()
        self.assertGreater(predictor.r2_score, 0.85)

        campaign = CampaignState(equipped_ai_tier=2, extra_boats=1)
        ai2 = create_ai(2)
        state = GameState(level_number=3, campaign=campaign, ai_agent=ai2, seed=42, enable_logging=False)
        plan = state.current_plan
        self.assertIsNotNone(plan)
        self.assertIsNotNone(plan.risk_heatmap_t3)
        self.assertIsNotNone(plan.field_tip)
        self.assertEqual(len(plan.risk_heatmap_t3), 11)
        self.assertEqual(len(plan.risk_heatmap_t3[0]), 16)
        self.assertEqual(len(plan.boat_plans), 2)
        # Multi-agent deconfliction: 2 boats should not target the same non-saturated tile
        targets = [bp.target for bp in plan.boat_plans.values()]
        self.assertEqual(len(set(targets)), 2)


if __name__ == "__main__":
    unittest.main()
