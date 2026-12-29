"""Check the HIA keyword author against a cold B3 and an independent layout."""
import argparse
from hashlib import sha256
import json
from pathlib import Path
from struct import pack
import subprocess
import sys

ROOT = Path.cwd()
HERE = Path(__file__).resolve().parent
BASE = ROOT / "examples/hia_bootstrap"
sys.path.insert(0, str(ROOT))
from tools.build_hia_json_preflight import admit_cold_build, current_sources
from tools.qualify_hia_selfhost import compile_stage
from tools.hia_selfhost_names import profile_source
from hepta.hia_agent_assembly import assemble_program, render_assembly


def require(condition, reason):
    if not condition:
        raise ValueError(reason)


def digest(raw):
    return sha256(raw).hexdigest()


def identity(raw):
    return {"bytes": len(raw), "sha256": digest(raw)}


def run(exe, data, status=0):
    result = subprocess.run([exe], input=data, capture_output=True, timeout=20, env={"PATH": ""})
    require(result.returncode == status and not result.stderr
            and bool(result.stdout) == (status == 0), "unexpected result for " + exe.name)
    return result.stdout


def controls(author, fmt, words):
    first, rest = words.split(b"\n", 1)
    cases = {
        "duplicate": fmt + b"fn\n" + rest,
        "empty_word": fmt + b"\n" + rest,
        "too_long": fmt + b"x" * 33 + b"\n" + rest,
        "illegal_character": fmt + first + b" \n" + rest,
        "missing_last_lf": fmt + words[:-1],
        "too_few": fmt + rest,
        "too_many": fmt + words + b"more\n",
        "missing_separator": fmt[:-2] + words,
        "empty_template": b"@" + fmt + words,
        "long_template": fmt.replace(b"@fn f@", b"@" + b"x" * 97 + b"@", 1) + words,
    }
    for data in cases.values():
        run(author, data, 2)
    return sorted(cases)


def expected(words):
    items = words.splitlines()
    require(len(items) == len(set(items)) == 103, "wrong word count")
    require(all(1 <= len(w) <= 32 and w.isascii() for w in items), "invalid word")
    rows = sorted(enumerate(items, 300), key=lambda row: len(row[1]))
    header = pack("<8s7Q", b"HIAKWT01", 1, 1016592, 1022128, 33, 103, 48, 32)
    buckets = b"".join(pack("<2Q", 1017184 + 48 * sum(len(w) < n for w in items),
                            sum(len(w) == n for w in items)) for n in range(33))
    records = b"".join(pack("<2Q32s", len(w), token, w) for token, w in rows)
    table = header + buckets + records
    require(len(table) == 5536, "wrong table length")
    return table


def check_layout(out, label, b3, compiler, code, words, wrapper):
    require(render_assembly(assemble_program(code)).encode() == code, "noncanonical assembly")
    require(code.count(b'{"function":"f7"}') == 693, "unexpected write count")
    probe = wrapper + code.split(b"\n", 1)[1]
    exe, _ = compile_stage(out, "probe_" + label, b3, probe)
    require(exe.read_bytes() == run(compiler, probe), "probe compilers disagree")
    exe.chmod(0o500)
    observed = run(exe, b"")
    table = expected(words)
    guard = b"\xa5"
    require(observed == guard * 1016592 + table + guard * ((1 << 20) - 1022128),
            "table or surrounding bytes differ")
    return {"source": identity(code), "probe": identity(exe.read_bytes()),
            "keywords": identity(words), "table": identity(table), "workspace": identity(observed)}


