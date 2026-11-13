"""Which files count as videos (decision D-017): the extensions the program knows, and the ones the person ticked in the Video
Extensions window. Pure: it touches no file."""

# --- Version ------------------------------------------------------------
__version__ = "videonames.py 0.0.68"

# --- Version history ----------------------------------------------------
# v0.0.68: Initial: the extensions the program knows and the ones that are ticked (D-017)

KNOWN_EXTENSIONS: tuple[str, ...] = (
    ".3g2", ".3gp", ".asf", ".avi", ".divx", ".dv", ".f4v", ".flv", ".m2t", ".m2ts", ".m2v", ".m4v", ".mkv", ".mod", ".mov",
    ".mp4", ".mpe", ".mpeg", ".mpg", ".mts", ".mxf", ".ogm", ".ogv", ".qt", ".rm", ".rmvb", ".tod", ".ts", ".vob", ".webm",
    ".wmv", ".wtv",
)  # every extension ffmpeg reads for us; the person ticks the ones to use (D-017)

DEFAULT_EXTENSIONS: str = " ".join(KNOWN_EXTENSIONS)  # all of them ticked


def extension_of(name: str) -> str:
    """The extension of a file name, in small letters and with its dot; "" when it has none."""
    dot = name.rfind(".")
    return name[dot:].lower() if dot > 0 else ""


def chosen_extensions(text: str) -> frozenset[str]:
    """The extensions of the Video Extensions window, from the text they are kept in: each one in small letters and with its dot.
    Anything the program does not know is left out, and an empty text gives every extension it knows, so the person can never end
    up unable to add a video (D-017)."""
    known = frozenset(KNOWN_EXTENSIONS)
    picked = frozenset(part if part.startswith(".") else f".{part}" for part in text.lower().split()) & known
    return picked or known


def extensions_text(extensions: frozenset[str]) -> str:
    """The text the ticked extensions are kept in, in the order the program knows them."""
    return " ".join(extension for extension in KNOWN_EXTENSIONS if extension in extensions)


FORMATS_WITH_SOURCE: frozenset[str] = frozenset({"jpg", "png"})  # the picture formats that can hold the video a sheet was made
#                                                                 from; BMP and TIFF keep no such text (D-026 item 5)
