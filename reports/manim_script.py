"""
Manim script for reports
"""

from manim import *


class reportsAnimation(Scene):
    def construct(self):
        title = Text("reports").scale(1.5)
        self.play(Write(title))
        self.wait(2)
        self.play(FadeOut(title))
