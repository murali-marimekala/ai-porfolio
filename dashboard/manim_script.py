"""
Manim script for dashboard
"""

from manim import *


class dashboardAnimation(Scene):
    def construct(self):
        title = Text("dashboard").scale(1.5)
        self.play(Write(title))
        self.wait(2)
        self.play(FadeOut(title))
