"""A video by web address (decision D-027): an address such as https://example.com/clip.mp4 that ffprobe and ffmpeg read
themselves. The address reaches them exactly as given; only the name of its sheet is made from it. Pure: no process, no file."""
import hashlib
from dataclasses import dataclass
from pathlib import Path
from urllib.parse import unquote, urlsplit

# --- Version ------------------------------------------------------------
__version__ = "webaddress.py 0.0.63"

# --- Version history ----------------------------------------------------
# v0.0.63: An address with a query string gets a mark of the whole address in its sheet's name (D-027)
# v0.0.61: Initial: a web address as a video, its name and folder for the sheet and the header (D-027)

WEB_SCHEMES: frozenset[str] = frozenset({"http", "https", "ftp", "ftps", "sftp", "rtmp", "rtmps", "rtsp", "rtsps", "mms", "mmsh",
                                         "srt"})  # the network protocols ffmpeg reads a video from
TAG_SEPARATOR: str = " - "  # "get.php - 1a2b3c4d.jpg": the sheet of an address with a query string (D-027)
TAG_DIGITS: int = 8  # hex digits of the SHA-1 of the whole address in that mark
UNSAFE_IN_NAMES: str = '<>:"/\\|?*'  # characters a file name may not hold on some system: each becomes "_" in the sheet's name


@dataclass(frozen=True)
class WebAddress:
    """A video on the network; `address` is exactly what the person gave, and what ffprobe and ffmpeg get."""

    address: str

    def __str__(self) -> str:
        return self.address

    @property
    def last_part(self) -> str:
        """The address's last part, decoded (clip%20one.mp4 is "clip one.mp4"); the host for an address without a path."""
        parts = urlsplit(self.address)
        return unquote(parts.path.rstrip("/").rsplit("/", 1)[-1]) or parts.hostname or parts.netloc

    @property
    def name(self) -> str:
        """The name the sheet is made from: the last part, with every character a system does not allow in a file name as "_"
        and no dot or space at the end; "video" when nothing is left."""
        cleaned = "".join("_" if character in UNSAFE_IN_NAMES or ord(character) < 32 else character for character in self.last_part)
        return cleaned.rstrip(". ") or "video"

    @property
    def tag(self) -> str:
        """For an address with a query string, " - " and the first 8 hex digits of the SHA-1 of the whole address, so get.php?id=1 and
        get.php?id=2 get sheets of their own, the same in every run; "" for an address without one (D-027)."""
        if not urlsplit(self.address).query:
            return ""
        return TAG_SEPARATOR + hashlib.sha1(self.address.encode("utf-8"), usedforsecurity=False).hexdigest()[:TAG_DIGITS]

    @property
    def folder(self) -> str:
        """The address without its last part, for the header's %folder%."""
        stripped = self.address.rstrip("/")
        return stripped.rsplit("/", 1)[0] if urlsplit(stripped).path else stripped


type Video = Path | WebAddress  # a video file on this computer, or a video by web address


def web_address(text: str) -> WebAddress | None:
    """The web address in the text (spaces around it dropped), or None when it is none: a network protocol ffmpeg reads and a
    host."""
    address = text.strip()
    try:
        parts = urlsplit(address)
    except ValueError:  # a broken address such as http://[x
        return None
    return WebAddress(address) if parts.scheme.lower() in WEB_SCHEMES and parts.netloc else None


def video_of(text: str) -> Video:
    """A video as the item list keeps it, as text: a web address, or else a path."""
    address = web_address(text)
    return address if address is not None else Path(text)


def video_tag(video: Video) -> str:
    """The mark a sheet's name gets after the video's name: "" for a file (D-027)."""
    return "" if isinstance(video, Path) else video.tag


def video_name(video: Video) -> str:
    """The name of the video, as the header's %filename% shows it."""
    return video.name if isinstance(video, Path) else video.last_part


def video_folder(video: Video) -> str:
    """The folder of the video, as the header's %folder% shows it."""
    return str(video.parent) if isinstance(video, Path) else video.folder
