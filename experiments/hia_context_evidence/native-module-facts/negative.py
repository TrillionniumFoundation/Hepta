"""Static controls including limits that the fact reader alone deliberately cannot certify."""
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
import driver as d
from driver import need,sha,pretty,q,HERE
from runfacts import commit


def run():
    args,c,*_=d.setup()
    import bridge,compose
    from hepta.hia_agent_assembly import assemble_program
    from hepta.hia_program import verify_program,HIAProgramRejected
    reader,identity=d.compile_reader()
    kernel,_=bridge.kernel()
    src=(HERE/"examples.hepta").read_bytes()
    original=assemble_program(src)
    raw=original.canonical_bytes
    status,initial,trace=d.extract(reader,raw)
    need(status==0,"example")
    h,details=commit(kernel,raw,initial)
    need(h==bridge.facts(original.as_dict()) and q(h,65536)==1 and q(h,0)==2,"two shared prefixes")
    cases={}
    def refuse(label,old,new,want):
        need(raw.count(old)==1,"active mutation "+label)
        alt=raw.replace(old,new)
        status,index,rows=d.extract(reader,alt)
        if args.verbose:
            print(label,status,file=sys.stderr,flush=True)
        need(status==want and index is None,"wrong refusal "+label+" got "+str(status))
        cases[label]=dict(input=sha(alt),code=status,transactions=len(rows))
    refuse("envelope",b'{"functions":[',b'{"Functions":[',2)
    refuse("wrong_schema",b'hepta.hia.program.v9',b'hepta.hia.program.v8',7)
    refuse("unknown_ssa",b'["y"]',b'["q"]',15)
    refuse("own_call_result",b'["y"]',b'["z"]',15)
    refuse("literal",b'{"value":1}',b'{"value":-1}',18)
    refuse("unknown_primitive",b'"buffer.load"',b'"buffer.else"',21)
    refuse("invalid_cast",b'"mode":"wrap"',b'"mode":"other"',18)
    refuse("duplicate_output",b'"name":"z"',b'"name":"y"',23)
    refuse("unknown_type",b'"type":"u8"',b'"type":"bad"',23)
    refuse("wrong_effect_order",b'["read","trap"]',b'["trap","read"]',27)
    refuse("unreported_load",b'["read","trap"]',b'["trap"]',28)
    refuse("duplicate_function",b'"name":"shared_prefix_2"',b'"name":"shared_prefix_1"',30)
    refuse("foreign_call",b'"function":"shared_prefix_2"',b'"function":"shared_prefix_3"',36)
    refuse("wrong_argument",b'["y"]',b'["x"]',37)
    refuse("wrong_arity",b'["y"]',b'["y","x"]',37)
    refuse("wrong_call_result",b'"name":"z","type":"u32"',b'"name":"z","type":"u64"',37)
    refuse("unreported_call_effect",b'["trap"]',b'["write","trap"]',38)
    # The following alternatives make it through the lexical fact stage. The
    # owner digest or official verification must still reject substitution.
    limits={}
    for label,old,new,legal in (
            ("constant_changed",b'{"value":1}',b'{"value":2}',True),
            ("module_changed",b'facts_example',b'facts_altered',True),
            ("noncall_undefined",b'["d","k"]',b'["d","j"]',False),
            ("large_value",b'{"value":1}',b'{"value":4294967296}',False)):
        alt=raw.replace(old,new)
        status,index,_=d.extract(reader,alt)
        need(status==0 and index is not None,"expected reader boundary")
        committed,_=commit(kernel,alt,index)
        need(committed!=h and (index==initial)==(label!="large_value"),"identity changed")
        try:
            approved=verify_program(alt)
        except HIAProgramRejected as exc:
            official=exc.code
            need(not legal,"unexpected Core rejection")
        else:
            need(legal and approved.canonical_bytes==alt,"unexpected acceptance")
            official="accepted"
        limits[label]=dict(core=official,metadata_equal_without_hashes=index==initial,
                           new_facts=sha(committed),replacement_authorized=False,source=sha(alt))
    # Private continuation, finalization cannot run first or twice.
    pad=raw+bytes(64)
    empty=bytes(131072)
    result,_,_,_=d.segment(reader,"finalize",pad,empty,empty)
    need(result==35,"not yet scanned")
    done,scan,state,_=d.segment(reader,"extract",pad,empty,empty)
    need(done==100,"finished scan")
    ready,table,released,_=d.segment(reader,"finalize",pad,scan,state)
    need(ready==0,"resolved once")
    again,_,_,_=d.segment(reader,"finalize",pad,table,released)
    need(again==35,"already resolved")
    dirty,_,_,_=d.segment(reader,"extract",pad[:-1]+b"\x01",empty,empty)
    need(dirty==2,"padding identity")
    c.parent.checkout(c.h)
    return dict(reader=identity,example=dict(raw=sha(raw),source=sha(src),partial=sha(initial),complete=sha(h),
                trace=trace,witness=details),reject=cases,boundaries=limits,
                protocol=dict(premature=result,repeated=again,nonzero_padding=dirty),
                generated_target_executed=False,object_emitted=False)

if __name__=="__main__":
    sys.stdout.buffer.write(pretty(run()))
