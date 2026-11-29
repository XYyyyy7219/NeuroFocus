"""Verify archive totals and the six geometries in the native Windows application."""
import argparse
import json
from pathlib import Path
from tempfile import TemporaryDirectory
from PySide6.QtTest import QTest
from PySide6.QtWidgets import QApplication
from cosmos_preview import open_archive
from cosmos_fixture import populate
from neurofocus.cosmos_catalog import FORMS


def run(folder):
    app = QApplication([])
    app.setStyle("Fusion")
    folder.mkdir(parents=True,exist_ok=True)
    with TemporaryDirectory() as tmp:
        window,store = open_archive(Path(tmp),populate=lambda db:populate(db,600))
        try:
            dialog = window.archive.stage.preview
            view = dialog.view
            QTest.qWait(180)
            assert view.isValid() and view.frames and not view.failure
            catalog = dialog.catalog
            assert len(catalog.stars)==600 and len(catalog.galaxies)==6
            assert {s.activity.mode_name for s in catalog.stars.values()}=={"NeuroFocus","Deep Work","Pomodoro","Flowtime","我的专注"}
            focus = store.db.execute("SELECT sum(focus) FROM days").fetchone()[0]
            assert sum(s.activity.ms for s in catalog.stars.values())==focus
            assert dialog.grab().save(str(folder/"02-archive.jpg"),"JPG",92)
            for tag,galaxy in catalog.galaxies.items():
                dialog.scene.setCurrentIndex(dialog.scene.findData(tag))
                assert len(view.volume.stars)==100
                assert all(s.key[-1]==tag for s in view.volume.stars)
                assert not view.grabFramebuffer().isNull()
            dialog.scene.setCurrentIndex(0)
            assert set(s.key for s in view.volume.stars)==set(catalog.stars)
            report=dict(stars=600,galaxies=6,forms=list(FORMS),effective_ms=focus,
                        topics=len(catalog.topics),backend=view.backend,modes=5,
                        database=store.db.execute("PRAGMA integrity_check").fetchone()[0])
            assert report["database"]=="ok"
            (folder/"phase-02.json").write_text(json.dumps(report,ensure_ascii=False,indent=2)+"\n",encoding="utf-8")
            print(report)
        finally:
            window.close()
            store.db.close()


if __name__=="__main__":
    parser=argparse.ArgumentParser()
    parser.add_argument("--output",type=Path,required=True)
    run(parser.parse_args().output)
