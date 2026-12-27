"""Try explicit build-time u64 declarations on one of the five fixed module pairs. No target execution."""
from argparse import ArgumentParser,ArgumentTypeError
from pathlib import Path
import re
from struct import pack
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
from inputs import INPUTS,PAIRS,bundle,corpus,declare,decode,digest,read,require
from build_start import CORE,checkout,program,setup,unpack
from audit_start import NATIVE,audit_case
from replay import vm
from binding import TEXT
from structure import split


def decimal(value):
    if not re.fullmatch(r"(?:0|[1-9][0-9]{0,19})",value) or int(value)>=1<<64:
        raise ArgumentTypeError("expected canonical decimal u64")
    return int(value)


def validate_shape(module,values,packet,image):
    # Allow differences only at the declared MOVABS immediates before invoking static readers.
    record, = [r for r in decode(read(HERE/"controlled.json",NATIVE))["records"] if r["name"]==module]
    new,newlib = split(packet)
    old,oldlib = split(bytes.fromhex(record["packet_hex"]))
    oldimage = bytes.fromhex(record["image_hex"])
    require(newlib==oldlib,"provider identity")
    for actual,baseline,start in ((image,oldimage,TEXT),(new,old,64)):
        cursor = 0
        for i,(value,prior) in enumerate(zip(values,INPUTS[module],strict=True)):
            # All five callers share a 22-byte prologue and 17 bytes per immediate/store pair.
            pos = start+24+17*i
            require(actual[cursor:pos]==baseline[cursor:pos] and baseline[pos-2:pos]==b"\x48\xb8"
                    and actual[pos:pos+8]==pack("<Q",value) and baseline[pos:pos+8]==pack("<Q",prior),
                    "literal range")
            cursor = pos+8
        require(actual[cursor:]==baseline[cursor:],"nonliteral difference")


def run(options):
    root = setup(options)
    module,values = options.module,options.values
    case, = [c for c in corpus() if c["name"]==module]
    case["values"] = values
    case["arguments"][2] = declare(values)
    controller = program(root)
    status,buffers,steps = vm(controller,case["arguments"])
    require(status==0,"HIA binding refused")
    bound,packet,image = unpack(case,buffers[3])
    validate_shape(module,values,packet,image)
    result = audit_case(case,bound,packet,image)
    proof = result["proof"]
    actual = proof["projection"]["exit_code"]
    expected = options.expect_exit
    decision = ("MODEL_PROJECTED" if expected is None else
                "MATCHES_PROJECTED_EXIT" if expected==actual else "DIFFERENT_PROJECTED_EXIT")
    checkout(root)
    return dict(schema="hia.external.link-start.inspect.v1",module=module,declared=values,controller_sha256=CORE,
                steps=steps,entry_arity=0,bound_core_sha256=result["bound_core_sha256"],
                image_sha256=digest(image),proof_sha256=digest(bundle(result)),provider_reads=proof["provider_reads"],
                literal_fields=proof["literal_fields"],projection=proof["projection"],expected=expected,decision=decision,
                native_invoked=False,generated_target_invoked=False,argv_supported=False,execution_authorized=False)


if __name__=="__main__":
    cli = ArgumentParser(description=__doc__)
    cli.add_argument("--checkout",type=Path,required=True)
    cli.add_argument("--solver-dir",type=Path)
    cli.add_argument("--elf-dir",type=Path)
    cli.add_argument("--expect-exit",type=decimal)
    cli.add_argument("module",choices=tuple(m for m in PAIRS if m in INPUTS))
    cli.add_argument("values",nargs="+",type=decimal)
    opts = cli.parse_args()
    if len(opts.values)!=PAIRS[opts.module][0]:
        cli.error("wrong number of u64 declarations")
    if opts.expect_exit is not None and opts.expect_exit>255:
        cli.error("exit code must be in 0..255")
    result = run(opts)
    sys.stdout.buffer.write(bundle(result))
    raise SystemExit(2 if result["decision"]=="DIFFERENT_PROJECTED_EXIT" else 0)
