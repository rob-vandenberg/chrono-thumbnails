"""The audit findings a person sees (changelist 3.0.130, step 2, D-034): every message in Dutch as a whole Dutch sentence naming the
field as the screen does, plain reasons instead of Python's error names, profile names by the Windows rules on Windows, no silent
fallback to another choice, a folder that cannot be read named, and a path with a typographic quote kept whole for PowerShell."""
import errno
import sys
from collections.abc import Iterator
from dataclasses import replace
from pathlib import Path

import pytest

from chrono_thumbnails.config.fields import TIMEOUTS
from chrono_thumbnails.config.profile import load_profile, reason_of, valid_name, windows_name_problem
from chrono_thumbnails.core import language
from chrono_thumbnails.core.autogrid import GridError, automatic_grid
from chrono_thumbnails.core.combine import pack_size
from chrono_thumbnails.core.headertext import VARIABLES
from chrono_thumbnails.core.language import _
from chrono_thumbnails.core.positions import Cut, CutUnit, frame_span
from chrono_thumbnails.core.simplegrid import simple_grid
from chrono_thumbnails.core.timeline import Density, Part, TimelineRules, timeline_positions
from chrono_thumbnails.engine import blockvalues, updates
from chrono_thumbnails.engine.orphans import delete_orphans
from tests.test_autogrid import RULES, WIDE
from tests.test_simplegrid import AUTO, SHEET

# --- Version ------------------------------------------------------------
__version__ = "test_audit_seen.py 3.0.131"

# --- Version history ----------------------------------------------------
# v3.0.131: Initial (D-034)

ENGLISH_PIECES = ("seconds", "percent", "the intro", "the outro", "a cut", "Tile Width", "the fewest rows", "Error")


@pytest.fixture
def dutch() -> Iterator[None]:
    """The program's own Dutch, as a Dutch person runs it; US English again afterwards."""
    assert language.start("nl") == "nl"
    yield
    language.start(language.DEFAULT_LANGUAGE)


def message_of(error: pytest.ExceptionInfo[Exception]) -> str:
    text = str(error.value)
    assert not any(piece in text for piece in ENGLISH_PIECES), text
    return text


def test_todays_date_in_the_legend_is_dutch(dutch: None) -> None:
    assert _(dict(VARIABLES)["%date%"]) == "Datum van vandaag"


def test_a_cut_out_of_range_names_its_field_in_one_dutch_sentence(dutch: None) -> None:
    with pytest.raises(ValueError) as error:
        frame_span(100, 1, Cut(150, CutUnit.PERCENT))
    assert message_of(error) == f"{_('Skip the first, %')} moet van 0 tot 100 zijn, niet 150"
    with pytest.raises(ValueError) as error:
        frame_span(100, 1, Cut(0), Cut(-2))
    assert message_of(error) == f"{_('Skip the last, seconds')} moet 0 of meer zijn, niet -2"


def test_an_intro_names_its_field_in_one_dutch_sentence(dutch: None) -> None:
    rules = TimelineRules(intro=Part(Cut(10), Density.OFTENER, oftener=0))
    with pytest.raises(ValueError) as error:
        timeline_positions(100, 1, 10, rules)
    assert message_of(error) == f"{_('Intro, denser')} moet boven 0 liggen, niet 0"
    with pytest.raises(ValueError) as error:
        timeline_positions(100, 1, 10, TimelineRules(randomize_percent=-1))
    assert message_of(error) == f"{_('Move each frame, %')} moet 0 of meer zijn, niet -1"


def test_the_grids_name_their_fields_as_the_screen_does(dutch: None) -> None:
    with pytest.raises(GridError) as error:
        simple_grid(1920, 1080, replace(AUTO, tile_width=0), SHEET)
    assert message_of(error) == f"{_('Tile width')} moet minstens 1 zijn"
    with pytest.raises(GridError) as error:
        automatic_grid(600, WIDE, replace(RULES, fewest_rows_square=4, most_rows_square=2))
    assert message_of(error) == f"{_('Most rows for a square video')} moet minstens {_('Fewest rows for a square video')} zijn"


