import shutil
import socket
import subprocess
import sys
import threading
import time
from pathlib import Path

import pytest

from chrono_thumbnails.core.positions import frame_positions
from chrono_thumbnails.core.videoinfo import VideoInfo, VideoInfoError
from chrono_thumbnails.core.webaddress import WebAddress
from chrono_thumbnails.engine import tools
from chrono_thumbnails.engine.filelist import collect_videos
from chrono_thumbnails.engine import grab
from chrono_thumbnails.engine.grab import Frame, grab_frame
from chrono_thumbnails.engine.jobs import Cancelled, RunSignal, run_jobs, wait_while_held
from chrono_thumbnails.engine.probe import probe_video
from chrono_thumbnails.engine.tools import ToolError
from tests.conftest import VideoSamples

# --- Version ------------------------------------------------------------
__version__ = "test_engine.py 3.0.132"

# --- Version history ----------------------------------------------------
# v3.0.132: The frames are taken as the program takes them, now that videoframes.py is gone (D-034)
# v0.0.64: A stuck program is given up on after being stopped
# v0.0.63: Cancel stops a running tool at once; a stalled web address fails on its own time without data (D-027)
# v0.0.51: ffprobe and ffmpeg next to the program come first
# v0.0.49: A turn that is no quarter turn shows the whole frame
# v0.0.47: An MPEG-TS video with few keyframes gives every frame
# v0.0.37: On Windows ffprobe and ffmpeg open no console window
# v0.0.35: A line break in a file name only where the system allows it; the hanging tool is Python itself, on every system
# v0.0.3: The project is called Chrono Thumbnails
# v0.0.2: The last frame at 30 and 29.97 frames per second, sound longer than picture, one file in two spellings, cancel with two running
# v0.0.1: Initial


def frames_of(video: Path, count: int, width: int) -> tuple[VideoInfo, list[Frame]]:
    """The frames of a video as the program takes them: probe_video, the positions, then grab_frame at the upright shape."""
    info = probe_video(video)
    height = max(1, round(width * info.display_height / info.display_width))
    positions = frame_positions(info.duration_seconds, info.frame_seconds, count)
    return info, [grab_frame(video, info.stream_index, position, width, height, info.odd_rotation_clockwise) for position in positions]


def pixel(frame: Frame, x: int, y: int) -> tuple[int, int, int]:
    start = (y * frame.width + x) * 3
    return (frame.rgb[start], frame.rgb[start + 1], frame.rgb[start + 2])


def difference(first: Frame, second: Frame, place: "dict[tuple[int, int], tuple[int, int]]") -> float:
    """The mean difference per colour value between the pixels of `first` and the pixels of `second` that `place` maps them to."""
    total = 0
    for (x, y), (other_x, other_y) in place.items():
        total += sum(abs(a - b) for a, b in zip(pixel(first, x, y), pixel(second, other_x, other_y)))
    return total / (len(place) * 3)


def turned(width: int, height: int, clockwise: int) -> "dict[tuple[int, int], tuple[int, int]]":
    """For each pixel of the plain frame (width x height), where it lands when the frame is turned clockwise by these degrees."""
    places: dict[tuple[int, int], tuple[int, int]] = {}
    for y in range(height):
        for x in range(width):
            places[(x, y)] = {0: (x, y), 90: (height - 1 - y, x), 180: (width - 1 - x, height - 1 - y), 270: (y, width - 1 - x)}[clockwise]
    return places


def test_a_plain_video_is_read(test_videos: VideoSamples) -> None:
    info = probe_video(test_videos.plain)
    assert (info.display_width, info.display_height, info.rotation_clockwise, info.frames_per_second) == (64, 36, 0, 10.0)
    assert info.duration_seconds == pytest.approx(3.0)


