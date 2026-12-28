"""Cross-check the published records offline. No attached device required."""
import json
from pathlib import Path
import sys
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import verify_runner
import runner
import image
from image import digest, require


def load(key):
    return json.loads((HERE / (key + ".json")).read_bytes())


def observed(obs, arch, level, usb, sha, line):
    require(obs['single_ready'] is obs['temp_removed'] is obs['repeat_equal'] is True
            and obs['runs'] == 2 and obs['usb_reported'] is usb and obs['arch'] == arch
            and obs["ro.build.version.sdk"] == level and obs['sha256_before_and_after'] == sha
            and obs['stdout'] == line, "inconsistent device observation")


def review():
    oracle = verify_runner.oracle()
    line = json.dumps(oracle, separators=(",", ":")) + "\n"
    for abi, arch, level, usb, mutations in [
            ("arm64-v8a", "aarch64", "36", True, 1152),
            ("x86_64", "x86_64", "37", False, 768)]:
        build = load(abi+".build")
        proof = load(abi+".proof")
        obs = load(abi+".observation")
        objects = runner.objects(abi)
        ids = {k: digest(row["original"]) for k,row in objects.items()}
        require(build["abi"] == proof["abi"] == abi == obs["ro.product.cpu.abilist"].split(",")[0]
                and build["objects"] == ids and build["matrix_sha256"] == image.MATRIX
                and build["source_sha256"] == digest((HERE/"runner.c").read_bytes())
                and {k:build[k] for k in ("sha256","file_offsets","bytes","load_alignment")} == proof["elf"]
                and build["api"] == 26 and build["load_alignment"] == 16384
                and proof["expected_stdout"] == oracle and proof["supplied_stdout_matches"] is True
                and proof["changed_bit_refusals"] == mutations
                and set(proof["matched"]) == set(ids)
                and all(row["object_sha256"] == ids[k] and row["different_output"] == "unsat"
                        for k,row in proof["matched"].items()),"PIE proof binding mismatch")
        observed(obs,arch,level,usb,build["sha256"],line)
    build, proof, obs = load("apk.build"), load("apk.proof"), load("arm64-art.observation")
    require(build["signed"] is obs["installed"] is False and build["status"] == "UNSIGNED_APK_CHECKED"
            and build["package"] == proof["package"] and build["elf"] == proof["elf"]
            and build["elf"]["sha256"] == build["package"]["library_sha256"]
            and build["package"]["library_offset"] == 16384
            and proof["all_domain_diagonal"] == 12 and proof["replayed_witnesses"] == 104
            and proof["negative"]["single_bit_refusals"] == 2304
            and build["original_sha256"] == load("arm64-v8a.build")["objects"],"JNI binding mismatch")
    expected = "selectors=12 calls=789504 refused=2 checksum=" + oracle["checksum"].lstrip("0") + "\n"
    observed(obs,"aarch64","36",True,{"pair.apk":build["package"]["sha256"],
             "libhiapair.so":build["elf"]["sha256"]},expected)
    return {"status":"PASS","pie_calls":4*oracle["calls"],"art_calls":2*oracle["calls"],
            "device_execution_by_this_checker":False,"deployment_authority":False}


if __name__ == "__main__":
    print(json.dumps(review(),sort_keys=True))
