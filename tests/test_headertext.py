from datetime import date
import os
import dataclasses
from pathlib import Path

from chrono_thumbnails.core.headertext import DEFAULT_TEMPLATE, VARIABLES, filled_lines, variable_values
from chrono_thumbnails.core.videoinfo import parse_ffprobe_json
from chrono_thumbnails.core.webaddress import WebAddress

# --- Version ------------------------------------------------------------
__version__ = "test_headertext.py 3.0.132"

# --- Version history ----------------------------------------------------
# v3.0.132: The sample streams carry their index, as ffprobe gives it (D-034)
# v0.0.70: The four variables of the reference program that we lacked (D-020)
# v0.0.59: Separate thousands by spaces (D-025)
# v0.0.20: Initial: the header text and its variables (D-020)

BARE = parse_ffprobe_json('{"streams": [{"index": 0, "codec_type": "video", "codec_name": "hevc", "width": 640, "height": 360}], "format": {"duration": "61"}}')


def test_the_four_variables_of_the_reference_program(tmp_path: Path) -> None:
    # D-020 (0.0.70): the audio languages, the full path, today's date and the date the file was last written
    video = tmp_path / "clip.mp4"
    video.write_bytes(b"v")
    os.utime(video, (1_600_000_000, 1_600_000_000))
    info = dataclasses.replace(BARE, audio_languages=("eng", "nld"))
    values = variable_values(video, info, today=date(2026, 11, 13))
    assert values["%audiolanguages%"] == "eng, nld"
    assert values["%path%"] == str(video.resolve())
    assert values["%date%"] == "2026-11-13"
    assert values["%filedate%"] == date.fromtimestamp(1_600_000_000).isoformat()
    plain = variable_values(video, BARE, today=date(2026, 11, 13))
    assert plain["%audiolanguages%"] == ""  # a video without languages shows nothing
    address = WebAddress("https://example.com/v/clip.mp4")
    web = variable_values(address, BARE, today=date(2026, 11, 13))
    assert web["%path%"] == str(address) and web["%filedate%"] == ""  # a web address has no file date


def test_a_detail_the_file_does_not_hold_is_an_empty_text() -> None:
    # OR-4: a file without size, frame rate or bitrate still gets its header
    values = variable_values(Path("/v/a.mkv"), BARE)
    assert set(values) == {variable for variable, _ in VARIABLES}
    assert [values[key] for key in ("%filesize_gb%", "%filesize_mb%", "%filesize_b%", "%fps%", "%bitrate%")] == [""] * 5
    assert (values["%duration%"], values["%audiotech%"], values["%videotech%"]) == ("00:01:01", "none", "hevc")


def test_a_file_name_that_holds_a_variable_stays_as_it_is() -> None:
    # D-020: the variables are replaced in one pass, so a video's own name is never read as a variable
    values = variable_values(Path("/v/%duration%.mkv"), BARE)
    assert filled_lines(DEFAULT_TEMPLATE, values)[0] == "File Name  : %duration%.mkv"


def test_every_kind_of_line_end_makes_a_line_and_blank_lines_at_the_end_are_dropped() -> None:
    # D-020: every line of the text is a line of the header, empty lines inside it too
    assert filled_lines("a\r\nb\rc\n\nd\n \n\n", {}) == ["a", "b", "c", "", "d"]
    assert filled_lines("", {}) == []


def test_thousands_are_separated_by_spaces_only_when_asked() -> None:
    # D-025: Separate thousands by spaces (2 324 MB vs 2324 MB), for the file size in bytes, MB and GB
    big = parse_ffprobe_json('{"streams": [{"index": 0, "codec_type": "video", "codec_name": "h264", "width": 640, "height": 360}], '
                             '"format": {"duration": "61", "size": "2436890624000"}}')
    keys = ("%filesize_gb%", "%filesize_mb%", "%filesize_b%")
    assert [variable_values(Path("/v/a.mkv"), big, True)[key] for key in keys] == ["2 269.53 GB", "2 324 000 MB", "2 436 890 624 000 bytes"]
    assert [variable_values(Path("/v/a.mkv"), big)[key] for key in keys] == ["2269.53 GB", "2324000 MB", "2436890624000 bytes"]
