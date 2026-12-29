"""Python 3 + PyMuPDF 1.26.6. Usage: python audit.py paper.pdf [earlier.pdf ...]"""
import hashlib, re, sys
import fitz

names = ['SMD','MSL','SMAP','SWaT','PSM']
models = ['Ours','BeatGAN','Deep-SVDD','LSTM-VAE']
# Figure 3 visible legend, by model then dataset. Verify against the PDF.
legend = [[.9866,.9812,.9941,.9876,.9946],[.9727,.9700,.8581,.8953,.9691],
          [.9648,.9756,.9040,.8708,.9638],[.9831,.9726,.9808,.9034,.9801]]
def audit(file):
    print('SHA256',hashlib.sha256(open(file,'rb').read()).hexdigest())
    doc=fitz.open(file)
    page=doc[6]
    lines=' '.join(page.get_text().split())
    paths=page.get_drawings()
    # Each panel contains six horizontal grid lines at y = 0,.2,...,1.
    grid=[p['rect'] for p in paths if p['type']=='s' and p['rect'].width>60
          and p['rect'].height<.001 and p['rect'].y1<170]
    curves=[p for p in paths if p['type']=='s' and p['rect'].width>60
            and p['rect'].height>45 and p['rect'].y1<170 and len(p['items'])>=5]
    assert len(curves)==20
    for j,name in enumerate(names):
        for m,model in enumerate(models):
            c=curves[4*j+m]
            x0=c['rect'].x0
            g=[r for r in grid if abs(r.x0-x0)<.01]
            y=sorted(set(round(r.y0,3) for r in g))
            # Axes may include a frame above 1. Use the six equally spaced ticks.
            ticks=[v for v in y if v>=max(y)-c['rect'].height-.01]
            assert len(ticks)==6, ticks
            assert all(abs((b-a)*5-(ticks[-1]-ticks[0]))<.01 for a,b in zip(ticks,ticks[1:]))
            bottom=max(g,key=lambda r:r.y0)
            top=min(g,key=lambda r:abs(r.y0-ticks[0]))
            points=[c['items'][0][1]]+[item[2] for item in c['items']]
            xy=[((a-bottom.x0)/bottom.width,(bottom.y0-b)/(bottom.y0-top.y0)) for a,b in points]
            auc=sum((b[0]-a[0])*(a[1]+b[1])/2 for a,b in zip(xy,xy[1:]))
            assert abs(auc-legend[m][j])<.00006,(name,model,auc)
            match=re.search(re.escape(model)+r'\s+((?:\d{2}\.\d{2}\s*){15})',lines)
            p,r,f=[float(v)/100 for v in match[1].split()[3*j:3*j+3]]
            # Stress test: allow 0.05 percentage points per plot coordinate,
            # 0.005 percentage points per printed precision/recall.
            e,t=.0005,.00005
            l=max([0]+[a-e for a,b in xy if b+e<r-t])
            h=min([1]+[a+e for a,b in xy if b-e>r+t])
            qmin=(r-t)*(1-p-t)/(p+t)
            qmax=(r+t)*(1-p+t)/(p-t)
            lo,hi=l/(l+qmax),h/(h+qmin)
            print(name,model,'AUC %.6f P %.4f R %.4f prevalence [%.6f,%.6f]'%(auc,p,r,lo,hi))
            if name=='SWaT' or m==0:
                print('vertices',' '.join('(%.6f,%.6f)'%pair for pair in xy))
for file in sys.argv[1:]:
    audit(file)
