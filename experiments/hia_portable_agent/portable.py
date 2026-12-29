"""Bounded local HIA source-to-library builds. Mark platform evidence separately from fresh checks."""
from __future__ import annotations

from base64 import b64encode
import json
from pathlib import Path
import platform
from struct import pack
import sys
from tempfile import TemporaryDirectory

HERE = Path(__file__).resolve().parent
EXP = HERE.parent
sys.path[:0] = [str(EXP/name) for name in ("hia_a64_leaf_agent","hia_a64_jni",
                                             "hia_a64_apple_kit","hia_windows_kit")]
from a64_backend import (BRIDGE, SCOPE, SEEDS, checked, pin, invoke, proof, src, admit, check,
                         core_for, Rejected)
from qualify_leaf import record
from experiments.hia_multi_leaf.build import verify as verify_x64, POLICY, SELFHOST_MULTI_U8_LAYOUT
import read_jni
import android_reference as android
import qualify_windows as win
import apple_check as apple

PROFILE = "hepta.hia.portable-combine.v1"
LIMIT = 4096
AUTHORITY = dict(SCOPE,deployment_authorized=False,execution_authorized=False,listener_started=False)
REPORTS = {
    "x64":("hia_multi_leaf/native/links.json","2a3041aed4440beca6ba8e26febfd737043f50bbb9d150840de2ee63e42913d5"),
    "arm":("hia_a64_leaf/observation.json","c0c66b35ecdf50a5cfa994f6ce89223bcad8124154b47072c78eb2ba9eb2a0fe"),
    "apple":("hia_a64_apple_kit/observation.json","e2aa65dc792a883b5f3641a2bb3446e2300b0a3b3f47260b3177c9d9e30627ab"),
    "android":("hia_a64_jni/observation.json","19376720487863c34a0f3855994a6d9e91deab9bce51b426fc83ef88b347651f"),
    "windows":("hia_windows_kit/observation.json","910db7871346cc7e84d420a333ce53f4dae2ccee0380b1cefd7766d1bba7df86"),
}
PROGRAMS = {
    "x64_obj":("hia_multi_leaf/native/object.hepta",
        "e660b129e6ae9b558d43a14c460d33cef6b194867c8a3b731b2b3015d370c1ea",
        "76bbbeb3ae20010b78065335b7536351d0486ffe30540d500ed5556f6a74f79d"),
    "x64_link":("hia_multi_leaf/native/link.hepta",
        "5479b1ed8cc0669446bdada53603a9123b1cae0bd40542de6e97d57753ee6418",
        "9f5cd35da1c19efbf50177905a029cc5da446aed94c8f049a20e553ec113fb78"),
    "arm_obj":("hia_a64_leaf/object.hepta",
        "12cde5a86145fad09e78baedde1005fdfb1dfb925641095c5e77e274c508832f",
        "29eb2326a9ec86378a90adf024c2028ef66c51f01fd8cb7dae9cf65c44c298c9"),
    "arm_link":("hia_a64_leaf/link.hepta",
        "0d21b1b419bac49d630656c76fbdcd119924b1aae029fcf39ad9ac5ecb023cc4",
        "1c0201aedcbb06766e26cb4bfc2704daa65556e13b6f76feec40202c3508c9ee"),
    "android":("hia_a64_jni/shared.hepta",
        "7774c89bc678399e220d19be8f80d9e8216c176c196b63a12b37fc0cbf6024b0",
        "0652441fca95a82735e4c15dd2097fd363887ab49d6f0aa0200d81a27f81f291"),
    "apple":("hia_a64_apple_kit/apple.hepta",
        "ba07c2ef9a152a6e07218a2ae1defaa04558b78aa00ed3697ced37d56e988432",
        "cd8cd4e4fbc77fd756356d5979f5027838eb797c2c1597e45e1d916f06cd18e4"),
    "windows":("hia_windows_kit/windows.hepta",
        "e52b2798f84d40e2cf87ce923a773b1ff4f6e4b82c527974c1dc6270c88327df",
        "54d356959b328c499ca2cb37dc0f6c407644512d994f807cc98b0f02061c8d17"),
}


def route(target,abi,version,environment,kind,file,prior):
    return dict(target=target,abi=abi,target_version=version,environment=environment,format=kind,
                filename=file,prior_evidence=prior)


