import threading
from pathlib import Path

from chrono_thumbnails.engine.orphans import delete_orphans, is_orphan, orphan_pictures

# --- Version ------------------------------------------------------------
__version__ = "test_orphans.py 0.0.69"

# --- Version history ----------------------------------------------------
# v0.0.69: A cancel stops the clean-up at once (D-026 item 10)
# v0.0.68: Initial: Delete orphan Screenlists in the Output Folder (D-026 item 10)


def test_a_sheet_whose_video_is_gone_is_an_orphan(tmp_path: Path) -> None:
    # D-026 item 10: only a video that is really gone, with its folder there
    video = tmp_path / "videos" / "clip.mp4"
    video.parent.mkdir()
    video.write_bytes(b"v")
    (video.parent / "other.mp4").write_bytes(b"v")  # the folder keeps holding videos, so it is no unmounted share
    sheet = tmp_path / "out" / "clip.mp4.jpg"
    sheet.parent.mkdir()
    sheet.write_bytes(b"s")
    assert not is_orphan(sheet, str(video))
    video.unlink()
    assert is_orphan(sheet, str(video))  # the folder is there, the video is not
    assert not is_orphan(sheet, "")  # a picture that holds no video is never touched
    assert not is_orphan(sheet, "https://example.com/v/clip.mp4")  # nor one of a web address
    assert not is_orphan(sheet, str(tmp_path / "share" / "clip.mp4"))  # the folder cannot be reached: the sheet stays
    empty = tmp_path / "mount"
    empty.mkdir()
    assert not is_orphan(sheet, str(empty / "clip.mp4"))  # an empty folder is a share that is not mounted: the sheet stays


def test_the_orphans_of_a_folder_are_deleted_and_the_rest_is_kept(tmp_path: Path) -> None:
    # D-026 item 10: the pictures of the output folder and its subfolders; other files are left alone
    out = tmp_path / "out"
    (out / "deeper").mkdir(parents=True)
    kept, gone, other, text = out / "kept.jpg", out / "deeper" / "gone.png", out / "nosource.jpg", out / "notes.txt"
    here = tmp_path / "videos"
    here.mkdir()
    (here / "kept.mp4").write_bytes(b"v")
    for path in (kept, gone, other, text):
        path.write_bytes(b"x")
    sources = {kept: str(here / "kept.mp4"), gone: str(here / "gone.mp4")}

    def read(path: Path) -> str:
        return sources.get(path, "")

    assert orphan_pictures(out, read) == [gone]
    deleted, problems = delete_orphans(out, read)
    assert (deleted, problems) == ([gone], [])
    assert kept.exists() and other.exists() and text.exists() and not gone.exists()


def test_a_cancel_stops_the_clean_up_at_once(tmp_path: Path) -> None:
    # D-026 item 10 (0.0.69): the walk and the deleting stop as soon as the person cancels
    out = tmp_path / "out"
    out.mkdir()
    for number in range(5):
        (out / f"{number}.jpg").write_bytes(b"x")
    gone = tmp_path / "videos"
    gone.mkdir()
    (gone / "kept.mp4").write_bytes(b"v")

    def read(path: Path) -> str:
        return str(gone / "missing.mp4")

    cancelled = threading.Event()
    cancelled.set()
    assert orphan_pictures(out, read, cancelled) == []
    assert delete_orphans(out, read, cancelled) == ([], [])
    assert sorted(path.name for path in out.iterdir()) == [f"{number}.jpg" for number in range(5)]
    deleted, problems = delete_orphans(out, read)  # without a cancel they all go
    assert len(deleted) == 5 and problems == []
