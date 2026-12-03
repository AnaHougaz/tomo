"""Entrypoint do app Tomô?."""
import flet as ft

from tomo.app import TomoApp


def run() -> None:
    ft.app(target=TomoApp().build)


if __name__ == "__main__":
    run()
