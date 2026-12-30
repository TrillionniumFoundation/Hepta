"""VM-emitted verified support data and ARM64 relocatable objects. Never execute link products."""
from struct import unpack_from
from types import SimpleNamespace
from dataclasses import dataclass
from unittest.mock import patch
import runpy
import sys
import drive
from drive import Driver,MIB,digest,need,q
from bundle import E,reject

A=E+'a64_'
SUPPORT=[
    ('start',b'HIA64ST1'+q(0x2468),'1b4c1e54ff6d9b659020d9a1c122a2e46231ece2d71f4642684dbad5ee802f54',
     'e71ddfb6227bd130b3ebb8c30484caa321c335ab670a048437685e3f3a3cf06b'),
    ('runtime',b'HIA64RT1'+q(0),'3c72186a8adbb179fee2ad284638387d79e7512736a60a7127a123d65cd2ce04',
     '76263fcb609bd7ae69170f9f2e30408093b82bcf7c5f23da670e8d5b9eb804e4')]


@dataclass(eq=False)
class Unit:
    path: str
    pair: dict
    checks: list
    loan_events: list


def support(name,raw,src,expected):
    # These two HIA programs were added after the 502-entry inventory.
    # Evaluate Core only and require independent historical object identities.
    item=Unit(path=A+name+'_native/'+name+'.hepta',
                         pair=dict(command=['flat'],v1_sha256=src),checks=[],loan_events=[])
    state,ticks=drive.machine.vm(item,raw,bytes(MIB),bytes(MIB))
    n=unpack_from('<I',state,len(state)-4)[0]
    data=state[:n]
    need(0<n<=MIB and digest(data)==expected and not item.loan_events,('ARM support',n,ticks))
    return data,ticks


def linker(d):
    from samples import a64_words
    drive.rs.pin(drive.rs.root/'hepta/hia_machine_aarch64_elf.py',
                 '5de61dd4d97d902708392a7916686b7ae02548c9b688ee20f07fa79f77fae30c')
    from hepta.hia_machine_aarch64_elf import write_elf_object
    oracle=drive.rs.root/(A+'static/reference.py')
    drive.rs.pin(oracle,'28e7dc931415f406d4fbec02c396b5eafc82dc292b4fcd843314d672d0484daf')
    with patch.dict(sys.modules,packet=SimpleNamespace(need=need,pin=digest)):
        expected=runpy.run_path(str(oracle))['expected']
    generated=[support(*args) for args in SUPPORT]
    writer=Driver(A+'self/writer.hepta')
    opts=dict(out=65536,work=4096)
    for value in (6,73):
        code=a64_words(value,False)
        raw=write_elf_object(code,[dict(name='f0',offset=0,size=len(code),**{'global':True})],[])
        frame=b'HIA64SE1'+q(1,2,len(code),0,0,0,0)+b'f0'+code
        writer.expect(str(value),frame,q(len(raw))+raw,out=590856,work=8,code=0)
        unit=writer.prior[0][8:8+len(raw)]
        writer.facts(object=digest(unit))
        objects=[pair[0] for pair in generated]+[unit]
        executable,text,meta=expected(*objects)
        need(code==text and len(executable)==65536,('text',len(text),len(executable)))
        packet=b'HIALINK1'+q(*map(len,objects))+b''.join(objects)
        d.expect(str(value),packet,executable,**opts)
        d.facts(objects=list(map(digest,objects)),support_steps=[pair[1] for pair in generated],**meta)
    d.helpers.append(writer.report())
    reject(d,packet[:-1],**opts)


def tests():
    return {A+'static/linker.hepta':linker}
