"""The language the program is shown in (D-033): a translation that is there is used, a language without a file or with a broken one
gives US English, the template holds every text the program marks, no shown text is left unmarked, and every translation holds every
text with the same fields. Taken from Chrono FTP 1.0.71 (Q220) and adapted."""
import ast
import gettext
import re
import struct
import tomllib
from collections.abc import Generator
from pathlib import Path

import pytest

from chrono_thumbnails.config.fields import BY_KEY
from chrono_thumbnails.core import language
from chrono_thumbnails.core.language import _, ngettext
from chrono_thumbnails.core.specialgrid import PRESETS

# --- Version ------------------------------------------------------------
__version__ = "test_language.py 3.1.161"

# --- Version history ----------------------------------------------------
# v3.1.161: The shared CAboutBox is left out of the bare-text check: it is never changed, and asks the program for its texts (D-040)
# v3.1.147: The computer's language as the default, and the order of the Language list (D-037)
# v2.0.121: Initial release, taken from Chrono FTP 1.0.71 (Q220, D-033)

SOURCE: Path = Path(__file__).resolve().parent.parent / "src" / "chrono_thumbnails"
SHARED_CODE: frozenset[str] = frozenset({"c_about_box.py"})  # copied unchanged from the shared code: it asks the program for its texts (D-040)
TEMPLATE: Path = SOURCE / "translations" / "chrono-thumbnails.pot"
TRANSLATED: tuple[str, ...] = ("da", "de", "en_GB", "es", "fr", "it", "nl", "nb", "pt_PT", "fi", "sv", "ja")  # the owner, Q230
DUTCH: dict[str, str | tuple[str, ...]] = {
    "Settings": "Instellingen",
    "Plural-test {count} file": ("{count} bestand", "{count} bestanden"),
}
PLURAL_HEADER: str = "Content-Type: text/plain; charset=UTF-8\nPlural-Forms: nplurals=2; plural=(n != 1);\n"
FIELD = re.compile(r"\{[^{}]*\}")
# the Qt parts and calls whose first text is shown to the person: a literal there must come through _ (D-033)
SHOWN_CALLS: frozenset[str] = frozenset({
    "QLabel", "QPushButton", "QCheckBox", "QRadioButton", "QGroupBox", "QAction", "QMenu", "setText", "setToolTip", "setWindowTitle",
    "setTitle", "setPlaceholderText", "setStatusTip", "addItem", "addButton", "addAction", "setFormat", "showMessage", "information",
    "question", "warning", "critical", "setHeaderLabels",
})


def write_mo(path: Path, texts: dict[str, str | tuple[str, ...]], header: str = PLURAL_HEADER) -> None:
    """A compiled translation as msgfmt writes one, so the test needs no gettext tools (Windows has none). A tuple holds a plural:
    the one-form, then the many-form, as gettext keeps them."""
    entries: list[tuple[bytes, bytes]] = [(b"", header.encode())]
    for original, translated in texts.items():
        if isinstance(translated, tuple):
            entries.append(((original + "\0" + original.replace(" file", " files")).encode(), "\0".join(translated).encode()))
        else:
            entries.append((original.encode(), translated.encode()))
    entries.sort()
    count = len(entries)
    keys_start = 28
    values_start = keys_start + count * 8
    data_start = values_start + count * 8
    table_keys = b""
    table_values = b""
    data = b""
    for original, _translated in entries:
        table_keys += struct.pack("<II", len(original), data_start + len(data))
        data += original + b"\0"
    for _original, translated in entries:
        table_values += struct.pack("<II", len(translated), data_start + len(data))
        data += translated + b"\0"
    path.write_bytes(struct.pack("<IIIIIII", 0x950412DE, 0, count, keys_start, values_start, 0, 0) + table_keys + table_values + data)


@pytest.fixture(autouse=True)
def english_again() -> Generator[None]:
    """Every test here may change the language of this run: afterwards it is US English again, as for every other test."""
    yield
    language.start(language.DEFAULT_LANGUAGE)


