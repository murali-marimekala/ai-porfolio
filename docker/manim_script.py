"""
Manim script for docker
"""

from manim import *


class dockerAnimation(Scene):
    def construct(self):
        title = Text("docker").scale(1.5)
        self.play(Write(title))
        self.wait(2)
        self.play(FadeOut(title))
