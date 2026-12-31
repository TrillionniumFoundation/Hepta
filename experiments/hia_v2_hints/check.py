"""Offline source-only acceptance, position and preview checks for hints.py."""
import argparse
from hashlib import sha256
import json
from pathlib import Path
import subprocess
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[1]))
from experiments.hia_v2_hints.hints import preview
from hepta.hia_agent_assembly import assemble_program, diagnose_assembly, render_assembly

OFFSET = """# 保留注释，每行末尾不变
hia-asm.v2 hepta.hia.program.v9 offset
exports(shift)
fn step(input:u8) -> (u8) effects() entry(go)
block go(*)
\tdelta:u8 = const 7  # +007 不是这里
\ttmp:u8 = int.add.wrap(input,delta)
\tret(tmp)
end
fn shift(n:u8) -> (u8) effects() entry(head)
block head(*)
\tout:u8 = call step(n) # 名称不可猜
\tret(out)
end
"""
CHOICE = """hia-asm.v2 hepta.hia.program.v8 choose
fn choose(n:u8) -> (u8) effects() entry(first)
block first(*)
  yes:bool = const true
  branch yes a(n) b(n)
block a(left:u8)
  ret(left)
block b(right:u8)
  ret(right)
end
"""
BASE = "bbe0079425dadb5cad491042700aba1f0f1d3bd1"


def digest(data):
    return sha256(data).hexdigest()


def require(ok, case):
    if not ok:
        raise AssertionError(case)


def variants():
    # Each row specifies the independently expected corrected spelling.
    v1 = render_assembly(assemble_program(OFFSET))
    alt = render_assembly(assemble_program(CHOICE))
    sample = OFFSET.replace("\n", "\r\n").replace("const 7", "const\u20037")
    sample = sample.replace("# 保留", "# 🧮 保留").replace(" # 名称", " # step(n) 名称")
    sample = sample.replace("不变\r\n", "不变\n", 1)
    yield "signed", sample, "\u20037", "\u2003+007", "literal", v1
    yield "zeros", OFFSET, "const 7", "const 0007", "literal", v1
    yield "boolean", CHOICE, "const true", "const True", "literal", alt
    yield "return_keyword", OFFSET, "ret(tmp)", "return(tmp)", "return", v1
    yield "v1_semicolon", v1, "ret(out)", "ret(out);", "separator", OFFSET
    yield "v2_semicolon", sample.replace("ret(out)", "ret(out) # ;"), \
        "ret(out)", "ret(out);", "separator", v1
    yield "call", sample, "= call step(n)", "= call steq(n)", "reference_function_reference", v1
    yield "argument", OFFSET, "step(n)", "step(k)", "reference_value_use", v1
    yield "unknown_name", sample, "input,delta", "input,delto", "reference_value_use", v1
    yield "missing_type", sample, "delta:u8", "delta", "reference_type", v1
    yield "params", CHOICE, "a(left:u8)", "a(*)", "reference_params", alt
    yield "return_args", CHOICE, "ret(left)", "ret()", "reference_return", alt
    yield "branch_args", CHOICE, "b(n)", "b()", "reference_arguments", alt
    yield "second_branch", CHOICE, "b(n)", "oops(n)", "reference_block_reference", alt
    yield "ssa", CHOICE, "b(right:u8)", "b(left:u8)", "reference_value_definition", alt
    yield "v1_entry", v1, "go(input:u8)", "go(*)", "v1_entry", OFFSET
    yield "v1_const", v1, 'const() {"value":7}', "const 7", "v1_const", OFFSET
    yield "v1_call", v1, 'call(n) {"function":"step"}', "call step(n)", "v1_call", OFFSET
    yield "v1_callee", v1, '"step"', r'"st\u0065q"', "reference_function_reference", OFFSET
    # The candidate retains the JSON string key, spacing and a v2 end-of-line comment.
    json_call = OFFSET.replace("call step(n)", r'call(n) {"funct\u0069on" : "step"}')
    yield "json_member", json_call, '"step"', '"st#ep"', "reference_function_reference", v1
    yield "end_lf", OFFSET, "ret(out)\nend\n", "ret(out)\n", "end", v1
    yield "end_crlf", sample, "ret(out)\r\nend\r\n", "ret(out)\r\n", "end", v1
    final = sample.rstrip("\r\n").replace("ret(out)\r\nend", "ret(out) # 末尾\r\nend")
    yield "end_no_lf", final, "# 末尾\r\nend", "# 末尾", "end", v1


