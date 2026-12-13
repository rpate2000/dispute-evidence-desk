"""Fictional dispute and evidence histories. Writes deterministic inputs, never customer data."""
import argparse
import csv
import json
import random
from pathlib import Path

REASONS = [("Delivery", (0, 1, 2)), ("Duplicate", (0, 3)), ("Cancellation", (0, 4, 5)), ("Service", (0, 2, 5))]
CHANNELS = ["Store", "Web", "App"]
TYPES = ["Transaction", "Delivery proof", "Customer contact", "Second charge", "Cancellation record", "Terms"]
START = 1

def generate(n=1_850_000, seed=1277):
    rng = random.Random(seed)
    for i in range(n):
        reason = rng.randrange(4)
        channel = rng.randrange(3)
        received = rng.randrange(START, 91)
        deadline = received+rng.randrange(3, 22)
        cents = rng.randrange(1_300, 125_001)
        review = rng.randrange(8, 43)
        arrivals = [-1]*6
        for kind in REASONS[reason][1]:
            if rng.random() < (.92,.76,.80,.88,.73,.84)[kind]:
                arrivals[kind] = received+rng.randrange(0, 21)
        yield [i+1,reason,channel,received,deadline,cents,review,*arrivals]

def write_csv(rows, out):
    out.mkdir(parents=True,exist_ok=True)
    with (out / 'disputes.csv').open('w',newline='') as c,(out / 'evidence.csv').open('w',newline='') as e:
        cw,ew=csv.writer(c),csv.writer(e)
        cw.writerow('id reason channel received deadline cents review_minutes'.split())
        ew.writerow(['case_id','kind','received'])
        for row in rows:
            cw.writerow(row[:7])
            ew.writerows((row[0],k,arrival) for k,arrival in enumerate(row[7:]) if arrival>=0)

if __name__ == '__main__':
    cli=argparse.ArgumentParser()
    cli.add_argument('--rows',type=int,default=1_850_000)
    cli.add_argument('--seed',type=int,default=1277)
    cli.add_argument('--out',type=Path,default=Path('data'))
    cli.add_argument('--demo',type=Path)
    a=cli.parse_args()
    if a.rows<1: cli.error('rows must be positive')
    write_csv(generate(a.rows,a.seed),a.out)
    if a.demo:
        a.demo.write_text('window.DISPUTE_ROWS='+json.dumps(list(generate(min(a.rows,4800),a.seed)),separators=(',',':'))+';\n')
