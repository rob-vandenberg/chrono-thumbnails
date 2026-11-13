from pathlib import Path

from chrono_thumbnails.core.videonames import DEFAULT_EXTENSIONS, KNOWN_EXTENSIONS, chosen_extensions, extension_of, extensions_text
from chrono_thumbnails.engine.filelist import collect_videos, is_video_name

# --- Version ------------------------------------------------------------
__version__ = "test_videonames.py 0.0.68"

# --- Version history ----------------------------------------------------
# v0.0.68: Initial: the extensions of the Video Extensions window (D-017)


def test_the_extensions_of_the_window_decide_what_counts_as_a_video() -> None:
    # D-017: the ticked extensions, in small letters and with their dot
    assert chosen_extensions(".mp4 .mkv") == frozenset({".mp4", ".mkv"})
    assert chosen_extensions("MP4 mkv") == frozenset({".mp4", ".mkv"})  # typed without dots or in capitals
    assert chosen_extensions(".mp4 .doc") == frozenset({".mp4"})  # one the program does not know is left out
    assert chosen_extensions("") == frozenset(KNOWN_EXTENSIONS)  # nothing ticked: the program's own list, never none
    assert chosen_extensions(".doc") == frozenset(KNOWN_EXTENSIONS)
    assert chosen_extensions(DEFAULT_EXTENSIONS) == frozenset(KNOWN_EXTENSIONS)
    assert extensions_text(frozenset({".mkv", ".avi"})) == ".avi .mkv"
    assert extension_of("clip.MP4") == ".mp4" and extension_of("clip") == "" and extension_of(".hidden") == ""


def test_adding_videos_takes_only_the_ticked_extensions(tmp_path: Path) -> None:
    # D-017: Add Folders, Add Files and a drop all ask the same list
    for name in ("one.mp4", "two.mkv", "three.avi", "notes.txt"):
        (tmp_path / name).write_bytes(b"x")
    picked = chosen_extensions(".mp4 .mkv")
    assert is_video_name(tmp_path / "one.mp4", picked) and not is_video_name(tmp_path / "three.avi", picked)
    found = collect_videos([], [tmp_path], include_subfolders=False, extensions=picked)
    assert [path.name for path in found.videos] == ["one.mp4", "two.mkv"]
    everything = collect_videos([], [tmp_path], include_subfolders=False)
    assert [path.name for path in everything.videos] == ["one.mp4", "three.avi", "two.mkv"]
