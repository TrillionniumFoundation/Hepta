"""Actual comparison of explicit native-backed methods to original Python API."""
if not __debug__:
    raise SystemExit("qualification requires active assertions")
from pathlib import Path
import argparse,json,sys,tempfile
from hashlib import sha256
HERE=Path(__file__).resolve().parent;sys.path.insert(0,str(HERE))
from provider import NativeSchemaMetadata,SchemaMetadataRejected

def outcome(fn,*args):
    try:
        value=fn(*args)
        return ("value",type(value),value)
    except (KeyError,TypeError,ValueError) as exc:
        return ("exception",type(exc),exc.args)
def check_equal(native,original,arguments,counts,key):
    expected=outcome(original,*arguments)
    actual=outcome(native,*arguments)
    if actual!=expected:raise AssertionError((key,arguments,expected,actual))
    counts[key]+=1
def main(root,object_path,linked_path):
    root=root.resolve(strict=True);sys.path.insert(0,str(root))
    from hepta import hia_schema as original
    schemas=[*original.PRIMITIVE_PROFILES,*original.COMPOSITE_PROFILES]
    features=list(original._FEATURE_ORDER)
    bad_s=["", "v9", "hepta.hia.program.v0","hepta.hia.program.v10","hepta.hia.program.V9",
           "hepta.hia.program.v9\0"," hepta.hia.program.v9","hepta.hia.program.v9 ","hepta.hia.composite.v0",
           "hepta.hia.composite.v5","hepta.hia.program.v９","hepta.hia.program.v9☃","x"*25,
           None,True,False,0,2.5,complex(1,2),b"hepta.hia.program.v9",bytearray(b"x"),[],{},set(),(),
           ("x",),([1],),frozenset(),range(2)]
    bad_f=["", "unknown", "Bulk_memory","bulk_memory\0","bulk_memory ","byte_swapX","fixed-width-byte-memory","数据",
           "x"*25,None,True,False,0,2.5,complex(1,2),b"bulk_memory",bytearray(b"x"),[],{},set(),(),
           ("x",),([1],),frozenset(),range(2)]
    counts={"profile_for_schema":0,"composite_core_schema":0,"supports_feature":0}
    default_before=sha256((root/"hepta/hia_schema.py").read_bytes()).hexdigest()
    with NativeSchemaMetadata(root,object_path,linked_path) as provider:
        for schema in schemas+bad_s:
            check_equal(provider.profile_for_schema,original.profile_for_schema,[schema],counts,"profile_for_schema")
            check_equal(provider.composite_core_schema,original.composite_core_schema,[schema],counts,"composite_core_schema")
            for feature in features+bad_f:
                check_equal(provider.supports_feature,original.supports_feature,[schema,feature],counts,"supports_feature")
        # Distinct unsupported user-defined dispatch objects: refuse rather
        # than invoke custom hash/equality hooks or claim a Python wildcard API.
        class Hostile:
            def __hash__(self): raise AssertionError("custom hash invoked")
            def __eq__(self,other): raise AssertionError("custom equality invoked")
        x=Hostile()
        try:provider.profile_for_schema(x)
        except TypeError:pass
        else:raise AssertionError("custom object admitted")
    try:provider.profile_for_schema(schemas[0])
    except SchemaMetadataRejected:pass
    else:raise AssertionError("closed provider reused")
    with tempfile.TemporaryDirectory() as temp:
        p=Path(temp)
        for bad,filename in ((object_path,"bad.o"),(linked_path,"bad.so")):
            content=bytearray(bad.read_bytes());content[-1]^=1;f=p/filename;f.write_bytes(content)
            try:NativeSchemaMetadata(root,f if filename=="bad.o" else object_path,f if filename=="bad.so" else linked_path)
            except SchemaMetadataRejected:pass
            else:raise AssertionError("mutated artifact admitted")
    assert sha256((root/"hepta/hia_schema.py").read_bytes()).hexdigest()==default_before
    print(json.dumps({"actual_api_comparisons":counts,"total_actual_API_comparisons":sum(counts.values()),
                      "legal_schema_count":len(schemas),"legal_feature_count":len(features),
                      "malformed_schema_count":len(bad_s),"malformed_feature_count":len(bad_f),
                      "KeyError_and_TypeError_args_exact":True,"actual_custom_dispatch_refused_before_hash_or_equality":True,
                      "closed_provider_refused":True,"two_mutated_artifact_controls_refused":True,
                      "original_module_unchanged":True,"default_route_changed":False,"production_authority":False},sort_keys=True))
if __name__=="__main__":
    a=argparse.ArgumentParser();a.add_argument("--source-root",type=Path,required=True)
    a.add_argument("--object",type=Path,required=True);a.add_argument("--linked",type=Path,required=True)
    n=a.parse_args();main(n.source_root,n.object,n.linked)
