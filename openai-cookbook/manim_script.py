"""
Manim script for openai-cookbook
"""

from manim import *


class openai-cookbookAnimation(Scene):
    def construct(self):
        title = Text("openai-cookbook").scale(1.5)
        self.play(Write(title))
        self.wait(2)
        self.play(FadeOut(title))
