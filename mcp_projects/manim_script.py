"""
Manim script for mcp_projects
"""

from manim import *


class mcp_projectsAnimation(Scene):
    def construct(self):
        title = Text("mcp_projects").scale(1.5)
        self.play(Write(title))
        self.wait(2)
        self.play(FadeOut(title))
