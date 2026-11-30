"""Create a real 2.3-format archive with the frozen baseline and open it under 3.0."""
import argparse
from contextlib import closing
from datetime import datetime
import json
from pathlib import Path
import sqlite3
import subprocess
import sys
from tempfile import TemporaryDirectory
from zipfile import ZipFile

ROOT = Path(__file__).resolve().parents[1]
BASE = "8f3bf0372c8757fae33db06c227f58c19abbe5e5"


def make_old(data):
    from neurofocus.config import Settings, save
    from neurofocus.engine import Entry
    from neurofocus.history import activities, save_note
    from neurofocus.storage import Store
    if any(data.iterdir()):
        raise ValueError("Baseline fixtures require an empty temporary directory")
    store = Store(data/"study.sqlite3")
    try:
        tag = store.tags.save("旧档案数学","#52869a")
        at = int(datetime(2024,2,29,23,59,48).timestamp()*1000)
        sid = store.start(at)
        store.checkpoint(sid,[Entry("focus",at,40000)],at+40000,"ended",tag)
        rows = activities(store.db)
        save_note(store.db,rows[0].key,("线性映射","保留跨日记录","","接着读第二节","良好"))
        store.tags.archive(tag,True)
        save(data/"settings.json",Settings(focus=53,volume=17,dark=True))
    finally:
        store.db.close()


def check(output):
    sys.path.insert(0,str(ROOT))
    from neurofocus.config import load
    from neurofocus.cosmos_catalog import Catalog
    from neurofocus.history import activities
    from neurofocus.storage import Store
    with TemporaryDirectory() as tmp:
        work = Path(tmp)
        old = work/"baseline"
        bundle = work/"baseline.zip"
        subprocess.run(["git","archive","--format=zip","-o",str(bundle),BASE,"neurofocus"],cwd=ROOT,check=True)
        with ZipFile(bundle) as archive:
            archive.extractall(old)
        data = work/"data"
        data.mkdir()
        subprocess.run([sys.executable,str(Path(__file__).resolve()),"--create-in",str(data)],cwd=old,check=True)
        path = data/"study.sqlite3"
        def snapshot():
            with closing(sqlite3.connect(path)) as db:
                return list(db.iterdump())
        before = snapshot()
        settings_bytes = (data/"settings.json").read_bytes()
        store = Store(path)
        try:
            rows = activities(store.db)
            catalog = Catalog.project(rows,{t.id:t for t in store.tags.all()})
            stars = list(catalog.stars.values())
            assert [s.activity.ms for s in stars]==[12000,28000]
            assert [s.activity.day for s in stars]==["2024-02-29","2024-03-01"]
            assert len(catalog.galaxies)==1 and next(iter(catalog.galaxies.values())).archived
            assert stars[0].activity.note[1]=="保留跨日记录"
            cfg = load(data/"settings.json")
            assert (cfg.focus,cfg.volume,cfg.dark,cfg.cosmos_quality)==(53,17,True,1)
            assert store.db.execute("PRAGMA integrity_check").fetchone()==("ok",)
        finally:
            store.db.close()
        assert before==snapshot() and settings_bytes==(data/"settings.json").read_bytes()
        result = dict(baseline=BASE,activities=len(stars),effective_ms=sum(a.ms for a in rows),
                      archived_tag=True,journal=True,leap_midnight=True,sql_dump_equal=True,
                      settings_bytes_equal=True,integrity="ok")
        output.parent.mkdir(parents=True,exist_ok=True)
        output.write_text(json.dumps(result,indent=2)+"\n",encoding="utf-8")
        print(result)


if __name__=="__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--create-in",type=Path)
    parser.add_argument("--output",type=Path)
    args = parser.parse_args()
    if args.create_in:
        sys.path.insert(0,str(Path.cwd()))
        make_old(args.create_in)
    elif args.output:
        check(args.output)
    else:
        parser.error("--output is required")
