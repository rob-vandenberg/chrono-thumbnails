"""The widgets of the profile fields and the smaller option windows (decisions D-008, D-015). Every widget is built from fields.py: a
checkbox carries its label, a choice is a list, radio buttons or a "Change" button with a menu, a font is a "Choose font" button that
also sets the size and bold, a colour is a "Color" button. A field that takes effect in a later version says so."""
import math
from collections.abc import Callable
from typing import override

from PySide6.QtCore import QByteArray, QSize, Qt, QTimer
from PySide6.QtGui import QAction, QCloseEvent, QColor, QFont, QFontMetrics, QShowEvent, QTextDocument
from PySide6.QtWidgets import (QButtonGroup, QCheckBox, QLayout, QComboBox, QDialog, QDialogButtonBox, QDoubleSpinBox, QGridLayout, QMessageBox,
                               QGroupBox, QHBoxLayout, QLabel, QLineEdit, QMenu, QPlainTextEdit, QPushButton,
                               QPlainTextDocumentLayout, QRadioButton, QSpinBox, QVBoxLayout, QWidget)

from chrono_thumbnails.config.fields import (BY_KEY, ENVIRONMENT, EXTENSIONS, FIELDS, HEADER_FONT, MENU, PICTURE, PRESET, RADIO, SETTINGS, TEMPLATE, Field,
                                             FieldValue, Kind)
from chrono_thumbnails.core.headertext import VARIABLES
from chrono_thumbnails.core.specialgrid import PRESETS, layout_picture
from chrono_thumbnails.core.videonames import DEFAULT_EXTENSIONS, KNOWN_EXTENSIONS, chosen_extensions, extensions_text
from chrono_thumbnails.config.settings import Settings, save_settings
from chrono_thumbnails.ui.colours import apply_colours
from chrono_thumbnails.ui.ownwindows import PICTURES, DropsDown, ask_colour, ask_open_file, own_font_window

# --- Version ------------------------------------------------------------
__version__ = "optionwindows.py 1.1.82"

# --- Version history ----------------------------------------------------
# v1.1.82: The header text box takes the room left over in a taller window (D-020)
# v1.1.80: The header text box is three lines high, which makes the profile window shorter (D-020)
# v1.0.76: Only the box of the chosen answer stands on a line, words can follow their box, and a window of two columns puts its buttons in the free space (D-018 item 16)
# v1.0.75: Every option window has OK and Cancel and no note, opens where it was left, and every window the program
#          opens is its own, so it follows light or dark (D-015, D-017)
# v0.0.70: The header variables stand in lines of six, so the window does not grow with their number (D-020)
# v0.0.68: The Video Extensions window and the Load Defaults button of the Environment window (D-017)
# v0.0.59: Outline width sits beside Outline color, Corner radius beside Cut Corners (D-025)
# v0.0.57: The Special matrix: the preset's number with its picture, and a fixed-width box of several lines for an own set (D-023)
# v0.0.52: A change of Colours applies at once (D-017)
# v0.0.38: Most rows sits beside Fewest rows (D-003)
# v0.0.21: The header text over the whole width with the variables as links below it; font, color and position in a section of their own (D-020)
# v0.0.20: The header text: a text box of several lines with the legend of its variables; a click puts one at the cursor (D-020)
# v0.0.3: The Settings and Environment windows: the program's own settings, each its own fields, saved at once (D-017)
# v0.0.2: The project is called Chrono Thumbnails
# v0.0.1: Initial: the field widgets, moved from the profile editor, with radio buttons, Change menus and Choose font; the smaller windows

LATER_HOVER = "Takes effect in a later version."
WIDE = 1_000_000_000  # the spin boxes' range: the program sets no limits of its own (D-007)

type Changed = Callable[[str, FieldValue], None]  # (key, new value)
type Current = Callable[[str], FieldValue]  # the value of a key in the profile on screen


def font_text(family: str, size: int, bold: bool) -> str:
    return f"{family}, {'Bold, ' if bold else ''}{size}"


class ColourButton(QPushButton):
    def __init__(self, on_change: Callable[[str], None]) -> None:
        super().__init__("Color")
        self._colour = "#000000"
        self._on_change = on_change
        self.clicked.connect(self.choose)

    def set_colour(self, colour: str) -> None:
        self._colour = colour
        # only this button is painted: a style sheet without a name reaches everything below the widget too, and a window opened
        # from here would then be drawn in this colour (D-017)
        self.setStyleSheet(f"QPushButton {{ background-color: {colour}; "
                           f"color: {'#000000' if QColor(colour).lightness() > 127 else '#ffffff'}; }}")

    def colour(self) -> str:
        return self._colour

    def choose(self) -> None:
        chosen = ask_colour(self, QColor(self._colour), "Colour")
        if chosen.isValid():
            self.set_colour(chosen.name())
            self._on_change(self._colour)


