"""
Manim script for benchmarks
"""

from manim import *


class benchmarksAnimation(Scene):
    def construct(self):
        title = Text("benchmarks").scale(1.5)
        self.play(Write(title))
        self.wait(2)
        self.play(FadeOut(title))
