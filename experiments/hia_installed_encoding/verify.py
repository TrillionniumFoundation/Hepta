"""Audit independent selections of the current-source native encoder package."""
from hashlib import sha256
import json
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from tools.hia_encoder_release_pair import check_reports


HERE = Path(__file__).resolve().parent
PINS = {
    "5765a0b-builder.json": "3c3d53937edd3d0c63ba85979875eb181af54337ba6a30b54321c06f140731da",
    "5765a0b-ordinary.json": "c1b5bb3eb3706e32cd288dd938f9a88dbaafa43f9aeeb471c6033259dba375ba",
    "5765a0b-pair.json": "611a6a3983ef677d4351fb8b1300d205fee825209b77951630924ac33c7878e8",
    "6097a49-builder.json": "78d0cc400cfae907b8022350557685888c2b387b6e42cea0b7ba78b0dc5e1d5c",
    "6097a49-ordinary.json": "6a5d0de38980f8580d0e7ff58c4ca4ed0af021fd01bb2f2c1f64e2988347b4a4",
    "6097a49-pair.json": "29376cd979454f2be38c6afbace13f2b10571b152c3df773b601db23d2eca92f",
    "67e4f77-builder.json": "d3f890c6a6bec1db0177a72a0206c65ba0d7307f232be5b68f5aff1fc56ae71d",
    "67e4f77-ordinary.json": "bab0cbb6fc0049a0530ef7165b2da4d36eb7e411dc3ba81a2376d5b3eaa44ebd",
    "9c71ac0-builder.json": "40eeb14f8171961ca8f167e6bde5590efddb1e102733ca29a6bc91b3857992e0",
    "9c71ac0-ordinary.json": "b3f37624cc3b14cef43c2b3b91597b1c73ae477a4f78936da42e4eaceb101411",
    "b1e1933-builder.json": "b155031fcb7af5b79ccb98c48036c58abf29634f84c4f8f803857be0369a413a",
    "b1e1933-ordinary.json": "c834f776b0373b9d59e52a4f27947f99b6a70baa6bc9abc2cdd6d9873b0e5260",
    "b1e1933-pair.json": "80a7896cba6eacf22100092445847158c4cca51fb7c05448cac77ef81fc18a1d",
    "d133a71-builder.json": "c60eab351776a9af65572fecccfbf00b11d5ca0da24026967623087b80545e9e",
    "d133a71-ordinary.json": "cf89ca2b3f37279cfe8e6c4977b72a58f73bb0847e9b9f6ad00ea3f2c20a54f6"
}
HEADS = {
    "5765a0b": ("5765a0be83ace860ec18b18a46dfd33c679620a5", "7329677cfb5c82289b76f027807b6ff392c8aceb"),
    "6097a49": ("6097a49dbc379f6e90c5d2ae87936f5fa9af6dec", "1f02e3e1fc4d269c16598d7c5058a1ac500cb6ce"),
    "67e4f77": ("67e4f7714b5761a7d63ad91ecd181858b5827835", "724b9105f7df9de892b6039b742fe1f320fc2dca"),
    "9c71ac0": ("9c71ac0fb65b2c4dc3c2965a9e5e7d5714f9f8a8", "94d879ef14bbb79f67b71f592781ec5fc60f72cc"),
    "b1e1933": ("b1e193302cb4348afa4ed8053460bc6e3f680df2", "00a68b66adc895b1c70a097d5b8ffc4900139007"),
    "d133a71": ("d133a7197eb91e3e6b102bb5ce78d8c4f870fd4f", "ff4a547219112aa7f0fdf652840c238c0e022300"),
}
PAIRED = ('5765a0b', '6097a49', 'b1e1933')
EMPTY = sha256(b"").hexdigest()


def check(ok, why):
    if not ok:
        raise ValueError(why)


