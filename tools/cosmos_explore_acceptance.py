"""Exercise the production 3D desktop navigation with a disposable archive."""
import argparse
import json
from pathlib import Path
from tempfile import TemporaryDirectory
from time import perf_counter

from PySide6.QtCore import QPoint,Qt
from PySide6.QtGui import QVector3D
from PySide6.QtTest import QTest
from PySide6.QtWidgets import QApplication
from cosmos_preview import open_archive
from cosmos_fixture import populate
from cosmos_visual_acceptance import capture
from neurofocus.cosmos_search import ArchiveSearch


def run(folder):
    app = QApplication([])
    app.setStyle("Fusion")
    folder.mkdir(parents=True,exist_ok=True)
    with TemporaryDirectory() as tmp:
        w,store = open_archive(Path(tmp),populate=lambda db:populate(db,10000))
        d = w.archive.stage.preview
        v = d.view
        QTest.qWait(350)
        try:
            assert v.isValid() and not v.failure and len(v.volume.stars)==10000
            report = {"backend":v.backend,"activities":len(v.volume.stars)}
            started = perf_counter()
            v.star_at(QPoint(1,1))
            report["first_pick_ms"] = round((perf_counter()-started)*1000,3)
            started = perf_counter()
            for i in range(400): v.star_at(QPoint(i,i%90))
            report["cached_pick_mean_ms"] = round((perf_counter()-started)*1000/400,4)
            start_pose = v.orbit.copy()
            search = ArchiveSearch(d)
            search.query.setText("广义坐标")
            started = perf_counter()
            search.refresh()
            report["search_ms"] = round((perf_counter()-started)*1000,3)
            report["search_matches"] = len(search.keys)
            assert search.keys and search.keys[0][0]=="scope"
            _,topic = search.keys[0]
            search.close()
            d.navigate(topic[:1])
            QTest.qWait(380)
            subject_pose = v.orbit.copy()
            d.navigate(topic)
            assert v.flight.state()==v.flight.State.Running
            QTest.qWait(380)
            capture(d,folder,"04-topic")
            assert len(v.volume.stars)>1
            star = v.volume.stars[len(v.volume.stars)//2]
            def projected(s):
                p = v.orbit.matrix(v.width(),v.height()).map(QVector3D(*s.position))
                return QPoint(round((1+p.x())*v.width()/2),round((1-p.y())*v.height()/2))
            pos = projected(star)
            expected = v.star_at(pos)
            assert expected is not None
            QTest.mouseClick(v,Qt.LeftButton,pos=pos)
            assert d.selected_key==expected.key
            QTest.mouseDClick(v,Qt.LeftButton,pos=pos)
            QTest.qWait(400)
            assert v.anchor.key==expected.key and d.panel.isVisible()
            assert expected.topic in d.note.toPlainText()
            capture(d,folder,"04-journal")
            QTest.keyClick(v,Qt.Key_F9)
            assert d.clean and not d.panel.isVisible()
            capture(d,folder,"04-clean")
            QTest.keyClick(v,Qt.Key_Escape)
            assert not d.clean
            for _ in range(2):
                QTest.keyClick(v,Qt.Key_Escape)
                QTest.qWait(370)
            assert d.scope==topic[:1] and v.orbit==subject_pose
            QTest.keyClick(v,Qt.Key_Escape)
            QTest.qWait(370)
            assert d.scope==() and v.orbit==start_pose
            d.navigate(topic)
            QTest.mousePress(v,Qt.LeftButton,pos=QPoint(120,120))
            assert v.flight.state()==v.flight.State.Stopped
            QTest.mouseRelease(v,Qt.LeftButton,pos=QPoint(120,120))
            report.update(restore=True,interrupt=True,log=True,pure_view=True,
                          integrity=store.db.execute("PRAGMA integrity_check").fetchone()[0])
            (folder/"phase-04.json").write_text(json.dumps(report,indent=2,ensure_ascii=False)+"\n",encoding="utf-8")
            print(report)
        finally:
            d.close()
            w.close()
            store.db.close()


if __name__=="__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--output",type=Path,required=True)
    run(parser.parse_args().output)
