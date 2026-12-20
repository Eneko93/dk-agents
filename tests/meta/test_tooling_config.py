"""Governance: the guards themselves must be active, not just present (playbook P7).

Browsers drop the leading dot when downloading `.pre-commit-config.yaml`. Twice that left the
real hook file stale while every hook that did run passed. These tests fail loudly instead.
"""

from pathlib import Path

import pytest

REPO_ROOT = Path(__file__).resolve().parents[2]
PRE_COMMIT = REPO_ROOT / ".pre-commit-config.yaml"
CI = REPO_ROOT / ".github" / "workflows" / "ci.yml"

EXPECTED_HOOKS = (
    "id: gitleaks",
    "id: ruff-check",
    "id: ruff-format",
    "id: mypy",
    "id: lint-imports",
)
EXPECTED_CI_STEPS = ("ruff check", "ruff format", "mypy", "lint-imports", "pytest")


def test_no_dotless_copies_of_protected_configs() -> None:
    strays = [
        name
        for name in ("pre-commit-config.yaml", "gitignore", "gitattributes", "python-version")
        if (REPO_ROOT / name).exists()
    ]
    assert strays == [], f"Rename to the dotted name (browser dropped the dot): {strays}"


def test_pre_commit_config_has_every_hook() -> None:
    assert PRE_COMMIT.is_file(), ".pre-commit-config.yaml is missing: hooks never run"
    text = PRE_COMMIT.read_text(encoding="utf-8")
    missing = [hook for hook in EXPECTED_HOOKS if hook not in text]
    assert missing == [], f".pre-commit-config.yaml lacks hooks: {missing}"


@pytest.mark.parametrize("step", EXPECTED_CI_STEPS)
def test_ci_runs_every_check(step: str) -> None:
    assert CI.is_file(), "CI workflow is missing"
    assert step in CI.read_text(encoding="utf-8"), f"CI does not run: {step}"