X64 = "x86_64-unknown-linux-gnu"
ARM = "aarch64-unknown-linux-gnu"
ANDROID = "aarch64-linux-android"
APPLE = {triple:t for t,(_,triple,_,_) in apple.TARGETS.items()}
WINDOWS = {triple:t for t,(_,triple) in win.TARGETS.items()}
CATALOG = [
    route(X64,"sysv-gnu","unversioned","host","ELF64 ET_REL","combine.o","Linux x86-64 native"),
    route(ARM,"aapcs64-gnu","unversioned","host","ELF64 ET_REL","combine.o","Linux ARM64 QEMU"),
    route(ANDROID,"arm64-v8a","ndk-reference-api-26","device","ELF64 JNI ET_DYN","libhiacombine.so",
          "NDK reference and entry bytes under Linux QEMU. Android VM and device loading untested."),
    *[route(triple,"darwin-arm64","minimum-"+str(apple.TARGETS[t][2])+".0",
            {1:"host",2:"device",7:"simulator"}[t],"Darwin ar / MH_OBJECT","libHIACombine.a",
            "Clang/LLD cross-link and extracted code under Linux QEMU. Apple loading untested.")
      for triple,t in APPLE.items()],
    *[route(triple,"msvc-"+win.TARGETS[t][0],"unversioned","host","Windows LIB / COFF",
            "HIACombine.lib","PE cross-link and extracted code on Linux. Windows loading untested.")
      for triple,t in WINDOWS.items()],
]
ROUTES = {r["target"]:r for r in CATALOG}
SELECTORS = [dict(target=t,abi=r["abi"]) for t,r in ROUTES.items()]


def encoded(value):
    return json.dumps(value,sort_keys=True,ensure_ascii=True,separators=(",",":"),allow_nan=False).encode()


def selected(pairs):
    check(type(pairs) is list and 1<=len(pairs)<=len(CATALOG),"target_count")
    seen = set()
    for item in pairs:
        check(type(item) is dict and set(item)=={"target","abi"},"target_fields")
        triple = item["target"]
        check(type(triple) is str and triple in ROUTES,"unknown_target",available=list(ROUTES))
        check(item["abi"]==ROUTES[triple]["abi"],"abi_mismatch",target=triple,expected=ROUTES[triple]["abi"])
        check(triple not in seen,"duplicate_target",target=triple)
        seen.add(triple)
    return [t for t in ROUTES if t in seen]


def analyze(text):
    check(type(text) is str and text.isascii() and 0<len(text)<=LIMIT,"ascii_source_required")
    raw,core,_ = admit(text,"source")
    def where(suffix):
        mapping = src.asm.assemble_program_with_map(raw,source_name="source")[1]
        path = "/functions/0/blocks/0/"+suffix
        node = next(x for x in mapping["nodes"] if x["path"]==path)
        return {"line":node["line"],"column":node["column"]}

    doc = core.as_dict()
    fn, = doc["functions"]
    check(fn["name"]=="combine" and doc["exports"]==["combine"],"combine_export_required")
    params = [p["name"] for p in fn["params"]]
    n = len(params)
    check(2<=n<=6,"arity")
    block, = fn["blocks"]
    ops = block["ops"]
    check(len(ops)==n-1,"operation_count",expected=n-1)
    accumulator,plan = params[0],"a"
    for i,op in enumerate(ops,1):
        if op["op"] not in ("int.add.wrap","int.sub.wrap") or op["attrs"]:
            raise Rejected("operation",operation=i,expected=["int.add.wrap","int.sub.wrap"],
                           **where(f"ops/{i-1}"))
        if op["args"]!=[accumulator,params[i]]:
            raise Rejected("operand_order",operation=i,expected=[accumulator,params[i]],
                           **where(f"ops/{i-1}"))
        plan += ("+" if op["op"]=="int.add.wrap" else "-")+"abcdef"[i]
        accumulator = op["out"][0]["name"]
    if block["term"]["values"]!=[accumulator]:
        raise Rejected("return_value",expected=accumulator,**where("term"))
    canonical = src.asm.render_assembly(core).encode()
    compact = src.compact(canonical)
    check(raw in (canonical,compact),"canonical_source_required",suggested_source=compact.decode())
    check(pin(core.canonical_bytes)==core.sha256,"core_binding")
    return raw,core,plan


def request(text):
    raw,core,plan = analyze(text)
    return dict(source=text,source_sha256=pin(raw),core_sha256=core.sha256,plan=plan,targets=SELECTORS)


def guide():
    samples = [src.compact(src.asm.render_assembly(core_for(plan)).encode()).decode()
               for plan in ("a+b","a+b-c","a+b-c+d","a+b-c+d-e","a+b-c+d-e+f")]
    return dict(status="available",targets=CATALOG,syntax=["hia-asm.v1","hia-asm.v2"],templates=samples,
                example_build=request(samples[0]),max_source_bytes=LIMIT,
                scope="One pure Core v8 export combine, 2 to 6 u8 inputs, u8 return. "
                      "Use each input exactly once, left to right, wrapping add or subtract. "
                      "Use canonical v1 or compact v2, ASCII with a final LF.",
                workflow="Call hia_portable_inspect with the complete source. Review its positional fold plan. "
                         "Choose the target and ABI pairs you want from the proposed request. "
                         "Pass that request to hia_portable_build. Hash the returned ZIP bytes locally. "
                         "Send the same request and observed hashes to hia_portable_check.",
                plan="a to f mean parameter positions. a+b-c means (a+b)-c modulo 256.",
                limits="Builds never call the resulting code. Relinking needs separate checks. "
                       "No installation, signing, deployment or general platform execution claim.")


