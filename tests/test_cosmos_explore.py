import os
import tempfile
import unittest
from pathlib import Path

os.environ.setdefault("QT_QPA_PLATFORM","offscreen")
from PySide6.QtCore import Qt
from PySide6.QtTest import QTest
from PySide6.QtWidgets import QApplication
from neurofocus.clock import WindowsClock
from neurofocus.config import Settings
from neurofocus.controller import Controller
from neurofocus.engine import Entry
from neurofocus.history import activities, save_note
from neurofocus.storage import Store
from neurofocus.window import Window


class ExplorationTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = QApplication.instance() or QApplication([])

    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        root = Path(tmp.name)
        self.db = Store(root/"study.sqlite3")
        self.addCleanup(self.db.db.close)
        self.tag = self.db.tags.save("理论力学","#796b61")
        for i,title in enumerate(("运动学","运动学","动力学","")):
            start = 1800000000000+i*9000
            sid = self.db.start(start)
            self.db.checkpoint(sid,[Entry("focus",start,5000)],start+5000,"ended",self.tag)
            if title:
                key = activities(self.db.db,sid)[0].key
                save_note(self.db.db,key,(title,"","", "", ""))
        w = Window(Controller(self.db,root/"settings.json",Settings(audio=False,notify=False),WindowsClock()))
        self.addCleanup(w.close)
        self.archive = w.archive
        self.archive.refresh()
        self.archive.tabs.setCurrentIndex(2)
        self.archive.stage.preview_action.trigger()
        self.d = self.archive.stage.preview
        self.addCleanup(self.d.close)
        self.app.processEvents()
        self.d.view.allow_flight = False

    def test_return_restores_each_camera(self):
        d = self.d
        def shift():
            o = d.view.orbit
            o.rotate(15,-12)
            o.pan(12,3,420)
            o.zoom(1,limits=(.01,200.))
            return o.copy()
        expected = [shift()]
        d.scene.setCurrentIndex(d.scene.findData(self.tag))
        expected.append(shift())
        d.topic.setCurrentIndex(d.topic.findData("运动学"))
        expected.append(shift())
        self.assertEqual(len(d.view.volume.stars),2)
        d.observe.click()
        self.assertEqual(d.view.anchor.topic,"运动学")
        shift()
        for pose,count in zip(reversed(expected),(2,4,4)):
            QTest.keyClick(d.view,Qt.Key_Escape)
            self.assertEqual(d.view.orbit,pose)
            self.assertEqual(len(d.view.volume.stars),count)
        self.assertEqual(d.scope,())
        self.assertIsNone(d.view.anchor)

    def test_search_pick_and_log_inspection(self):
        from neurofocus.cosmos_search import ArchiveSearch
        from PySide6.QtCore import QPointF
        from PySide6.QtGui import QVector3D
        d = self.d
        dialog = ArchiveSearch(d)
        self.addCleanup(dialog.close)
        dialog.query.setText("运动学")
        dialog.first()
        self.assertEqual(dialog.result,("scope",(self.tag,"运动学")))
        d.locate(*dialog.result)
        star = d.view.volume.stars[0]
        projected = d.view.orbit.matrix(d.view.width(),d.view.height()).map(QVector3D(*star.position))
        pos = QPointF((1+projected.x())*d.view.width()/2,(1-projected.y())*d.view.height()/2)
        found = d.view.star_at(pos)
        self.assertEqual(found.key,star.key)
        QTest.mouseClick(d.view,Qt.LeftButton,pos=pos.toPoint())
        self.assertEqual(d.selected_key,star.key)
        QTest.mouseDClick(d.view,Qt.LeftButton,pos=pos.toPoint())
        self.assertEqual(d.view.anchor.key,star.key)
        self.assertIn("运动学",d.note.toPlainText())
        d.toggle_clean()
        self.assertTrue(d.top.isHidden())
        self.assertTrue(d.panel.isHidden())
        QTest.keyClick(d.view,Qt.Key_Escape)
        self.assertFalse(d.clean)
        self.assertEqual(d.view.anchor.key,star.key)
        with self.db.db:
            save_note(self.db.db,star.key,("运动学","速度是位移的时间导数","","",""))
        self.archive.refresh(True)
        self.assertIn("时间导数",d.note.toPlainText())
        empty = next(s for s in d.catalog.stars.values() if not any(s.activity.note))
        d.locate("star",empty.key)
        self.assertEqual(d.edit_note.text(),"写一条学习日志")
        self.assertIn("补记",d.note.toPlainText())
        d.jump_time()
        self.assertEqual(self.archive.tabs.currentIndex(),0)
        self.assertEqual(self.archive.current,empty.key)

    def test_removed_topic_leaves_valid_parent(self):
        d = self.d
        d.navigate((self.tag,"动力学"))
        d.observe.click()
        save_note(self.db.db,d.view.anchor.key,("运动学","","","",""))
        self.archive.refresh(True)
        self.assertEqual(d.scope,(self.tag,))
        self.assertIsNone(d.view.anchor)
        self.assertEqual(d.topic.findData("动力学"),-1)
        QTest.keyClick(d.view,Qt.Key_Home)
        self.assertEqual(d.scope,())
