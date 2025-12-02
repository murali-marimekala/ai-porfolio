"""
Manim script for tflite
"""

from manim import *


class tfliteAnimation(Scene):
    def construct(self):
        title = Text("tflite").scale(1.5)
        self.play(Write(title))
        self.wait(2)
        self.play(FadeOut(title))
