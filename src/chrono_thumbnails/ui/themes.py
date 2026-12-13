"""The program's two themes, Dark and Light (D-036): every colour a window shows, in one table per theme.

The numbers were taken once from the Breeze Dark and Breeze Light colour schemes (the owner, 2026-12-09) and checked against the
owner's screenshot of 1.1.84; from then on they are the program's own. Nothing is read from Qt, Fusion, the desktop or the system:
the palette, the program's own drawing of buttons, fields, frames, lists, scroll bars and tick boxes, and its icons all take their
colours from here, so a window looks the same on Linux and on Windows."""

from dataclasses import dataclass, fields

from PySide6.QtGui import QColor, QPalette

# --- Version ------------------------------------------------------------
__version__ = "themes.py 3.1.160"

# --- Version history ----------------------------------------------------
# v3.1.160: The groove of a scroll bar #1A1C1F dark and #FFFFFF light, as section 9.2 of the application requirements
# v3.0.141: Dark base and indicator_fill #1A1C1F, as section 3.4 of the application requirements
# v3.0.140: Initial: the Dark and Light tables, from Breeze Dark and Breeze Light (D-036)


@dataclass(frozen=True)
class Theme:
    """Every colour of one theme, as #rrggbb."""
    name: str
    window: str  # the background of every window
    window_text: str  # labels on the window
    base: str  # lists, fields and the progress bar
    alternate_base: str  # every other row of a list
    text: str  # words in lists and fields
    placeholder: str  # the grey hint in an empty field
    disabled_text: str  # every word of something switched off
    button: str  # the palette's button colour
    button_top: str  # a button's fill at its top
    button_bottom: str  # a button's fill at its bottom
    button_pressed: str  # a button held down or switched on
    button_border: str  # a button's outline
    button_text: str  # words on a button
    field_border: str  # the outline of a field, a dropdown and a number box
    view_border: str  # the outline of a list
    frame: str  # the outline of a group, a tab page and a menu
    header_top: str  # a list's column header, top
    header_bottom: str  # a list's column header, bottom
    header_border: str  # the lines between and under the column headers
    highlight: str  # the selection
    highlighted_text: str  # words on the selection
    focus: str  # the outline of what has the keyboard or the mouse over it
    tooltip_base: str
    tooltip_text: str
    link: str
    link_visited: str
    bright_text: str
    light: str  # the palette's 3D shades, for what still asks for them
    midlight: str
    mid: str
    dark: str
    shadow: str
    scrollbar_groove: str
    scrollbar_handle: str
    scrollbar_handle_hover: str
    slider_groove: str
    indicator_border: str  # tick boxes and round buttons
    indicator_fill: str
    indicator_mark: str
    menu_base: str
    separator: str
    icon: str  # the lines of the program's icons
    icon_folder: str
    icon_information: str
    icon_warning: str
    icon_critical: str
    icon_on_colour: str  # the sign inside a coloured icon
    danger: str  # the word of a button that deletes
    sample_tile: str  # a tile in the drawing pane
    sample_mark: str  # the time mark in the drawing pane
    sample_mark_text: str


DARK = Theme(
    name="dark", window="#202326", window_text="#fcfcfc", base="#1a1c1f", alternate_base="#1d1f22", text="#fcfcfc",
    placeholder="#a1a9b1", disabled_text="#6e7175", button="#292c30", button_top="#3d4044", button_bottom="#34373a",
    button_pressed="#1e5774", button_border="#505357", button_text="#fcfcfc", field_border="#505357", view_border="#191b1d",
    frame="#303336", header_top="#37393d", header_bottom="#323538", header_border="#4f5154", highlight="#3daee9",
    highlighted_text="#fcfcfc", focus="#3daee9", tooltip_base="#292c30", tooltip_text="#fcfcfc", link="#1d99f3",
    link_visited="#9b59b6", bright_text="#da4453", light="#3c3f43", midlight="#33363a", mid="#1a1c1e", dark="#0f1012",
    shadow="#000000", scrollbar_groove="#1a1c1f", scrollbar_handle="#4e5155", scrollbar_handle_hover="#3daee9",
    slider_groove="#4e5155", indicator_border="#8e9093", indicator_fill="#1a1c1f", indicator_mark="#3daee9", menu_base="#292c30",
    separator="#3c3f43", icon="#fcfcfc", icon_folder="#3daee9", icon_information="#3daee9", icon_warning="#f67400",
    icon_critical="#da4453", icon_on_colour="#ffffff", danger="#d9302c", sample_tile="#6b6f76", sample_mark="#2f7fd4",
    sample_mark_text="#ffffff")

