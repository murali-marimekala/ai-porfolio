"""
Manim script for ml_text_classification
"""

from manim import *


class ml_text_classificationAnimation(Scene):
    def construct(self):
        title = Text("ml_text_classification").scale(1.5)
        self.play(Write(title))
        self.wait(2)
        self.play(FadeOut(title))
