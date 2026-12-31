"""Python 3.10+. Pass downloaded train.txt files as positional arguments.
Counts by relation, with all entity repetitions allowed in directed walks.
For the backwards middle edge, exclude reuse of target (h,t) on outer edges.
"""
from collections import defaultdict
from pathlib import Path
import sys

def check(path):
    relations = defaultdict(list)
    for line in Path(path).read_text().splitlines():
        h, r, t = line.split()
        relations[r].append((h, t))
    count = [0, 0]
    largest = [0, 0]
    total = 0
    example = None
    total_z = 0
    for r,edges in relations.items():
        ids = {e:i for i,e in enumerate(sorted({q for pair in edges for q in pair}))}
        labels = list(ids)
        out = defaultdict(list)
        inc = defaultdict(list)
        for h, t in edges:
            out[ids[h]].append(ids[t])
            inc[ids[t]].append(ids[h])
        assert len(set(edges)) == len(edges)
        om = {h:sum(1<<x for x in a) for h,a in out.items()}
        im = {t:sum(1<<y for y in a) for t,a in inc.items()}
        for h,t in edges:
            h, t = ids[h], ids[t]
            total += 1
            if len(out[h]) <= len(inc[t]):
                # sum over x for h -> x, y -> t
                walk = sum((om.get(x,0) & im[t]).bit_count() for x in out[h])
                mask = im[t] ^ (1<<h)
                z = sum((im[x] & mask).bit_count() for x in out[h] if x!=t)
            else:
                walk = sum((im.get(y,0) & om[h]).bit_count() for y in inc[t])
                mask = om[h] ^ (1<<t)
                z = sum((om[y] & mask).bit_count() for y in inc[t] if y!=h)
            total_z += z
            if z > largest[1]:
                example = (labels[h],r,labels[t])
            for i,val in enumerate((walk,z)):
                count[i] += int(val>0)
                largest[i] = max(val,largest[i])
    print(Path(path).name, total, 'directed / reverse nonzero', count, 'max',largest,flush=True)

    print("Reverse mean on positive edges",total_z/count[1],"max example",example,flush=True)

if __name__=='__main__':
    for path in sys.argv[1:]:
        check(path)
