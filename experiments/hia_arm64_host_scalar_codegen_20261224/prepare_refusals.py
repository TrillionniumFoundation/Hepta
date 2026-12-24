"""Three unchanged existing malformed finite helper fixture inputs."""
if not __debug__:
    raise SystemExit("qualification requires active assertions")

from pathlib import Path
import argparse,hashlib,json,struct,sys
from codegen_custody import argument,enter_source,verify_checkout,owner_guard
sha=lambda b:hashlib.sha256(b).hexdigest()
def main():
    a=argparse.ArgumentParser();a.add_argument("checkout",type=Path);a.add_argument("output",type=Path);argument(a);n=a.parse_args();r=n.checkout.resolve();identity=enter_source(r,n.source_profile)
    from hepta.hia_json_decode_native import arena_sizes
    from hepta.hia_arm64_scalar_packet_native import CORE_MAX_NODES,CORE_MAX_DEPTH,MAX_PACKET_BYTES
    from tests.test_hia_arm64_scalar_lowering_native import refusal_packets
    from tests.test_hia_arm64_object_container_native import packet,TARGETS,MAGIC
    raw=b'{"schema":"x","schema":"y"}';ws,key=arena_sizes(len(raw),CORE_MAX_NODES,CORE_MAX_DEPTH)
    lower=dict(refusal_packets())["word-0-"+str(int.from_bytes(b"HIALOW01","little")^(1<<63))]
    c=bytearray(packet(TARGETS[1],b"normal_symbol",bytes.fromhex("c0035fd6")));struct.pack_into("<Q",c,0,MAGIC^(1<<63))
    n.output.mkdir(exist_ok=False);rows=[]
    for name,role,b,cap,w,fill,out,wanted,unchanged in (
        ("duplicate-json","arm64_scalar_packet",raw,max(MAX_PACKET_BYTES,key),ws,0,0,0xfffffffc,False),
        ("lowerer-bad-magic","arm64_scalar_lowering",lower,2480,8,0x5a,0xa5,0xfffffffd,True),
        ("container-bad-magic","arm64_object_container",bytes(c),4104,8,0x5a,0xa5,0xfffffffd,True)):
        (n.output/(name+".bin")).write_bytes(b);rows.append({"name":name,"role":role,"input_sha256":sha(b),"input_bytes":len(b),"output_capacity":cap,"workspace_bytes":w,"workspace_fill":fill,"output_fill":out,"expected_status":wanted,"original_contract_no_write":unchanged})
    owner_guard();assert verify_checkout(r,n.source_profile)==identity
    (n.output/"manifest.json").write_text(json.dumps(rows,indent=2,sort_keys=True)+"\n");assert sha((n.output/"manifest.json").read_bytes())=="b07c7c2df6742551a0479246dd889cf8dc84bacebec8db0b040bcd1bfd974c3d";print(sha((n.output/"manifest.json").read_bytes()))
if __name__=="__main__":main()
