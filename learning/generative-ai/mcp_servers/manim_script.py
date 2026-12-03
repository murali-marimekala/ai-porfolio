"""
Manim script for mcp_servers
"""

from manim import *


class mcp_serversAnimation(Scene):
    def construct(self):
        title = Text("mcp_servers").scale(1.5)
        self.play(Write(title))
        self.wait(2)
        self.play(FadeOut(title))
