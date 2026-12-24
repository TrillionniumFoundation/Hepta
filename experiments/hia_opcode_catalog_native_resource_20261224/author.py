"""Author exact frozen CLI catalog slices using the existing bounded resource author."""
if not __debug__:
    raise SystemExit("qualification requires active assertions")
from pathlib import Path
from hashlib import sha256
from io import StringIO
from contextlib import redirect_stdout
import argparse,json,sys

HERE=Path(__file__).resolve().parent
CHUNK=8192
CATALOGS={8:(23816,"5fb2871ce59856215597b6c873038131c165b82598ec25a78545374aea342437"),
          9:(25575,"42ae385c2ace6422a1d8615f32a4fa1858583288b124bb6b76cbf8326d9a258a")}
EXPORTS=("opcode_catalog_byte_length","opcode_catalog_word_count","opcode_catalog_word")
def sha(raw):return sha256(raw).hexdigest()
def need(v,msg):
    if not v:raise ValueError(msg)

def catalog(root,version):
    from hepta.hia_opcodes import opcode_catalog
    from hepta.cli import output_json
    name=f"docs/hia-opcode-catalog.v{version}.json"
    raw=(root/name).read_bytes();size,identity=CATALOGS[version]
    need(len(raw)==size and sha(raw)==identity,"frozen catalog source identity differs")
    output=StringIO()
    with redirect_stdout(output):output_json(opcode_catalog(f"hepta.hia.program.v{version}"))
    need(output.getvalue().encode("utf-8")==raw,"actual pretty CLI serialization differs")
    return raw

def generate(root):
    sys.path.insert(0,str(root))
    from experiments.hia_selected_plan_native_resource_20261224.generate_segmented_native_resource import source
    rows=[];files={}
    for version,(size,identity) in CATALOGS.items():
        raw=catalog(root,version)
        for index,offset in enumerate(range(0,size,CHUNK)):
            chunk=raw[offset:offset+CHUNK]
            need(0<len(chunk)<=CHUNK,"catalog-specific bounded chunk")
            text,word_count,groups=source(chunk)
            # The unchanged author owns the pure select/branch body shape;
            # this experiment has its own distinct names and exact data.
            text=text.replace(b"selected_plan_native_resource_v1",f"opcode_catalog_v{version}_chunk_{index}".encode()).replace(b"source_plan_",b"opcode_catalog_")
            name=f"chunks/catalog-v{version}-{index}.hepta";files[name]=text
            rows.append({"catalog_version":version,"offset":offset,"chunk_bytes":len(chunk),"chunk_sha256":sha(chunk),
                         "source":name,"source_sha256":sha(text),"word_count":word_count,"groups":groups})
    return {"schema":"hepta.audit.opcode-catalog-resource-pins.v1","chunk_bound_bytes":CHUNK,
            "catalogs":[{"version":v,"bytes":n,"sha256":h} for v,(n,h) in CATALOGS.items()],
            "chunks":rows,"exports":list(EXPORTS),"core_schema":"hepta.hia.program.v8",
            "catalog_metadata_not_admission_authority":True},files

def main():
    a=argparse.ArgumentParser(description=__doc__);a.add_argument("--source-root",type=Path,required=True)
    a.add_argument("--check",action="store_true");n=a.parse_args()
    manifest,files=generate(n.source_root.resolve(strict=True))
    outputs={**files,"pins.json":(json.dumps(manifest,sort_keys=True,indent=2)+"\n").encode()}
    for name,raw in outputs.items():
        path=HERE/name
        if n.check:need(path.read_bytes()==raw,"catalog source/pin drift: "+name)
        else:
            with path.open("xb") as stream:stream.write(raw)
    print(json.dumps({"catalog_count":len(CATALOGS),"chunks":len(files),"pins_sha256":sha(outputs["pins.json"]),"source_checked":n.check},sort_keys=True))
if __name__=="__main__":main()
