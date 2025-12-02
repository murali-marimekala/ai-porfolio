"""
Manim script for huggingface
"""

from manim import *


class huggingfaceAnimation(Scene):
    def construct(self):
        title = Text("huggingface").scale(1.5)
        self.play(Write(title))
        self.wait(2)
        self.play(FadeOut(title))
