"""
Manim script for hostai
"""

from manim import *


class hostaiAnimation(Scene):
    def construct(self):
        title = Text("hostai").scale(1.5)
        self.play(Write(title))
        self.wait(2)
        self.play(FadeOut(title))