def verify_case(case, original, old, new, rule, good):
    require(original.count(old) == 1, case)
    raw = original.replace(old, new, 1).encode()
    reference = good.encode()
    exp = digest(raw)
    result = preview(raw, expected_sha256=exp, reference=reference, show_source=True)
    require(result["status"] == "preview", (case, result))
    report = diagnose_assembly(raw, source_name="<stdin>")
    require(result["report"] == report and not report["accepted"], case)
    require(result["source_sha256"] == exp and result["reference_sha256"] == digest(reference), case)
    require(result["hint"]["rule"] == rule, case)
    span, patch = result["hint"]["target"], result["preview"]
    i, j = span["byte_start"], span["byte_end"]
    # Check offsets against original bytes, not against the renderer.
    left = raw[:i].decode().split("\n")
    require(span["line"] == len(left), case)
    require(span["column"] == len(left[-1]) + 1, case)
    require(span["byte_column"] == len(left[-1].encode()) + 1, case)
    require(patch["old"].encode() == raw[i:j], case)
    require(span["end_column"] == span["column"] + len(patch["old"]), case)
    require(span["end_byte_column"] == span["byte_column"] + j - i, case)
    proposed = raw[:i] + patch["new"].encode() + raw[j:]
    require(proposed == original.encode() == patch["source"].encode(), (case, patch))
    require(patch["source_sha256"] == digest(proposed), case)
    correct = assemble_program(reference)
    require(assemble_program(proposed).canonical_bytes == correct.canonical_bytes, case)
    require(patch["reference_core_bytes_equal"] is True and patch["core_sha256"] == correct.sha256,
            case)
    solo = preview(raw, expected_sha256=exp)
    if rule.startswith("reference_"):
        require(solo["preview"] is None, case)
    else:
        require(solo["preview"]["reference_core_bytes_equal"] is None, case)
        require("source" not in solo["preview"] and solo["preview"]["source_sha256"] == digest(proposed),
                case)
    if case in ("argument", "unknown_name"):
        wanted = b"k" if case == "argument" else b"delto"
        token = solo["hint"]["target"]
        require(solo["hint"]["rule"] == "unknown_value"
                and raw[token["byte_start"]:token["byte_end"]] == wanted, case)
    if case == "signed":
        require(span["byte_column"] == span["column"] + 2 and patch["old"] == "+007", case)
    return {"case": case, "code": report["diagnostic"]["code"], "rule": rule,
            "range": [span[key] for key in ("line", "column", "byte_column", "byte_start", "byte_end")]}


def no_preview():
    first = OFFSET.replace("const 7", "const +007").encode()
    alt = render_assembly(assemble_program(OFFSET)).encode()
    cases = {
        "accepted_v1": (alt, None, "accepted"),
        "accepted_v2": (OFFSET.encode(), None, "accepted"),
        "no_type": (OFFSET.replace("delta:u8", "delta").encode(), None, "hint"),
        "range": (OFFSET.replace("const 7", "const 257").encode(), alt, "hint"),
        "wrong_entry": (CHOICE.replace("a(left:u8)", "a(*)").encode(), None, "hint"),
        "two_errors": (first.replace(b"ret(out)", b"ret(out);"), alt, "candidate_rejected"),
        "wrong_core": (first, alt.replace(b'":7', b'":9'), "different_core"),
        "bad_reference": (first, b"?", "invalid_reference"),
        "unchanged_comments": (OFFSET.replace("const 7", "const 7 # const +007").encode(), None, "accepted"),
        "missing_args": (CHOICE.replace("b(n)", "b()").encode(), None, "unknown"),
        "ambiguous_uses": (OFFSET.replace("input,delta", "xx,yy").encode(), alt, "unknown"),
        "header": (first.replace(b"hia-asm.v2", b"hia-asm.v3"), alt, "unknown"),
        "binary": (first + b"\xff", None, "unknown"),
    }
    for case, (bad, ref, expected) in cases.items():
        result = preview(bad, expected_sha256=digest(bad), reference=ref)
        require(result["status"] == expected and result["preview"] is None, (case, result))
        require(result["report"] == diagnose_assembly(bad, source_name="<stdin>"), case)
    stale = preview(first + b" ", expected_sha256=digest(first))
    require(stale["status"] == "stale" and stale["report"] is None and stale["preview"] is None,
            "stale")
    return {**{k: v[-1] for k, v in cases.items()}, "changed_bytes": "stale"}


