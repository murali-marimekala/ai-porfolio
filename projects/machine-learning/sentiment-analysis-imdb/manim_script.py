"""
Manim script for sentiment-analysis-imdb
"""

from manim import *


class sentiment-analysis-imdbAnimation(Scene):
    def construct(self):
        title = Text("sentiment-analysis-imdb").scale(1.5)
        self.play(Write(title))
        self.wait(2)
        self.play(FadeOut(title))
