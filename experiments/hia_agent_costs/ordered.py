"""Derive the timed driver from the fixed six-lane experiment before any measurements."""
from hashlib import sha256
from pathlib import Path
import sys

HERE=Path(__file__).resolve().parent
MIX='adac5c87eae390cc913dbefb1d5bda2ebc0264f313c45522021cb4f832e6cb88'
INPUT='6436ed1e07daa8ae7cba5a04eac7766320f649816bf681022164ecdc7ab92c4b'
OLD='bec317e757a6fbf55a4058a698eed34f4af9627604ecd016d3b64250af5f7e34'


def driver():
    base=(HERE/'mix.py').read_bytes()
    if sha256(base).hexdigest()!=MIX:
        raise ValueError('unexpected baseline')
    code=base.decode()
    def replace(before,after):
        nonlocal code
        if code.count(before)!=1:
            raise ValueError('harness revision')
        code=code.replace(before,after)
    replace(OLD,INPUT)
    replace('hia.experimental.mix-times.v1','hia.experimental.ordered-times.v1')
    replace('static constexpr Job cases[]','struct Sequence{Job periods[8]; unsigned size;};\n'
            'static constexpr Sequence cases[]')
    replace('auto result=whole(c,lane);','U result=0;\n'
            '                for(unsigned j=0;j<c.size;j++)result+=whole(c.periods[j],lane);')
    replace('for(int b=0;b<10;b++)expected+=oracle[b]*c.batches[b];',
            'for(unsigned j=0;j<c.size;j++)for(int b=0;b<10;b++)expected+=oracle[b]*c.periods[j].batches[b];')
    replace("jobs=','.join('{{'+','.join(map(str,j['batches']))+'},'+str(j['first'])+','+str(j['guard'])+'}' for j in cases)",
            """def sequence(j):
        parts=['{{'+','.join(map(str,b))+'},'+str(m)+','+str(n)+'}'
               for b,m,n in zip(j['batches'],j['greedy'],j['path'],strict=True)]
        return '{{'+','.join(parts)+'},'+str(len(parts))+'}'
    jobs=','.join(map(sequence,cases))""")
    return code


if __name__=='__main__':
    sys.stdout.write(driver())
