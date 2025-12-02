"""
Manim script for AIExplorationHub
"""

from manim import *


class AIExplorationHubAnimation(Scene):
    def construct(self):
        title = Text("AIExplorationHub").scale(1.5)
        self.play(Write(title))
        self.wait(2)
        self.play(FadeOut(title))
