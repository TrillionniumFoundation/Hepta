"""Offline qualification of the committed portable builder on the weighted fixture."""
import argparse
from base64 import b64encode
from hashlib import sha256
from io import BytesIO
import json
import os
from pathlib import Path
import runpy
import subprocess
import sys
import tempfile
from zipfile import ZipFile
from elftools.elf.elffile import ELFFile

HERE = Path(__file__).resolve().parent
HEAD = "3a3ccca949ca6e4bf3a42240af62d63968a984bb"
TREE = "98ce4d861bffe52626da7dd629cf62a9e09424e7"
INVENTORY = "5c33d8200ad9a66c38587040b2a8b7bc16dcac6c18fe62720e14464aa257add8"
HELPER = "24d88246cac15b63ec93203cf8789742cd801f7dc12c335aba81becddbbd1a87"
ARCHIVES = {6:"dd53a340bd6d4a4bedbc9639fcb6210c8b33e4e23002b41b43fa9d591d288820",
            7:"5cae8a11b3008d9e49522c40b817616fe76ae94f1233dac6d426e3de2c504939"}
CORE = "e080725cd1576eb145cf579792ee882f61c906b85884b05f908c20f61cdc476d"
SOURCE = "91086f9ade3e59a722b2a5f08ef6140d9689fc18c023fb518303a6a91bf95670"
WIN = "x86_64-pc-windows-msvc"
IOS, SIM = "arm64-apple-ios16","arm64-apple-ios16-simulator"
ANDROID, MAC = "aarch64-linux-android","arm64-apple-macos13"
X86, ARM = "x86_64-unknown-linux-gnu","aarch64-unknown-linux-gnu"
TARGETS = (X86, ARM, MAC, ANDROID, IOS, WIN, SIM)


def sha(data):
    return sha256(data).hexdigest()


def wire(data):
    return json.dumps(data,sort_keys=True,separators=(",",":"),allow_nan=False).encode()


def guard(root):
    if not __debug__ or not sys.flags.isolated or not sys.dont_write_bytecode:
        raise RuntimeError("use -I -B without -O")
    assert not any(k.startswith(("HEPTA_","HIA_")) and v for k,v in os.environ.items())
    for key in list(os.environ):
        if key.startswith("GIT_"):
            del os.environ[key]
    os.environ.update(GIT_OPTIONAL_LOCKS="0",GIT_NO_LAZY_FETCH="1",GIT_NO_REPLACE_OBJECTS="1",
                      GIT_ALLOW_PROTOCOL="",LC_ALL="C")
    sys.pycache_prefix = os.devnull
    helper = root/"tools/hia_core_source_identity.py"
    assert not helper.is_symlink() and sha(helper.read_bytes())==HELPER
    source = runpy.run_path(str(helper))["_source_state"]
    def verify():
        identity = source()
        assert (identity["head"],identity["tree"],identity["status"])==(HEAD,TREE,"")
        assert sha(wire(identity["files"]))==INVENTORY and len(identity["files"])==4608
        return identity["files"]
    files = verify()
    sys.path.insert(0,str(root))
    return files,verify


def build(root,source,output,count,emulate):
    command = [sys.executable,"-I","-B",root/"tools/build_hia_portable_scalar.py",source,
               "--output",output]
    if count>=6:
        command.append("--windows-x64")
    if count==7:
        command.append("--ios-simulator")
    if emulate:
        command.append("--emulate")
    receipt = json.loads(subprocess.check_output(command,timeout=90))
    assert sha(output.read_bytes())==receipt.pop("bundle")["sha256"]
    assert not any(receipt[x] for x in ("device_execution","application_delivery","lan_transport"))
    assert set(receipt["objects"])==set(TARGETS[:count])
    with ZipFile(output) as z:
        assert len(z.namelist())==len(set(z.namelist()))==3+count and z.testzip() is None
        assert json.loads(z.read("manifest.json"))==receipt
        assert z.read("source.hepta")==source.read_bytes()
        core = z.read("program.core.hepta")
        assert sha(core)==receipt["core_sha256"]
        objs = {}
        for target,row in receipt["objects"].items():
            assert row["path"]==target+(".obj" if target==WIN else ".o")
            obj = z.read(row["path"])
            assert (sha(obj),len(obj))==(row["sha256"],row["bytes"])
            objs[target] = obj
    return receipt,core,objs


def result_check(proof,core,obj,refuted=False):
    assert proof["core_sha256"]==proof["input_sha256"]==sha(core)
    assert proof["object_sha256"]==proof["object_binding"]["object_sha256"]==sha(obj)
    assert proof["ok"] is not refuted
    assert proof["status"]==("refuted" if refuted else "smt_validated_not_executed")
    rows = proof["obligations"]
    assert all(r["smt2_sha256"]==sha(r["smt2"].encode()) for r in rows)
    assert all(r["result"]==r["expected"] for r in rows[:-1])
    assert rows[-1]["result"]==("sat" if refuted else "unsat")
    return dict(status=proof["status"],profile=proof["profile"],
                query_bundle_sha256=sha(wire([r["smt2_sha256"] for r in rows])),
                results=[r["result"] for r in rows])


