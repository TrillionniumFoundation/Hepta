"""Actual package decode_positions API under exact explicit B3 projection scope."""
if not __debug__:raise SystemExit("qualification requires active assertions")
from pathlib import Path
from collections import Counter
from contextvars import copy_context
from hashlib import sha256
from unittest.mock import patch
import argparse,ast,io,importlib.util,json,os,random,struct,subprocess,sys,unittest
H=Path(__file__).resolve().parent
MASK=(1<<64)-1
def sha(b):return sha256(b).hexdigest()
def req(x,m):
    if not x:raise ValueError(m)
def wire(x):return json.dumps(x,sort_keys=True,separators=(",",":"),ensure_ascii=True).encode()
def load(p,n):
    spec=importlib.util.spec_from_file_location(n,p);m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m);return m
def observe(a):
    root=a.source_root.resolve();candidate=a.candidate_root.resolve();out=a.output.resolve();sys.path.insert(0,str(candidate))
    import hepta.hia_assembly_source_positions as pkg
    from hepta.hia_assembly_position_projection import native_position_projection_scope,_SelectedProjection,SOURCE_PIN,LABELS_PIN,IMAGE_PIN
    from hepta.hia_assembly_core_native import NativeAssemblyCoreFrontend
    from hepta.hia_agent_assembly import _parse_assembly_document
    def git(*s):return subprocess.check_output(["git","-C",str(root),*s],timeout=15).decode().strip()
    req(git("rev-parse","HEAD")=="5eeb378bf008d70921eef9cae3702146a9a755a6" and git("rev-parse","HEAD^{tree}")=="ac8903994ea8e0fb5646b56dea26416c9cecf88b","exact reference source")
    path=root/"hepta/hia_assembly_source_positions.py"
    req(sha(path.read_bytes())=="2478ec226eab60db26ca5b1d0544b3fa2fa2e06220d3bac3be4c465895339b10","exact independent reference")
    orig=load(path,"exact_original_position_module")
    # Original implementation body retained byte-for-byte except explicit
    # dispatch added between docstring and original type guard.
    current=Path(pkg.__file__).read_text();reference=path.read_text()
    route="    selected = _POSITION_PROJECTION.get()\n    if selected is not None:\n        return selected.decode_positions(raw, records)\n"
    extra="from contextvars import ContextVar\n"
    ctx="# Explicit local opt-in only; ordinary calls keep the original implementation.\n_POSITION_PROJECTION = ContextVar('hia_assembly_position_projection', default=None)\n"
    req(current.replace(route,"",1).replace(extra,"",1).replace(ctx,"",1)==reference,"ordinary package owner bytes unchanged")
    manifest=a.manifest.resolve();manifest_raw=manifest.read_bytes();pin=sha(manifest_raw);req(pin==a.manifest_sha256,"exact supplied manifest identity")
    producer=a.producer.resolve();report=producer.with_name("report.json").read_bytes();image=producer.read_bytes()
    req(sha(report)=="9b4e0f45d398458929a28f126f9602ab93ed009515c7e36298c13a8c1f1a7f5b" and sha(image)=="1c7f14326a0bd41e473006ed25d7b102e91e2bafdcb5117082e307291226d61b","exact original actual B3 producer")
    counts=Counter();cases=[];producers=[];controls=[];actual_calls=Counter()
    def outcome(fn,raw,records):
        try:return ["ok",fn(raw,records)]
        except ValueError as err:return ["error",str(err)]
    def differential(raw,records):
        actual=outcome(pkg.decode_positions,raw,records)
        expected=outcome(orig.decode_positions,raw,records)
        req(actual==expected,("exact original package semantics",actual,expected))
        counts["package_calls"]+=1;counts["accepted" if actual[0]=="ok" else "refused"]+=1
        if type(records) is bytes:counts["attempted_record_rows"]+=len(records)//128
        if type(raw) is bytes and type(records) is bytes:cases.append({"source_sha256":sha(raw),"records_sha256":sha(records),"result_sha256":sha(wire(actual)),"outcome":actual[0]})
        if actual[0]=="error":raise ValueError(actual[1])
        return actual[1]
    def probe(raw,records):
        try:differential(raw,records)
        except ValueError:pass
    fixture=root/"tests/test_hia_assembly_source_positions.py"
    req(sha(fixture.read_bytes())=="750bf4e3493c7de6fcb8a58a2d2c99a752d2bc216e8fabe01cf3cbb1c63cb484","exact original fixture")
    m=load(fixture,"exact_position_protocol_fixture")
    # Actual default untouched. An original host coordinate probe is entered
    # unselected, and never entered in the actual selected package calls below.
    with patch.object(pkg,"_coordinates",wraps=pkg._coordinates) as orig_coord:
        req(pkg.decode_positions(b'x',b'')==[] and orig_coord.call_count==1,"actual default uses original host owner")
    req(pkg._POSITION_PROJECTION.get() is None,"no default selection")
    actual_call=_SelectedProjection._call
    def trace(self,name,*args):
        result=actual_call(self,name,*args);actual_calls[name]+=1;return result
    def forbidden(*_):raise AssertionError("selected package entered original host coordinate/validation path")
    with patch.object(_SelectedProjection,"_call",trace),patch.object(pkg,"_coordinates",forbidden):
        with native_position_projection_scope(manifest,pin):
            owner=pkg._POSITION_PROJECTION.get();req(owner is not None,"actual explicit selected owner")
            m.decode_positions=differential
            suite=unittest.defaultTestLoader.loadTestsFromTestCase(m.AssemblySourcePositionsTests)
            sink=io.StringIO();res=unittest.TextTestRunner(stream=sink,verbosity=2).run(suite)
            (out/"fixture.log").write_text(sink.getvalue());req(res.wasSuccessful() and not res.skipped,"exact original fixture selected package API")
            # All original path/kind/flag combinations plus large/unrecognized
            # full words, one independent original call only after native result.
            raw=b'f b "x"'
            for path_code in list(range(1,28))+[1<<32,MASK]:
                kind,_,required=orig._PATHS.get(path_code,(0,None,()))
                for flag in (0,1,2,3,4,MASK):
                    for observed_kind in (kind,kind+1,MASK):
                        val=None if flag in (1,3) else (5,6)
                        rec=m.record(observed_kind,path_code,span=(5,6),value=val,fn=(MASK-1,0,1) if "fn" in required else None,block=(MASK-2,2,3) if "block" in required else None,op=MASK-3 if "op" in required else MASK,item=MASK-4,flags=flag)
                        probe(raw,rec)
            baseline=m.record(8,14,span=(5,6),value=(5,6),fn=(1,0,1),block=(2,2,3),op=3,item=4,flags=0)
            for i in range(16):
                for v in (0,1,2,4,7,8,1<<32,1<<63,MASK):probe(raw,m.changed(baseline,i,v))
            rng=random.Random(20261224)
            for i in range(64):
                x,y=rng.sample(range(16),2);probe(raw,m.changed(m.changed(baseline,x,MASK),y,1<<63))
            for content in (b"",b"\\\\ud800",b"\\\\udfff",b"\\\\ud800\\\\udc00",b"\\\\ud800x",b"\\\\udc00\\\\ud800",b'\\\\uD83D\\\\uDE00',b"\\\\u0x00",b"\\\\u",b"\\\\\\\\",b'\\\\\"',b"\\x01","é😀水".encode(),b"\\xef\\xbb\\xbf"):
                raw=b'f "'+content+b'"';probe(raw,m.record(11,24,span=(3,len(raw)-1),value=(3,len(raw)-1),fn=(0,0,1),flags=2))
            for raw in (b"",bytes(range(32)),b"\\r\\n\\r",b"\\xef\\xbb\\xbf","αé水😀𐀀\\u2028β".encode(),b"\\xff",b"\\xc0\\xaf",b"\\xe2\\x82",b"\\xed\\xa0\\x80"):
                probe(raw,b"")
            def fixture_source(name,expected_sha):
                p=root/"tests"/name;raw=p.read_bytes();req(sha(raw)==expected_sha,"exact original fixture literal")
                node,=[x for x in ast.parse(raw).body if isinstance(x,ast.Assign) and any(isinstance(y,ast.Name) and y.id=="SOURCE" for y in x.targets)]
                return ast.literal_eval(node.value)
            V1=fixture_source("test_hia_agent_assembly.py","c1b25873d311ee4367ccc2462817571b4c25a542c39c85184f665a099693a226")
            V2=fixture_source("test_hia_assembly_v2.py","208d7538cc6d5673dd8bd637e280b640190584a6a01e09c884610876335bd509")
            from tests.test_hia_source_map import (SOURCE as MAPPED,structural_refusal_sources,loan_refusal_sources,duplicate_function_source,returned_loan_span_sources,returned_loan_refusal_sources)
            frontend=NativeAssemblyCoreFrontend(image,sha(image))
            corpus=[V1.encode(),V2.encode(),MAPPED.replace("\\n","\\r\\n").encode()]+[x["source"] for x in returned_loan_span_sources()]
            for version in (1,2):
                corpus += [x["source"] for x in structural_refusal_sources(version)]
                corpus += [x["source"] for x in loan_refusal_sources(version)]
                corpus += [duplicate_function_source(version,invalid_type=invalid)[0] for invalid in (False,True)]
            corpus += [x["source"] for x in returned_loan_refusal_sources() if x["phase"]=="core_verification"]
            for raw in corpus:
                core,records=frontend.render_with_positions(raw)
                result=differential(raw,records);expected=[];_parse_assembly_document(raw,locations=expected)
                req(result==expected,"actual package native record output equals original source map")
                producers.append({"source_sha256":sha(raw),"actual_record_sha256":sha(records),"records":len(records)//128,"original_positions_sha256":sha(wire(result)),"native_core_sha256":sha(core)})
            req(producer.read_bytes()==image,"same historical frontend image")
            saved=copy_context();req(owner._active,"scope active")
            with native_position_projection_scope(manifest,pin):
                req(pkg._POSITION_PROJECTION.get() is not owner,"nested exact independent scope")
                req(pkg.decode_positions(b'x',b'')==[],"nested actual package route")
            req(pkg._POSITION_PROJECTION.get() is owner,"outer selected scope restored")
            try:
                with native_position_projection_scope(manifest,"0"*64):raise AssertionError("invalid selection entered")
            except ValueError:controls.append("nested_invalid_pin_refused")
            else:raise AssertionError("invalid selected pin fallback")
            req(pkg._POSITION_PROJECTION.get() is owner,"outer scope retained after denied nested selection")
        req(pkg._POSITION_PROJECTION.get() is None,"unselected after explicit scope")
        try:saved.run(pkg.decode_positions,b'x',b'')
        except ValueError as e:req("expired" in str(e),"copied expired scope refuses");controls.append("expired_context_refused")
        else:raise AssertionError("expired selected scope fallback")
    req(pkg.decode_positions(b'x',b'')==[],"default restored")
    # Actual invalid manifest/image/source resource controls; no selected
    # invalid pin can enter body. No modification to original package files.
    test=out/"manifest-controls";test.mkdir();name=test/"manifest.json";img=test/"position-projection.so"
    original_img=(manifest.parent/"position-projection.so").read_bytes()
    def denied(label,raw,digest=None,alter_image=None):
        name.write_bytes(raw);img.write_bytes(original_img if alter_image is None else alter_image)
        try:
            with native_position_projection_scope(name,digest or sha(raw)):
                raise AssertionError("invalid selected pin entered "+label)
        except (ValueError,OSError):controls.append(label)
        else:raise AssertionError("invalid selected pin did not refuse "+label)
        req(pkg._POSITION_PROJECTION.get() is None,"invalid pin did not install implicit selection")
    denied("wrong_manifest_digest",manifest_raw,"0"*64)
    denied("mutated_image_bytes",manifest_raw,alter_image=original_img[:-1]+bytes([original_img[-1]^1]))
    for key,val in (("source_sha256","0"*64),("labels_sha256","0"*64),("compiler_sha256","0"*64),("image_sha256","0"*64),("image_name","../position-projection.so"),("profile","other")):
        v=json.loads(manifest_raw);v[key]=val;denied("wrong_"+key,wire(v))
    denied("duplicate_manifest_key",manifest_raw.replace(b"{",b'{"schema":"fake",',1))
    # Resource mismatch uses actual read of a private alternate file; only
    # the resource resolver is scoped for this negative test.
    from hepta import hia_assembly_position_projection as projection_module
    original_resolver=projection_module._package_resource
    for suffix in ("assembly_position_record.hepta","assembly_position_record_labels.json"):
        bad=test/suffix;bad.write_bytes(b"modified resource")
        def resolver(name):
            return bad if name.endswith(suffix) else original_resolver(name)
        with patch.object(projection_module,"_package_resource",resolver):
            denied("changed_package_"+suffix,manifest_raw)
    # A manifest/image replaced after selection cannot change the sealed code.
    name.write_bytes(manifest_raw);img.write_bytes(original_img)
    with native_position_projection_scope(name,sha(manifest_raw)):
        name.write_bytes(b'{}');img.write_bytes(b'changed')
        req(pkg.decode_positions(b'x',b'')==[],"active scope immutable captured image")
    controls.append("captured_scope_immutable")
    try:
        with native_position_projection_scope(name,sha(manifest_raw)):raise AssertionError("mutated manifest entered")
    except ValueError:controls.append("mutated_manifest_next_scope_refused")
    else:raise AssertionError("mutated manifest next scope accepted")
    req(pkg._POSITION_PROJECTION.get() is None and pkg.decode_positions(b'x',b'')==[],"final ordinary default")
    report={"schema":"hepta.audit.explicit-package-position-projection.v1","historical_B3_actual_image_sha256":IMAGE_PIN,"manifest_sha256":pin,"package_source_sha256":sha(Path(pkg.__file__).read_bytes()),"native_source_sha256":SOURCE_PIN,"labels_sha256":LABELS_PIN,"original_owner_unchanged_unselected":True,"actual_native_calls":dict(actual_calls),"counts":dict(counts),"fixture_tests":res.testsRun,"original_producer_sources":producers,"original_producer_records":sum(x["records"] for x in producers),"case_identities":cases,"controls":controls,"native_semantics_only":True,"host_transport_and_final_materialization":True,"installed":False,"default_changed":False,"production":False}
    (out/"report.json").write_bytes(wire(report));print(json.dumps({k:v for k,v in report.items() if k not in ("case_identities","original_producer_sources")},sort_keys=True))
def main():
    p=argparse.ArgumentParser()
    for n in ("source-root","candidate-root","manifest","producer","output"):p.add_argument("--"+n,required=True,type=Path)
    p.add_argument("--manifest-sha256",required=True);p.add_argument("--child",action="store_true");a=p.parse_args()
    if a.child:return observe(a)
    root=a.source_root.resolve();sys.path.insert(0,str(root));out=a.output.resolve();out.mkdir(exist_ok=False,mode=0o700)
    from tools.hia_selfhost_process_owner import run_owned
    cmd=[sys.executable,"-I","-S","-B",str(Path(__file__).resolve()),"--child","--manifest-sha256",a.manifest_sha256]
    for n in ("source_root","candidate_root","manifest","producer","output"):cmd.extend(["--"+n.replace("_","-"),str(getattr(a,n).resolve())])
    r=run_owned(cmd,cwd=out,env={"PATH":"/usr/bin:/bin","HOME":str(out),"LANG":"C.UTF-8","LC_ALL":"C.UTF-8","TZ":"UTC"},stdout_path=out/"stdout.json",stderr_path=out/"stderr.raw",receipt_path=out/"owner.json",qualification_seconds=20,cleanup_seconds=3)
    req(r["status"]=="OWNED_PROCESS_COMPLETED" and r["returncode"]==0 and r["cleanup"]["complete"],"actual package owner failed")
    print((out/"stdout.json").read_text())
if __name__=="__main__":main()
