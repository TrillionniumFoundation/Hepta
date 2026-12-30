"""Dedicated finite Core budget for workspace_build. Keep all native limits unchanged."""
from copy import copy
from pathlib import Path
from struct import pack
import json
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
from setup_scaled import stage


def check(d,history):
    from hepta.hia_program_runtime import _Owner,_View
    from drive import BOOT,Driver,MIB,component,digest,need,q,record
    programs=['core_workspace_json','core_admission','core_json_frontend','selfhost']
    objects=[component(BOOT+name+'.hepta') for name in programs]
    packet=b''.join(record(o) for o in objects)
    expected=b'HIAWCP02'+q(*map(len,objects),1)+b''.join(objects)
    source=BOOT+'workspace_build.hepta'
    producer=history['workspace_build']
    prior=history['vm_refusals'][1]
    size=len(expected)
    budget=3_000_000+32*len(packet)
    cap=2*MIB
    need(len(packet)==1_728_502 and size==1_728_518 and digest(packet)==prior['packet']==producer['packet'] and
         digest(expected)==producer['frame'] and prior['budget']==3_000_000 and
         prior['error']=='E_HIA_BUDGET_STEPS' and prior['path']==source,'prior')
    image=Driver(source)
    native=d.machine.Paired.prepare(image,cap,MIB)
    chunks={k:digest(v) for k,v in zip(programs,objects,strict=True)}
    adapter=image.frames[f'{cap}/{MIB}']
    need(producer['adapter']==adapter and producer['components']==chunks and image.original==producer['elf']
         and image.pair['sha256']==producer['object'],'producer')
    child=d.rs.e.limited_entry(native,bytes(cap+MIB)+packet,False)
    readback=expected.ljust(cap,b'\0')+bytes(MIB)+pack('<I',size)
    need(child.returncode==0 and not child.stderr and child.stdout==readback,'native framing')
    machine=copy(d.rs.decoded(image))
    need(machine.max_steps==prior['budget'] and budget<60_000_000,'unexpected baseline')
    machine.owners={}
    machine.chains={}
    machine.max_steps=budget
    s=_Owner(-1,bytearray(packet))
    o=_Owner(-2,bytearray(cap))
    w=_Owner(-3,bytearray(MIB))
    result,=machine.invoke(next(iter(machine.functions.values())),[_View(s,False),_View(o,True),_View(w,True)])
    need(s.data==packet and result==size and not any(machine.resources().values()),'VM status/resources')
    need(o.data+w.data+pack('<I',result)==child.stdout and machine.steps>prior['budget'],'VM full readback')
    return dict(path=source,source=image.pair['v1_sha256'],baseline=prior,producer=producer,
                compared=len(readback),output=digest(o.data),state=digest(w.data),status=result,
                bytes_per_component=list(map(len,objects)),vm_steps=machine.steps,scaled_budget=budget,
                framed_digest=digest(readback),native_limits_changed=False)


if __name__=='__main__':
    with stage() as (d,gaps,history):
        report=check(d,history)
        d.need(report['path'] in gaps,'unexpected')
        print(json.dumps(report,sort_keys=True,indent=2))
