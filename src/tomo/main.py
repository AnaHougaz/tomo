"""Entrypoint do app Tomô?."""
from pathlib import Path

import flet as ft

from tomo.app import TomoApp

ASSETS = Path(__file__).resolve().parent / "assets"


def run() -> None:
    runner = getattr(ft, "run", None) or ft.app   # Flet 1.x usa ft.run; 0.2x usa ft.app
    runner(TomoApp().build, assets_dir=str(ASSETS))


if __name__ == "__main__":
    run()
