"""Read-only JSON tools for a trusted frozen Hepta checkout. No output paths."""
import argparse
from hashlib import sha256
import json
import os
from pathlib import Path
import re
import runpy
import sys
from types import SimpleNamespace
from subprocess import SubprocessError

HEAD = "0ef53ce37e3faf910b85c13d7d74c731cc16f481"
TREE = "08ef1fea0410af5918d8a59e13a2706a6dd456aa"
INVENTORY = "2c964bbcd49a20bcf60449404814e1987cb05342c729d01ea32c193999c83079"
IDENTITY = "24d88246cac15b63ec93203cf8789742cd801f7dc12c335aba81becddbbd1a87"
SCHEMA = "hia.read-only-agent-contract.v1"
SOURCE_LIMIT = 32768
REQUEST_LIMIT = 256*1024
ACTIONS = {
    "catalog": ((),("backend","target","opcode")),
    "inspect": (("backend","target","source"),("core_path",)),
    "repair": (("backend","target","source","expected_core_sha256"),("reference",)),
    "apply": (("backend","target","source","expected_core_sha256","proposal"),("reference",)),
    "package": (("backend","target","source","exports"),()),
    "validate_package": (("backend","target","source","exports","bundle"),()),
}


def digest(b):
    return sha256(b).hexdigest()


def wire(v):
    return json.dumps(v,sort_keys=True,separators=(",",":"),allow_nan=False).encode()


class Refused(ValueError):
    def __init__(self,code,phase,**extra):
        self.record = dict(code=code,phase=phase,**extra)
        super().__init__(code)


def need(ok,code,phase="request",**extra):
    if not ok:
        raise Refused(code,phase,**extra)


def guard(root):
    need(sys.flags.isolated and sys.flags.no_site and sys.dont_write_bytecode and __debug__,
         "E_ISOLATION","checkout")
    need(not any(k.startswith(("HEPTA_","HIA_")) and v for k,v in os.environ.items()),
         "E_SELECTOR","checkout")
    for k in list(os.environ):
        if k.startswith("GIT_"):
            del os.environ[k]
    os.environ.update(PATH="/usr/bin:/bin",GIT_OPTIONAL_LOCKS="0",GIT_NO_LAZY_FETCH="1",
                      GIT_NO_REPLACE_OBJECTS="1",LC_ALL="C")
    # Ignore local __pycache__ data when importing the verified source tree.
    sys.pycache_prefix = os.devnull
    helper = root/"tools/hia_core_source_identity.py"
    need(not helper.is_symlink() and digest(helper.read_bytes()) == IDENTITY,"E_CHECKER","checkout")
    check = runpy.run_path(str(helper))["_source_state"]
    def verify():
        info = check()
        need((info["head"],info["tree"],info["status"]) == (HEAD,TREE,"")
             and digest(wire(info["files"])) == INVENTORY, "E_CHECKOUT","checkout")
        return info["files"]
    verify()
    sys.path.insert(0,str(root))
    return verify


def parse_request(raw):
    def unique(pairs):
        need(len(pairs) == len(dict(pairs)), "E_DUPLICATE")
        return dict(pairs)
    def invalid(_):
        raise Refused("E_NUMBER","request")
    need(type(raw) is bytes and len(raw) <= REQUEST_LIMIT, "E_REQUEST_SIZE")
    return json.loads(raw.decode("utf-8"),object_pairs_hook=unique,parse_constant=invalid)


def source(s):
    need(type(s) is str, "E_SOURCE")
    raw = s.encode("utf-8")
    need(0 < len(raw) <= SOURCE_LIMIT, "E_SOURCE_SIZE")
    return raw


