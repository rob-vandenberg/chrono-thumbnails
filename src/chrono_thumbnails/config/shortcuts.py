"""The keyboard shortcuts (D-039, the application requirements, section 19): every action that can be given a key, the window it
works in, its keys by default, and the keys no action can take. A key is kept as Qt writes it in its portable form ("Ctrl+B",
"Shift+Ins"), so the settings file reads the same on every computer and in every language."""
from dataclasses import dataclass

from chrono_thumbnails.core.language import N_

# --- Version ------------------------------------------------------------
__version__ = "shortcuts.py 3.1.158"

# --- Version history ----------------------------------------------------
# v3.1.158: Initial release (D-039)

MAIN_WINDOW, SETTINGS_WINDOW = N_("Main window"), N_("Settings window")  # the groups of the list, and the windows a key works in
ESCAPE_ACTION = N_("Stop")  # what Esc does: it is shown, never assigned (section 19.3.2)
ESCAPE_KEY = "Esc"


@dataclass(frozen=True)
class Action:
    key: str  # its name in the settings file, never shown
    name: str  # its name in the list, in US English (N_)
    window: str  # MAIN_WINDOW or SETTINGS_WINDOW: a key is only ambiguous between two actions of one window (section 19.5)
    keys: tuple[str, ...]  # by default


ACTIONS: tuple[Action, ...] = (
    Action("add_files", N_("Add files"), MAIN_WINDOW, ("Ins",)),
    Action("add_folders", N_("Add folders"), MAIN_WINDOW, ("Shift+Ins",)),
    Action("remove", N_("Remove"), MAIN_WINDOW, ("Del",)),
    Action("clear", N_("Clear the list"), MAIN_WINDOW, ("Ctrl+Del",)),
    Action("start", N_("Start"), MAIN_WINDOW, ("Ctrl+Return", "Ctrl+Enter")),
    Action("settings", N_("Settings"), MAIN_WINDOW, ("Ctrl+S",)),
    Action("about", N_("About"), MAIN_WINDOW, ("F1",)),
    Action("drawing", N_("Show or hide the drawing"), SETTINGS_WINDOW, ("Ctrl+B",)),
    Action("previous_section", N_("Previous section"), SETTINGS_WINDOW, ("PgUp",)),
    Action("next_section", N_("Next section"), SETTINGS_WINDOW, ("PgDown",)),
)
BY_ACTION: dict[str, Action] = {action.key: action for action in ACTIONS}

# keys the lists, fields and buttons need for themselves (the owner, Q32), and Esc, which cancels (section 19.3.2)
RESERVED: frozenset[str] = frozenset({ESCAPE_KEY, "Tab", "Shift+Tab", "Return", "Enter", "Space", "Left", "Right", "Up", "Down"})
MOST_KEYS = 20  # keys of one action read from the file; more is damage in the file, not keys a person added


def default_shortcuts() -> dict[str, list[str]]:
    return {action.key: list(action.keys) for action in ACTIONS}


def checked_shortcuts(stored: object) -> dict[str, list[str]]:
    """The keys of every action as the settings file holds them: an action the file does not name has its keys by default; a key
    that is no text, a reserved key, or one named twice is left out, and the action keeps its other keys (OR-4)."""
    found = stored if isinstance(stored, dict) else {}
    shortcuts = default_shortcuts()
    for action in ACTIONS:
        keys = found.get(action.key)
        if not isinstance(keys, list):
            continue
        kept: list[str] = []
        for key in keys[:MOST_KEYS]:
            if isinstance(key, str) and key and key not in RESERVED and key not in kept:
                kept.append(key)
        shortcuts[action.key] = kept
    return shortcuts


def owner_of(shortcuts: dict[str, list[str]], key: str, window: str, besides: str) -> Action | None:
    """The action of this window other than besides that has this key, if any."""
    return next((action for action in ACTIONS if action.window == window and action.key != besides
                 and key in shortcuts.get(action.key, [])), None)
