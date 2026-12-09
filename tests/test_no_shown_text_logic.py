"""OR-4 and D-034: no code decides by a text a person sees. A shown text changes with the language and with the words of the day;
the program decides by keys and data. As the layer check refuses a wrong import, this test refuses a shown text read back from a
widget in a comparison or a lookup."""

import ast
from pathlib import Path

# --- Version ------------------------------------------------------------
__version__ = "test_no_shown_text_logic.py 3.0.133"

# --- Version history ----------------------------------------------------
# v3.0.133: Initial (D-034)

SOURCE = Path(__file__).resolve().parents[1] / "src" / "chrono_thumbnails"
SHOWN = {"text", "currentText", "itemText", "toolTip", "windowTitle", "title", "placeholderText", "selectedText"}
LOOKUPS = {"get", "index", "pop", "findText", "count", "startswith", "endswith"}
# the one place allowed: the language switch finds a text Qt shows by the source text it stored itself, to put the new words there
ALLOWED = {"ui/languageswitch.py"}


def _shown(node: ast.expr) -> bool:
    """A text read back from a widget: .text(), .text(column), .currentText(), .itemText(index) and the like. A call with a key as
    its first argument, profile.text("margin"), reads a stored value and is no shown text."""
    if not (isinstance(node, ast.Call) and isinstance(node.func, ast.Attribute) and node.func.attr in SHOWN):
        return False
    first = node.args[0] if node.args else None
    return not (isinstance(first, ast.JoinedStr) or (isinstance(first, ast.Constant) and isinstance(first.value, str)))


def shown_text_decisions(tree: ast.AST) -> list[int]:
    """The lines where a shown text is compared, used as a key, or looked up."""
    lines: list[int] = []
    for node in ast.walk(tree):
        if isinstance(node, ast.Compare) and any(_shown(part) for part in (node.left, *node.comparators)):
            lines.append(node.lineno)
        elif isinstance(node, ast.Subscript) and _shown(node.slice):
            lines.append(node.lineno)
        elif isinstance(node, ast.Call) and isinstance(node.func, ast.Attribute) and node.func.attr in LOOKUPS:
            if _shown(node.func.value) or any(_shown(argument) for argument in node.args[:1]):
                lines.append(node.lineno)
    return lines


def test_no_code_decides_by_a_text_a_person_sees() -> None:
    found = [f"{path.relative_to(SOURCE)}:{line}" for path in sorted(SOURCE.rglob("*.py"))
             if path.relative_to(SOURCE).as_posix() not in ALLOWED
             for line in shown_text_decisions(ast.parse(path.read_text(encoding="utf-8")))]
    assert found == []


def test_the_check_finds_each_way_of_deciding_by_a_shown_text() -> None:
    # the check itself, on the cases of the audit: a cell compared, a page found by its row's words, a choice read by its words
    code = ('if item.text(SIZE) == READY: pass\n'
            'page = PAGES.index(item.text(0))\n'
            'shape = SHAPES[combo.currentText()]\n'
            'done = box.itemText(index) in words\n'
            'right = label.text().endswith("right")\n'
            'kept = profile.text("margin") == "1"\n')
    assert shown_text_decisions(ast.parse(code)) == [1, 2, 3, 4, 5]
