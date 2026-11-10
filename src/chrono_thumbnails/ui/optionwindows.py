"""The widgets of the profile fields and the smaller option windows (decisions D-008, D-015). Every widget is built from fields.py: a
checkbox carries its label, a choice is a list, radio buttons or a "Change" button with a menu, a font is a "Choose font" button that
also sets the size and bold, a colour is a "Color" button. A field that takes effect in a later version says so."""
from collections.abc import Callable

from PySide6.QtCore import Qt
from PySide6.QtGui import QAction, QColor, QFont
from PySide6.QtWidgets import (QButtonGroup, QCheckBox, QColorDialog, QComboBox, QDialog, QDoubleSpinBox, QFileDialog, QFontDialog, QFormLayout,
                               QGroupBox, QHBoxLayout, QLabel, QLineEdit, QMenu, QPushButton, QRadioButton, QSpinBox, QVBoxLayout, QWidget)

from chrono_thumbnails.config.fields import FIELDS, MENU, RADIO, SETTINGS, Field, FieldValue, Kind
from chrono_thumbnails.config.settings import Settings, save_settings

# --- Version ------------------------------------------------------------
__version__ = "optionwindows.py 0.0.3"

# --- Version history ----------------------------------------------------
# v0.0.3: The Settings window: the program's own settings, saved at once (D-017)
# v0.0.2: The project is called Chrono Thumbnails
# v0.0.1: Initial: the field widgets, moved from the profile editor, with radio buttons, Change menus and Choose font; the smaller windows

LATER_HOVER = "Takes effect in a later version."
LATER_SUFFIX = " (later version)"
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
        self.setStyleSheet(f"background-color: {colour}; color: {'#000000' if QColor(colour).lightness() > 127 else '#ffffff'};")

    def colour(self) -> str:
        return self._colour

    def choose(self) -> None:
        chosen = QColorDialog.getColor(QColor(self._colour), self, "Color")
        if chosen.isValid():
            self.set_colour(chosen.name())
            self._on_change(self._colour)


class FieldEditor:
    """One field's widget, with a way to show a value and to report a change."""

    def __init__(self, spec: Field, on_change: Changed, current: Current) -> None:
        self.spec = spec
        self.widget: QWidget
        self._show: Callable[[FieldValue], None]
        later = "" if spec.takes_effect else LATER_SUFFIX

        def changed(value: FieldValue) -> None:
            on_change(spec.key, value)

        match spec.kind:
            case Kind.BOOL:
                box = QCheckBox(spec.label + later)
                box.toggled.connect(changed)

                def show_bool(value: FieldValue) -> None:
                    box.setChecked(bool(value))

                self.widget, self._show = box, show_bool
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
                combo = QComboBox()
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
            dialog = QFontDialog(initial, row)
            dialog.setWindowTitle("Choose font")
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

    def _browse(self, line: QLineEdit) -> None:
        name, _ = QFileDialog.getOpenFileName(self.widget, "Choose image", line.text(), "Pictures (*.png *.jpg *.jpeg *.bmp *.webp);;All files (*)")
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


def group_box(title: str, specs: list[Field], editors: dict[str, FieldEditor], on_change: Changed, current: Current) -> QGroupBox:
    """One group of fields: a checkbox and a font button on a row of their own, every other field after its label."""
    box = QGroupBox(title)
    form = QFormLayout(box)
    for spec in specs:
        if not spec.shown:
            continue
        editor = FieldEditor(spec, on_change, current)
        editors[spec.key] = editor
        if spec.kind is Kind.BOOL or spec.kind is Kind.FONT:
            form.addRow(editor.widget)
        else:
            label = QLabel(spec.label + ("" if spec.takes_effect else LATER_SUFFIX))
            label.setToolTip(editor.widget.toolTip())
            form.addRow(label, editor.widget)
    return box


def groups_of(fields: tuple[Field, ...], window: str) -> dict[str, list[Field]]:
    """The groups of one window in the order of fields.py, each with its fields."""
    groups: dict[str, list[Field]] = {}
    for spec in fields:
        if spec.tab == window:
            groups.setdefault(spec.group, []).append(spec)
    return groups


class OptionWindow(QDialog):
    """A smaller window of the profile editor; it edits the same profile, so closing it keeps the changes."""

    def __init__(self, title: str, columns: list[list[QGroupBox]], parent: QWidget, note: str = "Close the form to keep changes") -> None:
        super().__init__(parent)
        self.setWindowTitle(title)
        self.content = QWidget()
        row = QHBoxLayout(self.content)
        for column in columns:
            stack = QVBoxLayout()
            for box in column:
                stack.addWidget(box)
            stack.addStretch()
            row.addLayout(stack)
        note_label = QLabel(note)
        note_label.setAlignment(Qt.AlignmentFlag.AlignRight)
        note_label.setVisible(bool(note))
        ok = QPushButton("OK")
        ok.clicked.connect(self.accept)
        layout = QVBoxLayout(self)
        layout.addWidget(note_label)
        layout.addWidget(self.content)
        layout.addWidget(ok, alignment=Qt.AlignmentFlag.AlignRight)


SETTINGS_COLUMNS: list[list[str]] = [["Work", "Specific timestep", "Frame captures", "Combine", "File naming scheme"],
                                     ["Output folder", "Date and time", "Skip", "Picture"]]  # the groups of the Settings window


class SettingsWindow(OptionWindow):
    """The program's own settings (D-017): the same for every profile, each change saved at once."""

    def __init__(self, settings: Settings, parent: QWidget) -> None:
        self.settings = settings
        self.editors: dict[str, FieldEditor] = {}
        groups = groups_of(FIELDS, SETTINGS)
        placed = [title for column in SETTINGS_COLUMNS for title in column]
        columns = [[title for title in column if title in groups] for column in SETTINGS_COLUMNS]
        columns.append([title for title in groups if title not in placed])  # a group without a place still shows
        boxes = [[group_box(title, groups[title], self.editors, self.changed, self.current) for title in column] for column in columns if column]
        super().__init__(SETTINGS, boxes, parent, note="")  # every change is saved at once: there is nothing to keep on closing
        self.problem = QLabel()
        self.problem.setWordWrap(True)
        self.problem.setText("\n".join(settings.problems))
        layout = self.layout()
        if isinstance(layout, QVBoxLayout):
            layout.insertWidget(layout.count() - 1, self.problem)
        for key, editor in self.editors.items():
            editor.show(settings.program.values[key])

    def current(self, key: str) -> FieldValue:
        return self.settings.program.values[key]

    def changed(self, key: str, value: FieldValue) -> None:
        try:
            self.settings.program.set(key, value)
            save_settings(self.settings)
        except OSError as error:
            self.problem.setText(f"The setting could not be saved ({error.strerror or type(error).__name__}); it applies until the program closes.")
        except ValueError:
            self.problem.setText("This value cannot be used; the setting keeps its previous value.")
        else:
            self.problem.setText("")
            self.settings.problems.clear()  # the file now holds usable values: the load problems are over