@pytest.mark.parametrize(("display_rotation", "clockwise"), [(90, 270), (180, 180), (270, 90)])
def test_a_rotated_video_is_read_and_its_frames_stand_upright(test_videos: VideoSamples, display_rotation: int, clockwise: int) -> None:
    # decision D-005: the rotation stored in the file is read and the frames come out turned by it
    info = probe_video(test_videos.rotated[display_rotation])
    assert info.rotation_clockwise == clockwise
    expected_size = (36, 64) if clockwise in (90, 270) else (64, 36)
    assert (info.display_width, info.display_height) == expected_size
    plain = grab_frame(test_videos.plain, 0, 1.0, 64, 36)
    upright = grab_frame(test_videos.rotated[display_rotation], info.stream_index, 1.0, *expected_size)
    assert difference(plain, upright, turned(64, 36, clockwise)) < 8
    if clockwise != 180:
        assert difference(plain, upright, turned(64, 36, 360 - clockwise)) > 30  # the other way round is clearly different


def test_a_cover_picture_is_skipped_for_the_video_stream(test_videos: VideoSamples) -> None:
    info = probe_video(test_videos.with_cover)
    assert (info.stream_index, info.display_width, info.display_height) == (0, 64, 36)
    frame = grab_frame(test_videos.with_cover, info.stream_index, 1.0, 64, 36)
    assert difference(frame, grab_frame(test_videos.plain, 0, 1.0, 64, 36), turned(64, 36, 0)) < 8


def test_a_frame_comes_at_the_asked_size(test_videos: VideoSamples) -> None:
    frame = grab_frame(test_videos.plain, 0, 2.5, 33, 19)
    assert (frame.width, frame.height, len(frame.rgb)) == (33, 19, 33 * 19 * 3)


def test_all_frames_of_a_video_up_to_its_very_last_one(test_videos: VideoSamples) -> None:
    # decision D-003: the last position is the start of the last frame, which ffmpeg can still give
    _info, frames = frames_of(test_videos.plain, 7, 32)
    assert [round(frame.position_seconds, 6) for frame in frames] == [0, 0.483333, 0.966667, 1.45, 1.933333, 2.416667, 2.9]
    assert all((frame.width, frame.height) == (32, 18) for frame in frames)


def test_a_broken_file_gives_an_error(test_videos: VideoSamples) -> None:
    with pytest.raises((ToolError, VideoInfoError)):
        frames_of(test_videos.broken, 3, 32)


def test_a_file_that_is_not_a_video_gives_an_error(test_videos: VideoSamples) -> None:
    with pytest.raises((ToolError, VideoInfoError)):
        probe_video(test_videos.not_a_video)


def test_a_missing_file_gives_an_error(tmp_path: Path) -> None:
    with pytest.raises(ToolError):
        probe_video(tmp_path / "gone.mp4")


@pytest.mark.parametrize("name", ["-starts with a dash.mp4", "colon: and 'quotes' and \"more\".mp4", "ünïcödé 名前.mp4",
                                  pytest.param("line\nbreak.mp4", marks=pytest.mark.skipif(sys.platform == "win32", reason="Windows allows no line break in a file name")),
                                  "http:not a link.mp4"])
def test_odd_file_names_are_read(test_videos: VideoSamples, tmp_path: Path, name: str) -> None:
    odd = tmp_path / name
    shutil.copy(test_videos.plain, odd)
    assert len(frames_of(odd, 2, 16)[1]) == 2


def test_a_missing_tool_gives_an_error(monkeypatch: pytest.MonkeyPatch, test_videos: VideoSamples) -> None:
    def nothing_found(name: str) -> None:
        return None

    monkeypatch.setattr(tools.shutil, "which", nothing_found)
    with pytest.raises(ToolError, match="not installed"):
        probe_video(test_videos.plain)


def test_a_hanging_tool_is_stopped(monkeypatch: pytest.MonkeyPatch) -> None:
    def python_path(name: str) -> str:
        return sys.executable  # a program that is there on every system

    monkeypatch.setattr(tools, "tool_path", python_path)
    with pytest.raises(ToolError, match="did not finish"):
        tools.run_tool("python", ["-c", "import time; time.sleep(5)"], time_limit_seconds=0.2)



def python_path(name: str) -> str:
    return sys.executable  # a program that is there on every system


