"""
Manim script for GenAI
"""

from manim import *


class GenAIAnimation(Scene):
    def construct(self):
        title = Text("GenAI").scale(1.5)
        self.play(Write(title))
        self.wait(2)
        self.play(FadeOut(title))
