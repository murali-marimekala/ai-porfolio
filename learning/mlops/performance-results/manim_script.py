"""
Manim script for performance-results
"""

from manim import *


class performance-resultsAnimation(Scene):
    def construct(self):
        title = Text("performance-results").scale(1.5)
        self.play(Write(title))
        self.wait(2)
        self.play(FadeOut(title))
