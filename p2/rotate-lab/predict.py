import csv, subprocess, sys
from pathlib import Path
configs={'A':(32768,8,8388608,16,64),'B':(65536,2,1048576,16,64)}
cases=[(n,0) for n in (32,64,96,128,256,511,512,544,1024)]+[(512,64)]
keys='h w pred_r pred_w pred_llr pred_llw solo_r solo_w'.split()
def predict(n,shift,params):
    data=subprocess.check_output(['./model',*map(str,(n,shift,*params))],text=True)
    rows=[dict(zip(keys,map(int,line.split(',')))) for line in data.splitlines()]
    best=min(rows,key=lambda a:(a['pred_r']+a['pred_w'],-a['h']*a['w'],-a['w']))
    return rows,best
if __name__=='__main__':
    if len(sys.argv)>1:
        n,shift,*params=map(int,sys.argv[1:])
        print(predict(n,shift,params)[1])
        sys.exit()
    with open('predictions.csv','w') as out, open('plans.inc','w') as inc:
        writer=csv.DictWriter(out,['cfg','n','shift',*keys,'selected'])
        writer.writeheader()
        for idx,(cfg,params) in enumerate(configs.items()):
            for n,shift in cases:
                rows,best=predict(n,shift,params)
                print(cfg,n,shift,best,flush=True)
                print('{%d,%d,%d,%d,%d},'%(idx,n,shift,best['h'],best['w']),file=inc)
                for row in rows:
                    writer.writerow(dict(cfg=cfg,n=n,shift=shift,selected=int(row is best),**row))
