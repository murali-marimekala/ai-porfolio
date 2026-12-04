"""
Manim script for tensorflow-deep-learning
"""

from manim import *


class tensorflow-deep-learningAnimation(Scene):
    def construct(self):
        title = Text("tensorflow-deep-learning").scale(1.5)
        self.play(Write(title))
        self.wait(2)
        self.play(FadeOut(title))
