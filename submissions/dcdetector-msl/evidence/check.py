"""Python 3. DCdetector arXiv:2306.10347v2, Tables 1, 2, 8 and 11."""
from fractions import Fraction as F
from itertools import product
a,p,r,f=map(F,('0.9906','0.9369','0.9969','0.9660'))
d=F(1,20000)
rates=[(1-x)/(1-2*z+z/y) for x,y,z in product((a-d,a+d),(p-d,p+d),(r-d,r+d))]
print('single-run prevalence bounds',float(min(rates)),float(max(rates)))
# Table 8 AR 10.5%, rounded to one decimal percent, interpreted as test AR.
max_pos=int(73729*F('0.1055'))
print('full test max positives',max_pos)
for w,b in product([90,105],[64,128]):
    n=73729//(w*b)*(w*b)
    print('window, batch, retained, max prevalence:',w,b,n,max_pos/n)
    assert F(max_pos,n)<F('.116')
    # Search the entire feasible positive count interval, not just Table 8.
    feasible=[]
    for positives in range(int(n*min(rates)),int(n*max(rates))+1):
        for tp in range(int(positives*(r-d)),int(positives*(r+d))+1):
            for err in range(int(n*(1-a-d)),int(n*(1-a+d))+1):
                fp=err-(positives-tp)
                if not 0<=fp<=n-positives: continue
                vals=(1-F(err,n),F(tp,tp+fp),F(tp,positives),F(2*tp,2*tp+err))
                if all(abs(x-y)<=d for x,y in zip(vals,(a,p,r,f))):
                    feasible.append(positives)
    print('positive counts required: min, max',min(feasible),max(feasible))
    assert min(feasible)>max_pos
# Equal-weight mean of m <= 250 runs on fixed labels. See README for derivation.
kmin,kmax=(r-d)/(p+d),(r+d)/(p-d)
B=(2*(p+d)*(r+d)/(p+r+2*d)-(f-d))*(1+kmax)**2/2
m=250
C=F('3.5')
one=(1-m*(1-r+d))*(C-kmax)**2/(C*(1+C))
assert one>m*B
upper=(C-kmin)*(1-r+d)+(1+C)*B
lower=(1-a-d)/F('.116')-1+2*(r-d)-kmax
print('outlier contribution vs total bound',float(one),float(m*B))
print('mean(t)-k lower vs upper',float(lower),float(upper))
assert lower>upper
