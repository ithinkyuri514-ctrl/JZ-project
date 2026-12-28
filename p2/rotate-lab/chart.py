import json
from pathlib import Path
from summary import data,us,d,low,pred,tile,summary
points=[dict(c=r['cfg'],n=r['n'],s=r['shift'],h=r['h'],w=r['w'],m=d(r),l=low(r),
             p=pred(r),rd=r['D1mr'],wr=r['D1mw'],solo=r['solo_w'],shared=r['pred_w'],
             t=round(us(r),3),name=tile(r)) for r in data]
template=Path(__file__).with_name('view.html.in').read_text(encoding='utf8')
Path('分块实验.html').write_text(template.replace('/*DATA*/',json.dumps([points,summary],separators=(',',':'))),encoding='utf8')
