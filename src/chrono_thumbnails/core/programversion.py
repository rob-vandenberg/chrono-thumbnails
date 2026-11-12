"""The version of Chrono Thumbnails, shown in the main window's title. It lives in one place, pyproject.toml (PY-2): in the project
folder that file is read itself, because the installed package's information keeps the version of the last install. Without the
file, as in an installed package, that information is used; without either, no version is shown, never a crash."""
import tomllib
from importlib import metadata
from pathlib import Path

# --- Version ------------------------------------------------------------
__version__ = "programversion.py 0.0.39"

# --- Version history ----------------------------------------------------
# v0.0.39: Initial: the version from pyproject.toml, else from the installed package

PROJECT_FILE: Path = Path(__file__).resolve().parents[3] / "pyproject.toml"  # core -> chrono_thumbnails -> src -> the project folder


def program_version(project_file: Path = PROJECT_FILE) -> str:
    """The version as "x.y.z"; empty when it cannot be found."""
    try:
        with project_file.open("rb") as file:
            project = tomllib.load(file).get("project", {})
        version = project.get("version") if isinstance(project, dict) and project.get("name") == "chrono-thumbnails" else None
        if isinstance(version, str):
            return version
    except (OSError, tomllib.TOMLDecodeError):
        pass
    try:
        return metadata.version("chrono-thumbnails")
    except metadata.PackageNotFoundError:
        return ""
