#!/usr/bin/env python3
"""
Generate README templates for all MCP Mastery days
"""

import os
from pathlib import Path

# Day templates for different phases
DAY_TEMPLATES = {
    "foundation": {
        "days": list(range(1, 15)),
        "template": """# Day {day}: {title}

## 🎯 Today's Objective
{objective}

## 📚 Learning Materials
- [MCP Documentation](https://modelcontextprotocol.io/docs/)
- [Specification](https://modelcontextprotocol.io/specification/2025-06-18/)

## 🔍 Key Concepts to Master
{concepts}

## ✅ Today's Tasks
- [ ] Read assigned materials (20 min)
- [ ] Complete practical exercise (25 min)
- [ ] Update notes section (15 min)

## 📝 Notes Section
Write your understanding and key takeaways here:

```
[Your notes here]
```

## ✅ Day Complete Checklist
- [ ] Completed all reading materials
- [ ] Completed practical exercise
- [ ] Updated notes section
- [ ] Ready to move to next day

## 🔗 Quick Links
- [Previous Day](../day-{prev_day:02d}/README.md)
- [Next Day](../day-{next_day:02d}/README.md)
- [Phase Overview](../../README.md)
- [Dashboard](../../../dashboard/index.html)

---
*Time invested: 1 hour | Phase 1: Foundation & Understanding*""",
    },
    "implementation": {
        "days": list(range(15, 113)),
        "template": """# Day {day}: {title}

## 🎯 Today's Objective
{objective}

## 🔧 Development Tasks
- [ ] Setup/Review (10 min)
- [ ] Core Implementation (35 min)
- [ ] Testing & Validation (10 min)
- [ ] Documentation (5 min)

## 💻 Code Implementation

### Today's Code:
```python
# Your implementation here
```

### Key Files:
- `{day_folder}/server.py` - Main implementation
- `{day_folder}/README.md` - This guide
- `{day_folder}/notes.md` - Your progress notes

## 🧪 Testing Instructions
{testing}

## 📊 Success Criteria
- [ ] Code runs without errors
- [ ] Functionality works as expected
- [ ] Tests pass successfully
- [ ] Documentation updated

## 📝 Notes Section
```
[Document your experience, challenges, and solutions]
```

## 🔗 Quick Links
- [Previous Day](../day-{prev_day:02d}/README.md)
- [Next Day](../day-{next_day:02d}/README.md)
- [Phase Overview](../../README.md)
- [Dashboard](../../../dashboard/index.html)

---
*Time invested: 1 hour | {phase_title}*""",
    },
}

# Day-specific content
DAY_CONTENT = {
    1: {
        "title": "Protocol Architecture",
        "objective": "Understand MCP client-host-server model",
        "concepts": "Architecture, components, design principles",
    },
    2: {
        "title": "JSON-RPC Fundamentals",
        "objective": "Master JSON-RPC 2.0 protocol basics",
        "concepts": "Requests, responses, notifications",
    },
    3: {
        "title": "Message Types",
        "objective": "Learn MCP message structure and flow",
        "concepts": "Message format, ID handling, error codes",
    },
    4: {
        "title": "Capability Negotiation",
        "objective": "Understand client-server capability exchange",
        "concepts": "Capabilities, feature negotiation, compatibility",
    },
    5: {
        "title": "Tools Overview",
        "objective": "Learn about MCP tools and their usage",
        "concepts": "Tool definition, schema, model control",
    },
    6: {
        "title": "Resources Overview",
        "objective": "Understand MCP resources and data access",
        "concepts": "Resource URIs, MIME types, templates",
    },
    7: {
        "title": "Prompts Overview",
        "objective": "Master MCP prompts and templates",
        "concepts": "Prompt structure, parameters, user control",
    },
    8: {
        "title": "Environment Setup",
        "objective": "Set up Python development environment",
        "concepts": "Python, uv, virtual environments",
    },
    9: {
        "title": "MCP SDK Installation",
        "objective": "Install and configure MCP SDK",
        "concepts": "FastMCP, dependencies, project structure",
    },
    10: {
        "title": "Claude Desktop Setup",
        "objective": "Configure Claude Desktop for MCP testing",
        "concepts": "Configuration, connections, testing",
    },
    11: {
        "title": "Development Workspace",
        "objective": "Organize project structure and tools",
        "concepts": "Folder structure, git, documentation",
    },
    12: {
        "title": "Transport Layers",
        "objective": "Understand STDIO vs HTTP transports",
        "concepts": "Transport protocols, pros/cons, use cases",
    },
    13: {
        "title": "Debugging Setup",
        "objective": "Set up debugging and monitoring tools",
        "concepts": "Logging, error handling, inspection",
    },
    14: {
        "title": "Environment Review",
        "objective": "Review and test complete setup",
        "concepts": "Integration testing, troubleshooting",
    },
    15: {
        "title": "Hello World Server",
        "objective": "Create first working MCP server",
        "concepts": "FastMCP, basic tools, connection",
    },
    # Add more days as needed...
}


