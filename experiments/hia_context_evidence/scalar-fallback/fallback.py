"""New opt-in static campaign. Preserve the frozen inconclusive observations exactly."""
import argparse
import base64
from pathlib import Path
import sys
import zlib

HERE = Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
import audit
from audit import check,digest


def build_case(name,initial,previous,held,reference):
    import allocate,scalar,simplify,prove
    raw = initial["source"].encode()
    original,a = simplify.read_program(raw)
    check(original.canonical_bytes==initial["canonical_core"].encode(),"original Core changed")
    check(allocate.emit(original,allocate.propose(original))[0].hex()==initial["assessment"]["text_hex"],
          "original body changed")
    if held:
        proposal = simplify.draft(raw)
        check(simplify.held_case(raw,proposal)==held,"inconclusive draft changed")
        target,plan = proposal["candidate"],proposal["plan"]
    else:
        target,plan = previous["source"],previous["plan"]
    candidate,b = simplify.read_program(target.encode())
    check(audit.signature(a)==audit.signature(b),"changed ABI")
    assessment,obj,image,_ = scalar.build(candidate,plan)
    oldproof = (prove.prove(original,obj,image)[0] if target!=initial["source"] else assessment["proof"])
    check(assessment["proof"]["image_binding"]==oldproof["image_binding"],"different ELF bindings")
    check(scalar.pack(candidate,bytes.fromhex(assessment["text_hex"]))==obj and scalar.link(obj)==image,
          "nonrepeatable object or image")
    row = {"name":name,"source":target,"plan":plan,"candidate_assessment":assessment,
           "original_core_proof":oldproof,"object_hex":obj.hex(),
           "image_zlib_base64":base64.b64encode(zlib.compress(image,9)).decode()}
    row.update(audit.verify_pair(initial,previous,reference,held,row))
    return row


def campaign(args):
    inputs = audit.initialize(args)
    initial,previous,reference,held,tools = inputs
    root = args.checkout.resolve(strict=True)
    sys.path[:0] = [str(HERE.parent/"scalar-simplify"),str(root)]
    import scalar
    scalar.clean(root)
    scalar.check_inventory()
    check(scalar.tools()==tools["primary"],"original toolchain required")
    pins = audit.identities()
    libs = audit.native_libraries()
    check(libs.get("libz3.so")==tools["primary"]["solver"]["library_sha256"],"loaded Z3 library mismatch")
    import bv,controls
    if args.review_negative:
        result = controls.review(initial,held)
        check(audit.load()==inputs and pins==audit.identities() and libs==audit.native_libraries()
              and scalar.tools()==tools["primary"],"inputs or tools changed during run")
        scalar.check_inventory()
        scalar.clean(root)
        return result
    results = [build_case(name,item,previous[name],held.get(name),reference[name]) for name,item in initial.items()]
    checks = controls.run(inputs,results)
    report = {"schema":audit.SCHEMA,"inputs":audit.PINS,"sources":pins,"tools":tools,
              "checkout":scalar.FROZEN,"native_libraries":libs,"options":bv.OPTIONS,"logic":"QF_BV",
              "default_enabled":False,"old_profile_reclassified":False,"executed":False,
              "runtime_authority":False,"release_qualified":False,"controls":checks,
              "summary":audit.summarize(results),"cases":results}
    check(audit.load()==inputs and pins==audit.identities() and libs==audit.native_libraries()
          and scalar.tools()==tools["primary"],"inputs or tools changed during run")
    scalar.check_inventory()
    scalar.clean(root)
    return report


if __name__=="__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--review-negative",action="store_true")
    cli.add_argument("--checkout",required=True,type=Path)
    cli.add_argument("--solver-dir",type=Path)
    cli.add_argument("--cvc5-dir",type=Path)
    sys.stdout.buffer.write(audit.wire(campaign(cli.parse_args())))
