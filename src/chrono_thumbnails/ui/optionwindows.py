"""The widgets of the fields and the groups the Settings window shows them in (decisions D-008, D-015, D-029). Every widget is built
from fields.py: a checkbox carries its label, a choice is a list, radio buttons or a "Change" button with a menu, a font is a "Choose font" button that
also sets the size and bold, a colour is a "Color" button. A field that takes effect in a later version says so."""
import math
from collections.abc import Callable, Sequence
from typing import override

from PySide6.QtCore import QMargins, QObject, QSize, Qt, Slot
from PySide6.QtGui import QAction, QColor, QFont, QKeyEvent, QResizeEvent, QTextDocument, QWheelEvent
from PySide6.QtWidgets import (QButtonGroup, QCheckBox, QComboBox, QDialog, QDialogButtonBox, QDoubleSpinBox, QGridLayout, QGroupBox,
                               QHBoxLayout, QLabel, QLayout, QLineEdit, QMenu, QPlainTextEdit, QPushButton, QPlainTextDocumentLayout, QRadioButton,
                               QSizePolicy, QSlider, QSpinBox, QStyle, QStyleOptionComboBox, QVBoxLayout, QWidget)

from chrono_thumbnails.config.fields import (
    DENSITY_EACH, DENSITY_OFTENER, DENSITY_RARELY, OFF, ON, TILE_FIXED, TILE_FORCE_16_9, UNIT_PERCENT, UNIT_SECONDS,
)
from chrono_thumbnails.config.applies import idle_fields, idle_options
from chrono_thumbnails.config.fields import (EXTENSIONS, HEADER_FONT, MENU, PICTURE, PRESET, RADIO, RADIO_DOWN, SLIDER, TEMPLATE, TYPE, Field,
                                             FieldValue, Kind)
from chrono_thumbnails.core.headertext import VARIABLES
from chrono_thumbnails.core.language import N_, _, listed_languages
from chrono_thumbnails.ui.programscale import LARGEST_SCALE, SCALE_STEP, SMALLEST_SCALE, scaled_size, usable_scale, when_scaled
from chrono_thumbnails.ui.scaledstyle import headed_group
from chrono_thumbnails.ui.scaledsizes import (add_scaled_spacing, set_scaled_fixed_width, set_scaled_margins, set_scaled_maximum_width,
                                              set_scaled_minimum_width, set_scaled_spacing)
from chrono_thumbnails.core.specialgrid import PRESETS, layout_picture
from chrono_thumbnails.core.videonames import DEFAULT_EXTENSIONS, KNOWN_EXTENSIONS, chosen_extensions, extensions_text
from chrono_thumbnails.ui import languageswitch
from chrono_thumbnails.ui.windowplace import fixed_dialog
from chrono_thumbnails.ui.ownwindows import PICTURES, DropsDown, ask_colour, ask_open_file, own_font_window

# --- Version ------------------------------------------------------------
__version__ = "optionwindows.py 3.1.158"

# --- Version history ----------------------------------------------------
# v3.1.158: The UI scaling slider no longer moves with Page Up and Page Down (the owner)
# v3.1.155: As the application requirements 4.3: a group's heading 6 pixels above its frame, 12 pixels inside its outline; round
#           buttons and tick boxes one line high; 12 pixels from the slider to its percentage (the owner)
# v3.1.147: Check for updates 30 % wider than its longest entry; the language list with the one in use first, again after a switch; Page Up and Down 5 % (D-037)
# v3.1.146: Answers one under the other, and below their label, 6 pixels apart instead of 2 (D-037)
# v3.0.143: The percentage box of Move each frame is 40 wide, made for 2 digits (the owner)
# v3.0.142: A label's answers one under the other start right behind it, or on the lines below it when they do not fit beside it
#           at the page's least width; no more lining up in a group (the owner)
# v3.0.137: A folder for each run on its own line; answers one under the other line up in their group (the owner)
# v3.0.134: Check for updates is 100 wide, wider only where its words need it; the language list shows 20 rows before it scrolls (the owner)
# v3.0.132: _words_of: the words of one field on its line (D-034)
# v3.0.131: A list measures its entries as they read, also after a change of language; the Color button as wide as its word needs, at least 60; a stored choice never shown as another; the header text box takes the height of the profile shown (D-034)
# v3.0.130: Choose image keeps its own place; Video Extensions is a dialog box of a fixed size (D-034)
# v2.0.121: Every field's words and hover text in the chosen language (D-033)
# v2.0.118: A number on a slider with its percentage beside it, kept when the slider is let go (D-031)
# v2.0.111: Every list is as wide as the choice it shows, not its longest entry, also a choice the program shows; opened, it
#           shows every entry in full (the owner)
# v2.0.110: The header variables stand at the top and are only as high as their lines at their width (the owner)
# v2.0.109: A [Color] button is 60 pixels wide; the Mosaic's boxes have their names above them (the owner)
# v2.0.108: The header variables wrap with the width; the watermark's Corner and the header's
#           Position have a line of their own, so Header and Background fit in 520 pixels (the owner)
# v2.0.106: The header text is typed in Noto Sans Mono, the default header font (the owner)
# v2.0.102: The header text box gives way: it grows with its lines while there is room and then scrolls itself, and shrinks
#           first when the page gets lower; the boxes of the Mosaic are 16:9
# v2.0.101: The header text box is 120 pixels high and grows with its lines, without a scroll bar
# v2.0.100: The field widgets of the one Settings window: an on/off field may be two radio buttons, radio buttons may stand one
#           under the other with a field beside one answer, words may follow a box, and a field that does nothing is greyed
#           with the reason on hover; the option windows are gone (D-029)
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

