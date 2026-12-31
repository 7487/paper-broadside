"""Run with Python 3. Supply CLIP4Clip v0.0 msrvtt_data.zip as the first argument."""
import csv, io, json, zipfile, sys, hashlib, pathlib, collections
blob=pathlib.Path(sys.argv[1]).read_bytes()
assert hashlib.sha256(blob).hexdigest() == "93958a5f1c322b32349d0948eba0cb24c25a34d54f45bd5e037027d266ea6e56"
with zipfile.ZipFile(io.BytesIO(blob)) as z:
    def read_csv(s):
        return list(csv.DictReader(io.StringIO(z.read("msrvtt_data/MSRVTT_"+s+".csv").decode())))
    train=read_csv('train.9k')
    test=read_csv('JSFUSION_test')
    data=json.load(z.open('msrvtt_data/MSRVTT_data.json'))
V={v['video_id']:v for v in data["videos"]}
A,B=({r['video_id'] for r in rows} for rows in (train,test))
print("train/test rows, distinct IDs, intersection",len(train),len(test),len(A),len(B),len(A&B))
T=[r['caption'] for r in data['sentences'] if r['video_id'] in A]
S=[r['sentence'] for r in test]
print("train sentences, test sentences, unique test sentences, test in train (exact)",len(T),len(S),len(set(S)),sum(s in setT for setT in [set(T)] for s in S))
def src(i):return V[i]['url']
def span(i):return V[i]['start time'],V[i]['end time']
by_src=collections.defaultdict(list)
for a in A: by_src[src(a)].append(a)
same=[(a,b) for b in B for a in by_src.get(src(b),())]
def overlap(a,b):return max(0,min(span(a)[1],span(b)[1])-max(span(a)[0],span(b)[0]))
print("same URL pairs, distinct affected test IDs",len(same),len({b for a,b in same}))
for k in [0,1,3,5,10]:
    print("test IDs with overlap (seconds) >",k, len({b for a,b in same if overlap(a,b)>k}))
print("test IDs matching full span",len({b for a,b in same if span(a)==span(b)}))
print("table 1 T2V R@1 gap in nominal 1k-query units if one rank per query",(493-464))
def duration(i):return span(i)[1]-span(i)[0]
assert all(duration(i)>0 and src(i).startswith('https://www.youtube.com/watch?v=') for i in A|B)
for f in [0.5,0.8,1]:
    print("test IDs covered by a single training span >=",f,len({b for a,b in same if overlap(a,b)>=duration(b)*f}))
overlapped={b for a,b in same if overlap(a,b)>0}
cap={(r['video_id'],r['caption']) for r in data['sentences']}
print("test queries matching the ID-caption metadata",sum((r['video_id'],r['sentence']) in cap for r in test))
print("same text as overlapping train clip",sum(any((a,r['sentence']) in cap and overlap(a,b)>0 for a in by_src.get(src(b),())) for r in test for b in [r['video_id']]))
for affected in [len(overlapped),len({b for a,b in same if overlap(a,b)>=duration(b)*.5})]:
    print("T2V gap after omitting",affected,"queries only, keeping candidates, one rank each, pp range",[(29+s*affected)*100/(1000-affected) for s in [-1,1]])
print("full-containment examples, train and test IDs + times")
for a,b in sorted(same):
    if overlap(a,b)>=duration(b):print(a,span(a),b,span(b))
