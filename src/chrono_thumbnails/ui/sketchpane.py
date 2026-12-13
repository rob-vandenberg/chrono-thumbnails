"""The drawing pane of the Settings window (D-029): the sheet of the profile shown, drawn at once as numbered rectangles for a video
of a length and shape of the person's choosing, so a change of the layout, the order or the moments shows while it is made. Its
handle, its closed strip in the window's margin and its round buttons work as those of Chrono IP Scanner's Settings window."""
from collections.abc import Callable
from fractions import Fraction
from pathlib import Path
from typing import override

from PySide6.QtCore import QEvent, QPointF, QRect, QRectF, QSize, Qt, QTime, Signal
from PySide6.QtGui import QColor, QEnterEvent, QFont, QMouseEvent, QPainter, QPainterPath, QPaintEvent, QPalette, QPen
from PySide6.QtWidgets import (QAbstractButton, QHBoxLayout, QLabel, QPushButton, QSizePolicy, QSplitter, QSplitterHandle,
                               QTimeEdit, QVBoxLayout, QWidget)

from chrono_thumbnails.config.fields import at_right, at_top
from chrono_thumbnails.config.profile import Profile
from chrono_thumbnails.core.autogrid import GridError, sheet_size
from chrono_thumbnails.core.videoinfo import VideoInfo
from chrono_thumbnails.ui.ownwindows import DropsDown
from chrono_thumbnails.config.settings import SKETCH_SHAPE
from chrono_thumbnails.ui.programscale import program_scale, scaled_size, when_scaled
from chrono_thumbnails.ui.scaledsizes import set_scaled_fixed_width, set_scaled_spacing
from chrono_thumbnails.ui.sheet import grid_top_of, header_font
from chrono_thumbnails.ui.sheetjob import SheetPlan, plan_for_info
from chrono_thumbnails.ui.themes import colour as theme_colour
from chrono_thumbnails.core.language import _, ngettext

# --- Version ------------------------------------------------------------
__version__ = "sketchpane.py 3.1.157"

# --- Version history ----------------------------------------------------
# v3.1.157: The strip's tab in scrollbar_handle, 10 pixels wide with 1 free on each side (the owner)
# v3.1.156: The strip stays while the pane is open, its triangle pointing where a click takes the pane; clicked only, never dragged
#           (the owner, as Chrono IP Scanner)
# v3.0.140: The tiles and marks of the drawing take their colours from the theme table (D-036)
# v3.0.132: The shape is kept as data of its entry, never read from the words shown; one constant for the default;
#           allow_preview and show_progress (D-034)
# v3.0.131: The least height of the drawing and the tab of the closed strip follow the UI scaling (D-034)
# v2.0.121: Every text in the chosen language (D-033)
# v2.0.118: Its spacing, handle, strip and round buttons follow the UI scaling; the widths here are at 100 % (D-031)
# v2.0.109: The splitter says when its handle is let go, so a pane dragged shut can be dragged open again before that
# v2.0.103: The preview says how far it is, and why it failed, right of its button (the owner)
# v2.0.100: Initial (D-029)

HANDLE_WIDTH = 8  # pixels at 100 %, the mouse can take the handle by; it is drawn as five dots only
STRIP_WIDTH = 12  # the closed pane's strip lies in the window's margin, which is this wide (APPLICATION-REQUIREMENTS 2.5)
LEAST_WIDTH = 240  # dragged narrower than this, the pane closes
OWN_WIDTH = 320  # its width the first time it opens
SHAPES: dict[str, tuple[int, int]] = {"16:9": (1920, 1080), "4:3": (1440, 1080), "21:9": (2560, 1080), "1:1": (1080, 1080),
                                      "9:16": (1080, 1920)}  # the sample video's shape, by its stored size
DEFAULT_SHAPE = SKETCH_SHAPE  # the shape the pane draws for when none was kept, as settings.json has it (D-034)
SAMPLE_BITS_PER_SECOND = 8_000_000  # the sample video's bitrate; its size follows from it
LEAST_SAMPLE_SECONDS = 1  # the sample video lasts at least a second, so it has a frame to draw
LAST_SECOND_OF_DAY = 86_399  # the length box is a clock: it holds no more than this (a limit of the widget, not of the program)
HANDLE_DOT = 1.7  # pixels at 100 %: a dot of the splitter handle (fractional, so not through scaled_size, which rounds)
ROUND_BUTTON_EDGE = 1.0  # pixels at 100 %: the round button is drawn this far inside its own edges
ROUND_BUTTON_PEN = 1.2  # pixels at 100 %: the ring around a round button that is on
SAMPLE = Path("Sample video.mp4")  # the name the header shows for the sample video


