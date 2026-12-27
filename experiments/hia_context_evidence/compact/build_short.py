"""Replay only the pinned, preexisting Linux B3 compiler. Never load its output."""
from argparse import ArgumentParser
import json
from pathlib import Path
import sys
from tempfile import TemporaryDirectory

HERE=Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent/"choose"))
import compare_choose_b3 as c


def build(args):
    original=c.run(args)
    c.need(original["v95_b3_object_bytes_equal"],"baseline objects")
    from tools import qualify_hia_selfhost as q
    from hepta.hia_agent_assembly import assemble_program, render_assembly
    data=(HERE/"choose_short.hepta").read_bytes()
    c.need(c.digest(data)=="365aa02edf042df0aa938bc95fd3d6f552c9cc7b3639169aa4cf706361713c61","short source")
    base=assemble_program(data)
    public=assemble_program(data.replace(b"\nfn choose",b"\nexports(choose)\nfn choose"))
    c.need(public.as_dict()==dict(base.as_dict(),exports=["choose"]), "unexpected export change")
    wire=render_assembly(public).encode()
    c.need(assemble_program(wire).canonical_bytes==public.canonical_bytes and
           c.digest(wire)=="0b7b2662aa945941acafd6bc3a3180f3f93e364d514420d3cde30827506a187e","canonical transport")
    compiler=args.compiler.read_bytes()
    c.need(len(compiler)==628108 and c.digest(compiler)==c.B3,"compiler changed")
    with TemporaryDirectory() as temp:
        folder=Path(temp)
        image=folder/"B3.image.bin"
        image.write_bytes(compiler)
        row,out=q.invoke(folder,"short",image,wire)
        n=row["core_u32"]
        c.need(row["status"]=="returned" and row["abi_status"]==0 and n==1448
               and row["artifact_sha256"]==row["image_sha256"]==c.B3 and row["runner_sha256"]==c.RUNNER
               and row["input_sha256"]==row["source_sha256"]==c.digest(wire)
               and row["source_unchanged"] is True and row["forbidden_compiler_modules_loaded"]==[]
               and row["output_sha256"]==c.digest(out) and len(out)==q.CAPACITY==1<<20
               and out[n:]==b"\xa5"*(len(out)-n),"native output")
        obj=out[:n]
        c.need(c.digest(obj)=="8ce9545bf7fb6a6d997805f777b65e279eb33933f58ea86275ef9446c323261f"
               and obj==bytes.fromhex(json.loads((HERE/"object.json").read_bytes())["object_hex"]),"short object")
        desc,_=c.inspect(obj,folder,"short-object")
        c.need(not desc["imports"] and not desc["text_relocations"],"object shape")
    c.checkout(args.v97_root,c.V97)
    c.checkout(args.mobile_root,c.MOBILE)
    return dict(schema="hia.experiment.short-choose.v1",compiler=c.B3,source=c.digest(data),
                core=base.sha256,core_with_exports=public.sha256,asm_v1=c.digest(wire),
                output_buffer_sha256=c.digest(out),object=desc,host_serialized=True,
                build_output_executed=False,production_activated=False)


if __name__=="__main__":
    parser=ArgumentParser(description=__doc__)
    for key in ("v97-root","mobile-root","compiler"):
        parser.add_argument("--"+key,required=True,type=Path)
    print(json.dumps(build(parser.parse_args()),sort_keys=True,indent=2))