LATER_HOVER = N_("Takes effect in a later version.")
WIDE = 1_000_000_000  # the spin boxes' range: the program sets no limits of its own (D-007)

type Changed = Callable[[str, FieldValue], None]  # (key, new value)
type Current = Callable[[str], FieldValue]  # the value of a key in the profile on screen


def font_text(family: str, size: int, bold: bool) -> str:
    return _("{family}, Bold, {size}").format(family=family, size=size) if bold else _("{family}, {size}").format(family=family, size=size)


COLOUR_WIDTH = 60  # pixels, every [Color] button (the owner, 2.0.109)


class ColourButton(QPushButton):
    def __init__(self, on_change: Callable[[str], None]) -> None:
        super().__init__(_("Color"))
        when_scaled(self, self._fit)
        languageswitch.notifier().changed.connect(self._fit)
        self._colour = "#000000"
        self._on_change = on_change
        self.clicked.connect(self.choose)

    def _fit(self) -> None:
        """At least the owner's width, and wider when its word in the language in use needs more (D-034). Measured from the word and
        the button's own margins: a style's size hint gives a button with a word some least width of its own (Fusion 80 pixels)."""
        style = self.style()
        needed = (self.fontMetrics().horizontalAdvance(self.text()) + 2 * style.pixelMetric(QStyle.PixelMetric.PM_ButtonMargin, None, self)
                  + 2 * style.pixelMetric(QStyle.PixelMetric.PM_DefaultFrameWidth, None, self))
        self.setFixedWidth(max(scaled_size(COLOUR_WIDTH), needed))

    def set_colour(self, colour: str) -> None:
        self._colour = colour
        # only this button is painted: a style sheet without a name reaches everything below the widget too, and a window opened
        # from here would then be drawn in this colour (D-017)
        self.setStyleSheet(f"QPushButton {{ background-color: {colour}; "
                           f"color: {'#000000' if QColor(colour).lightness() > 127 else '#ffffff'}; }}")

    def colour(self) -> str:
        return self._colour

    def choose(self) -> None:
        chosen = ask_colour(self, QColor(self._colour), _("Colour"))
        if chosen.isValid():
            self.set_colour(chosen.name())
            self._on_change(self._colour)


SLIDER_LEAST, SLIDER_MOST, SLIDER_STEP, SLIDER_MARKS = SMALLEST_SCALE, LARGEST_SCALE, SCALE_STEP, 25  # the UI scaling (APPLICATION-REQUIREMENTS 5.1)


class ScaleSlider(QSlider):
    """The UI scaling's slider: the mouse wheel moves it only once it has been clicked or reached by Tab; else the wheel scrolls the
    page, so scrolling past it never rescales the whole program (a reviewer of 2.0.118)."""

    def __init__(self, orientation: Qt.Orientation) -> None:
        super().__init__(orientation)
        self.setFocusPolicy(Qt.FocusPolicy.StrongFocus)

    @override
    def wheelEvent(self, event: QWheelEvent) -> None:
        if self.window().focusWidget() is self:  # chosen in its window
            super().wheelEvent(event)
        else:
            event.ignore()  # the page around it scrolls

    @override
    def keyPressEvent(self, event: QKeyEvent) -> None:
        if event.key() in (Qt.Key.Key_PageUp, Qt.Key.Key_PageDown):  # never the slider's: by default they go to another section (the owner, 3.1.158)
            event.ignore()
            return
        super().keyPressEvent(event)