class FieldEditor:
    """One field's widget, with a way to show a value and to report a change."""

    def __init__(self, spec: Field, on_change: Changed, current: Current) -> None:
        self.spec = spec
        self.label: QLabel | None = None  # the words before the field, when it has any
        self.widget: QWidget
        self._show: Callable[[FieldValue], None]

        def changed(value: FieldValue) -> None:
            on_change(spec.key, value)

        match spec.kind:
            case Kind.BOOL:
                box = QCheckBox(spec.label)
                box.toggled.connect(changed)

                def show_bool(value: FieldValue) -> None:
                    box.setChecked(bool(value))

                self.widget, self._show = box, show_bool
            case Kind.INT if spec.style == PRESET:
                self.widget, self._show = self._preset(changed)
            case Kind.INT:
                spin = QSpinBox()
                spin.setRange(-WIDE, WIDE)
                spin.valueChanged.connect(changed)

                def show_int(value: FieldValue) -> None:
                    spin.setValue(int(value))

                self.widget, self._show = spin, show_int
            case Kind.FLOAT:
                number = QDoubleSpinBox()
                number.setRange(-WIDE, WIDE)
                number.setDecimals(2)
                number.valueChanged.connect(changed)

                def show_float(value: FieldValue) -> None:
                    number.setValue(float(value))

                self.widget, self._show = number, show_float
            case Kind.CHOICE if spec.style == RADIO:
                self.widget, self._show = self._radio(spec, changed)
            case Kind.CHOICE if spec.style == MENU:
                self.widget, self._show = self._menu(spec, changed)
            case Kind.CHOICE:
                combo = DropsDown()  # it opens under its box unless the screen has no room (D-017)
                for value, text in spec.choices:
                    combo.addItem(text, value)

                def chosen(index: int) -> None:
                    changed(str(combo.itemData(index)))

                def show_choice(value: FieldValue) -> None:
                    combo.setCurrentIndex(max(0, combo.findData(value)))

                combo.currentIndexChanged.connect(chosen)
                self.widget, self._show = combo, show_choice
            case Kind.COLOUR:
                button = ColourButton(changed)

                def show_colour(value: FieldValue) -> None:
                    button.set_colour(str(value))

                self.widget, self._show = button, show_colour
            case Kind.FONT:
                self.widget, self._show = self._font(spec, on_change, current)
            case Kind.TEXT if spec.style == EXTENSIONS:
                self.widget, self._show = self._extensions(changed)
            case Kind.TEXT if spec.style == PICTURE:
                self.widget, self._show = self._picture(changed)
            case Kind.TEXT if spec.style == TEMPLATE:
                self.widget, self._show = self._template(changed)
            case Kind.TEXT | Kind.PATH:
                line = QLineEdit()
                line.textChanged.connect(changed)

                def show_text(value: FieldValue) -> None:
                    line.setText(str(value))

                self._show = show_text
                if spec.kind is Kind.TEXT:
                    self.widget = line
                else:
                    browse = QPushButton("Choose…")
                    browse.clicked.connect(lambda: self._browse(line))
                    row = QWidget()
                    layout = QHBoxLayout(row)
                    layout.setContentsMargins(0, 0, 0, 0)
                    layout.addWidget(line)
                    layout.addWidget(browse)
                    self.widget = row
        hover = " ".join(part for part in (spec.hover, "" if spec.takes_effect else LATER_HOVER) if part)
        self.widget.setToolTip(hover)

    @staticmethod
    def _radio(spec: Field, changed: Callable[[FieldValue], None]) -> tuple[QWidget, Callable[[FieldValue], None]]:
        row = QWidget()
        layout = QHBoxLayout(row)
        layout.setContentsMargins(0, 0, 0, 0)
        group = QButtonGroup(row)
        buttons: dict[str, QRadioButton] = {}
        for value, text in spec.choices:
            radio = QRadioButton(text)
            group.addButton(radio)
            layout.addWidget(radio)
            buttons[value] = radio

            def toggled(checked: bool, value: str = value) -> None:
                if checked:
                    changed(value)

            radio.toggled.connect(toggled)
        layout.addStretch()

        def show_radio(value: FieldValue) -> None:
            buttons.get(str(value), buttons[spec.choices[0][0]]).setChecked(True)

        return row, show_radio

    @staticmethod
    def _menu(spec: Field, changed: Callable[[FieldValue], None]) -> tuple[QWidget, Callable[[FieldValue], None]]:
        texts = dict(spec.choices)
        button = QPushButton()
        menu = QMenu(button)

        def show_menu(value: FieldValue) -> None:
            button.setText(f"Change ({texts.get(str(value), spec.choices[0][1])})")

        for value, text in spec.choices:
            action = QAction(text, menu)

            def picked(checked: bool = False, value: str = value) -> None:
                show_menu(value)
                changed(value)

            action.triggered.connect(picked)
            menu.addAction(action)
        button.setMenu(menu)
        return button, show_menu

    @staticmethod
    def _font(spec: Field, on_change: Changed, current: Current) -> tuple[QWidget, Callable[[FieldValue], None]]:
        size_key, bold_key = spec.parts
        row = QWidget()
        layout = QHBoxLayout(row)
        layout.setContentsMargins(0, 0, 0, 0)
        button = QPushButton("Choose font")
        shown = QLabel()
        layout.addWidget(button)
        layout.addWidget(shown)
        layout.addStretch()

        def show_font(value: FieldValue) -> None:
            shown.setText(font_text(str(value), int(current(size_key)), bool(current(bold_key))))

        def choose() -> None:
            initial = QFont(str(current(spec.key)))
            initial.setPointSize(max(1, int(current(size_key))))
            initial.setBold(bool(current(bold_key)))
            dialog = own_font_window(initial, row)
            touched: list[bool] = []  # a font that is not installed shows as a stand-in: only a change made in the dialog is saved

            def font_changed(font: QFont) -> None:
                touched.append(True)

            dialog.currentFontChanged.connect(font_changed)
            accepted = dialog.exec() == QDialog.DialogCode.Accepted.value
            font = dialog.currentFont()
            dialog.deleteLater()
            if accepted and touched:
                on_change(spec.key, font.family())
                on_change(size_key, font.pointSize())
                on_change(bold_key, font.bold())
                show_font(font.family())

        button.clicked.connect(choose)
        return row, show_font

    @staticmethod
    def _preset(changed: Callable[[FieldValue], None]) -> tuple[QWidget, Callable[[FieldValue], None]]:
        """The preset's number and, beside it, its picture: # a small tile, a letter a larger one (D-023)."""
        field = QWidget()
        layout = QHBoxLayout(field)
        layout.setContentsMargins(0, 0, 0, 0)
        spin = QSpinBox()
        spin.setRange(-WIDE, WIDE)  # no limit of the program's own: a number without a preset fails its video with a message (D-007)
        spin.setMaximumWidth(NUMBER_WIDTH)
        picture = QLabel()
        picture.setFont(_fixed_font())
        picture.setTextFormat(Qt.TextFormat.PlainText)
        layout.addWidget(spin, 0, Qt.AlignmentFlag.AlignTop)
        layout.addWidget(picture, 0, Qt.AlignmentFlag.AlignTop)

        def draw(number: int) -> None:
            picture.setText(layout_picture(PRESETS[number - 1]) if 1 <= number <= len(PRESETS) else f"No preset {number}")

        def picked(number: int) -> None:
            draw(number)
            changed(number)

        def show_preset(value: FieldValue) -> None:
            spin.setValue(int(value))
            draw(int(value))

        spin.valueChanged.connect(picked)
        return field, show_preset

    @staticmethod
    def _picture(changed: Callable[[FieldValue], None]) -> tuple[QWidget, Callable[[FieldValue], None]]:
        """An own set of the Special matrix: a box of several lines in a fixed-width font, so the picture's cells line up (D-023)."""
        text = QPlainTextEdit()
        text.setTabChangesFocus(True)
        text.setLineWrapMode(QPlainTextEdit.LineWrapMode.NoWrap)  # a line of the box is a row of cells
        font = _fixed_font()
        text.setFont(font)
        metrics = QFontMetrics(font)
        frame = 2 * (text.frameWidth() + int(text.document().documentMargin()))
        text.setMinimumSize(metrics.horizontalAdvance("#" * PICTURE_COLUMNS) + frame, metrics.lineSpacing() * PICTURE_LINES + frame)
        text.textChanged.connect(lambda: changed(text.toPlainText()))

        def show_picture(value: FieldValue) -> None:
            text.setPlainText(str(value))

        return text, show_picture

    @staticmethod
    def _extensions(changed: Callable[[FieldValue], None]) -> tuple[QWidget, Callable[[FieldValue], None]]:
        """Video Extensions: a button that opens the window of tick boxes, one per extension the program knows (D-017)."""
        button = QPushButton("Video Extensions…")
        held = {"text": DEFAULT_EXTENSIONS}

        def show_extensions(value: FieldValue) -> None:
            held["text"] = str(value)
            picked = chosen_extensions(held["text"])
            button.setText(f"Video Extensions… ({len(picked)} of {len(KNOWN_EXTENSIONS)})")

        def open_window() -> None:
            window = ExtensionsWindow(held["text"], button.window())  # from the window, never from the button (D-017)
            if window.exec() == QDialog.DialogCode.Accepted:
                held["text"] = window.text()
                show_extensions(held["text"])
                changed(held["text"])

        button.clicked.connect(open_window)
        return button, show_extensions

    @staticmethod
    def _template(changed: Callable[[FieldValue], None]) -> tuple[QWidget, Callable[[FieldValue], None]]:
        """The text box over the whole width and, below it, the variables as links: a click puts one where the cursor is, the hover
        text says what it shows (D-020). Tab moves on to the next field, as everywhere else."""
        field = QWidget()
        layout = QVBoxLayout(field)
        layout.setContentsMargins(0, 0, 0, 0)
        text = LinesBox()
        text.setTabChangesFocus(True)
        text.setLineWrapMode(QPlainTextEdit.LineWrapMode.NoWrap)  # a line of the box is a line of the header
        text.setMinimumWidth(TEMPLATE_WIDTH)
        typing_font = QFont(EDITING_FONT)
        typing_font.setStyleHint(QFont.StyleHint.Monospace)  # a stand-in is fixed-width too
        text.setFont(typing_font)  # fixed-width as the default header font, so what lines up here lines up on the sheet
        text.setMinimumHeight(room_for_lines(text, TEMPLATE_LINES))
        links = [f'<a href="{number}" style="text-decoration:none">{variable}</a>' for number, (variable, _) in enumerate(VARIABLES)]
        # two fixed lines as on the owner's design; no word wrap, which would let the scroll area squeeze every group below its size
        lines = [" ".join(links[start:start + VARIABLES_PER_LINE]) for start in range(0, len(links), VARIABLES_PER_LINE)]
        variables = QLabel("<br>".join(lines))
        variables.setTextFormat(Qt.TextFormat.RichText)
        variables.setTextInteractionFlags(Qt.TextInteractionFlag.LinksAccessibleByMouse)
        legend = QHBoxLayout()
        legend.setSpacing(6)
        legend.addWidget(QLabel("Variables:"), 0, Qt.AlignmentFlag.AlignTop)
        legend.addWidget(variables, 1)
        layout.addWidget(text, 1)  # room left over in a taller window goes to the box, not to the variables under it (D-020)
        layout.addLayout(legend)
        text.textChanged.connect(lambda: changed(text.toPlainText()))

        def chosen(link: str) -> tuple[str, str] | None:
            return VARIABLES[int(link)] if link.isdigit() and int(link) < len(VARIABLES) else None

        def insert(link: str) -> None:
            variable = chosen(link)
            if variable is not None:
                text.insertPlainText(variable[0])
                text.setFocus()

        def hovered(link: str) -> None:
            variable = chosen(link)
            variables.setToolTip(f"{variable[1]}: click to put it where the cursor is" if variable is not None else "")

        variables.linkActivated.connect(insert)
        variables.linkHovered.connect(hovered)

        def show_template(value: FieldValue) -> None:
            text.setPlainText(str(value))

        return field, show_template

    def _browse(self, line: QLineEdit) -> None:
        name = ask_open_file(self.widget, "Choose image", line.text(), PICTURES)
        if name:
            line.setText(name)

    def show(self, value: FieldValue) -> None:
        self.widget.blockSignals(True)
        for child in self.widget.findChildren(QWidget):
            child.blockSignals(True)
        try:
            self._show(value)
        finally:
            self.widget.blockSignals(False)
            for child in self.widget.findChildren(QWidget):
                child.blockSignals(False)


