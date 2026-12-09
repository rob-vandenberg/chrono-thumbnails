"""What the audit found fragile below the windows (D-034, step 3)."""

import threading
from pathlib import Path

import pytest

from chrono_thumbnails.config.profile import SETTINGS_FOLDER_NAME, config_folder
from chrono_thumbnails.engine import factoryreset
from chrono_thumbnails.engine.jobs import Cancelled, run_jobs

# --- Version ------------------------------------------------------------
__version__ = "test_audit_fragile.py 3.0.132"

# --- Version history ----------------------------------------------------
# v3.0.132: Initial (D-034)


def test_a_job_whose_reason_is_the_word_cancelled_is_not_a_cancelled_job(tmp_path: Path) -> None:
    # part 2, identity and state: a cancel was the word "cancelled" in the reason
    def work(path: Path, cancelled: threading.Event) -> None:
        if path.name == "a":
            raise Cancelled()
        raise ValueError("cancelled")

    results = sorted((result.path.name, result.cancelled, result.error) for result in
                     run_jobs([tmp_path / "a", tmp_path / "b"], work, 1, threading.Event()))
    assert results == [("a", True, None), ("b", False, "cancelled")]


def test_factory_reset_deletes_only_the_folder_the_settings_are_kept_in() -> None:
    # part 2, one source of truth: the folder name was written in two places
    assert factoryreset.FOLDER_NAME == SETTINGS_FOLDER_NAME == config_folder().name


def test_every_choice_the_program_decides_on_has_the_values_of_its_kind_in_core() -> None:
    # part 1, identity and state (OR-2: every value is a field): a choice and the kind core builds from it must list the same values
    from chrono_thumbnails.config.fields import (BY_KEY, CORNER_SIDES, CORNERS, TILE_FIT_SHEET, TILE_FIXED, TILE_FORCE_16_9, TILE_ORIGINAL,
                                                 TILE_VIDEO_SHAPE)
    from chrono_thumbnails.core.positions import CutUnit
    from chrono_thumbnails.core.sheetshape import Corners
    from chrono_thumbnails.core.timeline import Density, Flow

    def values(key: str) -> set[str]:
        return {value for value, _words in BY_KEY[key].choices}

    assert values("timeline_flow") == {flow.value for flow in Flow}
    assert values("intro_density") == values("outro_density") == {density.value for density in Density}
    assert values("cut_start_unit") == values("intro_unit") == {unit.value for unit in CutUnit}
    assert values("tile_height") == {TILE_VIDEO_SHAPE, TILE_ORIGINAL, TILE_FIT_SHEET, TILE_FORCE_16_9, TILE_FIXED}
    assert {value for value, _words in CORNERS} == set(CORNER_SIDES) <= {corner.value for corner in Corners}


def test_every_rule_names_a_field_and_an_answer_that_exist() -> None:
    # part 1 and part 4, errors: a rule with a mistyped key was skipped without a word
    from chrono_thumbnails.config.applies import OPTION_RULES, RULES
    from chrono_thumbnails.config.fields import BY_KEY

    assert set(RULES) <= set(BY_KEY)
    for key, answer in OPTION_RULES:
        assert answer in {value for value, _words in BY_KEY[key].choices}, (key, answer)


def test_the_hovers_say_the_numbers_the_code_uses() -> None:
    # part 1, one source of truth: a number in a hover text is a copy of the code's
    from chrono_thumbnails.config.fields import BY_KEY
    from chrono_thumbnails.core.specialgrid import EMPTY_CELL, LAYOUT_HELP, ROW_BREAK, SMALL_TILE
    from chrono_thumbnails.engine.tools import TIME_LIMIT_SECONDS

    assert f"its own limit of {TIME_LIMIT_SECONDS:g} seconds" in BY_KEY["sheet_timeout"].hover
    assert f"{SMALL_TILE} is a small tile, {EMPTY_CELL} an empty cell" in LAYOUT_HELP and f"{ROW_BREAK} also ends a row" in LAYOUT_HELP


def test_a_value_of_the_wrong_kind_is_a_fault_of_the_program_not_a_default() -> None:
    # part 1, errors: a wrong kind gave the field's default without a word
    from chrono_thumbnails.config.profile import Profile
    from chrono_thumbnails.core import dotnetformat, sheetblock

    profile = Profile("A")
    profile.values["margin"] = "wide"
    with pytest.raises(TypeError):
        profile.whole("margin")
    with pytest.raises(TypeError):
        dotnetformat._at_the_edge("<i", "wide")
    with pytest.raises(ValueError):
        sheetblock._bean("SettingsBean", sheetblock.SETTINGS_BEAN, {"no such field": 1})


def test_a_video_stream_without_its_number_is_unreadable_not_stream_0() -> None:
    # part 1, errors: the stream ffmpeg is told to take was guessed as 0
    from chrono_thumbnails.core.videoinfo import VideoInfoError, parse_ffprobe_json

    with pytest.raises(VideoInfoError):
        parse_ffprobe_json('{"streams": [{"codec_type": "video", "codec_name": "h264", "width": 640, "height": 360}], "format": {"duration": "10"}}')


def test_a_fault_of_the_program_in_a_job_is_printed_with_its_cause(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    # part 2, errors: the traceback was lost; the person still sees the same line
    def work(path: Path, cancelled: threading.Event) -> None:
        raise KeyError("no such field")

    results = list(run_jobs([tmp_path / "a"], work, 1, threading.Event()))
    assert results[0].error == "'no such field'" and "Traceback" in capsys.readouterr().err


def test_a_settings_file_that_cannot_be_put_in_place_leaves_nothing_behind(monkeypatch: pytest.MonkeyPatch) -> None:
    # part 1, resources: the temporary file stayed when the write failed (a full disk)
    import os

    from chrono_thumbnails.config.settings import Settings, save_settings, settings_file

    def full(*arguments: object) -> None:
        raise OSError(28, "No space left on device")

    monkeypatch.setattr(os, "replace", full)
    with pytest.raises(OSError):
        save_settings(Settings())
    assert [path.name for path in settings_file().parent.iterdir() if path.name.startswith(".")] == []