def verify_calls(report):
    calls = report["native_release_calls"]
    codes = [0] * 5 + [11] + [0, 0, 19, 0] * 3
    check(len(calls) == len(codes), "release call count")
    for i, (call, code) in enumerate(zip(calls, codes, strict=True)):
        check(call["kernel_seals"] == 15 and call["stderr_sha256"] == EMPTY
              and call["expected_exit"] == call["returncode"] == code
              and call["wall_limit_seconds"] == 30
              and call["arguments"][1] == ("refused-install" if i == 5 else "releases"), "native command")
        if code:
            check(call["receipt"] is None and call["stdout_sha256"] == EMPTY, "rejection outputs")
    packages = [calls[1]["receipt"]["sha256"], calls[3]["receipt"]["sha256"]]
    check(packages[0] != packages[1] and calls[0]["receipt"]["sequence"] == 0, "initial selection")
    for i, key in enumerate(packages):
        for delta in (0, 1):
            r = calls[1 + i * 2 + delta]["receipt"]
            check(r["published"] is (delta == 0) and r["files"] == (1, 3)[i] and r["sha256"] == key,
                  "native installation")
    check(calls[5]["arguments"][2] == packages[1] != calls[5]["input_sha256"], "corrupt package")
    stages = report["stages"]
    check(len(stages) == 3, "selection stages")
    for i, row in enumerate(stages):
        key = packages[i % 2]
        operation = "rollback" if i == 2 else "activate"
        check(row["release_sha256"] == key and row["sequence"] == i + 1 and row["operation"] == operation,
              "active selection")
        index = 6 + 4 * i
        for offset in (0, 1, 3):
            r = calls[index + offset]["receipt"]
            check(r["current"] == key and r["sequence"] == i + 1 and r["release_verified"] is True
                  and r["operation"] == ("verify" if offset else operation), "stale selector changed state")
        check(calls[index + 2]["arguments"][2] == str(i), "stale sequence")
        check([item["case"] for item in row["cases"]] == ["repeated", "depth4"], "scalar cases")
    for trial in zip(*(stage["cases"] for stage in stages), strict=True):
        a, b, c = trial
        check(a["installation"] == c["installation"]
              and a["installation"]["backend_sha256"] != b["installation"]["backend_sha256"]
              and len({t["native_image_sha256"] for t in trial}) == 1
              and all(t["complete"] is True and t["owned_execution_children"] == 3 for t in trial),
              "backend selection or rollback")
    check(sum(t["worker_calls"] for stage in stages for t in stage["cases"]) == 126, "scalar accounting")
    return packages

def audit(name, report):
    short = name.split("-")[0]
    current = report["source_checkout"]
    check((current["head"], current["tree"]) == HEADS[short], "source checkout")
    check(report["status"] == "PASS" and report["source_stable"] is True
          and report["same_native_images_after_selection_and_rollback"] is True
          and not any(report[k] for k in ("whole_toolchain_native", "system_default_changed",
                                          "runtime_mcp_qualified")), "scope")
    check(report["encoding_manifest_sha256"] == "ec55118879eceafc9889238ab9b7c4f43c334559b72df27afcdcf17ee578f81e",
          "encoding pin")
    members = report["build_records"]
    check(set(members) == {"encoder", "installer", "selector"}, "release members")
    if name.endswith("-builder.json"):
        check(len({s["source_builder_manifest_sha256"] for s in members.values()}) == 1, "mixed source builder")
        for row in members.values():
            check(row["bootstrap_compile_transport"] == "sealed-native-source-cli"
                  and row["python_compiler_children_started"] == 0
                  and row["source_builder_image_sha256"] ==
                  "66a21421954541ebb16582ea24b36e67fcd0942173c177d7216a0a970c540cf1", "builder identity")
    else:
        check(all(set(row) == {"build_sha256"} for row in members.values()), "unselected builder")
    pair = verify_calls(report)
    extra = report["stages"][1].get("borrowed", [])
    check("borrowed" not in report["stages"][0] and "borrowed" not in report["stages"][2], "wrong stage")
    extended = short in ("d133a71", "67e4f77", "5765a0b", "6097a49", "b1e1933")
    schema = "hepta.hia.machine-encoding-release-qualification.v" + ("2" if extended else "1")
    check(report["schema"] == schema and report["compiler_sha256"] ==
          "b795b6c7113388d6beb58e0e545164ad1cd03cc30ab07a7786b740efe4b9df96", "gate or compiler")
    check(("native_build_readback" in report) ==
          (short in PAIRED and name.endswith("-builder.json")), "readback selection")
    check(("native_package_writer" in report) ==
          (short == "b1e1933" and name.endswith("-builder.json")), "native writer selection")
    check(len(extra) == (2 if extended else 0) and report["worker_calls"] == 126 + 27 * len(extra)
          and report["actual_owned_children"] == 18 + 3 * len(extra), "invocation totals")
    if extended:
        check(report["borrowed_solver_replays"] == 100 and
              len({item["installation"]["backend_sha256"] for item in extra}) == 2, "proof accounting")
        for i, row in enumerate(extra):
            target = (17).to_bytes(8, "big") if not i else bytes.fromhex("0102030405060708")
            check(row["execution_profile"] == ("borrowed-word-loaded-execution-v1",
                  "borrowed-ranges-loaded-execution-v1")[i]
                  and row["worker_requests"] == 27 and row["actual_owned_children"] == 3
                  and row["fresh_solver_replays"] == 50 and row["retained_execution_queries"] == 45
                  and row["source_inventory_sha256"] == current["file_inventory_sha256"]
                  and row["target_buffer_sha256"] == sha256(target).hexdigest()
                  and row["adopted"] == {"generation": "1", "epoch": "1"}
                  and row["restored"] == {"generation": "0", "epoch": "2"}
                  and row["durable_lease_reopened"] is True
                  and row["missing_proof_rejected"] == "E_HIA_CLAIM_REQUIRED"
                  and row["released_lease_rejected"] == "E_HIA_LEASE", "borrowed release")
    return (current, pair, report["source_manifest_sha256"], report["cold_report_sha256"],
            [row["native_artifact_sha256"] for row in extra],
            [[c["native_image_sha256"] for c in s["cases"]] for s in report["stages"]])


