"""How large the program draws itself (D-031), translated from Chrono IP Scanner's program_scale.cpp (1.4.128): the UI scaling in
percent of the size the desktop uses, the sizes and fonts at 100 % as large as the scale in use draws them, and when_scaled(), which
sets a size again at every change of the scale."""
from collections.abc import Callable

from PySide6.QtCore import QCoreApplication, QEvent, QObject, QTimer, Signal
from PySide6.QtGui import QFont, QFontInfo
from PySide6.QtWidgets import QApplication

from chrono_thumbnails.ui.exactfont import exact_font, forget_unused_exact_fonts, plain_font, start_new_exact_fonts

# --- Version ------------------------------------------------------------
__version__ = "programscale.py 3.0.132"

# --- Version history ----------------------------------------------------
# v3.0.132: Comments say why the scale is one for the program (D-034)
# v2.0.118: Initial release, translated from Chrono IP Scanner's program_scale.cpp (D-031)

SMALLEST_SCALE: int = 50
LARGEST_SCALE: int = 200
SCALE_STEP: int = 5
STANDARD_SCALE: int = 100
CLEANING_MILLISECONDS: int = 3000


class _State:
    """The program's one scale, as Qt's application font is one."""

    scale_in_use: int = STANDARD_SCALE
    unscaled: QFont | None = None  # the size the program started with: every scale is worked out from it, so none is scaled twice
    cleaning: QTimer | None = None
    measuring: bool = False  # while the scaled style is asked at 100 %, to be scaled as a whole afterwards


def _unscaled_font() -> QFont:
    if _State.unscaled is None:
        _State.unscaled = QFont(QApplication.font())
    return _State.unscaled


def valid_program_scale(percent: int) -> int:
    """Within the limits and on a step."""
    limited = min(max(percent, SMALLEST_SCALE), LARGEST_SCALE)
    return (limited + SCALE_STEP // 2) // SCALE_STEP * SCALE_STEP


def usable_scale(stored: object) -> int:
    """The scale a stored value asks for: a whole number from 50 to 200, on a step; anything else gives 100 (D-031)."""
    if isinstance(stored, bool) or not isinstance(stored, int) or not SMALLEST_SCALE <= stored <= LARGEST_SCALE:
        return STANDARD_SCALE
    return valid_program_scale(stored)


def set_program_scale(percent: int) -> None:
    """Puts it in use at once, on every window."""
    at_full_size = _unscaled_font()
    valid = valid_program_scale(percent)
    if valid == _State.scale_in_use:
        return
    _State.scale_in_use = valid
    start_new_exact_fonts()
    QApplication.setFont(scaled_font(at_full_size))
    # The sizes of the style have changed with the font, and only this makes every widget measure itself again. Queued behind the
    # new font, or they would measure with the old one.
    for widget in QApplication.allWidgets():
        QCoreApplication.postEvent(widget, QEvent(QEvent.Type.StyleChange))
    notifier().changed.emit()
    if _State.cleaning is None:  # once the person is done with the slider
        cleaning = QTimer(QCoreApplication.instance())
        cleaning.setSingleShot(True)
        cleaning.setInterval(CLEANING_MILLISECONDS)
        cleaning.timeout.connect(forget_unused_exact_fonts)
        _State.cleaning = cleaning
    _State.cleaning.start()


def is_measuring_at_full_size() -> bool:
    """While the style is asked at 100 %, to be scaled as a whole afterwards."""
    return _State.measuring


def set_measuring_at_full_size(measuring: bool) -> None:
    _State.measuring = measuring


def program_scale() -> int:
    return _State.scale_in_use


def scaled_size(size: float) -> int:
    """A size at 100 %, as large as the scale in use draws it: rounded once, and never less than one pixel where it was something
    at all."""
    scaled = size if _State.measuring else size * _State.scale_in_use / 100.0
    if size <= 0:
        return round(scaled)
    return max(1, round(scaled))


def scaled_font(at_full_size: QFont) -> QFont:
    """A font at 100 %, as large as the scale in use draws it: the size it is drawn in at 100 %, times the scale, exactly."""
    if _State.scale_in_use == STANDARD_SCALE:
        return plain_font(at_full_size)
    return exact_font(at_full_size, QFontInfo(plain_font(at_full_size)).pixelSize() * _State.scale_in_use / 100.0)


def program_font_at_full_size() -> QFont:
    """The font of the program at 100 %."""
    return _unscaled_font()


class ProgramScaleNotifier(QObject):
    """Tells what is not told by the fonts and the style that the scale changed."""

    changed = Signal()


_notifier: list[ProgramScaleNotifier] = []  # the one notifier of the program's one scale, as Qt's application font is one


def notifier() -> ProgramScaleNotifier:
    if not _notifier:
        _notifier.append(ProgramScaleNotifier())
    return _notifier[0]


class _Follower(QObject):
    """Runs apply at every change of the scale for as long as its owner lives: a child of the owner, so it goes with it."""

    def __init__(self, owner: QObject, apply: Callable[[], None]) -> None:
        super().__init__(owner)
        self.apply = apply
        notifier().changed.connect(self.run)

    def run(self) -> None:
        self.apply()


def when_scaled(owner: QObject, apply: Callable[[], None]) -> None:
    """Runs apply now, and again at every change of the scale for as long as owner lives."""
    apply()
    _Follower(owner, apply)
