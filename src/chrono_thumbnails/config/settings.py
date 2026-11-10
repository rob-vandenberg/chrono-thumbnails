"""The settings of the program itself, apart from the profiles: the last folders and profile, the number of videos at the same time
and the window sizes. A missing or damaged file gives the defaults; it never stops the program."""
import json
import os
from dataclasses import asdict, dataclass, field
from pathlib import Path

from chrono_thumbnails.config.profile import config_folder

# --- Version ------------------------------------------------------------
__version__ = "settings.py 0.0.3"

# --- Version history ----------------------------------------------------
# v0.0.3: The project is called Chrono Thumbnails
# v0.0.2: A number too long to read gives the defaults
# v0.0.1: Initial


def default_parallel() -> int:
    return max(1, os.cpu_count() or 1)


@dataclass
class Settings:
    last_folder: str = ""
    include_subfolders: bool = True
    last_profile: str = ""
    parallel_videos: int = field(default_factory=default_parallel)
    main_window_geometry: str = ""  # Qt's saved geometry, as base64
    editor_window_geometry: str = ""


def settings_file() -> Path:
    return config_folder() / "settings.json"


def load_settings() -> Settings:
    settings = Settings()
    try:
        data = json.loads(settings_file().read_text(encoding="utf-8"))
    except (OSError, ValueError, RecursionError):  # ValueError covers damaged text and numbers too long to read
        return settings
    if not isinstance(data, dict):
        return settings
    for name, default in asdict(settings).items():
        value = data.get(name)
        if type(value) is type(default):
            setattr(settings, name, value)
    if settings.parallel_videos < 1:
        settings.parallel_videos = default_parallel()
    return settings


def save_settings(settings: Settings) -> None:
    """Raises OSError when the file cannot be written."""
    path = settings_file()
    path.parent.mkdir(parents=True, exist_ok=True)
    temporary = path.with_name(".settings.saving")
    temporary.write_text(json.dumps(asdict(settings), indent=2) + "\n", encoding="utf-8")
    os.replace(temporary, path)