def test_a_language_with_a_translation_shows_its_texts(tmp_path: Path) -> None:
    write_mo(tmp_path / "nl.mo", DUTCH)
    assert language.start("nl", tmp_path) == "nl" and language.in_use() == "nl"
    assert _("Settings") == "Instellingen"
    assert _("A text the translation does not hold") == "A text the translation does not hold"  # untranslated: its US English


def test_a_text_from_underscore_is_made_again_in_the_language_in_use(tmp_path: Path) -> None:
    write_mo(tmp_path / "nl.mo", DUTCH)
    shown = _("Settings")
    language.start("nl", tmp_path)
    assert shown == "Settings" and shown.again() == "Instellingen"


def test_a_sentence_with_a_number_takes_the_form_the_language_gives_for_that_number(tmp_path: Path) -> None:
    write_mo(tmp_path / "nl.mo", DUTCH)
    language.start("nl", tmp_path)
    assert ngettext("Plural-test {count} file", "Plural-test {count} files", 1).format(count=1) == "1 bestand"
    assert ngettext("Plural-test {count} file", "Plural-test {count} files", 3).format(count=3) == "3 bestanden"


def test_us_english_has_one_form_for_one_and_another_for_every_other_number() -> None:
    assert [ngettext("{count} sheet", "{count} sheets", count).format(count=count) for count in (0, 1, 2)] == ["0 sheets", "1 sheet",
                                                                                                                 "2 sheets"]


def test_a_language_without_a_file_gives_us_english_calmly(tmp_path: Path) -> None:
    assert language.start("de", tmp_path) == language.DEFAULT_LANGUAGE
    assert language.in_use() == language.DEFAULT_LANGUAGE and _("Settings") == "Settings"


@pytest.mark.parametrize("content", [b"", b"not a translation at all", struct.pack("<IIIII", 0x950412DE, 0, 5, 28, 9999)])
def test_a_broken_translation_gives_us_english_and_never_stops_the_program(tmp_path: Path, content: bytes) -> None:
    # OR-4: empty, garbage, and one cut short whose tables point past its end
    (tmp_path / "nl.mo").write_bytes(content)
    assert language.start("nl", tmp_path) == language.DEFAULT_LANGUAGE
    assert _("Settings") == "Settings"


def test_a_language_code_can_never_name_a_file_elsewhere(tmp_path: Path) -> None:
    write_mo(tmp_path / "nl.mo", DUTCH)
    for code in ("../nl", "nl/../../x", "NL", "", "nl.mo", "a" * 40):
        assert not language.valid_code(code)
        assert language.start(code, tmp_path / "sub") == language.DEFAULT_LANGUAGE


def test_the_list_holds_the_owners_thirteen_languages_each_in_its_own_words() -> None:
    # Q230: US English first, then the others in the order of the owner's screenshot
    assert [name for _code, name in language.LANGUAGES] == [
        "English (United States)", "Dansk", "Deutsch", "English (United Kingdom)", "Español", "Français", "Italiano", "Nederlands",
        "Norsk bokmål", "Português (Portugal)", "Suomi", "Svenska", "日本語"]
    assert [code for code, _name in language.LANGUAGES] == [language.DEFAULT_LANGUAGE, *TRANSLATED]
    assert BY_KEY["language"].choices == language.LANGUAGES and BY_KEY["language"].default == language.DEFAULT_LANGUAGE


def test_every_language_of_the_list_comes_with_the_program() -> None:
    assert sorted(language.available()) == sorted([language.DEFAULT_LANGUAGE, *TRANSLATED])


def test_the_mosaic_preset_hover_names_the_number_of_presets() -> None:
    # the hover text is a whole text for the translators, so it names the number itself
    assert f"1 to {len(PRESETS)};" in BY_KEY["special_preset"].hover


def _marked_texts() -> set[str]:
    """Every text the code marks for translation, as xgettext reads it: the literal inside _(), N_() and ngettext()."""
    found: set[str] = set()
    for path in SOURCE.rglob("*.py"):
        for node in ast.walk(ast.parse(path.read_text(encoding="utf-8"))):
            if isinstance(node, ast.Call) and isinstance(node.func, ast.Name) and node.func.id in ("_", "N_", "ngettext"):
                found.update(argument.value for argument in node.args[:2] if isinstance(argument, ast.Constant) and isinstance(argument.value, str))
    return found


