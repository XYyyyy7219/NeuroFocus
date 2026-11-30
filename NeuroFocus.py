import json
import os
import sys
import tempfile
import traceback
from pathlib import Path
from PySide6.QtCore import QLockFile, QTimer
from PySide6.QtWidgets import QApplication, QMessageBox
from neurofocus.clock import WindowsClock
from neurofocus.config import load
from neurofocus.controller import Controller
from neurofocus.storage import Store
from neurofocus.window import Window


def verify_cosmos(window, activity, output):
    """Exercise the packaged Qt plugins and shaders against the isolated smoke ledger."""
    from PySide6.QtCore import QEvent, QEventLoop
    def wait_for_events(milliseconds):
        loop = QEventLoop()
        QTimer.singleShot(milliseconds,loop.quit)
        loop.exec()

    archive = window.archive
    app = QApplication.instance()
    expected = {a.key:a.ms for a in archive.cut_rows if a.ms>0}
    before = archive.db.total_changes
    archive.stage.preview_action.trigger()
    dialog = archive.stage.preview
    assert dialog is not None
    app.processEvents()
    view = dialog.view
    assert view.isValid() and not view.failure, view.failure or "OpenGL context unavailable"
    assert {k:s.activity.ms for k,s in dialog.catalog.stars.items()}==expected
    dialog.locate("star",activity.key)
    view.flight.stop()
    if view.flight_to is not None:
        view.finish_flight()
    app.processEvents()
    assert view.anchor.key==activity.key and dialog.panel.isVisible()
    assert activity.note[0] in dialog.note.toPlainText()
    buffers = []
    for index in range(3):
        # Exercise the renderer without persisting a display preference in the smoke store.
        view.set_quality(index)
        image = view.grabFramebuffer()
        assert not image.isNull() and not view.failure
        buffers.append(list(view.render_size))
    assert buffers[0][0]<buffers[1][0]<buffers[2][0]
    dialog.motion.click()
    dialog.showMinimized()
    wait_for_events(180)
    first = view.frames
    wait_for_events(250)
    assert view.frames==first and not view.animation.isActive()
    dialog.showNormal()
    dialog.raise_()
    dialog.activateWindow()
    wait_for_events(350)
    first = view.frames
    wait_for_events(550)
    resumed_frames = view.frames-first
    assert resumed_frames>0 and view.animation.isActive(), "No frames after restore"
    dialog.motion.click()
    assert dialog.grab().save(str(output/"cosmos-exe.jpg"),"JPG",91)
    dialog.toggle_clean()
    app.processEvents()
    assert dialog.clean and not dialog.panel.isVisible()
    assert view.grabFramebuffer().save(str(output/"cosmos-export.png"))
    # Inject a diagnostic after successful native rendering to verify the recovery controls.
    dialog.show_failure("隔离验收：模拟图形上下文不可用")
    app.processEvents()
    assert dialog.back.isVisible() and dialog.canvas.currentWidget() is dialog.error
    assert dialog.grab().save(str(output/"cosmos-fallback.jpg"),"JPG",88)
    backend = view.backend
    dialog.back.click()
    app.sendPostedEvents(None,QEvent.DeferredDelete)
    assert archive.stage.preview is None and archive.stage.isVisible()
    assert archive.db.total_changes==before
    assert archive.db.execute("PRAGMA integrity_check").fetchone()==("ok",)
    return dict(backend=backend,activities=len(expected),effective_ms=sum(expected.values()),
                render_sizes=buffers,journal=True,clean_export=True,simulated_fallback=True,
                minimized_frames=0,resumed_frames=resumed_frames)


