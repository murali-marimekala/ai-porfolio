"""
Manim script for manim
"""

from manim import *


class manimAnimation(Scene):
    def construct(self):
        title = Text("manim").scale(1.5)
        self.play(Write(title))
        self.wait(2)
        self.play(FadeOut(title))
