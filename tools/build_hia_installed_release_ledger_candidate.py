"""Build an explicitly pinned candidate HIA installed-release ledger.

The supplied compiler is trusted executable code. This ordinary new-program
build does not extend a prior cold source contract, select a Worker, or infer
compiler qualification from a digest. Native semantic controls are separate.
"""
from __future__ import annotations
import argparse
from hashlib import sha256
import json
from pathlib import Path
import sys
ROOT=Path(__file__).resolve().parents[1]
if __package__ in (None,""):
    sys.path.insert(0,str(ROOT))

def build(compiler,compiler_sha256,source,source_sha256,output):
    from hepta.hia_installed_release_ledger_protocol import digest_bytes
    from tools.qualify_hia_selfhost import compile_stage
    for pin in (compiler_sha256,source_sha256):
        digest_bytes(pin)
    original_compiler=compiler.read_bytes()
    original_source=source.read_bytes()
    if (sha256(original_compiler).hexdigest()!=compiler_sha256
            or sha256(original_source).hexdigest()!=source_sha256):
        raise ValueError("explicit compiler or ledger source identity differs")
    if output.exists():
        raise ValueError("candidate output must be a new directory")
    output.mkdir(mode=0o700)
    image,receipt=compile_stage(output,"installed-release-ledger",compiler,original_source)
    raw=image.read_bytes()
    if (compiler.read_bytes()!=original_compiler or source.read_bytes()!=original_source
            or receipt["produced_sha256"]!=sha256(raw).hexdigest()):
        raise ValueError("candidate build's original complete inputs changed")
    manifest={"schema":"hepta.hia.installed-release-ledger-candidate.v1",
              "source_sha256":source_sha256,"image_path":image.name,
              "image_sha256":sha256(raw).hexdigest(),"image_bytes":len(raw),
              "compiler_sha256":compiler_sha256}
    (output/"manifest.json").write_text(json.dumps(manifest,sort_keys=True,indent=2)+"\n")
    report={"schema":"hepta.hia.installed-release-ledger-candidate-build.v1",
            "status":"NATIVE_CANDIDATE_BUILT","manifest":manifest,
            "native_compile_receipt":receipt,
            "new_program_in_existing_cold_source_contract":False,
            "candidate_semantic_qualification":False,
            "installed_worker_selection":False,"whole_stack_closure":False}
    (output/"build.json").write_text(json.dumps(report,sort_keys=True,indent=2)+"\n")
    return report

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--compiler",type=Path,required=True)
    parser.add_argument("--compiler-sha256",required=True)
    parser.add_argument("--source",type=Path,required=True)
    parser.add_argument("--source-sha256",required=True)
    parser.add_argument("--output",type=Path,required=True)
    args=parser.parse_args()
    print(json.dumps(build(args.compiler,args.compiler_sha256,args.source,args.source_sha256,args.output),sort_keys=True))
    return 0
if __name__=="__main__":
    raise SystemExit(main())
