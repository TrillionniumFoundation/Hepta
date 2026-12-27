"""Replay the five reviewed plans offline. Only static bytes, no linking or execution."""

import base64
import builtins
from collections import Counter
import gzip
from hashlib import sha256
import json
import os
from pathlib import Path
import random
import struct
import sys

HERE = Path(__file__).resolve().parent
LOCK = "fc70e0601214955a34ddcd287ab850ea06ae6dd0e14fed8b7b57c7ff8186c106"
NAMES = (
    "wsp_clock_select",
    "wsp_quality_gate",
    "wsp_local_fosd_select",
    "weighted",
    "merge_bits",
)
UINT64 = (1 << 64) - 1


def sha(b):
    return sha256(b).hexdigest()


def wire(q):
    return json.dumps(q, sort_keys=True, separators=(",", ":")).encode()


def require(ok, reason):
    if not ok:
        raise ValueError(reason)


def checked(path, pin):
    require(path.is_file() and path.resolve(strict=True) == path, "regular file")
    b = path.read_bytes()
    require(sha(b) == pin, "file identity")
    return b


def setup(roots):
    global core, encoder, decode, machine, Arm64ObjectUnsupported
    require(
        __debug__
        and sys.flags.isolated
        and sys.flags.no_site
        and sys.dont_write_bytecode
        and sys.version_info[:2] == (3, 12),
        "CPython 3.12 -I -S -B",
    )
    require(
        not any(k.startswith(("HIA_", "HEPTA_")) for k in os.environ),
        "ambient selector",
    )
    sys.pycache_prefix = os.devnull
    root, z, c = [Path(p).resolve(strict=True) for p in roots]
    os.environ.clear()
    os.environ.update(
        PATH="/usr/bin:/bin",
        LC_ALL="C",
        HOME="/dev/null",
        GIT_OPTIONAL_LOCKS="0",
        GIT_ALLOW_PROTOCOL="",
        GIT_NO_LAZY_FETCH="1",
        GIT_NO_REPLACE_OBJECTS="1",
        GIT_CONFIG_GLOBAL="/dev/null",
        GIT_CONFIG_NOSYSTEM="1",
        GIT_TERMINAL_PROMPT="0",
        GIT_CONFIG_COUNT="2",
        GIT_CONFIG_KEY_0="core.fsmonitor",
        GIT_CONFIG_VALUE_0="false",
        GIT_CONFIG_KEY_1="core.hooksPath",
        GIT_CONFIG_VALUE_1="/dev/null",
    )
    lock = json.loads(checked(HERE / "dependencies.json", LOCK))
    pins = lock["source"]
    checked(root / "tools/hia_core_source_identity.py", pins["helper"])
    sys.path.append(str(root))
    from tools.hia_core_source_identity import _source_state

    def verify():
        d = _source_state()
        require(
            d["head"] == pins["head"]
            and d["tree"] == pins["tree"]
            and d["status"] == ""
            and len(d["files"]) == pins["count"]
            and sha(wire(d["files"])) == pins["inventory_sha256"],
            "checkout",
        )
        for folder, key in ((z, "z3"), (c, "cvc5")):
            for file, pin in lock[key]["files"].items():
                checked(folder / file, pin)
        for file, pin in lock["samples"].items():
            checked(HERE / file, pin)
        checked(HERE / "cases.json.gz", lock["vectors"])

    verify()
    builtins.Z3_LIB_DIRS = [str(z / "z3/lib")]
    sys.path.extend([str(HERE), str(z), str(c)])
    import core
    import encoder
    import decode
    import machine
    from hepta.hia_arm64_object_format import Arm64ObjectUnsupported

    require(
        core.z.get_version_string() == lock["z3"]["version"]
        and core.cvc5.__version__ == lock["cvc5"]["version"],
        "solver versions",
    )
    return verify, pins["head"]


