"""
Manim script for k8s
"""

from manim import *


class k8sAnimation(Scene):
    def construct(self):
        title = Text("k8s").scale(1.5)
        self.play(Write(title))
        self.wait(2)
        self.play(FadeOut(title))
