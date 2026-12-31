"""Additional separating inequalities using SciPy convex hull facet normals.
Check each direction against ALL pairs. A match is not proof of actual averaging.
"""
import numpy as np
from scipy.spatial import ConvexHull
from screen import pairs,observed
pool=set()
for n in range(2,8):
    pool.update(pairs(n))
    if n<5:continue
    z=np.array(sorted(pool))
    rows=np.array(observed)/1000
    bad=set()
    for a,b,_ in ConvexHull(z).equations:
        v=np.array([a,b])
        bound=(z@v).max()
        fail=np.where(rows@v-.0005*(abs(a)+abs(b))>bound+1e-9)[0]+1
        if set(fail)-bad:
            print(a,b,bound,fail)
            bad.update(fail)
    print('n <=',n,'excluded',len(bad),sorted(map(int,bad)))
