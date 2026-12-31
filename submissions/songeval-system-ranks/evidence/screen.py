"""SongEval arXiv:2505.10793v1, tables 3-4. Python 3.9+. Optional --seven; optional path to metadata.jsonl via --meta."""
from itertools import product, combinations, accumulate, permutations
from math import sqrt
import argparse, json, collections, hashlib
from pathlib import Path

# Table 3, system SRCC, KATU, in thousandths, by row, starting at one.
observed = [(904,751),(934,793),(962,860),(954,844),
            (889,727),(920,776),(945,810),(958,849),
            (901,740),(911,763),(942,820),(941,809),
            (919,757),(916,773),(951,824),(939,804),
            (928,784),(927,779),(970,864),(969,859)]
def vectors(p):
    # Twice centered midranks, and signs of all pairwise differences.
    ranks = tuple(sum((a>b)-(a<b) for b in p) for a in p)
    signs = tuple((a>b)-(a<b) for a,b in combinations(p,2))
    return ranks, signs, sum(a*a for a in ranks), sum(abs(a) for a in signs)

def pairs(n):
    # Jointly relabel the two vectors so the first is sorted.
    # Every bit specifies a strict increase or a tie. Exclude constants.
    orders = [tuple(accumulate((0,)+b)) for b in product([0,1],repeat=n-1) if any(b)]
    left = list(map(vectors,orders))
    right = list(map(vectors,{p for order in orders for p in permutations(order)}))
    print("n", n, "weak orders", len(right), "pairs checked", len(left)*len(right))
    return {(sum(a*b for a,b in zip(x,y))/sqrt(u*v),
             sum(a*b for a,b in zip(f,g))/sqrt(s*t))
            for x,f,u,s in left for y,g,v,t in right}

def check(limit):
    pool=set()
    for n in range(2,limit+1):
        z=pairs(n)
        pool |= z
        if n<5: continue
        # Conservative, inclusive rounding bins. Detect sufficient violations.
        match=[i for i,(r,t) in enumerate(observed,1)
               if any(abs(1000*a-r)<=0.50000001 and abs(1000*b-t)<=0.50000001 for a,b in z)]
        print("exact n, single-run pairs compatible:",match)
        # Any nonnegative normalized mixture with shared weights obeys each bound.
        bad=set()
        for slope in (0.45,0.30):
            bound=max(a-slope*b for a,b in pool)
            failed=[i for i,(r,t) in enumerate(observed,1)
                    if (r-0.5-slope*(t+0.5))/1000 > bound+1e-10]
            print("2..n, slope",slope,"max(rho - slope*tau)",bound,"violations",failed)
            bad.update(failed)
        print("distinct violations using these bounds",len(bad))

def table4():
    cols = zip((631,679,433,636,657,917),(605,654,400,625,667,910),
               (602,645,396,616,739,909),(574,627,394,603,694,908),
               (608,653,388,622,751,916))
    for name,col,avg in zip("CE CU PC PQ VocalRange Ours".split(),cols,(614,662,408,630,702,912)):
        print("Table 4",name,"simple mean",sum(col)/5000,"shown",avg/1000)

def metadata(path):
    raw=Path(path).read_bytes()
    print("sha256",hashlib.sha256(raw).hexdigest())
    rows=list(map(json.loads,raw.splitlines()))
    print("rows",len(rows),"distinct filenames",len({r['file_name'] for r in rows}))
    print("fields",collections.Counter(tuple(sorted(r)) for r in rows))
    print("ratings per song", collections.Counter(len(r['annotation']) for r in rows))
    print("annotators",len({s['annotator'] for r in rows for s in r['annotation']}))

if __name__=="__main__":
    p=argparse.ArgumentParser()
    p.add_argument('--seven',action='store_true')
    p.add_argument('--meta')
    args=p.parse_args()
    table4()
    if args.meta:metadata(args.meta)
    check(7 if args.seven else 6)
