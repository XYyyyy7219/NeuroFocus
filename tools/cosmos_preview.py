"""Launch the desktop preview with an isolated, clearly marked demonstration archive."""
import argparse
import sys
from pathlib import Path
from tempfile import TemporaryDirectory
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from PySide6.QtWidgets import QApplication
from neurofocus.clock import WindowsClock
from neurofocus.config import Settings
from neurofocus.controller import Controller
from neurofocus.storage import Store
from neurofocus.window import Window


def open_archive(root, *, populate=None, gate_a=False):
    store = Store(root/"study.sqlite3")
    if populate is not None:
        populate(store)
    controller = Controller(store,root/"settings.json",Settings(notify=False,audio=False),WindowsClock())
    window = Window(controller)
    window.show()
    window.navigate(3)
    window.archive.tabs.setCurrentIndex(2)
    window.archive.stage.setProperty("fixture",True)
    if gate_a:
        window.archive.stage.open_preview(gate_a=True)
    else:
        window.archive.stage.preview_action.trigger()
    return window,store


def main():
    from cosmos_fixture import populate
    parser = argparse.ArgumentParser()
    parser.add_argument("--count",type=int,default=1800,choices=range(0,10001),metavar="0..10000")
    options = parser.parse_args()
    app = QApplication([])
    app.setStyle("Fusion")
    with TemporaryDirectory(prefix="neurofocus-cosmos-") as tmp:
        window,store = open_archive(Path(tmp),populate=lambda db:populate(db,options.count))
        try:
            return app.exec()
        finally:
            window.close()
            store.db.close()


if __name__ == "__main__":
    sys.exit(main())
