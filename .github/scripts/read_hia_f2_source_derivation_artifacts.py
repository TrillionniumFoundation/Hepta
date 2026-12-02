#!/usr/bin/env python3
"""Read every byte of fixed original artifacts; never execute or extract members."""
from __future__ import annotations
import base64, hashlib, io, json, os, stat, subprocess, sys, tarfile, urllib.error, urllib.parse, urllib.request, zipfile
from pathlib import Path, PurePosixPath

def require(condition, message):
    if not condition:
        raise ValueError(message)

def pin(raw):
    return {"bytes": len(raw), "sha256": hashlib.sha256(raw).hexdigest()}

def object_sha(raw):
    return hashlib.sha1(b"blob " + str(len(raw)).encode("ascii") + b"\0" + raw).hexdigest()

def safe_name(name):
    path = PurePosixPath(name)
    require(type(name) is str and name and not path.is_absolute()
            and ".." not in path.parts and "\\" not in name
            and str(path) == name.rstrip("/"), "unsafe archive member")
    return name

class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return None

def request_api(repository, suffix, binary=False):
    url = "https://api.github.com/repos/" + repository + "/" + suffix
    request = urllib.request.Request(url, headers={
        "Authorization": "Bearer " + os.environ["GH_TOKEN"],
        "Accept": "application/vnd.github+json",
        "X-GitHub-Api-Version": "2022-11-28",
        "User-Agent": "hia-source-derivation-readback"})
    try:
        response = urllib.request.build_opener(NoRedirect).open(request, timeout=90)
    except urllib.error.HTTPError as error:
        require(binary and error.code in (301, 302, 303, 307, 308),
                "unexpected GitHub response status " + str(error.code))
        location = error.headers["Location"]
        require(urllib.parse.urlsplit(location).scheme == "https", "non-HTTPS artifact redirect")
        # Credentials are never forwarded from the GitHub API to artifact storage.
        response = urllib.request.urlopen(location, timeout=90)
    with response:
        raw = response.read()
    return raw if binary else json.loads(raw)

def read_zip(raw, retain):
    rows, selected = [], {}
    seen = set()
    with zipfile.ZipFile(io.BytesIO(raw)) as archive:
        for member in archive.infolist():
            name = safe_name(member.filename)
            require(name not in seen, "duplicate ZIP member")
            seen.add(name)
            kind = stat.S_IFMT(member.external_attr >> 16)
            if member.is_dir():
                require(kind in (0, stat.S_IFDIR), "non-directory ZIP directory")
                continue
            require(kind in (0, stat.S_IFREG), "non-regular ZIP member")
            require(not member.flag_bits & 1, "encrypted ZIP member")
            data = archive.read(member)  # Checks CRC while reading the complete original bytes.
            require(len(data) == member.file_size, "ZIP member byte count differs")
            rows.append({"path": name, "mode": member.external_attr >> 16, **pin(data)})
            if name in retain:
                selected[name] = data
    require(set(selected) == set(retain), "required ZIP members missing")
    return rows, selected

def read_delivery(raw, files):
    require(type(files) is dict and len(files) == 13, "delivery must contain thirteen files")
    seen, payloads = set(), {}
    with tarfile.open(fileobj=io.BytesIO(raw), mode="r:") as archive:
        for member in archive:
            name = safe_name(member.name)
            require(name not in seen and name in files, "duplicate or foreign TAR member")
            seen.add(name)
            require(member.isfile() and not member.issym() and not member.islnk(),
                    "delivery must use regular standalone files")
            row = files[name]
            require(member.mode == row["mode"] and member.size == row["bytes"], "delivery mode or size differs")
            data = archive.extractfile(member).read()
            require(pin(data) == {key: row[key] for key in ("bytes", "sha256")}, "delivery byte digest differs")
            require(object_sha(data) == row["git_blob"], "delivery Git blob differs")
            require(row["git_mode"] == ("100755" if member.mode & 0o100 else "100644"), "Git mode differs")
            payloads[name] = data
    require(seen == set(files), "delivery member set differs")
    return payloads

