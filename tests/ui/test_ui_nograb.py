"""L-10: Qt gets -nograb at every start, so no open dropdown or menu takes the keyboard of the whole desktop."""
import sys

import pytest

from chrono_thumbnails.ui import app


class Started(Exception):
    """Stops main() right after Qt got its arguments."""


def test_qt_gets_nograb_at_every_start_and_the_programs_own_arguments_stay_as_they_are(monkeypatch: pytest.MonkeyPatch) -> None:
    given: list[list[str]] = []

    def application(arguments: list[str]) -> None:
        given.append(list(arguments))
        raise Started

    monkeypatch.setattr(sys, "argv", ["chrono-thumbnails", "/videos/a.mp4"])
    monkeypatch.setattr(app, "QApplication", application)
    with pytest.raises(Started):
        app.main()
    assert given == [["chrono-thumbnails", "/videos/a.mp4", "-nograb"]]
    assert sys.argv == ["chrono-thumbnails", "/videos/a.mp4"]  # the program reads its own arguments from here: no -nograb among them
