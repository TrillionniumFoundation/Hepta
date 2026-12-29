"""Replay the exact HIA-Compact-Toolchain and HIA-Linear-Bootstrap ARM tool graphs."""
from __future__ import annotations

import argparse
from contextlib import contextmanager
import json
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0,str(HERE))
import readiness
from readiness import need, pin

MANIFESTS = {
    "compact":"25bbbc1dc84fb97186ab4f46758b9d8774d3405ddaa6f737a7d141c6a82302f2",
    "linear":"624854b4a9db3311186f466cbe7ef436279054f80f61153be82d06a7700a0ee7",
}
SUPPORT = {
    "experiments/hia_assembler_android/usb.py":"8a8243f99e198bcad3032170ecbc308425c9bf0a944b9646e085d822453ca25f",
    "tools/qualify_hia_android_arm64_scalar.py":"509447ee93c28d43f5af655e70541d984a31ada251ace6423c6967af5b56f4b3",
    "tools/qualify_hia_macos_arm64_scalar.py":"c5339cabb61cc1363aeba131506489d3f7599ce5f0c5d8364846044aab8d12e4",
}
QEMU = "73cc2584f119f9e74c85c0a8549dbb6fd104ae3897a06a7500797f9e5b4d0943"
READY = "3d49a76f3223321bb9b7d2c336b1f6d1eb80c161df3a8c60aec4dd73f574bab3"
DRIVER = "e657311a7175a0b280c8fd63bbe5f3ef6aeb838dff48b98eb0bee9bdc11a8a7e"
SEED = "dc12796728564735e9f3eeabdd01465580f246912270a3c25ce942510b3b5f69"
QEMU_TRIAL = "a37dc076f0126a4d9180fd45a61bd5a89f3f0c20981eb32a82707502563fcf1b"


def checked(path,expected):
    need(path.is_file() and not path.is_symlink(),"regular input")
    raw = path.read_bytes()
    need(pin(raw)==expected,"digest "+path.name)
    return raw


def record(data):
    return dict(bytes=len(data),sha256=pin(data))


def inputs(directory,name):
    table = checked(directory/"SHA256SUMS",MANIFESTS[name])
    rows = [r.split("  ") for r in table.decode("ascii").splitlines()]
    result = {key:checked(directory/key,digest) for digest,key in rows}
    need(len(rows)==len(result) and set(p.name for p in directory.iterdir())==set(result)|{"SHA256SUMS"},
         "kit inventory")
    need(pin(result["seed-a" if name=="compact" else "hia-arm64"])==SEED,"common ARM seed")
    return result