class FieldEditor:
    """One field's widget, with a way to show a value and to report a change."""

    def __init__(self, spec: Field, on_change: Changed, current: Current) -> None:
        self.spec = spec
        self.label: QLabel | None = None  # the words before the field, when it has any
        self.after: QLabel | None = None  # the words after the box, when it has any (D-029)
        self.options: dict[str, QRadioButton] = {}  # a choice shown as radio buttons: the button of each answer
        self.option_rows: dict[str, QHBoxLayout] = {}  # and the line each one stands on, where a field may join it (D-029)
        self.widget: QWidget
        self._show: Callable[[FieldValue], None]
        self.fit: Callable[[], None] | None = None  # a list's width follows its choice, also one the program shows (2.0.111)

        def changed(value: FieldValue) -> None:
            on_change(spec.key, value)

        match spec.kind:
            case Kind.BOOL if spec.style in (RADIO, RADIO_DOWN):  # two answers, off and on, as radio buttons (D-029)
                def changed_bool(value: FieldValue) -> None:
                    on_change(spec.key, value == ON)

                self.widget, show_radio = self._radio(spec, changed_bool)

                def show_on_off(value: FieldValue) -> None:
                    show_radio(ON if value is True else OFF)

                self._show = show_on_off
            case Kind.BOOL:
                box = QCheckBox(_(spec.label))
                one_line_high(box)
                box.toggled.connect(changed)

                def show_bool(value: FieldValue) -> None:
                    box.setChecked(bool(value))

                self.widget, self._show = box, show_bool
            case Kind.INT if spec.style == PRESET:
                self.widget, self._show = self._preset(changed)
            case Kind.INT if spec.style == SLIDER:
                self.widget, self._show = self._slider(changed)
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
            case Kind.CHOICE if spec.style in (RADIO, RADIO_DOWN):
                self.widget, self._show = self._radio(spec, changed)
            case Kind.CHOICE if spec.style == MENU:
                self.widget, self._show = self._menu(spec, changed)
            case Kind.CHOICE:
                combo = DropsDown()  # it opens under its box unless the screen has no room (D-017)
                combo.setMaxVisibleItems(ROWS.get(spec.key, combo.maxVisibleItems()))
                ordered = ORDERS.get(spec.key)
                for value, text in ordered() if ordered is not None else spec.choices:
                    combo.addItem(_(text), value)
                if ordered is not None:  # in a new order after every change of language: the one in use at the top (D-037)
                    _OrderedAgain(combo, ordered, self.show)

                def chosen(index: int) -> None:
                    changed(str(combo.itemData(index)))

                def show_choice(value: FieldValue) -> None:  # a stored choice was checked where it was read (D-034)
                    combo.setCurrentIndex(combo.findData(value))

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
                    browse = QPushButton(_("Choose…"))
                    browse.clicked.connect(lambda: self._browse(line))
                    row = QWidget()
                    layout = QHBoxLayout(row)
                    layout.setContentsMargins(0, 0, 0, 0)
                    layout.addWidget(line)
                    layout.addWidget(browse)
                    self.widget = row
        self.widget.setToolTip(self.hover)

    def _radio(self, spec: Field, changed: Callable[[FieldValue], None]) -> tuple[QWidget, Callable[[FieldValue], None]]:
        """The answers as radio buttons, side by side or one under the other (D-029); each stands on a line of its own, where a
        field that belongs to that answer may join it."""
        row = QWidget()
        layout: QHBoxLayout | QVBoxLayout = QVBoxLayout(row) if spec.style == RADIO_DOWN else QHBoxLayout(row)
        layout.setContentsMargins(0, 0, 0, 0)
        set_scaled_spacing(layout, ANSWER_GAP if spec.style == RADIO_DOWN else 12)
        group = QButtonGroup(row)
        buttons = self.options
        for value, text in spec.choices:
            radio = QRadioButton(_(text))
            one_line_high(radio)
            group.addButton(radio)
            line = QHBoxLayout()
            set_scaled_spacing(line, 6)
            line.addWidget(radio)
            if spec.style == RADIO_DOWN:
                line.addStretch()
            layout.addLayout(line)
            buttons[value] = radio
            self.option_rows[value] = line

            def toggled(checked: bool, value: str = value) -> None:
                if checked:
                    changed(value)

            radio.toggled.connect(toggled)
        if spec.style != RADIO_DOWN:
            layout.addStretch()

        def show_radio(value: FieldValue) -> None:
            buttons[str(value)].setChecked(True)  # a stored choice was checked where it was read, never another one shown (D-034)

        return row, show_radio


    @property
    def hover(self) -> str:
        """The field's hover text in the language in use, with the note of a later version (D-033)."""
        parts = (_(self.spec.hover) if self.spec.hover else "", "" if self.spec.takes_effect else _(LATER_HOVER))
        return " ".join(part for part in parts if part)
    @staticmethod
    def _slider(changed: Callable[[FieldValue], None]) -> tuple[QWidget, Callable[[FieldValue], None]]:
        """The UI scaling as Chrono IP Scanner shows it: a slider from 50 to 200 % with a mark at every 25 %, in steps of 5, and the
        percentage beside it, which follows the slider while it is dragged. The value is kept when the slider is let go, or at once
        when it moves by the keyboard or a click beside the handle: while it is dragged nothing is scaled, as the slider would move
        away from under the pointer (D-031)."""
        row = QWidget()
        layout = QHBoxLayout(row)
        layout.setContentsMargins(0, 0, 0, 0)
        slider = ScaleSlider(Qt.Orientation.Horizontal)
        slider.setRange(SLIDER_LEAST, SLIDER_MOST)
        slider.setTickInterval(SLIDER_MARKS)
        slider.setTickPosition(QSlider.TickPosition.TicksAbove)
        slider.setSingleStep(SLIDER_STEP)
        slider.setPageStep(SLIDER_STEP)  # a click beside the handle moves one step of 5 %, as the arrow keys; Page Up and Page Down not (3.1.158)
        percent = QLabel()
        layout.addWidget(slider, 1)
        layout.addWidget(percent)
        set_scaled_spacing(layout, SLIDER_TO_PERCENT)  # from the slider's end to the percentage, as drawn (application requirements 4.3 F)

        def moved(value: int) -> None:
            on_step = (value + SLIDER_STEP // 2) // SLIDER_STEP * SLIDER_STEP
            if on_step != value:
                slider.setValue(on_step)  # comes back here with the value on a step
                return
            percent.setText(f"{value}%")
            if not slider.isSliderDown():
                changed(value)

        slider.valueChanged.connect(moved)
        slider.sliderReleased.connect(lambda: changed(slider.value()))

        def show_slider(value: FieldValue) -> None:
            slider.setValue(usable_scale(value))  # a stored value it cannot use shows the 100 % in use, not the nearest end
            percent.setText(f"{slider.value()}%")

        return row, show_slider

    @staticmethod
    def _menu(spec: Field, changed: Callable[[FieldValue], None]) -> tuple[QWidget, Callable[[FieldValue], None]]:
        texts = dict(spec.choices)
        button = QPushButton()
        menu = QMenu(button)

        def show_menu(value: FieldValue) -> None:
            button.setText(_("Change ({choice})").format(choice=_(texts[str(value)])))

        for value, text in spec.choices:
            action = QAction(_(text), menu)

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
        button = QPushButton(_("Choose font"))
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
        set_scaled_maximum_width(spin, NUMBER_WIDTH)
        picture = QLabel()
        picture.setFont(_fixed_font())
        picture.setTextFormat(Qt.TextFormat.PlainText)
        layout.addWidget(spin, 0, Qt.AlignmentFlag.AlignTop)
        layout.addWidget(picture, 0, Qt.AlignmentFlag.AlignTop)

        def draw(number: int) -> None:
            picture.setText(layout_picture(PRESETS[number - 1]) if 1 <= number <= len(PRESETS) else _('No preset {number}').format(number=number))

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
        text = WideBox()
        text.setTabChangesFocus(True)
        text.setLineWrapMode(QPlainTextEdit.LineWrapMode.NoWrap)  # a line of the box is a row of cells
        font = _fixed_font()
        text.setFont(font)
        frame = 2 * (text.frameWidth() + int(text.document().documentMargin()))
        when_scaled(text, lambda: text.setMinimumWidth(text.fontMetrics().horizontalAdvance("#" * PICTURE_COLUMNS) + frame))
        text.textChanged.connect(lambda: changed(text.toPlainText()))

        def show_picture(value: FieldValue) -> None:
            text.setPlainText(str(value))

        return text, show_picture

    @staticmethod
    def _extensions(changed: Callable[[FieldValue], None]) -> tuple[QWidget, Callable[[FieldValue], None]]:
        """Video Extensions: a button that opens the window of tick boxes, one per extension the program knows (D-017)."""
        button = QPushButton(_("Video Extensions…"))
        held = {"text": DEFAULT_EXTENSIONS}

        def show_extensions(value: FieldValue) -> None:
            held["text"] = str(value)
            picked = chosen_extensions(held["text"])
            button.setText(_('Video Extensions… ({picked} of {known})').format(picked=len(picked), known=len(KNOWN_EXTENSIONS)))

        def open_window() -> None:
            window = ExtensionsWindow(held["text"], button.window())  # from the window, never from the button (D-017)
            try:
                if window.exec() == QDialog.DialogCode.Accepted:
                    held["text"] = window.text()
                    show_extensions(held["text"])
                    changed(held["text"])
            finally:
                window.deleteLater()  # a child of the Settings window: without this every opening stayed until that window closed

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
        set_scaled_minimum_width(text, TEMPLATE_WIDTH)
        typing_font = QFont(EDITING_FONT)
        typing_font.setStyleHint(QFont.StyleHint.Monospace)  # a stand-in is fixed-width too
        text.setFont(typing_font)  # fixed-width as the default header font, so what lines up here lines up on the sheet
        text.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)  # a long line follows the cursor

        def fit_the_text() -> None:
            """It asks for the room its lines need, never less than its own height, and can give way down to its least (2.0.102)."""
            text.setMinimumHeight(room_for_lines(text, TEMPLATE_LEAST_LINES))
            text.wanted = max(scaled_size(TEMPLATE_HEIGHT), room_for_lines(text, max(2, text.blockCount())))
            text.updateGeometry()

        when_scaled(text, fit_the_text)
        links = [f'<a href="{number}" style="text-decoration:none">{variable}</a>' for number, (variable, _meaning) in enumerate(VARIABLES)]
        variables = WrappingLabel(" ".join(links))  # they wrap with the width, so they never set the page's width (the owner, 2.0.108)
        when_scaled(variables, lambda: variables.setMinimumWidth(max(variables.fontMetrics().horizontalAdvance(variable) for variable, _meaning in VARIABLES)))  # Qt's
        # own guess for a wrapping text is far wider: as narrow as its longest variable, the rest goes onto more lines
        variables.setTextFormat(Qt.TextFormat.RichText)
        variables.setTextInteractionFlags(Qt.TextInteractionFlag.LinksAccessibleByMouse)
        legend = QHBoxLayout()
        set_scaled_spacing(legend, 6)
        legend.addWidget(QLabel(_("Variables:")), 0, Qt.AlignmentFlag.AlignTop)
        legend.addWidget(variables, 1)
        layout.addWidget(text)
        layout.addLayout(legend)
        text.textChanged.connect(fit_the_text)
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
            variables.setToolTip(_("{meaning}: click to put it where the cursor is").format(meaning=_(variable[1])) if variable is not None else "")

        variables.linkActivated.connect(insert)
        variables.linkHovered.connect(hovered)

        def show_template(value: FieldValue) -> None:
            text.setPlainText(str(value))
            fit_the_text()  # its own signal is blocked while a value is shown, so it takes the height of these lines here (D-034)

        return field, show_template

    def _browse(self, line: QLineEdit) -> None:
        name = ask_open_file(self.widget, _("Choose image"), line.text(), _(PICTURES), "choose_image")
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
        if self.fit is not None:
            self.fit()  # the signal of the new choice was blocked above


