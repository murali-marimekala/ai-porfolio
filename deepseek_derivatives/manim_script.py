"""
Manim script for deepseek_derivatives
"""

from manim import *


class deepseek_derivativesAnimation(Scene):
    def construct(self):
        title = Text("deepseek_derivatives").scale(1.5)
        self.play(Write(title))
        self.wait(2)
        self.play(FadeOut(title))
