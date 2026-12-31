"""Template-only bootstrap skill checks; removed in generated projects."""

import re
import tomllib

from tests.meta.test_codex_astral_plugin import (
    REPO_ROOT,
    _frontmatter_description,
)

SKILL_DIR = REPO_ROOT / ".claude" / "skills" / "new-python-project"


def test_repo_project_skill_description_stays_codex_compatible() -> None:
    skill_text = (SKILL_DIR / "SKILL.md").read_text()

    assert len(_frontmatter_description(skill_text)) <= 1024


def test_bootstrap_docs_name_the_pinned_press_version() -> None:
    project = tomllib.loads((REPO_ROOT / "pyproject.toml").read_text(encoding="utf-8"))
    pins = [
        match[1]
        for requirement in project["dependency-groups"]["dev"]
        if (match := re.match(r"template-press==([\w.]+)", requirement))
    ]
    assert len(pins) == 1
    skill = (SKILL_DIR / "SKILL.md").read_text(encoding="utf-8")
    readme = (SKILL_DIR / "README.md").read_text(encoding="utf-8")

    for text in (skill, readme):
        assert set(re.findall(r"template-press==(\d[\w.]*)", text)) == set(pins)
    assert re.findall(r'version\("template-press"\).*= "([^"]+)"', skill) == pins
