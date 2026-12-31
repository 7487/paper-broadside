"""Run python groups.py DATASET_DIR ... with train,test files, scipy, numpy.
MQuinE EMNLP 2024 definitions 2–3. A @ B.T @ A with B zero diagonal.
Count all non-training candidates, including zero-path candidates implicitly.
"""
import sys
from pathlib import Path
from collections import defaultdict,Counter
import numpy as np
from scipy.sparse import csr_matrix
for d in sys.argv[1:]:
    ids={}
    def read(name):
        by=defaultdict(list)
        for row in (Path(d)/name).read_text().splitlines():
            h,r,t=row.split()
            by[r].append((ids.setdefault(h,len(ids)),ids.setdefault(t,len(ids))))
        return by
    train=read('train')
    seen=len(ids)
    test=read('test')
    n=len(ids)
    for rev in (False,True):
        count=Counter()
        for r,queries in test.items():
            src,dst=zip(*train[r])
            A=csr_matrix((np.ones(len(src),dtype=np.int64),(src,dst)),shape=(n,n))
            if rev:A=A.T.tocsr()
            B=A.copy()
            B.setdiag(0)
            B.eliminate_zeros()
            targets=defaultdict(list)
            for h,t in queries:
                if rev:h,t=t,h
                targets[h].append(t)
            heads=list(targets)
            for start in range(0,len(heads),64):
                sub=heads[start:start+64]
                Z=(A[sub]@B.T)@A
                for i,h in enumerate(sub):
                    v=Z.getrow(i).toarray().ravel()
                    v[A.indices[A.indptr[h]:A.indptr[h+1]]]=-1
                    for t in targets[h]:
                        a=v[t]
                        assert a>=0
                        hi=(v>=a).sum()
                        lo=1+(v>a).sum()
                        kind='easy' if hi<10 else 'hard' if lo>10 else 'unique10' if lo==hi else 'tie10'
                        count[kind]+=1
                        if h>=seen or t>=seen:count['unseen']+=1
        print(d, 'head' if rev else 'tail',dict(count),flush=True)