def check_pair(short, one, two, pair):
    a, b = one["report"], two["report"]
    members = b["build_records"]
    builder = members["encoder"]["source_builder_manifest_sha256"]
    head = HEADS[short][0]
    check_reports(a, b, head, builder)
    proof = b["native_build_readback"]
    check(proof["batches"] == {k: members[k]["source_builder_receipt_sha256"]
                               for k in ("encoder", "installer")}
          and all(m["source_builder_image_sha256"] == proof["source_builder_image_sha256"]
                  and m["source_builder_manifest_sha256"] == builder for m in members.values()),
          "batch receipts or builder selection")
    products = {"encoder/manifest.json": b["encoding_manifest_sha256"],
                "encoder/machine-encoding.image.bin": proof["encoder_image_sha256"],
                "installer/hia-release": proof["tools"]["installer"]["executable_sha256"],
                "selector/hia-select": proof["tools"]["selector"]["executable_sha256"],
                **{f"package-{i}.hiapack": b["stages"][i]["release_sha256"] for i in (0, 1)}}
    receipts = [tool["receipt_sha256"] for tool in proof["tools"].values()]
    check(len(set(receipts + list(proof["batches"].values()))) == 4, "reused receipt")
    schema = "hepta.hia.paired-encoder-release.v1"
    extra = {}
    if short == "b1e1933":
        schema = "hepta.hia.paired-encoder-release.v2"
        writer = b["native_package_writer"]
        check("native_package_writer" not in a and writer["host_pack_fallback"] is False
              and writer["commands"] == 7 and writer["source_envelope_commands"] == 2
              and writer["source_builder_manifest_sha256"] == builder
              and writer["source_sha256"] == "c2a4f502cf08c5255b06bc8b0e068ccb8a9284fec85da80782d953274c797299"
              and writer["executable_sha256"] == "606a80a2e5847be89afaa40300311d5fefe7af525336d63ce5859d45067c1d94"
              and writer["packages"] == [products[f"package-{i}.hiapack"] for i in range(2)], "HIA writer")
        extra["native_package_writer"] = writer
    check(one["private_sha256"] != two["private_sha256"] and
          pair == dict(schema=schema, **extra, status="PASS", head=head,
                       actual_owned_children=48, borrowed_solver_replays=200, worker_calls=360,
                       system_default_changed=False, whole_toolchain_native=False, products=products,
                       reports=[one["private_sha256"], two["private_sha256"]], native_build_readback=proof),
          "unbound comparison")


def check_controls(selected):
    data = (HERE / "writer.json").read_bytes()
    check(sha256(data).hexdigest() == "cb124a62f881d6d81a20bcfc18ea24239d61a9712b7a23827db2754838086198", "writer controls")
    evidence = json.loads(data)
    observed = selected["native_package_writer"]
    check(HEADS["b1e1933"][0] == evidence["head"] and evidence["total"] == 414
          and evidence["unique"] == 413 and evidence["passed"] == 54 and evidence["refused"] == 360
          and evidence["seals"] == 15 and evidence["executable"] == observed["executable_sha256"]
          and evidence["source"] == observed["source_sha256"], "writer identity")


def verify():
    records = {}
    for filename, expected in PINS.items():
        raw = (HERE / filename).read_bytes()
        check(sha256(raw).hexdigest() == expected, "projection changed")
        records[filename] = json.loads(raw)
    expected = {s + "-" + k + ".json" for s in HEADS for k in ("ordinary", "builder")}
    check(set(records) == expected | {s + "-pair.json" for s in PAIRED}, "inventory")
    check(len({records[k]["private_sha256"] for k in expected}) == len(expected), "reused report")
    verified = {k: audit(k, records[k]["report"]) for k in sorted(expected)}
    for short in HEADS:
        a, b = short + "-ordinary.json", short + "-builder.json"
        check(verified[a] == verified[b], "builder drift")
        if short in PAIRED:
            check_pair(short, records[a], records[b], records[short + "-pair.json"])
    check_controls(records["b1e1933-builder.json"]["report"])
    print(len(expected), "installations", {key: sum(records[k]["report"].get(key, 0) for k in expected)
                                         for key in ("worker_calls", "actual_owned_children",
                                                     "borrowed_solver_replays")})


if __name__ == "__main__":
    verify()
