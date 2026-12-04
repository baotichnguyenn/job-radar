"""Tests for tools/lint_vault.py. Run: pytest -q"""
import shutil
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "tools"))
from lint_vault import lint  # noqa: E402

FIXTURE = Path(__file__).parent / "fixtures" / "vault_ok"
TEMPLATES = Path(__file__).resolve().parent.parent / "vault-templates"


def test_good_vault_has_no_errors():
    report = lint(FIXTURE)
    assert report["errors"] == []
    assert report["skills"]["Python"]["level"] == "deep"
    assert report["skills"]["C++"]["level"] == "built"      # matched via alias 'cpp'
    assert report["skills"]["Linux"]["level"] == "studied"
    assert report["learning_targets"] == {"Linux": "2027-02"}
    assert report["ignored_notes"] == 1                      # the freeform note


def test_broken_notes_are_caught(tmp_path):
    vault = tmp_path / "vault"
    shutil.copytree(FIXTURE, vault)
    (vault / "projects" / "Bad.md").write_text(
        "---\ntype: project\nstatus: done\nskills_built: [Pyhton]\n---\n", encoding="utf-8"
    )
    errors = "\n".join(lint(vault)["errors"])
    assert "'start' is a required property" in errors
    assert "'done' is not one of" in errors                  # wrong status value
    assert "unknown skill 'Pyhton' — did you mean 'Python'?" in errors


def test_end_before_start(tmp_path):
    vault = tmp_path / "vault"
    shutil.copytree(FIXTURE, vault)
    (vault / "experience" / "Backwards.md").write_text(
        "---\ntype: experience\norg: X\nrole: Y\nemployment: club\nstart: 2026-05\nend: 2026-01\n"
        "skills_built: [Python]\nmetrics: ['3 events run']\n---\n",
        encoding="utf-8",
    )
    assert any("is before start" in e for e in lint(vault)["errors"])


def test_templates_pass_the_schema(tmp_path):
    """Every template must be valid once its skills exist, or copying it would start you off broken."""
    vault = tmp_path / "vault"
    vault.mkdir()
    for template in TEMPLATES.glob("*.md"):
        shutil.copy(template, vault / template.name)
    for skill in ["Python", "AWS Lambda", "C"]:  # skills the templates reference (C++ comes from skill.md)
        (vault / f"{skill}.md").write_text("---\ntype: skill\ncategory: language\n---\n", encoding="utf-8")
    (vault / "skill.md").rename(vault / "C++.md")
    assert lint(vault)["errors"] == []
