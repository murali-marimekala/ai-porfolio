"""
Manim script for private-gpt
"""

from manim import *


class private-gptAnimation(Scene):
    def construct(self):
        title = Text("private-gpt").scale(1.5)
        self.play(Write(title))
        self.wait(2)
        self.play(FadeOut(title))