BESIDE: frozenset[str] = frozenset({  # fields shown on the same line as the field before them, as in the reference program
    "sheet_max_height", "most_rows_square", "simple_rows", "simple_fit_screen", "simple_force_16_9", "header_colour", "header_position",
    "white_border_px", "outside_border_colour", "cut_corners_template",
    "time_colour", "time_contour_colour", "time_contour", "time_corner", "outline_colour", "outline_px", "shadow_colour",
    "shadow_contour", "shadow_offset", "background_image", "watermark_image", "watermark_position", "background_for_16_9", "gap_height",
    "specific_step_seconds", "main_screenlist", "randomize_percent", "cut_start_unit", "cut_start_percent", "cut_start_seconds",
    "cut_end_unit", "cut_end_percent", "cut_end_seconds", "intro_unit", "intro_percent", "intro_seconds", "intro_oftener", "intro_rarely",
    "intro_every_seconds", "outro_unit", "outro_percent", "outro_seconds", "outro_oftener", "outro_rarely", "outro_every_seconds",
    "timeline_flow",
    "special_slot_2", "special_slot_3", "frame_files_watermark", "frame_files_time_in_name", "combine_horizontally", "combine_pack",
    "own_folder", "named_folder", "custom_suffix", "jpeg_quality", "one_level_up", "multi_files_on", "folder_per_job", "folder_per_run",
})
ONLY_WHEN: dict[str, dict[str, str]] = {  # a choice, and the field that belongs to each of its answers (D-018 item 16)
    "cut_start_unit": {"percent": "cut_start_percent", "seconds": "cut_start_seconds"},
    "cut_end_unit": {"percent": "cut_end_percent", "seconds": "cut_end_seconds"},
    "intro_unit": {"percent": "intro_percent", "seconds": "intro_seconds"},
    "outro_unit": {"percent": "outro_percent", "seconds": "outro_seconds"},
    "intro_density": {"oftener": "intro_oftener", "rarely": "intro_rarely", "each": "intro_every_seconds"},
    "outro_density": {"oftener": "outro_oftener", "rarely": "outro_rarely", "each": "outro_every_seconds"},
}


