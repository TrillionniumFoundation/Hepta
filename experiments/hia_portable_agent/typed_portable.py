"""Explicit u32/u64 fold builds tied to the submitted Core and returned artifacts."""
from base64 import b64encode
import json
from pathlib import Path
from struct import pack
from tempfile import TemporaryDirectory
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from portable import (LIMIT, ROUTES, SELECTORS, X64, ARM, ANDROID, APPLE, WINDOWS, AUTHORITY,
                      Rejected, check, checked, src, invoke, selected, pin, encoded, android, record)
from hepta.hia_agent_assembly import HIAAssemblyRejected, assemble_program_with_map
import typed_proof as proof

PROFILE = "hepta.hia.typed-combine.v1"
INDEX = proof.INDEX_SHA256
REFERENCE = "3fe14c6a43bad1a82f98952a64537704255970e1e99d558cdec199c2d8ebe10d"
PREFIX = "hia_typed_"
KEYS = {X64:"x86",ARM:"arm",ANDROID:"jni",
        **{t:{1:"macosLib",2:"iosLib",7:"simulatorLib"}[tag] for t,tag in APPLE.items()},
        **{t:{0x8664:"winX64Lib",0xaa64:"winArmLib"}[tag] for t,tag in WINDOWS.items()}}
TARGETS = {t:{k:v for k,v in r.items() if k!="prior_evidence"} for t,r in ROUTES.items()}
TARGETS[ANDROID]["target_version"] = "unqualified"


def analyze(text):
    check(type(text) is str and text.isascii() and 0<len(text)<=LIMIT,"ascii_source_required")
    raw = text.encode("ascii")
    try:
        core,mapping = assemble_program_with_map(raw,source_name="source")
    except HIAAssemblyRejected as error:
        raise Rejected(error.code,phase=error.phase,line=error.line,column=error.column) from None
    check(mapping["core_sha256"]==core.sha256 and mapping["source_sha256"]==pin(raw),"map")
    doc = core.as_dict()
    check(doc.get("exports")==["combine"] and len(doc["functions"])==1,"one_export")
    fn, = doc["functions"]
    check(fn["returns"] in (["u32"],["u64"]) and len(fn["blocks"])==1,"signature")
    w = int(fn["returns"][0][1:])
    ops = fn["blocks"][0]["ops"]
    check(1<=len(ops)<=5,"arity")
    plan = "a"
    for i,op in enumerate(ops,1):
        check(op["op"] in ("int.add.wrap","int.sub.wrap"),"operator",operation=i)
        plan += ("+" if op["op"]=="int.add.wrap" else "-")+"abcdef"[i]
    try:
        proof.profile(core,w,plan)
    except ValueError:
        raise Rejected("typed_fold_required") from None
    normal = src.asm.render_assembly(core).encode()
    short = src.compact(normal)
    check(raw in (normal,short),"canonical_source_required",suggested_source=short.decode())
    return raw,core,w,plan


def request(text):
    raw,core,w,plan = analyze(text)
    return dict(source=text,source_sha256=pin(raw),core_sha256=core.sha256,
                width=w,plan=plan,targets=SELECTORS)


def interfaces(w,n,targets):
    result = {}
    if any(t!=ANDROID for t in targets):
        typ = f"uint{w}_t"
        args = ", ".join(typ+" "+c for c in "abcdef"[:n])
        result["include/HIACombine.h"] = (
            '#ifndef HIA_TYPED_COMBINE_H\n#define HIA_TYPED_COMBINE_H\n#include <stdint.h>\n'
            '#ifdef __cplusplus\nextern "C" {\n#endif\n'
            f'{typ} combine({args});\n'
            '#ifdef __cplusplus\n}\n#endif\n#endif\n').encode()
    if ANDROID in targets:
        typ = {32:"int",64:"long"}[w]
        args = ", ".join(typ+" "+c for c in "abcdef"[:n])
        result["targets/"+ANDROID+"/org/hepta/hia/HiaCombine.java"] = (
            'package org.hepta.hia;\n\n'
            '/** The signed Java values carry the unsigned bit patterns. */\n'
            'public final class HiaCombine {\n'
            '    private HiaCombine() {}\n'
            '    static { System.loadLibrary("hiacombine"); }\n'
            f'    public static native {typ} combine({args});\n'
            '}\n').encode()
    return result


def artifact_path(t):
    return "targets/"+t+"/"+TARGETS[t]["filename"]


