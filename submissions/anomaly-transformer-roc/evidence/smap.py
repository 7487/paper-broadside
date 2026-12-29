"""python smap.py labeled_anomalies.csv — binary, inclusive intervals, shared score vector."""
import ast,csv,hashlib,sys
path=sys.argv[1]
print('SHA256',hashlib.sha256(open(path,'rb').read()).hexdigest())
with open(path,newline='') as f:
    rows=[r for r in csv.DictReader(f) if r['spacecraft']=='SMAP' and r['chan_id']!='P-2']
y=[]
for r in sorted(rows,key=lambda row:row['chan_id']):
    a=[0]*int(r['num_values'])
    for start,end in ast.literal_eval(r['anomaly_sequences']):
        for i in range(start,min(len(a),end+1)):
            a[i]=1
    y.extend(a)
print('channels, points, positives:',len(rows),len(y),sum(y))
# Every ordering loses at most 17 positives when truncated to a multiple of 100.
# Use the most permissive upper bound on the number of positives.
a=sum(y)
n=len(y)//100*100
p_min,r_max=.94125,.99405
print('max FPR from Table 1:',a*r_max*(1-p_min)/p_min/(n-a))
print('min FPR and max TPR for first nonzero ROC vertex (stress test):',
      .010075-.0005,.992267+.0005)
print('min TPR from Table 1:',.99395)