def check_cases(name, forms, archive):
    if name in archive:
        rows = archive[name]
        origin = "frozen_wsp_workload"
    else:
        origin = "seeded_and_edges"
        width = 4 if name == "weighted" else 3
        r = random.Random(0x4865707461 + width)
        words = [0, 1, 2, (1 << 63) - 1, 1 << 63, UINT64]
        args = [[r.getrandbits(64) for _ in range(width)] for _ in range(4096)]
        args.extend(
            [
                [words[(i + j) % len(words)] for j in range(width)]
                for i in range(len(words))
            ]
        )
        rows = [
            [
                a,
                (
                    (a[0] * a[1] + a[2] - a[3]) & UINT64
                    if name == "weighted"
                    else (a[0] & a[2]) | a[1]
                ),
            ]
            for a in args
        ]
    for values, expected in rows:
        actual, _ = machine.evaluate(forms, values)
        require(actual == expected, "concrete register model")
    return dict(origin=origin, matched=len(rows), input_output_sha256=sha(wire(rows)))


def verify_case(name, archive, plan_id):
    src = core.read_source((HERE / "samples" / (name + ".hepta")).read_text())
    canonical = core.read_source(src.normalized["source"])
    plan = (HERE / "samples" / (plan_id + ".plan")).read_text()
    body, steps = encoder.emit(src, plan)
    require(
        (body, steps) == encoder.emit(src, plan) == encoder.emit(canonical, plan),
        "canonical and repeated emit",
    )
    require(name == src.fn["name"], "entry")
    objects = {}
    records = {}
    first = None
    for target in encoder.TARGETS:
        blob = encoder.wrap(body, name, target)
        observed, binding = encoder.bind(blob, name, target)
        require(
            blob == encoder.wrap(body, name, target) and observed == body,
            "object binding",
        )
        forms, listing = decode.inspect(observed, steps)
        if first is None:
            first = forms, listing
        require((forms, listing) == first, "different target listing")
        records[target] = binding
        objects[target] = blob
    require(
        objects[encoder.LINUX] == objects[encoder.ANDROID]
        and len(set(objects.values())) == 4,
        "ELF platform neutrality",
    )
    # Five separately bound sections, all identical. Prove the shared body once.
    forms, listing = first
    proof, ledger = machine.prove(src, forms, steps, listing)
    cases = check_cases(name, forms, archive)
    origins = {p: src.locations[p] for p in sorted({core.RET, *src.paths.values()})}
    receipt = dict(
        name=name,
        source_sha256=core.sha(src.source),
        canonical_sha256=core.sha(canonical.source),
        core_sha256=src.normalized["core_sha256"],
        plan_sha256=sha(plan.encode()),
        text_sha256=sha(body),
        text_bytes=len(body),
        instructions=len(forms),
        actual_reader="AArch64 bit fields and LLVM 19.1.7",
        proof=proof,
        object_bindings=records,
        concrete_model=cases,
        ledger_sha256=sha(wire(ledger)),
        origins_sha256=sha(wire(origins)),
        direct=sum(r["direct"] is not None for r in ledger),
        producers=dict(Counter(step["producer"] for step in steps)),
    )
    return (
        receipt,
        dict(instructions=ledger, origins=origins),
        objects,
        (src, plan, body, steps),
    )


