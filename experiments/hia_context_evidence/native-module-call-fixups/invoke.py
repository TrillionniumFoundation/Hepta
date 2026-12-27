"""Run one verified metadata controller only, with opaque bytes as data in the VM."""
from material import need,sha,HERE

ENTRY="reassemble"
LIMIT=10_000_000
HEAP=16<<20


def build():
    from hepta.hia_program import verify_program
    from hepta.hia_agent_assembly import assemble_program
    import generator
    text=generator.program()
    need(text==(HERE/"private.hepta").read_bytes(),"helper roundtrip")
    source=(HERE/"gate.hepta").read_bytes()+text.split(b"\n",1)[1]
    program=assemble_program(source)
    need(program.sha256==verify_program(program.canonical_bytes).sha256,"whole Core")
    return program,dict(sha256=program.sha256,functions=len(program.as_dict()["functions"]),
              source_bytes=len(source),assembly_sha256=sha(source),core_bytes=len(program.canonical_bytes))


def sample(data,obj,text):
    return [*data,b"\xa5"*len(obj),b"\x5a"*len(text)]


def run(program,buffers,fail_at=None):
    from hepta.hia_program_runtime import _Machine,_Owner,_View
    machine=_Machine(program,LIMIT,HEAP,fail_at,256)
    owners=tuple(_Owner(-1-i,bytearray(x)) for i,x in enumerate(buffers))
    args=[_View(v,i>=3) for i,v in enumerate(owners)]
    values=machine.invoke(machine.functions[ENTRY],args)
    payload=[bytes(o.data) for o in owners]
    need(payload[:3]==buffers[:3] and len(values)==1,"immutable inputs")
    ledger=machine.report(ENTRY,"returned",values,external_roots=owners)
    need(not machine.owners and not machine.chains and machine.loans_started==machine.loans_ended and
         all(v.active and v.parent is owners[i] and v.mutable==(i>=3) for i,v in enumerate(args)),"balanced leases")
    return values[0],payload[-2:],dict(steps=ledger["steps"],resources=ledger["resources"])