def sample_info(seconds: float, shape: str) -> VideoInfo:
    """The details of a video that does not exist: the length and shape the person set in the pane, the rest plain (D-029)."""
    width, height = SHAPES[shape]
    return VideoInfo(duration_seconds=max(LEAST_SAMPLE_SECONDS, seconds), stream_index=0, stored_width=width, stored_height=height, pixel_aspect=Fraction(1),
                     rotation_clockwise=0, frames_per_second=25.0, video_codec="h264", audio_codec="aac",
                     bitrate_bits_per_second=SAMPLE_BITS_PER_SECOND,
                     file_size_bytes=int(max(LEAST_SAMPLE_SECONDS, seconds) * SAMPLE_BITS_PER_SECOND / 8), has_subtitles=False)


def clock_text(seconds: float) -> str:
    whole = max(0, round(seconds))
    hours, rest = divmod(whole, 3600)
    return f"{hours}:{rest // 60:02d}:{rest % 60:02d}" if hours else f"{rest // 60}:{rest % 60:02d}"


def plan_summary(plan: SheetPlan) -> str:
    """One line under the drawing: the grid, the size of the sheet and the time between frames."""
    sheet = plan.sheets[0]
    grid = sheet.layout.grid
    width, height = sheet_size(grid, sheet.layout.rules)
    count = len(sheet.layout.places())
    tiles = ngettext("{count} tile", "{count} tiles", count).format(count=count) if sheet.layout.special is not None \
        else f"{grid.columns} x {grid.rows}"
    parts: list[str] = [tiles, _("{width} x {height} px").format(width=width, height=height)]
    positions = sheet.positions
    if len(positions) > 1:
        parts.append(_("a frame every {time}").format(time=clock_text((positions[-1] - positions[0]) / (len(positions) - 1))))
    several = [planned for planned in plan.sheets if planned.part > 0]
    if several:
        if len(plan.sheets) > len(several):
            parts.append(ngettext("{count} sheet plus one with all", "{count} sheets plus one with all", len(several)).format(count=len(several)))
        else:
            parts.append(ngettext("{count} sheet", "{count} sheets", len(several)).format(count=len(several)))
    return ", ".join(parts)


LEAST_SKETCH_HEIGHT = 60  # pixels at 100 %: the drawing is never lower than this (D-031, D-034)
TAB_INSET = 1  # pixels at 100 % free on each side of the strip's tab, which fills the rest: 10 of the 12 (the owner, 3.1.157)

