"""Project the current cold-to-v4 installation without checkout-specific paths."""
from hashlib import sha256
import json
from pathlib import Path
import sys


def need(flag,message):
    if not flag:
        raise ValueError(message)


def project(current,cold,work):
    pins={}
    def file(path):
        need(path.is_file() and not path.is_symlink(),path.name)
        return sha256(path.read_bytes()).hexdigest()
    def pin(name):
        pins[name]=file(work/name)
        return pins[name]
    def info(name):
        pin(name)
        return json.loads((work/name).read_bytes())
    receipt=json.loads(cold.read_bytes())
    need(receipt["status"]=="COLD_SELFHOST_REPLAY_PASS" and all(receipt["checks"].values())
         and len(receipt["checks"])==11 and 0<receipt["wall_elapsed_ns"]<180_000_000_000,"cold")
    builder=info("builder/build.json")
    request=info("request/native-source-builder/receipt.json")
    report=info("report/native-pack/receipt.json")
    publisher=info("artifact/build.json")
    bundle=info("artifact-bundle.json")
    need(builder["schema"]=="hepta.hia.source-build-bootstrap.v3" and
         builder["cold_report_sha256"]==publisher["cold_report_sha256"]==file(cold),"builder")
    need(request["python_compile_or_manifest_fallback"] is False and
         request["status"]=="VERIFIED_BEFORE_PUBLICATION" and
         request["input_sha256"]==file(current/"examples/hia_bootstrap/worker_request.hepta") and
         request["produced_sha256"]==pin("request/worker-request.image.bin") and
         request["manifest_sha256"]==pin("request/manifest.json"),"request")
    need(report["hosted_manifest_fallback"] is False and
         report["manifest_sha256"]==pin("report/manifest.json") and
         report["python_compiler_children_started"]==publisher["python_compiler_children_started"]==0,
         "report or publisher")
    need(all(r["source_builder_manifest_sha256"]==pins["builder/build.json"]
             for r in (request,report,publisher)),"build records")
    need(bundle["schema"]=="hepta.hia.native-helpers.v4" and
         bundle["artifact_executable_sha256"]==publisher["executable_sha256"]==pin("artifact/hia-artifact")
         and bundle["artifact_manifest_sha256"]==pins["artifact/build.json"]
         and bundle["base_bundle_sha256"]==pin("report/worker-bundle.json"),"artifact binding")
    base=info("report/worker-bundle.json")
    need(base["report_bundle_sha256"]==pins["report/manifest.json"] and base["helpers_bundle_sha256"]==pin("helpers.json")
         and info("helpers.json")["helpers"][0]["manifest_sha256"]==pins["request/manifest.json"],"helper binding")
    for name in ("report/policy/worker-report.image.bin","report/wire/json-wire.image.bin",
                 "artifact/native-pack/receipt.json"):
        pin(name)
    return dict(observer=file(Path(__file__)),driver=file(Path(__file__).with_name("compose.sh")),
                cold=file(cold),wall_elapsed_ns=receipt["wall_elapsed_ns"],compiler=builder["compiler_sha256"],
                products=pins,selected=bundle["schema"],runtime_files=len(bundle["runtime_sha256"]),
                python_compiler_children=0,request_or_report_fallback=False,host_verification=True)


if __name__=="__main__":
    print(json.dumps(project(*(Path(p).resolve(strict=True) for p in sys.argv[1:])),sort_keys=True,indent=2))
