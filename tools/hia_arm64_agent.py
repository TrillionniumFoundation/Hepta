# Copyright 2026 TrillionniumFoundation
# SPDX-License-Identifier: Apache-2.0
"""Install or recheck the ARM64 development MCP kit from two local source trees."""
import argparse
from hashlib import sha256
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
from tempfile import TemporaryDirectory

ROOT = Path(__file__).resolve().parents[1]
SOURCES = ROOT/"tools/hia_arm64_agent_sources.json"
KIT = "a4782e421d672567a6a2b9be53eb2e1cfdf0ca9eb85858ecaf7404fe2ad44b0d"
PROOF = "hia_arm64_leaf_proofs"
GATE = "hia_arm64_trial_gate"
MCP = "hia_arm64_native_profile"


def need(ok,label):
    if not ok:
        raise ValueError(label)


def regular(path):
    need(path.is_file() and not path.is_symlink(),str(path))
    return path.read_bytes()


def pinned(path,key):
    raw = regular(path)
    need(sha256(raw).hexdigest()==key,str(path))
    return raw


def audit(bindings):
    """Structural check only. Full mode also runs Lean and rebuilds each object."""
    rows = bindings["bindings"]
    need(len(rows)==bindings["schedules"]==32,"schedule count")
    first = {k[6:] for k in rows if k.startswith("prior_")}
    need(len(first)==16 and first=={k[4:] for k in rows if k.startswith("new_")},"schedule names")
    targets = {"aarch64-unknown-linux-gnu","aarch64-linux-android","arm64-apple-macos13",
               "arm64-apple-ios16.0","aarch64-pc-windows-msvc"}
    images, bodies = set(), set()
    for name in first:
        old,new = rows["prior_"+name],rows["new_"+name]
        need(old["source"]==new["source"] and old["spec"]==new["spec"],name)
        for row in (old,new):
            need(set(row["targets"])==targets,name)
            words = tuple(int(s,16) for s in row["words"])
            need(words and words[-1]==0xd65f03c0 and 0xd65f03c0 not in words[:-1],name)
            need(all(0<=n<2**32 for n in words),name)
            bodies.add(words)
            for target in targets:
                rec = row["targets"][target]
                need(rec["original"]==old["targets"][target]["original"],name)
                need(rec["text_offset"]==(320 if "apple" in target else 64),name)
                images.add(rec["object"])
    need(len(images)==bindings["distinct_objects"]==96,"object count")
    need(len(bodies)==bindings["distinct_bodies"]==18,"body count")
    need(bindings["objects"]==160 and sum(len(v["words"]) for v in rows.values())==bindings["words"]==136,
         "object and instruction counts")


def sources():
    spec = json.loads(regular(SOURCES))
    for group in ("hepta","runtime"):
        need(spec[group],group)
        for name,key in spec[group].items():
            need(re.fullmatch(r"experiments/[a-z0-9_]+/[A-Za-z0-9_]+(?:[.][a-z0-9]+)+",name),name)
            need(re.fullmatch("[0-9a-f]{64}",key),name)
            if group=="hepta":
                pinned(ROOT/name,key)
    need("experiments/"+MCP+"/install.py" in spec["runtime"],"installer")
    audit(json.loads(regular(ROOT/"experiments"/PROOF/"bindings.json")))
    return spec


def copy_inputs(runtime,spec,work):
    for name,key in spec["runtime"].items():
        data = pinned(runtime/name,key)
        path = work/name
        path.parent.mkdir(mode=0o700,parents=True,exist_ok=True)
        with path.open("xb") as f:
            f.write(data)


def verify_dir(kit):
    need(kit.is_dir() and not kit.is_symlink(),"kit directory")
    manifest = pinned(kit/"SHA256SUMS",KIT)
    names = {"SHA256SUMS"}
    for line in manifest.decode("ascii").splitlines():
        key,name = line.split()
        need(name not in names and Path(name).name==name,name)
        names.add(name)
        pinned(kit/name,key)
    need(len(names)==31 and names=={f.name for f in kit.iterdir()},"kit inventory")


def invoke(*args):
    proc = subprocess.run(args,stdin=subprocess.DEVNULL,capture_output=True,timeout=660)
    if proc.returncode!=0 or proc.stderr:
        detail = (proc.stderr or proc.stdout).decode(errors="replace")[-1400:]
        raise ValueError(f"{args[:3]} failed\n{detail}")
    return proc.stdout


def qualify(kit,runtime,lean,python):
    verify_dir(kit)
    proof = ROOT/"experiments"/PROOF
    gate = ROOT/"experiments"/GATE
    native = runtime/"experiments"/MCP
    prior = runtime/"experiments/hia_arm64_profile_mcp"
    def check(ref,command):
        need(invoke(*command)==regular(ref),str(ref))
    lean_log = invoke(lean,gate/"Trial.lean")
    need(b"sorryAx" not in lean_log and lean_log.count(b"depends on axioms")==4,"trial lemmas")
    check(proof/"bindings.json",[sys.executable,"-ISB",proof/"bind.py",runtime,kit,lean])
    check(gate/"results.json",[sys.executable,"-ISB",gate/"check_gate.py",kit/"hia-trial",
                               kit/"primary.jsonl",kit/"fresh.jsonl"])
    check(prior/"check.json",[python,"-ISB",prior/"check.py",kit])
    check(native/"receipts.json",[python,"-ISB",native/"check.py",kit])
    verify_dir(kit)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action",choices=("check-source","install","replay"))
    parser.add_argument("--runtime",default=os.environ.get("HIA_RUNTIME"))
    parser.add_argument("--output",default=os.environ.get("HIA_OUTPUT"))
    parser.add_argument("--lean",default=os.environ.get("HIA_LEAN") or "lean")
    parser.add_argument("--python",default=os.environ.get("HIA_PYTHON") or sys.executable)
    args = parser.parse_args()
    spec = sources()
    if args.action=="check-source":
        return dict(status="source_checked",proof_replayed=False,runtime=spec["revision"])
    if not args.runtime or not args.output:
        parser.error("set HIA_RUNTIME and HIA_OUTPUT, or pass --runtime and --output")
    runtime = Path(args.runtime).resolve(strict=True)
    out = Path(args.output).absolute()
    fresh = args.action=="install"
    if fresh:
        need(not os.path.lexists(out),"install needs a new output path")
    else:
        verify_dir(out)
    lean,python = shutil.which(args.lean),shutil.which(args.python)
    need(lean and python and Path("/usr/bin/qemu-aarch64").is_file(),"Lean, Python and QEMU required")
    # Keep a venv path intact. Resolving its Python symlink can discard Z3.
    lean,python = map(os.path.abspath,(lean,python))
    with TemporaryDirectory(prefix=".hia-verify-",dir=out.parent if fresh else None) as temp:
        work = Path(temp)
        staged = work/"runtime"
        copy_inputs(runtime,spec,staged)
        kit = work/"kit" if fresh else out
        if fresh:
            install = staged/"experiments"/MCP/"install.py"
            need(invoke(sys.executable,"-ISB",install,ROOT,kit)==(KIT+"\n").encode(),"installer receipt")
        qualify(kit,staged,lean,python)
        if fresh:
            need(not os.path.lexists(out),"output exists")
            kit.rename(out)
    return dict(status="installed" if fresh else "replayed",manifest=KIT,runtime=spec["revision"],
                proof_replayed=True,objects=160,mcp=dict(command=python,args=["-ISB",str(out/"server.py")]),
                candidate_execution=False)


if __name__=="__main__":
    os.umask(0o077)
    print(json.dumps(main(),sort_keys=True))