class Service:
    def __init__(self):
        from hepta import hia_agent_assembly as asm, hia_core_api as api, hia_machine_plan as mp
        from hepta import hia_module_package as package, hia_module_interface as interface
        from hepta import hia_program_native as x86, hia_program_aarch64_direct as arm
        from hepta import hia_arm64_scalar as mac, hia_android_arm64_scalar as android
        self.asm,self.api,self.x86,self.package = asm,api,x86,package
        self.profiles = api.build_profiles()
        self.iface = interface.module_interface_profile()
        self.formats = package.module_package_profile()
        self.emitters = {"native":x86.emit_program_machine,"aarch64-direct":arm.emit_program_aarch64_direct,
                         "macos-arm64-scalar-object-hosted":mac.emit_macos_arm64_scalar_object,
                         "android-arm64-scalar-object-hosted":android.emit_android_arm64_scalar_object}
        self.abis = {}
        for k, phrase in (
            ("native","SysV AMD64 scalar C functions; resources and multiple results are internal"),
            ("aarch64-direct","AAPCS64 scalar C functions; resources and multiple results are internal"),
            ("macos-arm64-scalar-object-hosted","effect-free unsigned register scalar ABI"),
            ("android-arm64-scalar-object-hosted",android.android_arm64_scalar_object_profile()["abi_scope"])):
            mod = sys.modules[self.emitters[k].__module__]
            blob = Path(mod.__file__).read_bytes()
            need(phrase.encode() in blob, "E_ABI_SOURCE","checkout")
            self.abis[k] = dict(scope=phrase,source=mod.__name__,source_sha256=digest(blob))
        self.forms = dict(source=mp.__name__,source_sha256=digest(Path(mp.__file__).read_bytes()),
                          schemas=[mp.LAYOUT_V1,mp.MACHINE_V2,mp.MACHINE_V3,mp.MACHINE_V4,mp.MACHINE_V5],
                          alignment=sorted(mp.ALIGNMENTS),move=sorted(mp.MOVE_CHOICES),
                          restricted_leaf_whitelist=sorted(mp.LEAF_VALUE_OPS),
                          alu=sorted(mp.ALU_CHOICES),select=sorted(mp.SELECT_CHOICES),
                          restricted_leaf_values=list(mp.LEAF_VALUE_REGISTERS),
                          values=list(mp.VALUE_REGISTERS),scratch=sorted(mp.SCRATCH))
        self.backends = tuple(self.profiles)

    def catalog(self,req):
        op = req.get("opcode")
        if "opcode" in req:
            need(type(op) is str and re.fullmatch(r"[A-Za-z_][A-Za-z_0-9.]{0,127}",op),"E_OPCODE")
        rows = {}
        for k,p in self.profiles.items():
            if any(req[f] != p[f] for f in ("backend","target") if f in req):
                continue
            keep = ("profile","target","isa","format","kinds","producer","assembly_core_schemas",
                    "opcodes","scalar_types","functions","blocks","results","effects","max_parameters",
                    "max_operations","max_artifact_bytes","max_text_bytes","machine_plan",
                    "permitted_imports","required_api_options","input_scope","support_contract",
                    "core_schemas","max_source_bytes","max_core_wire_bytes","max_workspace_bytes",
                    "max_scalar_exports","max_export_parameters","direct_machine_code",
                    "external_assembler_used","llvm_codegen_used","backend_refinement_proved",
                    "native_execution_qualified","whole_language_self_hosted")
            row = {f:p[f] for f in keep if f in p}
            row.update(abi=self.abis.get(k),in_memory_check=k in self.emitters,
                       cpu_features=None,object_instruction_map=k=="native")
            if k == "native":
                row["machine_plan_choices"] = self.forms
            if op is not None:
                declared = row.pop("opcodes",None)
                row["opcode_declared"] = None if declared is None else op in declared
            rows[k] = row
        need(rows,"E_TARGET_PAIR","target")
        return dict(profiles=rows,query_opcode=op,profile_api="hepta.hia_core_api.build_profiles",
                    opcode_domain="HIA Core opcode names",
                    profile_is_admission=False,assembly_headers=list(self.asm.WIRE_HEADERS),
                    package_targets=self.formats["targets"],interface_targets=self.iface["targets"],
                    actions={k:dict(required=["action",*a],optional=list(b)) for k,(a,b) in ACTIONS.items()},
                    source_limit_bytes=SOURCE_LIMIT,request_limit_bytes=REQUEST_LIMIT)

    def admit(self,raw):
        status = self.asm.diagnose_assembly(raw)
        need(status["accepted"],"E_ASSEMBLY","admission",official=status)
        verified, mapping = self.asm.assemble_program_with_map(raw)
        normalized = self.asm.canonicalize_assembly(raw)
        canonical = self.asm.assemble_program(normalized["source"])
        checked = self.api.verify_core(verified.as_dict())
        need(verified.canonical_bytes == checked.canonical_bytes == canonical.canonical_bytes
             and verified.sha256 == mapping["core_sha256"] == status["core_sha256"] ==
             normalized["core_sha256"] == digest(verified.canonical_bytes)
             and digest(raw) == mapping["source_sha256"] == normalized["source_sha256"]
             and normalized["canonical_core_bytes_equal"], "E_CORE_ROUNDTRIP","admission")
        return verified,mapping

    def emit(self,backend,raw,v,mapping):
        p = self.profiles[backend]
        try:
            image = self.emitters[backend](v,target=p["target"])
        except ValueError as exc:
            unsupported = []
            if "opcodes" in p:
                body = v.as_dict()
                for row in mapping["nodes"]:
                    if row["kind"] != "instruction":
                        continue
                    path = row["path"].split("/")
                    op = body["functions"][int(path[2])]["blocks"][int(path[4])]["ops"][int(path[6])]["op"]
                    if op not in p["opcodes"]:
                        unsupported.append(dict(opcode=op,span=row))
            raise Refused("E_BACKEND","target",core_sha256=v.sha256,core_accepted=True,
                          backend=backend,official_message=str(exc)[:512],
                          unsupported=unsupported[:8],unsupported_count=len(unsupported)) from exc
        need((image.profile,image.target,image.core_sha256,image.sha256) ==
             (p["profile"],p["target"],v.sha256,digest(image.object_bytes)), "E_OBJECT_BINDING","target")
        summary = dict(source_sha256=digest(raw),core_sha256=v.sha256,core_schema=v.as_dict()["schema"],
                       backend=backend,target=image.target,profile=image.profile,
                       object_sha256=image.sha256,object_bytes=len(image.object_bytes),
                       text_sha256=digest(image.text_bytes),text_bytes=len(image.text_bytes),
                       exports=list(image.exports),source_map_nodes=len(mapping["nodes"]))
        return image,summary

    def locate(self,raw,mapping,image,path):
        need(type(path) is str and len(path) <= 512, "E_CORE_PATH")
        rows = [row for row in mapping["nodes"] if row["path"] == path]
        need(len(rows) == 1,"E_CORE_PATH","source_map")
        result = dict(source_span=rows[0],object_location=None)
        if image.target == self.x86.TARGET and rows[0]["kind"] == "instruction":
            loc = self.x86.locate_assembly_object_instruction(raw,image.object_bytes,path)
            need(loc["source_sha256"] == digest(raw) and loc["core_sha256"] == image.core_sha256
                 and loc["object_sha256"] == image.sha256 and loc["node"]["source"] == rows[0],
                 "E_MAP_BINDING","source_map")
            for s in loc["node"]["locations"]:
                body = image.text_bytes[s["section_offset_start"]:s["section_offset_end"]]
                actual = image.object_bytes[s["object_file_offset_start"]:s["object_file_offset_end"]]
                need(body and body == actual and digest(body) == s["bytes_sha256"],
                     "E_MAP_BYTES","source_map")
            result["object_location"] = loc
        return result

    def repair(self,req,raw):
        # Only a single adjacent transposition within an opcode or one SSA use.
        original = self.asm.diagnose_assembly(raw)
        need(not original["accepted"],"E_ALREADY_VALID","repair")
        d = original["diagnostic"]
        span = d.get("span") or {}
        def allow(ok):
            need(ok,"E_NO_EXACT_REPAIR","repair",official=original)
        allow(d["code"] in ("E_HIA_OPCODE","E_HIA_SSA") and span.get("kind") == "instruction")
        old = raw[span["byte_start"]:span["byte_end"]]
        if "reference" in req:
            reference = source(req["reference"])
        else:
            # Reconstruct only a single declared spelling. An expected Core pin
            # remains mandatory, including for an otherwise unambiguous typo.
            op = re.match(rb"[^=]+=\s*([A-Za-z_][A-Za-z_0-9.]*)(?=\()",old)
            allow(d["code"] == "E_HIA_OPCODE" and op)
            token = op[1]
            declared = set(self.profiles[req["backend"]]["opcodes"])
            allow(len(token) <= max(map(len, declared)))
            choices = {token[:i]+token[i:i+2][::-1]+token[i+2:] for i in range(len(token)-1)
                       if token[i:i+2].isalpha() and token[i] != token[i+1]}
            choices = [candidate for candidate in choices if candidate.decode() in declared]
            allow(len(choices) == 1)
            start = span["byte_start"]+op.start(1)
            reference = raw[:start]+choices[0]+raw[start+len(token):]
        v,m = self.admit(reference)
        need(req["expected_core_sha256"] == v.sha256, "E_REFERENCE","repair")
        baseline = [node for node in m["nodes"] if node["path"] == span["path"]]
        allow(len(baseline) == 1 and baseline[0]["kind"] == "instruction")
        ref = baseline[0]
        new = reference[ref["byte_start"]:ref["byte_end"]]
        allow(len(old) == len(new))
        diff = [i for i,(a,b) in enumerate(zip(old,new)) if a != b]
        allow(len(diff) == 2 and diff[0]+1 == diff[1])
        i = diff[0]
        allow(old[i:i+2].isalpha() and old[i:i+2] == new[i:i+2][::-1])
        if d["code"] == "E_HIA_OPCODE":
            match = re.match(rb"[^=]+=\s*([A-Za-z_][A-Za-z_0-9.]*)(?=\()",new)
            allow(match and match.start(1) <= i and i+2 <= match.end(1))
            a,b = match.span(1)
            kind = "opcode"
        else:
            args = [r for r in m["nodes"] if r["kind"] == "value_use"
                    and r["path"].startswith(ref["path"]+"/args/")
                    and r["byte_start"] <= ref["byte_start"]+i
                    and ref["byte_start"]+i+2 <= r["byte_end"]]
            allow(len(args)==1)
            a,b = (args[0][key]-ref["byte_start"] for key in ("byte_start","byte_end"))
            kind = "value_use"
        start,end = span["byte_start"]+a,span["byte_start"]+b
        corrected = raw[:start]+new[a:b]+raw[end:]
        checked,mapping = self.admit(corrected)
        allow(checked.canonical_bytes == v.canonical_bytes)
        image,subject = self.emit(req["backend"],corrected,checked,mapping)
        canonical = self.asm.render_assembly(v).encode()
        echoed,echo_map = self.admit(canonical)
        allow(echoed.canonical_bytes == v.canonical_bytes)
        reference_image,_ = self.emit(req["backend"],canonical,echoed,echo_map)
        allow(image.object_bytes == reference_image.object_bytes)
        col = span["column"]+len(old[:a].decode("utf-8"))
        proposal = dict(expected_source_sha256=digest(raw),expected_core_sha256=v.sha256,
                        reference_sha256=digest(reference) if "reference" in req else None,kind=kind,
                        byte_start=start,byte_end=end,line=span["line"],column=col,
                        end_column=col+len(old[a:b]),before=old[a:b].decode(),after=new[a:b].decode(),
                        candidate=subject)
        result = dict(original_accepted=False,official=original,proposal=proposal,
                      candidate_location=self.locate(corrected,mapping,image,span["path"]))
        if req["action"] == "apply":
            need(wire(req["proposal"]) == wire(proposal), "E_STALE_EDIT","repair")
            result["candidate_source"] = corrected.decode("utf-8")
        return result

    def bundle(self,req,raw,v):
        p = self.package
        need(req["backend"] == self.iface["build_backend"] and req["target"] in self.formats["targets"],
             "E_MODULE_TARGET","module")
        exports = req["exports"]
        doc = v.as_dict()
        need(set(doc)=={"schema","module","functions"} and type(exports) is list and exports
             and all(type(e) is str for e in exports), "E_CLOSED_MODULE","module")
        target = req["target"]
        try:
            iface = self.api.describe_module_interface(v,exports=exports,targets=[target])
            validation = self.api.validate_module_interface(v,iface)
            if req["action"] == "validate_package":
                try:
                    supplied = req["bundle"]["manifest"]["modules"][0]["interface"]
                except (IndexError,KeyError,TypeError) as exc:
                    raise Refused("E_PACKAGE_CHANGED","module") from exc
                contract = self.api.validate_module_interface(v,supplied)
                need(contract["core_sha256"] == v.sha256 and
                     contract["interface_sha256"] == validation["interface_sha256"],
                     "E_PACKAGE_CHANGED","module")
        except Refused:
            raise
        except ValueError as exc:
            raise Refused("E_MODULE_INTERFACE","module",official_message=str(exc)[:512],
                          core_sha256=v.sha256) from exc
        manifest = dict(schema=p.PACKAGE_SCHEMA,target=target,entry=doc["module"],
                        modules=[dict(path="module.hepta",format=self.asm.declared_assembly_header(raw),
                                      interface=iface)])
        # Supply a closed two-entry byte map to the existing package parser. No filesystem resolver.
        files = {"hia.package.json":wire(manifest),"module.hepta":raw}
        workspace,snapshot,captures = p._load_package(SimpleNamespace(read=files.__getitem__),
                                                       "hia.package.json",target)
        item, = json.loads(workspace)["modules"]
        parsed = self.api.verify_core(item["core"])
        check = self.api.validate_module_interface(parsed,item["interface"])
        need(len(captures)==1 and captures[0]["raw"] == raw
             and parsed.canonical_bytes == v.canonical_bytes and check["core_sha256"] == v.sha256
             and validation["interface_sha256"] == check["interface_sha256"],
             "E_PACKAGE_BINDING","module")
        bundle = dict(manifest=manifest,snapshot=snapshot,core_sha256=v.sha256,
                      interface_sha256=check["interface_sha256"])
        if req["action"] == "validate_package":
            need(wire(req["bundle"]) == wire(bundle),"E_PACKAGE_CHANGED","module")
        return dict(bundle=bundle,interface_checked=True,package_parsed=True,graph_linked=False,
                    lock_generated=False)

    def dispatch(self,req):
        need(type(req) is dict and type(req.get("action")) is str and req["action"] in ACTIONS,
             "E_ACTION")
        action = req["action"]
        required,optional = ACTIONS[action]
        need(set(required) <= set(req) <= {"action",*required,*optional},"E_FIELDS")
        if action == "catalog":
            return self.catalog(req)
        k = req["backend"]
        need(type(k) is str and k in self.profiles and req["target"] == self.profiles[k]["target"],
             "E_TARGET_PAIR","target")
        need(k in self.emitters,"E_PINNED_MANIFEST_REQUIRED","target")
        raw = source(req["source"])
        if action in ("repair","apply"):
            return self.repair(req,raw)
        v,mapping = self.admit(raw)
        image,summary = self.emit(k,raw,v,mapping)
        if action in ("package","validate_package"):
            return dict(self.bundle(req,raw,v),subject=summary)
        nodes = [row for row in mapping["nodes"] if row["kind"]=="instruction"]
        result = dict(subject=summary,instruction_spans=nodes[:64],instruction_count=len(nodes))
        if "core_path" in req:
            result["location"] = self.locate(raw,mapping,image,req["core_path"])
        return result

    def answer(self,req):
        try:
            return envelope(True,result=self.dispatch(req))
        except Refused as e:
            return envelope(False,diagnostic=e.record)
        except (ValueError,TypeError,OverflowError,RecursionError):
            return envelope(False,diagnostic=dict(code="E_INVALID_CONTRACT",phase="validation"))


def envelope(ok,**fields):
    return dict(schema=SCHEMA,ok=ok,hepta=HEAD,executed=False,published=False,
                deployment_authority=False,**fields)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--checkout",required=True,type=Path)
    args = parser.parse_args()
    try:
        request = parse_request(sys.stdin.buffer.read(REQUEST_LIMIT+1))
        verify = guard(args.checkout.resolve(strict=True))
        result = Service().answer(request)
        verify()
        need(len(wire(result)) <= 512*1024,"E_RESPONSE_SIZE")
    except Refused as exc:
        result = envelope(False,diagnostic=exc.record)
    except (ValueError,TypeError,RecursionError,OverflowError,OSError,SubprocessError):
        result = envelope(False,diagnostic=dict(code="E_JSON_OR_CHECKOUT",phase="input"))
    print(json.dumps(result,sort_keys=True,indent=2))
    sys.exit(0 if result["ok"] else 2)
