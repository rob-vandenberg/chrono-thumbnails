"""Factory reset (D-032, the owner, Q223): every settings file of Chrono Thumbnails is deleted, its profiles and its window sizes and
places included, by deleting its whole settings folder and nothing outside it. The program restarts afterwards (ui/leaving.py)."""
import shutil
from pathlib import Path

from chrono_thumbnails.config.profile import SETTINGS_FOLDER_NAME, config_folder
from chrono_thumbnails.core.language import _

# --- Version ------------------------------------------------------------
__version__ = "factoryreset.py 3.1.149"

# --- Version history ----------------------------------------------------
# v3.1.149: A file that cannot be deleted is skipped and the rest is deleted (D-037)
# v3.0.132: The folder name comes from config.profile, written once (D-034)
# v2.0.121: Every text in the chosen language (D-033)
# v2.0.120: Initial release (D-032)

FOLDER_NAME: str = SETTINGS_FOLDER_NAME  # the same name as where the settings are kept, written once (D-034)


class FactoryResetFailed(Exception):
    """A file or folder that could not be deleted, and why."""

    def __init__(self, path: Path, reason: str) -> None:
        super().__init__(f"{path}: {reason}")
        self.path: Path = path
        self.reason: str = reason


def delete_all_settings(folder: Path | None = None) -> None:
    """Delete the settings folder with everything in it. Only a folder called chrono-thumbnails is ever deleted, so a strange setting
    of the system can never make this delete anything else. A folder that is not there is already reset. A file or folder that
    cannot be deleted is skipped and the rest is deleted."""
    target = config_folder() if folder is None else folder
    if target.name != FOLDER_NAME:
        raise FactoryResetFailed(target, _("not the settings folder of Chrono Thumbnails"))
    if not target.exists():
        return

    def skipped(_function: object, _path: str, _error: BaseException) -> None:
        pass  # a file that cannot be deleted is skipped; the rest is deleted (APPLICATION-REQUIREMENTS 12.2.7, D-037)

    shutil.rmtree(target, onexc=skipped)
