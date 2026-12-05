"""One bounded read of the original successful A5 author artifact; no execution."""
import base64
from hashlib import sha1, sha256
import gzip
import io
import tarfile
import json
import resource
import signal
import sys
import time
import urllib.request
import zipfile
import zlib

def pin(raw):
    return {"bytes": len(raw), "sha256": sha256(raw).hexdigest(),
            "git_blob": sha1(b"blob " + str(len(raw)).encode() + b"\0" + raw).hexdigest()}
def require(value, message):
    if not value:
        raise ValueError(message)
def main():
    started = time.monotonic_ns()
    deadline = started + 120000000000
    resource.setrlimit(resource.RLIMIT_AS, (268435456, 268435456))
    resource.setrlimit(resource.RLIMIT_CPU, (120, 120))
    signal.alarm(120)
    private_raw = sys.stdin.buffer.read(1048577)
    require(len(private_raw) <= 1048576, "bounded original request")
    request = json.loads(private_raw)
    public = request["public"]
    require(public["artifact"]["id"] == 15916800682
        and public["artifact"]["bytes"] == 6991481
        and public["artifact"]["sha256"] == "ccb2cba4bfc6826445d3efa79474cd35b77b96db68e3a15898327bdf89b59fcb",
        "fixed original artifact")
    require(public["source"] == "ea8a5eff31c1f39731730a9fe6c0e92667f4f092"
        and public["run"] == 47480988500 and public["job"] == 145551617887,
        "fixed successful source episode")
    require(pin(public["reader_source"].encode()) == public["reader_pin"],
        "whole original reader source")
    require(public["reader_source"] == sys.argv[2], "actual executable reader bytes")
    url = request["download_url"]
    require(type(url) is str and url.startswith("https://"), "original HTTPS handoff")
    def alive():
        require(time.monotonic_ns() < deadline, "original read deadline")
    report = {"schema": "hepta.a5-original-author-artifact-read.v1",
        "passed": False, "original_ci_conclusion": "success",
        "source": public["source"], "run": public["run"], "job": public["job"],
        "artifact": public["artifact"], "reader": public["reader_pin"],
        "request": pin(private_raw), "native_executions": 0, "provider_calls": 0,
        "file_writes": 0, "whole_cold_qualified": False,
        "whole_native_delivery_qualified": False, "started_ns": started,
        "deadline_ns": deadline, "self_endpoint_excludes_final_serialization_and_exit": True,
        "complete_economic_cost": None}
    originals = {}
    try:
        alive()
        report["download_start_ns"] = time.monotonic_ns()
        with urllib.request.urlopen(url, timeout=30) as response:
            headers = {name: response.headers.get(name)
                for name in ("Content-Length", "Content-Type", "ETag", "Last-Modified")}
            buf = io.BytesIO()
            while True:
                alive()
                chunk = response.read(65536)
                if not chunk:
                    break
                buf.write(chunk)
                require(buf.tell() <= 6991481, "bounded exact ZIP")
        report["download_end_ns"] = time.monotonic_ns()
        payload = buf.getvalue()
        require(pin(payload)["bytes"] == public["artifact"]["bytes"]
            and pin(payload)["sha256"] == public["artifact"]["sha256"], "whole original ZIP")
        report["zip"] = pin(payload)
        report["http_headers"] = headers
        with zipfile.ZipFile(io.BytesIO(payload)) as archive:
            infos = archive.infolist()
            require(1 <= len(infos) <= 1024 and len({x.filename for x in infos}) == len(infos),
                "complete unique central directory")
            names = {x.filename for x in infos}
            require(set(public["capture"]).issubset(names), "all fixed original members")
            report["members"] = []
            total = 0
            for info in infos:
                alive()
                require(not info.is_dir() and not info.filename.startswith("/")
                    and all(x not in ("", ".", "..") for x in info.filename.split("/")),
                    "regular relative original member")
                require(info.file_size <= 16777216 and not info.flag_bits & 1,
                    "bounded unencrypted member")
                digest = sha256()
                git = sha1(b"blob " + str(info.file_size).encode() + b"\0")
                crc = 0
                count = 0
                capture = io.BytesIO() if info.filename in public["capture"] else None
                with archive.open(info) as stream:
                    while True:
                        alive()
                        block = stream.read(65536)
                        if not block:
                            break
                        count += len(block)
                        total += len(block)
                        require(count <= info.file_size and total <= 134217728,
                            "complete member and aggregate bounds")
                        digest.update(block)
                        git.update(block)
                        crc = zlib.crc32(block, crc)
                        if capture is not None:
                            capture.write(block)
                require(count == info.file_size and crc == info.CRC, "whole member CRC and EOF")
                row = {"path": info.filename, "bytes": count, "sha256": digest.hexdigest(),
                    "git_blob": git.hexdigest(), "crc32": "%08x" % crc,
                    "compressed_bytes": info.compress_size, "external_attr": info.external_attr}
                report["members"].append(row)
                if capture is not None:
                    raw = capture.getvalue()
                    require(pin(raw)["sha256"] == row["sha256"], "captured original member")
                    originals[info.filename] = {**pin(raw),
                        "base64": base64.b64encode(raw).decode("ascii")}
        report["member_scan_end_ns"] = time.monotonic_ns()
        def original(name):
            return base64.b64decode(originals[name]["base64"], validate=True)
        normal = json.loads(original("normal-archive-author/RESULT.json"))
        require(normal == json.loads(public["normal_log_result"]), "whole original normal report")
        produced = original("normal-archive-author/cold_master_archive.hepta")
        require(pin(produced) == public["authored_archive"], "normal archive whole source identity")
        contract = original("preparation/native-contract-producer.stdout")
        require(json.loads(contract)["schema"] == "hepta.hia.selfhost-core-support.v1",
                "original native contract stdout framing")
        require(original("authored/examples/hia_bootstrap/cold_master_archive.hepta") == produced,
                "authored original archive equals normal source")
        require(original("authored/docs/HIA_SELFHOST_CORE_SUPPORT.json") == contract,
                "authored original contract equals native stdout")
        native_report = json.loads(original("native-source-authoring.json"))
        require(native_report == json.loads(public["native_log_result"])
            and native_report["passed"] is True, "whole native author report equals original log")
        tar_raw = original("authored-source.tar")
        require(len(tar_raw) <= 5242880, "bounded original authored tar")
        with tarfile.open(fileobj=io.BytesIO(tar_raw), mode="r:") as tar:
            members = tar.getmembers()
            expected = {"docs/HIA_SELFHOST_CORE_SUPPORT.json": contract,
                        "examples/hia_bootstrap/cold_master_archive.hepta": produced}
            require(len(members) == 2 and {x.name for x in members} == set(expected),
                    "exact two original authored tar members")
            for member in members:
                require(member.isfile() and member.mode == 0o644
                    and member.size == len(expected[member.name]), "regular exact authored tar member")
                with tar.extractfile(member) as stream:
                    raw = stream.read(member.size + 1)
                require(raw == expected[member.name], "complete original authored tar bytes")
        report["authored_tar"] = pin(tar_raw)
        report["archive_contract_log_original_report_tar_join"] = True
        report["normal_archive"] = pin(produced)
        report["original_native_contract"] = pin(contract)
        report["expanded_bytes"] = total
        report["all_member_crc_sha_eof_complete"] = True
        report["source_identity"] = json.loads(original("source-identity.json"))
        require(report["source_identity"]["head"] == public["source"], "artifact exact source identity")
        report["passed"] = True
    except BaseException as error:
        import traceback
        report["error"] = {"type": type(error).__name__, "message": str(error),
                           "traceback": traceback.format_exc()}
    report["ended_ns"] = time.monotonic_ns()
    report["elapsed_ns"] = report["ended_ns"] - started
    report["usage"] = {"user_seconds": resource.getrusage(resource.RUSAGE_SELF).ru_utime,
        "system_seconds": resource.getrusage(resource.RUSAGE_SELF).ru_stime,
        "maxrss_kib": resource.getrusage(resource.RUSAGE_SELF).ru_maxrss}
    original_raw = (json.dumps(originals, sort_keys=True, separators=(",", ":")) + "\n").encode()
    compressed = gzip.compress(original_raw, compresslevel=6, mtime=0)
    report["originals_payload"] = {"raw": pin(original_raw), "gzip": pin(compressed)}
    print("HIA_ORIGINAL_AUTHOR_REPORT " + json.dumps(report, sort_keys=True), flush=True)
    print("HIA_ORIGINAL_AUTHOR_PAYLOAD " + base64.b64encode(compressed).decode(), flush=True)
    return 0 if report["passed"] else 1
if __name__ == "__main__":
    raise SystemExit(main())
