"""Measure 22 HIA controller and installation executables against the prior installed inventory."""
from hashlib import sha256
import json
import os
from pathlib import Path
import runpy
import struct
import subprocess
import sys

HERE = Path(__file__).resolve().parent
CONTROLLER = "b0d17b125aa3a97e6439e3ea994d52fc2ceb5a55263ff58353e335726423be7f"
COMPILED = "a514af8133ecef2dd737796fef4664e2b86ebb94da59edb3b42e8f333c91684c"
COMPILER = "f7fe3276bd5e34ab784c4acd3584c0d747e3b327160e07d5e126057f5d557501"
MAGICS = dict(zip("worker-prepare job-receipt job-supervisor job-entry job-observation job-cancel job-launch job-submit controller-install".split(),
                  "HIAFLT01 HIAJPK01 HIAJOPK1 HIAJEK01 HIAJOK01 HIAJCK02 HIAJLNK1 HIAJSBK1 HIACTIK1".split()))
MODES = {"mcp-request":0, "mcp-reply":1, "mcp-terminal":1, "mcp-catalog":1, "job-terminal-receipt":1,
         "mcp-negotiation":2, "mcp-uri":3, "mcp-input-schema":6, "mcp-response-schema":6, "mcp-proof-schema":6}


def need(ok, reason):
    if not ok:
        raise ValueError(reason)


def sha(data):
    return sha256(data).hexdigest()


def run(cmd, data):
    proc = subprocess.run([cmd], input=data, capture_output=True, env={"PATH":""},timeout=20)
    need(proc.returncode == 0 and not proc.stderr and proc.stdout, (cmd.name,proc.returncode,len(data)))
    return proc.stdout


def specs(root):
    state = root/"tools/qualify_hia_controller_stateful.py"
    stdio = root/"tools/qualify_hia_controller_stdio.py"
    need(sha(state.read_bytes()) == "5ef616fdc02afd3f10555cf89a5594fd85403aa7a0125eeab214194eed161806"
         and sha(stdio.read_bytes()) == "5490ef878911b4cb23a152f6cc1368ca54fb434b453897a12c908099d0bd2485", "role authors")
    data = runpy.run_path(str(stdio))
    roles = data["ROLES"] | dict(zip(("mcp-input-schema","mcp-response-schema","mcp-proof-schema"),data["SCHEMAS"],strict=True))
    for role,source in roles.items():
        yield "hia-agent-"+role, "controller_stdio_packer", [source], "HIAMCPK1", MODES[role]
    for role, (_, packer, parts, _) in runpy.run_path(str(state))["ROLES"].items():
        yield "hia-"+role, packer, list(parts), MAGICS[role], None


    yield "hia-subprocess", "subprocess_packer", ["subprocess"], "HIASUPK1", None
    yield "hia-release", "release_install_packer", ["release_install_policy", "sha256_stream"], "HIAINS01", None
    yield "hia-directory-package-build", "release_directory_packer", ["release_directory_policy", "sha256_stream"], "HIAINS01", None


def main(root, compiler, folder):
    need(sys.flags.isolated and sys.dont_write_bytecode and not sys.flags.optimize, "use -IB")
    need(sha(compiler.read_bytes()) == COMPILER and sha((HERE/"compiled.json").read_bytes()) == COMPILED
         and sha((HERE/"original.json").read_bytes()) == CONTROLLER, "pinned inputs")
    need(folder.resolve() == folder and root not in folder.parents and HERE not in folder.parents, "private output")
    os.umask(0o077)
    folder.mkdir(mode=0o700)
    spec = json.loads((HERE/"compiled.json").read_bytes())
    prior = json.loads((HERE/"original.json").read_bytes())["files"]
    bodies, commands, images, report = {}, {}, {}, {}
    for name, row in spec.items():
        raw = (root/"examples/hia_bootstrap"/(name+".hepta")).read_bytes()
        need(sha(raw)==row["source"], "source "+name)
        product = run(compiler, raw)
        need(row["code"]==0 and sha(product)==row["flat"] and len(product)==row["bytes"], "image "+name)
        bodies[name]=product
        if name.endswith("_packer"):
            header, rest=raw.split(b"\n",1)
            data=header.rsplit(b" ",1)[0]+b" selfhost_exec\n"+rest
            cmd=run(compiler,data)
            need(cmd[542:]==product,"different body "+name)
            path=folder/name
            path.write_bytes(cmd)
            path.chmod(0o500)
            commands[name]=path
            images[name]=dict(input=sha(data),command=sha(cmd))
    for name, packer, parts, magic, mode in specs(root):
        payloads=[bodies[item] for item in parts]
        lengths=[mode] if mode is not None else list(map(len,payloads))
        wire=magic.encode("ascii")+b"".join(struct.pack("<Q", x) for x in lengths)+b"".join(payloads)
        actual=run(commands[packer],wire)
        need(actual.startswith(b"\x7fELF") and actual.endswith(b"".join(payloads)), "ELF payload "+name)
        for at in (96,104):
            need(struct.unpack_from("<Q",actual,at)[0]==len(actual), "extent "+name)
        (folder/name).write_bytes(actual)
        report[name]=dict(packer=packer, components=parts, magic=magic, mode=mode,
                          packet=sha(wire), sha256=sha(actual), size=len(actual), old=prior.get(name))
        print(name,len(actual),sha(actual)==prior.get(name),flush=True)
    need(len(report)==22 and set(prior)-set(report)=={"HIA_AGENT_NATIVE_TOOL_CATALOG.json"}
         and set(report)-set(prior)=={"hia-controller-install","hia-directory-package-build","hia-release","hia-subprocess"}, "coverage")
    result=dict(compiler=COMPILER,inputs=COMPILED,original=CONTROLLER,commands=images,products=report,
                driver=sha(Path(__file__).read_bytes()))
    out=folder/"products.json"
    out.write_text(json.dumps(result,sort_keys=True,indent=2)+"\n")
    print("HIA_CONTROLLER_BUILD_PASS",sha(out.read_bytes()))


if __name__=="__main__":
    main(*map(Path,sys.argv[1:]))