def main():
    config = json.loads(Path(sys.argv[1]).read_bytes())
    output = Path(sys.argv[2])
    output.mkdir(mode=0o700, parents=True, exist_ok=False)
    repository, source = config["repository"], config["source"]
    require(source["tracked_status"] == "", "producer source was dirty")
    def git(*args):
        return subprocess.check_output(["git", "--no-replace-objects", *args])
    require(git("rev-parse", source["head"] + "^{tree}").decode().strip() == source["tree"], "producer source tree differs")
    reader_source = {"head": git("rev-parse", "HEAD").decode().strip(),
                     "tree": git("rev-parse", "HEAD^{tree}").decode().strip(),
                     "tracked_status": git("status", "--porcelain=v1", "--untracked-files=no").decode()}
    require(reader_source["tracked_status"] == "", "independent reader source is dirty")
    run = request_api(repository, "actions/runs/" + str(config["run_id"]))
    require(run["head_sha"] == source["head"] and run["status"] == "completed"
            and run["conclusion"] == "success" and run["run_attempt"] == 1,
            "producer run is not the fixed successful original attempt")
    result = {"schema": "hepta.hia.source-derivation-complete-readback.v1",
              "passed": False, "source": source, "original_run_id": config["run_id"],
              "reader_head": git("rev-parse", "HEAD").decode().strip(),
              "source_derivation_only": True, "whole_cold_qualified": False,
              "whole_native_delivery_qualified": False, "production_authority_changed": False,
              "artifacts": {}}
    selected = {}
    retained = {
        "delivery": {"delivery.tar", "delivery-manifest.json", "ci-outcomes.json"},
        "evidence": {"source-identity.json", "delivery-manifest.json", "ci-outcomes.json",
                     "preparation/source-manifest.hiasxm", *config["delivery"]["reports"]}}
    for kind, expected in config["artifacts"].items():
        info = request_api(repository, "actions/artifacts/" + str(expected["id"]))
        require(info["id"] == expected["id"] and info["name"] == expected["name"]
                and info["size_in_bytes"] == expected["bytes"] and info["expired"] is False
                and info["digest"] == "sha256:" + expected["sha256"]
                and info["workflow_run"]["id"] == config["run_id"]
                and info["workflow_run"]["head_sha"] == source["head"], "original artifact metadata differs")
        raw = request_api(repository, "actions/artifacts/" + str(expected["id"]) + "/zip", binary=True)
        require(pin(raw) == {key: expected[key] for key in ("bytes", "sha256")}, "complete artifact bytes differ")
        rows, selected[kind] = read_zip(raw, retained[kind])
        result["artifacts"][kind] = {**expected, "all_zip_entries_read": len(rows),
                                    "decoded_bytes": sum(row["bytes"] for row in rows), "entries": rows}
        (output / (kind + ".zip")).write_bytes(raw)
        print("ARCHIVE_READBACK " + json.dumps({key: value for key, value in result["artifacts"][kind].items() if key != "entries"}, sort_keys=True), flush=True)
    delivery = json.loads(selected["delivery"]["delivery-manifest.json"])
    require(delivery == config["delivery"], "delivery manifest differs from original full producer log")
    for name in ("delivery-manifest.json", "ci-outcomes.json"):
        require(selected["delivery"][name] == selected["evidence"][name], "cross-artifact bytes differ")
    require(json.loads(selected["evidence"]["source-identity.json"]) == source, "evidence source identity differs")
    require(delivery["passed"] is True and delivery["source"] == source
            and delivery["source_derivation_only"] is True
            and all(delivery[key] is False for key in ("whole_cold_qualified", "whole_native_delivery_qualified",
                                                       "historical_qualification_reused", "production_authority_changed")),
            "delivery scope or original source differs")
    outcomes = json.loads(selected["evidence"]["ci-outcomes.json"])
    require(outcomes["expected_head"] == source["head"], "outcomes source differs")
    for stage in ("inputs", "tracing", "preseed", "preparation", "authoring", "construction", "bootstrap", "frontend", "delivery"):
        require(outcomes["steps"][stage] == {"outcome": "success", "conclusion": "success"}, "producer stage did not pass: " + stage)
    reports = {}
    for name, expected in delivery["reports"].items():
        data = selected["evidence"][name]
        require(pin(data) == expected, "original report digest differs: " + name)
        report = json.loads(data)
        require(report["passed"] is True, "original report did not pass: " + name)
        reports[name] = report
        path = output / "reports" / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(data)
    preparation = reports["preparation/report.json"]
    require(preparation["source_count"] == 1882 and preparation["phase_count"] == 60
            and preparation["qualification_nodes"] == 479882 and not preparation["changed_sources"],
            "complete native authority differs")
    frontend = reports["frontend/qualification.json"]
    require(frontend["source_before"] == frontend["source_after"] == source
            and frontend["independent_rebuilds"] == 2 and frontend["complete_product_bytes_equal"] is True,
            "frontend rebuild or source identity differs")
    tar = selected["delivery"]["delivery.tar"]
    require(pin(tar) == delivery["archive"], "original TAR bytes differ")
    payloads = read_delivery(tar, delivery["files"])
    bootstrap = json.loads(payloads["native/bootstrap/linux-x86_64/manifest.json"])
    front = json.loads(payloads["native/frontend/linux-x86_64/manifest.json"])
    require(bootstrap["source"] == {"commit": source["head"], "tree": source["tree"], "repository": repository},
            "bootstrap manifest does not name the real producer")
    require(bootstrap["source_manifest"] == pin(selected["evidence"]["preparation/source-manifest.hiasxm"]),
            "native source manifest differs")
    require(bootstrap["source_manifest"]["sha256"] == "988606e4750ced7e01deeb0060da0d944224b7b4250da85cd52b986f6fb642bd",
            "fixed native source authority differs")
    require(front["bootstrap"]["manifest"] == pin(payloads["native/bootstrap/linux-x86_64/manifest.json"]),
            "frontend does not bind this bootstrap manifest")
    changed = []
    for name, data in payloads.items():
        prior = git("cat-file", "blob", source["head"] + ":" + name)
        if prior != data:
            changed.append(name)
        else:
            require(object_sha(prior) == delivery["files"][name]["git_blob"], "unchanged source Git blob differs")
    require(set(changed) == set(["native/bootstrap/linux-x86_64/bin/hia-cold-build","native/bootstrap/linux-x86_64/bin/hia-cold-qualification-driver","native/bootstrap/linux-x86_64/manifest.json","native/frontend/linux-x86_64/bin/hia-native-distribution","native/frontend/linux-x86_64/manifest.json"]),
            "unexpected executable or source change in fixed delivery")
    terminal_reader_source = {"head": git("rev-parse", "HEAD").decode().strip(),
                              "tree": git("rev-parse", "HEAD^{tree}").decode().strip(),
                              "tracked_status": git("status", "--porcelain=v1", "--untracked-files=no").decode()}
    require(terminal_reader_source == reader_source, "independent reader source changed during complete readback")
    result["reader_source_before"] = reader_source
    result["reader_source_after"] = terminal_reader_source
    result.update(passed=True, thirteen_delivery_files=delivery["files"],
                  unchanged_existing_payloads=8, changed_paths=sorted(changed),
                  reports=delivery["reports"], source_manifest=bootstrap["source_manifest"])
    (output / "complete-readback.json").write_text(json.dumps(result, indent=2, sort_keys=True) + "\n")
    (output / "delivery-manifest.json").write_bytes(selected["delivery"]["delivery-manifest.json"])
    # Retain all five actual changed payloads. Only manifest text is relayed
    # in logs; native executable bytes remain in the readback artifact.
    for name in sorted(changed):
        target = output / "payloads" / name
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_bytes(payloads[name])
        row = {"path": name, "git_blob": delivery["files"][name]["git_blob"], **pin(payloads[name])}
        if name.endswith("/manifest.json"):
            row["base64"] = base64.b64encode(payloads[name]).decode("ascii")
            print("DELIVERY_MANIFEST_BLOB " + json.dumps(row, sort_keys=True), flush=True)
        else:
            print("DELIVERY_NATIVE_PAYLOAD " + json.dumps(row, sort_keys=True), flush=True)
    print("COMPLETE_READBACK " + json.dumps({key: value for key, value in result.items() if key != "artifacts"}, sort_keys=True), flush=True)

if __name__ == "__main__":
    main()
