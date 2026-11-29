"""Synthetic archive records for visual review, called only by disposable preview tools."""
from dataclasses import asdict
from datetime import datetime,timedelta
import json
from neurofocus.modes import default

SUBJECTS = (("理论力学","#809fc6","广义坐标"),("数学","#a8c49d","线性映射"),
            ("英语","#ceb786","长篇阅读"),("天体物理","#c69cb9","辐射输运"),
            ("计算机","#80bdb9","递归"),("古典文学","#c39d81","文本细读"))


def populate(store,count):
    if store.db.execute("SELECT count(*) FROM sessions").fetchone()[0]:
        raise ValueError("演示数据只写入专用空库")
    tags = [store.tags.save(name,color) for name,color,_ in SUBJECTS]
    modes = [default(k) for k in ("neuro","pomo","deep","flow","custom-preview")]
    base = datetime(2023,3,4,9,5)
    with store.db as db:
        for i in range(count):
            j = i%len(tags)
            day = base+timedelta(days=i*940//max(1,count),minutes=i%290)
            at = int(day.timestamp()*1000)
            ms = (3+(i*19)%73)*60000
            sid,tag,date = i+1,tags[j],str(day.date())
            db.execute("INSERT INTO sessions VALUES(?,?,?,'ended')",(sid,at,at+ms))
            db.execute("INSERT INTO days VALUES(?,?,?,0,0,0,0)",(sid,date,ms))
            db.execute("INSERT INTO focus_spans VALUES(?,?,0,?,?,?,?)",(sid,date,tag,at,at+ms,ms))
            profile = modes[i%len(modes)]
            db.execute("INSERT INTO session_protocol VALUES(?,?,0)",
                       (sid,json.dumps(asdict(profile),ensure_ascii=False)))
            if (i//6)%4 == 0:
                topic = SUBJECTS[j][2]+" · "+str(1+(i//24)%9)
                db.execute("INSERT INTO journal VALUES(?,?,0,?,?,?,?,?,?,?)",
                           (sid,date,tag,topic,"本地预览样例。","","","",at))
    store.tags.archive(tags[-1],True)
