# Copyright 2026 TrillionniumFoundation
# SPDX-License-Identifier: Apache-2.0
"""Recover both complete raw HIA streams from source files inside the audited tree."""
from pathlib import Path
import re
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
from layout import ROLES,digest,frame,need,split
from session import checked

CROSS = "8811ab5bf0c85d50a481885db7f6229defdf44612040db0bb3386b06049f75d8"
SELF = "e6406e83629a6302402968ba1edead77ff4345d7636876112c85bb6ac723e30b"


def pipeline(raw):
    head,body = raw.split(b"\n",1)
    return head.rsplit(b" ",1)[0]+b" pipeline_native\n"+body


def targets(root, apply):
    e = root/"experiments"
    native = e/"hia_cross_native"
    source = root/"examples/hia_bootstrap"
    core = (source/"core_admission.hepta").read_bytes()
    driver = (native/"route.hepta").read_bytes()
    files = {"route":apply(driver,(e/"hia_darwin_arm64_host/route.patch").read_bytes()),
             "frontend":pipeline((source/"assembly_core_frontend.hepta").read_bytes())}

    def piece(role,name):
        group = "hia_portable_"+role
        raw = (e/group/name).read_bytes()
        patch = (e/"hia_flow_short_names"/(role+".patch")).read_bytes()
        sections = re.split(rb"(?m)(?=^--- a/experiments/)",patch)
        head = f"--- a/experiments/{group}/{name}\n".encode()
        chosen, = [part for part in sections if part.startswith(head)]
        return apply(raw,chosen)

    def join(prefix,admit):
        body = admit.split(b"\n",1)[1]
        need(body.startswith(b"fn f0("),"admission function")
        return pipeline(prefix+body.replace(b"fn f0(",b"fn f76(",1))

    for role in ("flow","buffer","mutable"):
        lead = piece(role,role+".hepta.inc")
        tail = apply(core,(e/("hia_portable_"+role)/"offset.patch").read_bytes())
        files[role] = join(lead,tail)
    files["rollback"] = join(apply(lead,piece("rollback","transaction.patch")),tail)
    windows = e/"hia_win64_mutable"
    mutable = (windows/"mutable.hepta.inc").read_bytes()
    files["wmut"] = join(mutable,core)
    files["wback"] = join(apply(mutable,(windows/"transaction.patch").read_bytes()),core)
    for name, path in dict(win="win64_source/assemble.hepta",wbuf="win64_buffer/assemble.hepta",
                           wreg="win64_coff/assemble.hepta",xreg="register_x64/assemble.hepta",
                           areg="register_arm64/assemble.hepta",xcheck="checked_register/check.hepta",
                           acheck="checked_register_arm64/check.hepta",guide="native_help/help.hepta").items():
        files[name] = pipeline((e/("hia_"+path)).read_bytes())
    controller = (e/"hia_darwin_core/cross.hepta.inc").read_bytes()
    return [controller]+[files[name] for name in ROLES]


def gather(root, out):
    e = root/"experiments"
    previous = e/"hia_darwin_command_bind"
    checked(previous/"collect.py","55bad74f9ea697f3cf069a8618a4d65d540cc09547839b03fdb76ac883a68ddf")
    sys.path.insert(0,str(previous))
    import collect
    collect.collect(root,out)
    import source
    original = checked(out/"stream",collect.NEXT)
    pieces = split(original)
    diff = checked(HERE/"writer.patch","01ffccf152c69526c08dac54e79fc34e5477eaa619403b4bd16310fa1628dd2d")
    pieces[8] = source.apply(pieces[8],diff)
    data = b"".join(pieces)
    need(digest(data) == SELF,"compiler source")
    (out/"maker.stream").write_bytes(data)
    programs = targets(root,source.apply)
    packet = frame(programs)
    need(digest(packet) == CROSS,"dispatcher and sixteen components")
    (out/"cross.bundle").write_bytes(packet)
    (out/"mobile.inc").write_bytes(checked(e/"hia_mobile_register/mobile.hepta.inc",
        "a484941d2c099c50a2859aa8654babefdb288e623c0bdb3bcd891dd7a4647b7b"))

    kit = out/"offline"
    kit.mkdir(mode=0o700)
    (kit/"cross.stream").write_bytes(b"".join(programs))
    for path in [out/"base/seed.py",out/"base/bootstrap.py",out/"maker.stream",
                 out/"mobile.inc",out/"check.inc",e/"hia_darwin_syntax/agent.py",
                 e/"hia_mobile_register/mobile_check.py",HERE/"layout.py",HERE/"session.py",HERE/"build.py"]:
        (kit/path.name).write_bytes(path.read_bytes())


if __name__ == "__main__":
    gather(Path(sys.argv[1]).resolve(strict=True),Path(sys.argv[2]))
