"""Reproduce package API actual native entry against exact #1867 custody."""
import argparse,hashlib,json,sys,tempfile
from pathlib import Path
from unittest.mock import patch
def sha(raw):return hashlib.sha256(raw).hexdigest()
def need(value,message):
    if not value:raise ValueError(message)
def main(a):
    # Only the selected source/wheel projection supplies normal package imports.
    sys.path.insert(0,str(a.package_root.resolve()))
    from hepta.hia_core_api import materialize_core_terminals, verify_core, build_profiles
    from hepta.hia_agent_assembly import assemble_program,render_assembly
    from hepta.hia_program import VerifiedProgram
    from hepta import hia_terminal_materializer_native as m
    from hepta.hia_terminal_materializer_frame import frame,U
    from hepta.hia_terminal_materializer_readback import build
    from hepta.hia_opcodes import OPCODES
    sys.path.insert(0,str(a.prior.resolve()))
    from terminal_fixtures import subjects
    from qualify_materializer import vm_subject
    image=(a.prior/m.IMAGE_NAME).read_bytes();need(sha(image)==m.IMAGE_SHA256,"exact prior image")
    old=a.overcap.read_bytes();new=a.compact.read_bytes()
    need(sha(old)=="3fc9541e3c24e976cbdb4cde57bf3306d4138779e827ad6e368fe65b25741438" and sha(new)=="47051c9ea78a5b08f8d6d85fc5e425eb745da794d9869bdd20c2cb6902e021bd","exact original/control source")
    manifest=json.dumps({"schema":m.SCHEMA,"source_sha256":m.SOURCE_SHA256,"image_path":m.IMAGE_NAME,
                         "image_sha256":m.IMAGE_SHA256,"compiler_sha256":m.COMPILER_SHA256},sort_keys=True,separators=(",",":")).encode()+b"\n"
    before=build_profiles()
    with tempfile.TemporaryDirectory(dir=a.output.parent) as t:
        p=Path(t);pin=p/"manifest.json";pin.write_bytes(manifest);image_path=p/m.IMAGE_NAME;image_path.write_bytes(image)
        source=assemble_program(old);selected=("f112","f113")
        def apply(subject,functions):
            return materialize_core_terminals(subject,functions=functions,manifest=pin,manifest_sha256=sha(manifest))
        # Actual real API invocation, not fake host compacting.
        result,receipt=apply(source,selected)
        need(isinstance(result,VerifiedProgram) and render_assembly(result).encode()==new,"exact compact source byte equality")
        need(receipt["input_blocks"]==44 and receipt["result_blocks"]==32 and receipt["edges"]==50,"native dense graph identity")
        need(receipt["input_frame_sha256"]=="39321708ac573ad93687208aae9f5321384225345817f16a20f4e1c0db699085" and receipt["result_frame_sha256"]=="2a4c3424f76539febb766e20a46fb0a0314881405603d3066c6b55360a5cbf70","exact prior native output bytes")
        actual=[]
        for name,text in subjects():
            program=assemble_program(text);functions=tuple(f["name"] for f in program.as_dict()["functions"])
            optimized,rr=apply(program,functions);rows=[]
            for f in functions:
                for seed in range(8):
                    left=vm_subject(program,f,seed);right=vm_subject(optimized,f,seed)
                    need(left==right,("semantic mismatch",name,f,seed))
                    rows.append({"function":f,"seed":seed,"status":list(left[0]),"root_sha256":[sha(x) for x in left[1]]})
            actual.append({"graph":name,"receipt":rr,"before_after":rows})
        rejected=[]
        def refusal(name,fn,expected):
            try:fn()
            except (ValueError,OSError,TypeError) as e:
                need(expected in str(e),("unexpected refusal",name,str(e)))
                rejected.append({"case":name,"reason":str(e)})
            else:raise ValueError(("expected refusal",name))
        # Before native selection, invalid manifest/source/image/selection
        # cannot reach the mapped entry. The counter is a negative test only.
        with patch.object(m,"_invoke",side_effect=AssertionError("invalid pin entered native")) as never:
            refusal("wrong-pin",lambda:materialize_core_terminals(source,functions=selected,manifest=pin,manifest_sha256="0"*64),"manifest SHA256 differs")
            refusal("missing-pin",lambda:materialize_core_terminals(source,functions=selected,manifest=pin,manifest_sha256=None),"SHA256 required")
            bad=manifest.replace(m.IMAGE_NAME.encode(),b"other.bin");pin.write_bytes(bad)
            refusal("wrong-image-path",lambda:materialize_core_terminals(source,functions=selected,manifest=pin,manifest_sha256=sha(bad)),"qualified tuple differs")
            bad=manifest.replace(m.IMAGE_SHA256.encode(),b"0"*64);pin.write_bytes(bad)
            refusal("self-consistent-forged-image-pinned",lambda:materialize_core_terminals(source,functions=selected,manifest=pin,manifest_sha256=sha(bad)),"qualified tuple differs")
            duplicate=manifest.rstrip()[:-1]+b',"schema":"'+m.SCHEMA.encode()+b'"}\n';pin.write_bytes(duplicate)
            refusal("duplicate-manifest-field",lambda:materialize_core_terminals(source,functions=selected,manifest=pin,manifest_sha256=sha(duplicate)),"duplicate")
            pin.write_bytes(manifest)
            image_path.write_bytes(image[:-1]+bytes([image[-1]^1]))
            refusal("same-pin-changed-image",lambda:apply(source,selected),"executable differs");image_path.write_bytes(image)
            image_path.unlink()
            refusal("missing-image",lambda:apply(source,selected),"No such file");image_path.write_bytes(image)
            fake=p/"fake.hepta";fake.write_bytes(m.SOURCE.read_bytes()+b"\n")
            with patch.object(m,"SOURCE",fake):refusal("changed-package-source",lambda:apply(source,selected),"source differs")
            refusal("missing-selected-function",lambda:apply(source,("f127",)),"missing function")
            refusal("duplicate-selected-function",lambda:apply(source,("f112","f112")),"distinct")
            refusal("mutable-selection",lambda:apply(source,["f112"]),"distinct")
            refusal("empty-selection",lambda:apply(source,()),"distinct")
            refusal("invalid-typed-core",lambda:apply(VerifiedProgram(b"{}"),selected),"")
            refusal("too-many-blocks",lambda:apply(source,tuple("f"+str(i) for i in range(126))),"distinct")
            refusal("block-cap",lambda:apply(source,tuple("f"+str(i) for i in range(64))),"block cap")
            need(never.call_count==0,"invalid selection entered native")
        # Selected native refusal and mismatched actual output must not be
        # replaced by independent reference; simulate failures explicitly.
        with patch.object(m,"_invoke",return_value=(m.INVALID,b"",b"")),patch.object(m,"oracle",side_effect=AssertionError("refusal fallback")):
            refusal("native-refusal-no-fallback",lambda:apply(source,selected),"native refusal")
        with patch.object(m,"_invoke",return_value=(1,b"x",b"")):
            refusal("native-output-mismatch-no-fallback",lambda:apply(source,selected),"readback differs")
        again,again_receipt=apply(source,selected)
        need(again.canonical_bytes==result.canonical_bytes and again_receipt==receipt,"fresh exact same-pin replay")
    need(build_profiles()==before,"ordinary backend profiles unchanged")
    need(verify_core(source).canonical_bytes==source.canonical_bytes and render_assembly(source).encode()==old,"ordinary verify untouched")
    report={"status":"SCOPED_NATIVE_TERMINAL_MATERIALIZER_API_PASS","package_source_sha256":sha(m.SOURCE.read_bytes()),
            "api_module":str(Path(m.__file__).name),"actual":receipt,"same_pin_replay":again_receipt,"diverse":actual,
            "negative_controls":rejected,"before_after_VM_calls":sum(len(x["before_after"])*2 for x in actual),
            "native_positive_calls":len(actual)+2,"ordinary_build_profiles_unchanged":True,"ordinary_Core_verification_unchanged":True,
            "default_changed":False,"runtime_authority":False}
    a.output.write_text(json.dumps(report,indent=2,sort_keys=True)+"\n")
if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    for k in ("package-root","prior","overcap","compact","output"):p.add_argument("--"+k,type=Path,required=True)
    main(p.parse_args())