BESIDE: frozenset[str] = frozenset({  # fields shown on the same line as the field before them (D-029)
    "sheet_max_height", "gap_height", "most_rows_square", "simple_rows", "header_colour",
    "white_border_px", "outline_colour", "outline_px", "shadow_colour", "shadow_contour", "shadow_offset",
    "cut_corners_template", "time_corner", "time_contour_colour", "time_contour", "outside_border_colour",
    "background_image", "watermark_image", "watermark_opacity",
    "cut_start_percent", "cut_start_seconds", "cut_start_unit", "cut_end_percent", "cut_end_seconds", "cut_end_unit",
    "randomize_percent", "intro_percent", "intro_seconds", "intro_unit", "intro_oftener", "intro_rarely", "intro_every_seconds",
    "outro_percent", "outro_seconds", "outro_unit", "outro_oftener", "outro_rarely", "outro_every_seconds",
    "special_slot_2", "special_slot_3", "custom_suffix", "jpeg_quality",
    "frame_files_watermark", "frame_files_time_in_name", "combine_pack",
})
AFTER_OPTION: dict[str, tuple[str, str]] = {  # a field that stands on the line of one answer of the choice before it (D-029)
    "bars_in": ("tile_height", TILE_FORCE_16_9), "simple_tile_height": ("tile_height", TILE_FIXED),
    "specific_step_seconds": ("specific_step_on", ON), "own_folder": ("own_folder_on", ON),
}
INDENTED: frozenset[str] = frozenset({  # a line that belongs to the switch above it starts a little further in (D-029)
    "preserve_folders", "delete_orphans", "frame_files_effects", "frame_files_original_size", "combine_horizontally", "shadow_opacity",
})
INDENT = 24  # pixels; a multiple of 6 (APPLICATION-REQUIREMENTS 2.5)
PAGE_WIDTH = 515  # the place of a page is never narrower, at 100 % scaling; the window's least width follows (the owner, 2.0.113)
WORD_GAP = 6  # pixels at 100 % between the words of one line
ANSWER_GAP = 6  # pixels at 100 % between answers one under the other, and below their label (APPLICATION-REQUIREMENTS 4.3)
ONLY_WHEN: dict[str, dict[str, str]] = {  # a choice, and the field that belongs to each of its answers (D-018 item 16)
    "cut_start_unit": {UNIT_PERCENT: "cut_start_percent", UNIT_SECONDS: "cut_start_seconds"},
    "cut_end_unit": {UNIT_PERCENT: "cut_end_percent", UNIT_SECONDS: "cut_end_seconds"},
    "intro_unit": {UNIT_PERCENT: "intro_percent", UNIT_SECONDS: "intro_seconds"},
    "outro_unit": {UNIT_PERCENT: "outro_percent", UNIT_SECONDS: "outro_seconds"},
    "intro_density": {DENSITY_OFTENER: "intro_oftener", DENSITY_RARELY: "intro_rarely", DENSITY_EACH: "intro_every_seconds"},
    "outro_density": {DENSITY_OFTENER: "outro_oftener", DENSITY_RARELY: "outro_rarely", DENSITY_EACH: "outro_every_seconds"},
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


def show_idle(editors: dict[str, "FieldEditor"], current: Current) -> None:
    """A field, or one answer of a choice, that does nothing with the others as they stand is greyed out, and its hover text says
    why; it comes back as soon as it counts again (D-029)."""
    keys = set(editors)
    idle = idle_fields(current, keys)
    for key, editor in editors.items():
        reason = idle.get(key)
        usable = reason is None and editor.spec.takes_effect
        editor.widget.setEnabled(usable)
        tip = editor.hover if reason is None else _("{reason}. {hover}").format(reason=_(reason), hover=editor.hover).strip()
        editor.widget.setToolTip(tip)
        for words in (editor.label, editor.after):
            if words is not None:
                words.setEnabled(usable)
                words.setToolTip(tip)
    idle_answers = idle_options(current, keys)
    for key, editor in editors.items():
        for value, button in editor.options.items():
            reason = idle_answers.get((key, value))
            button.setEnabled(reason is None)
            button.setToolTip("" if reason is None else _(reason))


NUMBER_WIDTH = 80  # pixels: a number box is as wide as its number, not as its column
TEXT_WIDTH = 170
FIXED_NUMBER_WIDTHS = {"randomize_percent": 40}  # pixels at 100 %: made for 2 digits, never wider (the owner, 3.0.143)
WIDER_THAN_WORDS = {"update_check": 1.3}  # these lists are this much wider than their longest entry needs, in the language in use
# (APPLICATION-REQUIREMENTS 11.1.2, D-037)
ORDERS = {"language": listed_languages}  # these lists show their entries in an order made when the list is made (D-037)
ROWS = {"language": 20}  # the rows these lists show before they scroll; every other list shows Qt's 10 (the owner, 3.0.134)
TEMPLATE_WIDTH = 260  # pixels: the narrowest the header text box gets
TEMPLATE_HEIGHT = 120  # pixels: the header text box where there is room; more lines make it taller while there is room (2.0.102)
TEMPLATE_LEAST_LINES = 2  # the header text box gives way down to this many lines; below that the page scrolls (2.0.102)
UNTITLED: frozenset[str] = frozenset({HEADER_FONT, TYPE})  # groups shown as a box without a title, as on the owner's design (D-020)
EDITING_FONT = "Noto Sans Mono"  # the header text is typed in the default header font, which comes with the program (D-020)


PICTURE_COLUMNS = 10  # the box of an own set of the Special matrix shows at least this many cells across
PICTURE_SHAPE = (16, 9)  # the box of a Mosaic layout is as wide and high as a video of the most usual shape (2.0.102, the owner)


def _fixed_font() -> QFont:
    """The font of a layout's picture: fixed-width, so its cells line up; the editing font comes with the program."""
    font = QFont(EDITING_FONT)
    font.setStyleHint(QFont.StyleHint.Monospace)
    return font


def _combo_width(combo: QComboBox, text: str) -> int:
    """The width the list needs to show the given text, its arrow and its frame, as the style draws it."""
    option = QStyleOptionComboBox()
    combo.initStyleOption(option)
    metrics = combo.fontMetrics()
    content = QSize(metrics.horizontalAdvance(text), metrics.height())
    return combo.style().sizeFromContents(QStyle.ContentsType.CT_ComboBox, option, content, combo).width()


def _as_wide_as_its_choice(combo: QComboBox) -> Callable[[], None]:
    """The list is as wide as the choice it shows and follows every new choice; opened, it is wide enough for every entry."""
    def fit() -> None:  # the entries as they read now, so a new language is measured in its own words (D-034)
        texts = [combo.itemText(index) for index in range(combo.count())]
        combo.view().setMinimumWidth(max((_combo_width(combo, text) for text in texts), default=0))
        combo.setFixedWidth(_combo_width(combo, combo.currentText()))

    combo.currentIndexChanged.connect(fit)
    when_scaled(combo, fit)  # again at every UI scaling (D-031)
    _FitsAgain(combo, fit)  # and after every change of language, when its entries read differently (D-034)
    return fit


def _wider_than_its_words(combo: QComboBox, wider: float) -> Callable[[], None]:
    """The list is this much wider than its longest entry needs in the language in use, measured again at every scale and language,
    and keeps that width whatever its choice (APPLICATION-REQUIREMENTS 11.1.2, D-037)."""
    def fit() -> None:
        texts = [combo.itemText(index) for index in range(combo.count())]
        widest = max((_combo_width(combo, text) for text in texts), default=0)
        combo.view().setMinimumWidth(widest)
        combo.setFixedWidth(round(widest * wider))

    when_scaled(combo, fit)
    _FitsAgain(combo, fit)
    return fit


class _OrderedAgain(QObject):
    """Puts the entries of a list in the order ordered() gives after every change of language, in place, so the list keeps its
    choice and reports no change; then shows its choice again (APPLICATION-REQUIREMENTS 8.1.3, D-037)."""

    def __init__(self, combo: QComboBox, ordered: Callable[[], Sequence[tuple[str, str]]], show_choice: Callable[[FieldValue], None]) -> None:
        super().__init__(combo)
        self.combo = combo
        self.ordered = ordered
        self.show_choice = show_choice
        languageswitch.notifier().changed.connect(self.order_again)

    def order_again(self) -> None:
        chosen = self.combo.currentData()
        for index, (value, name) in enumerate(self.ordered()):
            self.combo.setItemText(index, name)  # a language's own name, never translated (8.1.2)
            self.combo.setItemData(index, value)
        self.show_choice(chosen)  # the editor shows it without reporting a change, so the language is not switched once more


class _FitsAgain(QObject):
    """Runs fit after every change of language for as long as its list lives: a slot of an object that goes with the list is let
    go with it, where a bare function would be called on a list that is gone."""

    def __init__(self, combo: QWidget, fit: Callable[[], None]) -> None:
        super().__init__(combo)
        self.fit = fit
        languageswitch.notifier().changed.connect(self.fit_again)

    @Slot()
    def fit_again(self) -> None:
        self.fit()


def _compact(editor: FieldEditor) -> None:
    """The widget keeps the size of its content, as in the reference program; a field of a later version is greyed out."""
    widget = editor.widget
    if isinstance(widget, (QSpinBox, QDoubleSpinBox)) and editor.spec.key in FIXED_NUMBER_WIDTHS:
        set_scaled_fixed_width(widget, FIXED_NUMBER_WIDTHS[editor.spec.key])
    elif isinstance(widget, (QSpinBox, QDoubleSpinBox)):
        set_scaled_maximum_width(widget, NUMBER_WIDTH)
    elif isinstance(widget, QComboBox):
        wider = WIDER_THAN_WORDS.get(editor.spec.key)
        editor.fit = _as_wide_as_its_choice(widget) if wider is None else _wider_than_its_words(widget, wider)
    for line in [widget] if isinstance(widget, QLineEdit) else widget.findChildren(QLineEdit):
        set_scaled_maximum_width(line, TEXT_WIDTH)
    widget.setEnabled(editor.spec.takes_effect)


def _words_of(spec: Field, editor: FieldEditor) -> list[QWidget]:
    """The widgets of one field on its line, in order: its label, its box and its words after the box; with label_after the label
    follows the box."""
    words: list[QWidget] = []
    if spec.label and (spec.kind is not Kind.BOOL or spec.style in (RADIO, RADIO_DOWN)) and spec.kind is not Kind.FONT:
        label = QLabel(_(spec.label))
        label.setToolTip(editor.hover)
        editor.label = label  # kept, so a field that does not apply can take its own words off the line with it
        if spec.style == RADIO_DOWN:
            label.setAlignment(Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignTop)
        words.append(label)
    words.append(editor.widget)
    if spec.after:
        after = QLabel(_(spec.after))
        after.setToolTip(editor.hover)
        editor.after = after
        words.append(after)
    if spec.label_after and editor.label is not None:  # "… [1,00] seconds of the video out": the words follow the box
        words.remove(editor.label)
        words.append(editor.label)
    return words


INSIDE_FRAME = 12  # between a group's outline and its contents as drawn, on all four sides, at 100 % (application requirements 4.3 C)
SLIDER_TO_PERCENT = 12  # pixels at 100 % between the UI scaling slider and its percentage, as drawn (application requirements 4.3 F)


def one_line_high(button: QWidget) -> None:
    """A round button or tick box exactly one line of text high, the height it is drawn in, so the gap of 6 pixels between controls
    under one another is the gap as drawn (application requirements 4.3 D)."""
    when_scaled(button, lambda: button.setFixedHeight(button.fontMetrics().height()))


def group_box(title: str, specs: list[Field], editors: dict[str, FieldEditor], on_change: Changed, current: Current) -> QGroupBox:
    """One group of fields in compact lines: a checkbox carries its own label, every other field follows its label and is followed
    by its words after the box, a field of BESIDE shares the line of the field before it, and a field of AFTER_OPTION joins the line
    of its answer (D-029). A field of a later version is greyed out and says so in its hover text."""
    box = QGroupBox("" if title in UNTITLED else _(title))
    headed_group(box)
    lines = QVBoxLayout(box)
    set_scaled_spacing(lines, 6)
    set_scaled_margins(lines, QMargins(INSIDE_FRAME, INSIDE_FRAME, INSIDE_FRAME, INSIDE_FRAME))
    line: QHBoxLayout | None = None
    placed: list[tuple[AnswersOfLabel, QHBoxLayout]] = []  # every label with its answers one under the other, and its line
    for spec in specs:
        if not spec.shown:
            continue
        editor = FieldEditor(spec, on_change, current)
        editors[spec.key] = editor
        _compact(editor)
        target: QHBoxLayout | None = None
        joined = AFTER_OPTION.get(spec.key)
        holder = editors.get(joined[0]) if joined is not None else None
        if joined is not None and holder is not None and joined[1] in holder.option_rows:
            target = holder.option_rows[joined[1]]
        elif line is None or spec.key not in BESIDE:
            if line is not None:
                line.addStretch()
            line = QHBoxLayout()
            set_scaled_spacing(line, 6)
            if spec.key in INDENTED:
                add_scaled_spacing(line, INDENT)
            lines.addLayout(line)
        if spec.style == TEMPLATE and line is not None:  # the group's title names it; the box takes the whole width and the room left
            line.addWidget(editor.widget, 1)
            lines.setStretchFactor(line, 1)
            line = None
            continue
        if spec.style == SLIDER and line is not None:  # the group's title names it; the slider takes the whole width (D-031)
            editor.widget.setToolTip(editor.hover)
            line.addWidget(editor.widget, 1)
            line = None
            continue
        words = _words_of(spec, editor)
        if spec.style == RADIO_DOWN and target is None and line is not None and editor.label in words:  # beside or below (3.0.142)
            answers = AnswersOfLabel(editor.label, editor.widget)
            placed.append((answers, line))
            words = [answers if widget is editor.label else widget for widget in words if widget is not editor.widget]
        if spec.style == PICTURE and line is not None and editor.label is not None:  # its name above the box (the owner, 2.0.109)
            column = QVBoxLayout()
            set_scaled_spacing(column, 6)
            column.addWidget(editor.label)
            column.addWidget(editor.widget)
            line.addLayout(column)
            continue
        for widget in words:
            if target is not None:  # before the stretch that ends an answer's line, when it has one
                last = target.itemAt(target.count() - 1)
                target.insertWidget(target.count() - 1 if last is not None and last.spacerItem() is not None else target.count(), widget)
            elif line is not None:
                line.addWidget(widget, 0, Qt.AlignmentFlag.AlignTop if spec.style == RADIO_DOWN else Qt.AlignmentFlag(0))
    if line is not None:
        line.addStretch()
    lines.addStretch()  # the lines stay together at the top when a neighbouring group is taller
    _place_the_answers(box, lines, placed)
    return box


class AnswersOfLabel(QWidget):
    """A label with its answers one under the other: the answers right behind the label, or on the lines below it, a little further
    in (the owner, 3.0.142)."""

    def __init__(self, label: QLabel, answers: QWidget) -> None:
        super().__init__()
        self.label = label
        self.answers = answers
        self.below = False
        self.grid = QGridLayout(self)
        self.grid.setContentsMargins(0, 0, 0, 0)
        self.put(below=False)

    def beside_width(self) -> int:
        """The width the label and its answers need side by side, in the language and at the scale in use."""
        return self.label.sizeHint().width() + scaled_size(WORD_GAP) + self.answers.sizeHint().width()

    def put(self, below: bool) -> None:
        self.below = below
        self.grid.removeWidget(self.label)
        self.grid.removeWidget(self.answers)
        self.grid.setHorizontalSpacing(scaled_size(WORD_GAP))
        self.grid.setVerticalSpacing(scaled_size(ANSWER_GAP))
        top = Qt.AlignmentFlag.AlignTop
        if below:  # the answers start INDENT further in than the label
            self.grid.addWidget(self.label, 0, 0, 1, 2, top)
            self.grid.addWidget(self.answers, 1, 1, top)
            self.grid.setColumnMinimumWidth(0, max(0, scaled_size(INDENT) - scaled_size(WORD_GAP)))
        else:
            self.grid.addWidget(self.label, 0, 0, top)
            self.grid.addWidget(self.answers, 0, 1, top)
            self.grid.setColumnMinimumWidth(0, 0)
        self.grid.invalidate()
        self.updateGeometry()


def _place_the_answers(box: QGroupBox, lines: QVBoxLayout, placed: list[tuple[AnswersOfLabel, QHBoxLayout]]) -> None:
    """Each label's answers one under the other stand right behind it, unless that line would be wider than the group gets on a page
    of PAGE_WIDTH with its scroll bar: then they stand on the lines below it. Judged when the group is made and again at every change
    of language or scale, never while the window is resized, so nothing moves under the mouse (the owner, 3.0.142)."""
    if not placed:
        return

    def place() -> None:
        margins = lines.contentsMargins()
        lines.invalidate()
        frame = max(0, box.sizeHint().width() - lines.sizeHint().width())  # the group's own frame around its lines
        scroll_bar = box.style().pixelMetric(QStyle.PixelMetric.PM_ScrollBarExtent, None, box)
        room = scaled_size(PAGE_WIDTH) - scroll_bar - frame - margins.left() - margins.right()
        for answers, line in placed:
            for layout in answers.findChildren(QLayout):  # the answers' lines measured with the words they hold now
                layout.invalidate()
            line.invalidate()
            needed = line.sizeHint().width() - answers.sizeHint().width() + answers.beside_width()
            answers.put(below=needed > room)

    when_scaled(box, place)
    _FitsAgain(box, place)


def groups_of(fields: tuple[Field, ...], window: str) -> dict[str, list[Field]]:
    """The groups of one page in the order of fields.py, each with its fields."""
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
        self.setWindowTitle(_("Video Extensions"))
        picked = chosen_extensions(text)
        layout = QVBoxLayout(self)
        label = QLabel(_("Add files with the following extensions"))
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
        fixed_dialog(self)  # a dialog box: 32 tick boxes always fit (D-034)

    def text(self) -> str:
        """The ticked extensions, as the field keeps them; none ticked means every extension the program knows (D-017)."""
        return extensions_text(frozenset(extension for extension, box in self.boxes.items() if box.isChecked()))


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
    """The header text box, which gives way (2.0.102, the owner): it asks for the height it is given in wanted, and can be made
    as low as its least height, so when the page has too little room it is the box that gets lower and scrolls, never what
    stands below it. A plain text box asks for a fixed 192 pixels whatever it holds, and grows with every bit of room."""

    def __init__(self) -> None:
        super().__init__()
        self.wanted = 0
        self.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Preferred)  # no higher than wanted

    @override
    def sizeHint(self) -> QSize:
        return QSize(super().sizeHint().width(), max(self.wanted, self.minimumHeight()))

    @override
    def minimumSizeHint(self) -> QSize:
        return QSize(super().minimumSizeHint().width(), self.minimumHeight())


