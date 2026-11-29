"""
Manim script for digital_recognizer
"""

from manim import *


class digital_recognizerAnimation(Scene):
    def construct(self):
        title = Text("digital_recognizer").scale(1.5)
        self.play(Write(title))
        self.wait(2)
        self.play(FadeOut(title))