def test_sheets_per_picture_takes_the_word_for_all_of_the_language_in_use(dutch: None) -> None:
    assert pack_size("Alle") is None and pack_size("alle ") is None and pack_size("All") is None  # the stored word still counts
    with pytest.raises(ValueError) as error:
        pack_size("veel")
    assert "Alle" in str(error.value)


def test_a_profile_that_cannot_be_read_says_why_in_plain_dutch(dutch: None) -> None:
    loaded = load_profile("Not there")
    assert loaded.problems == ["Not there: het profiel kon niet worden gelezen (het bestand is er niet); elke waarde staat op zijn standaard"]
    assert "Error" not in loaded.problems[0]


@pytest.mark.parametrize(("error", "reason"), [(FileNotFoundError(errno.ENOENT, "x"), "het bestand is er niet"),
                                               (PermissionError(errno.EACCES, "x"), "daarvoor is geen toestemming"),
                                               (IsADirectoryError(errno.EISDIR, "x"), "het is een map, geen bestand"),
                                               (UnicodeDecodeError("utf-8", b"\xff", 0, 1, "x"), "het is geen tekstbestand"),
                                               (OSError(errno.ENOSPC, "No space left on device"), "de schijf is vol")])
def test_a_reason_is_plain_words_never_the_name_of_an_error(dutch: None, error: BaseException, reason: str) -> None:
    assert reason_of(error) == reason


def test_on_windows_a_profile_name_follows_the_windows_rules(dutch: None, monkeypatch: pytest.MonkeyPatch) -> None:
    # part 1 #5: "a:b" wrote an alternate data stream or failed on saving
    assert valid_name("a:b") and windows_name_problem("a:b") is None  # Linux allows it
    monkeypatch.setattr(sys, "platform", "win32")
    for name in ("a:b", "a\\b", "name.", "CON", "nul.txt"):
        assert not valid_name(name)
    problem = windows_name_problem("a:b")
    assert problem is not None and problem.startswith('De profielnaam "a:b"')
    assert valid_name("Holiday 2026")


@pytest.mark.skipif(sys.platform == "win32", reason="a folder without read permission, the Linux way")
def test_a_folder_the_orphan_scan_cannot_read_is_named(tmp_path: Path) -> None:
    # part 2 #2: a skipped folder looked checked
    locked = tmp_path / "locked"
    locked.mkdir()
    locked.chmod(0)
    try:
        deleted, problems = delete_orphans(tmp_path, lambda path: "")
    finally:
        locked.chmod(0o755)
    assert deleted == [] and len(problems) == 1 and str(locked) in problems[0]


def test_a_stored_choice_is_looked_up_never_replaced_by_another() -> None:
    # part 2 #3 and #4: the values were checked where the settings were read; a table that lacks one is a fault that shows
    assert blockvalues._place_of("180", TIMEOUTS) == 6
    with pytest.raises(ValueError):
        blockvalues._place_of("181", TIMEOUTS)
    assert not updates.due("off", 1e9, updates.UpdateState(0.0, ""))
    with pytest.raises(KeyError):
        updates.due("hourly", 1e9, updates.UpdateState(0.0, ""))


@pytest.mark.parametrize(("path", "quoted"), [("C:\\Users\\O\u2019Brien\\x.exe", "'C:\\Users\\O\u2019\u2019Brien\\x.exe'"),
                                              ("it's", "'it''s'"), ("a\u2018b\u201ac\u201bd", "'a\u2018\u2018b\u201a\u201ac\u201b\u201bd'")])
def test_every_quote_powershell_knows_is_doubled(path: str, quoted: str) -> None:
    # part 2 #1, checked by hand on the Windows twin: PowerShell reads each of these back as the path itself
    assert updates.powershell_quoted(path) == quoted
