"""
Manim script for TextClassification
"""

from manim import *


class TextClassificationAnimation(Scene):
    def construct(self):
        title = Text("TextClassification").scale(1.5)
        self.play(Write(title))
        self.wait(2)
        self.play(FadeOut(title))
