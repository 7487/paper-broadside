"""Python 3.10+, standard library and Poppler pdftotext. Supply one or more TranAD PDFs."""
from itertools import product, combinations
from fractions import Fraction as Q
import re,subprocess,sys

methods='MERLIN LSTM-NDT DAGMM OmniAnomaly MSCRED MAD-GAN USAD MTAD-GAT CAE-M GDN TranAD'.split()
datasets='NAB UCR MBA SMAP MSL SWaT WADI SMD MSDS'.split()
# Figure 4 labels transcribed from PVLDB p.1210 and checked against arXiv v6.
targets={'F1':[10.5,8.625,5.875,5.125,6.25,6,5.5,5.5,5.75,5.75,1.125],
         'AUC':[11,9.375,5.625,5.5625,7.375,5.125,5.375,5,4.8125,5.5,1.25]}

def extract(path):
    text=subprocess.check_output(['pdftotext','-layout',path,'-'],text=True)
    rows=[]
    for line in text.splitlines():
        values=re.findall(r'\b[01]\.\d{4}\b',line)
        if len(values)==12 and line.split()[0] in methods:
            rows.append((line.split()[0],[int(v.replace('.','')) for v in values]))
    assert [m for m,v in rows]==methods*3, 'Check PDF version/layout'
    return [[tuple(row[4*j:4*j+4]) for _,row in rows[i:i+11]]
            for i in (0,11,22) for j in range(3)]

def ranks(x):
    return [1+sum(y>v for y in x)+Q(x.count(v)-1,2) for v in x]

def variants(x):
    # Equal printed scores may be ordered or tied at latent precision.
    groups=[[i for i,v in enumerate(x) if v==s] for s in sorted(set(x)) if x.count(s)>1]
    options=[list(product(range(len(g)),repeat=len(g))) for g in groups]
    out=set()
    for values in product(*options):
        z=[v*100 for v in x]
        for g,vs in zip(groups,values):
            for i,k in zip(g,vs):
                z[i]+=k
        out.add(tuple(ranks(z)))
    return out

def matched(cols,target):
    # Sum rank vectors. Prune totals that cannot reach any target component.
    goal=tuple(Q(t)*len(cols) for t in target)
    allopts=[variants(c) for c in cols]
    sums={(0,)*11}
    for opts in allopts:
        sums={tuple(a+b for a,b in zip(u,v)) for u in sums for v in opts}
    return goal in sums

def exact(ds):
    assert 0 not in ds and len(set(map(abs,ds)))==len(ds)
    w=[sorted(map(abs,ds)).index(abs(x))+1 for x in ds]
    obs=sum(v for v,x in zip(w,ds) if x<0)
    extreme=sum(min(s,sum(w)-s)<=min(obs,sum(w)-obs)
                for s in (sum(z) for z in product(*[(0,v) for v in w])))
    return obs,Q(extreme,2**len(w))

for path in sys.argv[1:]:
    table=extract(path)
    print(path,'UCR all P==F1:',all(row[0]==row[3] for row in table[1]))
    jointly = None
    for metric,idx in [('F1',3),('AUC',2)]:
        cols=[[row[idx] for row in col] for col in table]
        rankcols=[ranks(c) for c in cols]
        print(metric,'TranAD ranks',*[float(c[-1]) for c in rankcols])
        for k in [9,0]:
            keep=[i for i in range(9) if i!=k]
            avg=[sum(rankcols[i][j] for i in keep)/len(keep) for j in range(11)]
            print('all' if k==9 else 'without NAB','mean',float(avg[-1]),'match count',
                  sum(a==b for a,b in zip(avg,targets[metric])))
        possible=set()
        for size in range(1,10):
            # All midranks are half-integers. Even 4-decimal rounding
            # cannot bridge the minimum nonzero gap 1/(16*size).
            if any((2*size*Q(t)).denominator != 1 for t in targets[metric]):
                continue
            for chosen in combinations(range(9),size):
                if matched([cols[i] for i in chosen],targets[metric]):
                    possible.add(chosen)
        jointly=possible if jointly is None else jointly & possible
        print(metric,'compatible subsets',sorted(possible))
        if metric=='AUC':
            print('MERLIN AUC ranks',*[float(c[0]) for c in rankcols])
            ds=[c[-1]-c[-2] for c in cols]
            print('TranAD minus GDN, units 0.0001',ds)
            gaps=sorted(map(abs,ds))
            assert min(gaps)>1 and min(b-a for a,b in zip(gaps,gaps[1:]))>2
            for z in [ds,ds[1:]]:
                w,p=exact(z)
                print('n',len(z),'W-',w,'two-sided exact p',p,float(p))
    print('jointly compatible',[[datasets[i] for i in z] for z in sorted(jointly)])