def inspect_targets(report,core,objects):
    from hepta.hia_windows_x64_scalar_validation import validate_windows_x64_scalar_object as windows
    from hepta.hia_arm64_object_validation import validate_arm64_scalar_object as arm
    from hepta.hia_arm64_object_format import bind_supplied_arm64_scalar_object as bind
    from tools.hia_portable_scalar_emulation import _linux_image
    from hepta.hia_core_api import build_profiles
    profiles = build_profiles()
    matrix = {}
    for t in TARGETS:
        raw,entry = objects[t],report["objects"][t]
        row = {k:entry[k] for k in ("sha256","path","format","bytes","backend","imports")}
        row["registered_backend"] = entry["backend"] in profiles
        assert row["registered_backend"] == (t in (X86,ARM,MAC,ANDROID))
        if row["registered_backend"]:
            assert profiles[entry["backend"]]["target"]==t
        if t in (X86,ARM):
            elf = ELFFile(BytesIO(raw))
            assert elf["e_type"]=="ET_REL" and elf["e_machine"]==("EM_X86_64" if t==X86 else "EM_AARCH64")
            text = elf.get_section_by_name(".text").data()
            relocated,offset = _linux_image(raw,"weighted",t==X86)
            assert elf.get_section_by_name(".rela.text").num_relocations()==2
            row.update(relocations=2,entry=offset,resolved_sha256=sha(relocated),
                       image="linux_x86_64" if t==X86 else "linux_aarch64",smt=None)
        elif t==WIN:
            proof = windows(core,raw,target=t)
            summary = result_check(proof,core,raw)
            binding = proof["object_binding"]["exports"]["weighted"]
            text = raw[binding["file_offset"]:binding["file_offset"]+binding["size"]]
            assert sha(text)==binding["text_sha256"] and summary["results"]==["unsat"]*2
            assert entry["validation"]["unsat"]=={r["name"]:r["smt2_sha256"] for r in proof["obligations"]}
            row.update(relocations=0,entry=0,image="windows_x64",smt=summary)
        else:
            text = bind(raw,"weighted",t).text
            proof = arm(core,raw,target=t)
            summary = result_check(proof,core,raw)
            assert summary["results"]==["sat"]+["unsat"]*4 and proof["object_binding"]["text_sha256"]==sha(text)
            row.update(relocations=0,entry=0,image="common_arm64",smt=summary)
        row.update(text_sha256=sha(text),text_bytes=len(text))
        observed = report["emulation"]["instruction_images"][row["image"]]
        assert observed==dict(entry=row["entry"],sha256=row.get("resolved_sha256",sha(text)))
        matrix[t]=row
    negatives = {}
    for name,t,other in [("device_as_sim",SIM,IOS),("sim_as_device",IOS,SIM),("linux_as_android",ANDROID,ARM)]:
        proof = arm(core,objects[other],target=t)
        assert proof["ok"] is False and proof["status"]=="unsupported"
        negatives[name]=proof["status"]
    wrong = bytearray(objects[WIN])
    assert wrong[71]==1  # add r10,r8 -> sub r10,r8. Never execute the mutation.
    wrong[71]=0x29
    proof = windows(core,bytes(wrong),target=WIN)
    negatives["windows_wrong_arithmetic"] = result_check(proof,core,bytes(wrong),True)["status"]
    return matrix,negatives


def encode(source,core,objects):
    b64 = lambda b:b64encode(b).decode()
    return dict(source=b64(source),core=b64(core),objects={k:b64(v) for k,v in objects.items()})


