"""Scale audit for regenerated exports. Run python tests/audit_scale.py [data]."""
from collections import Counter
import csv
from itertools import groupby
from pathlib import Path
from tempfile import TemporaryDirectory
import sqlite3
import sys

folder = Path(sys.argv[1] if len(sys.argv) > 1 else "data")
required_by_reason = ({0, 1, 2}, {0, 3}, {0, 4, 5}, {0, 2, 5})
expected = Counter()
def records(filename):
    with (folder/filename).open(newline="") as f:
        source=csv.reader(f); next(source)
        for row in source: yield tuple(map(int,row))

def reference():
    """Independent streaming merge over the exported files, no generator import."""
    events=iter(groupby(records("evidence.csv"),key=lambda e:e[0]))
    case_key, group=next(events,(None,()))
    baseline=Counter(); n=0; m=0
    for id,r,c,start,due,cents,minutes in records("disputes.csv"):
        n+=1
        assert id==n and 0<=r<4 and 0<=c<3 and due>=start and cents>0 and minutes>0
        seen={}
        if case_key==id:
            for _,kind,day in group:
                assert kind not in seen and kind in required_by_reason[r] and day>=start
                seen[kind]=day
                m+=1
            case_key,group=next(events,(None,()))
        if 51<=start<=74 and due<=89:
            if due<74: key="late"
            elif all(seen.get(k,999)<=74 for k in required_by_reason[r]):key="ready"
            else:key="gap"
            baseline[key]+=1
    assert case_key is None,"Orphan events or case sort mismatch"
    return n,m,dict(baseline)

def sqlite_check(db):
    db.executescript("""
    CREATE TABLE dispute(id INTEGER PRIMARY KEY,reason INT,channel INT,received INT,deadline INT,cents INT,review_minutes INT);
    CREATE TABLE evidence(case_id INT,kind INT,received INT,PRIMARY KEY(case_id,kind)) WITHOUT ROWID;
    CREATE TABLE requirement(reason INT,kind INT,PRIMARY KEY(reason,kind)) WITHOUT ROWID;
    INSERT INTO requirement VALUES (0,0),(0,1),(0,2),(1,0),(1,3),(2,0),(2,4),(2,5),(3,0),(3,2),(3,5);
    """)
    db.executemany("INSERT INTO dispute VALUES(?,?,?,?,?,?,?)",records("disputes.csv"))
    db.executemany("INSERT INTO evidence VALUES(?,?,?)",records("evidence.csv"))
    n=db.execute("SELECT COUNT(*) FROM dispute").fetchone()[0]
    m=db.execute("SELECT COUNT(*) FROM evidence").fetchone()[0]
    result=dict(db.execute("""
    WITH coverage AS (
      SELECT d.id, d.deadline, COUNT(*) AS needed, COUNT(e.received) AS on_file
      FROM dispute d JOIN requirement r USING(reason)
      LEFT JOIN evidence e ON e.case_id=d.id AND e.kind=r.kind AND e.received<=74
      WHERE d.received BETWEEN 51 AND 74 AND d.deadline<=89
      GROUP BY d.id
    )
    SELECT CASE WHEN deadline<74 THEN 'late' WHEN on_file=needed THEN 'ready' ELSE 'gap' END,COUNT(*)
    FROM coverage GROUP BY 1
    """))
    return n,m,result

a=reference()
with TemporaryDirectory() as t:
    with sqlite3.connect(Path(t)/'disputes.sqlite') as db:
        b=sqlite_check(db)
assert a==b,(a,b)
assert a[0]+a[1]>=6_000_000,"Expected the full corpus, not the browser sample"
print(f"{a[0]:,} unique cases + {a[1]:,} unique evidence arrivals = {a[0]+a[1]:,} synthetic records")
print(f"Full-corpus day-74 scope: {sum(a[2].values()):,}; {a[2]}")
print("Streaming audit vs independent SQLite query: exact row counts and baseline status counts")
