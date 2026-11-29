"""Launch the real NeuroFocus archive with a disposable database for gate A."""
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


def open_archive(root):
    store = Store(root/"study.sqlite3")
    controller = Controller(store,root/"settings.json",Settings(notify=False,audio=False),WindowsClock())
    window = Window(controller)
    window.show()
    window.navigate(3)
    window.archive.tabs.setCurrentIndex(2)
    window.archive.stage.preview_action.trigger()
    return window,store


def main():
    app = QApplication([])
    app.setStyle("Fusion")
    with TemporaryDirectory(prefix="neurofocus-cosmos-") as tmp:
        window,store = open_archive(Path(tmp))
        try:
            return app.exec()
        finally:
            window.close()
            store.db.close()


if __name__ == "__main__":
    sys.exit(main())
