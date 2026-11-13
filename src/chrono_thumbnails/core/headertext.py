"""The header of a sheet as the person types it (decision D-020): a text with variables such as %filename%, each replaced by that detail
of the video. Text that is no variable stays exactly as typed, so labels, colons and spaces are the person's own. Pure: no Qt here."""
import re

from chrono_thumbnails.core.videoinfo import VideoInfo
from chrono_thumbnails.core.webaddress import Video, video_folder, video_name

# --- Version ------------------------------------------------------------
__version__ = "headertext.py 0.0.61"

# --- Version history ----------------------------------------------------
# v0.0.61: A video by web address: its folder and name are those of the address (D-027)
# v0.0.59: Separate thousands by spaces: the file size in bytes, MB and GB with a space between each three digits (D-025)
# v0.0.20: Initial: the header template with its variables; replaces the tick boxes of the header

VARIABLES: tuple[tuple[str, str], ...] = (  # (variable, what it shows), in the order of the legend beside the text box
    ("%folder%", "Folder"),
    ("%filename%", "File name"),
    ("%filesize_gb%", "File size in GB"),
    ("%filesize_mb%", "File size in MB"),
    ("%filesize_b%", "File size in bytes"),
    ("%resolution%", "Resolution"),
    ("%fps%", "FPS"),
    ("%duration%", "Duration"),
    ("%bitrate%", "Bitrate"),
    ("%videotech%", "Video tech"),
    ("%audiotech%", "Audio tech"),
    ("%subtitles%", "Subtitles"),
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


def variable_values(path: Video, info: VideoInfo, thousands_with_spaces: bool = False) -> dict[str, str]:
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
    }


def filled_lines(template: str, values: dict[str, str]) -> list[str]:
    """The header's lines: every line of the template with its variables replaced in one pass, so a file name that holds a variable's
    text stays as it is. Empty lines inside the text stay; empty lines at the end are dropped, and a blank template gives no header."""
    typed = template.replace("\r\n", "\n").replace("\r", "\n").split("\n")
    while typed and not typed[-1].strip():
        typed.pop()
    return [_VARIABLE.sub(lambda found: values.get(found.group(0), found.group(0)), line) for line in typed]
