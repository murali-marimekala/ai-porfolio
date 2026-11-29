"""
Manim script for MultiModal_AI
"""

from manim import *


class ProjectAnimation(Scene):
    def construct(self):
        title = Text("MultiModal_AI").scale(1.5)
        self.play(Write(title))
        self.wait(2)
        self.play(FadeOut(title))
