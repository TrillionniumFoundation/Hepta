"""Emit one explicitly selected reference product. Never load or run submitted code."""
from __future__ import annotations

import argparse
import json
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path[:0] = [str(HERE), str(ROOT)]
import check_loop as loop
from check_loop import pin, need, fixed
from hepta import hia_context_planner as planner

FRAMES = "358139bfd33e803577c05c7913ccf1304984b3a7901862955a35ba9caecc29db"
TOOLS = {
    loop.PRODUCER: (HERE/"fold_loop.hepta", loop.AUTHOR),
    loop.LINKER: (HERE.parent/"hia_multi_leaf/native/link.hepta", loop.LINK_SRC),
    "4ef5739c2b723fab4073694939509bd489d4a143d5af2d53f175ecac4577774b":
        (HERE/"packed_loop.hepta", "73d49f43302f0af03f78647bb075480eb46fd752b883ac6d0e2427551531a53c"),
    "bc7cedb377780bddbdefa10ba6303f4c2ae261ec55de393512991dd92bf1954f":
        (HERE/"wide_loop.hepta", "a97fdd9786dc50d314cff935b4fad90ef40290dd85cdb53a99b3124938270b3b"),
    "31a5689a99b96bc478643a60b7cfe5c5f2be417b25889f00756b643c74fae8d6":
        (HERE/"sad_loop.hepta", "1964329a69d6e2c1b9e0efb3bd9338cc9ad605caf649bf486420f786a4ee555e"),
}


def wire(item):
    return json.dumps(item,sort_keys=True,allow_nan=False,separators=(",",":")).encode("ascii")


class Builder:
    def __init__(self, compiler, work):
        self.work = work
        with compiler.open("rb") as stream:
            self.compiler = stream.read((5<<20)+1)
        self.identity = pin(self.compiler)
        need(self.identity in (loop.COMPILER, FRAMES), "unreviewed compiler")
        self.programs = {}

    def tool(self, identity):
        need(identity in TOOLS, "unknown builder")
        if identity not in self.programs:
            path,source = TOOLS[identity]
            raw = fixed(path,source,1<<17)
            parsed = loop.assemble_program(raw)
            other = loop.render_assembly(parsed).encode()
            need(parsed.canonical_bytes==loop.assemble_program(other).canonical_bytes,
                 "tool spelling")
            code = loop.invoke(self.compiler,raw,self.work)
            need(pin(code)==identity and code==loop.invoke(self.compiler,other,self.work),
                 "two matching HIA builds required")
            self.programs[identity] = code
        program = self.programs[identity]
        need(pin(program)==identity, "changed builder")
        return program

    def emit(self, raw, proof_key, timing_key):
        request = planner.read_request(raw)
        result = planner.plan_context(request)
        need(result["status"]=="candidates" and not result["execution_authorized"]
             and not result["replacement_enabled"], "unsupported request")
        matches = [c for c in result["candidates"]
                   if c["proof_key"]==proof_key and c["timing_key"]==timing_key]
        need(len(matches)==1, "inconsistent selection or stale workload")
        item, = matches
        ref = item["reference"]
        need(ref["compiler"]==loop.COMPILER and ref["linker"]==loop.LINKER,
             "reference lineage")
        # The packet is regenerated from this request, never read from an old plan.
        packet = bytes.fromhex(ref["packet"])
        obj = loop.invoke(self.tool(ref["emitter"]),packet,self.work)
        need(pin(obj)==ref["object_sha256"], "reference object")
        image = loop.invoke(self.tool(ref["linker"]),obj,self.work)
        need(pin(image)==ref["image_sha256"], "reference image")
        symbol = "sad_bytes" if result["plan"]=="sad" else "fold_loop"
        bound = loop.bind_scalar_leaf_artifact(obj,image,symbol)
        need(bound["entry"]==0 and bound["text_vaddr"]==4096 and
             pin(bound["text"])==ref["text_sha256"], "reference code")
        receipt = dict(schema="hepta.hia.context-artifact.v1",request_sha256=pin(raw),
                       semantic_key=result["semantic_key"],source_sha256=result["source_sha256"],
                       proof_key=proof_key,timing_key=timing_key,plan=item["name"],symbol=symbol,
                       compiler=self.identity,reference=ref,requires=item["requires"],
                       object_bytes=len(obj),image_bytes=len(image),text_bytes=len(bound["text"]),
                       execution_authorized=False,replacement_enabled=False,
                       host_features_measured=False,caller_contract_proven=False)
        return receipt,obj,image


if __name__=="__main__":
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument("request",type=Path)
    cli.add_argument("--compiler",type=Path,required=True)
    cli.add_argument("--proof-key",required=True)
    cli.add_argument("--timing-key",required=True)
    cli.add_argument("--format",choices=["receipt","object","image"],default="receipt")
    args=cli.parse_args()
    try:
        with TemporaryDirectory(prefix="hia-context-") as tmp, args.request.open("rb") as reader:
            compiler=args.compiler.resolve(strict=True)
            receipt,obj,image=Builder(compiler,Path(tmp)).emit(reader.read((1<<17)+1),
                                                            args.proof_key,args.timing_key)
    except (ValueError, OSError, subprocess.SubprocessError) as failure:
        cli.error(str(failure))
    sys.stdout.buffer.write({"receipt":wire(receipt)+b"\n","object":obj,"image":image}[args.format])
