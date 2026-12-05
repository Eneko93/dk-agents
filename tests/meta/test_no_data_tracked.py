"""Governance: personal data must never be tracked by git (handoff rule 6, architecture §8)."""

import shutil
import subprocess
from pathlib import Path

import pytest

REPO_ROOT = Path(__file__).resolve().parents[2]


def _git(*args: str) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        ["git", *args], cwd=REPO_ROOT, capture_output=True, text=True, check=False
    )


@pytest.fixture(scope="module")
def in_git_repo() -> None:
    if shutil.which("git") is None or _git("rev-parse", "--git-dir").returncode != 0:
        pytest.skip("not a git repository yet")


@pytest.mark.usefixtures("in_git_repo")
def test_nothing_under_data_is_tracked() -> None:
    tracked = _git("ls-files", "--", "data").stdout.split()
    assert tracked == [], f"Personal-data folder has tracked files: {tracked}"


@pytest.mark.usefixtures("in_git_repo")
def test_no_env_file_is_tracked() -> None:
    tracked = [f for f in _git("ls-files").stdout.split() if Path(f).name.startswith(".env")]
    assert tracked in ([], [".env.example"]), f"Secret files tracked: {tracked}"


def test_gitignore_covers_data_and_env() -> None:
    lines = (REPO_ROOT / ".gitignore").read_text(encoding="utf-8").splitlines()
    assert "data/" in lines
    assert ".env" in lines