def evidence():
    rows = {}
    for label,(path,digest) in REPORTS.items():
        report = json.loads(checked(EXP/path,digest))
        for script,h in report.get("scripts",{}).items():
            checked((EXP/path).parent/script,h)
        if label!="x64":
            check(report["status"]=="PASS" and report["z3"]==proof.z.get_version_string(),"evidence_mismatch")
        data = {r["plan"]:r for r in report["rows"] if r.get("mode","fold")=="fold"}
        check(len(data)==62,"profile_count")
        rows[label] = data
    plans = set(rows["x64"])
    check(all(set(table)==plans for table in rows.values()),"plan_mismatch")
    for p in plans:
        check(len({table[p]["core"] for table in rows.values()})==1,"reference_core_mismatch")
    return rows


def header(n):
    params = ", ".join("unsigned char "+c for c in "abcdef"[:n])
    return ('#ifndef HIA_COMBINE_H\n#define HIA_COMBINE_H\n#ifdef __cplusplus\nextern "C" {\n#endif\n'
            'unsigned char combine('+params+');\n#ifdef __cplusplus\n}\n#endif\n#endif\n').encode()


class Portable:
    def __init__(self,assembler):
        check(platform.system()=="Linux" and platform.machine()=="x86_64","build_host")
        self.rows = evidence()
        self.seed = checked(assembler,SEEDS["x86"])
        self.programs = {}
        with TemporaryDirectory(prefix="hia-tools-") as folder:
            for key,(path,raw_hash,exe_hash) in PROGRAMS.items():
                raw = checked(EXP/path,raw_hash)
                product = invoke(self.seed,None,raw,Path(folder))
                check(pin(product)==exe_hash,"program_identity",program=key)
                self.programs[key] = product
            check(not list(Path(folder).iterdir()),"unexpected_build_files")
        self.identity = dict(assembler_sha256=pin(self.seed),
                             tools={k:pin(p) for k,p in self.programs.items()},
                             reports={k:h for k,(_,h) in REPORTS.items()},
                             z3=proof.z.get_version_string())

    def dispatch(self,name,args):
        if name=="hia_portable_targets":
            check(not args,"unexpected_fields")
            return dict(guide(),identity=self.identity)
        if name=="hia_portable_inspect":
            check(set(args)=={"source"},"unexpected_fields")
            return dict(status="admitted",proposed_build=request(args["source"]))
        review = name=="hia_portable_check"
        check(review or name=="hia_portable_build","unknown_tool")
        keys = {"source","source_sha256","core_sha256","plan","targets"}
        check(set(args)==(keys|({"bundle_sha256","manifest_sha256"} if review else set())),"unexpected_fields")
        targets = selected(args["targets"])
        text = args["source"]
        check(type(text) is str and text.isascii() and pin(text.encode())==args["source_sha256"],"stale_source")
        raw,core,plan = analyze(text)
        check(core.sha256==args["core_sha256"],"stale_core")
        check(plan==args["plan"],"plan_mismatch",derived_plan=plan)
        with TemporaryDirectory(prefix="hia-portable-") as folder:
            files,report = self.build(Path(folder),raw,core,plan,targets)
        manifest = encoded(report)+b"\n"
        files["manifest.json"] = manifest
        archive = android.archive(files)
        check(len(archive)<=65536,"bundle_extent")
        receipt = dict(bundle_sha256=pin(archive),manifest_sha256=pin(manifest),bundle_bytes=len(archive),
                       source_sha256=pin(raw),core_sha256=core.sha256,plan=plan,
                       artifacts=[dict(target=row["target"],abi=row["abi"],path=row["path"],
                                       sha256=row["sha256"],bytes=row["bytes"]) for row in report["artifacts"]])
        if review:
            check(args["manifest_sha256"]==receipt["manifest_sha256"],"manifest_mismatch")
            check(args["bundle_sha256"]==receipt["bundle_sha256"],"bundle_mismatch")
            return dict(status="rechecked",**receipt)
        return dict(status="verified",bundle_base64=b64encode(archive).decode("ascii"),**receipt)

    def build(self,work,raw,core,plan,targets):
        n = (len(plan)+1)//2
        packet = (plan+":combine").encode()
        refs = {k:v[plan] for k,v in self.rows.items()}
        files = {"source.hepta":raw,"core.json":core.canonical_bytes}
        artifacts = []

        def emit(name,payload):
            return invoke(self.programs[name],None,payload,work)

        def x64(mode,obj):
            image = emit("x64_link",obj)
            policy = POLICY if mode=="fold" else dict(artifact_layout=SELFHOST_MULTI_U8_LAYOUT)
            result = verify_x64(core,work,mode,obj,image,n,policy)
            ref = refs["x64"][mode]
            check(pin(obj)==ref["object"] and pin(image)==ref["image"] and
                  result["queries"]==ref["queries"],"x64_proof")
            return dict(object=pin(obj),image=pin(image),query_hashes=result["queries"])

        # This consumes the submitted source itself, preserving v1/v2 and all
        # local names. Only the folded candidate uses a positional packet.
        ordinary = x64("ordinary",invoke(self.seed,None,raw,work))
        arm = None
        if any(t in APPLE or t in (ARM,ANDROID) for t in targets):
            arm = emit("arm_obj",packet)
            text = proof.scalar.bind_arm64_scalar_object(arm,"combine",proof.scalar.OBJECT_TARGET).text
            q = proof.prove(raw,text,"fold")
            prior = refs["arm"]["fold"]
            check(pin(arm)==prior["object_sha256"] and q["core_sha256"]==core.sha256 and
                  q["queries"]==prior["queries"] and all(r["result"]=="unsat" for r in q["queries"]),
                  "arm_leaf_proof")
        if any(t!=ANDROID for t in targets):
            files["include/HIACombine.h"] = header(n)
        for t in targets:
            route = ROUTES[t]
            folder = "targets/"+t+"/"
            path = folder+route["filename"]
            if t==X64:
                product = emit("x64_obj",packet)
                receipt = dict(x64("fold",product),checks="ET_REL and linked ELF function")
            elif t==ARM:
                product = arm
                image = emit("arm_link",product)
                state = proof.linked(raw,product,image,"fold")
                check(state==dict({k:v for k,v in refs["arm"]["fold"].items()
                                   if k not in ("calls","core_sha256")},core_sha256=core.sha256),
                      "arm_link_proof")
                receipt = dict(image=pin(image),queries=state["queries"],
                               checks="ET_REL and static Linux test image")
            elif t==ANDROID:
                product = emit("android",arm)
                state = read_jni.verify(raw,arm,product,"fold")
                ref = refs["android"]
                check(record(product)==ref["library"] and state["object"]==ref["object"]
                      and state["bridge"]==ref["bridge"] and state["core_sha256"]==core.sha256,
                      "jni_proof")
                files[folder+"org/hepta/hia/HiaCombine.java"] = android.java(n)
                receipt = dict(queries=state["queries"]+[state["bridge"]],entry=state["export"],
                               signature="("+"I"*n+")I",checks="JNI ELF and register moves")
            elif t in APPLE:
                p = APPLE[t]
                label = apple.TARGETS[p][0]
                product = emit("apple",pack("<QQ",p,1)+arm)
                obj,body = apple.read_library(product,p)
                ref = refs["apple"]["fold"]["targets"][label]
                check(body==text and pin(obj)==ref["object"] and pin(product)==ref["archive"],
                      "apple_archive")
                receipt = dict(platform=p,object=pin(obj),queries=q["queries"],
                               prior_linked_probe=ref["image"],checks="indexed archive, platform and leaf")
            else:
                machine = WINDOWS[t]
                product = emit("windows",pack("<QQ",machine,1)+packet)
                obj,body = win.check.read_library(product,machine)
                ref = refs["windows"][win.TARGETS[machine][0]]
                queries = win.verify(raw,body,machine,ref)
                check(pin(obj)==ref["object"] and pin(product)==ref["library"] and
                      queries==ref["queries"] and all(r["result"]=="unsat" for r in queries),"windows_proof")
                receipt = dict(machine=machine,object=pin(obj),queries=queries,prior_linked_probe=ref["pe"],
                               checks="indexed archive and leaf, ABI under previously checked caller layout")
            files[path] = product
            artifacts.append(dict(route,path=path,core_sha256=core.sha256,proof=receipt,**record(product)))
        report = dict(schema=PROFILE,source_sha256=pin(raw),core_sha256=core.sha256,
                      reference_core_sha256=refs["x64"]["core"],plan=plan,arity=n,identity=self.identity,
                      ordinary_source_build=ordinary,artifacts=artifacts,
                      files={k:record(b) for k,b in files.items()},**AUTHORITY)
        return files,report