class SheetSketch(QWidget):
    """The sheet as the profile lays it out, scaled to the pane: the background, the header's lines, and every tile numbered in
    the order the frames fill them, with the time each one shows when the times are asked for."""

    def __init__(self) -> None:
        super().__init__()
        self.plan: SheetPlan | None = None
        self.profile: Profile | None = None
        self.times = False
        policy = QSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Preferred)
        policy.setHeightForWidth(True)  # as high as the sheet's shape asks at the pane's width, so the line under it follows it
        self.setSizePolicy(policy)

    def show_plan(self, plan: SheetPlan | None, profile: Profile | None, times: bool) -> None:
        self.plan, self.profile, self.times = plan, profile, times
        self.updateGeometry()
        self.update()

    @override
    def hasHeightForWidth(self) -> bool:
        return True

    @override
    def heightForWidth(self, width: int) -> int:
        shape = 9 / 16
        if self.plan is not None:
            sheet = self.plan.sheets[0].layout
            sheet_width, sheet_height = sheet_size(sheet.grid, sheet.rules)
            shape = sheet_height / sheet_width if sheet_width > 0 else shape
        return max(scaled_size(LEAST_SKETCH_HEIGHT), min(int(width * shape), 2 * width))

    @override
    def sizeHint(self) -> QSize:
        return QSize(scaled_size(OWN_WIDTH), scaled_size(240))

    @override
    def paintEvent(self, event: QPaintEvent) -> None:
        if self.plan is None or self.profile is None:
            return
        profile = self.profile
        sheet = self.plan.sheets[0]
        layout = sheet.layout
        width, height = sheet_size(layout.grid, layout.rules)
        if width < 1 or height < 1:
            return
        scale = min(self.width() / width, self.height() / height)
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        painter.translate(0, 0)
        painter.scale(scale, scale)
        painter.fillRect(QRectF(0, 0, width, height), QColor(profile.text("background_colour")))
        self._header(painter, width, height)
        top = grid_top_of(layout, profile)
        margin = layout.rules.margin
        numbers = {place: number for number, place in enumerate(sheet.order)}
        number_font = QFont(self.font())
        tile = theme_colour("sample_tile")
        for index, place in enumerate(layout.places()):
            rect = QRectF(margin + place.left, top + place.top, place.width, place.height)
            number = numbers.get(index, len(sheet.order))
            filled = number < len(sheet.positions)
            painter.fillRect(rect, tile if filled else tile.darker(160))
            if profile.flag("outline_on"):
                painter.setPen(QPen(QColor(profile.text("outline_colour")), max(1, profile.whole("outline_px")) / 1.0))
                painter.drawRect(rect)
            if not filled:
                continue
            if profile.flag("time_on"):
                self._time_mark(painter, rect)
            label = str(number + 1) + (f"\n{clock_text(sheet.positions[number])}" if self.times else "")
            number_font.setPixelSize(max(1, int(min(rect.height() / (3.2 if self.times else 2.2), rect.width() / 3))))
            painter.setFont(number_font)
            painter.setPen(theme_colour("sample_mark_text"))
            painter.drawText(rect, Qt.AlignmentFlag.AlignCenter, label)
        painter.end()

    def _header(self, painter: QPainter, width: int, height: int) -> None:
        """The header's lines in its font and colour, where the profile puts them."""
        if self.plan is None or self.profile is None:
            return
        layout = self.plan.sheets[0].layout
        if not layout.lines:
            return
        profile = self.profile
        font = header_font(profile)
        painter.setFont(font)
        painter.setPen(QColor(profile.text("header_colour")))
        margin = layout.rules.margin
        band = layout.rules.header_height - max(0, profile.whole("margin"))
        position = profile.text("header_position")
        top = margin if at_top(position) else height - margin - band
        align = Qt.AlignmentFlag.AlignRight if at_right(position) else Qt.AlignmentFlag.AlignLeft
        painter.drawText(QRectF(margin, top, width - 2 * margin, band), align | Qt.AlignmentFlag.AlignTop, "\n".join(layout.lines))

    def _time_mark(self, painter: QPainter, rect: QRectF) -> None:
        """A small bar in the time's colour in the corner where the time stands."""
        if self.profile is None:
            return
        corner = self.profile.text("time_corner")
        mark_width, mark_height = rect.width() * 0.3, max(1.0, rect.height() * 0.1)
        left = rect.right() - mark_width - rect.width() * 0.04 if at_right(corner) else rect.left() + rect.width() * 0.04
        top = rect.top() + rect.height() * 0.04 if at_top(corner) else rect.bottom() - mark_height - rect.height() * 0.04
        painter.fillRect(QRectF(left, top, mark_width, mark_height), QColor(self.profile.text("time_colour")))


