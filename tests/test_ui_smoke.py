"""Headless Pygame UI smoke test verifying all 5 screens, FR/EN toggle, actions & shop flow."""

import os
import unittest

os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
os.environ.setdefault("SDL_AUDIODRIVER", "dummy")

import pygame

from wouri_shield.ui.app import WouriShieldApp


class TestUISmoke(unittest.TestCase):
    def test_all_screens_render_and_gameplay_interactions_work(self):
        app = WouriShieldApp(headless=True)
        try:
            # 1. Main menu (EN & FR) + How-To-Play modal
            app.render_frame()
            app.campaign.language = "fr"
            app.render_frame()
            app.show_howto = True
            app.render_frame()
            app.show_howto = False
            app.campaign.language = "en"

            # 2. District Select
            app.go_districts()
            app.render_frame()

            # 3. AI Lab Shop (give credits and unlock Tier 1, Tier 2, +1 Boat)
            app.campaign.credits = 2500
            app.go_shop()
            app.render_frame()
            app.campaign.unlocked_ai_tiers = [0, 1, 2]
            app.campaign.equipped_ai_tier = 2
            app.campaign.extra_boats = 1
            app.render_frame()

            # 4. Play Level 2 with Tier 2 AI & 2 boats
            app.start_level(2)
            app.render_frame()

            # Perform Smart Click drain clear + dike + execute turn
            app.active_tool = "smart"
            app._handle_grid_click(7, 6)  # clogged drain -> auto clears!
            app._handle_grid_click(6, 6)  # clinic urban tile -> auto places dike!
            app.render_frame()
            app._execute_turn()
            app.render_frame()

            # Test live Tier switch during gameplay (demo mode!)
            app._switch_equipped_ai_live(0)
            app.render_frame()
            app._switch_equipped_ai_live(2)
            app.render_frame()

            # Run level to completion -> automatically switches to Results screen
            while app.mode == "play" and app.game and not app.game.finished:
                app._execute_turn()
            self.assertEqual(app.mode, "results")
            self.assertIsNotNone(app.last_summary)
            app.render_frame()

            # 5. Direct Benchmark View (from Main Menu)
            app.go_benchmark_view()
            app.render_frame()
        finally:
            pygame.quit()

    def test_auto_flood_timer_advances_and_respects_pause(self):
        app = WouriShieldApp(headless=True)
        try:
            app.start_level(1)
            self.assertEqual(app.game.turn, 1)

            # While paused, time passing should NOT advance the flood turn
            app.auto_paused = True
            for _ in range(20):
                app.update_realtime(0.5)
            self.assertEqual(app.game.turn, 1)

            # Unpaused: passing > auto_flood_interval automatically triggers next flood turn
            app.auto_paused = False
            app.turn_timer = 1.0
            app.update_realtime(0.6)
            self.assertEqual(app.game.turn, 1)
            app.update_realtime(0.5)
            self.assertEqual(app.game.turn, 2)
        finally:
            pygame.quit()

    def test_casualty_fx_triggers_when_residents_drown(self):
        app = WouriShieldApp(headless=True)
        try:
            app.start_level(2)
            # Push clinic (6, 6) above lethal 85% threshold and execute turn
            app.game.grid.get(6, 6).water = 0.90
            app._execute_turn()
            self.assertGreater(app.game.lost_residents, 0)
            self.assertGreater(len(app.water_fx._casualty_rings), 0)
            self.assertGreater(len(app.water_fx._casualty_particles), 0)
            self.assertGreater(len(app.water_fx._casualty_popups), 0)
            self.assertGreater(app.water_fx._flash_timer, 0.0)
            # Render several animated FX frames cleanly
            for _ in range(5):
                app.water_fx.update(0.08, app.game.grid, app.game.boats)
                app.render_frame()
        finally:
            pygame.quit()

    def test_hover_object_names_in_fr_and_en(self):
        app = WouriShieldApp(headless=True)
        try:
            app.start_level(2)
            # Test hovering clinic (6,6), clogged drain (7,6), shelter (2,1), boat (8,5), canal (2,4)
            for lang in ("en", "fr"):
                app.campaign.language = lang
                for coord in ((6, 6), (7, 6), (2, 1), (8, 5), (2, 4), (0, 10)):
                    name, _ = app._describe_tile_objects(*coord)
                    self.assertTrue(len(name) > 3)
                    # Simulate hovering that tile and rendering tooltip cleanly
                    px = app.GRID_X0 + coord[0] * app.TILE_SIZE + 10
                    py = app.GRID_Y0 + coord[1] * app.TILE_SIZE + 10
                    pygame.mouse.set_pos((px, py))
                    app.render_frame()
        finally:
            pygame.quit()

    def test_demo_mode_unlocks_all_options_and_resets(self):
        app = WouriShieldApp(headless=True, demo_mode=True)
        try:
            self.assertTrue(app.demo_mode)
            self.assertEqual(app.campaign.unlocked_ai_tiers, [0, 1, 2])
            self.assertEqual(app.campaign.equipped_ai_tier, 2)
            self.assertEqual(app.campaign.extra_boats, 2)
            self.assertEqual(app.campaign.capacity_upgrades, 2)
            self.assertEqual(app.campaign.ap_upgrades, 2)
            self.assertGreaterEqual(app.campaign.credits, 2500)
            app.render_frame()  # Main menu with active Demo Mode button (EN)
            app.campaign.language = "fr"
            app.render_frame()  # Main menu (FR)

            app.start_level(2)
            self.assertEqual(len(app.game.boats), 3)
            self.assertEqual(app.game.boats[0].capacity, 8)
            self.assertEqual(app.game.max_ap, 5)
            self.assertIsNotNone(app.game.current_plan.risk_heatmap_t3)
            self.assertIsNotNone(app.game.current_plan.field_tip)
            app.render_frame()

            # Returning to Main Menu must work cleanly without error and keep demo mode active
            app.go_menu()
            self.assertEqual(app.mode, "menu")
            self.assertTrue(app.demo_mode)
            app.render_frame()

            # Toggle back to normal Tier 0 campaign cleanly
            app.toggle_demo_mode()
            self.assertFalse(app.demo_mode)
            self.assertEqual(app.campaign.unlocked_ai_tiers, [0])
            self.assertEqual(app.campaign.equipped_ai_tier, 0)
            self.assertEqual(app.campaign.extra_boats, 0)
        finally:
            pygame.quit()


if __name__ == "__main__":
    unittest.main()