def show_what_applies(editors: dict[str, "FieldEditor"], current: Current) -> None:
    """Only the box of the chosen answer stands on the line; the others are not there at all, with their words (D-018 item 16)."""
    for choice_key, answers in ONLY_WHEN.items():
        if choice_key not in editors:
            continue
        chosen = str(current(choice_key))
        for answer, key in answers.items():
            editor = editors.get(key)
            if editor is None:
                continue
            editor.widget.setVisible(answer == chosen)
            if editor.label is not None:
                editor.label.setVisible(answer == chosen)


NUMBER_WIDTH = 80  # pixels: a number box is as wide as its number, not as its column
TEXT_WIDTH = 170
TEMPLATE_WIDTH = 260  # pixels: the narrowest the header text box gets
VARIABLES_PER_LINE = 6  # the variables stand in lines of six, so the window does not grow wide with their number (D-020)
TEMPLATE_LINES = 3  # the header text box is this many lines high; a longer text scrolls in it (D-020)
UNTITLED: frozenset[str] = frozenset({HEADER_FONT})  # groups shown as a box without a title, as on the owner's design (D-020)
EDITING_FONT = "Roboto Mono"  # the header text is typed in the default header font, which comes with the program (D-020)


PICTURE_COLUMNS = 10  # the box of an own set of the Special matrix shows at least this many cells across
PICTURE_LINES = 8  # and this many rows


