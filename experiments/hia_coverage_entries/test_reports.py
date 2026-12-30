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
    for name in ('root','entries','protocol','driver','ledger','observed','budgets'):
        p.add_argument('--'+name,required=True,type=Path)
    args=p.parse_args()
    values=report.inputs(args)
    report.check(*values)
    total=0

    def reject(change):
        nonlocal total
        frames,ledger,first,gaps,budget=deepcopy(values)
        rows={r['path']:r for r in frames}
        def call(name,index=0):
            return report.by_path(rows,name)[index]
        change(frames,call,budget)
        try:
            report.check(frames,ledger,first,gaps,budget)
        except ValueError:
            total+=1
        else:
            raise RuntimeError('accepted altered trace')
    bad='0'*64
    reject(lambda f,c,b:f.append(f[0]))
    reject(lambda f,c,b:f.pop())
    reject(lambda f,c,b:f[0].update(elf=bad))
    reject(lambda f,c,b:f[0]['checks'][0].update(capture=[0,0]))
    reject(lambda f,c,b:f[0]['checks'][0].update(steps=3000001))
    reject(lambda f,c,b:f[0]['checks'][0].update(adapter=''))
    reject(lambda f,c,b:f[0].update(balanced_loans=[[0,1,0]]))
    reject(lambda f,c,b:next(r for r in f if r['helpers'])['helpers'][0].update(object=bad))
    reject(lambda f,c,b:c('agent_store/word_filter',7).update(initial=bad))
    reject(lambda f,c,b:c('agent_store/word_filter',7).update(initial_output=bad))
    reject(lambda f,c,b:c('agent_store/word_filter',5)['facts'].update(cursor=0))
    reject(lambda f,c,b:c('agent_store/word_filter',-2).update(output=bad))
    reject(lambda f,c,b:c('agent_store/controller',1)['facts'].update(descriptor=9))
    reject(lambda f,c,b:c('agent_store/namespace_opener').update(packet=bad))
    reject(lambda f,c,b:c('agent_store/update_format')['facts'].update(assignment=bad))
    reject(lambda f,c,b:c('agent_store/update_math')['facts'].update(match=False))
    reject(lambda f,c,b:c('agent_store/current_insert_sequence',-2)['facts'].update(body=bad))
    reject(lambda f,c,b:c('worker_report')['facts'].update(op=9))
    reject(lambda f,c,b:c('core_workspace_json').update(packet=bad))
    reject(lambda f,c,b:c('mcp_terminal_admission',2).update(status=50))
    reject(lambda f,c,b:c('mcp_service_audit_transport',-1)['facts'].update(target=1))
    reject(lambda f,c,b:c('mcp_job_bridge_process').update(bytes=8))
    reject(lambda f,c,b:c('mcp_request_audit_batch').update(overlays=[[1,-1]]))
    reject(lambda f,c,b:b.update(counted_as_paired=True))
    reject(lambda f,c,b:b['workspace_build'].update(size=0))
    reject(lambda f,c,b:b['vm_refusals'][0].update(budget=3000001))
    print('altered traces refused',total)


if __name__=='__main__':
    main()