def manifest(raw,core,w,plan,targets,products,identity,index):
    check(set(products)=={KEYS[t] for t in targets},"target_inventory")
    cert = proof.verify_products(core,w,plan,products,index)
    check(cert["core_sha256"]==core.sha256,"proof_subject")
    files = {"source.hepta":raw,"core.json":core.canonical_bytes}
    n = (len(plan)+1)//2
    files.update(interfaces(w,n,targets))
    artifacts = []
    for t in targets:
        name = artifact_path(t)
        key = KEYS[t]
        files[name] = products[key]
        entry = dict(TARGETS[t],path=name,key=key,**record(files[name]))
        if t==ANDROID:
            letter = {32:"I",64:"J"}[w]
            entry["descriptor"] = "("+letter*n+")"+letter
        artifacts.append(entry)
    report = dict(schema=PROFILE,width=w,plan=plan,arity=n,source_sha256=pin(raw),
                  core_sha256=core.sha256,proof=cert,identity=identity,artifacts=artifacts,
                  files={k:record(b) for k,b in files.items()},**AUTHORITY)
    files["manifest.json"] = encoded(report)+b"\n"
    return files,report


def tool_identity(w):
    ref = json.loads(checked(HERE/"native_typed.json",REFERENCE))
    return dict(compiler=ref["compiler"],reference=REFERENCE,index=INDEX,
                producers={k:ref["producers"][k+str(w)] for k in ("x86","arm","jni","apple","win")},
                verifier=pin(Path(proof.__file__).read_bytes()),driver=pin(Path(__file__).read_bytes()))


class Typed:
    def __init__(self,assembler,sources,index):
        self.index = checked(index,INDEX)
        self.images = {}
        self.identities = {}
        with TemporaryDirectory() as scratch:
            for width in (32,64):
                identity = self.identities[width] = tool_identity(width)
                compiler = checked(assembler,identity["compiler"])
                for k,row in identity["producers"].items():
                    raw = checked(sources/(k+str(width)+".hepta"),row["source"])
                    doc = src.asm.assemble_program(raw)
                    check(doc.sha256==row["core"],"tool_core")
                    image = invoke(compiler,None,raw,Path(scratch))
                    check(pin(image)==row["image"] and len(image)==row["bytes"],"tool_image")
                    self.images[width,k] = image

    def emit(self,w,plan,targets):
        packet = (plan+":combine").encode("ascii")
        products = {}
        with TemporaryDirectory() as folder:
            def call(k,data):
                return invoke(self.images[w,k],None,data,Path(folder))
            if any(t==ARM or t==ANDROID or t in APPLE for t in targets):
                arm = call("arm",packet)
            for t in targets:
                if t==X64:
                    result = call("x86",packet)
                elif t==ARM:
                    result = arm
                elif t==ANDROID:
                    result = call("jni",arm)
                elif t in APPLE:
                    result = call("apple",pack("<QQ",APPLE[t],1)+arm)
                else:
                    result = call("win",pack("<QQ",WINDOWS[t],1)+packet)
                products[KEYS[t]] = result
        return products

    def dispatch(self,name,args):
        if name==PREFIX+"targets":
            check(not args,"unexpected_fields")
            examples = [(HERE/"mix.hepta").read_text("ascii").replace("u8","u"+str(w)) for w in (32,64)]
            return dict(status="available",targets=list(TARGETS.values()),syntax=["hia-asm.v1","hia-asm.v2"],
                        examples=examples,grammar="Core v8 combine, 2 to 6 arguments of one type u32 or u64. "
                        "Use each once, in order. Wrap add/subtract, returning the last value.",
                        instructions="Inspect the full source, review width, plan and targets. Build and "
                        "compare locally computed ZIP and manifest hashes with hia_typed_check. "
                        "Packages are unsigned. Do not mix signatures for the same external symbol.")
        if name==PREFIX+"inspect":
            check(set(args)=={"source"},"unexpected_fields")
            return dict(status="admitted",proposed_build=request(args["source"]))
        review = name==PREFIX+"check"
        check(review or name==PREFIX+"build","unknown_tool")
        fields = {"source","source_sha256","core_sha256","width","plan","targets"}
        check(set(args)==fields|({"bundle_sha256","manifest_sha256"} if review else set()),"unexpected_fields")
        targets = selected(args["targets"])
        raw,core,w,plan = analyze(args["source"])
        check(pin(raw)==args["source_sha256"],"stale_source")
        check(core.sha256==args["core_sha256"],"stale_core")
        check(type(args["width"]) is int and args["width"]==w,"width_mismatch")
        check(args["plan"]==plan,"plan_mismatch")
        products = self.emit(w,plan,targets)
        files,report = manifest(raw,core,w,plan,targets,products,self.identities[w],self.index)
        archive = android.archive(files)
        check(len(archive)<=65536,"bundle_extent")
        result = dict(source_sha256=pin(raw),core_sha256=core.sha256,width=w,plan=plan,
                      artifacts=report["artifacts"],bundle_sha256=pin(archive),bundle_bytes=len(archive),
                      manifest_sha256=pin(files["manifest.json"]),receipt_sha256=report["proof"]["receipt_sha256"])
        if review:
            for key in ("manifest_sha256","bundle_sha256"):
                check(args[key]==result[key],key+"_mismatch")
            return dict(status="rechecked",**result)
        return dict(status="verified",bundle_base64=b64encode(archive).decode("ascii"),**result)
