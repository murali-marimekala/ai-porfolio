import os
import sys

import markdown

from manim import *


def generate_video(project_name):
    article_path = os.path.join("..", "projects", project_name, "article.md")
    if not os.path.exists(article_path):
        print("Article not found!")
        return

    with open(article_path, "r") as f:
        content = f.read()

    # Parse markdown sections
    sections = content.split("\n# ")
    scenes = []

    class ArticleScene(Scene):
        def construct(self):
            for i, section in enumerate(sections):
                if not section.strip():
                    continue
                lines = section.split("\n")
                title = lines[0].strip("# ").strip()
                body = "\n".join(lines[1:]).strip()

                # Create title text
                title_text = Text(title, font_size=48)
                self.play(Write(title_text))
                self.wait(1)

                if body:
                    # Create body text (truncated for display)
                    body_preview = body[:300] + "..." if len(body) > 300 else body
                    body_text = Text(body_preview, font_size=24, line_spacing=0.8)
                    body_text.next_to(title_text, DOWN, buff=0.5)
                    self.play(FadeIn(body_text))
                    self.wait(3)
                    self.play(FadeOut(body_text))

                self.play(FadeOut(title_text))

                if i < len(sections) - 1:
                    self.wait(0.5)

    # Render the video
    output_dir = os.path.join("..", "videos")
    os.makedirs(output_dir, exist_ok=True)

    # Use Manim's command line interface
    scene_class = ArticleScene
    scene_name = scene_class.__name__

    # Change to manim directory for rendering
    original_dir = os.getcwd()
    os.chdir(os.path.dirname(__file__))

    try:
        # Render using manim command
        cmd = f"manim -pql {__file__} {scene_name} -o {project_name}.mp4"
        os.system(cmd)

        # Move the output file
        output_file = f"media/videos/{scene_name}/{project_name}.mp4"
        if os.path.exists(output_file):
            final_path = os.path.join("..", "videos", f"{project_name}.mp4")
            os.rename(output_file, final_path)
            print(f"Video generated: {final_path}")
        else:
            print("Video generation failed")
    finally:
        os.chdir(original_dir)


if __name__ == "__main__":
    if len(sys.argv) > 1:
        generate_video(sys.argv[1])
    else:
        print("Usage: python generate_video.py <project_name>")
