import ast
import hashlib
import json
import stat
from pathlib import Path

ROOT = Path("/workspace/scratch/38b49c2e4241/hia-audit-38b4/native-cold-journal-coalescing-38b4/short-arguments-v2")
OUT = Path("/workspace/scratch/38b49c2e4241/platform-38b4/short-arguments-static-review-v2")
EXPECTED = {
    "ORIGINAL_POLICY.py": (67453, "4eb9f00861ee686976fbf2d675e1734d8e994a0e2f874b26789076c7cb78abda", "41850ba476cfff155f56709836627a8e48e89d5e"),
    "CANDIDATE_POLICY.py": (67761, "3e46c5eecde17bbece909614018a2566aed2a8a319a6343c1f5d2bf94e8ec99f", "4655f5a8c8a6faf92ad4752f9abfb605136dba94"),
    "../inputs/archive.py": (22647, "8f12a2f018f16796803ceb2234e819a765920fe4a5b003d586b7183286be3396", "b68a8f9fca2a69b9e6ed68b082785dde0a71d298"),
    "hia_cold_small_record_coalescing.py": (3693, "074050c1a85a7546d1c969d0034a75369880f12f670146eb1dc0c24442e05789", "94f5ccedb3f2280e727a699fbb5a3696cc33d5e2"),
}
def pin(data):
    return {"bytes": len(data), "sha256": hashlib.sha256(data).hexdigest(), "git_blob": hashlib.sha1(b"blob " + str(len(data)).encode() + b"\0" + data).hexdigest()}
def stamp(path):
    s = path.lstat()
    assert stat.S_ISREG(s.st_mode) and s.st_nlink == 1
    return {"dev": s.st_dev, "ino": s.st_ino, "mode": s.st_mode, "size": s.st_size, "mtime_ns": s.st_mtime_ns, "ctime_ns": s.st_ctime_ns}
before = {}
texts = {}
for name, expected in EXPECTED.items():
    path = ROOT / name
    prior = stamp(path)
    raw = path.read_bytes()
    actual = pin(raw)
    assert tuple(actual.values()) == expected, (name, actual)
    assert stamp(path) == prior
    before[name] = {"content": actual, "physical": prior}
    texts[name] = raw.decode("utf-8")
author_ast = ast.parse(texts["hia_cold_small_record_coalescing.py"])
literals = {n.targets[0].id: ast.literal_eval(n.value) for n in author_ast.body if isinstance(n, ast.Assign) and len(n.targets) == 1 and isinstance(n.targets[0], ast.Name)}
old = texts["ORIGINAL_POLICY.py"]
new = texts["CANDIDATE_POLICY.py"]
anchor, replacement = literals["ORIGINAL"], literals["REPLACEMENT"]
assert old.count(anchor) == 1
assert new.count(replacement) == 1
assert new == old.replace(anchor, replacement, 1)
broad = (ROOT.parent / "CANDIDATE_POLICY.py").read_text()
assert hashlib.sha256(broad.encode()).hexdigest() == "398c99f1095730ccfffe1ae799f3b0395f18c3c691a67709609505ffd6e043ef"
broad_condition = "if journal_body_size != 0 and journal_body_size <= 1024:"
narrow_condition = "if word_load(w, 1500040) == 0 and journal_body_size != 0 and journal_body_size <= 32:"
assert broad.count(broad_condition) == 1
assert broad.replace(broad_condition, narrow_condition, 1) == new
assert new.replace(narrow_condition, broad_condition, 1) == broad
hia_path = ROOT / "CANDIDATE_DRIVER.hepta"
hia_before = stamp(hia_path)
hia = pin(hia_path.read_bytes())
assert hia == {"bytes": 376461, "sha256": "cf190d253431fac254f92354d4f3389edd0a93bab93b2bf7d6105c86b7f9b40c", "git_blob": "c76d2d21e392ad024ddfd9fade4af4692414d048"}
assert stamp(hia_path) == hia_before
assert new.replace(replacement, anchor, 1) == old
def functions(text):
    tree = ast.parse(text)
    assert all(isinstance(n, ast.FunctionDef) for n in tree.body)
    assert len({n.name for n in tree.body}) == len(tree.body)
    return [(n.name, ast.get_source_segment(text, n)) for n in tree.body]
old_functions, new_functions = functions(old), functions(new)
assert len(old_functions) == 73
assert [n for n, _ in old_functions] == [n for n, _ in new_functions]
changed = [a[0] for a, b in zip(old_functions, new_functions) if a[1] != b[1]]
assert changed == ["journal"]
for name, expected in literals["ORIGINAL_FUNCTIONS"].items():
    assert hashlib.sha256(dict(old_functions)[name].encode()).hexdigest() == expected
