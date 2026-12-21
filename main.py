"""Main entry point for Wouri Shield — Douala Flood Rescue."""

import argparse

from wouri_shield.ui.app import run_game


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Wouri Shield — Douala Flood Rescue")
    parser.add_argument(
        "--demo",
        "--unlock-all",
        dest="demo",
        action="store_true",
        help="Start in Live Demo Mode with all AI tiers (T0/T1/T2), 3 boats, max capacity, and 5 AP unlocked.",
    )
    parser.add_argument(
        "--level",
        type=int,
        choices=(1, 2, 3),
        default=None,
        help="Optionally launch directly into Douala District Level 1, 2, or 3.",
    )
    return parser.parse_args()


if __name__ == "__main__":
    args = parse_args()
    run_game(demo_mode=args.demo, start_level=args.level)
