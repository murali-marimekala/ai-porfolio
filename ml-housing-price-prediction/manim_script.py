"""
Manim script for ml-housing-price-prediction
"""

from manim import *


class ml-housing-price-predictionAnimation(Scene):
    def construct(self):
        title = Text("ml-housing-price-prediction").scale(1.5)
        self.play(Write(title))
        self.wait(2)
        self.play(FadeOut(title))
