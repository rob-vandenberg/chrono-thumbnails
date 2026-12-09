"""The header of a sheet as the person types it (decision D-020): a text with variables such as %filename%, each replaced by that detail
of the video. Text that is no variable stays exactly as typed, so labels, colons and spaces are the person's own. Pure: no Qt here."""
import re
from datetime import date
from pathlib import Path

from chrono_thumbnails.core.videoinfo import VideoInfo
from chrono_thumbnails.core.webaddress import Video, video_folder, video_name
from chrono_thumbnails.core.language import N_

# --- Version ------------------------------------------------------------
__version__ = "headertext.py 3.0.131"

# --- Version history ----------------------------------------------------
# v3.0.131: Today's date in the language in use (D-034)
# v2.0.121: Every text in the chosen language (D-033)
# v0.0.70: Four variables more, as the reference program has them: the audio languages, the full path, today\'s date and the
#          date the video was last written (D-020)
# v0.0.61: A video by web address: its folder and name are those of the address (D-027)
# v0.0.59: Separate thousands by spaces: the file size in bytes, MB and GB with a space between each three digits (D-025)
# v0.0.20: Initial: the header template with its variables; replaces the tick boxes of the header

VARIABLES: tuple[tuple[str, str], ...] = (  # (variable, what it shows), in the order of the legend beside the text box
    ("%folder%", N_("Folder")),
    ("%filename%", N_("File name")),
    ("%filesize_gb%", N_("File size in GB")),
    ("%filesize_mb%", N_("File size in MB")),
    ("%filesize_b%", N_("File size in bytes")),
    ("%resolution%", N_("Resolution")),
    ("%fps%", N_("FPS")),
    ("%duration%", N_("Duration")),
    ("%bitrate%", N_("Bitrate")),
    ("%videotech%", N_("Video tech")),
    ("%audiotech%", N_("Audio tech")),
    ("%subtitles%", N_("Subtitles")),
    ("%audiolanguages%", N_("Audio languages")),
    ("%path%", N_("Full path")),
    ("%date%", N_("Today's date")),
    ("%filedate%", N_("File date")),
)
DEFAULT_TEMPLATE: str = "File Name  : %filename%\nResolution : %resolution%\nDuration   : %duration%"
_VARIABLE = re.compile(r"%[a-z_]+%")


def clock(seconds: float) -> str:
    whole = max(0, int(seconds))
    return f"{whole // 3600:02d}:{whole % 3600 // 60:02d}:{whole % 60:02d}"


def grouped(number: float, decimals: int, spaces: bool) -> str:
    """The number with these decimals; with spaces, a space between each three digits of its whole part (2 324 MB)."""
    text = f"{number:,.{decimals}f}"
    return text.replace(",", " " if spaces else "")


def variable_values(path: Video, info: VideoInfo, thousands_with_spaces: bool = False, today: date | None = None) -> dict[str, str]:
    """Every variable's text for this video; a detail the file does not hold is an empty text. With thousands_with_spaces the file
    sizes get a space between each three digits (D-025)."""
    size = info.file_size_bytes
    spaces = thousands_with_spaces
    fps = info.frames_per_second
    bitrate = info.bitrate_bits_per_second
    return {
        "%folder%": video_folder(path),
        "%filename%": video_name(path),
        "%filesize_gb%": "" if size is None else f"{grouped(size / 1024 ** 3, 2, spaces)} GB",
        "%filesize_mb%": "" if size is None else f"{grouped(round(size / 1024 ** 2), 0, spaces)} MB",
        "%filesize_b%": "" if size is None else f"{grouped(size, 0, spaces)} bytes",
        "%resolution%": f"{info.display_width}x{info.display_height}",
        "%fps%": f"{fps:.3g} fps" if fps else "",
        "%duration%": clock(info.duration_seconds),
        "%bitrate%": "" if bitrate is None else f"{bitrate / 1_000_000:.2f} Mb/s",
        "%videotech%": info.video_codec,
        "%audiotech%": info.audio_codec or "none",
        "%subtitles%": "yes" if info.has_subtitles else "no",
        "%audiolanguages%": ", ".join(info.audio_languages),
        "%path%": video_path(path),
        "%date%": (today or date.today()).isoformat(),
        "%filedate%": file_date(path),
    }


def video_path(path: Video) -> str:
    """%path%: the video's full path, or its web address (D-020)."""
    return str(Path(path).resolve()) if isinstance(path, Path) else str(path)


def file_date(path: Video) -> str:
    """%filedate%: the day the video file was last written; empty for a web address or a file that cannot be read (D-020)."""
    if not isinstance(path, Path):
        return ""
    try:
        return date.fromtimestamp(path.stat().st_mtime).isoformat()
    except OSError:
        return ""


def filled_lines(template: str, values: dict[str, str]) -> list[str]:
    """The header's lines: every line of the template with its variables replaced in one pass, so a file name that holds a variable's
    text stays as it is. Empty lines inside the text stay; empty lines at the end are dropped, and a blank template gives no header."""
    typed = template.replace("\r\n", "\n").replace("\r", "\n").split("\n")
    while typed and not typed[-1].strip():
        typed.pop()
    return [_VARIABLE.sub(lambda found: values.get(found.group(0), found.group(0)), line) for line in typed]
