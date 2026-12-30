"""Reject altered reports before considering full report digests."""
from pathlib import Path
from copy import deepcopy
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
import analyze as a


def main():
    inputs=a.get_inputs(a.parse())
    a.check(*inputs)
    total=0
    def reject(edit):
        nonlocal total
        data,ws=deepcopy(inputs[:2])
        index=a.unique(data)
        def c(stem,i=0):
            return index['examples/hia_bootstrap/'+stem+'.hepta']['checks'][i]
        edit(data,c,ws)
        try:
            a.check(data,ws,*inputs[2:])
        except ValueError:
            total+=1
        else:
            raise RuntimeError('accepted altered report '+str(total+1))

    reject(lambda d,c,w:w.update(scaled_budget=3000000))
    reject(lambda d,c,w:w.update(vm_steps=3000000))
    reject(lambda d,c,w:w.update(native_limits_changed=True))
    reject(lambda d,c,w:w.update(compared=w['status']))
    reject(lambda d,c,w:w['bytes_per_component'].reverse())
    reject(lambda d,c,w:w['producer'].update(adapter='0'*64))
    reject(lambda d,c,w:d.append(d[0]))
    reject(lambda d,c,w:d.pop())
    reject(lambda d,c,w:d[0].update(elf='0'*64))
    reject(lambda d,c,w:d[-1].update(source='0'*64))
    reject(lambda d,c,w:d[-1].update(object='0'*64))
    reject(lambda d,c,w:c('job_submit').update(pieces=8193))
    reject(lambda d,c,w:c('job_submit').update(wire_bytes=255))
    reject(lambda d,c,w:c('job_cancel').update(compared=128))
    reject(lambda d,c,w:c('job_submit',1).update(packet='0'*64))
    reject(lambda d,c,w:c('job_submit_launch')['facts'].update(request=0))
    reject(lambda d,c,w:c('job_observation',1)['initial'].__setitem__(0,'0'*64))
    reject(lambda d,c,w:c('job_launch')['capacity'].__setitem__(1,16*a.MIB))
    reject(lambda d,c,w:c('mcp_job_bridge_compat')['facts'].update(offset=0))
    reject(lambda d,c,w:c('mcp_service_session')['facts'].update(sdk='0'*64))
    reject(lambda d,c,w:c('mcp_service_http_session')['facts']['helper'].update(elf='0'*64))
    reject(lambda d,c,w:c('mcp_canonical').update(rlimit_as=48*a.MIB))
    reject(lambda d,c,w:c('mcp_canonical',-1).update(status=1))
    reject(lambda d,c,w:c('mcp_service_reply').update(vm_steps=3000001))
    reject(lambda d,c,w:c('mcp_service_config').update(full='bad'))
    reject(lambda d,c,w:c('mcp_input_diagnostic').update(status=1))
    reject(lambda d,c,w:c('mcp_service_admission',-1).update(denied=False))
    reject(lambda d,c,w:c('slot_status_result')['facts'].update(receipt='0'*64))
    reject(lambda d,c,w:c('agent_journal',1)['facts'].update(incoming='0'*64))
    reject(lambda d,c,w:c('core_workspace_materialize').update(packet='0'*64))
    reject(lambda d,c,w:c('composite_constructor_render').update(bytes=1))
    reject(lambda d,c,w:c('composite_function_admit').update(vm_budget=3000000))
    reject(lambda d,c,w:c('composite_function_render').update(packet='0'*64))
    reject(lambda d,c,w:c('composite_function_advanced')['initial'].__setitem__(1,'0'*64))
    reject(lambda d,c,w:c('composite_constructor_owner',1)['facts'].update(index=900))
    reject(lambda d,c,w:c('composite_outer_owner')['facts'].update(body='bad'))
    reject(lambda d,c,w:next(k for r in d for k in r['checks'] if 'canonical' in k['facts'])['facts'].update(canonical='0'*64))
    print('altered traces refused',total)


if __name__=='__main__':
    main()
