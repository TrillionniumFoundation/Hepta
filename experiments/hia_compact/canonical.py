"""Admit a fixed checkout as Core before deriving two exact source representations."""
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
from collections import Counter
import json
import sys
import zlib

HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[1]
sys.path[:0]=[str(ROOT),str(HERE.parent/'hia_a64_driver'),str(HERE.parent/'hia_agent_audit')]
from hepta import hia_agent_assembly as asm
from hepta.hia_program import verify_program
from authoring import authoring
from replay import files_at,need,pin

REF='26738226021740aa4d18b6da398e90468c5ecdbd'


def one(item):
    path,raw,folder=item
    if raw.lstrip().startswith(b'{'):
        core=verify_program(raw)
        return dict(path=path,source=pin(raw),core=core.sha256,kind='json')
    core=asm.assemble_program(raw)
    normal,short,counts=authoring(core,asm)
    v1=normal.encode()
    v2=short.encode()
    need(v1!=v2 and len(v2)<=len(v1),path)
    packed=zlib.compress(v1+v2,1)
    (folder/pin(path.encode())).write_bytes(packed)
    return dict(path=path,source=pin(raw),core=core.sha256,kind='assembly',v1=pin(v1),v2=pin(v2),
                original=len(raw),normal=len(v1),compact=len(v2),changes=counts)


def run(folder,jobs):
    folder.mkdir(mode=0o700)
    total,files=files_at(REF)
    counts=Counter()
    sizes=Counter()
    records=[]
    kinds=Counter()
    with ProcessPoolExecutor(max_workers=jobs) as workers:
        for i,r in enumerate(workers.map(one,[(path,data,folder) for path,data in sorted(files.items())])):
            kinds[r['kind']]+=1
            if r['kind']=='assembly':
                counts.update(r['changes'])
                sizes.update({k:r[k] for k in ('original','normal','compact')})
            records.append(r)
            if not i%25:
                print(i,r['path'],file=sys.stderr,flush=True)
    return dict(schema='hia.experimental.compact-source.v1',head=REF,files=total,rows=records,kinds=kinds,
                transforms=counts,totals=sizes,driver=pin(Path(__file__).read_bytes()),
                reference=pin((HERE.parent/'hia_agent_audit/authoring.py').read_bytes()))


if __name__=='__main__':
    print(json.dumps(run(Path(sys.argv[1]).resolve(),int(sys.argv[2])),sort_keys=True,indent=2))