def compact(launch,d):
    # Build exactly the four requests used by rebuild.sh. The original
    # replacement program consumes LF-delimited byte ranges.
    source = d["header.inc"]+d["author.hepta"].split(b"\n",9)[9]
    need(pin(source)=="8aa5eb2ff48c4d758c7fd65395193794e64e6a423f765bf90c07ae170cc29115","splice")
    d = dict(d)
    with launch("seed-a",d) as emit:
        d["splice"] = emit(source,"splice","f9ee88af10aa069bef84755684a61235522b83ff6c6a4e4c90e494111083f53d")
    with launch("splice",d) as emit:
        x = emit(d["borrowed.hepta"]+d["bounded.inc"],"a.x.hepta",
                 "17648943c3add617236b58f32a4490fa54ef2cf1a50b6d09ffbac17e838543e9")
        a = emit(d["status.hepta"]+d["arm.inc"],"a.a.hepta",
                 "176b3630c9308fe4b35fa7127dae32062925f4312615eb8a3366bdc70c632c46")
        selector = emit(d["old-selector.hepta"]+d["selector.inc"],"a.pick.hepta",
                        "7aa2bf76ef401cf0a32b89be56682e4cfa8bc03280bb14b6fe887010451bc216")
    with launch("seed-a",d) as emit:
        d["intermediate"] = emit(a,"intermediate","265eec49b717ac4963961f6a3f3b922966452bfc4430b4a4b1078f9ebf7e1d06")
    with launch("intermediate",d) as emit:
        d["aa"] = emit(a,"aa","29f8b4f5f01389a04e46b16574b7ea658f2dd979c30404571740a00b7bf41f27")
    with launch("seed-a",d) as emit:
        d["ax"] = emit(x,"ax","e054a8b53784b66fe74a70aa6048eb85ee0060ca39818fed47fc84b760d784b6")
    with launch("ax",d) as emit:
        emit(a,"from-a.xa","5c7424165247157bcd11dc71b14ee8abce90e9675042b875396aa74ea21b44af")
    with launch("aa",d) as emit:
        d["pick-a"] = emit(selector,"pick-a","044039abbda6f418f6703b7542ccfaf3987a0f9b76fea75e8a821327f716e70a")
        d["format-a"] = emit(d["compact.hepta"],"format-a","9566a13e0e6cdb64b65dd1d21dd4f5b030e1b37786efb7b3aad1b89462c2e999")
    with launch("ax",d) as emit:
        emit(x,"a.final-x","f53305e5a323337b8cd9c845fde25efbc2f52c1b7e30e831cd88f32004323a7a")
    with launch("aa",d) as emit:
        need(d["aa"]==emit(a,"a.final-a",pin(d["aa"])),"compact fixed point")
    with launch("format-a",d) as emit:
        floor = emit(d["floor.hepta"],"a.floor","303dac208d7025cf485c498bbcd37a5b2a13e801f252f0f08fb534903245f6fb")
    with launch("aa",d) as emit:
        emit(floor,"a.floor.o","48ba93b35b5b17ae793a976b4d40273345cfa26ff8801e8b43d5d244068017fc")
    with launch("format-a",d) as emit:
        setup = emit(d["setup.hepta"],"a.setup","da5d85b4301d1ab2c45d5911eb748e6bfb1978aadeefd403bb1e5a0fd6a76c16")
    with launch("pick-a",d) as emit:
        flat = emit(b"F"+setup,"a.flat-request","7f4527bc40fabc71f1edfab117e5713a6987599d6cd76f5b184f0e50251bb60e")
        obj = emit(b"O"+setup,"a.object-request","1a98c4567de8eb9795a20408d8a7c99184967775d73e531f1474c66fa8512628")
    with launch("ax",d) as emit:
        emit(flat,"a.setup.flat","c2c7dc196fda0af44159c0331087d3f5acbf6a8913773a1d58b66d023a77b1b8")
        emit(obj,"a.setup.o","e9ace11e9b3fa067217209fb5cb358a0b8ec2fbc7fd7fb6c8114ae3acc5113ce")


def linear(launch,d):
    d = dict(d)
    a,x = d["arm64.hia.hepta"],d["x86.hia.hepta"]
    with launch("hia-arm64",d) as emit:
        d["aa"] = emit(a,"aa",SEED)
        need(d["aa"]==d["hia-arm64"],"linear ARM fixed point")
    with launch("aa",d) as emit:
        d["ax"] = emit(x,"ax","1a4320c6ef930e8f4077ec47e94a904fc8cfb21eb2350f207aed1e22f16788ba")
    with launch("ax",d) as emit:
        need(emit(x,"xx-from-a",pin(d["hia-x86_64"]))==d["hia-x86_64"],"original x86 bytes")
        emit(a,"xa-from-a","a4d1e2ae4f7492bb1883176d3ad47c4609d12181d990946e9497acc99015a2b8")
    # Same fixed toggle example as the two-host Linux script.
    with launch("aa",d) as emit:
        d["toggle-a"] = emit(d["toggle.hepta"],"toggle-a",
                             "36fd3085f05287ce724f645ac62d9ddc387a087b29d7600776485620e78375cb")
    with launch("toggle-a",d) as emit:
        initial = b"Hia Check 123!"
        target = bytes(x^32 for x in initial)
        need(emit(initial,"first",pin(target))==target and emit(target,"restore",pin(initial))==initial,
             "toggle and restore")


