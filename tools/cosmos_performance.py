"""Native archive quality matrix and timed concurrent focus session. Writes only fixtures."""
import argparse
import json
import platform
from pathlib import Path
from statistics import median
from tempfile import TemporaryDirectory
from time import perf_counter,process_time
from PySide6.QtCore import QEvent,QPoint,Qt
from PySide6.QtTest import QTest
from PySide6.QtWidgets import QApplication
from cosmos_preview import open_archive
from cosmos_fixture import populate
from cosmos_acceptance import drag,memory_mib,sync_frames
from cosmos_visual_acceptance import capture


def sample_sleep(view,ms):
    frames,cpu,wall = view.frames,process_time(),perf_counter()
    QTest.qWait(ms)
    dt = perf_counter()-wall
    return {"seconds":round(dt,3),"frames":view.frames-frames,
            "process_cores":round((process_time()-cpu)/dt,3)}


def soak(w,store,d,seconds):
    v = d.view
    w.ctrl.start()
    began = perf_counter()
    cpu = process_time()
    memory,frames = [],v.frames
    while perf_counter()-began < seconds:
        drag(v,Qt.LeftButton,2,0)
        QTest.qWait(110)
        memory.append(memory_mib())
    w.ctrl.update("ended")
    dt = perf_counter()-began
    learned = store.db.execute("SELECT sum(ms) FROM focus_spans WHERE sid=(SELECT max(id) FROM sessions)").fetchone()[0]
    assert abs(dt*1000-learned)<180,(learned,dt)
    return {"seconds":round(dt,3),"recorded_ms":learned,"frames":v.frames-frames,
            "process_cores":round((process_time()-cpu)/dt,3),
            "working_set_mib_first_median_last":[memory[0],median(memory),memory[-1]]}


def run(folder,seconds):
    app = QApplication([])
    app.setStyle("Fusion")
    folder.mkdir(parents=True,exist_ok=True)
    report = {"system":platform.platform(),"sizes":{}}
    for n in (0,1,10,100,1000,10000):
        with TemporaryDirectory() as tmp:
            began = perf_counter()
            w,store = open_archive(Path(tmp),populate=lambda db:populate(db,n))
            d = w.archive.stage.preview
            v = d.view
            try:
                QTest.qWait(200)
                assert v.isValid() and not v.failure
                record = {"open_including_fixture_and_settle_ms":round((perf_counter()-began)*1000,1)}
                report["sizes"][n] = record
                for quality in range(3):
                    before = perf_counter()
                    d.quality.setCurrentIndex(quality)
                    v.grabFramebuffer()
                    change = (perf_counter()-before)*1000
                    assert len(v.volume.stars)==n
                    record[quality] = dict(render_size=v.render_size,switch_and_capture_ms=round(change,3),**sync_frames(v))
                if n==10000:
                    report.update(backend=v.backend,dpr=v.devicePixelRatioF())
                    for kind,pos in (("empty",QPoint(1,1)),("middle",QPoint(v.width()//2,v.height()//2))):
                        v.picker_state = None
                        began = perf_counter()
                        v.star_at(pos)
                        record["pick_"+kind+"_ms"] = round((perf_counter()-began)*1000,3)
                    d.observe.click()
                    QTest.qWait(350)
                    for q in range(3):
                        d.quality.setCurrentIndex(q)
                        capture(d,folder,f"06-quality-{q}")
                        record[q]["surface"] = sync_frames(v)
                    d.motion.click()
                    report["moving"] = sample_sleep(v,1000)
                    d.showMinimized()
                    QTest.qWait(150)
                    report["minimized"] = sample_sleep(v,1200)
                    assert not v.animation.isActive() and report["minimized"]["frames"]==0
                    d.showNormal()
                    QTest.qWait(180)
                    assert v.animation.isActive()
                    # Preserve the chosen archive object while the core timer records in the same application.
                    report["soak"] = soak(w,store,d,seconds)
                    d.hide()
                    QTest.qWait(150)
                    report["hidden"] = sample_sleep(v,1200)
                    assert report["hidden"]["frames"]==0
                    d.close()
                    app.sendPostedEvents(None,QEvent.DeferredDelete)
                    w.archive.stage.open_preview()
                    QTest.qWait(220)
                    d = w.archive.stage.preview
                    assert d.view.isValid() and not d.view.failure and d.view.frames>0
                    report["recreated_context"] = True
                    report["integrity"] = store.db.execute("PRAGMA integrity_check").fetchone()[0]
            finally:
                d.close()
                app.sendPostedEvents(None,QEvent.DeferredDelete)
                w.close()
                store.db.close()
                w.deleteLater()
                app.sendPostedEvents(None,QEvent.DeferredDelete)
        (folder/"phase-06.json").write_text(json.dumps(report,indent=2)+"\n",encoding="utf-8")
        print("verified",n,flush=True)


if __name__=="__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--output",type=Path,required=True)
    parser.add_argument("--seconds",type=int,default=120,choices=range(1,181),metavar="1..180")
    args = parser.parse_args()
    run(args.output,args.seconds)
