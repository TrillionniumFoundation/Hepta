"""Actual complete detached API equivalence including native bytes and Python types/order."""
if not __debug__:raise SystemExit("qualification requires active assertions")
from pathlib import Path
from contextlib import redirect_stdout
from io import StringIO
from hashlib import sha256
import argparse,json,sys,tempfile
HERE=Path(__file__).resolve().parent;sys.path.insert(0,str(HERE))
from provider import NativeOpcodeCatalogProvider,CatalogProviderRejected,shape_restore

def types_and_order(x,y):
    assert type(x)is type(y),(type(x),type(y))
    if type(x)is dict:
        assert list(x)==list(y)
        for k in x:types_and_order(x[k],y[k])
    elif type(x) in (list,tuple):
        assert len(x)==len(y)
        for a,b in zip(x,y):types_and_order(a,b)
    else:assert x==y,(x,y)

def main(n):
    root=n.source_root.resolve(strict=True);sys.path.insert(0,str(root))
    from hepta.hia_opcodes import opcode_catalog,OpcodeRejected
    from hepta.hia_schema import PRIMITIVE_PROFILES,COMPOSITE_PROFILES
    from hepta.cli import output_json
    args=(root,n.schema_source,n.schema_artifacts,n.legacy_source,n.legacy_artifacts,n.current_source,n.current_artifacts)
    schema=list(PRIMITIVE_PROFILES);assert len(schema)==9
    valid=0;invalid=0;profile_rows=[]
    def pretty(obj):
        out=StringIO()
        with redirect_stdout(out):output_json(obj)
        return out.getvalue().encode("utf-8")
    with NativeOpcodeCatalogProvider(*args) as provider:
        for s in schema+[None]:
            actual=provider.opcode_catalog(s);expected=opcode_catalog(s)
            types_and_order(actual,expected)
            assert pretty(actual)==pretty(expected)
            valid+=1;profile_rows.append({"schema":s,"pretty_bytes":len(pretty(actual)),"pretty_sha256":sha256(pretty(actual)).hexdigest(),
                                         "exact_recursive_python_types_values_dict_order":True})
        # No-arg default is also exact; mutate nested containers returned to
        # caller, and independently ask the same catalog again.
        actual=provider.opcode_catalog();expected=opcode_catalog()
        types_and_order(actual,expected);valid+=1
        actual["instructions"][0]["effects"]=("not original",)
        actual["types"].append("not original");actual["authoring"]["example_core"]["functions"].clear()
        detached=provider.opcode_catalog()
        types_and_order(detached,expected);assert pretty(detached)==pretty(expected);valid+=1
        before_loads=provider.actual_native_chunk_loads;before_calls=provider.actual_native_chunk_calls
        bad=[*COMPOSITE_PROFILES,"","v9","hepta.hia.program.v0","hepta.hia.program.v10","hepta.hia.program.V9","hepta.hia.program.v9\0",
             " hepta.hia.program.v9","hepta.hia.program.v9 ","hepta.hia.program.v９","x"*25,
             True,False,0,2.5,complex(1,2),b"hepta.hia.program.v9",bytearray(b"x"),[],{},set(),(),("x",),([1],),frozenset(),range(2)]
        for v in bad:
            try:opcode_catalog(v)
            except (OpcodeRejected,TypeError,KeyError) as ex:expected=(type(ex),ex.args)
            else:raise AssertionError("original unexpectedly accepted")
            try:provider.opcode_catalog(v)
            except (OpcodeRejected,TypeError,KeyError) as ex:actual=(type(ex),ex.args)
            else:raise AssertionError("explicit provider unexpectedly accepted invalid")
            assert actual==expected,(v,actual,expected);invalid+=1
        class Custom:
            def __hash__(self):raise AssertionError("custom hash invoked")
            def __eq__(self,other):raise AssertionError("custom equality invoked")
        try:provider.opcode_catalog(Custom())
        except TypeError:pass
        else:raise AssertionError("custom dispatch admitted")
        assert provider.actual_native_chunk_loads==before_loads and provider.actual_native_chunk_calls==before_calls
        counts={"actual_native_chunk_loads":before_loads,"actual_native_chunk_calls":before_calls}
    try:provider.opcode_catalog()
    except CatalogProviderRejected:pass
    else:raise AssertionError("closed provider accepted")
    # Mutate exactly one linked/object byte in an otherwise unchanged copy of
    # the explicit artifact inventory; the constructor must reject pre-load.
    with tempfile.TemporaryDirectory() as d:
        for fname in ("native.o","resource.so"):
            p=Path(d)/fname;p.mkdir()
            for child in n.legacy_artifacts.iterdir():
                if child.is_dir() and child.name.startswith("catalog-"):
                    if child.name!="catalog-v1-0":(p/child.name).symlink_to(child, target_is_directory=True)
                    else:
                        path=p/child.name;path.mkdir()
                        for name in ("native.o","resource.so"):
                            raw=bytearray((child/name).read_bytes())
                            if name==fname:raw[-1]^=1
                            (path/name).write_bytes(raw)
            try:NativeOpcodeCatalogProvider(root,n.schema_source,n.schema_artifacts,n.legacy_source,p,n.current_source,n.current_artifacts)
            except CatalogProviderRejected:pass
            else:raise AssertionError("mutated artifact admitted")
    # Key-order and container shape cannot silently omit nested rows.
    try:shape_restore({"a":[]},[{"path":[],"kind":"dict","keys":["a"]}])
    except CatalogProviderRejected:pass
    else:raise AssertionError("incomplete host shape admitted")
    print(json.dumps({"actual_valid_API_comparisons":valid,"actual_invalid_domain_comparisons":invalid,
                      "original_default_and_explicit_None_exact":True,"all_nine_schema_rows":profile_rows,
                      "recursive_exact_python_types_and_dict_order":True,"pretty_serialization_exact":True,
                      "fresh_catalog_detached_mutation_isolation":True,"invalid_inputs_no_native_chunk_loads":True,
                      "arbitrary_custom_dispatch_refused":True,"closed_provider_refused":True,
                      "two_mutated_artifact_controls_refused":True,"incomplete_shape_refused":True,
                      **counts,"default_route_changed":False,"production_authority":False},sort_keys=True))
if __name__=="__main__":
    a=argparse.ArgumentParser()
    for n in ("source-root","schema-source","schema-artifacts","legacy-source","legacy-artifacts","current-source","current-artifacts"):
        a.add_argument("--"+n,type=Path,required=True)
    main(a.parse_args())