def _entries(path: Path) -> list[tuple[str, str, list[str]]]:
    """Every entry of a .pot or .po: (msgid, msgid_plural, the translations), with gettext's lines joined; the header left out."""
    entries: list[tuple[str, str, list[str]]] = []
    fields: dict[str, list[str]] = {}
    current: list[str] | None = None
    fuzzy = False

    def close() -> None:
        nonlocal fuzzy
        if "msgid" in fields and "".join(fields["msgid"]):
            translations = ["".join(value) for key, value in sorted(fields.items()) if key.startswith("msgstr")]
            entries.append(("".join(fields["msgid"]), "".join(fields.get("msgid_plural", [])), [] if fuzzy else translations))
        fields.clear()
        fuzzy = False

    for line in path.read_text(encoding="utf-8").splitlines() + [""]:
        if line.startswith("#,") and "fuzzy" in line:
            fuzzy = True
        elif line.startswith(("msgid ", "msgid_plural ", "msgstr")):
            key, value = line.split(" ", 1)
            if key == "msgid" and fields:
                close()
            current = fields.setdefault(key, [])
            current.append(ast.literal_eval(value))
        elif line.startswith('"') and current is not None:
            current.append(ast.literal_eval(line))
        elif not line.strip():
            if fields:
                close()
            current = None
    return entries


def test_the_template_holds_every_text_the_program_marks_for_translation() -> None:
    """OR-11, D-033: a translator works from the template, so a text missing from it stays in US English in every language. Run
    packaging/update_translations.sh after texts change."""
    template = {text for msgid, plural, _translations in _entries(TEMPLATE) for text in (msgid, plural) if text}
    missing = _marked_texts() - template
    assert not missing, sorted(missing)[:10]
    assert "Settings" in template


def test_no_text_of_the_program_is_fixed_when_its_module_loads() -> None:
    """OR-11, D-033: a text is looked up where it is used, so a change of language reaches it. A text constant is marked with N_ and
    kept in US English; nothing calls _ while a module loads (module level, class bodies)."""
    fixed: list[str] = []
    for path in sorted(SOURCE.rglob("*.py")):
        for statement in ast.parse(path.read_text(encoding="utf-8")).body:
            parts = statement.body if isinstance(statement, ast.ClassDef) else [statement]
            for part in parts:
                if isinstance(part, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef, ast.If)):
                    continue  # runs when called; an if at module level only chooses which functions there are
                for node in ast.walk(part):
                    if isinstance(node, ast.Call) and isinstance(node.func, ast.Name) and node.func.id in ("_", "ngettext"):
                        fixed.append(f"{path.relative_to(SOURCE)}:{node.lineno}")
    assert fixed == []


def test_no_shown_text_of_a_window_is_left_without_underscore() -> None:
    """OR-11, D-033: a word given straight to a part of a window (a label, a button, a hover text, a title, a message) comes through _,
    so it is in the template and changes with the language. A text without letters (a number, a mark) needs none."""
    bare: list[str] = []
    for path in sorted(found for found in (SOURCE / "ui").glob("*.py") if found.name not in SHARED_CODE):
        for node in ast.walk(ast.parse(path.read_text(encoding="utf-8"))):
            if not isinstance(node, ast.Call):
                continue
            name = node.func.attr if isinstance(node.func, ast.Attribute) else node.func.id if isinstance(node.func, ast.Name) else ""
            if name not in SHOWN_CALLS:
                continue
            for argument in node.args:
                if isinstance(argument, ast.Constant) and isinstance(argument.value, str) and re.search(r"[A-Za-z]{2}", argument.value):
                    bare.append(f"{path.name}:{node.lineno} {argument.value[:40]!r}")
                elif isinstance(argument, ast.JoinedStr):
                    words = "".join(part.value for part in argument.values if isinstance(part, ast.Constant) and isinstance(part.value, str))
                    if re.search(r"[A-Za-z]{2}", re.sub(r"<[^>]*>|\"[^\"]*\"", "", words)):  # a link's markup holds no words
                        bare.append(f"{path.name}:{node.lineno} f-string")
    assert bare == []


