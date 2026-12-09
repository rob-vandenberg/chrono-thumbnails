"""The properties of one video file, read from the JSON that ffprobe prints. Pure: no process is started here.

A file is hostile input: every field may be missing, of the wrong type or nonsense. A file whose video stream or length cannot be
known raises VideoInfoError for that file only; an optional detail that cannot be read is simply left empty.
"""
import json
import math
from dataclasses import dataclass
from fractions import Fraction
from chrono_thumbnails.core.language import _

# --- Version ------------------------------------------------------------
__version__ = "videoinfo.py 3.0.132"

# --- Version history ----------------------------------------------------
# v3.0.132: A video stream without its number is unreadable, never stream 0 (D-034)
# v2.0.121: Every text in the chosen language (D-033)
# v0.0.70: The language of each audio track, for the header (D-020)
# v0.0.49: A turn that is no quarter turn is kept, and the frame's size is the box around the turned frame (D-005)
# v0.0.2: The length of the video stream wins over the length of the file; the stream number is kept
# v0.0.1: Initial: length, size, pixel shape, rotation in both stored ways, codecs, bitrate, frame rate, file size


class VideoInfoError(Exception):
    """The file cannot be used as a video: the reason is in the message, written for the person."""


@dataclass(frozen=True)
class VideoInfo:
    duration_seconds: float
    stream_index: int  # the number of the video stream in the file, so a cover picture is never taken for the video
    stored_width: int  # as the frames are stored, before rotation and pixel shape
    stored_height: int
    pixel_aspect: Fraction  # the shape of one pixel (sample aspect ratio); 1 for square pixels
    rotation_clockwise: int  # 0, 90, 180 or 270: how far the stored frames turn clockwise to stand upright
    frames_per_second: float | None
    video_codec: str
    audio_codec: str | None
    bitrate_bits_per_second: int | None
    file_size_bytes: int | None
    has_subtitles: bool
    audio_languages: tuple[str, ...] = ()  # the language of each audio track, as the file names them (D-020)
    odd_rotation_clockwise: float | None = None  # a turn that is no quarter turn, in degrees clockwise: the frame is turned
    #                                          whole and drawn in the box around it, so no corner is cut off (D-005, 0.0.49)

    @property
    def display_width(self) -> int:
        """The width as a person sees the video: pixel shape applied, then rotation."""
        return self._display_size()[0]

    @property
    def display_height(self) -> int:
        return self._display_size()[1]

    @property
    def frame_seconds(self) -> float:
        """The time one frame is shown; a tenth of a second when the frame rate is unknown."""
        return 1 / self.frames_per_second if self.frames_per_second else 0.1

    def _display_size(self) -> tuple[int, int]:
        width = max(1, round(self.stored_width * self.pixel_aspect))
        height = self.stored_height
        if self.odd_rotation_clockwise is not None:  # the box around the turned frame
            angle = math.radians(self.odd_rotation_clockwise)
            return (max(1, round(abs(width * math.cos(angle)) + abs(height * math.sin(angle)))),
                    max(1, round(abs(width * math.sin(angle)) + abs(height * math.cos(angle)))))
        return (height, width) if self.rotation_clockwise in (90, 270) else (width, height)


def _number(value: object) -> float | None:
    """A finite number from a JSON value (ffprobe writes most numbers as text), or None."""
    if isinstance(value, bool):
        return None
    if isinstance(value, (int, float)):
        result = float(value)
    elif isinstance(value, str):
        try:
            result = float(value)
        except ValueError:
            return None
    else:
        return None
    return result if math.isfinite(result) else None


def _ratio(value: object) -> Fraction | None:
    """A positive ratio from ffprobe's "a:b" or "a/b" text, or None."""
    if not isinstance(value, str):
        return None
    for separator in (":", "/"):
        if separator in value:
            top, _, bottom = value.partition(separator)
            numerator, denominator = _number(top), _number(bottom)
            if numerator is None or denominator is None or numerator <= 0 or denominator <= 0:
                return None
            return Fraction(numerator) / Fraction(denominator)
    return None


def _dict(value: object) -> dict[str, object]:
    return {str(key): item for key, item in value.items()} if isinstance(value, dict) else {}


def _list_of_dicts(value: object) -> list[dict[str, object]]:
    return [_dict(item) for item in value if isinstance(item, dict)] if isinstance(value, list) else []


