import os
from pathlib import Path
import tempfile
import unittest
os.environ.setdefault("QT_QPA_PLATFORM","offscreen")
from PySide6.QtWidgets import QApplication
from neurofocus.config import Settings
from neurofocus.controller import Controller
from neurofocus.history import activities
from neurofocus.engine import Entry
from neurofocus.storage import Store
from neurofocus.window import Window
from neurofocus.clock import WindowsClock


class CosmosIntegrationTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = QApplication.instance() or QApplication([])

    def test_normal_entry_refresh_subject_and_empty_filter(self):
        with tempfile.TemporaryDirectory() as tmp:
            store = Store(Path(tmp)/"study.sqlite3")
            w = Window(Controller(store,Path(tmp)/"settings.json",Settings(audio=False,notify=False),WindowsClock()))
            try:
                a = w.archive
                a.refresh()
                a.tabs.setCurrentIndex(2)
                a.stage.preview_action.trigger()
                d = a.stage.preview
                self.assertEqual(len(d.view.volume.stars),0)
                ids = [store.tags.save(n,"#787896") for n in ("数学","文学")]
                for tag in ids:
                    sid = store.start(1800000000000)
                    store.checkpoint(sid,[Entry("focus",1800000000000,7000)],1800000007000,"ended",tag)
                a.refresh()
                self.assertEqual(len(d.view.volume.stars),2)
                d.scene.setCurrentIndex(d.scene.findData(ids[1]))
                single = d.view.volume.stars[0]
                self.assertEqual(single.key[-1],ids[1])
                d.observe.click()
                self.assertEqual(d.view.anchor.key,single.key)
                self.assertEqual(d.view.anchor_index,0)
                a.refresh(force=True)
                self.assertEqual(d.view.anchor.key,single.key)
                self.assertIn(single.activity.day,d.source.text())
                a.tag.setCurrentIndex(a.tag.findData(ids[0]))
                self.assertEqual(len(d.view.volume.stars),1)
                self.assertNotEqual(d.view.volume.stars[0].key,single.key)
                self.assertIsNone(d.view.anchor)
                a.query.setText("无此主题")
                self.assertEqual(len(d.view.volume.stars),0)
                self.assertIn("没有学习活动",d.source.text())
                self.assertEqual(len(activities(store.db)),2)
            finally:
                if w.archive.stage.preview: w.archive.stage.preview.close()
                w.close()
                store.db.close()
