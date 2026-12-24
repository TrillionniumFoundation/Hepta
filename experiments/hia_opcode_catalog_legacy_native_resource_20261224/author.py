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
CATALOGS={
    1 : (18594,"2d3ced5c22eb9cd308b3772cc2592f7e6d573fd3943df4f4521301d9792b8d4e"),
    2 : (19428,"d62520550ce22dcbe0c1d2af070a5434ee187662d53f8bf83ed960a9e580e252"),
    3 : (19890,"13f5a849e1ac663c377142b4a4c48fbac9ca7667e2e4618c1fc3ec3066a27319"),
    4 : (20329,"548994dc7ca792af1c41958cc5cfc3917dbac6f5baff0f533f505dd3e4c8b140"),
    5 : (20860,"82cb79dc7d05c7151c5226a4055319a739d7d9775935ee0aaac93357bc82af78"),
    6 : (21479,"011f6f418093021c415c6f4823bf807d2bd60540df9cdde5e2cb66d528fd3228"),
    7 : (23750,"444b9f7f00fb016cd246bcbce06cc3f9f9f6bef4fa384ab16a55dc9bcba9b07f"),
}
EXPORTS=("opcode_catalog_byte_length","opcode_catalog_word_count","opcode_catalog_word")
def sha(raw):return sha256(raw).hexdigest()
def need(v,msg):
    if not v:raise ValueError(msg)

def catalog(root,version):
    from hepta.hia_opcodes import opcode_catalog
    from hepta.cli import output_json
    schema=f"hepta.hia.program.v{version}"
    output=StringIO()
    with redirect_stdout(output):output_json(opcode_catalog(schema))
    raw=output.getvalue().encode("utf-8");size,identity=CATALOGS[version]
    need(len(raw)==size and sha(raw)==identity,"frozen catalog author's original CLI byte identity differs")
    from hepta.cli import _reference_hia_main
    from contextlib import redirect_stderr
    actual,stderr=StringIO(),StringIO()
    with redirect_stdout(actual),redirect_stderr(stderr):
        rc=_reference_hia_main(["catalog","--schema",schema])
    need(rc==0 and stderr.getvalue()=="" and actual.getvalue().encode("utf-8")==raw,
         "actual original CLI output differs from pretty author output")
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
    return {"schema":"hepta.audit.opcode-catalog-legacy-resource-pins.v1","chunk_bound_bytes":CHUNK,
            "catalogs":[{"version":v,"bytes":n,"sha256":h} for v,(n,h) in CATALOGS.items()],
            "chunks":rows,"exports":list(EXPORTS),"core_schema":"hepta.hia.program.v8",
            "catalog_metadata_not_admission_authority":True,"source_reference":"exact original reference CLI output and independent opcode_catalog/output_json byte equality"},files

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