def test_cancel_stops_a_running_tool_at_once(monkeypatch: pytest.MonkeyPatch) -> None:
    # D-027 (0.0.63): Cancel waited up to the time limit for a call that was running
    monkeypatch.setattr(tools, "tool_path", python_path)
    cancelled = threading.Event()
    timer = threading.Timer(0.3, cancelled.set)
    timer.start()
    started = time.monotonic()
    try:
        with pytest.raises(Cancelled):
            tools.run_tool("python", ["-c", "import time; time.sleep(15)"], 30.0, cancelled)
    finally:
        timer.cancel()
    assert time.monotonic() - started < 5
    assert tools.run_tool("python", ["-c", "print('done')"], 30.0, threading.Event()).strip() == b"done"  # not set: runs to its end


def test_a_web_address_gets_its_own_limits_and_a_file_keeps_the_old() -> None:
    # D-027 (0.0.63): 30 s without data fails a call for a web address; such a call may take 600 s; a file is as before
    address = WebAddress("http://127.0.0.1:9/clip.mp4")
    assert tools.input_options(address) == ["-rw_timeout", "30000000"] and tools.time_limit(address) == 600.0
    assert tools.input_options(Path("clip.mp4")) == [] and tools.time_limit(Path("clip.mp4")) == 60.0


def test_a_stalled_web_address_fails_on_its_time_without_data(monkeypatch: pytest.MonkeyPatch) -> None:
    # D-027 (0.0.63): a server that answers nothing fails ffprobe and ffmpeg after the time without data, not after the time limit
    monkeypatch.setattr(tools, "WEB_STALL_MICROSECONDS", 1_000_000)
    with socket.create_server(("127.0.0.1", 0)) as server:  # accepts, never answers
        address = WebAddress(f"http://127.0.0.1:{server.getsockname()[1]}/clip.mp4")
        started = time.monotonic()
        with pytest.raises(ToolError):
            probe_video(address)
        with pytest.raises(ToolError):
            grab_frame(address, 0, 0.0, 16, 9)
        assert time.monotonic() - started < 15


def test_a_turn_that_is_no_quarter_turn_shows_the_whole_frame(test_videos: VideoSamples, tmp_path: Path) -> None:
    # D-005 (0.0.49): a video stored turned by 45 degrees shows its whole picture turned, in the box around it; no corner is cut off
    video = tmp_path / "turned 45.mp4"
    subprocess.run(["ffmpeg", "-v", "error", "-nostdin", "-y", "-display_rotation", "45", "-i", str(test_videos.plain), "-c", "copy",
                    str(video)], check=True, capture_output=True)
    info = probe_video(video)
    assert info.odd_rotation_clockwise == 315.0 and info.rotation_clockwise == 0
    assert (info.display_width, info.display_height) == (71, 71)  # 64 x 36 turned 45 degrees: 64 x 0.707 + 36 x 0.707 = 70.7
    frame = grab_frame(video, info.stream_index, 1.0, 71, 71, info.odd_rotation_clockwise)

    def brightness(x: int, y: int) -> int:
        start = (y * 71 + x) * 3
        return sum(frame.rgb[start:start + 3])

    assert max(brightness(0, 0), brightness(70, 0), brightness(0, 70), brightness(70, 70)) < 60  # the corners of the box are black
    assert brightness(35, 35) > 100  # the picture itself is in the middle


@pytest.mark.parametrize("offset", ["0", "1.4"])
def test_a_ts_video_with_few_keyframes_gives_every_frame(tmp_path: Path, offset: str) -> None:
    # OR-4: an MPEG-TS video with a keyframe every 2 s; the jump to 2.1 s and later landed after the keyframe and gave no frame
    video = tmp_path / "few keyframes.ts"
    subprocess.run(["ffmpeg", "-v", "error", "-nostdin", "-y", "-f", "lavfi", "-i", "testsrc=size=64x36:rate=30:duration=4",
                    "-c:v", "libx264", "-g", "60", "-keyint_min", "60", "-sc_threshold", "0", "-pix_fmt", "yuv420p",
                    "-output_ts_offset", offset, "-f", "mpegts", str(video)], check=True, capture_output=True)
    frames = [grab_frame(video, 0, position, 16, 9) for position in (0.5, 2.1, 2.5, 3.5)]
    assert all(len(frame.rgb) == 16 * 9 * 3 for frame in frames)
    assert len({frame.rgb for frame in frames}) == 4  # each its own moment, not the same frame four times


