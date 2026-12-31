"""Validate every authored skill directory in this repository.

Every hand-authored skill under ``skills/`` is checked with the same engine CI
and ``mise run skills-validate`` use, so regressions in a skill are caught
without dedicated tests.
"""

from __future__ import annotations

from python_skills.skills import discover_skills, format_issues, validate_repository


def test_repository_validates_cleanly() -> None:
    """Every skill directory validates without errors."""
    issues = validate_repository()
    errors = [issue for issue in issues if issue.level == "error"]
    assert not errors, format_issues(errors)


def test_primary_skills_are_present() -> None:
    """The Python skillset's locally served skills ship in this repository."""
    names = {skill.name for skill in discover_skills()}
    assert {"python-ultimate", "uv"} <= names, names


def test_skills_carry_no_version_metadata() -> None:
    """Frontmatter stays minimal: no version fields, per template decision."""
    for skill in discover_skills():
        assert "version" not in skill.frontmatter, skill.name
