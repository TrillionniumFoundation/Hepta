"""Exact eleven repository fixtures and independent original retained hosted byte oracles."""
from pathlib import Path
import argparse,json,hashlib,sys
sha=lambda b:hashlib.sha256(b).hexdigest()
def main():
    a=argparse.ArgumentParser();a.add_argument("checkout",type=Path);a.add_argument("output",type=Path);n=a.parse_args();repo=n.checkout.resolve();sys.path.insert(0,str(repo))
    from tools.qualify_hia_macos_arm64_scalar import fixtures
    from hepta.hia_program import verify_program
    from hepta.hia_json_decode_native import arena_sizes
    from hepta.hia_arm64_scalar_packet_native import CORE_MAX_NODES,CORE_MAX_DEPTH,MAX_PACKET_BYTES
    from hepta.hia_arm64_scalar_lowering_native import scalar_lowering_packet
    from tests.test_hia_arm64_object_container_native import hosted_object
    rows=fixtures();assert len(rows)==11
    n.output.mkdir(exist_ok=False);report=[]
    for row in rows:
        p=verify_program(row["document"]);f=p.as_dict()["functions"][0];raw=p.canonical_bytes;assert row["name"]==f["name"]
        packet=scalar_lowering_packet(f,f["blocks"][0]);ws,key=arena_sizes(len(raw),CORE_MAX_NODES,CORE_MAX_DEPTH)
        folder=n.output/row["name"];folder.mkdir();objects={target:hosted_object(p,target) for target in ("aarch64-linux-android","arm64-apple-macos13")}
        a=objects["aarch64-linux-android"];m=objects["arm64-apple-macos13"];assert a.text_bytes==m.text_bytes and a.frame_bytes==m.frame_bytes
        files={"original.core":raw,"reference.packet":packet,"reference.text":a.text_bytes,"reference.android.o":a.object_bytes,"reference.macos.o":m.object_bytes}
        for k,b in files.items():(folder/k).write_bytes(b)
        report.append({"name":row["name"],"core_sha256":p.sha256,"packet_capacity":max(MAX_PACKET_BYTES,key),"packet_workspace":ws,"frame":a.frame_bytes,"files":{k:{"sha256":sha(b),"bytes":len(b)} for k,b in files.items()}})
    (n.output/"manifest.json").write_text(json.dumps(report,indent=2,sort_keys=True)+"\n");print(json.dumps({"original_fixture_count":len(report),"manifest_sha256":sha((n.output/"manifest.json").read_bytes())},sort_keys=True))
if __name__=="__main__":main()
