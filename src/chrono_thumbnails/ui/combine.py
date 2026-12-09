"""Combine all files into one picture (decision D-027): after a run, the sheets it saved are read back and put side by side in one
picture, or one per pack of so many sheets, in the folder of the first sheet. Runs in a background thread; every failure is a
ValueError or OSError with a message for the person, never a crash (OR-4)."""
import threading
from pathlib import Path

from PySide6.QtGui import QColor, QImage, QPainter

from chrono_thumbnails.config.fields import FORMAT_JPG
from chrono_thumbnails.config.settings import ProgramSettings
from chrono_thumbnails.core.combine import pack, pack_size, packs
from chrono_thumbnails.core.sheetname import combined_base
from chrono_thumbnails.engine.jobs import Cancelled, wait_while_held
from chrono_thumbnails.engine.sheetfiles import naming_rules, release_name, take_name
from chrono_thumbnails.ui.sheet import QT_LARGEST_SIZE
from chrono_thumbnails.ui.sheeteffects import unlimited_reader
from chrono_thumbnails.ui.sheetjob import save_image
from chrono_thumbnails.core.language import _

# --- Version ------------------------------------------------------------
__version__ = "combine.py 3.0.132"

# --- Version history ----------------------------------------------------
# v3.0.132: One _combined_picture holds the size check; pictures read through unlimited_reader (D-034)
# v2.0.123: Its messages name the labels the Settings window shows today
# v2.0.121: Every text in the chosen language (D-033)
# v0.0.65: Stacked in one column and named "_<folder of the first video>.all", with "_pack.0001" per pack (D-027)
# v0.0.61: Initial: the sheets of a run in one picture, Horizontally or close to a square, in packs (D-027)

JPEG_LARGEST_SIDE: int = 65535  # a JPEG file cannot hold a wider or higher picture


def _read(path: Path) -> QImage:
    reader = unlimited_reader(path)
    image = reader.read()
    if image.isNull():
        raise OSError(_('the sheet {path} could not be read ({errorString})').format(path=path, errorString=reader.errorString()))
    return image


def _check_size(width: int, height: int, file_format: str) -> None:
    if file_format == FORMAT_JPG and max(width, height) > JPEG_LARGEST_SIDE:
        raise ValueError(_('the combined picture of {width} x {height} pixels is too large for a JPEG file, which holds at most {JPEG_LARGEST_SIDE} pixels a side; choose PNG (File type, Files) or fewer Sheets per picture').format(width=width, height=height, JPEG_LARGEST_SIDE=JPEG_LARGEST_SIDE))


def _combined_picture(width: int, height: int) -> QImage:
    """An empty picture of this size; ValueError when this computer cannot hold it."""
    picture = QImage(width, height, QImage.Format.Format_RGB32) if width <= QT_LARGEST_SIZE and height <= QT_LARGEST_SIZE else QImage()
    if picture.isNull():
        raise ValueError(_('the combined picture of {width} x {height} pixels is too large to make on this computer').format(width=width, height=height))
    return picture


def combine_sheets(sheets: list[Path], program: ProgramSettings, background: str, folder_name: str, cancelled: threading.Event) -> list[Path]:
    """The combined pictures of these sheets, in their order: one of all of them, or one per pack of "in pack" sheets, numbered
    then; each sheet at its own size, in one row with Horizontally, else in the columns closest to a square; the room around
    smaller sheets in the background colour. Named "Combined" with the run's start, in the folder of the first sheet, by the
    naming rules' numbers. Raises ValueError for a bad "in pack" or a picture too large, OSError when a sheet cannot be read or
    the picture cannot be saved, Cancelled after a cancel."""
    size = pack_size(program.text("combine_pack"))
    rules = naming_rules(program)
    horizontally = program.flag("combine_horizontally")
    groups = packs(sheets, size)
    saved: list[Path] = []
    for number, group in enumerate(groups, 1):
        images: list[QImage] = []
        for path in group:
            wait_while_held(cancelled)  # Stop holds Combine between sheets (D-018 item 15)
            if cancelled.is_set():
                raise Cancelled
            images.append(_read(path))
        packing = pack([(image.width(), image.height()) for image in images], horizontally)
        _check_size(packing.width, packing.height, rules.extension)
        picture = _combined_picture(packing.width, packing.height)
        picture.fill(QColor(background))
        painter = QPainter(picture)
        try:
            for image, (left, top) in zip(images, packing.places, strict=True):
                painter.drawImage(left, top, image)
        finally:
            painter.end()
        base = combined_base(folder_name, number if len(groups) > 1 else 0)
        path, reserved = take_name(sheets[0].parent, base, rules)
        written = False
        try:
            save_image(picture, path, program)
            written = True
        finally:
            # whatever happened, the name is free again; a save that failed leaves no empty file behind (D-026 item 5)
            release_name(path, remove_empty=reserved and not written)
        saved.append(path)
    return saved
