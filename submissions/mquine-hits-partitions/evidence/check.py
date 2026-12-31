"""Python 3. MQuinE, ACL Anthology 2024.emnlp-main.549. Inputs in thousandths."""
import numpy as np
from fractions import Fraction as F
# Theorem 3.4 Eq. 2. Validate both witnesses, including the intended nonzero corner.
I=np.eye(2,dtype=int)
A=np.diag([1,0])
B=np.diag([0,-1])
C=-I
def score(h,t):
    return int(((h@A-B@t+h@C@t)**2).sum())
for d in (np.array([[1,1],[1,0]]),np.diag([1,-1])):
    print('Thm 3.4', [score(h,t) for h,t in [(I,A),(-B,A),(-B,d),(I,d)]])
# Tables 5.1, 5.3, 5.4, D.1. YAGO decimals interpreted as fractions despite % signs.
for label,sizes,rates,n,overall in [
 ('FB15k-237',[6681,6546,7239],[697,529,527],20466,588),
 ('WN18RR',[314,2679,123],[852,568,622],3134,603),
 ('YAGO3-10',[1248,1074,2678],[783,543,759],5000,711)]:
    w=sum(a*b for a,b in zip(sizes,rates))
    missing=n-sum(sizes)
    # Each cell rounded within 0.5 per mille. Missing cases score anywhere from zero to one.
    low=(w-.5*sum(sizes))/n
    high=(w+.5*sum(sizes)+1000*missing)/n
    print(label,'missing',missing,'attainable interval (per mille, relaxed)',low,high,
          'overall',overall,'disjoint?',low>overall+.5 or high<overall-.5)
# WN18RR Table 5.1: possible hit counts under each denominator with round-to-nearest
for mult in (1,2):
    for n,rates in [(314,[963,961,909,847,852]),(123,[496,484,537,492,622])]:
        print('N =',n*mult,{r:[k for k in range(n*mult+1) if abs(2000*k-2*r*n*mult)<=n*mult] for r in rates})
# Tables E.2 and E.4. Original MQuadE, not MQuinE.
for data,m,a,b,c in [('WN18RR',426,427,462,564),('WN18',897,893,926,941)]:
    bound=a+F(b-a,3)+F(c-b,10)
    print('MQuadE',data,'MRR',m/1000,'lower bound',float(bound/1000),'fails with rounding',bound-m>1)
