"""Sustained foreground/background timing on Windows using a disposable archive."""
import argparse
import json
import os
from pathlib import Path
from statistics import median
from tempfile import TemporaryDirectory
from time import perf_counter

from PySide6.QtCore import QEvent
from PySide6.QtTest import QTest
from PySide6.QtWidgets import QApplication
from cosmos_preview import open_archive
from cosmos_fixture import populate
from cosmos_acceptance import memory_mib


def run(output,seconds):
    app = QApplication([])
    app.setStyle("Fusion")
    output.mkdir(parents=True,exist_ok=True)
    with TemporaryDirectory() as tmp:
        window,store = open_archive(Path(tmp),populate=lambda db:populate(db,1000))
        dialog = window.archive.stage.preview
        view = dialog.view
        try:
            QTest.qWait(300)
            assert view.frames and view.isValid() and not view.failure
            dialog.quality.setCurrentIndex(2)
            dialog.observe.click()
            dialog.motion.click()
            dialog.cloud_action.setChecked(True)
            QTest.qWait(350)
            (output/"soak.pid").write_text(str(os.getpid()),encoding="ascii")
            window.ctrl.start()
            session = window.ctrl.sid
            start = perf_counter()
            samples = []
            for step in range(10):
                if step==5:
                    dialog.showMinimized()
                if step==7:
                    dialog.showNormal()
                    dialog.raise_()
                    dialog.activateWindow()
                QTest.qWait(120)
                first = view.frames
                deadline = start+(step+1)*seconds/10
                while perf_counter()<deadline:
                    QTest.qWait(max(1,min(200,int((deadline-perf_counter())*1000))))
                samples.append(dict(step=step+1,minimized=dialog.isMinimized(),visible=view.isVisible(),
                                    timer_active=view.animation.isActive(),exposed=dialog.windowHandle().isExposed(),
                                    size=[view.width(),view.height()],frames=view.frames-first,
                                    working_set_mib=memory_mib()))
            window.ctrl.update("ended")
            elapsed = (perf_counter()-start)*1000
            ms = store.db.execute("SELECT sum(ms) FROM focus_spans WHERE sid=?",(session,)).fetchone()[0]
            # The first micro-rest can occur after three minutes and is part of the timer's cycle.
            micro = store.db.execute("SELECT coalesce(sum(micro),0) FROM days WHERE sid=?",(session,)).fetchone()[0]
            report = dict(backend=view.backend,elapsed_ms=round(elapsed),focus_ms=ms,micro_ms=micro,
                          samples=samples,working_set_median_mib=median(s["working_set_mib"] for s in samples),
                          integrity=store.db.execute("PRAGMA integrity_check").fetchone()[0])
            (output/"phase-07-soak.json").write_text(json.dumps(report,indent=2)+"\n",encoding="utf-8")
            print(report,flush=True)
            assert abs(ms+micro-elapsed)<300
            assert all(s["frames"]==0 if s["minimized"] else s["frames"]>0 for s in samples),samples
        finally:
            dialog.close()
            app.sendPostedEvents(None,QEvent.DeferredDelete)
            window.close()
            store.db.close()


if __name__=="__main__":
    parser=argparse.ArgumentParser()
    parser.add_argument("--output",type=Path,required=True)
    parser.add_argument("--seconds",type=int,default=300,choices=range(30,3601),metavar="30..3600")
    args=parser.parse_args()
    run(args.output,args.seconds)