def _degrees_clockwise(stream: dict[str, object]) -> float | None:
    """Read from the display matrix (counterclockwise degrees) or else from the older "rotate" tag (clockwise degrees)."""
    degrees: float | None = None
    for side_data in _list_of_dicts(stream.get("side_data_list")):
        counterclockwise = _number(side_data.get("rotation"))
        if counterclockwise is not None:
            degrees = -counterclockwise
            break
    if degrees is None:
        degrees = _number(_dict(stream.get("tags")).get("rotate"))
    return degrees


def _audio_languages(streams: list[dict[str, object]]) -> tuple[str, ...]:
    """The language of every audio track, in the file's own order; a track without one is left out (D-020)."""
    found: list[str] = []
    for stream in streams:
        if stream.get("codec_type") != "audio":
            continue
        tags = stream.get("tags")
        language = tags.get("language") if isinstance(tags, dict) else None
        if isinstance(language, str) and language.strip() and language.strip().lower() != "und":
            found.append(language.strip())
    return tuple(found)


def _rotation_clockwise(stream: dict[str, object]) -> int:
    """The quarter turn nearest to the stored rotation."""
    degrees = _degrees_clockwise(stream)
    return 0 if degrees is None else (round(degrees / 90) * 90) % 360


ODD_ROTATION_TOLERANCE: float = 0.5  # degrees: a turn this close to a quarter turn is that quarter turn


def _odd_rotation_clockwise(stream: dict[str, object]) -> float | None:
    """A stored turn that is no quarter turn, in degrees clockwise from 0 to 360; None for a quarter turn or none."""
    degrees = _degrees_clockwise(stream)
    if degrees is None or abs(degrees - round(degrees / 90) * 90) <= ODD_ROTATION_TOLERANCE:
        return None
    return degrees % 360


def parse_ffprobe_json(text: str) -> VideoInfo:
    """The properties of a video from the output of `ffprobe -print_format json -show_format -show_streams`."""
    try:
        data = _dict(json.loads(text))
    except (json.JSONDecodeError, RecursionError):
        raise VideoInfoError(_("the file's properties could not be read")) from None
    streams = _list_of_dicts(data.get("streams"))
    file_format = _dict(data.get("format"))
    video = next((stream for stream in streams if stream.get("codec_type") == "video" and _dict(stream.get("disposition")).get("attached_pic") != 1), None)
    if video is None:
        raise VideoInfoError(_("the file holds no video"))
    width, height = _number(video.get("width")), _number(video.get("height"))
    if width is None or height is None or width < 1 or height < 1 or width != int(width) or height != int(height):
        raise VideoInfoError(_("the size of the video could not be read"))
    duration = _number(video.get("duration"))  # the video's own length: the file's may be longer when the sound runs on
    if duration is None or duration <= 0:
        duration = _number(file_format.get("duration"))
    if duration is None or duration <= 0:
        raise VideoInfoError(_("the length of the video could not be read"))
    index = _number(video.get("index"))
    frame_rate = _ratio(video.get("avg_frame_rate")) or _ratio(video.get("r_frame_rate"))
    audio = next((stream for stream in streams if stream.get("codec_type") == "audio"), None)
    bitrate = _number(file_format.get("bit_rate"))
    size = _number(file_format.get("size"))
    video_codec = video.get("codec_name")
    audio_codec = audio.get("codec_name") if audio is not None else None
    if index is None or index < 0 or index != int(index):  # the stream ffmpeg is told to take: never a guess (D-034)
        raise VideoInfoError(_("the file's properties could not be read"))
    return VideoInfo(
        duration_seconds=duration,
        stream_index=int(index),
        stored_width=int(width),
        stored_height=int(height),
        pixel_aspect=_ratio(video.get("sample_aspect_ratio")) or Fraction(1),
        rotation_clockwise=_rotation_clockwise(video),
        odd_rotation_clockwise=_odd_rotation_clockwise(video),
        frames_per_second=float(frame_rate) if frame_rate else None,
        video_codec=video_codec if isinstance(video_codec, str) else "",
        audio_codec=audio_codec if isinstance(audio_codec, str) else None,
        bitrate_bits_per_second=int(bitrate) if bitrate is not None and bitrate >= 0 else None,
        file_size_bytes=int(size) if size is not None and size >= 0 else None,
        has_subtitles=any(stream.get("codec_type") == "subtitle" for stream in streams),
        audio_languages=_audio_languages(streams),
    )
