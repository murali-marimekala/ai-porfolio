"""
Manim script for ml_sentiment_analysis
"""

from manim import *


class ml_sentiment_analysisAnimation(Scene):
    def construct(self):
        title = Text("ml_sentiment_analysis").scale(1.5)
        self.play(Write(title))
        self.wait(2)
        self.play(FadeOut(title))
