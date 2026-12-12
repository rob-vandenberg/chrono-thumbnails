"""The language every text of Chrono Thumbnails is shown in (D-033). Every text constant is kept in US English (N_) and goes through _
where it is used, so a change of language (start) shows in every text asked for from then on; the windows put the texts they already
show into the new language themselves (ui/languageswitch).

The translations are gettext files, which PoEdit edits: `translations/chrono-thumbnails.pot` holds every text of the program in US
English, the language the program is written in, and `translations/<code>.po` with its compiled `<code>.mo` is one language. US
English needs no file. A language that has no file, or whose file can't be read, gives US English, calmly (OR-4). Taken from Chrono
FTP 1.0.71 (Q220). Pure: no Qt here."""
import gettext
import re
import struct
from collections.abc import Callable, Mapping, Sequence
from dataclasses import dataclass
from pathlib import Path
from typing import override

# --- Version ------------------------------------------------------------
__version__ = "language.py 3.1.147"

# --- Version history ----------------------------------------------------
# v3.1.147: matching, the default language and listed_languages: the computer's language as the default, the list in use-first, then alphabetical (D-037)
# v3.0.132: Comments say why the language is one for the whole process (D-034)
# v2.0.121: Initial release, taken from Chrono FTP 1.0.71 (Q220, D-033); the program starts the chosen language itself


DEFAULT_LANGUAGE: str = "en_US"  # the language the program is written in: it needs no file
DOMAIN: str = "chrono-thumbnails"  # the name of the template, chrono-thumbnails.pot
COMPILED: str = ".mo"
TRANSLATIONS_FOLDER: Path = Path(__file__).resolve().parent.parent / "translations"  # inside the package: found from source and shipped
LANGUAGE_CODE: re.Pattern[str] = re.compile(r"[a-z]{2,3}(_[A-Za-z0-9]{2,8})?")  # nl, de, pt_BR: a code can never name a path

LANGUAGES: tuple[tuple[str, str], ...] = (  # every language of the program, in the order of the list in Settings, each named as it calls
    # itself, so these names are never translated (the owner, Q230; Chrono IP Scanner D-019)
    (DEFAULT_LANGUAGE, "English (United States)"), ("da", "Dansk"), ("de", "Deutsch"), ("en_GB", "English (United Kingdom)"),
    ("es", "Español"), ("fr", "Français"), ("it", "Italiano"), ("nl", "Nederlands"), ("nb", "Norsk bokmål"),
    ("pt_PT", "Português (Portugal)"), ("fi", "Suomi"), ("sv", "Svenska"), ("ja", "日本語"),
)

# The default language: the computer's language when the program has it, else US English; the program sets it at its start, from
# what the computer says (set_default_language), before it reads the settings (APPLICATION-REQUIREMENTS 8.1.8, D-037).
_default: list[str] = [DEFAULT_LANGUAGE]

# The one language of the whole process; only start() changes it.
_catalogue: gettext.NullTranslations | None = None
_in_use: str = DEFAULT_LANGUAGE


class Later:
    """A text put together from texts (a sum of texts, or a text with a field filled in by the program), made in the language in use
    each time it is asked for, with _ (D-033)."""

    def __init__(self, make: Callable[[], str]) -> None:
        self.make: Callable[[], str] = make

    @override
    def __str__(self) -> str:
        return self.make()


class Text(str):
    """A text that came from _ or ngettext, as it reads in the language in use, that knows where it came from: again() makes it from
    _ once more, in the language in use then. A window sets a text it got from _ again this way after a change of language, and
    never touches any other text (D-033). A text filled in with format() keeps that too, with its fields: a field that is a Text
    is made again, any other field (a name, a number) stays exactly as it was. A sum or an f-string of texts is a plain str."""

    make: Callable[[], str]

    def __new__(cls, shown: str, make: Callable[[], str]) -> "Text":
        text = super().__new__(cls, shown)
        text.make = make
        return text

    def again(self) -> "Text":
        """Made from _ once more, in the language in use now; it knows where it came from as well."""
        return Text(self.make(), self.make)

    @override
    def format(self, *args: object, **kwargs: object) -> "Text":
        source = self.make
        return Text(str.format(self, *args, **kwargs),
                    lambda: str.format(source(), *(_again(value) for value in args), **{name: _again(value) for name, value in kwargs.items()}))


def _again(value: object) -> object:
    return value.again() if isinstance(value, Text) else value


def _(text: str | Later) -> Text:
    """The text in the language in use. A text constant is kept in US English (N_) and goes through here where it is used, so it
    always comes in the language in use, also after the language changed (D-033)."""
    if isinstance(text, Later):
        return Text(text.make(), text.make)  # made whole again in the new language
    msgid = str(text)
    return Text(_loaded().gettext(msgid), lambda: _(msgid))