class SketchPane(QWidget):
    """The pane: the sample video's length and shape, the drawing, one line on the result, and [Preview] for the real sheet of a
    real video (D-029)."""

    preview_asked = Signal()
    sample_changed = Signal()

    def __init__(self, seconds: int, shape: str) -> None:
        super().__init__()
        self.length = QTimeEdit()
        self.length.setDisplayFormat("H:mm:ss")
        self.length.setTime(QTime(0, 0).addSecs(max(LEAST_SAMPLE_SECONDS, min(seconds, LAST_SECOND_OF_DAY))))
        self.length.setToolTip(_("The length of the video the drawing is made for"))
        self.shape = DropsDown()
        for name in SHAPES:
            self.shape.addItem(name, name)  # each entry carries its shape as data: the shape is never read from the words shown
        # the shape kept from last time is a convenience, as a window's place: one this version does not know opens at the default
        self.shape.setCurrentIndex(max(0, self.shape.findData(shape if shape in SHAPES else DEFAULT_SHAPE)))
        self.shape.setToolTip(_("The shape of the video the drawing is made for"))
        sample = QHBoxLayout()
        set_scaled_spacing(sample, 6)
        sample.addWidget(QLabel(_("A video of")))
        sample.addWidget(self.length)
        sample.addWidget(self.shape)
        sample.addStretch()
        self.sketch = SheetSketch()
        self.summary = QLabel()
        self.summary.setWordWrap(True)
        self.preview_button = QPushButton(_("Preview"))
        self.preview_button.setToolTip(_("Choose a video and make its real sheet with these settings, saved or not"))
        self.progress = QLabel()  # how far the preview is, or why it could not be made (2.0.103, the owner)
        self.progress.setWordWrap(True)
        previewing = QHBoxLayout()
        set_scaled_spacing(previewing, 6)
        previewing.addWidget(self.preview_button, 0, Qt.AlignmentFlag.AlignTop)
        previewing.addWidget(self.progress, 1)
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        set_scaled_spacing(layout, 6)
        layout.addLayout(sample)
        layout.addWidget(self.sketch)
        layout.addWidget(self.summary)
        layout.addLayout(previewing)
        layout.addStretch(1)
        self.length.timeChanged.connect(self._sample_changed)
        self.shape.currentIndexChanged.connect(self._sample_changed)
        self.preview_button.clicked.connect(self.preview_asked.emit)

    def _sample_changed(self, *unused: object) -> None:
        self.sample_changed.emit()

    def shape_name(self) -> str:
        """The shape of the sample video, as kept and as SHAPES knows it (D-034)."""
        return str(self.shape.currentData())

    def seconds(self) -> int:
        return QTime(0, 0).secsTo(self.length.time())

    def allow_preview(self, on: bool) -> None:
        self.preview_button.setEnabled(on)

    def show_progress(self, text: str) -> None:
        """How far the preview is, or why it could not be made; "" clears it."""
        self.progress.setText(text)

    def draw(self, profile: Profile | None, times: bool) -> None:
        """The drawing of the profile for the sample video; what keeps it from being made is said instead."""
        if profile is None:
            self.sketch.show_plan(None, None, times)
            self.summary.setText("")
            return
        try:
            plan = plan_for_info(SAMPLE, sample_info(self.seconds(), self.shape_name()), profile)
        except (GridError, ValueError, ArithmeticError) as error:
            self.sketch.show_plan(None, None, times)
            self.summary.setText(_('No sheet: {error}').format(error=error))
            return
        self.sketch.show_plan(plan, profile, times)
        self.summary.setText(plan_summary(plan))


class _Handle(QSplitterHandle):
    """Only five dots in the middle, on the window's own background; the whole width to the mouse."""

    @override
    def paintEvent(self, event: QPaintEvent) -> None:
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        dot = HANDLE_DOT * program_scale() / 100
        painter.setPen(Qt.PenStyle.NoPen)
        painter.setBrush(self.palette().color(QPalette.ColorRole.PlaceholderText))
        for at in range(-2, 3):
            painter.drawEllipse(QPointF(self.width() / 2, self.height() / 2 + at * dot * 2.5), dot / 2, dot / 2)
        painter.end()

    @override
    def mouseReleaseEvent(self, event: QMouseEvent) -> None:
        super().mouseReleaseEvent(event)
        splitter = self.splitter()
        if isinstance(splitter, PaneSplitter):
            splitter.let_go.emit()


class PaneSplitter(QSplitter):
    """The pages and the drawing pane, with the handle between them."""

    let_go = Signal()  # the handle was let go: only then does a pane dragged to nothing close (the owner, 2.0.109)

    def __init__(self) -> None:
        super().__init__(Qt.Orientation.Horizontal)
        when_scaled(self, lambda: self.setHandleWidth(scaled_size(HANDLE_WIDTH)))
        self.setChildrenCollapsible(False)

    @override
    def createHandle(self) -> QSplitterHandle:
        return _Handle(self.orientation(), self)


