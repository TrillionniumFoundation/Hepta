"""Exact HCL2 v8→v9 version-only self-emission packet preparation."""
from pathlib import Path
import argparse,hashlib,json,struct
from hepta.hia_agent_assembly import assemble_program,render_assembly
from hepta.hia_program_native import emit_program_machine
from hepta.hia_core_loan_module_object_native import module_packet,typed_symbol
MAGIC=int.from_bytes(b"HIACOLN2","little");LIMIT=1<<20
SOURCES=(
 ("producer","core_loan_module_v9_object_layout_fixed.hepta","2fb24395bf7442e300dcc69ac8722e4d358898d67437badac7bff8b5bd75c448"),
 ("linker","core_loan_module_v9_linker.hepta","5d04e8f67ea784dae5d667aec920a3a8f71d5faa5de3a0087927faf27d41c427"))
def sha(x):return hashlib.sha256(x).hexdigest()
def require(x,msg):
    if not x:raise RuntimeError(msg)
def counts(functions):
    bs=[b for f in functions for b in f["blocks"]]
    return {"functions":len(functions),"blocks":len(bs),"ops":sum(len(b["ops"]) for b in bs),"calls":sum(o["op"]=="call" for b in bs for o in b["ops"])}
def check_packet(packet,module,source):
    magic,version,nm,ni,ne,ns,z0,z1=struct.unpack_from("<8Q",packet)
    require((magic,version,ni,ne,ns,z0,z1)==(MAGIC,2,0,1,len(source),0,0),"exact HCL2 closed owner header")
    require(packet[64:64+nm]==module.encode("ascii"),"exact module name")
    n,m=struct.unpack_from("<2Q",packet,64+nm);start=64+nm+16
    require((n,m)==(2,2) and packet[start:start+4]==b"f0f0" and packet[start+4:]==source and len(packet)<=LIMIT,"exact one export and full source suffix")
def prepare(source_dir,out):
    rows=[];out.mkdir(exist_ok=False,parents=True)
    for label,name,expected in SOURCES:
        raw=(source_dir/name).read_bytes();require(sha(raw)==expected,"exact parent frozen source")
        old=assemble_program(raw);doc=old.as_dict();require(doc["schema"]=="hepta.hia.program.v8","explicit v8 source owner")
        newdoc={**doc,"schema":"hepta.hia.program.v9"};converted=render_assembly(newdoc).encode();new=assemble_program(converted)
        require(new.as_dict()==newdoc and new.as_dict()["functions"]==doc["functions"],"version-only exact Core body admission")
        maximum=max(len(f["blocks"]) for f in doc["functions"]);co=counts(doc["functions"]);ssa=max(sum(len(b["params"])+sum(len(o["out"]) for o in b["ops"]) for b in f["blocks"]) for f in doc["functions"])
        require(co["functions"]<=128 and co["blocks"]<=1536 and co["ops"]<=8192 and maximum<=256 and ssa<=2048,"unchanged native owner bounds")
        entry=next(f for f in doc["functions"] if f["name"]=="f0")
        require([p["type"] for p in entry["params"]]==["readbuf","mutbuf","mutbuf"] and entry["returns"]==["u32"] and entry["effects"]==["read","write","trap"],"checked byte owner entry")
        manifest=(("f0",LIMIT),);old_image=emit_program_machine(old,foreign_buffer_exports=manifest);new_image=emit_program_machine(new,foreign_buffer_exports=manifest)
        require(old_image.object_bytes==new_image.object_bytes and old_image.text_bytes==new_image.text_bytes,"schema adaptation exact existing Direct machine bytes")
        packet_old=module_packet(doc["module"],converted,(),(("f0","f0"),));packet=struct.pack("<QQ",MAGIC,2)+packet_old[16:];check_packet(packet,doc["module"],converted)
        entry_symbol=typed_symbol(doc["module"],"f0",[6,7,7],3,14).replace(b".hia_core_loan_v1.",b".hia_core_loan_v2.",1).decode("ascii")
        (out/(label+".v9.hepta")).write_bytes(converted);(out/(label+".hcl2.packet")).write_bytes(packet)
        rows.append({"role":label,"original_source_sha256":sha(raw),"original_core_sha256":old.sha256,"version_only_new_source_sha256":sha(converted),"version_only_new_core_sha256":new.sha256,
                     "same_exact_functions":co["functions"],"counts":co,"max_function_blocks":maximum,"max_ssa":ssa,"exact_direct_object_sha256":old_image.sha256,
                     "packet_sha256":sha(packet),"packet_bytes":len(packet),"typed_entry":entry_symbol})
    manifest={"schema":"hepta.hia.experimental.hcl2-self-emission-source-preflight.v1","authority":"DENY_ALL","roles":rows,"native_hcl2_producer_executed":False,"native_hcl2_successor_executed":False,"scope":"schema-only exact function preservation, old/new hosted Direct byte equality and exact packet prep; native selfhost/cold not yet qualified"}
    (out/"manifest.json").write_text(json.dumps(manifest,sort_keys=True,indent=2)+"\n");return manifest
def main():
    ap=argparse.ArgumentParser(description=__doc__);ap.add_argument("--source-dir",type=Path,required=True);ap.add_argument("--output",type=Path,required=True);a=ap.parse_args()
    print(json.dumps(prepare(a.source_dir.resolve(),a.output.resolve()),sort_keys=True,indent=2))
if __name__=="__main__":main()
