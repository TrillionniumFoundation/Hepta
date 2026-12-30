"""Run named closed profiles over admitted HIA objects. No untrusted data or code execution."""
import json
from copy import copy
from pathlib import Path
import sys

sys.path.insert(0,str(Path(__file__).resolve().parent))
from setup_scaled import stage


def run(entry,packet,out,work,spans):
    from hepta.hia_program_runtime import _Owner,_View
    from drive import digest,need
    import wire_scaled
    # Preserve heap and recursion limits. Nominal packet scans have their own finite tier.
    machine=copy(driver.rs.decoded(entry))
    budget=3_000_000
    if '/composite_' in entry.path:
        budget+=4096*min(len(packet),8192)
    # select_function clears two 16-byte-slot arrays with an 8-byte put loop.
    # Initial and NEXT frames can take this path, typed views and replies cannot.
    if entry.path.endswith('/composite_function_admit.hepta') and (
        not entry.checks or packet[:8]==b'HIAFNX01'
    ):
        budget+=256*2*(8192+262144)
    machine.max_steps=budget
    machine.owners={}
    machine.chains={}
    s=_Owner(-1,bytearray(packet))
    o=_Owner(-2,out)
    w=_Owner(-3,work)
    result,=machine.invoke(next(iter(machine.functions.values())),[_View(s,False),_View(o,True),_View(w,True)])
    facts=machine.resources()
    started=facts.pop('loans_started')
    ended=facts.pop('loans_ended')
    need(digest(s.data)==digest(packet) and started==ended and not any(facts.values()) and
         0<machine.steps<=budget and 0<=result<1<<32,'VM resource or ABI')
    proof=wire_scaled.compare(entry,packet,spans,result,out,work)
    proof.update(vm_budget=budget,vm_steps=machine.steps,loans=started,status=result,output=digest(out),work=digest(work))
    return proof


def sparse(buf):
    blank=bytes(65536)
    for at in range(0,len(buf),len(blank)):
        chunk=bytes(buf[at:at+len(blank)])
        if chunk==blank:
            continue
        delta=len(chunk)-len(chunk.lstrip(b'\0'))
        if delta<len(chunk):
            yield at+delta,chunk[delta:].rstrip(b'\0')


def probe(key,case,packet,o,w,*,seeds=(),buffers=None,denied=False):
    from drive import digest,need,MIB,BOOT,Driver
    path=key if '/' in key else BOOT+key+'.hepta'
    need(path in allowed and not path.endswith('/workspace_build.hepta'),'outside profile')
    need(type(packet) in (bytes,memoryview) and len(packet)<=192*MIB and 0<o<=96*MIB and 0<w<=224*MIB and o+w<=256*MIB,
         'input or capacity')
    if path not in entries:
        entries[path]=Driver(path)
    entry=entries[path]
    need(all(r['case']!=case for r in entry.checks),'duplicate case')
    if buffers is None:
        out,work=bytearray(o),bytearray(w)
    else:
        out,work=[bytearray(v) if isinstance(v,memoryview) else v for v in buffers]
        need(len(out)==o and len(work)==w,'incoming sizes')
    for side,at,raw in seeds:
        need(side in (0,1) and 0<=at<at+len(raw)<=(o,w)[side],'overlay')
        (out,work)[side][at:at+len(raw)]=raw
    spans=[(i,p,raw) for i,buf in enumerate((out,work,packet)) for p,raw in sparse(buf)]
    need(sum(len(r[2]) for r in spans)+256<=8*MIB,'sparse limit')
    obs=dict(case=case,capacity=[o,w],bytes=len(packet),packet=digest(packet),denied=denied,
             initial=[digest(out),digest(work)],pieces=len(spans))
    proof=run(entry,packet,out,work,spans)
    if buffers is not None:
        for buf,result in zip(buffers,(out,work),strict=True):
            if buf is not result:
                buf[:]=result
    obs.update(proof)
    entry.checks.append(obs)
    return obs['status'],out,work,obs


def main():
    global driver,allowed,entries
    import traceback
    with stage() as (driver,allowed,_):
        import scenarios
        from nominal import pin_modules
        pin_modules()
        entries={}
        failed=[]
        for group in scenarios.groups():
            try:
                group()
            except Exception as err:
                traceback.print_exc()
                failed.append(group.__name__)
        for path,entry in sorted(entries.items()):
            record=dict(path=path,object=entry.pair['sha256'],elf=entry.original,source=entry.pair['v1_sha256'],
                        checks=entry.checks)
            print(json.dumps(record,sort_keys=True,separators=(',',':')),flush=True)
        driver.need(not failed,failed)
        driver.need(set(entries)=={p for p in allowed if not p.endswith('/workspace_build.hepta')},'missing path')


if __name__=='__main__':
    sys.modules['scaled']=sys.modules[__name__]
    main()
