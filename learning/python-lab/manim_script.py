"""
Manim script for python-lab
"""

from manim import *


class python-labAnimation(Scene):
    def construct(self):
        title = Text("python-lab").scale(1.5)
        self.play(Write(title))
        self.wait(2)
        self.play(FadeOut(title))
