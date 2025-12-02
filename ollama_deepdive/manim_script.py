"""
Manim script for ollama_deepdive
"""

from manim import *


class ollama_deepdiveAnimation(Scene):
    def construct(self):
        title = Text("ollama_deepdive").scale(1.5)
        self.play(Write(title))
        self.wait(2)
        self.play(FadeOut(title))