def observe(cold, pin, out):
    require(not out.is_relative_to(ROOT) and not out.is_relative_to(HERE), "external output required")
    raw = cold.read_bytes()
    require(digest(raw) == pin, "cold report differs")
    outer = json.loads(raw)
    nested_path = Path(outer["nested_report"])
    nested = nested_path.read_bytes()
    require(digest(nested) == outer["nested_report_sha256"], "nested report differs")
    last = json.loads(nested)["generations"][-1]
    b3 = Path(last["produced_image"])
    image = b3.read_bytes()
    require(last["case"] == "B3" and last["produced_sha256"] == digest(image), "B3 differs")
    admitted = admit_cold_build(image, raw)

    def source(name):
        path = BASE / (name + ".hepta")
        body = path.read_bytes()
        require(admitted[path.relative_to(ROOT).as_posix()] == digest(body), "source differs")
        return body

    inputs = {name: (HERE / name).read_bytes() for name in (
        "author.hepta", "format.hia.inc", "keywords.txt", "probe.hia.inc",
        "rebuild.sh", "input.sha256", "observe.py")}
    author = inputs["author.hepta"]
    require(render_assembly(assemble_program(author)).encode() == author, "author round trip failed")
    out.mkdir(mode=0o700)
    seed, _ = compile_stage(out, "seed", b3, profile_source(source("selfhost"), "selfhost_exec"))
    build = out / "native"
    child = subprocess.run(["/bin/sh", HERE / "rebuild.sh", seed, BASE, build], env={"PATH": ""},
                           capture_output=True, timeout=600, cwd=out)
    require(child.returncode == 0 and not child.stderr, "standalone source rebuild failed")
    for key in ("author.hepta", "format.hia.inc", "keywords.txt", "input.sha256"):
        require((build / key).read_bytes() == inputs[key], "staged inputs differ")
    compiler = build / "build/replay/keyword.elf"
    replay = build / "replay_author"
    native, _ = compile_stage(out, "native_author", b3, author)
    require(native.read_bytes() == replay.read_bytes() == (build / "author").read_bytes(),
            "author images differ")
    reference = source("selfhost_keyword_table")
    direct, _ = compile_stage(out, "table_reference", b3, reference)
    require((build / "replay.flat").read_bytes() == direct.read_bytes(), "table images differ")
    fmt, original = inputs["format.hia.inc"], inputs["keywords.txt"]
    tests = controls(replay, fmt, original)
    cases = {"reference": original,
             "same_length": original.replace(b"\ncall\n", b"\ncalk\n"),
             "length_32": original.replace(b"\ncall\n", b"\n" + b"x" * 32 + b"\n"),
             "swap_ids": original.replace(b"\nread\nwrite\n", b"\nwrite\nread\n")}
    layouts = {}
    for label, words in cases.items():
        code = run(replay, fmt + words)
        require((code == reference) == (label == "reference"), "unexpected source identity")
        if label == "reference":
            require(code == (build / "replay.hepta").read_bytes(), "replay source differs")
        layouts[label] = check_layout(out, label, b3, compiler, code, words, inputs["probe.hia.inc"])
    require(len({layout["table"]["sha256"] for layout in layouts.values()}) == len(cases),
            "table did not vary with word input")
    require(all((HERE / key).read_bytes() == value for key, value in inputs.items()),
            "local inputs changed")
    require(current_sources() == admitted and b3.read_bytes() == image and cold.read_bytes() == raw
            and nested_path.read_bytes() == nested, "cold inputs changed")
    require(not any(k.startswith("tools.generate_hia_") for k in sys.modules),
            "Python generator module present")
    return {"schema": "hepta.hia.keyword-author-observation.v1",
            "head": subprocess.check_output(["git", "rev-parse", "HEAD"], text=True).strip(),
            "cold_report_sha256": pin, "nested_report_sha256": digest(nested), "B3": identity(image),
            "admitted_files": len(admitted), "classic_seed": identity(seed.read_bytes()),
            "keyword_compiler": identity(compiler.read_bytes()),
            "inputs": {k: identity(v) for k, v in inputs.items()},
            "author_image": identity(replay.read_bytes()), "initializer_image": identity(direct.read_bytes()),
            "layouts": layouts, "guard_byte": 165, "refused_exit_2_empty_stdout": tests,
            "python_generator_modules_loaded_at_end": [], "default_changed": False,
            "native_author_part_of_cold_contract": False}


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--cold", type=Path, required=True)
    p.add_argument("--cold-pin", required=True)
    p.add_argument("--output", type=Path, required=True)
    args = p.parse_args()
    data = observe(args.cold.resolve(strict=True), args.cold_pin, args.output.resolve())
    print(json.dumps(data, sort_keys=True, indent=2))


if __name__ == "__main__":
    main()
