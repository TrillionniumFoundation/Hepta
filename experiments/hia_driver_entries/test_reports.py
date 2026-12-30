"""Negative controls for the structural analyzer before comparing the full pin."""
from copy import deepcopy
from pathlib import Path
import argparse
import json
import sys

sys.path.insert(0,str(Path(__file__).resolve().parent))
import analyze as report


def main():
    p=argparse.ArgumentParser(description=__doc__)
    for name in ('entries','previous','ledger','observed'):
        p.add_argument('--'+name,required=True,type=Path)
    args=p.parse_args()
    ledger=report.rows(args.ledger,report.LEDGER)
    first=report.rows(args.entries/'entries.jsonl',report.FIRST)
    gaps=report.rows(args.previous/'remaining.jsonl',report.PRIOR)
    frames=list(map(json.loads,args.observed.read_bytes().splitlines()))
    report.check(frames,ledger,first,gaps)
    total=0
    def reject(change):
        nonlocal total
        data=deepcopy(frames)
        rows={r['path']:r for r in data}
        def call(name,index=0):
            return report.by_path(rows,name)[index]
        change(data,call)
        try:
            report.check(data,ledger,first,gaps)
        except ValueError:
            total+=1
        else:
            raise RuntimeError('accepted altered trace')
    bad='0'*64
    reject(lambda f,c:f.append(f[0]))
    reject(lambda f,c:f.pop())
    reject(lambda f,c:f[0].update(elf=bad))
    reject(lambda f,c:c('job_entry',1).update(initial_output=bad))
    reject(lambda f,c:c('job_entry',1).update(overlays=[[8,-1]]))
    reject(lambda f,c:c('worker_prepare').update(capture=[0,0]))
    reject(lambda f,c:c('mcp_job_bridge_files').update(initial=bad))
    reject(lambda f,c:c('mcp_job_bridge_status').update(initial=bad))
    reject(lambda f,c:c('mcp_service_response').update(state=bad))
    reject(lambda f,c:c('json_wire',-1).update(status=2))
    reject(lambda f,c:c('installed_release_ledger',2)['facts'].update(sequence=3))
    reject(lambda f,c:c('scalar_leaf_native')['facts'].update(length=100))
    reject(lambda f,c:c('arm64_object_container')['facts'].update(text=bad))
    reject(lambda f,c:c('job_receipt').update(steps=3000001))
    reject(lambda f,c:c('job_receipt').update(adapter=''))
    reject(lambda f,c:c('controller_probe').update(bytes=256))
    print('altered traces refused',total)


if __name__=='__main__':
    main()