def replay(args):
    checked(HERE/"readiness.py",DRIVER)
    groups = {name:inputs(getattr(args,name),name) for name in MANIFESTS}
    physical = args.qemu is None
    prior = None
    if physical:
        need(args.manifest and args.prior,"previous binding required")
        # Only a pinned successful QEMU trial admits a physical request.
        prior = json.loads(checked(HERE/"qemu.json",QEMU_TRIAL))
        need(prior["status"]=="PASS" and prior["emulator"]==QEMU and prior["manifests"]==MANIFESTS,
             "prerequisite QEMU trial")
        for path,digest in SUPPORT.items():
            checked(ROOT/path,digest)
        sys.path[:0] = [str(ROOT/"experiments/hia_assembler_android"),str(ROOT)]
        import usb
        bound = json.loads(checked(HERE/"readiness.json",READY))
        need(bound==readiness.check(args.manifest,args.prior),"prior device identity")
        tools = json.loads(args.manifest.read_bytes())
    else:
        need(not args.manifest and not args.prior,"emulator only")
        checked(args.qemu,QEMU)

    def group(name,fn,files):
        events,sessions = [],[]
        with TemporaryDirectory(prefix="hia-a64-graph-") as tmp:
            directory = Path(tmp)
            @contextmanager
            def launch(key,data):
                binary = data[key]
                identity = pin(binary)
                need(binary[:4]==b"\x7fELF" and binary[16:20]==b"\x02\0\xb7\0","AArch64 static executable")
                local = directory/("session"+str(len(sessions)))
                local.mkdir(mode=0o700)
                program = local/"native"
                program.write_bytes(binary)
                program.chmod(0o500)
                facts = {}
                first = len(events)
                def emit(raw,output,digest):
                    row = dict(executable=key,tool=record(binary),request=record(raw),result=output)
                    if physical:
                        expected = prior["groups"][name]["calls"][len(events)]
                        need(row=={k:expected[k] for k in row} and expected["output"]["sha256"]==digest,
                             "approved tool, input and expected product")
                        run = invoke(raw,())
                    else:
                        run = subprocess.run([args.qemu,program],input=raw,cwd=local,capture_output=True,
                                             env={"PATH":""},timeout=65)
                    need(run.returncode==0 and not run.stderr and pin(run.stdout)==digest,"result "+output)
                    row.update(output=record(run.stdout),status=run.returncode)
                    if physical:
                        need(row==expected,"device versus emulator")
                    events.append(row)
                    return run.stdout
                if physical:
                    need(readiness.check(args.manifest,args.prior)==bound,"same transport and host tools")
                    expected = prior["groups"][name]["calls"][first]
                    need(expected["executable"]==key and expected["tool"]==record(binary),"tool before staging")
                    with usb.standalone(tools,tools["device"],program,identity,local,facts) as invoke:
                        yield emit
                    session = facts["standalone_session"]
                    need(session["cleanup_confirmed"] and session["pin_rechecked"]
                         and session["sha256_checks"]==2*(len(events)-first),"USB cleanup")
                else:
                    yield emit
                    session = {}
                checked(program,identity)
                sessions.append(dict(tool=key,first_call=first,invocations=len(events)-first,**session))
            fn(launch,files)
        need(len(events)==(19 if name=="compact" else 7),"exact group size")
        return dict(calls=events,sessions=sessions)

    result = {name:group(name,fn,groups[name]) for name,fn in (("compact",compact),("linear",linear))}
    need(groups=={name:inputs(getattr(args,name),name) for name in MANIFESTS},"unchanged inputs")
    if physical:
        need(bound==readiness.check(args.manifest,args.prior),"final binding")
    else:
        checked(args.qemu,QEMU)
    return dict(schema="hia.experimental.linear-compact-replay.v1",status="PASS",manifests=MANIFESTS,
                groups=result,device_execution=physical,emulator=None if physical else QEMU,
                readiness=READY if physical else None,qemu_observation=QEMU_TRIAL if physical else None,
                driver=pin(Path(__file__).read_bytes()) if physical else None,calls=26,android_app_installed=False,
                x86_executed_on_device=False,service_changed=False,production_qualified=False)


if __name__=="__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    for field in ("compact","linear","output"):
        cli.add_argument(field,type=Path)
    for option in ("qemu","manifest","prior"):
        cli.add_argument("--"+option,type=Path)
    args = cli.parse_args()
    if args.qemu:
        args.qemu = args.qemu.resolve(strict=True)
    info = replay(args)
    data = json.dumps(info,sort_keys=True,indent=2).encode()+b"\n"
    with args.output.open("xb") as stream:
        stream.write(data)
    print(pin(data),info["calls"])
