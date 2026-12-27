"""Inspect two local typed module packets or the restricted app/use + lib profile in the Core VM only."""
from argparse import ArgumentParser
from pathlib import Path
from struct import unpack_from
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
from cases import CAP,bundle,digest,read,require,wire
from replay import vm
from run import CHECKOUT,CORE,assemble,checkout,setup
from structure import split


def inspect(args):
    root = setup(args)
    from hepta.hia_scalar_modules import module_packet
    inputs = [read(args.app),read(args.lib)]
    if args.packets:
        require(args.symbol is None and args.arity is None,"packet input already declares the complete ABI")
        left,right = inputs
    else:
        require(args.symbol and args.arity in range(1,7),"supply the expected symbol and 1..6 u64 import arity")
        def packet(*items):
            raw = module_packet(*items)
            require(raw==wire(*items),"framing mismatch")
            return raw
        imports = [dict(module="lib",alias="use",symbol=args.symbol,params=["u64"]*args.arity,returns=["u64"])]
        left = packet("app",imports,[dict(local="entry",symbol="entry")],inputs[0])
        right = packet("lib",[],[dict(local=args.symbol,symbol=args.symbol)],inputs[1])
    require(max(len(left),len(right))<=CAP,"input exceeds byte ABI")
    controller,_ = assemble(root)
    sent = b"\xa5"*CAP
    status,observed,steps = vm(controller,[left,right,sent])
    out = observed[2]
    result = dict(schema="hia.external.typed-pair.inspect.v1",controller_sha256=CORE,checkout=CHECKOUT,
                  input_digests=list(map(digest,inputs)),packet_inputs=args.packets,
                  packet_digests=list(map(digest,(left,right))),vm_steps=steps,core_status=status,
                  output_unchanged=out==sent,controlled_native=False,generated_target_invoked=False,
                  proof_issued=False,runtime_authority=False)
    if status:
        require(out==sent,"premature publication")
    else:
        n,m = unpack_from("<QQ",out)
        end = 16+n+m
        require(m==4096 and end<=CAP and out[end:]==sent[end:],"frame extent")
        packet,image = out[16:16+n],out[16+n:end]
        result.update(packet_hex=packet.hex(),image_hex=image.hex(),image_sha256=digest(image),
                      object_digests=list(map(digest,split(packet))))
    checkout(root)
    return result


if __name__=="__main__":
    cli = ArgumentParser(description=__doc__)
    cli.add_argument("--checkout",required=True,type=Path)
    cli.add_argument("--packets",action="store_true",help="inputs are already HIAMODC1")
    cli.add_argument("--arity",type=int)
    cli.add_argument("--symbol")
    cli.add_argument("app",type=Path)
    cli.add_argument("lib",type=Path)
    result = inspect(cli.parse_args())
    sys.stdout.buffer.write(bundle(result))
    raise SystemExit(2 if result["core_status"] else 0)