def existing():
    """Known corrected programs are references, never blind repair trials."""
    cases = HERE.parents[1] / "tests/fixtures/hia_source_locations/cases.json"
    data = cases.read_bytes()
    expected_sha = "edd0b6907d0f84aa2645a314a0ae25631569cb236df9de97349fe0a1789d1bfc"
    require(digest(data) == expected_sha, "source-location fixture revision")
    rows = json.loads(data)["cases"]
    result = {"cases_sha256": expected_sha, "unchanged_diagnostics": 0,
              "with_reference": {}, "without_reference": {}}
    for row in rows:
        identifier = row["id"]
        raw, ref = row["source"].encode(), row["corrected"].encode()
        original = diagnose_assembly(raw, source_name=identifier)
        require(not original["accepted"] and original["diagnostic"]["code"] == row["v1_code"],
                identifier)
        require(diagnose_assembly(ref)["accepted"], identifier)
        for key, known in (("without_reference", None), ("with_reference", ref)):
            report = preview(raw, expected_sha256=digest(raw), reference=known,
                             source_name=identifier, show_source=True)
            require(original == report["report"], identifier)
            result[key].setdefault(report["status"], []).append(identifier)
            if report["hint"] and "primary" in row["labels"]:
                t = report["hint"]["target"]
                require(any(t["byte_start"] >= s["start_byte"] and t["byte_end"] <= s["end_byte"]
                            for s in row["labels"]["primary"]), (key, identifier, t))
            if report["preview"]:
                proposed = report["preview"]["source"].encode()
                require(assemble_program(proposed).canonical_bytes == assemble_program(ref).canonical_bytes,
                        identifier)
                span = report["hint"]["target"]
                keys = "primary" if "primary" in row["labels"] else "allow"
                require(any(span["byte_start"] >= s["start_byte"] and span["byte_end"] <= s["end_byte"]
                            for s in row["labels"][keys]), (identifier, span, row["labels"]))
        result["unchanged_diagnostics"] += 1
    require(result["unchanged_diagnostics"] == 36, "expected all historical inputs")
    require(len(result["with_reference"]["preview"]) == 28, "historical preview count")
    require(len(result["without_reference"]["hint"]) == 22, "historical hint count")
    return result


def command(data, *args, status=0):
    result = subprocess.run([sys.executable, "-IB", str(HERE / "hints.py"), *args],
                            input=data, capture_output=True, timeout=20)
    require(result.returncode == status, result.stderr)
    return json.loads(result.stdout) if result.stdout else None


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--sample", choices=("literal", "call"))
    args = parser.parse_args()
    one = OFFSET.replace("const 7", "const +007").encode()
    pair = json.dumps({"source": OFFSET.replace("call step", "call steq"),
                       "reference": render_assembly(assemble_program(OFFSET))}).encode()
    if args.sample:
        sys.stdout.buffer.write(one if args.sample == "literal" else pair)
        return
    cases = [verify_case(*row) for row in variants()]
    stopped = no_preview()
    require(command(one, "--show-source")["preview"]["source"] == OFFSET, "raw stdin")
    require(command(pair, "--pair")["preview"]["reference_core_bytes_equal"], "paired stdin")
    require(command(one, "--expect", "0" * 64, status=2)["status"] == "stale", "stale stdin")
    require(command(b'{"source":"?","source":"?","reference":"?"}', "--pair", status=2) is None,
            "duplicate request key")
    require(command(b"." * (2 ** 20 + 1), status=2) is None, "source limit")
    result = {"reference_commit": BASE, "previews": cases, "withheld": stopped, "cli_checks": 5,
              "existing": existing()}
    print(json.dumps(result, sort_keys=True, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