old_journal, new_journal = dict(old_functions)["journal"], dict(new_functions)["journal"]
assert new_journal.replace(replacement, anchor, 1) == old_journal
unchanged = {name: pin(value.encode()) for name, value in old_functions if name != "journal"}
required = ["advance", "node", "dispatch", "resume", "result_partition", "archive_count", "archive_memory", "archive_file", "archive_step", "archive_ready", "archive_hash", "copyw", "reading", "writing_at", "transfer", "failed", "finish"]
assert all(name in unchanged for name in required)
source_start = 2097152
scratch_start = 62064
max_small = 32
max_body = 128 * 8 + 1048576
assert max_body < 2**64
assert 62000 + 64 == scratch_start
assert scratch_start + max_small == 62096 < 65000 < 65536
assert scratch_start + max_small < source_start
assert source_start + max_small < 4194304
assert 64 + max_small == 96 < 16384
assert "put(w, 1501200, 0)" in new_journal.split("journal_body_size =", 1)[0]
assert "return archive_memory(s, o, w, 62000, 64 + journal_body_size, 1002)" in new_journal
assert "return reading(o, w, word_load(w, 1500200), 62064, 64, 0, 1003)" in new_journal
assert old_journal.split("    if p == 1001:", 1)[1] == new_journal.split("    if p == 1001:", 1)[1]
archive_lines = texts["../inputs/archive.py"].splitlines()
start = next(i for i, line in enumerate(archive_lines) if line.startswith("def journal_bytes("))
end = next((i for i in range(start + 1, len(archive_lines)) if archive_lines[i].startswith("def ")), len(archive_lines))
archive_parser = "\n".join(archive_lines[start:end]) + "\n"
assert "while at < size:" in archive_parser
assert "put(w,2056,get(w,12032)*8+get(w,12040)+get(w,12048))" in archive_parser
assert "put(w,2048,0)" in archive_parser
after = {}
for name in EXPECTED:
    path = ROOT / name
    prior = stamp(path)
    actual = pin(path.read_bytes())
    assert stamp(path) == prior
    after[name] = {"content": actual, "physical": prior}
assert before == after
result = {
    "schema": "hepta.audit.small-journal-static-peer-review.v1",
    "candidate_hia_git_blob": "c76d2d21e392ad024ddfd9fade4af4692414d048",
    "prior_broad_source_commit": "6580ed32a692a866a9b17cf4e5de0016149a3560",
    "source_prefix": "docs/audit/evidence/native-cold-small-record-coalescing-38b4/short-arguments-v2/",
    "status": "STATIC_GO_FOR_BOUNDED_NATIVE_AB_ONLY",
    "native_executed": False,
    "product_gate_executed": False,
    "existing_model_tests_rerun": False,
    "only_narrow_selection_differs_from_broad": True,
    "candidate_hia": hia,
    "broad_negative_not_promoted": True,
    "narrow_native_performance_qualification_granted": False,
    "full_functions": 73,
    "changed_functions": changed,
    "complete_forward_and_inverse": True,
    "unchanged_functions": unchanged,
    "before": before,
    "after": after,
    "guards": {
        "workspace_bytes": 4194304,
        "argument_count_maximum": 128,
        "payload_maximum": 1048576,
        "full_body_maximum": max_body,
        "coalesced_body_range": [1, 32],
        "coalesced_payload_bytes": 0,
        "admitted_selected_argument_counts": [1, 2, 3, 4],
        "destination_half_open": [62064, 62096],
        "source_half_open_maximum": [2097152, 2097184],
        "coalesced_prefix_maximum": 96,
        "original_archive_chunk_maximum": 16384,
        "sha_control_byte": 65536,
        "sha_input_start": 65537,
        "original_phase_1001_and_later_complete_bytes_unchanged": True,
        "result_partition_flag_cleared_before_prefix": True,
        "prefix_consumed_before_result_header_reuses_scratch": True,
        "first_failed_r_guard_unchanged": True,
        "short_io_and_eintr_handlers_unchanged": True,
        "final_fsync_hash_readback_and_64byte_receipt_unchanged": True,
        "existing_deadline_expressions_unchanged": True
    },
    "unchanged_archiver_parser": pin(archive_parser.encode()),
    "analysis": [
        "At 1000, result partitioning is disabled. The combined 64+body prefix is copied into archive scratch by unchanged phase 1100 before compression, hashing or external writes; the new source and destination ranges are disjoint.",
        "The pending continuation changes from 1001 to 1002 only for zero-payload body sizes 8, 16, 24 and 32. Phase 1002 reads any result header into the reused scratch only after the entire combined prefix has completed the original archive loop.",
        "The original archiver parser accumulates a 64-byte logical header, then consumes declared argument, payload and result lengths across chunk boundaries. It accepts a header and body in the same decompressed chunk.",
        "The unchanged native archive loop decodes and compares each packed chunk, hashes actual emitted bytes, handles short I/O, and finally rereads the complete physical journal before its success receipt."
    ],
    "qualification_limits": [
        "This is a static peer review of the exact frozen full source. The transform itself pins four functions; its guard is not a qualification for arbitrary modified helper functions or callers.",
        "Coalescing changes physical chunks, cache behavior and partial-write failure traces. Logical byte equality on successful paths is the claimed relation; identical failure trajectories are not established.",
        "Existing Python prefix models do not execute result production or native codecs. Their chunk-count reduction is not a measured runtime improvement.",
        "The narrower predicate has no inherited performance qualification from the broader failed component result.",
        "Native generation, old/new actual driver execution, separate physical journal receipts, complete logical decoded-byte comparison and unchanged native archiver consumption remain the A/B observer's responsibility.",
        "No full-cold, current1913 supplier, installed rebuild, performance threshold or formal safety qualification is granted."
    ],
}
OUT.mkdir(parents=True, exist_ok=True)
encoded = (json.dumps(result, ensure_ascii=False, sort_keys=True, indent=2) + "\n").encode()
(OUT / "RESULT.json").write_bytes(encoded)
print(json.dumps({"output": str(OUT / "RESULT.json"), "result": pin(encoded), "status": result["status"], "unchanged_functions": len(unchanged), "before_after_equal": before == after}, sort_keys=True))
