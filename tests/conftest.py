import _thread
import faulthandler
import functools
import os
import signal
import subprocess
import sys
import threading
from collections.abc import Generator
from dataclasses import dataclass
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from types import FrameType
from typing import override

import pytest

# Qt runs without a screen in the tests; set before anything creates the application object.
# One screen of 1920 x 1080, so large UI scalings are not clamped by the screen (APPLICATION-REQUIREMENTS 10.8 #19, D-037). The
# path is given relative to the folder the tests run in, as Qt cuts the platform's options at every colon, and a Windows path has one.
SCREEN_FILE = Path(__file__).resolve().parent / "data" / "offscreen-screen.json"
os.environ.setdefault("QT_QPA_PLATFORM", "offscreen:configfile=" + os.path.relpath(SCREEN_FILE).replace(os.sep, "/"))
if sys.platform == "win32":  # Qt without a screen looks for fonts only in its own folder, which Windows lacks: no font at all
    os.environ.setdefault("QT_QPA_FONTDIR", os.path.join(os.environ.get("WINDIR", r"C:\Windows"), "Fonts"))

# --- Version ------------------------------------------------------------
__version__ = "conftest.py 3.1.147"

# --- Version history ----------------------------------------------------
# v3.1.147: The offscreen screen is 1920 x 1080 (D-037)
# v3.1.146: A question made by choose that no test answers fails the test instead of waiting for ever (D-037)
# v3.0.138: The window tests use the program's own font, Noto Sans at 10 points (the owner)
# v3.0.134: The window tests keep every list and menu inside its window, as the program does from its start (the owner)
# v3.0.133: --language runs the window tests with the program in that language; english_words marks a test of the US English words (D-034)
# v0.0.61: The test videos served over http on 127.0.0.1, for videos by web address; no test reaches the network (D-027)
# v0.0.37: The 20 s limit of a test holds on Windows too; a test stuck inside Qt there ends the run, showing where it waits
# v0.0.35: The test folders as the program sees them: on Windows the temporary folder may differ in case from the real one;
#          on Windows Qt without a screen gets the Windows fonts
# v0.0.4: The project is called Chrono Thumbnails
# v0.0.3: Qt without a screen; every test has a settings folder of its own, never the real one
# v0.0.2: Videos at 30 and 29.97 frames per second, and one whose sound runs longer than its picture
# v0.0.1: Initial: no test may take longer than 20 seconds (AGENTS.md 4.4.4); small test videos made by ffmpeg once per run

TEST_TIME_LIMIT_SECONDS: int = 20  # no test should ever need longer; a test may never hang
HARD_STOP_EXTRA_SECONDS: int = 20  # Windows: a test that does not stop at its limit ends the run this much later


class TestTookTooLong(Exception):  # noqa: N818 - the name says what happened
    pass


def _too_long(signum: int, frame: FrameType | None) -> None:
    raise TestTookTooLong(f"the test took longer than {TEST_TIME_LIMIT_SECONDS} s")


def _stop_the_run() -> None:
    """Windows only: a test waiting inside Qt, such as a dialog nobody answers, never sees the signal; the run then ends here, with
    where every thread waits, instead of hanging."""
    print(f"\nThe test still runs {HARD_STOP_EXTRA_SECONDS} s after its limit: the run is stopped. Where every thread waits:",
          file=sys.stderr, flush=True)
    faulthandler.dump_traceback(all_threads=True)
    os._exit(1)


