"""Recalculate portable scalar answers without loading the compiler or running binaries."""
from hashlib import sha256
import json
from pathlib import Path


HERE = Path(__file__).resolve().parent


def answers():
    for width in (8, 32, 64):
        modulus = 1 << width
        m = modulus - 1
        values = range(256) if width == 8 else sorted({
            0, 1, 2, 3, 127, 128, 255, 256, m // 3, m // 3 + 1, m // 2,
            m // 2 + 1, m - 2, m - 1, m,
        })
        for slope, intercept in ((1, -1), (3, -3), (3, -4)):
            for n in values:
                yield (slope * n + intercept) % modulus
    m = (1 << 64) - 1
    inputs = [[0] * 6, list(range(1, 7)), [m] * 6]
    inputs.extend([[m if i == column else 0 for i in range(6)] for column in range(6)])
    for args in inputs:
        yield sum(v * 17 ** (5 - i) for i, v in enumerate(args)) & m
    yield 0xfedcba9876543210


def main():
    summary = json.loads((HERE / "summary.json").read_text())
    raw = (HERE / "cases.stdout").read_bytes()
    expected = "".join(f"case {i} {v:016x}\n" for i, v in enumerate(answers())).encode()
    if raw != expected or sha256(raw).hexdigest() != summary["common_case_lines_sha256"]:
        raise ValueError("unexpected portable results or digest")
    rows = len(raw.splitlines())
    if rows != 868 or summary["logical_calls_per_target"] != rows:
        raise ValueError("incorrect expected row count")
    targets = summary["targets"]
    if {t["mode"] for t in targets} != {
        "linux-x86_64-reference", "macos-arm64-scalar-object-hosted",
        "android-arm64-scalar-object-hosted",
    } or len(targets) != 3:
        raise ValueError("incorrect target inventory")
    if (any(t["case_rows"] != rows or t["status"] != "PASS" for t in targets)
            or summary["total_logical_calls"] != len(targets) * rows):
        raise ValueError("inconsistent target summary")
    fixtures = (HERE / 'fixtures.json').read_bytes()
    if len(json.loads(fixtures)) != 22 or sha256(fixtures).hexdigest() != summary['fixture_map_sha256']:
        raise ValueError("fixture identity")
    for t in targets:
        for key in ('commit', 'tree', 'source_manifest_sha256', 'fixture_map_sha256'):
            if t[key] != summary[key]:
                raise ValueError("mismatched target " + key)
        if t['case_lines_sha256'] != summary['common_case_lines_sha256']:
            raise ValueError("case digest")
        if t['files'] != summary['tracked_files'] or t['fixture_files'] != 22:
            raise ValueError("manifest inventory")
        if not t['observation']['all_expected_results'] or t['observation']['programs'] != 11:
            raise ValueError("program evidence")
        if t['mode'] != 'linux-x86_64-reference' and (t['mapping_rows'], t['text_rows']) != (22, 22):
            raise ValueError("ARM observations")
        if t['mode'].startswith('android') and not all(t[key] for key in (
                'device_binding_stable', 'device_cleanup_confirmed', 'device_execution_terminal_observed',
                'device_observer_hash_stable')):
            raise ValueError("Android completion")
    print("868 common answers verified, 3 target summaries and 22 fixture hashes consistent")


if __name__ == "__main__":
    main()
