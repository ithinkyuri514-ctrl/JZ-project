import csv, statistics as st, collections
from predict import cases,configs
def rows(name):
    with open(name+'.csv') as src:
        return [{k:(v if k=='cfg' else float(v) if k=='us' else int(v)) for k,v in r.items()} for r in csv.DictReader(src)]
data=rows('results')
assert [{k:r[k] for k in p} for r,p in zip(data,rows('predictions'),strict=True)]==rows('predictions')
samples=collections.defaultdict(list)
for r in rows('times'):
    samples[r['n'],r['shift'],r['h'],r['w']].append(r['us'])
assert all(len(v)==9 for v in samples.values())
def d(r):return r['D1mr']+r['D1mw']
def pred(r):return r['pred_r']+r['pred_w']
def low(r):return r['DLmr']+r['DLmw']
def tile(r):return f"{r['h']}x{r['w']}" if r['h'] else 'naive'
def us(r):return st.median(samples[r['n'],r['shift'],r['h'],r['w']])
def pct(a,b):return round(100*(a/b-1),4)
summary=[]
for idx,cfg in enumerate(configs):
    relevant=[r for r in data if r['cfg']==cfg]
    for n,shift in cases:
        group=[r for r in relevant if (r['n'],r['shift'])==(n,shift)]
        base,=[r for r in group if not r['h']]
        chosen,=[r for r in group if r['selected']]
        assert pred(chosen)==min(map(pred,group))
        best=min(group,key=d)
        fast=min(group,key=us)
        actual=st.median(samples[n,shift,-idx-1,0])
        summary.append(dict(cfg=cfg,n=n,shift=shift,plan=tile(chosen),pred=pred(chosen),D1=d(chosen),
               best=tile(best),minimum=d(best),gap_pct=pct(d(chosen),d(best)),baseline=d(base),
               saved_pct=-pct(d(chosen),d(base)),LL=low(chosen),base_LL=low(base),
               base_us=round(us(base),3),adaptive_us=round(actual,3),speedup=round(us(base)/actual,3),
               fastest=tile(fast),fastest_us=round(us(fast),3)))
    err=[abs(pred(r)/d(r)-1)*100 for r in relevant]
    llerr=[abs((r['pred_llr']+r['pred_llw'])/low(r)-1)*100 for r in relevant]
    print(cfg,len(err),'D1 MAPE, median, max, LL MAPE',*(round(x,4) for x in [st.mean(err),st.median(err),max(err),st.mean(llerr)]))
with open('summary.csv','w',newline='') as out:
    writer=csv.DictWriter(out,summary[0])
    writer.writeheader()
    writer.writerows(summary)
print('all cases within 1%',sum(r['gap_pct']<=1 for r in summary),'of',len(summary))
print('maximum gap',max(r['gap_pct'] for r in summary))
print('512 A default')
for r in data:
    if r['cfg']=='A' and r['n']==512 and r['shift']==0 and tile(r) in ['naive','16x16','16x32','24x32','32x32','32x64','8x32']:
        print(tile(r),d(r),low(r),round(us(r),3))
