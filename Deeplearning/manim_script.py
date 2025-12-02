"""
Manim script for Deeplearning
"""

from manim import *


class DeeplearningAnimation(Scene):
    def construct(self):
        title = Text("Deeplearning").scale(1.5)
        self.play(Write(title))
        self.wait(2)
        self.play(FadeOut(title))
