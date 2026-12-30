# Copyright 2026 TrillionniumFoundation
# SPDX-License-Identifier: Apache-2.0
"""Reconstruct the historical workspace packer inputs. Treat products as data."""
import json
import subprocess

from frames import M,call,q,record

COMPILER = "801f1099dc08ff2b0aa14096f44d7746830742720cd109782bf20c1bd176376e"
PROFILE = "8d9c47232a2a20f5c884ec07d234c4a030d49b748314e751aa7bd2d36e54ae2a"
LOAN = ("99c9d191794ffdccfd1ab07906bc3c7eebdae3df0eff54dd770c6100ae985d38",
        "b01a29d5bedcf30bf6fce004c61dd55dfd46c53171b645d7a088ef3c4f8eb895")


def verify(tools,compiler):
    import native
    t = tools[478]
    c,root = t.c,t.root
    e = root/"experiments"
    c.pin(compiler,COMPILER)
    profile = json.loads(c.pin(e/"hia_scaled_entries/workspace.json",PROFILE))
    trusted = profile["producer"]
    rows = list(map(json.loads,c.pin(e/"hia_arm64_runtime_targets/hepta.jsonl",native.TREE).splitlines()))

    def build(i,name,expected):
        row = rows[i]
        c.need(row["path"] == f"examples/hia_bootstrap/{name}.hepta","component path")
        src = c.pin(root/row["path"],row["source"])
        obj = subprocess.run([compiler],input=src,cwd=t.tmp,timeout=12,preexec_fn=c.limits,
                             capture_output=True,check=True,env={"PATH":"/usr/bin:/bin","LC_ALL":"C"})
        c.need(not obj.stderr and c.digest(obj.stdout) == expected,(i,"historical component"))
        return obj.stdout

    names = ("core_workspace_json","core_admission","core_json_frontend","selfhost")
    objects = [build(i,k,trusted["components"][k]) for i,k in zip((308,249,262,455),names,strict=True)]
    packet = b"".join(map(record,objects))
    lengths = list(map(len,objects))
    expected = b"HIAWCP02"+q(*lengths,1)+b"".join(objects)
    c.need(lengths == profile["bytes_per_component"] and len(packet) == 1_728_502 and
           c.digest(packet) == trusted["packet"] and c.digest(expected) == trusted["frame"],"fixed packet")
    reply = call(t,"four-historical-components",packet,2*M,M,profile=profile)
    c.need(reply == expected,"workspace packer")
    call(t,"truncated",packet[:-1],2*M,M,error=0xffffffff)
    manifests = []
    for j,(i,kind) in enumerate(((265,"object"),(264,"linker"))):
        obj = build(i,"core_loan_module_"+kind,LOAN[j])
        role = "core-loan-module-"+kind
        src = rows[i]["source"]
        raw = bytes([145+j])+bytes.fromhex(COMPILER+c.digest(obj)+src)
        manifest = dict(compiler_sha256=COMPILER,image_path=role+".image.bin",image_sha256=c.digest(obj),
                        schema="hepta.hia."+role+"-native.v1",source_sha256=src)
        got = call(tools[263],role,raw,4096,0)
        c.need(got == (json.dumps(manifest,sort_keys=True,indent=2)+"\n").encode(),"manifest")
        manifests.append(c.digest(got))
    call(tools[263],"invalid-tag",b"\0"+raw[1:],4096,0,error=0xffffffff)
    return dict(compiler=COMPILER,workspace=trusted["components"],packet=trusted["packet"],
                encoded=c.digest(reply),manifests=manifests)