def _fixed_font() -> QFont:
    """The font of a layout's picture: fixed-width, so its cells line up; the editing font comes with the program."""
    font = QFont(EDITING_FONT)
    font.setStyleHint(QFont.StyleHint.Monospace)
    return font


def _compact(editor: FieldEditor) -> None:
    """The widget keeps the size of its content, as in the reference program; a field of a later version is greyed out."""
    widget = editor.widget
    if isinstance(widget, (QSpinBox, QDoubleSpinBox)):
        widget.setMaximumWidth(NUMBER_WIDTH)
    elif isinstance(widget, QComboBox):
        widget.setSizeAdjustPolicy(QComboBox.SizeAdjustPolicy.AdjustToContents)
    for line in [widget] if isinstance(widget, QLineEdit) else widget.findChildren(QLineEdit):
        line.setMaximumWidth(TEXT_WIDTH)
    widget.setEnabled(editor.spec.takes_effect)


def group_box(title: str, specs: list[Field], editors: dict[str, FieldEditor], on_change: Changed, current: Current) -> QGroupBox:
    """One group of fields in compact lines: a checkbox carries its own label, every other field follows its label, and a field
    of BESIDE shares the line of the field before it. A field of a later version is greyed out and says so in its hover text."""
    box = QGroupBox("" if title in UNTITLED else title)
    lines = QVBoxLayout(box)
    lines.setSpacing(2)
    lines.setContentsMargins(6, 4, 6, 4)
    line: QHBoxLayout | None = None
    for spec in specs:
        if not spec.shown:
            continue
        editor = FieldEditor(spec, on_change, current)
        editors[spec.key] = editor
        _compact(editor)
        if line is None or spec.key not in BESIDE:
            if line is not None:
                line.addStretch()
            line = QHBoxLayout()
            line.setSpacing(6)
            lines.addLayout(line)
        if spec.style == TEMPLATE:  # the group's title names it; the box takes the whole width and the room left over
            line.addWidget(editor.widget, 1)
            lines.setStretchFactor(line, 1)
            line = None
            continue
        label = None
        if spec.label and spec.kind is not Kind.BOOL and spec.kind is not Kind.FONT:
            label = QLabel(spec.label)
            label.setToolTip(editor.widget.toolTip())
            label.setEnabled(spec.takes_effect)
            editor.label = label  # kept, so a field that does not apply can take its own words off the line with it
            if not spec.label_after:
                line.addWidget(label)
        line.addWidget(editor.widget)
        if label is not None and spec.label_after:  # "… [1,00] seconds of the video out": the words follow the box (D-018 item 16)
            line.addWidget(label)
    if line is not None:
        line.addStretch()
    lines.addStretch()  # the lines stay together at the top when a neighbouring group is taller
    return box