@pytest.hookimpl(hookwrapper=True)
def pytest_runtest_protocol(item: pytest.Item, nextitem: pytest.Item | None) -> Generator[None]:
    """Every test, its setup and its clean-up together, within the limit."""
    if sys.platform == "win32":  # Windows has no alarm: a timer thread raises the same error in the test through a signal
        earlier = signal.signal(signal.SIGBREAK, _too_long)
        timers = [threading.Timer(TEST_TIME_LIMIT_SECONDS, _thread.interrupt_main, kwargs={"signum": signal.SIGBREAK}),
                  threading.Timer(TEST_TIME_LIMIT_SECONDS + HARD_STOP_EXTRA_SECONDS, _stop_the_run)]
        for timer in timers:
            timer.daemon = True
            timer.start()
        try:
            yield
        finally:
            for timer in timers:
                timer.cancel()
            signal.signal(signal.SIGBREAK, earlier)
    else:
        earlier = signal.signal(signal.SIGALRM, _too_long)
        signal.setitimer(signal.ITIMER_REAL, TEST_TIME_LIMIT_SECONDS)
        try:
            yield
        finally:
            signal.setitimer(signal.ITIMER_REAL, 0)
            signal.signal(signal.SIGALRM, earlier)


@dataclass(frozen=True)
class VideoSamples:
    folder: Path
    plain: Path  # 64 x 36, 3 seconds, 10 frames per second, no rotation
    rotated: dict[int, Path]  # the same video with a rotation stored in the file, by the degrees given to ffmpeg's -display_rotation
    with_cover: Path  # the plain video with a cover picture as a second video stream (an mp4 file always puts the cover after the video)
    broken: Path  # the first 600 bytes of the plain video
    not_a_video: Path  # text with a video extension
    by_rate: dict[str, Path]  # 2 seconds at frame rates that are no exact binary fraction: "30" and "30000/1001"
    long_sound: Path  # 2 seconds of video with 5 seconds of sound


def ffmpeg(*arguments: str) -> None:
    subprocess.run(["ffmpeg", "-v", "error", "-nostdin", "-y", *arguments], check=True, capture_output=True)


@pytest.fixture(scope="session")
def test_videos(tmp_path_factory: pytest.TempPathFactory) -> VideoSamples:
    folder = tmp_path_factory.mktemp("videos").resolve()  # as the program sees it (it resolves every path it adds)
    plain = folder / "plain.mp4"
    ffmpeg("-f", "lavfi", "-i", "testsrc=size=64x36:rate=10:duration=3", "-pix_fmt", "yuv420p", str(plain))
    rotated: dict[int, Path] = {}
    for degrees in (90, 180, 270):
        rotated[degrees] = folder / f"rotated{degrees}.mp4"
        ffmpeg("-display_rotation", str(degrees), "-i", str(plain), "-c", "copy", str(rotated[degrees]))
    cover_picture = folder / "cover.png"
    ffmpeg("-f", "lavfi", "-i", "color=red:size=20x20", "-frames:v", "1", str(cover_picture))
    with_cover = folder / "with_cover.mp4"
    ffmpeg("-i", str(cover_picture), "-i", str(plain), "-map", "0", "-map", "1", "-c", "copy", "-disposition:0", "attached_pic", str(with_cover))
    broken = folder / "broken.mp4"
    broken.write_bytes(plain.read_bytes()[:600])
    not_a_video = folder / "notes.mp4"
    not_a_video.write_text("this is not a video\n")
    by_rate: dict[str, Path] = {}
    for rate in ("30", "30000/1001"):
        by_rate[rate] = folder / f"rate{rate.replace('/', '_')}.mp4"
        ffmpeg("-f", "lavfi", "-i", f"testsrc=size=64x36:rate={rate}:duration=2", "-pix_fmt", "yuv420p", str(by_rate[rate]))
    long_sound = folder / "long_sound.mp4"
    ffmpeg("-f", "lavfi", "-i", "testsrc=size=64x36:rate=10:duration=2", "-f", "lavfi", "-i", "sine=duration=5", "-pix_fmt", "yuv420p", "-c:a", "aac", str(long_sound))
    return VideoSamples(folder, plain, rotated, with_cover, broken, not_a_video, by_rate, long_sound)


class QuietHandler(SimpleHTTPRequestHandler):
    """Serves the files of one folder without a line per request."""

    @override
    def log_message(self, format: str, *args: object) -> None:  # noqa: A002 - the name of the method it replaces
        pass


