"""Re-emit source pages and run the verified HIA packer, with no merged host oracle.

The prior, fixed manifest binds authorized jobs and expected sizes/hashes. No
input data, output pathname, linker or native execution option is accepted.
"""
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
from material import setup,source_objects,need,sha,pretty
from run import CONTROLLER,authorize
import invoke,ranges


def main():
    args,c,prior,reference=setup()
    program,meta=invoke.build()
    need(program.sha256==CONTROLLER,"authorized Core")
    results={}
    for k,donor,docs,sizes,entry,rows,addresses,h,stats in source_objects(args,c,prior,reference):
        data=[h,*[img.object_bytes for img in donor]]
        ref=reference[k]
        binding=authorize(k,ref,data)
        expected=ref["relocatable"]["canonical"]
        layout=ref["linked"]["paths"]["linked.so"]
        buffers=[*data,b"\xa5"*expected["bytes"],b"\x5a"*layout["text_bytes"]]
        code,outputs,ledger=invoke.run(program,buffers)
        need(code==0 and list(map(sha,outputs))==[expected["sha256"],layout["text"]],"target identity")
        observed=ranges.audit(*data,*outputs)
        results[k]=dict(status=code,bindings=binding,checked=observed,vm=ledger)
    return dict(program=meta,records=results,host_repacked=False,linker_invoked=False,
                generated_target_loaded=False,generated_target_executed=False)


if __name__=="__main__":
    sys.stdout.buffer.write(pretty(main()))
