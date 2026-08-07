"""Application entry point."""

from __future__ import annotations

import sys
from pathlib import Path

from PySide6.QtWidgets import QApplication

from scrubber_designer.presentation.main_window import MainWindow


def _load_stylesheet(app: QApplication) -> None:
    qss_paths = [
        Path(__file__).parent / "styles" / "theme.qss",
    ]
    for p in qss_paths:
        if p.exists():
            app.setStyleSheet(p.read_text(encoding="utf-8"))
            return
    try:
        from importlib import resources

        pkg = resources.files("scrubber_designer.presentation.styles")
        app.setStyleSheet((pkg / "theme.qss").read_text(encoding="utf-8"))
    except Exception:
        pass


def main(argv: list[str] | None = None) -> int:
    argv = argv if argv is not None else sys.argv
    app = QApplication(argv)
    app.setApplicationName("Scrubber Designer")
    app.setOrganizationName("ScrubberDesigner")
    _load_stylesheet(app)
    win = MainWindow()
    win.show()
    return app.exec()


if __name__ == "__main__":
    raise SystemExit(main())
