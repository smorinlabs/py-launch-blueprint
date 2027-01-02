"""Template-only bootstrap skill checks; removed in generated projects."""

import re

from tests.meta.test_codex_astral_plugin import (
    REPO_ROOT,
    _frontmatter_description,
)

SKILL_DIR = REPO_ROOT / ".claude" / "skills" / "new-python-project"


def test_repo_project_skill_description_stays_codex_compatible() -> None:
    skill_text = (SKILL_DIR / "SKILL.md").read_text()

    assert len(_frontmatter_description(skill_text)) <= 1024


def test_bootstrap_uses_one_stable_release_independent_of_the_project_lock() -> None:
    skill = (SKILL_DIR / "SKILL.md").read_text(encoding="utf-8")
    assert (
        "uvx --prerelease disallow --isolated --refresh-package template-press --from 'template-press<8' press --version"
        in skill
    )
    assert not re.search(r"template-press==\d", skill)
    for command in ("check-tools", "clean", "rebrand", "verify"):
        assert f'uvx --from "$press_spec" press {command}' in skill
    workflow = (REPO_ROOT / ".github/workflows/press-verify.yml").read_text(
        encoding="utf-8"
    )
    assert ".github/workflows/bootstrap-acceptance.yml" in workflow
    assert (
        "uvx --prerelease disallow --isolated --refresh-package template-press --from 'template-press<8' press verify"
        in workflow
    )
    assert "uv run --locked press verify" in workflow