def controls(material, objects):
    errors = {}

    def rejected(label, code, task):
        try:
            task()
        except core.Reject as exc:
            got = exc.details["code"]
        except Arm64ObjectUnsupported:
            got = "object_profile"
        else:
            raise ValueError("control unexpectedly passed: " + label)
        require(got == code, f"{label}: got {got} expected {code}")
        errors[label] = got

    clock, quality, fosd, weighted, merge = NAMES
    src, plan, body, steps = material[clock]

    def edit(name, a, b):
        s, p, _, _ = material[name]
        require(a in p, "control text")
        code, acts = encoder.emit(s, p.replace(a, b, 1))
        forms, listing = decode.inspect(code, acts)
        machine.prove(s, forms, acts, listing)

    for label, code, a, b in [
        ("wrong header", "identity", "aapcs64", "sysv-amd64"),
        ("wrong core", "identity", src.normalized["core_sha256"], "0" * 64),
        ("wrong parameter", "identity", "bind actual_tick x2", "bind actual_tick x3"),
        ("bad operation", "unknown_instruction", "cmp x2 x3", "ldr x2 x3"),
        ("undefined flags", "flags", "cmp x2 x3", "csel.eq x2 x2 x3"),
        ("uninitialized", "uninitialized", "cmp x2 x3", "cmp x2 x11"),
        ("missing anchor", "anchor", "=> same_tick", "=> unknown"),
        ("noncompare", "predicate_anchor", "=> same_tick", "=> parent_word"),
        ("false claim", "not_equivalent", "=> same_tick", "=> actual_valid"),
        ("clock upper boundary", "not_equivalent", "csel.ls", "csel.lo"),
        ("clock mismatch", "not_equivalent", "csel.eq", "csel.ne"),
        ("dead support", "unused_support", "ret\n", "bic x12 x0 x0 => -\nret\n"),
        ("missing ret", "terminal", "ret\n", ""),
        ("inline ret", "anchor", "cmp x2 x3", "ret"),
        ("unknown constant", "literal", "@last_tick", "@nonexistent"),
        ("branch", "unknown_instruction", "cmp x2 x3", "bl x2 x3"),
    ]:
        rejected(label, code, lambda: edit(clock, a, b))
    for r in ("x8", "x18", "x19", "x29", "x30", "sp", "xzr"):
        rejected(
            "destination " + r,
            "register",
            lambda: edit(clock, "csel.eq x1 ", "csel.eq " + r + " "),
        )
    for label, code, name, a, b in [
        (
            "missing negative zero",
            "not_equivalent",
            fosd,
            "csel.eq x2 xzr",
            "csel.eq x2 x2",
        ),
        (
            "bad mean zero",
            "not_equivalent",
            fosd,
            "csel.eq x7 x0 x7",
            "csel.eq x7 x7 x7",
        ),
        ("action scope", "not_equivalent", fosd, "csel.ne x7", "csel.eq x7"),
        ("immediate truncation", "imm12", fosd, "cmp.i x4 @one", "cmp.i x4 @sign"),
        (
            "bit position",
            "not_equivalent",
            quality,
            "x10 6 => status",
            "x10 5 => status",
        ),
        (
            "invalid shift",
            "numeric_range",
            quality,
            "x10 6 => status",
            "x10 64 => status",
        ),
        ("wrong infinity half", "halfword", quality, "@infinity 48", "@infinity 32"),
        (
            "wrong addend",
            "not_equivalent",
            weighted,
            "x1 x2 => total",
            "x1 x3 => total",
        ),
        ("wrong mask", "not_equivalent", merge, "ands x0 x2", "ands x0 x1"),
    ]:
        rejected(label, code, lambda: edit(name, a, b))

    def word(i, value):
        return body[: i * 4] + struct.pack("<I", value) + body[(i + 1) * 4 :]

    for label, code, mutated in [
        (
            "altered physical register",
            "wrong_form",
            word(0, int.from_bytes(body[:4], "little") ^ (1 << 16)),
        ),
        ("ret first", "single_return", word(0, 0xD65F03C0)),
        ("memory word", "unsupported_word", word(0, 0xF9400000)),
        ("wrong return target", "unsupported_word", word(4, 0xD65F0000)),
        (
            "platform register",
            "unavailable_register",
            word(1, int.from_bytes(body[4:8], "little") & ~31 | 18),
        ),
        ("short body", "steps", body[:-1]),
    ]:
        rejected(label, code, lambda: decode.inspect(mutated, steps))
    linux, android, mac, ios, sim = encoder.TARGETS
    bundle = objects[clock]
    for a, b in ((mac, ios), (ios, sim), (sim, ios), (mac, linux), (android, sim)):
        rejected(
            a + " vs " + b, "object_profile", lambda: encoder.bind(bundle[a], clock, b)
        )
    rejected(
        "foreign export",
        "object_profile",
        lambda: encoder.bind(bundle[mac], quality, mac),
    )
    rejected(
        "unsupported ABI",
        "target",
        lambda: encoder.bind(bundle[linux], clock, "windows-arm64"),
    )
    for label, t, at in (
        ("ELF machine", linux, 18),
        ("Mach minimum", ios, 196),
        ("Mach section flags", mac, 168),
        (
            "ELF section flags",
            android,
            int.from_bytes(bundle[android][40:48], "little") + 64 + 8,
        ),
    ):
        changed = bytearray(bundle[t])
        changed[at] ^= 1
        rejected(
            label, "object_profile", lambda: encoder.bind(bytes(changed), clock, t)
        )
    # Object checks cannot identify changes to otherwise valid instruction payloads.
    altered = bytearray(bundle[android])
    altered[64 + 2] ^= 1
    changed, _ = encoder.bind(bytes(altered), clock, android)
    rejected(
        "valid ELF changed operand",
        "wrong_form",
        lambda: decode.inspect(changed, steps),
    )
    rejected(
        "wrong fallback NZCV",
        "not_equivalent",
        lambda: edit(clock + "_ccmp", "@last_tick 2", "@last_tick 0"),
    )
    rejected(
        "NZCV width",
        "numeric_range",
        lambda: edit(clock + "_ccmp", "@last_tick 2", "@last_tick 16"),
    )
    return errors


