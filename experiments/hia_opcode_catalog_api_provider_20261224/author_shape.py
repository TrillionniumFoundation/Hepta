"""Bind original detached opcode_catalog container types and dict insertion order."""
if not __debug__:raise SystemExit("qualification requires active assertions")
from pathlib import Path
from hashlib import sha256
from contextlib import redirect_stdout
from io import StringIO
import argparse,json,sys
HERE=Path(__file__).resolve().parent
OPCODE_SOURCE_SHA="89b65445d62f2b2c1476a8b70bb7dddf432aedba9bc021793c66cdcb5e705a75"
SCHEMA_SOURCE_SHA="5fcd97ac08de8ab618f047a47388e15c543c0ec7ac109cb9666eedae670e067d"
CLI_SOURCE_SHA="a70a50be07e913a4ce46bcd4cbcb7b4100141cf330fb7f39a6ff0788257ad3e8"
def sha(raw):return sha256(raw).hexdigest()
def shape(obj,path=()):
    rows=[]
    if type(obj) is dict:
        assert all(type(k)is str for k in obj)
        rows.append({"path":list(path),"kind":"dict","keys":list(obj)})
        for k,v in obj.items():rows.extend(shape(v,(*path,k)))
    elif type(obj) in (tuple,list):
        rows.append({"path":list(path),"kind":"tuple" if type(obj)is tuple else "list","length":len(obj)})
        for i,v in enumerate(obj):rows.extend(shape(v,(*path,i)))
    else:assert type(obj) in (str,int,bool,float,type(None))
    return rows
def generate(root):
    for name,h in (("hia_opcodes",OPCODE_SOURCE_SHA),("hia_schema",SCHEMA_SOURCE_SHA),("cli",CLI_SOURCE_SHA)):
        assert sha((root/"hepta"/(name+".py")).read_bytes())==h
    sys.path.insert(0,str(root))
    from hepta.hia_opcodes import opcode_catalog
    from hepta.hia_schema import PRIMITIVE_PROFILES,LATEST_CORE_SCHEMA
    from hepta.cli import output_json
    assert list(PRIMITIVE_PROFILES)==[f"hepta.hia.program.v{i}" for i in range(1,10)] and LATEST_CORE_SCHEMA=="hepta.hia.program.v9"
    rows=[]
    for v,schema in enumerate(PRIMITIVE_PROFILES,1):
        obj=opcode_catalog(schema);out=StringIO()
        with redirect_stdout(out):output_json(obj)
        raw=out.getvalue().encode("utf-8")
        rows.append({"version":v,"schema":schema,"catalog_bytes":len(raw),"catalog_sha256":sha(raw),"containers":shape(obj)})
    assert shape(opcode_catalog())==rows[-1]["containers"]
    return {"schema":"hepta.audit.original-catalog-api-container-shape.v1","opcode_source_sha256":OPCODE_SOURCE_SHA,
            "schema_source_sha256":SCHEMA_SOURCE_SHA,"cli_source_sha256":CLI_SOURCE_SHA,"default_version":9,"versions":rows}
def main():
    a=argparse.ArgumentParser();a.add_argument("--source-root",type=Path,required=True);a.add_argument("--check",action="store_true");n=a.parse_args()
    data=(json.dumps(generate(n.source_root.resolve(strict=True)),sort_keys=True,separators=(",",":"))+"\n").encode();p=HERE/"shape.json"
    if n.check:assert p.read_bytes()==data
    else:
        with p.open("xb") as stream:stream.write(data)
    print(json.dumps({"shape_sha256":sha(data),"shape_bytes":len(data)},sort_keys=True))
if __name__=="__main__":main()
