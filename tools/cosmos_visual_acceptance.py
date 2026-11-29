"""Gate B. Render temporary archives at six sizes and record the same star across scales."""
import argparse
import json
import math
from pathlib import Path
import platform
import tempfile
from time import perf_counter
from PySide6.QtCore import QEvent,Qt
from PySide6.QtGui import QColor,QFont,QImage,QPainter
from PySide6.QtTest import QTest
from PySide6.QtWidgets import QApplication
from cosmos_acceptance import drag, memory_mib, sync_frames, write_motion
from cosmos_fixture import populate
from cosmos_preview import open_archive
from neurofocus.cosmos_catalog import FORMS


def capture(dialog,folder,name):
    QApplication.processEvents()
    img = dialog.grab().toImage()
    assert not img.isNull() and img.save(str(folder/(name+".jpg")),"JPG",91)
    return img


def angle(view,galaxy,local_direction):
    direction = [a-b for a,b in zip(galaxy.to_world(local_direction),galaxy.center)]
    view.orbit.yaw = math.atan2(direction[0],direction[2])
    view.orbit.pitch = math.asin(max(-1.,min(1.,direction[1])))
    view.fit_view()


def gallery(panels,folder):
    image = QImage(1296,620,QImage.Format_RGB32)
    image.fill(QColor("#0b111b"))
    p = QPainter(image)
    p.setFont(QFont("Microsoft YaHei UI",11))
    p.setPen(QColor("#c9c4b6"))
    for i,(name,frame) in enumerate(panels):
        x,y = (i%3)*432,(i//3)*310
        small=frame.scaled(426,273,Qt.KeepAspectRatio,Qt.SmoothTransformation)
        p.drawImage(x+(432-small.width())//2,y,small)
        p.drawText(x+15,y+296,name)
    p.end()
    assert image.save(str(folder/"03-forms.jpg"),"JPG",91)


def render_large(w,db,folder,results):
    stage = w.archive.stage
    d = stage.preview
    v = d.view
    d.quality.setCurrentIndex(2)
    panels = []
    for key,g in sorted(d.catalog.galaxies.items()):
        d.scene.setCurrentIndex(d.scene.findData(key))
        assert len(v.volume.stars)==len(d.catalog.by_tag[key])
        if g.form in (0,1): angle(v,g,(0,1,0))
        frame=v.grabFramebuffer()
        panels.append((g.name+"   /   "+FORMS[g.form],frame))
        if g.form==0:
            capture(d,folder,"03-spiral-face")
            angle(v,g,(1,0,0))
            capture(d,folder,"03-spiral-edge")
            angle(v,g,(.6,.8,0))
            capture(d,folder,"03-spiral-oblique")
    gallery(panels,folder)
    d.scene.setCurrentIndex(0)
    assert len(v.volume.stars)==10000
    capture(d,folder,"03-universe")
    results["disk_high"]=sync_frames(v)
    d.scene.setCurrentIndex(1)
    # Choose an actual member of the visible archive and point the same camera at it for each image.
    star=next(s for s in v.volume.stars if s.color[1]<.88 and s.topic)
    d.star_index=v.volume.stars.index(star)
    d.observe.click()
    assert v.anchor is star
    results["observed_key"]=star.key
    results["distances_in_star_radii"]={}
    for name,radii in (("far",750),("mid",38),("near",8.4),("photosphere",3.9)):
        v.focus_star(star,radii)
        results["distances_in_star_radii"][name]=radii
        capture(d,folder,"03-"+name)
    results["surface_high"]=sync_frames(v)
    static=v.grabFramebuffer()
    QTest.qWait(180)
    assert static==v.grabFramebuffer()
    d.motion.click()
    assert v.animation.isActive()
    frames=[]
    for i in range(32):
        QTest.qWait(95)
        if i>=18: drag(v,Qt.LeftButton,3,0)
        frames.append(v.grabFramebuffer().scaledToWidth(500,Qt.SmoothTransformation))
    assert frames[0]!=frames[12]  # stationary camera, only material time changes
    write_motion(folder/"03-stellar-motion.png",frames)
    d.showMinimized()
    QTest.qWait(170)
    assert not v.animation.isActive()
    d.showNormal()
    QTest.qWait(120)
    assert v.animation.isActive()
    d.motion.click()
    still=v.grabFramebuffer()
    QTest.qWait(250)
    assert still==v.grabFramebuffer()
    cells=db.db.execute("SELECT sum(ms) FROM focus_spans").fetchone()[0]
    assert sum(s.activity.ms for s in d.catalog.stars.values())==cells
    results.update(working_set_mib=memory_mib(),sample_effective_ms=cells,
                   motion_off_static=True,minimize_stops_motion=True,independent_frames=len(frames))
    # Verify the desktop timer on the same GUI thread during expensive close-up animation.
    d.motion.click()
    begin=perf_counter()
    w.ctrl.start()
    while perf_counter()-begin < 1.5:
        drag(v,Qt.LeftButton,1,0)
        QTest.qWait(22)
    w.ctrl.update("ended")
    elapsed=(perf_counter()-begin)*1000
    actual=db.db.execute("SELECT sum(ms) FROM focus_spans").fetchone()[0]-cells
    assert abs(elapsed-actual)<100,(elapsed,actual)
    results.update(timer_wall_ms=round(elapsed,2),timer_recorded_ms=actual)
    d.motion.click()
    d.reset.click()
    assert v.anchor is None
    results["integrity"]=db.db.execute("PRAGMA integrity_check").fetchone()[0]


def run(folder):
    app=QApplication([])
    app.setStyle("Fusion")
    folder.mkdir(parents=True,exist_ok=True)
    report={"platform":platform.platform(),"samples":[]}
    for n in (0,1,10,100,1000,10000):
        with tempfile.TemporaryDirectory() as tmp:
            began=perf_counter()
            w,store=open_archive(Path(tmp),populate=lambda db:populate(db,n))
            try:
                d=w.archive.stage.preview
                v=d.view
                QTest.qWait(160)
                assert v.frames and v.isValid() and not v.failure, v.failure
                assert len(d.catalog.stars)==len(v.volume.stars)==n
                report["samples"].append({"rows":n,"open_with_seed_and_settle_ms":round((perf_counter()-began)*1000,1)})
                if n in (0,1,10):
                    capture(d,folder,"03-sparse-"+str(n))
                if n==10000:
                    report.update(backend=v.backend,dpr=v.devicePixelRatioF(),
                                  viewport=[v.grabFramebuffer().width(),v.grabFramebuffer().height()])
                    render_large(w,store,folder,report)
                v.makeCurrent()
                assert v.gl.glGetError()==0
                v.doneCurrent()
            finally:
                d.close()
                app.sendPostedEvents(None,QEvent.DeferredDelete)
                w.close()
                store.db.close()
                w.deleteLater()
                app.sendPostedEvents(None,QEvent.DeferredDelete)
    (folder/"phase-03.json").write_text(json.dumps(report,ensure_ascii=False,indent=2)+"\n",encoding="utf-8")
    print(report,flush=True)


if __name__=="__main__":
    parser=argparse.ArgumentParser()
    parser.add_argument("--output",type=Path,required=True)
    run(parser.parse_args().output)
