"""SQLite and Python audit of browser results; run python tests/audit.py."""
from pathlib import Path
import collections
import sqlite3
import subprocess
import json
import sys

BASE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(BASE))
from generate import generate

n = int(sys.argv[1]) if len(sys.argv)>1 else 4800
rows = list(generate(n))
scenarios = [
    {},
    {'asOf':64,'lookback':14,'reason':2,'channel':1,'horizon':3,'minCents':50000,'capacity':240,'sort':'value'},
    {'asOf':85,'lookback':45,'reason':0,'channel':2,'horizon':0,'minCents':100000,'capacity':0},
    {'asOf':105,'lookback':7,'reason':3,'channel':0,'horizon':30,'minCents':150000,'capacity':120,'sort':'value'},
    {'asOf':90,'lookback':24,'horizon':30,'capacity':960,'sort':'value'},
]
db = sqlite3.connect(':memory:')
db.executescript('''
CREATE TABLE dispute(id INTEGER PRIMARY KEY,reason INT,channel INT,received INT,deadline INT,cents INT,review_minutes INT);
CREATE TABLE evidence(case_id INT,kind INT,received INT,PRIMARY KEY (case_id,kind));
CREATE TABLE requirement(reason INT,kind INT,PRIMARY KEY(reason,kind));
INSERT INTO requirement VALUES (0,0),(0,1),(0,2),(1,0),(1,3),(2,0),(2,4),(2,5),(3,0),(3,2),(3,5);
''')
db.executemany('INSERT INTO dispute VALUES(?,?,?,?,?,?,?)',(r[:7] for r in rows))
db.executemany('INSERT INTO evidence VALUES(?,?,?)',((r[0],i,day) for r in rows for i,day in enumerate(r[7:]) if day>=0))
browser = json.loads(subprocess.check_output(['node',BASE/'tests/snapshot.cjs'],input=json.dumps({'rows':rows,'settings':scenarios}),text=True))
sql=(BASE/'sql/review.sql').read_text()
for settings,expected in zip(scenarios,browser,strict=True):
    p={'as_of':settings.get('asOf',74),'lookback':settings.get('lookback',24),'horizon':settings.get('horizon',15),
       'minimum':settings.get('minCents',0),'reason':settings.get('reason'),'channel':settings.get('channel'),
       'priority':settings.get('sort','risk')}
    budget=settings.get('capacity',480); left=budget
    counts=collections.Counter({'ready':0,'gap':0,'late':0,'queued':0})
    matrix=[[dict(required=0,missing=0) for _ in range(6)] for _ in range(4)]
    selected=[]; value=0
    for case,reason,channel,deadline,cents,minutes,status,audit in db.execute(sql,p):
        counts[status]+=1
        for pair in audit.split(','):
            kind,has=map(int,pair.split(':')); matrix[reason][kind]['required']+=1
            if not has:matrix[reason][kind]['missing']+=1
        if status=='ready' and minutes<=left:
            left-=minutes;value+=cents;selected.append(case)
    counts['queued']=len(selected)
    actual=[counts['ready']+counts['gap']+counts['late'],dict(counts),budget-left,value,matrix,selected]
    assert actual==expected,settings
    print('SQLite parity:',actual[:4])
print(f'{len(scenarios)} SQLite/Python parity scenarios across {n:,} disputes and {db.execute("SELECT COUNT(*) FROM evidence").fetchone()[0]:,} evidence events')
