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
    for name in ('entries','driver','ledger','observed'):
        p.add_argument('--'+name,required=True,type=Path)
    args=p.parse_args()
    report.setup(args.driver)
    ledger=report.rows(args.ledger,report.LEDGER)
    first=report.rows(args.entries/'entries.jsonl',report.FIRST)
    gaps=report.rows(args.driver/'remaining.jsonl',report.BASELINE)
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
    reject(lambda f,c:c('agent_store/producer',1).update(initial_output=bad))
    reject(lambda f,c:c('agent_store/stager',1).update(overlays=[[8,-1]]))
    reject(lambda f,c:c('elf_static_linker').update(capture=[0,0]))
    reject(lambda f,c:c('mcp_request_audit_files')['facts'].update(previous=bad))
    reject(lambda f,c:c('mcp_request_audit_root')['facts'].update(source=1))
    reject(lambda f,c:c('mcp_request_audit_response').update(state=bad))
    reject(lambda f,c:c('mcp_request_audit_index_tree',-1).update(denied=False))
    reject(lambda f,c:c('mcp_request_audit_index_tree').update(bytes=0))
    reject(lambda f,c:c('agent_store/producer',2)['facts'].update(frame=bad))
    reject(lambda f,c:c('agent_transaction_stager',-2)['facts'].update(staged=bad))
    reject(lambda f,c:c('agent_transaction_writer').update(packet=bad))
    reject(lambda f,c:c('agent_store/sequence',2)['facts'].update(row=bad))
    reject(lambda f,c:c('borrowed_module_frontend')['facts'].update(frame=bad))
    reject(lambda f,c:c('borrowed_cfg_module_linker')['facts']['objects'].pop())
    reject(lambda f,c:next(r for r in f if r['balanced_loans'])['balanced_loans'][0].__setitem__(2,0))
    reject(lambda f,c:next(r for r in f if r['helpers'])['helpers'][0].update(object=bad))
    reject(lambda f,c:c('agent_store/insert').update(steps=3000001))
    reject(lambda f,c:c('agent_store/insert').update(adapter=''))
    print('altered traces refused',total)


if __name__=='__main__':
    main()
