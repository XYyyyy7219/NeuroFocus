"""Native Windows gate-A evidence. All timer writes use a TemporaryDirectory."""
import argparse
import ctypes
import json
import math
import os
import platform
import statistics
import struct
import sys
import tempfile
import time
import zlib
from pathlib import Path
from PySide6.QtCore import QByteArray, QBuffer, QEvent, QIODevice, QPoint, QPointF, Qt
from PySide6.QtGui import QImage, QMouseEvent, QWheelEvent
from PySide6.QtTest import QTest
from PySide6.QtWidgets import QApplication
from cosmos_preview import open_archive
from neurofocus.cosmos_scene import DUST_COUNTS, ENV_COUNTS, SAMPLE_COUNT


def drag(view, button, dx, dy):
    pos = QPoint(220,150)
    QTest.mousePress(view,button,pos=pos)
    end = QPointF(pos+QPoint(dx,dy))
    event = QMouseEvent(QEvent.MouseMove,end,QPointF(view.mapToGlobal(end.toPoint())),
                        Qt.NoButton,button,Qt.NoModifier)
    QApplication.sendEvent(view,event)
    QTest.mouseRelease(view,button,pos=end.toPoint())


def wheel(view, steps):
    pos = QPointF(view.rect().center())
    event = QWheelEvent(pos,QPointF(view.mapToGlobal(pos.toPoint())),QPoint(),QPoint(0,120*steps),
                        Qt.NoButton,Qt.NoModifier,Qt.NoScrollPhase,False)
    QApplication.sendEvent(view,event)


def memory_mib():
    class Counters(ctypes.Structure):
        _fields_ = [("size",ctypes.c_uint32),("faults",ctypes.c_uint32)] + [
            (name,ctypes.c_size_t) for name in ("peak","working","pp","p","pnp","np","page","pmax")]
    counters = Counters()
    counters.size = ctypes.sizeof(counters)
    if ctypes.windll.kernel32.K32GetProcessMemoryInfo(ctypes.c_void_p(-1),ctypes.byref(counters),counters.size):
        return round(counters.working/2**20,1)


def png_chunk(kind,data):
    return struct.pack(">I",len(data))+kind+data+struct.pack(">I",zlib.crc32(kind+data))


def write_motion(path,frames):
    # APNG retains the actual Qt framebuffer pixels with no codec dependency.
    output = bytearray(b"\x89PNG\r\n\x1a\n")
    seq = 0
    for i,img in enumerate(frames):
        buf = QBuffer()
        buf.open(QIODevice.WriteOnly)
        assert img.convertToFormat(QImage.Format_RGB888).save(buf,"PNG")
        data = bytes(buf.data())
        pos = 8
        while pos<len(data):
            size,kind = struct.unpack(">I4s",data[pos:pos+8])
            chunk = data[pos+8:pos+8+size]
            pos += size+12
            if kind == b"IHDR":
                if i==0:
                    output += png_chunk(kind,chunk)
                    output += png_chunk(b"acTL",struct.pack(">II",len(frames),0))
                output += png_chunk(b"fcTL",struct.pack(">IIIIIHHBB",seq,img.width(),img.height(),0,0,1,15,0,0))
                seq += 1
            if kind == b"IDAT":
                if i:
                    output += png_chunk(b"fdAT",struct.pack(">I",seq)+chunk)
                    seq += 1
                else:
                    output += png_chunk(kind,chunk)
    path.write_bytes(output+png_chunk(b"IEND",b""))


def sync_frames(view):
    view.makeCurrent()
    view.gl.glFinish()
    samples = []
    cpu_start,wall_start = time.process_time(),time.perf_counter()
    for _ in range(36):
        began = time.perf_counter()
        view.paintGL()
        view.gl.glFinish()
        samples.append((time.perf_counter()-began)*1000)
    wall = time.perf_counter()-wall_start
    cpu = (time.process_time()-cpu_start)/wall
    error = view.gl.glGetError()
    assert error==0, error
    view.doneCurrent()
    samples.sort()
    return dict(frames=len(samples),median_ms=round(statistics.median(samples),3),
                p95_ms=round(samples[math.ceil(.95*len(samples))-1],3),
                process_core_equivalents=round(cpu,2))