@pytest.mark.parametrize("code", TRANSLATED)
def test_every_translation_holds_every_text_with_the_same_fields(code: str) -> None:
    """D-033: every text of the template is translated in every language, no translation is left fuzzy, and each keeps the fields
    ({count}, {name}) and the line breaks of its US English, so nothing the program fills in is lost or garbled."""
    po = SOURCE / "translations" / f"{code}.po"
    translated = {msgid: (plural, translations) for msgid, plural, translations in _entries(po)}
    problems: list[str] = []
    for msgid, plural, _empty in _entries(TEMPLATE):
        found = translated.get(msgid)
        if found is None or not found[1] or not all(found[1]):
            problems.append(f"untranslated: {msgid[:50]!r}")
            continue
        wanted = sorted(set(FIELD.findall(msgid)) | set(FIELD.findall(plural)))
        for translation in found[1]:
            if sorted(set(FIELD.findall(translation))) != wanted and not (plural and set(FIELD.findall(translation)) <= set(wanted)):
                problems.append(f"fields differ: {msgid[:50]!r} -> {translation[:50]!r}")
            if translation.count("\n") != msgid.count("\n"):
                problems.append(f"line breaks differ: {msgid[:50]!r}")
    assert problems == [], problems[:10]
    with (SOURCE / "translations" / f"{code}.mo").open("rb") as file:  # compiled after its last change: it gives what the .po says
        compiled = gettext.GNUTranslations(file)
    stale = [msgid[:50] for msgid, (plural, translations) in translated.items() if not plural and translations
             and compiled.gettext(msgid) != translations[0]]
    assert stale == [], stale[:10]


def test_the_translations_go_into_every_installation_of_the_package() -> None:
    """D-033: the builds install the package before Nuitka packs it, so a translation not in the package data is missing from the
    .deb, the .rpm and the Windows setup, and that language silently gives US English."""
    package_data = tomllib.loads((SOURCE.parent.parent / "pyproject.toml").read_text(encoding="utf-8"))["tool"]["setuptools"]["package-data"]
    assert {"translations/*.mo", "translations/qt/*.qm"} <= set(package_data["chrono_thumbnails"])


@pytest.mark.parametrize(("names", "chosen"), [
    (["nl-NL", "nl"], "nl"), (["en-GB"], "en_GB"), (["en-AU"], "en_US"), (["en_US"], "en_US"), (["pt-BR"], "pt_PT"),
    (["nb-NO"], "nb"), (["ko-KR", "de-AT"], "de"), (["ko-KR"], "en_US"), ([], "en_US"), ([""], "en_US")])
def test_the_computers_language_gives_the_language_of_the_program_it_has(names: list[str], chosen: str) -> None:
    # APPLICATION-REQUIREMENTS 8.1.8: the computer's language when the program has it, else US English (D-037)
    assert language.matching(names) == chosen


def test_a_setting_not_stored_takes_the_default_language(monkeypatch: pytest.MonkeyPatch) -> None:
    from chrono_thumbnails.config.settings import load_settings

    monkeypatch.setattr(language, "_default", ["fr"])
    assert load_settings().program.values["language"] == "fr"


def test_the_language_list_has_the_language_in_use_first_then_the_others_alphabetically() -> None:
    # APPLICATION-REQUIREMENTS 8.1.3: sorted by their own names, the current language at the top (D-037)
    language.start("nl")
    try:
        names = [name for _code, name in language.listed_languages()]
    finally:
        language.start(language.DEFAULT_LANGUAGE)
    assert names[0] == "Nederlands"
    assert names[1:] == sorted(names[1:], key=str.casefold) and len(names) == len(language.LANGUAGES)
    assert names[1:4] == ["Dansk", "Deutsch", "English (United Kingdom)"]