def generate_day_readme(day: int, phase_folder: str, phase_title: str):
    """Generate README for a specific day"""

    # Determine template type
    if day <= 14:
        template_type = "foundation"
    else:
        template_type = "implementation"

    # Get day content
    day_info = DAY_CONTENT.get(
        day,
        {
            "title": f"Day {day} Tasks",
            "objective": f"Complete Day {day} objectives",
            "concepts": "Key concepts for today",
        },
    )

    # Calculate navigation
    prev_day = max(1, day - 1)
    next_day = min(112, day + 1)

    # Get template
    template = DAY_TEMPLATES[template_type]["template"]

    # Format template
    content = template.format(
        day=day,
        day_folder=f"day-{day:02d}",
        title=day_info["title"],
        objective=day_info["objective"],
        concepts=day_info.get("concepts", "Key concepts for today"),
        testing="Run and test today's implementation",
        prev_day=prev_day,
        next_day=next_day,
        phase_title=phase_title,
    )

    return content


def create_phase_readme(
    phase_folder: str, phase_title: str, description: str, days: list
):
    """Create overview README for a phase"""

    days_list = "\n".join(
        [f"- [Day {day:02d}](days/day-{day:02d}/README.md)" for day in days]
    )

    return f"""# {phase_title}

{description}

## 📅 Days in This Phase

{days_list}

## 🎯 Phase Objectives
- Master the core concepts covered in this phase
- Complete practical implementations
- Build foundational knowledge for next phase

## 📊 Progress Tracking
Track your progress through each day and update your completion status.

## 🔗 Navigation
- [Dashboard](../../dashboard/index.html)
- [Main Roadmap](../../MCP_MASTERY_ROADMAP.md)

---
*Phase Duration: {len(days)} days*
"""


def main():
    """Generate all README files"""

    phases_data = [
        (
            "phase-01-foundation",
            "Phase 1: Foundation & Understanding",
            "Master core concepts and MCP architecture",
            list(range(1, 15)),
        ),
        (
            "phase-02-environment",
            "Phase 2: Environment Setup",
            "Set up development environment and tools",
            [8, 9, 10, 11, 12, 13, 14],
        ),
        (
            "phase-03-basic-implementation",
            "Phase 3: Basic Server Implementation",
            "Build your first working MCP server",
            list(range(15, 29)),
        ),
        (
            "phase-04-advanced-features",
            "Phase 4: Advanced Server Features",
            "Implement resources, prompts, and advanced features",
            list(range(29, 43)),
        ),
        (
            "phase-05-production-ready",
            "Phase 5: Production-Ready Servers",
            "Security, performance, and reliability",
            list(range(43, 57)),
        ),
        (
            "phase-06-specialized-servers",
            "Phase 6: Specialized Server Types",
            "Database, API, and file system servers",
            list(range(57, 71)),
        ),
        (
            "phase-07-advanced-patterns",
            "Phase 7: Advanced Patterns & Architecture",
            "Multi-server orchestration and frameworks",
            list(range(71, 85)),
        ),
        (
            "phase-08-testing-deployment",
            "Phase 8: Testing & Deployment",
            "Testing strategies and production deployment",
            list(range(85, 99)),
        ),
        (
            "phase-09-projects",
            "Phase 9: Real-World Projects",
            "Portfolio projects and community contribution",
            list(range(99, 113)),
        ),
        (
            "phase-10-mastery",
            "Phase 10: Mastery & Teaching",
            "Advanced topics and knowledge sharing",
            [],
        ),
    ]

    base_path = Path("phases")

    for phase_folder, phase_title, description, days in phases_data:
        phase_path = base_path / phase_folder

        # Create phase README
        phase_readme = create_phase_readme(phase_folder, phase_title, description, days)
        with open(phase_path / "README.md", "w") as f:
            f.write(phase_readme)

        # Create day READMEs
        for day in days:
            day_folder = phase_path / "days" / f"day-{day:02d}"
            day_folder.mkdir(parents=True, exist_ok=True)

            # Only create if doesn't exist (to preserve existing ones)
            readme_path = day_folder / "README.md"
            if not readme_path.exists():
                day_content = generate_day_readme(day, phase_folder, phase_title)
                with open(readme_path, "w") as f:
                    f.write(day_content)

                # Also create a notes file
                notes_path = day_folder / "notes.md"
                with open(notes_path, "w") as f:
                    f.write(
                        f"""# Day {day} Notes

## 📝 Today's Progress
- Start time:
- End time:
- Total time: 1 hour

## ✅ Completed Tasks
- [ ] Task 1
- [ ] Task 2
- [ ] Task 3

## 💡 Key Learnings

## 🚧 Challenges Encountered

## 🔄 Tomorrow's Focus

## 📎 Resources Used

## 💭 Reflection
"""
                    )

    print("✅ Generated README files for all days!")
    print("📁 Check the phases/ directory for all generated content")


if __name__ == "__main__":
    main()
