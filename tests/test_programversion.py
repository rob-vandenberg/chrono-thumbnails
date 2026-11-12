import re
import tomllib
from pathlib import Path

import pytest

from chrono_thumbnails.core import programversion
from chrono_thumbnails.core.programversion import PROJECT_FILE, program_version

# --- Version ------------------------------------------------------------
__version__ = "test_programversion.py 0.0.39"

# --- Version history ----------------------------------------------------
# v0.0.39: Initial: the version comes from pyproject.toml, else from the installed package, else none


def test_the_version_is_the_one_in_pyproject() -> None:
    # PY-2: the version lives in one place
    with PROJECT_FILE.open("rb") as file:
        expected = tomllib.load(file)["project"]["version"]
    assert program_version() == expected and re.fullmatch(r"\d+\.\d+\.\d+", expected)


@pytest.mark.parametrize("content", [None, "this is [not toml", '[project]\nname = "another-program"\nversion = "1.2.3"\n'])
def test_without_a_usable_pyproject_the_installed_version_is_used(tmp_path: Path, monkeypatch: pytest.MonkeyPatch,
                                                                  content: str | None) -> None:
    # OR-4: a missing or damaged file, or another program's file, never gives a wrong version or a crash
    project_file = tmp_path / "pyproject.toml"
    if content is not None:
        project_file.write_text(content)

    def installed(name: str) -> str:
        return "9.8.7"

    monkeypatch.setattr(programversion.metadata, "version", installed)
    assert program_version(project_file) == "9.8.7"


def test_without_any_version_none_is_shown(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    def not_installed(name: str) -> str:
        raise programversion.metadata.PackageNotFoundError(name)

    monkeypatch.setattr(programversion.metadata, "version", not_installed)
    assert program_version(tmp_path / "pyproject.toml") == ""
