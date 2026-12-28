"""Run the original native suite on the HIA-built Store and registered companions."""
from collections import Counter
from hashlib import sha256
import json
from pathlib import Path
import sys
import unittest

ROOT,BUILD,REFERENCE,TARGET=map(lambda p:Path(p).resolve(),sys.argv[1:5])
sys.path.insert(0,str(ROOT))
from tools.qualify_hia_native_store import artifacts, complete_result, runtime_suite

def pin(path):
    return sha256(path.read_bytes()).hexdigest()


def records(root):
    counts=Counter()
    for file in sorted((root/"original-calls").glob("*.json")):
        meta=json.loads(file.read_bytes())
        if (meta["original_runner_completed"] is not True
                or meta["original_returncode_and_empty_stderr_checked"] is not True
                or pin(file.with_suffix(".input.bin"))!=meta["input_sha256"]
                or pin(file.with_suffix(".stdout.bin"))!=meta["output_sha256"]):
            raise ValueError("incomplete native invocation")
        counts[file.stem.rsplit("-",1)[0],meta["expected_returncode"]]+=1
    if sum(counts.values())!=33:
        raise ValueError("subprocess inventory")
    return [[name,rc,n] for (name,rc),n in sorted(counts.items())]


def run():
    ref=REFERENCE/"qualification.json"
    proof=pin(ref)
    doc=json.loads(ref.read_bytes())
    if (doc["status"]!="NATIVE_STORE_DIRECT_PASS" or doc["tests_run"]!=3 or
            doc["engine_compiler_profile"]!="historical-v95-source" or
            doc["engine_compiler_sha256"]!=pin(BUILD/"g3.flat")):
        raise ValueError("reference qualification")
    if len(sys.argv)==6:
        aux=Path(sys.argv[5]).resolve(strict=True)
        files=(aux/"hia-agent-store-init",aux/"hia-agent-batch-commit",aux/"hia-sqlite-agent-cost-sequence")
    elif len(sys.argv)==5:
        files=(REFERENCE/"initialize/hia-agent-store-init",REFERENCE/"batch/hia-agent-batch-commit",
               REFERENCE/"cost-sequence/hia-sqlite-agent-cost-sequence")
    else:
        raise ValueError("arguments")
    args=(BUILD/"hia-agent-store",BUILD/"modules",*files)
    if artifacts(*args)!=doc["artifacts"]:
        raise ValueError("different products")
    before=records(REFERENCE/"runtime")
    suite=runtime_suite(*args,TARGET)
    result=unittest.TextTestRunner(verbosity=2).run(suite)
    if (not complete_result(result,3) or before!=records(TARGET)
            or artifacts(*args)!=doc["artifacts"] or pin(ref)!=proof):
        raise ValueError("native suite")
    return dict(tests=result.testsRun,inventory=before,reference=proof,
                external_companions=(len(sys.argv)==5),artifacts=doc["artifacts"],
                compiler=doc["compiler_sha256"],cold=doc["cold_report_sha256"],
                v95=doc["engine_compiler_sha256"],observer=pin(Path(__file__)),
                files={f:pin(ROOT/f) for f in ("tools/qualify_hia_native_store.py",
                                               "tests/test_hia_agent_store_runtime.py")})


if __name__=="__main__":
    print(json.dumps(run(),indent=2,sort_keys=True))