@pytest.fixture(scope="session")
def web_videos(test_videos: VideoSamples) -> Generator[str]:
    """The address of the test videos' folder on a web server of this computer only (127.0.0.1): http://127.0.0.1:port/."""
    server = ThreadingHTTPServer(("127.0.0.1", 0), functools.partial(QuietHandler, directory=str(test_videos.folder)))
    thread = threading.Thread(target=server.serve_forever, name="test-web-server", daemon=True)
    thread.start()
    try:
        yield f"http://127.0.0.1:{server.server_address[1]}/"
    finally:
        server.shutdown()
        server.server_close()


@pytest.fixture
def tmp_path(tmp_path: Path) -> Path:
    """The test's own folder as the program sees it: the program resolves every path it adds, and on Windows the temporary folder's
    path may differ in case from the real one."""
    return tmp_path.resolve()


@pytest.fixture(autouse=True)
def settings_folder_of_the_test(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> Path:
    """No test reads or writes the real settings and profiles of Chrono Thumbnails."""
    folder = tmp_path / "config"
    monkeypatch.setenv("XDG_CONFIG_HOME", str(folder))
    return folder


def pytest_addoption(parser: pytest.Parser) -> None:
    parser.addoption("--language", default=None, help="run the window tests with the program in this language, e.g. nl (D-034)")


@pytest.fixture(autouse=True)
def language_of_the_run(request: pytest.FixtureRequest) -> Generator[None]:
    """With --language nl every window test runs with the program in Dutch, as a person sees it: code that decides by a shown text
    then fails here, as the Settings sidebar did in 2.0.121 (D-034). Without it nothing changes. A test that checks the US English
    words themselves is marked english_words and runs in US English."""
    code = request.config.getoption("--language")
    in_ui = "ui" in Path(str(request.node.path)).parts
    if code is None or not in_ui or request.node.get_closest_marker("english_words") is not None:
        yield
        return
    from PySide6.QtWidgets import QApplication

    from chrono_thumbnails.core import language
    from chrono_thumbnails.ui import languageswitch

    application = QApplication.instance() or QApplication([])
    assert isinstance(application, QApplication)
    languageswitch.install()
    languageswitch.switch(application, str(code))
    try:
        yield
    finally:
        languageswitch.switch(application, language.DEFAULT_LANGUAGE)


@pytest.fixture(autouse=True)
def popups_inside(request: pytest.FixtureRequest, monkeypatch: pytest.MonkeyPatch) -> None:
    """Every window test runs with the filter the program installs at its start, so a list or a menu opens inside its window
    there as it does in the program (the owner, 3.0.134), and with the program's own font, Noto Sans at 10 points, so every width
    a test measures is the width a person sees (the owner, 3.0.138)."""
    if "ui" not in Path(str(request.node.path)).parts:
        return
    from PySide6.QtWidgets import QApplication

    from chrono_thumbnails.ui.bundledfonts import WINDOW_FAMILY, register_bundled_fonts, window_font
    from chrono_thumbnails.ui.popupplace import keep_popups_inside

    application = QApplication.instance() or QApplication([])
    assert isinstance(application, QApplication)
    keep_popups_inside(application)
    from chrono_thumbnails.ui import ownwindows

    def unanswered(*arguments: object) -> str:  # a question with its own event loop would wait for ever: the test fails instead
        raise AssertionError(f"a question no test answered: {arguments[2]}")

    monkeypatch.setattr(ownwindows, "_choose", unanswered, raising=False)  # a test that expects a question answers it with Chooses (D-037)
    if application.font().family() != WINDOW_FAMILY:  # once, before a test takes the font as the 100 % of the UI scaling
        register_bundled_fonts()
        application.setFont(window_font(None))


def pytest_configure(config: pytest.Config) -> None:
    config.addinivalue_line("markers", "english_words: the test checks the program's US English words; it runs in US English only")