def run(root,sign_python,work,tests):
    os.environ["TMPDIR"] = str(work)
    tracked,verify = guard(root)
    from hepta.hia_agent_assembly import assemble_program
    from hepta.hia_arm64_object_validation import validate_arm64_scalar_object as arm
    from hepta.hia_arm64_object_format import bind_supplied_arm64_scalar_object as bind
    source = root/"examples/hia_program/portable_weighted.hepta"
    assert sha(source.read_bytes())==SOURCE
    historical = HERE.parent/"six-targets"
    if not historical.is_dir():
        historical = HERE.parent/"release-evidence"/"six-targets"
    receipt = (historical/"six.json").read_bytes()
    assert sha(receipt)=="5d38fa7b78fbbb9869ac4035d3773f6045b96738b8c583f8b3ba492aa45c09a4"
    prior = json.loads(receipt)
    old = historical/"weighted-five.zip"
    assert sha(old.read_bytes())==prior["five_bundle_sha256"]
    with ZipFile(old) as z:
        old_objects = {t:z.read(t+".o") for t in TARGETS[:5]}
        original = z.read("program.core.hepta")
        assert sha(original)==CORE and z.read("source.hepta")==source.read_bytes()
    assert original==assemble_program(source.read_bytes()).canonical_bytes
    archives,profiles = {},{}
    for count in (5,6,7):
        output = work/f"v1-{count}.zip"
        report,core,objects = build(root,source,output,count,True)
        assert core==original and all(objects[t]==obj for t,obj in old_objects.items())
        assert report["schema"].endswith(".v1" if count==5 else ".v3")
        assert report["hosted_source"]["builder_sha256"]==tracked["tools/build_hia_portable_scalar.py"]
        assert report["hosted_source"]["emulator_driver_sha256"]==tracked["tools/hia_portable_scalar_emulation.py"]
        emu = report["emulation"]
        assert emu["matched_cases"]==prior["five_target_emulation"]["matched_cases"]
        assert emu["calls"]==(129 if count==5 else 172)
        for case in emu["matched_cases"]:
            x,gain,bias,charge = case["arguments"]
            assert case["result"]==(x*gain+bias-charge)%(1<<64)
        if count>5:
            saved = HERE/("weighted-six.zip" if count==6 else "weighted-seven.zip")
            assert sha(saved.read_bytes())==ARCHIVES[count] and output.read_bytes()==saved.read_bytes()
            assert objects[WIN]==bytes.fromhex(prior["targets"][WIN]["object_hex"])
        archives[str(count)]=dict(schema=report["schema"],sha256=sha(output.read_bytes()),
                                 reconstructed_calls=emu["calls"],distinct_images=len(emu["instruction_images"]))
        profiles[count] = report["hosted_source"]
    assert profiles[5]==profiles[6]==profiles[7]
    matrix,negative = inspect_targets(report,core,objects)
    bundle = [encode(source.read_bytes(),core,objects)]
    upgrade = HERE.parent/"device-upgrade"
    helper = upgrade/"prove.py"
    assert sha(helper.read_bytes())=="e1c0b154dacd2da801a8caac517a07d7b61de337ad2978b5719b5161c66717cb"
    decoder = runpy.run_path(str(helper))["independent"]
    changes = {}
    for v,name,pin in [
        (2,"v2.hepta","587efcca7b7daf1c11478128efd48d3f25da5542ed84c3527ea565b6f91cfb73"),
        (3,"counterexample.hepta","6fe6b3a776ff26e1e160cf80bdd5b574efad2ba8175da4daea514487fbf770f9")]:
        revised = upgrade/name
        assert sha(revised.read_bytes())==pin
        _,next_core,next_objs = build(root,revised,work/f"variant-{v}.zip",6,False)
        mobile = {t:next_objs[t] for t in (IOS,ANDROID)}
        bundle.append(encode(revised.read_bytes(),next_core,mobile))
        changes[str(v)] = {}
        for t,obj in mobile.items():
            text = bind(obj,"weighted",t).text
            actual = result_check(arm(next_core,obj,target=t),next_core,obj)
            reference = result_check(arm(original,obj,target=t),original,obj,refuted=v==3)
            cross = decoder(text)
            assert cross["result"]==("sat" if v==3 else "unsat")
            changes[str(v)][t] = dict(core_sha256=sha(next_core),object_sha256=sha(obj),own=actual["status"],
                                     versus_v1=reference["status"],independent_cvc5=cross)
    helper = HERE/"contracts.py"
    assert sha(helper.read_bytes())=="f26ddf9d766bf21d4ad870efc7d461d5753064ac0ecf3d51c869455152a6eb6f"
    signatures = json.loads(subprocess.check_output([str(sign_python),"-I","-B",helper],
                             input=wire(bundle),timeout=30))
    if tests:
        cmd = ("import os,sys,unittest; sys.path.insert(0,os.getcwd()); "
               "unittest.main(module=None)")
        subprocess.run([sys.executable,"-I","-B","-c",cmd,"tests.hia_portable_windows",
                        "tests.test_hia_portable_scalar","tests.hia_portable_scalar_emulation"],
                       cwd=root,timeout=180,check=True)
    assert verify()==tracked
    return dict(schema="weighted-six-qualification.v1",hepta=HEAD,tree=TREE,
                source_inventory_sha256=INVENTORY,files_checked=len(tracked),clean_before_and_after=True,
                portable_source=profiles[7],source_sha256=SOURCE,core_sha256=CORE,archives=archives,
                historical_five=dict(sha256=prior["five_bundle_sha256"],hepta=prior["hepta"],
                                     identical_objects=5,windows_original_source=prior["windows_source"],
                                     windows_bytes_equal=True),
                matrix=matrix,controls=negative,signed_inputs=changes,signature_compatibility=signatures,
                actual_device_execution=False,lan=False,installation=False)


if __name__=="__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--checkout",required=True,type=Path)
    parser.add_argument("--signature-python",type=Path,default=Path(sys.executable))
    parser.add_argument("--tests",action="store_true")
    args = parser.parse_args()
    with tempfile.TemporaryDirectory(dir=HERE,prefix=".qualification-") as work:
        print(json.dumps(run(args.checkout.resolve(),args.signature_python.absolute(),Path(work),args.tests),
                         indent=2,sort_keys=True))