LIGHT = Theme(
    name="light", window="#eff0f1", window_text="#232629", base="#ffffff", alternate_base="#f7f7f7", text="#232629",
    placeholder="#707d8a", disabled_text="#a0a4a8", button="#fcfcfc", button_top="#fcfcfc", button_bottom="#f0f0f1",
    button_pressed="#a3d4fa", button_border="#b8babc", button_text="#232629", field_border="#b8babc", view_border="#b8babc",
    frame="#c6c8ca", header_top="#f3f4f5", header_bottom="#e3e5e7", header_border="#c6c8ca", highlight="#3daee9",
    highlighted_text="#ffffff", focus="#3daee9", tooltip_base="#f7f7f7", tooltip_text="#232629", link="#2980b9",
    link_visited="#7f8c8d", bright_text="#da4453", light="#ffffff", midlight="#f7f7f7", mid="#c6c8ca", dark="#888e93",
    shadow="#474a4c", scrollbar_groove="#ffffff", scrollbar_handle="#b8babc", scrollbar_handle_hover="#3daee9",
    slider_groove="#c6c8ca", indicator_border="#8c9196", indicator_fill="#ffffff", indicator_mark="#3daee9", menu_base="#ffffff",
    separator="#d1d3d5", icon="#232629", icon_folder="#3daee9", icon_information="#3daee9", icon_warning="#f67400",
    icon_critical="#da4453", icon_on_colour="#ffffff", danger="#d9302c", sample_tile="#6b6f76", sample_mark="#2f7fd4",
    sample_mark_text="#ffffff")

THEMES: tuple[Theme, ...] = (DARK, LIGHT)
_in_use: list[Theme] = [LIGHT]  # module-wide, as the application palette is


def theme_in_use() -> Theme:
    return _in_use[0]


def set_theme_in_use(theme: Theme) -> None:
    _in_use[0] = theme


def colour(name: str) -> QColor:
    """A colour of the theme in use, by its name in the table."""
    return QColor(str(getattr(theme_in_use(), name)))


def colour_names() -> list[str]:
    return [field.name for field in fields(Theme) if field.name != "name"]


def palette_of(theme: Theme) -> QPalette:
    """Every role of the palette, in every group, from the table: nothing is left for Qt to fill in."""
    role = QPalette.ColorRole
    roles: dict[QPalette.ColorRole, str] = {
        role.Window: theme.window, role.WindowText: theme.window_text, role.Base: theme.base,
        role.AlternateBase: theme.alternate_base, role.Text: theme.text, role.PlaceholderText: theme.placeholder,
        role.Button: theme.button, role.ButtonText: theme.button_text, role.BrightText: theme.bright_text,
        role.Highlight: theme.highlight, role.HighlightedText: theme.highlighted_text, role.ToolTipBase: theme.tooltip_base,
        role.ToolTipText: theme.tooltip_text, role.Link: theme.link, role.LinkVisited: theme.link_visited, role.Light: theme.light,
        role.Midlight: theme.midlight, role.Mid: theme.mid, role.Dark: theme.dark, role.Shadow: theme.shadow,
        role.Accent: theme.highlight}
    palette = QPalette()
    for group in (QPalette.ColorGroup.Active, QPalette.ColorGroup.Inactive, QPalette.ColorGroup.Disabled):
        for which, value in roles.items():
            palette.setColor(group, which, QColor(value))
    for which in (role.WindowText, role.Text, role.ButtonText, role.PlaceholderText, role.HighlightedText):
        palette.setColor(QPalette.ColorGroup.Disabled, which, QColor(theme.disabled_text))
    palette.setColor(QPalette.ColorGroup.Disabled, role.Highlight, QColor(theme.button_border))
    return palette