def bench(dest):
    dest.mkdir(parents=True,exist_ok=True)
    app = QApplication([])
    app.setStyle("Fusion")
    with tempfile.TemporaryDirectory(prefix="neurofocus-gate-a-") as tmp:
        start = time.perf_counter()
        w,store = open_archive(Path(tmp),gate_a=True)
        stage = w.archive.stage
        dialog = stage.preview
        v = dialog.view
        QTest.qWait(160)
        if not v.isValid() or not v.frames or v.failure:
            raise RuntimeError(v.failure or "No OpenGL framebuffer")
        report = dict(os=platform.platform(),qt=app.platformName(),device=v.backend,
                      synthetic_stars=SAMPLE_COUNT,real_activities=0,init_ms=round(v.init_ms,2),
                      open_including_settle_ms=round((time.perf_counter()-start)*1000,2),
                      framebuffer=[v.grabFramebuffer().width(),v.grabFramebuffer().height()],
                      dpr=v.devicePixelRatioF(),working_set_mib=memory_mib())
        try:
            def snap(name):
                app.processEvents()
                picture = dialog.grab().toImage()
                assert picture.save(str(dest/(name+".jpg")), "JPG",92)
                return picture

            front = snap("01-overview")
            # Use real Qt input handlers for orbit, pan and dolly, and retain visible results.
            initial_yaw = v.orbit.yaw
            drag(v,Qt.LeftButton,75,-71)
            assert v.orbit.yaw!=initial_yaw
            edge = snap("01-edge")
            assert front!=edge
            drag(v,Qt.RightButton,71,29)
            assert v.orbit.target.length()>.1
            wheel(v,2)
            assert v.orbit.distance<48
            snap("01-pan-zoom")
            QTest.keyClick(v,Qt.Key_Home)
            assert v.orbit.distance==48 and v.orbit.target.isNull()
            frames=[]
            for i in range(32):
                drag(v,Qt.LeftButton,5,-2 if i<22 else 3)
                if 20<=i<27: drag(v,Qt.RightButton,4,1)
                if i in (26,29): wheel(v,1)
                frames.append(v.grabFramebuffer().scaledToWidth(560,Qt.SmoothTransformation))
            write_motion(dest/"01-camera.png",frames)
            del frames, front, edge
            report["quality"]={}
            for scene in (0,1):
                dialog.scene.setCurrentIndex(scene)
                dialog.reset.click()
                if scene: snap("01-surface")
                for i,key in enumerate(("low","medium","high")):
                    dialog.quality.setCurrentIndex(i)
                    v.grabFramebuffer()
                    counts = ENV_COUNTS[i] + (0 if scene else SAMPLE_COUNT+DUST_COUNTS[i])
                    report["quality"][("surface-" if scene else "disk-")+key] = dict(
                        submitted_points=counts,**sync_frames(v))
            report["working_set_after_mib"]=memory_mib()
            # Count completed swap events in a short interactive wall-time sample.
            dialog.scene.setCurrentIndex(0)
            dialog.quality.setCurrentIndex(1)
            swaps=[]
            v.frameSwapped.connect(lambda:swaps.append(time.perf_counter()))
            ctrl=w.ctrl
            begin=time.perf_counter()
            ctrl.start()
            while time.perf_counter()-begin<2.2:
                drag(v,Qt.LeftButton,2,0)
                QTest.qWait(12)
            ctrl.update("ended")
            elapsed=(time.perf_counter()-begin)*1000
            saved=store.db.execute("SELECT sum(focus) FROM days").fetchone()[0]
            assert abs(saved-elapsed)<100, (saved,elapsed)
            assert len(swaps)>2
            report.update(interactive_swaps=len(swaps),interactive_swaps_per_s=round((len(swaps)-1)/(swaps[-1]-swaps[0]),1),
                          timer_wall_ms=round(elapsed,2),timer_saved_ms=saved)
            for name,action in (("idle",lambda:None),("minimized",dialog.showMinimized),("hidden",dialog.hide)):
                action()
                QTest.qWait(200)
                before=v.frames
                cpu=time.process_time()
                QTest.qWait(600)
                report[name] = dict(sample_ms=600,repaints=v.frames-before,
                                    process_cpu_ms=round((time.process_time()-cpu)*1000,1))
            assert report["hidden"]["repaints"]==0
            dialog.showNormal()
            dialog.show_failure("隔离验收模拟驱动失败")
            assert dialog.canvas.currentWidget() is dialog.error and dialog.back.isEnabled()
            dialog.back.click()
            app.sendPostedEvents(None,QEvent.DeferredDelete)
            assert stage.preview is None and stage.isVisible()
            stage.preview_action.trigger()
            QTest.qWait(150)
            assert stage.preview.view.isValid() and stage.preview.view.frames
            stage.preview.close()
            app.sendPostedEvents(None,QEvent.DeferredDelete)
            report["fallback_and_reopen"]=True
            report["database_integrity"]=store.db.execute("PRAGMA integrity_check").fetchone()[0]
            assert report["database_integrity"]=="ok"
            (dest/"phase-01.json").write_text(json.dumps(report,ensure_ascii=False,indent=2)+"\n",encoding="utf-8")
            print(json.dumps(report,ensure_ascii=False),flush=True)
        finally:
            w.close()
            store.db.close()


if __name__=="__main__":
    parser=argparse.ArgumentParser()
    parser.add_argument("--output",type=Path,required=True)
    bench(parser.parse_args().output)
