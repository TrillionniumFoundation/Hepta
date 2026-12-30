"""Recheck tuned choices, equality of method budgets, sample counts and raw medians."""
from pathlib import Path
import sys
import json
from hashlib import sha256
from statistics import median

HERE = Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
from measure import ALL, CONTEXT, GROUPS


def need(ok):
    if not ok:
        raise ValueError('inconsistent or incomplete timing record')


def verify(record, names, count):
    need(set(record['ns']) == set(names))
    need(all(len(v)==count and all(type(x) is int and x > 0 for x in v) for v in record['ns'].values()))
    med = {k:median(v) for k,v in record['ns'].items()}
    need(med==record['median_ns'])
    return med


def report(data):
    raw = (HERE/'initial.json').read_bytes()
    first = json.loads(raw)
    need(data['initial_sha256']==sha256(raw).hexdigest())
    need(first['picks']==data['selected'] and data['correctness']==first['checks'])
    verify_names = ['hia','cpp','rust','gcc_scalar_source','rust_scalar_source']
    for task in CONTEXT:
        train = verify(first['tune'][task],ALL,14)
        selected = first['picks'][task]
        need(selected == {k:min(v,key=train.get) for k,v in GROUPS.items()})
        original = verify(first['test'][task],ALL,28)
        cell = data['results'][task]
        med = verify(cell,verify_names,40)
        need(cell['hia_wins']=={k:sum(a<b for a,b in zip(cell['ns']['hia'],v))
                                for k,v in cell['ns'].items() if k!='hia'})
        need(cell['hia_ratio']=={k:round(med['hia']/v,6) for k,v in med.items() if k!='hia'})
        print(task,selected,'initial ratios',*(round(original[selected['hia']]/original[selected[k]],5)
              for k in ['cpp','rust']),'confirmation ratios',cell['hia_ratio'])


if __name__ == '__main__':
    report(json.loads((HERE/'confirmation.json').read_bytes()))
