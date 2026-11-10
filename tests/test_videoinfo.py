import json
from fractions import Fraction

import pytest

from chrono_thumbnails.core.videoinfo import VideoInfoError, parse_ffprobe_json

# --- Version ------------------------------------------------------------
__version__ = "test_videoinfo.py 0.0.3"

# --- Version history ----------------------------------------------------
# v0.0.3: The project is called Chrono Thumbnails
# v0.0.2: The stream length wins over the file length
# v0.0.1: Initial


def probe_text(stream: dict[str, object] | None = None, file_format: dict[str, object] | None = None, more_streams: list[object] | None = None) -> str:
    video: dict[str, object] = {"index": 0, "codec_type": "video", "codec_name": "h264", "width": 1920, "height": 1080, "avg_frame_rate": "25/1", "sample_aspect_ratio": "1:1"}
    video.update(stream or {})
    form: dict[str, object] = {"duration": "1200.5", "bit_rate": "4000000", "size": "600000000"}
    form.update(file_format or {})
    return json.dumps({"streams": [video, *(more_streams or [])], "format": form})


def test_a_plain_video_gives_all_its_properties() -> None:
    info = parse_ffprobe_json(probe_text(more_streams=[{"codec_type": "audio", "codec_name": "aac"}, {"codec_type": "subtitle"}]))
    assert (info.duration_seconds, info.display_width, info.display_height, info.rotation_clockwise) == (1200.5, 1920, 1080, 0)
    assert (info.frames_per_second, info.video_codec, info.audio_codec, info.bitrate_bits_per_second) == (25.0, "h264", "aac", 4000000)
    assert (info.file_size_bytes, info.has_subtitles, info.stream_index) == (600000000, True, 0)


@pytest.mark.parametrize(("counterclockwise", "clockwise"), [(90, 270), (-90, 90), (180, 180), (-180, 180), (270, 90), (89.9, 270), (0, 0)])
def test_the_display_matrix_rotation_is_counterclockwise(counterclockwise: float, clockwise: int) -> None:
    side_data: list[object] = [{"side_data_type": "Display Matrix", "rotation": counterclockwise}]
    assert parse_ffprobe_json(probe_text({"side_data_list": side_data})).rotation_clockwise == clockwise


@pytest.mark.parametrize(("tag", "clockwise"), [("90", 90), ("180", 180), ("270", 270), ("-90", 270), ("0", 0), ("nonsense", 0)])
def test_the_older_rotate_tag_is_clockwise(tag: str, clockwise: int) -> None:
    assert parse_ffprobe_json(probe_text({"tags": {"rotate": tag}})).rotation_clockwise == clockwise


def test_the_display_matrix_wins_over_the_tag() -> None:
    side_data: list[object] = [{"side_data_type": "Display Matrix", "rotation": -90}]
    assert parse_ffprobe_json(probe_text({"side_data_list": side_data, "tags": {"rotate": "180"}})).rotation_clockwise == 90


@pytest.mark.parametrize("degrees", [90, 270])
def test_a_quarter_turn_swaps_width_and_height(degrees: int) -> None:
    info = parse_ffprobe_json(probe_text({"tags": {"rotate": str(degrees)}}))
    assert (info.display_width, info.display_height) == (1080, 1920)


def test_the_pixel_shape_widens_the_displayed_video() -> None:
    info = parse_ffprobe_json(probe_text({"width": 720, "height": 576, "sample_aspect_ratio": "64:45"}))
    assert (info.pixel_aspect, info.display_width, info.display_height) == (Fraction(64, 45), 1024, 576)


@pytest.mark.parametrize("ratio", ["0:1", "1:0", "abc", "", "-4:3"])
def test_an_unusable_pixel_shape_counts_as_square(ratio: str) -> None:
    assert parse_ffprobe_json(probe_text({"sample_aspect_ratio": ratio})).pixel_aspect == 1


def test_a_cover_picture_is_not_taken_for_the_video() -> None:
    cover: dict[str, object] = {"index": 0, "codec_type": "video", "width": 300, "height": 300, "disposition": {"attached_pic": 1}}
    text = json.dumps({"streams": [cover, {"index": 1, "codec_type": "video", "codec_name": "h264", "width": 640, "height": 360}], "format": {"duration": "10"}})
    info = parse_ffprobe_json(text)
    assert (info.stream_index, info.display_width) == (1, 640)


def test_the_stream_length_wins_over_the_file_length() -> None:
    assert parse_ffprobe_json(probe_text({"duration": "2.0"}, {"duration": "5.0"})).duration_seconds == 2.0


def test_the_stream_length_is_used_when_the_file_gives_none() -> None:
    assert parse_ffprobe_json(probe_text({"duration": "33.3"}, {"duration": "N/A"})).duration_seconds == 33.3


@pytest.mark.parametrize("text", [
    "", "not json", "[]", "{}", json.dumps({"streams": "x"}), json.dumps({"streams": [{"codec_type": "audio"}], "format": {"duration": "3"}}),
    probe_text({"width": 0}), probe_text({"width": "wide"}), probe_text({"height": 10.5}), probe_text({"width": True}),
    probe_text(None, {"duration": "0"}), probe_text(None, {"duration": "nan"}), probe_text(None, {"duration": "inf"}), probe_text(None, {"duration": None}),
    "[" * 100000,
])
def test_unusable_properties_raise_an_error_for_that_file_only(text: str) -> None:
    with pytest.raises(VideoInfoError):
        parse_ffprobe_json(text)


def test_missing_optional_details_are_left_empty() -> None:
    info = parse_ffprobe_json(probe_text({"avg_frame_rate": "0/0", "r_frame_rate": "x", "codec_name": 5}, {"bit_rate": "-1", "size": "big"}))
    assert (info.frames_per_second, info.video_codec, info.audio_codec, info.bitrate_bits_per_second, info.file_size_bytes) == (None, "", None, None, None)
    assert info.frame_seconds == 0.1
