import csv, subprocess, os, random, pathlib, concurrent.futures, sys, time
from predict import configs,cases
from pathlib import Path
from itertools import product
rows=list(csv.DictReader(open('predictions.csv')))
def execute(args):
    return subprocess.check_output([str(a) for a in args],text=True)
def profile(row):
    cfg=row['cfg']
    n,s,h,w=map(int,[row[k] for k in ('n','shift','h','w')])
    d,e,l,f,b=configs[cfg]
    path=Path('profiles')/f'{cfg}-{n}-{s}-{h}-{w}.cg'
    execute(['valgrind','-q','--tool=cachegrind','--cache-sim=yes','--instr-at-start=no',
             f'--D1={d},{e},{b}',f'--LL={l},{f},{b}',f'--cachegrind-out-file={path}',
             './measure',n,s,h,w,0,0])
    fn='tiled' if h else 'naive_rotate'
    events=None
    active=False
    contents=path.read_text()
    for name,capacity,ways in [('D1',d,e),('LL',l,f)]:
        assert f'{name} cache:'.replace('  ',' ') in contents
        assert f'{capacity} B, {b} B, {ways}-way associative' in contents
    for line in contents.splitlines():
        if line.startswith('events:'):
            events=line.split()[1:]
            counts=dict.fromkeys(events,0)
        elif line.startswith('fn='): active=line[3:]==fn
        elif active and line[0].isdigit():
            for key,val in zip(events,line.split()[1:],strict=True):
                counts[key]+=int(val)
    assert counts['Dw']>=n*n and counts['Dr']>=n*n,(path,counts)
    return {**row,**counts}
def write(filename,records):
    with open(filename,'w') as out:
        w=csv.DictWriter(out,records[0].keys())
        w.writeheader()
        w.writerows(records)
if __name__=='__main__':
    if sys.argv[1]=='profile':
        Path('profiles').mkdir(exist_ok=True)
        with concurrent.futures.ThreadPoolExecutor(max_workers=3) as pool:
            data=list(pool.map(profile,rows))
        write('results.csv',data)
        print('Profiles verified',len(data))
    elif sys.argv[1]=='time':
        variants={(int(r['n']),int(r['shift']),int(r['h']),int(r['w'])) for r in rows}
        variants.update((n,s,h,0) for n,s in cases for h in (-1,-2))
        rng=random.Random(2202)
        samples=[]
        for i in range(9):
            order=sorted(variants)
            rng.shuffle(order)
            for n,s,h,w in order:
                repeats=max(3,2000000//(n*n))
                us=float(execute(['./measure',n,s,h,w,repeats,0]))
                samples.append(dict(n=n,shift=s,h=h,w=w,round=i+1,repeats=repeats,us=us))
            print('round',i+1,flush=True)
        write('times.csv',samples)
    elif sys.argv[1]=='test':
        tests=0
        for n,offset,(h,w) in product((1,2,7,15,16,17,23,31,32,33,63,65,97,257,513),(0,2),((-1,0),(-2,0),(16,32),(24,32),(64,8))):
            execute(['./measure',n,0,h,w,-1,offset])
            tests+=1
        print(tests,'boundary checks passed')
