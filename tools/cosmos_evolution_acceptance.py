"""Check the native time controls and imagery against a temporary focus ledger."""
import argparse
import json
from pathlib import Path
from tempfile import TemporaryDirectory
from PySide6.QtTest import QTest
from PySide6.QtWidgets import QApplication
from cosmos_preview import open_archive
from cosmos_fixture import populate
from cosmos_visual_acceptance import capture


def run(folder):
    app = QApplication([])
    folder.mkdir(parents=True,exist_ok=True)
    with TemporaryDirectory() as tmp:
        w,store = open_archive(Path(tmp),populate=lambda s:populate(s,1200))
        d = w.archive.stage.preview
        e = d.evolution
        try:
            QTest.qWait(350)
            assert d.view.isValid() and not d.view.failure
            report = {"backend":d.view.backend,"dates":{}}
            full = d.full_catalog
            for name,value in (("early",0),("middle",e.slider.maximum()//2),("latest",e.slider.maximum())):
                e.slider.setValue(value)
                QTest.qWait(100)
                cutoff = d.parent().h.cutoff.text()
                expected,ms = store.db.execute("SELECT count(*),sum(ms) FROM focus_spans WHERE day<=?",(cutoff,)).fetchone()
                assert len(d.catalog.stars)==expected and sum(s.activity.ms for s in d.catalog.stars.values())==ms
                assert all(s is full.stars[s.key] for s in d.catalog.stars.values())
                report["dates"][cutoff] = {"activities":expected,"effective_ms":ms}
                capture(d,folder,"05-"+name)
            e.speed.setCurrentIndex(1)
            e.play.click()
            QTest.qWait(380)
            assert e.slider.value()>=7
            e.latest()
            assert not e.timer.isActive()
            natural = d.view.grabFramebuffer()
            d.toggle_colors(True)
            assert natural!=d.view.grabFramebuffer()
            d.toggle_map(True)
            capture(d,folder,"05-subject-map")
            d.toggle_map(False)
            d.toggle_colors(False)
            assert natural==d.view.grabFramebuffer()
            d.locate("star",next(iter(full.stars)))
            QTest.qWait(340)
            d.jump_calendar()
            assert w.stats.calendar.selected.isoformat()==min(report["dates"])
            report.update(palette_roundtrip=True,calendar=True,integrity=store.db.execute("PRAGMA integrity_check").fetchone()[0])
            (folder/"phase-05.json").write_text(json.dumps(report,ensure_ascii=False,indent=2)+"\n",encoding="utf-8")
            print(report)
        finally:
            w.close()
            store.db.close()


if __name__=="__main__":
    parser=argparse.ArgumentParser()
    parser.add_argument("--output",required=True,type=Path)
    run(parser.parse_args().output)
