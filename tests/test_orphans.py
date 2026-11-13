import threading
from pathlib import Path

from chrono_thumbnails.engine.jobs import RunSignal
from chrono_thumbnails.engine.orphans import delete_orphans, is_orphan, orphan_pictures

# --- Version ------------------------------------------------------------
__version__ = "test_orphans.py 1.0.73"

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


def test_the_scan_waits_while_the_run_is_held(tmp_path: Path) -> None:
    # D-018 item 15: Stop holds the orphan scan where it stands, also halfway through the pictures
    videos = tmp_path / "videos"
    videos.mkdir()
    (videos / "still_here.mp4").write_bytes(b"v")  # the folder holds videos, so it is no share that is not mounted
    sheets = tmp_path / "out"
    sheets.mkdir()
    for number in range(40):
        (sheets / f"sheet_{number:03}.jpg").write_bytes(b"x")
    signal = RunSignal()
    seen: list[Path] = []

    def source_of(path: Path) -> str:
        seen.append(path)
        if len(seen) == 3:
            signal.hold()  # the person presses Stop while the pictures are being walked
        return str(videos / "gone.mp4")

    found: list[list[Path]] = []
    scan = threading.Thread(target=lambda: found.append(orphan_pictures(sheets, source_of, signal)))
    scan.start()
    try:
        while len(seen) < 3 and scan.is_alive():
            threading.Event().wait(0.02)
        threading.Event().wait(0.5)
        assert len(seen) == 3 and not found  # the scan stands still between the pictures
    finally:
        signal.go()
        scan.join(20)
    assert not scan.is_alive() and found and len(found[0]) == 40  # it goes on and finds every picture whose video is gone


def test_the_deleting_waits_while_the_run_is_held(tmp_path: Path) -> None:
    # D-018 item 15: the deleting of the orphans is held too
    videos = tmp_path / "videos"
    videos.mkdir()
    (videos / "still_here.mp4").write_bytes(b"v")
    sheets = tmp_path / "out"
    sheets.mkdir()
    for number in range(20):
        (sheets / f"sheet_{number:03}.jpg").write_bytes(b"x")
    signal = RunSignal()
    seen: list[Path] = []

    def source_of(path: Path) -> str:
        seen.append(path)
        if len(seen) == 20:  # every picture has been looked at: the deleting is about to begin
            signal.hold()  # the person presses Stop
        return str(videos / "gone.mp4")

    done: list[tuple[list[Path], list[str]]] = []
    work = threading.Thread(target=lambda: done.append(delete_orphans(sheets, source_of, signal)))
    work.start()
    try:
        while len(seen) < 20 and work.is_alive():
            threading.Event().wait(0.02)
        threading.Event().wait(0.5)
        assert not done and len(list(sheets.iterdir())) > 0  # the deleting stands still while the run is held
    finally:
        signal.go()
        work.join(20)
    assert not work.is_alive() and done and len(done[0][0]) == 20 and not list(sheets.iterdir())
