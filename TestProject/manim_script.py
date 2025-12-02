"""
Manim script for TestProject
"""

from manim import *


class ProjectAnimation(Scene):
    def construct(self):
        title = Text("TestProject").scale(1.5)
        self.play(Write(title))
        self.wait(2)
        self.play(FadeOut(title))
