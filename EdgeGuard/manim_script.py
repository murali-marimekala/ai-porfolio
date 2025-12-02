"""
Manim script for EdgeGuard
"""

from manim import *


class EdgeGuardAnimation(Scene):
    def construct(self):
        title = Text("EdgeGuard").scale(1.5)
        self.play(Write(title))
        self.wait(2)
        self.play(FadeOut(title))
