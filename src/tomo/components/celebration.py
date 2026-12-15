"""Tela de conquista estilo Duolingo com ícones grandes, fogos e som."""
from __future__ import annotations

import asyncio
import math
import random

import flet as ft

from tomo import theme as T
from tomo.components.ui import (
    big_button, border, chip, duo_badge, hard_shadow, mascot, pad, pad_all, txt,
)

try:
    import flet_audio as fta
except Exception:
    fta = None

CORES_FOGOS = [T.AMARELO, T.VERDE, T.AZUL, T.VERMELHO, T.ROXO, T.LARANJA, T.BRANCO]


class CelebrationOverlay:
    def __init__(self, page: ft.Page) -> None:
        self.page = page
        self._active = False
        self._audio = None
        self.fireworks_layer = ft.Stack(controls=[], expand=True)
        self.card_holder = ft.Container(alignment=ft.Alignment(0, 0), expand=True, padding=pad_all(20))
        self.root = ft.Container(
            visible=False,
            left=0,
            top=0,
            right=0,
            bottom=0,
            bgcolor="#CC121A16",
            content=ft.Stack(
                controls=[
                    self.fireworks_layer,
                    self.card_holder,
                ],
                expand=True,
            ),
        )
        self._setup_audio()

    def _setup_audio(self) -> None:
        if fta is None or not self.page:
            return
        try:
            self._audio = fta.Audio(src="/sounds/conquista.wav", autoplay=False)
            if hasattr(self.page, "services"):
                self.page.services.append(self._audio)
            else:
                self.page.overlay.append(self._audio)
        except Exception:
            self._audio = None

    def _play_sound(self) -> None:
        if self._audio is not None:
            try:
                self._audio.play()
                return
            except Exception:
                pass
        if getattr(self.page, "web", False) and hasattr(self.page, "run_javascript"):
            try:
                self.page.run_javascript(
                    """
                    try {
                        const a = new Audio('/sounds/conquista.wav');
                        a.play().catch(() => {
                            const ctx = new (window.AudioContext || window.webkitAudioContext)();
                            [523.25, 659.25, 783.99, 1046.5].forEach((f, idx) => {
                                const o = ctx.createOscillator();
                                const g = ctx.createGain();
                                o.type = 'triangle';
                                o.frequency.value = f;
                                g.gain.setValueAtTime(0.2, ctx.currentTime + idx * 0.10);
                                g.gain.exponentialRampToValueAtTime(0.001, ctx.currentTime + idx * 0.10 + 0.36);
                                o.connect(g); g.connect(ctx.destination);
                                o.start(ctx.currentTime + idx * 0.10);
                                o.stop(ctx.currentTime + idx * 0.10 + 0.37);
                            });
                        });
                    } catch(e) {}
                    """
                )
            except Exception:
                pass

    def show(
        self,
        title: str,
        subtitle: str,
        xp_gain: int,
        gems_gain: int,
        streak_days: int,
        duo_icon_name: str = "duo_coroa",
        badge_label: str = "CONQUISTA DESBLOQUEADA!",
        color: str = T.AMARELO,
    ) -> None:
        self._active = True
        self.fireworks_layer.controls = []

        self.card_holder.content = ft.Container(
            width=345,
            bgcolor=T.BRANCO,
            border_radius=32,
            border=border(3.5, T.INK),
            shadow=hard_shadow(7, T.INK),
            padding=pad_all(22),
            content=ft.Column(
                [
                    chip(badge_label, bg=color, fg=T.INK),
                    ft.Container(height=4),
                    ft.Row(
                        [
                            duo_badge(duo_icon_name, bg=color, size=92),
                            mascot("comemora", 125),
                        ],
                        alignment=ft.MainAxisAlignment.CENTER,
                        spacing=8,
                    ),
                    txt(title, 28, T.VERDE, titulo=True, text_align=ft.TextAlign.CENTER),
                    txt(subtitle, 14, T.INK, bold=True, text_align=ft.TextAlign.CENTER),
                    ft.Container(height=6),
                    ft.Row(
                        [
                            chip(f"⚡ +{xp_gain} XP", bg=T.VERDE_CLARO, fg=T.VERDE_ESC),
                            chip(f"💎 +{gems_gain}", bg=T.CEU, fg=T.INK),
                            chip(f"🔥 {streak_days}d", bg=T.AMARELO, fg=T.INK),
                        ],
                        alignment=ft.MainAxisAlignment.CENTER,
                        spacing=6,
                    ),
                    ft.Container(height=12),
                    big_button("CONTINUAR", lambda e: self.close(), T.VERDE, T.BRANCO, ft.Icons.CHECK_ROUNDED),
                ],
                horizontal_alignment=ft.CrossAxisAlignment.CENTER,
                spacing=6,
                tight=True,
            ),
        )

        self.root.visible = True
        self.page.update()
        self._play_sound()
        self.page.run_task(self._run_fireworks)

    def close(self) -> None:
        self._active = False
        self.root.visible = False
        self.fireworks_layer.controls = []
        if self.page:
            self.page.update()

    async def _run_fireworks(self) -> None:
        centros = [(85.0, 140.0), (295.0, 130.0), (190.0, 200.0)]
        for idx, (cx, cy) in enumerate(centros):
            if not self._active:
                return
            self.page.run_task(self._burst, cx, cy)
            if idx < len(centros) - 1:
                await asyncio.sleep(0.42)

    async def _burst(self, cx: float, cy: float) -> None:
        particulas = []
        controles: list[ft.Control] = []

        for i in range(24):
            ang = (2 * math.pi * i / 24) + random.uniform(-0.15, 0.15)
            vel = random.uniform(3.4, 8.8)
            tam = random.choice([10, 12, 14])
            cor = random.choice(CORES_FOGOS)
            c = ft.Container(
                width=tam,
                height=tam,
                border_radius=tam / 2,
                bgcolor=cor,
                border=border(1.5, T.INK),
                left=cx,
                top=cy,
                opacity=1.0,
            )
            controles.append(c)
            particulas.append({
                "ctrl": c,
                "x": cx,
                "y": cy,
                "vx": math.cos(ang) * vel,
                "vy": math.sin(ang) * vel - 1.5,
            })

        self.fireworks_layer.controls.extend(controles)
        try:
            self.fireworks_layer.update()
        except Exception:
            return

        for step in range(36):
            if not self._active:
                return
            for p in particulas:
                p["x"] += p["vx"]
                p["y"] += p["vy"]
                p["vy"] += 0.24
                p["vx"] *= 0.96
                c = p["ctrl"]
                c.left = p["x"]
                c.top = p["y"]
                if step > 18:
                    c.opacity = max(0.0, 1.0 - (step - 18) / 18)
            try:
                self.fireworks_layer.update()
            except Exception:
                return
            await asyncio.sleep(0.032)

        for c in controles:
            if c in self.fireworks_layer.controls:
                self.fireworks_layer.controls.remove(c)
        try:
            if self._active:
                self.fireworks_layer.update()
        except Exception:
            pass