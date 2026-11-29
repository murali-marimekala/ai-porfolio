"""
Manim script for LLamatrainbertmodel
"""

from manim import *


class LLamatrainbertmodelAnimation(Scene):
    def construct(self):
        title = Text("LLamatrainbertmodel").scale(1.5)
        self.play(Write(title))
        self.wait(2)
        self.play(FadeOut(title))