def main(paths, mode):
    verify, head = setup(paths)
    archive = json.loads(gzip.decompress((HERE / "cases.json.gz").read_bytes()))
    require(set(archive) == set(NAMES[:3]), "workload set")
    records, origins, objects, material = {}, {}, {}, {}
    for name in (*NAMES, NAMES[0]):
        key = name if name not in records else name + "_ccmp"
        records[key], origins[key], objects[key], material[key] = verify_case(
            name, archive, key
        )
    a, b = records[NAMES[0]], records[NAMES[0] + "_ccmp"]
    require(
        a["source_sha256"] == b["source_sha256"]
        and a["core_sha256"] == b["core_sha256"]
        and a["text_bytes"] == 20
        and b["text_bytes"] == 16
        and a["concrete_model"] == b["concrete_model"],
        "alternate clock",
    )
    errors = controls(material, objects)
    payload = {
        name: {t: base64.b64encode(raw).decode() for t, raw in by_target.items()}
        for name, by_target in objects.items()
    }
    packed = {"objects": payload, "maps": origins}
    bundle = wire(packed)
    compressed = gzip.compress(bundle, mtime=0)
    if mode != "--archive":
        saved = (HERE / "objects.json.gz").read_bytes()
        require(gzip.decompress(saved) == bundle, "archived bytes and maps")
    summary = dict(
        hepta=head,
        targets=list(encoder.TARGETS),
        sources=len(NAMES),
        plans=len(records),
        objects=len(records) * len(encoder.TARGETS),
        distinct_object_files=len(
            {b for group in objects.values() for b in group.values()}
        ),
        wsp_cases=sum(len(v) for v in archive.values()),
        cases_before_alternate=sum(
            records[k]["concrete_model"]["matched"] for k in NAMES
        ),
        total_modeled_evaluations=sum(
            r["concrete_model"]["matched"] for r in records.values()
        ),
        total_instructions_per_target=sum(r["instructions"] for r in records.values()),
        total_assertions=sum(r["proof"]["assertions"] for r in records.values()),
        negative_count=len(errors),
        negative=errors,
        uncompressed_archive_sha256=sha(bundle),
        rules=records,
        linked=False,
        executed=False,
        deployed=False,
    )
    verify()
    sys.stdout.buffer.write(
        compressed if mode == "--archive" else wire(summary) + b"\n"
    )


if __name__ == "__main__":
    require(
        len(sys.argv) == 4 or len(sys.argv) == 5 and sys.argv[4] == "--archive",
        "usage: HEPTA_ROOT Z3_ROOT CVC5_ROOT [--archive]",
    )
    main(sys.argv[1:4], sys.argv[4] if len(sys.argv) == 5 else "")