def test_a_frame_that_does_not_exist_fails_after_a_few_tries(test_videos: VideoSamples, monkeypatch: pytest.MonkeyPatch) -> None:
    # AGENTS.md 4.2.1: a damaged file longer on paper than in fact fails quickly, never a run that stalls for minutes
    calls: list[list[str]] = []
    real_run_tool = grab.run_tool

    def counted(name: str, arguments: list[str], time_limit_seconds: float = tools.TIME_LIMIT_SECONDS,
                cancelled: threading.Event | None = None) -> bytes:
        calls.append(arguments)
        return real_run_tool(name, arguments, time_limit_seconds, cancelled)

    monkeypatch.setattr(grab, "run_tool", counted)
    with pytest.raises(ToolError, match="no frame at 3600.0 seconds"):
        grab_frame(test_videos.plain, 0, 3600, 16, 9)
    assert len(calls) == 5  # the jump itself, then 10, 20, 40 and 80 s before it



def test_a_tool_next_to_the_program_comes_before_the_one_on_the_path(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    # D-021: the Windows setup puts ffmpeg next to the program when the computer has none; that copy is used first
    program = tmp_path / "Chrono Thumbnails"
    program.mkdir()
    monkeypatch.setattr(tools.sys, "executable", str(program / "chrono-thumbnails"))
    assert tools.tool_path("ffprobe") == shutil.which("ffprobe")  # nothing next to the program: the PATH
    own = program / ("ffprobe.exe" if sys.platform == "win32" else "ffprobe")
    own.write_bytes(b"")
    assert tools.tool_path("ffprobe") == str(own)

def test_a_tool_opens_no_window_on_windows(monkeypatch: pytest.MonkeyPatch) -> None:
    # G-2: on Windows every call of ffprobe or ffmpeg popped up a console window during a run
    seen: dict[str, object] = {}
    real_popen = subprocess.Popen

    def popen(command: list[str], **options: object) -> "subprocess.Popen[bytes]":
        seen.update(options)
        return real_popen([sys.executable, "-c", "pass"], stdout=subprocess.PIPE, stderr=subprocess.PIPE, stdin=subprocess.DEVNULL)

    monkeypatch.setattr(tools.subprocess, "Popen", popen)
    tools.run_tool("ffprobe", ["-version"])
    assert seen["creationflags"] == (0x08000000 if sys.platform == "win32" else 0)  # CREATE_NO_WINDOW on Windows


def test_videos_are_worked_on_at_the_same_time(tmp_path: Path) -> None:
    # decision D-011: several videos at the same time
    paths = [tmp_path / f"{number}.mp4" for number in range(6)]
    at_once = 0
    most_at_once = 0
    lock = threading.Lock()

    def work(path: Path, cancelled: threading.Event) -> str:
        nonlocal at_once, most_at_once
        with lock:
            at_once += 1
            most_at_once = max(most_at_once, at_once)
        time.sleep(0.2)
        with lock:
            at_once -= 1
        return path.name

    results = list(run_jobs(paths, work, 3, threading.Event()))
    assert most_at_once == 3
    assert sorted(result.value or "" for result in results) == sorted(path.name for path in paths)


def test_a_failing_video_fails_alone(tmp_path: Path) -> None:
    def work(path: Path, cancelled: threading.Event) -> str:
        if path.name == "bad.mp4":
            raise ToolError("ffmpeg could not read the file")
        return "sheet"

    results = {result.path.name: (result.value, result.error) for result in run_jobs([tmp_path / "a.mp4", tmp_path / "bad.mp4", tmp_path / "c.mp4"], work, 2, threading.Event())}
    assert results == {"a.mp4": ("sheet", None), "bad.mp4": (None, "ffmpeg could not read the file"), "c.mp4": ("sheet", None)}


def test_a_cancel_starts_no_new_video_and_stops_running_ones(tmp_path: Path) -> None:
    cancelled = threading.Event()
    started: list[str] = []

    def work(path: Path, event: threading.Event) -> str:
        started.append(path.name)
        cancelled.set()
        if event.is_set():
            raise Cancelled
        return "sheet"

    results = list(run_jobs([tmp_path / f"{number}.mp4" for number in range(5)], work, 1, cancelled))
    assert started == ["0.mp4"]
    assert [(result.path.name, result.cancelled, result.error) for result in results] == [("0.mp4", True, None)]


def test_a_held_run_starts_no_new_video_and_goes_on_after_the_hold(tmp_path: Path) -> None:
    # D-018 item 15: Stop holds the run; the video that was busy finishes, and no new one starts until the run goes on
    signal = RunSignal()
    started: list[str] = []
    first_began = threading.Event()
    let_the_first_finish = threading.Event()

    def work(path: Path, event: threading.Event) -> str:
        started.append(path.name)
        if path.name == "0.mp4":
            first_began.set()
            let_the_first_finish.wait(20)
            return "sheet"  # no step point: this video is done, so only the run itself can keep the next one from starting
        wait_while_held(event)
        if event.is_set():
            raise Cancelled
        return "sheet"

    results: list[str] = []
    runner = threading.Thread(target=lambda: results.extend(
        f"{result.path.name}:{result.value}" for result in run_jobs([tmp_path / f"{number}.mp4" for number in range(3)], work, 1, signal)))
    runner.start()
    try:
        assert first_began.wait(20)  # the first video is busy
        signal.hold()  # the person pressed Stop
        assert signal.held
        let_the_first_finish.set()  # it finishes, so the place in the pool is free again
        threading.Event().wait(0.5)  # time enough for the next video to start, if the hold did not work
        assert started == ["0.mp4"]  # the run starts no new video while it is held
    finally:
        signal.go()  # "Continue processing"
        runner.join(20)
    assert not signal.held and not runner.is_alive()
    assert started == ["0.mp4", "1.mp4", "2.mp4"]
    assert results == ["0.mp4:sheet", "1.mp4:sheet", "2.mp4:sheet"]


def test_a_cancel_while_the_run_waits_to_start_a_video_starts_none(tmp_path: Path) -> None:
    # D-018 item 15: Yes, abort while the run stands held starts no video at all
    signal = RunSignal()
    started: list[str] = []
    signal.hold()
    runner = threading.Thread(target=lambda: list(run_jobs([tmp_path / f"{number}.mp4" for number in range(3)],
                                                           lambda path, event: started.append(path.name), 2, signal)))
    runner.start()
    try:
        threading.Event().wait(0.5)
        assert not started  # held before the first video: nothing starts
        signal.set()  # the person answered "Yes, abort"
    finally:
        runner.join(20)
    assert not runner.is_alive() and not started


def test_a_cancelled_run_is_never_left_held(tmp_path: Path) -> None:
    # D-018 item 15: a hold that lands just after a cancel never leaves a worker waiting for ever
    signal = RunSignal()
    signal.set()
    signal.hold()
    assert not signal.held
    waiting = threading.Thread(target=lambda: wait_while_held(signal))
    waiting.start()
    waiting.join(5)
    assert not waiting.is_alive()  # a worker that reaches its step point after the cancel walks straight through it


def test_a_cancel_ends_a_held_run_and_never_leaves_a_worker_waiting(tmp_path: Path) -> None:
    # D-018 item 15: Yes, abort ends a held run, so a worker never stays waiting on a hold that is never let go
    signal = RunSignal()
    at_the_step = threading.Event()
    go_to_the_step = threading.Event()

    def work(path: Path, event: threading.Event) -> str:
        at_the_step.set()
        go_to_the_step.wait(20)
        wait_while_held(event)
        if event.is_set():
            raise Cancelled
        return "sheet"

    results: list[tuple[str, bool]] = []
    runner = threading.Thread(target=lambda: results.extend(
        (result.path.name, result.cancelled) for result in run_jobs([tmp_path / "0.mp4"], work, 1, signal)))
    runner.start()
    try:
        assert at_the_step.wait(20)
        signal.hold()
        go_to_the_step.set()  # the worker now waits on the hold
        threading.Event().wait(0.5)
        assert not results and runner.is_alive()
        signal.set()  # the person answered "Yes, abort"
    finally:
        runner.join(20)
    assert not runner.is_alive() and results == [("0.mp4", True)] and not signal.held


def test_the_file_list_finds_videos_with_and_without_subfolders(tmp_path: Path) -> None:
    (tmp_path / "sub").mkdir()
    for name in ("b.MP4", "a.mkv", "notes.txt", "sub/c.webm"):
        (tmp_path / name).write_bytes(b"")
    (tmp_path / "folder.mp4").mkdir()
    top_only = collect_videos([], [tmp_path], include_subfolders=False)
    everything = collect_videos([tmp_path / "a.mkv"], [tmp_path], include_subfolders=True)
    assert [path.name for path in top_only.videos] == ["a.mkv", "b.MP4"]
    assert [path.relative_to(tmp_path).as_posix() for path in everything.videos] == ["a.mkv", "b.MP4", "sub/c.webm"]
    assert top_only.problems == everything.problems == []


def test_the_file_list_reports_what_it_cannot_use(tmp_path: Path) -> None:
    result = collect_videos([tmp_path / "gone.mp4"], [tmp_path / "no folder"], include_subfolders=True)
    assert result.videos == []
    assert result.problems == [f"{tmp_path / 'gone.mp4'}: not found", f"{tmp_path / 'no folder'}: not a folder"]


@pytest.mark.parametrize("rate", ["30", "30000/1001"])
def test_the_last_frame_is_found_at_rates_that_are_no_exact_fraction(test_videos: VideoSamples, rate: str) -> None:
    # decision D-003: a position rounded up passed the last frame and the whole video failed
    assert len(frames_of(test_videos.by_rate[rate], 5, 32)[1]) == 5


def test_the_video_length_is_used_when_the_sound_runs_longer(test_videos: VideoSamples) -> None:
    # decision D-003: frames past the end of the picture do not exist
    info, frames = frames_of(test_videos.long_sound, 5, 32)
    assert info.duration_seconds == pytest.approx(2.0)
    assert len(frames) == 5


def test_a_file_given_twice_in_other_spellings_is_listed_once(tmp_path: Path) -> None:
    (tmp_path / "s").mkdir()
    (tmp_path / "s" / "a.mp4").write_bytes(b"")
    (tmp_path / "link").symlink_to(tmp_path / "s")
    result = collect_videos([tmp_path / "s" / ".." / "s" / "a.mp4", tmp_path / "link" / "a.mp4"], [tmp_path / "s", tmp_path / "link"], include_subfolders=True)
    assert result.videos == [(tmp_path / "s" / "a.mp4").resolve()]


def test_a_cancel_starts_no_new_video_while_several_run(tmp_path: Path) -> None:
    cancelled = threading.Event()
    started: list[str] = []
    lock = threading.Lock()
    both_running = threading.Barrier(2, timeout=5)

    def work(path: Path, event: threading.Event) -> str:
        with lock:
            started.append(path.name)
        both_running.wait()
        cancelled.set()
        raise Cancelled

    results = list(run_jobs([tmp_path / f"{number}.mp4" for number in range(6)], work, 2, cancelled))
    assert sorted(started) == ["0.mp4", "1.mp4"]
    assert sorted((result.path.name, result.cancelled) for result in results) == [("0.mp4", True), ("1.mp4", True)]



def test_a_program_that_does_not_end_when_stopped_is_given_up_on(monkeypatch: pytest.MonkeyPatch) -> None:
    # 0.0.64: a program stuck in a read the system does not interrupt must not keep Cancel waiting for ever
    class Stuck:
        returncode: int | None = None

        def __init__(self, *arguments: object, **options: object) -> None:
            pass

        def communicate(self, timeout: float | None = None) -> tuple[bytes, bytes]:
            raise subprocess.TimeoutExpired("stuck", timeout or 0)

        def kill(self) -> None:
            pass

    monkeypatch.setattr(tools.subprocess, "Popen", Stuck)
    monkeypatch.setattr(tools, "KILL_WAIT_SECONDS", 0.1)
    cancelled = threading.Event()
    cancelled.set()
    started = time.monotonic()
    with pytest.raises(Cancelled):
        tools.run_tool("ffprobe", ["-version"], cancelled=cancelled)
    assert time.monotonic() - started < 2