class PaneStrip(QWidget):
    """Right of the pages while the pane is closed, right of the pane while it is open, in the window's margin: its tab opens the pane
    when clicked, a small triangle pointing right, as the pane opens outward; while the pane is open the triangle points left and a
    click closes it. It is clicked only, never dragged: so close to the window's edge a drag is taken for the edge's (the owner)."""

    clicked = Signal()

    def __init__(self) -> None:
        super().__init__()
        set_scaled_fixed_width(self, STRIP_WIDTH)
        self.setMouseTracking(True)
        self.setToolTip(_("Drawing"))
        self._press_on_tab = False
        self.pane_open = False

    def show_pane_open(self, pane_open: bool) -> None:
        """The triangle points to where a click takes the pane: right to open it, left to close it."""
        self.pane_open = pane_open
        self.update()

    def tab(self) -> QRect:
        inset = scaled_size(TAB_INSET)  # the same on both sides at every scale, where 10 + 1 + 1 do not scale to whole pixels
        wide = max(1, self.width() - 2 * inset)
        high = self.fontMetrics().height() * 2
        return QRect(inset, (self.height() - high) // 2, wide, high)

    @override
    def paintEvent(self, event: QPaintEvent) -> None:
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        place = self.tab()
        painter.fillRect(place, theme_colour("scrollbar_handle"))  # clearly seen on the window in Dark and Light (the owner, 3.1.157)
        size = place.width() * 0.45
        centre = QRectF(place).center()
        point, back = (-size / 2, size / 2) if self.pane_open else (size / 2, -size / 2)
        arrow = QPainterPath()
        arrow.moveTo(centre.x() + point, centre.y())
        arrow.lineTo(centre.x() + back, centre.y() - size)
        arrow.lineTo(centre.x() + back, centre.y() + size)
        arrow.closeSubpath()
        painter.fillPath(arrow, self.palette().color(QPalette.ColorRole.PlaceholderText))
        painter.end()

    @override
    def mousePressEvent(self, event: QMouseEvent) -> None:
        if event.button() == Qt.MouseButton.LeftButton:
            self._press_on_tab = self.tab().contains(event.position().toPoint())

    @override
    def mouseMoveEvent(self, event: QMouseEvent) -> None:
        over_tab = self.tab().contains(event.position().toPoint())
        self.setCursor(Qt.CursorShape.PointingHandCursor if over_tab else Qt.CursorShape.ArrowCursor)

    @override
    def mouseReleaseEvent(self, event: QMouseEvent) -> None:
        if event.button() != Qt.MouseButton.LeftButton:
            return
        pressed, self._press_on_tab = self._press_on_tab, False
        if pressed and self.tab().contains(event.position().toPoint()):
            self.clicked.emit()


class RoundButton(QAbstractButton):
    """The (i) and the three dots at the right end of the profile row: round, as large as each other; under the mouse a round
    backdrop a shade off the background; a checked (i) has the outline of a circle round it."""

    def __init__(self, draw: Callable[[QPainter, QRectF, QColor], None], tip: str) -> None:
        super().__init__()
        self._draw = draw
        self.setToolTip(tip)
        self.setCursor(Qt.CursorShape.PointingHandCursor)
        when_scaled(self, lambda: self.setFixedSize(self.fontMetrics().height() + scaled_size(10), self.fontMetrics().height() + scaled_size(10)))

    @override
    def sizeHint(self) -> QSize:
        return self.size()

    @override
    def paintEvent(self, event: QPaintEvent) -> None:
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        edge = ROUND_BUTTON_EDGE * program_scale() / 100
        area = QRectF(self.rect()).adjusted(edge, edge, -edge, -edge)
        window = self.palette().color(QPalette.ColorRole.Window)
        if self.underMouse() and self.isEnabled():
            painter.setPen(Qt.PenStyle.NoPen)
            painter.setBrush(window.darker(115) if window.lightness() > 128 else window.lighter(150))
            painter.drawEllipse(area)
        if self.isChecked():
            painter.setPen(QPen(self.palette().color(QPalette.ColorRole.Mid), ROUND_BUTTON_PEN * program_scale() / 100))
            painter.setBrush(Qt.BrushStyle.NoBrush)
            painter.drawEllipse(area)
        colour = self.palette().color(QPalette.ColorRole.ButtonText if self.isEnabled() else QPalette.ColorRole.PlaceholderText)
        self._draw(painter, area, colour)
        painter.end()

    @override
    def enterEvent(self, event: QEnterEvent) -> None:
        self.update()

    @override
    def leaveEvent(self, event: QEvent) -> None:
        self.update()


def draw_info(painter: QPainter, area: QRectF, colour: QColor) -> None:
    """A blue disc with a white "i"."""
    disc = area.adjusted(area.width() * 0.2, area.height() * 0.2, -area.width() * 0.2, -area.height() * 0.2)
    painter.setPen(Qt.PenStyle.NoPen)
    painter.setBrush(theme_colour("sample_mark"))
    painter.drawEllipse(disc)
    font = QFont(painter.font())
    font.setBold(True)
    font.setPixelSize(max(1, int(disc.height() * 0.75)))
    painter.setFont(font)
    painter.setPen(theme_colour("sample_mark_text"))
    painter.drawText(disc, Qt.AlignmentFlag.AlignCenter, "i")


def draw_dots(painter: QPainter, area: QRectF, colour: QColor) -> None:
    """Three dots one above the other."""
    painter.setPen(Qt.PenStyle.NoPen)
    painter.setBrush(colour)
    dot = max(2.0, area.height() / 9)
    for at in (-1, 0, 1):
        painter.drawEllipse(QPointF(area.center().x(), area.center().y() + at * dot * 2), dot / 2, dot / 2)