def run():
    smoke = len(sys.argv)==3 and sys.argv[1]=="--smoke-test"
    qa = Path(sys.argv[2]).resolve() if smoke else None
    temp = tempfile.TemporaryDirectory() if smoke else None
    program_dir = Path(sys.executable if getattr(sys,"frozen",False) else __file__).resolve().parent
    data = Path(temp.name) if smoke else program_dir / "data"
    app=QApplication([sys.argv[0]])
    app.setApplicationName("NeuroFocus")
    app.setStyle("Fusion")
    app.setQuitOnLastWindowClosed(False)
    try:
        data.mkdir(parents=True,exist_ok=True)
        lock=QLockFile(str(data/"instance.lock"))
        lock.setStaleLockTime(0)
        if not lock.tryLock(0):
            QMessageBox.information(None,"NeuroFocus","程序已在运行，可从系统托盘打开主窗口。")
            return 0
        path=data/"settings.json"
        try:
            settings=load(path)
        except (ValueError,TypeError,AttributeError):
            from neurofocus.config import Settings
            from time import time_ns
            backup=data/f"settings-invalid-{time_ns()}.json"
            path.rename(backup)
            settings=Settings()
            QMessageBox.information(None,"设置已恢复","原设置文件无法读取，已保留备份并恢复默认值。")
        store=Store(data/"study.sqlite3")
        controller=Controller(store,path,settings,WindowsClock())
        w=Window(controller)
        w.show()
        if smoke:
            qa.mkdir(parents=True,exist_ok=True)
            def verify():
                try:
                    app.processEvents()
                    assert w.isVisible()
                    assert w.home_passage.isVisible() and w.home_passage.entry.text
                    assert w.home_passage.entry.source.author=="NeuroFocus"
                    assert sum(e.reviewed and e.text is None for e in w.library.entries.values())==28
                    assert w.grab().save(str(qa/"reading-home-light.png"))
                    w.grab().save(str(qa/"windows-light.png"))
                    w.main_btn.click()
                    assert controller.engine.phase=="focus"
                    w.main_btn.click()
                    assert controller.engine.paused
                    w.main_btn.click()
                    assert not controller.engine.paused
                    w.mini_btn.click()
                    assert w.mini.isVisible() and not w.isVisible()
                    w.restore()
                    if w.tray.isSystemTrayAvailable():
                        w.showMinimized()
                        app.processEvents()
                        app.processEvents()
                        assert not w.isVisible()
                        assert controller.engine.phase=="focus" and not controller.engine.paused
                        w.restore()
                    w.configure(dark=True,pinned=True)
                    assert w.pin_btn.isChecked()
                    assert w.home_passage.isVisible() and w.ctrl.sid is not None
                    assert w.grab().save(str(qa/"reading-focus-dark.png"))
                    w.grab().save(str(qa/"windows-dark.png"))
                    w.navigate(2)
                    w.prefs.fields["volume"].setValue(37)
                    assert load(path).volume==37
                    w.advance("ended")
                    w.navigate(1)
                    assert w.stats.table.rowCount()==1
                    store.export(qa/"smoke.csv")
                    # Only the isolated smoke-test database receives these example spans.
                    from time import time_ns
                    from neurofocus.engine import Entry
                    wall=time_ns()//1_000_000
                    tag_a=store.tags.save("数学","#467D68")
                    tag_b=store.tags.save("英语","#BA8056")
                    sid=store.start(wall-600000)
                    store.checkpoint(sid,[Entry("focus",wall-600000,420000)],wall-180000,tag_id=tag_a)
                    store.checkpoint(sid,[Entry("focus",wall-180000,180000,1)],wall,"ended",tag_b)
                    w.refresh_tags()
                    w.tag_picker.activated.emit(w.tag_picker.findData(tag_b))
                    assert controller.tag_id==tag_b
                    w.stats.tabs.setCurrentIndex(1)
                    dist=w.stats.distribution
                    dist.range.setCurrentText("全部")
                    assert dist.ring.total>=600000 and dist.table.rowCount()>=2
                    assert any(tag.id==tag_a and ms==420000 for tag,ms,_,__ in dist.ring.rows)
                    w.grab().save(str(qa/"tags-dark.png"))
                    w.configure(dark=False)
                    w.resize(780,660)
                    app.processEvents()
                    w.grab().save(str(qa/"tags-light.png"))
                    dist.trend.mode.setCurrentText("月")
                    store.export(qa/"tags.json")
                    exported=json.loads((qa/"tags.json").read_text(encoding="utf-8"))
                    assert sum(x["ms"] for x in exported["focus_spans"])==dist.ring.total
                    w.stats.tabs.setCurrentWidget(w.stats.calendar)
                    cal=w.stats.calendar
                    assert cal.data.ms>=600000
                    cal.filter={tag_a}
                    cal.refresh()
                    assert cal.data.ms==420000
                    cal.filter=None
                    cal.refresh()
                    w.resize(1000,820)
                    app.processEvents()
                    w.grab().save(str(qa/"calendar-light.png"))
                    w.configure(dark=True)
                    app.processEvents()
                    w.grab().save(str(qa/"calendar-dark.png"))
                    from datetime import datetime,date,timedelta
                    from neurofocus.history import activities,save_note
                    h=w.archive
                    for i in range(16):
                        d=date.today()-timedelta(days=i//4)
                        at=int(datetime(d.year,d.month,d.day,8+(i%4)*2).timestamp()*1000)
                        span=(22+i)*60000
                        key=store.start(at)
                        store.checkpoint(key,[Entry("focus",at,span)],at+span,"ended",tag_a)
                        a=activities(store.db,key)[0]
                        if i%3:
                            save_note(store.db,a.key,("特征值与特征向量","用一个二阶矩阵验证了推导。","","从例题三继续","良好"))
                    h.open_day(date.today())
                    w.configure(dark=False)
                    app.processEvents()
                    assert h.timeline.rows
                    w.grab().save(str(qa/"learning-timeline.png"))
                    h.tabs.setCurrentIndex(1)
                    h.query.setText("二阶")
                    assert h.model.rowCount()==10
                    app.processEvents()
                    w.grab().save(str(qa/"learning-journal.png"))
                    h.jump_sky()
                    app.processEvents()
                    assert len(h.sky.nodes)==10
                    from neurofocus.starlight import texture
                    assert not texture("deep-field.jpg").isNull() and not texture("spiral.png").isNull()
                    assert h.stage.isVisible() and h.stage.detail_key==h.current
                    h.sky.set_low(True)
                    from neurofocus.stellar import relief
                    assert not relief().isNull()
                    a=h.items[h.current]
                    h.sky.enter((a.tag,a.note[0].strip(),a.key))
                    app.processEvents()
                    assert h.sky.observing==a.key and h.stage.panel.isVisible()
                    assert w.grab().save(str(qa/"stellar-observation.png"))
                    h.sky.ascend()
                    assert h.sky.observing is None
                    h.sky.enter(())
                    app.processEvents()
                    assert h.sky.size()==w.centralWidget().size()
                    assert h.stage.passage.isVisible() and "starMap" in h.stage.passage.entry.scenes
                    assert w.grab().save(str(qa/"reading-sky.png"))
                    from neurofocus.reading_ui import Collection
                    collection=Collection(w)
                    collection.search.setText("夕阳与北辰")
                    collection.show()
                    app.processEvents()
                    assert collection.current().id=="NF-V01-010" and not collection.enabled.isEnabled()
                    assert collection.grab().save(str(qa/"reading-library.png"))
                    collection.close()
                    w.grab().save(str(qa/"learning-universe.png"))
                    assert h.sky.export(str(qa/"universe-export.png"))
                    cosmos=verify_cosmos(w,a,qa)
                    w.navigate(0)
                    from dataclasses import replace
                    custom=replace(controller.profiles.create(),name="打包验证")
                    controller.save_profile(custom)
                    for mode in ("neuro","pomo","deep","flow",custom.id):
                        controller.profiles.select(mode)
                        w.render()
                        w.main_btn.click()
                        assert controller.engine.config.id==mode
                        assert (w.dial.state[2] is None)==(mode=="flow")
                        w.advance("ended")
                        w.render()
                    w.navigate(1)
                    w.stats.tabs.setCurrentWidget(w.stats.mode_stats)
                    assert w.stats.mode_stats.table.rowCount()>=1
                    report=dict(success=True,platform=app.platformName(),focus_engine=True,cosmos=cosmos,
                                calendar=True,archive=True,immersive_sky=True,deep_sky=True,literature=True,
                                frozen=getattr(sys,"frozen",False),history_rows=1,tag_distribution=True,
                                tray_available=w.tray.isSystemTrayAvailable())
                except Exception:
                    report=dict(success=False,error=traceback.format_exc())
                (qa/"smoke.json").write_text(json.dumps(report,indent=2),encoding="utf-8")
                w.close()
                app.exit(0 if report["success"] else 1)
            QTimer.singleShot(450,verify)
        result=app.exec()
        store.db.close()
        lock.unlock()
        return result
    except Exception:
        error=traceback.format_exc()
        if smoke:
            qa.mkdir(parents=True,exist_ok=True)
            (qa/"smoke.json").write_text(json.dumps(dict(success=False,error=error)),encoding="utf-8")
        else:
            QMessageBox.critical(None,"NeuroFocus 无法启动",error)
        return 1
    finally:
        if temp: temp.cleanup()


if __name__=="__main__":
    sys.exit(run())
