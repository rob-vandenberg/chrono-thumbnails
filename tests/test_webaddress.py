from datetime import datetime
from fractions import Fraction
from pathlib import Path

import pytest

from chrono_thumbnails.core.headertext import variable_values
from chrono_thumbnails.core.sheetname import (Naming, NamingRules, SheetNameError, combined_base, frame_base, sheet_base, sheet_folder,
                                              stand_in_path)
from chrono_thumbnails.core.videoinfo import VideoInfo
from chrono_thumbnails.core.webaddress import WebAddress, video_of, video_tag, web_address
from chrono_thumbnails.engine.tools import input_argument

# --- Version ------------------------------------------------------------
__version__ = "test_webaddress.py 0.0.63"

# --- Version history ----------------------------------------------------
# v0.0.63: Two addresses that differ only in their query string get sheets of their own names (D-027)
# v0.0.61: Initial: web addresses, the place of their sheets, the names of frame files and the combined picture (D-027)

STARTED = datetime(2026, 11, 13, 14, 5, 9)


@pytest.mark.parametrize("text", ["http://example.com/a.mp4", "HTTPS://example.com/a.mp4", "ftp://host/v/a.mkv", "rtsp://cam:554/live",
                                  "  https://example.com/a b.mp4  "])
def test_a_web_address_is_recognised_and_kept_as_given(text: str) -> None:
    # D-027: ffprobe and ffmpeg get the address exactly as given; only spaces around it are dropped
    address = web_address(text)
    assert address is not None and address == WebAddress(text.strip()) and input_argument(address) == text.strip()


@pytest.mark.parametrize("text", ["", "clip.mp4", "/videos/clip.mp4", "C:\\videos\\clip.mp4", "file:///videos/clip.mp4", "mailto:a@b.c",
                                  "smb://host/clip.mp4", "http://", "http://[broken/clip.mp4"])
def test_other_text_is_no_web_address(text: str) -> None:
    # OR-4: a broken address is no address, never a crash
    assert web_address(text) is None


def test_the_item_list_tells_a_web_address_from_a_path() -> None:
    assert video_of("https://example.com/a.mp4") == WebAddress("https://example.com/a.mp4")
    assert video_of("/videos/https:/a.mp4") == Path("/videos/https:/a.mp4")


def test_the_name_is_the_last_part_of_the_address_decoded_and_safe() -> None:
    # D-027: the sheet is named from the address's last part; a character no system allows in a name becomes "_"
    assert WebAddress("https://example.com/videos/my%20clip.mp4?token=1#t=5").name == "my clip.mp4"
    assert WebAddress("https://example.com/videos/a%3Ab%2Fc.mp4").name == "a_b_c.mp4"
    assert WebAddress("https://example.com/videos/").name == "videos"
    assert WebAddress("https://example.com").name == "example.com"
    assert WebAddress("https://example.com/%2E%2E").name == "video"
    assert WebAddress("https://example.com/v/clip.mp4").folder == "https://example.com/v"


def test_the_header_shows_the_address_folder_and_name() -> None:
    # D-020 with D-027: %folder% and %filename% of a web address
    info = VideoInfo(3.0, 0, 64, 36, Fraction(1), 0, 10.0, "h264", None, None, None, False)
    values = variable_values(WebAddress("https://example.com/v/my%20clip.mp4"), info)
    assert values["%folder%"] == "https://example.com/v" and values["%filename%"] == "my clip.mp4" and values["%filesize_mb%"] == ""


def test_the_sheet_of_a_web_address_goes_to_your_folder_or_the_last_folder(tmp_path: Path) -> None:
    # D-027 (full paths on every system: a Windows full path has a drive letter): Your folder when Output folder is on, else the folder chosen last for adding files; a file is its own place
    address = WebAddress("https://example.com/v/clip.mp4")
    rules = NamingRules()
    assert stand_in_path(address, rules, str(tmp_path / "last")) == tmp_path / "last" / "clip.mp4"
    assert sheet_folder(stand_in_path(address, rules, str(tmp_path / "last")), rules, STARTED) == Path(str(tmp_path / "last"))
    assert sheet_base(stand_in_path(address, rules, str(tmp_path / "last")), rules) == "clip.mp4"
    own = NamingRules(own_folder=str(tmp_path / "own"))
    assert sheet_folder(stand_in_path(address, own, ""), own, STARTED) == tmp_path / "own"
    assert stand_in_path(tmp_path / "v" / "clip.mp4", rules, "") == tmp_path / "v" / "clip.mp4"
    with pytest.raises(SheetNameError, match="neither is set"):
        stand_in_path(address, rules, " ")
    with pytest.raises(SheetNameError, match="no folder is chosen"):  # Output folder without a folder fails as for a file
        sheet_folder(stand_in_path(address, NamingRules(own_folder=""), ""), NamingRules(own_folder=""), STARTED)


def test_the_names_of_frame_files_and_the_combined_picture() -> None:
    # D-027: the sheet's name, the frame's number with as many digits as the last, the time with "-" for ":"
    assert frame_base("clip.mp4", 3, 12, None) == "clip.mp4 - frame 03"
    assert frame_base("clip.mp4 - 2", 1, 9, 3725.6) == "clip.mp4 - 2 - frame 1 - 01-02-05"
    assert combined_base(STARTED, 0, 1) == "Combined 2026-11-13 14-05-09"
    assert combined_base(STARTED, 2, 12) == "Combined 2026-11-13 14-05-09 - 02"


def test_addresses_that_differ_only_in_their_query_get_their_own_sheet_names(tmp_path: Path) -> None:
    # D-027 (0.0.63): get.php?id=1 and get.php?id=2 got the same sheet name; the mark is the SHA-1 of the whole address, the same in
    # every run, and stays with Remove video extension, Folder name + File name and the job's folder
    first, second = WebAddress("https://example.com/v/get.php?id=1"), WebAddress("https://example.com/v/get.php?id=2")
    assert first.tag == " - e98d23d1" and video_tag(first) == first.tag  # the first 8 hex digits of sha1(b"https://example.com/v/get.php?id=1")
    assert second.tag not in ("", first.tag)
    assert WebAddress("https://example.com/v/clip.mp4").tag == "" and video_tag(tmp_path / "clip.mp4") == ""  # no query: the plain name
    folder = str(tmp_path / "last")
    names = {sheet_base(stand_in_path(address, NamingRules(), folder), NamingRules(), address.tag) for address in (first, second)}
    assert names == {"get.php" + first.tag, "get.php" + second.tag}
    without = NamingRules(remove_extension=True, naming=Naming.FOLDER_AND_FILE, suffix="!")
    assert sheet_base(stand_in_path(first, without, folder), without, first.tag) == "last - get" + first.tag + "!"
    per_job = NamingRules(folder_per_job=True)
    assert sheet_folder(stand_in_path(first, per_job, folder), per_job, STARTED, first.tag) == Path(folder) / ("get" + first.tag)  # named as the video without its extension
