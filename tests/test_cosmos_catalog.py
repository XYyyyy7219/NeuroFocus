import tempfile
import unittest
from datetime import datetime
from pathlib import Path
from random import Random

from neurofocus.cosmos_catalog import Catalog, FORMS, shape_sample
from neurofocus.history import activities, save_note
from neurofocus.storage import Store
from neurofocus.engine import Entry


class ArchiveMappingTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.path = Path(self.tmp.name)/"study.sqlite3"
        self.store = Store(self.path)
        self.addCleanup(lambda:self.store.db.close())
        self.tag = self.store.tags.save("数学","#328877")
        self.other = self.store.tags.save("物理","#eeeeaa")
        self.time = 1780000000000

    def add(self,tag,at=None):
        at = self.time if at is None else at
        sid = self.store.start(at)
        self.store.checkpoint(sid,[Entry("focus",at,16000),Entry("micro",at+16000,1000),
                                  Entry("focus",at+17000,11000,1),Entry("long",at+28000,8000)],
                              at+36000,"ended",tag)
        return activities(self.store.db,sid)[0].key

    def project(self,rows=None):
        tags = {t.id:t for t in self.store.tags.all()}
        return Catalog.project(activities(self.store.db) if rows is None else rows,tags)

    def test_uses_archive_identity_and_positive_focus_only(self):
        self.assertFalse(self.project().stars)
        key = self.add(self.tag)
        sid = self.store.start(self.time)
        self.store.checkpoint(sid,[Entry("manual",self.time,8000)],self.time+8000,"ended",self.other)
        star = self.project().stars[key]
        self.assertEqual(star.activity.ms,27000)
        self.assertEqual(len(self.project().stars),1)
        self.assertEqual(sum(s.activity.ms for s in self.project().stars.values()),
                         self.store.db.execute("select sum(focus) from days").fetchone()[0])

    def test_backfill_filter_archive_reopen_and_delete(self):
        key = self.add(self.tag)
        original = self.project().stars[key].position
        added = self.add(self.other,self.time-6*86400000)
        self.store.tags.save("代数","#cc5511",self.tag)
        self.store.tags.archive(self.tag,True)
        self.store.db.close()
        self.store = Store(self.path)
        full = self.project()
        self.assertEqual(full.stars[key].position,original)
        self.assertTrue(full.galaxies[self.tag].archived)
        self.assertEqual(full.galaxies[self.tag].name,"代数")
        self.assertEqual(self.project(activities(self.store.db,key[0])).stars[key].position,original)
        with self.store.db:
            self.store.db.execute("DELETE FROM focus_spans WHERE sid=?",(added[0],))
        self.assertEqual(set(self.project().stars),{key})
        self.assertEqual(self.project().stars[key].position,original)

    def test_topic_edits_only_move_reassigned_member(self):
        a,b = self.add(self.tag),self.add(self.tag)
        for key in (a,b): save_note(self.store.db,key,("力学","","","",""))
        source = self.project()
        save_note(self.store.db,b,("波动","","","",""))
        edited = self.project()
        self.assertEqual(edited.stars[a].position,source.stars[a].position)
        self.assertNotEqual(edited.stars[b].position,source.stars[b].position)
        self.assertEqual(edited.stars[b].color,source.stars[b].color)
        self.assertEqual(set(edited.topics),{(self.tag,"力学"),(self.tag,"波动")})

    def test_midnight_spans_and_legacy_aggregate(self):
        at = int(datetime(2026,8,9,23,59,55).timestamp()*1000)
        self.add(self.tag,at)
        catalog = self.project()
        self.assertEqual(sorted(s.activity.ms for s in catalog.stars.values()),[5000,22000])
        sid = self.store.start(self.time)
        with self.store.db:
            self.store.db.execute("INSERT INTO focus_spans VALUES(?,?,-1,0,NULL,NULL,1200)",(sid,"2021-05-09"))
        old = self.project().stars[(sid,"2021-05-09",-1,0)]
        self.assertIsNone(old.activity.started)
        self.assertEqual(old.activity.ms,1200)

    def test_forms_have_depth_and_distinct_distributions(self):
        fingerprints = set()
        for form in range(len(FORMS)):
            rng = Random(55)
            samples = [shape_sample(form,rng) for _ in range(100)]
            self.assertGreater(max(p[1] for p in samples)-min(p[1] for p in samples),.5)
            fingerprints.add(tuple(samples))
        self.assertEqual(len(fingerprints),6)
