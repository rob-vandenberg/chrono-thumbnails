"""Factory reset (D-032, the owner, Q223): every settings file of Chrono Thumbnails is deleted, its profiles and its window sizes and
places included, by deleting its whole settings folder and nothing outside it. The program restarts afterwards (ui/leaving.py)."""
import shutil
from pathlib import Path

from chrono_thumbnails.config.profile import config_folder
from chrono_thumbnails.core.language import _

# --- Version ------------------------------------------------------------
__version__ = "factoryreset.py 2.0.121"

# --- Version history ----------------------------------------------------
# v2.0.121: Every text in the chosen language (D-033)
# v2.0.120: Initial release (D-032)

FOLDER_NAME: str = "chrono-thumbnails"


class FactoryResetFailed(Exception):
    """A file or folder that could not be deleted, and why."""

    def __init__(self, path: Path, reason: str) -> None:
        super().__init__(f"{path}: {reason}")
        self.path: Path = path
        self.reason: str = reason


def delete_all_settings(folder: Path | None = None) -> None:
    """Delete the settings folder with everything in it. Only a folder called chrono-thumbnails is ever deleted, so a strange setting
    of the system can never make this delete anything else. A folder that is not there is already reset."""
    target = config_folder() if folder is None else folder
    if target.name != FOLDER_NAME:
        raise FactoryResetFailed(target, _("not the settings folder of Chrono Thumbnails"))
    if not target.exists():
        return
    failures: list[FactoryResetFailed] = []

    def failed(_function: object, path: str, error: BaseException) -> None:
        reason = error.strerror if isinstance(error, OSError) and error.strerror else str(error)
        failures.append(FactoryResetFailed(Path(path), reason))

    shutil.rmtree(target, onexc=failed)
    if failures:
        raise failures[0]