def translated[K](texts: Mapping[K, str]) -> dict[K, str]:
    """A table of texts kept in US English, in the language in use: for a list of choices made where it is shown (D-033)."""
    return {key: _(text) for key, text in texts.items()}


def N_(text: str) -> str:
    """Marks a text for the template and gives it back as it is: for a value that is also kept or compared (the name of a state), and
    is translated with _ where it is shown."""
    return text


def ngettext(one: str, many: str, count: int) -> Text:
    """The sentence that goes with count, in the chosen language: a language decides itself how many forms it has and which count takes
    which, so a sentence with a number is never "1 files"."""
    return Text(_loaded().ngettext(one, many, count), lambda: ngettext(one, many, count))


@dataclass(frozen=True)
class Plural:
    """A sentence with a number, kept as its US English form for one and for more; of(count) gives the form for that count in the chosen
    language. The forms name the number as a field ({count}), so a language with more forms than two gets the number in each."""

    one: str
    many: str

    def of(self, count: int) -> Text:
        return ngettext(self.one, self.many, count)


def matching(names: Sequence[str]) -> str:
    """The language of the program for the first of the computer's language names it has (nl-NL, en_GB, pt-BR): the very code, else
    the language alone (nl), else English as US English, else that language of another country (pt_PT for pt-BR); none gives US
    English (D-037)."""
    codes = [code for code, _name in LANGUAGES]
    for name in names:
        wanted = name.strip().replace("-", "_")
        alone = wanted.split("_")[0].lower()
        if not alone:
            continue
        found = (next((code for code in codes if code.lower() == wanted.lower()), None)
                 or next((code for code in codes if code == alone), None)
                 or (DEFAULT_LANGUAGE if alone == "en" else None)
                 or next((code for code in codes if code.split("_")[0] == alone), None))
        if found is not None:
            return found
    return DEFAULT_LANGUAGE


def set_default_language(code: str) -> None:
    _default[0] = code if code in dict(LANGUAGES) else DEFAULT_LANGUAGE


def default_language() -> str:
    return _default[0]


def listed_languages() -> tuple[tuple[str, str], ...]:
    """The languages as the Language list shows them: the one in use at the top, then the others in the alphabetical order of their
    own names (APPLICATION-REQUIREMENTS 8.1.3, D-037)."""
    using = in_use()
    others = sorted((pair for pair in LANGUAGES if pair[0] != using), key=lambda pair: pair[1].casefold())
    return (*(pair for pair in LANGUAGES if pair[0] == using), *others)


def in_use() -> str:
    """The code of the language the texts come out in: the chosen one when its translation loaded, else US English."""
    _loaded()
    return _in_use


def valid_code(code: object) -> bool:
    return isinstance(code, str) and LANGUAGE_CODE.fullmatch(code) is not None


def available(folder: Path | None = None) -> list[str]:
    """US English and every language there is a compiled translation for, in the order of their codes."""
    folder = TRANSLATIONS_FOLDER if folder is None else folder
    try:
        found = {path.stem for path in folder.glob("*" + COMPILED) if valid_code(path.stem)}
    except OSError:
        found = set[str]()
    return [DEFAULT_LANGUAGE, *sorted(found - {DEFAULT_LANGUAGE})]


def load(code: str, folder: Path | None = None) -> gettext.NullTranslations | None:
    """The translation of one language, or None when it has no file or its file can't be read: that language then gives US English."""
    folder = TRANSLATIONS_FOLDER if folder is None else folder
    if code == DEFAULT_LANGUAGE or not valid_code(code):
        return None
    try:
        with (folder / (code + COMPILED)).open("rb") as file:
            return gettext.GNUTranslations(file)
    except (OSError, ValueError, struct.error, IndexError, UnicodeError):  # missing, not a translation, cut short or garbled
        return None


def start(code: str = DEFAULT_LANGUAGE, folder: Path | None = None) -> str:
    """Loads this language and returns the code in use. The program calls it with the chosen language before its first window; until
    then every text is US English. A test calls it again to try a language of its own."""
    global _catalogue, _in_use
    wanted = code
    translation = load(wanted, folder)
    _catalogue = translation if translation is not None else gettext.NullTranslations()
    _in_use = wanted if translation is not None else DEFAULT_LANGUAGE
    return _in_use


def _loaded() -> gettext.NullTranslations:
    if _catalogue is None:
        start()
    assert _catalogue is not None
    return _catalogue
