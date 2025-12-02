"""
Manim script for tensorflow_deeplearning_bootcamp
"""

from manim import *


class tensorflow_deeplearning_bootcampAnimation(Scene):
    def construct(self):
        title = Text("tensorflow_deeplearning_bootcamp").scale(1.5)
        self.play(Write(title))
        self.wait(2)
        self.play(FadeOut(title))