def groups_of(fields: tuple[Field, ...], window: str) -> dict[str, list[Field]]:
    """The groups of one window in the order of fields.py, each with its fields."""
    groups: dict[str, list[Field]] = {}
    for spec in fields:
        if spec.tab == window:
            groups.setdefault(spec.group, []).append(spec)
    return groups


EXTENSION_COLUMNS = 6  # the Video Extensions window shows its tick boxes in this many columns (D-017)


class ExtensionsWindow(QDialog):
    """Video Extensions (D-017): a tick box per extension the program knows; OK keeps the ticks, Cancel leaves them as they were."""

    def __init__(self, text: str, parent: QWidget) -> None:
        super().__init__(parent)
        self.setWindowTitle("Video Extensions")
        picked = chosen_extensions(text)
        layout = QVBoxLayout(self)
        label = QLabel("Add files with the following extensions")
        layout.addWidget(label)
        grid = QGridLayout()
        self.boxes: dict[str, QCheckBox] = {}
        for place, extension in enumerate(KNOWN_EXTENSIONS):
            box = QCheckBox(extension)
            box.setChecked(extension in picked)
            self.boxes[extension] = box
            grid.addWidget(box, place // EXTENSION_COLUMNS, place % EXTENSION_COLUMNS)
        layout.addLayout(grid)
        buttons = QDialogButtonBox(QDialogButtonBox.StandardButton.Ok | QDialogButtonBox.StandardButton.Cancel)
        buttons.accepted.connect(self.accept)
        buttons.rejected.connect(self.reject)
        layout.addWidget(buttons)

    def text(self) -> str:
        """The ticked extensions, as the field keeps them; none ticked means every extension the program knows (D-017)."""
        return extensions_text(frozenset(extension for extension, box in self.boxes.items() if box.isChecked()))


class OptionWindow(QDialog):
    """A smaller window of the profile editor or of the program's own settings (D-015, D-017). It keeps the changes with OK and
    puts every value back as it stood when it opened with Cancel; the window's own cross does what Cancel does. It remembers
    where it stood and how large it was, and opens there again."""

    def __init__(self, title: str, columns: list[list[QGroupBox]], parent: QWidget, settings: Settings | None = None,
                 undo: Callable[[], None] | None = None) -> None:
        super().__init__(parent)
        self.setWindowTitle(title)  # the program's name stands in the main window's title alone (D-017)
        self._settings = settings
        self._undo = undo
        self._place_key = title
        self._was_shown = False  # a window that was never opened has no place worth keeping
        self.content = QWidget()
        row = QHBoxLayout(self.content)
        for column in columns:
            stack = QVBoxLayout()
            for box in column:
                stack.addWidget(box)
            stack.addStretch()
            row.addLayout(stack)
        row.setStretch(0, 0)
        self.buttons = QDialogButtonBox(QDialogButtonBox.StandardButton.Ok | QDialogButtonBox.StandardButton.Cancel)
        self.buttons.accepted.connect(self.accept)
        self.buttons.rejected.connect(self.reject)
        layout = QVBoxLayout(self)
        # the buttons stand at the bottom right. When the last column is the shorter one, they stand in its free space, so the
        # window ends with the groups; otherwise they stand under everything, as in a window of one column (D-018 item 17)
        heights = [sum(box.sizeHint().height() for box in column) for column in columns]
        last = row.itemAt(len(columns) - 1)
        if len(columns) > 1 and heights[-1] < max(heights) and isinstance(last, QVBoxLayout):
            room = QVBoxLayout()
            room.addStretch()
            room.addWidget(self.buttons)
            last.addLayout(room)
            layout.addWidget(self.content)
        else:
            layout.addWidget(self.content)
            layout.addWidget(self.buttons)

    def say_below(self, widget: QWidget) -> None:
        """A line of its own just above the buttons, wherever those stand: under the content in a window of one column, in the
        free space beside the groups in a window of two (D-018 item 16)."""
        holding = self.layout()
        inner = self.content.layout()  # the columns live in the content's own layout, which the window's layout does not hold
        stack: list[QLayout] = [one for one in (holding, inner) if one is not None]
        while stack:  # the buttons may sit in a layout inside a layout: the one that holds them takes the line too
            lines = stack.pop()
            place = lines.indexOf(self.buttons)
            if place >= 0 and isinstance(lines, QVBoxLayout):
                lines.insertWidget(place, widget)
                return
            for number in range(lines.count()):
                item = lines.itemAt(number)
                inside = item.layout() if item is not None else None
                if inside is not None:
                    stack.append(inside)
        if isinstance(holding, QVBoxLayout):
            holding.addWidget(widget)

    def take_place(self) -> None:
        """The place and size this window was left at (D-017). Qt pulls a place that fits no screen any more back onto one by
        itself, so a window whose screen is gone is never out of reach."""
        kept = self._settings.window_places.get(self._place_key, "") if self._settings is not None else ""
        if kept:
            self.restoreGeometry(QByteArray.fromBase64(kept.encode()))
        else:  # the first time: as wide as its longest line and as high as its groups. One turn later, because the lines take
            QTimer.singleShot(0, self, self.adjustSize)  # their own widths only after it has been shown once (D-018 item 16);
            # with the window itself as the one who waits, a window that is gone by then is simply not resized

    @override
    def showEvent(self, event: QShowEvent) -> None:
        """The place is taken when the window opens, after its lines have their sizes: a window measured before that gets a size
        of Qt's own, two thirds of the screen (D-017)."""
        super().showEvent(event)
        if self._was_shown:
            return
        self._was_shown = True
        lines = self.layout()
        if lines is not None:
            lines.activate()
        self.take_place()

    def keep_place(self) -> None:
        """Kept at once, so a program that is killed later still opens its windows where they were left (D-017). A window that
        was never opened keeps nothing: its size is not the size the person would see."""
        if self._settings is None or not self._was_shown:
            return
        place = bytes(self.saveGeometry().toBase64().data()).decode()
        if self._settings.window_places.get(self._place_key) == place:
            return  # it stands where it stood: the settings file is not touched for nothing
        self._settings.window_places[self._place_key] = place
        if self._settings.problems:
            return  # the file held values this program could not use: it is never written over for a window's place alone
        try:
            save_settings(self._settings)
        except OSError:
            pass  # where a window stood is a convenience: it is never worth a message

    @override
    def accept(self) -> None:
        """OK: the changes stay as they are."""
        self.keep_place()
        super().accept()

    @override
    def closeEvent(self, event: QCloseEvent) -> None:
        """The window's own cross does what Cancel does, also for a window that was never shown (D-015)."""
        self.reject()
        event.accept()

    @override
    def reject(self) -> None:
        """Cancel, and the window's own cross: every value back as it stood when the window opened."""
        self.keep_place()
        if self._undo is not None:
            self._undo()
        super().reject()


PROGRAM_COLUMNS: dict[str, list[list[str]]] = {  # the groups of the program's own windows, column by column
    SETTINGS: [["Settings"]],
    ENVIRONMENT: [["Frame captures", "Combine", "File naming scheme"], ["Output folder", "Date and time", "Picture", "Videos",
                   "Timeouts"]],
}


def room_for_lines(box: QPlainTextEdit, lines: int) -> int:
    """The height at which this box holds that many lines of its own text with no scroll bar, for two lines or more.

    The line height is not taken from the font but laid out the way the box lays its text out, because the two differ and
    not by the same amount at every size: a box measured from the font scrolls at one size and stands half empty at another.
    The last pixel is the box's own: measured over font sizes, text margins and borders, it keeps a scroll bar until it is
    one pixel taller than the text it holds."""
    paper = QTextDocument()
    paper.setDocumentLayout(QPlainTextDocumentLayout(paper))  # the box's own way of laying lines out
    paper.setDefaultFont(box.font())
    paper.setDocumentMargin(box.document().documentMargin())
    paper.setPlainText("\n" * lines)  # more than one line, or the margins are folded into the single line's height
    line = paper.documentLayout().blockBoundingRect(paper.firstBlock()).height()
    return math.ceil(lines * line + 2 * paper.documentMargin()) + 2 * box.frameWidth() + 1


class LinesBox(QPlainTextEdit):
    """A text box that asks for exactly the room its own smallest size needs, and no more. A plain text box asks for a fixed
    192 pixels whatever it is to hold, and says it can never be smaller than about 70, so every window holding one is taller
    than it has to be. Both answers are given here, or the layout takes the larger of the two and the box grows again."""

    @override
    def sizeHint(self) -> QSize:
        return QSize(super().sizeHint().width(), self.minimumHeight())

    @override
    def minimumSizeHint(self) -> QSize:
        return QSize(super().minimumSizeHint().width(), self.minimumHeight())


class SettingsWindow(OptionWindow):
    """A window of the program's own settings (D-017): Settings (the ten former Quick Settings) or Environment. It edits only its own
    fields, the same for every profile, and saves each change at once."""

    def __init__(self, settings: Settings, parent: QWidget, window: str = SETTINGS) -> None:
        self.settings = settings
        self.editors: dict[str, FieldEditor] = {}
        groups = groups_of(FIELDS, window)
        layout_columns = PROGRAM_COLUMNS.get(window, [])
        placed = [title for column in layout_columns for title in column]
        columns = [[title for title in column if title in groups] for column in layout_columns]
        columns.append([title for title in groups if title not in placed])  # a group without a place still shows
        boxes = [[group_box(title, groups[title], self.editors, self.changed, self.current) for title in column] for column in columns if column]
        self._kept = {key: settings.program.values[key] for key in self.editors}  # as the window opened, for Cancel (D-017)
        super().__init__(window, boxes, parent, settings, self.put_back)
        self.problem = QLabel()
        self.problem.setWordWrap(True)
        self.problem.setText("\n".join(line for line in settings.problems if line.startswith(f"{window}: ")))
        self.say_below(self.problem)  # with the buttons, wherever those stand (D-018 item 16)
        for key, editor in self.editors.items():
            editor.show(settings.program.values[key])
        if window == ENVIRONMENT:  # Load Defaults: the whole window back to its defaults, after a question (D-017)
            self.defaults_button = QPushButton("Load Defaults")  # a button of its own size, beside OK and Cancel (D-017)
            self.defaults_button.clicked.connect(self.load_defaults)
            self.buttons.addButton(self.defaults_button, QDialogButtonBox.ButtonRole.ResetRole)

    def put_back(self) -> None:
        """Cancel: every setting of this window back to the value it had when the window opened, and written as such. A window
        where nothing was changed writes nothing, so a settings file that fell back to defaults is not written over (D-017)."""
        if all(self.settings.program.values.get(key) == value for key, value in self._kept.items()):
            return
        for key, value in self._kept.items():
            if key == "colour_scheme":
                apply_colours(str(value))
            try:
                self.settings.program.set(key, value)
            except ValueError:  # a value that was good when the window opened cannot become bad, but never fail on it (OR-4)
                self.settings.program.set(key, BY_KEY[key].default)
                self.editors[key].show(BY_KEY[key].default)
                continue
            self.editors[key].show(value)
        self.save_now()
        if self.problem.text():  # the old values are back in the window but could not be written: the person must know
            QMessageBox.information(self, self.windowTitle(), self.problem.text())

    def load_defaults(self) -> None:
        """Every field of this window back to its default, when the person says so (D-017)."""
        answer = QMessageBox.question(self, "Load Defaults", "Put every field of this window back to its default?",
                                      QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No)
        if answer != QMessageBox.StandardButton.Yes:
            return
        for key, editor in self.editors.items():
            default = BY_KEY[key].default
            self.settings.program.set(key, default)
            editor.show(default)
        self.save_now()

    def save_now(self) -> None:
        """The settings are written, as a change of one field writes them (D-017)."""
        try:
            save_settings(self.settings)
        except OSError as error:
            self.problem.setText(f"The setting could not be saved ({error.strerror or type(error).__name__}); it applies until the program closes.")
        else:
            self.problem.setText("")
            self.settings.problems.clear()  # the whole file was written with usable values: the load problems are over

    def current(self, key: str) -> FieldValue:
        return self.settings.program.values[key]

    def changed(self, key: str, value: FieldValue) -> None:
        if key == "colour_scheme":
            apply_colours(str(value))  # at once, also when it cannot be saved
        try:
            self.settings.program.set(key, value)
            save_settings(self.settings)
        except OSError as error:
            self.problem.setText(f"The setting could not be saved ({error.strerror or type(error).__name__}); it applies until the program closes.")
        except ValueError:
            self.problem.setText("This value cannot be used; the setting keeps its previous value.")
        else:
            self.problem.setText("")
            self.settings.problems.clear()  # the whole file was written with usable values: the load problems are over
