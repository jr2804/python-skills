"""Lean tests for the uv skill: structure and required execution rules only."""

from __future__ import annotations

from pathlib import Path

SKILL_DIR = Path(__file__).resolve().parent.parent


def test_frontmatter_declares_this_directory() -> None:
    """The frontmatter names this directory and states when the skill applies."""
    text = (SKILL_DIR / "SKILL.md").read_text(encoding="utf-8")
    assert text.startswith("---\n")
    assert "\nname: uv\n" in text
    assert "Use when" in text


def test_skill_states_the_required_execution_rules() -> None:
    """The non-negotiable uv rules from the skill brief are present."""
    text = (SKILL_DIR / "SKILL.md").read_text(encoding="utf-8")
    for phrase in (
        "uv run <script.py>",
        "uv run -m <module>",
        "uv run python",
        "uv add <package>",
        "pip install",
        "uv 0.14",
    ):
        assert phrase in text, phrase


def test_reference_documents_exist() -> None:
    """Every reference linked from SKILL.md lives next to it."""
    text = (SKILL_DIR / "SKILL.md").read_text(encoding="utf-8")
    for name in ("projects.md", "scripts.md", "ci.md"):
        assert f"references/{name}" in text
        assert (SKILL_DIR / "references" / name).is_file()
