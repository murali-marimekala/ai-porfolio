"""
Manim script for model_registry
"""

from manim import *


class model_registryAnimation(Scene):
    def construct(self):
        title = Text("model_registry").scale(1.5)
        self.play(Write(title))
        self.wait(2)
        self.play(FadeOut(title))
