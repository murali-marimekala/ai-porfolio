"""
Manim script for notebooks
"""

from manim import *


class notebooksAnimation(Scene):
    def construct(self):
        title = Text("notebooks").scale(1.5)
        self.play(Write(title))
        self.wait(2)
        self.play(FadeOut(title))