class WrappingLabel(QLabel):
    """A text that wraps with its width and is as high as its lines at that width (2.0.108). Qt's own way, a height that
    depends on the width, makes the page around it as high as everything wants, so it would scroll before the header text box
    gives way; here the label sets its own least height whenever its width changes, and the page is laid out as before."""

    def __init__(self, text: str) -> None:
        super().__init__(text)
        self.setWordWrap(True)
        self.setAlignment(Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignTop)  # never centred in room it was given

    @override
    def hasHeightForWidth(self) -> bool:
        return False

    @override
    def sizeHint(self) -> QSize:
        # Qt's own answer is the height at its narrowest width, many lines too high (2.0.110): the height of its lines now
        return QSize(super().sizeHint().width(), self.minimumHeight())

    @override
    def resizeEvent(self, event: QResizeEvent) -> None:
        super().resizeEvent(event)
        high = super().heightForWidth(event.size().width())
        if high > 0 and high != self.minimumHeight():
            self.setMinimumHeight(high)  # more or fewer lines: the layout makes room, and it ends here as the width stays


class WideBox(QPlainTextEdit):
    """A box of a Mosaic layout, as high as a 16:9 picture of its width (2.0.102, the owner); a layout of more lines scrolls in
    it."""

    def __init__(self) -> None:
        super().__init__()
        self.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Fixed)  # the height follows the width alone

    def high(self) -> int:
        across, high = PICTURE_SHAPE
        width = self.width() if self.isVisible() else 0  # a box not yet shown has a width of Qt's own choosing, not its own
        return round(max(width, self.minimumWidth()) * high / across)

    @override
    def sizeHint(self) -> QSize:
        return QSize(super().sizeHint().width(), self.high())

    @override
    def minimumSizeHint(self) -> QSize:
        return QSize(self.minimumWidth(), self.high())

    @override
    def resizeEvent(self, event: QResizeEvent) -> None:
        super().resizeEvent(event)
        if event.size().width() != event.oldSize().width():
            self.updateGeometry()  # a new width asks for its own height; the width does not depend on the height, so it ends here
