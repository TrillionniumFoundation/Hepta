"""Raw HIA source composition and bounded specialization with one retained compiler."""
import argparse
from hashlib import sha256
import json
import os
from pathlib import Path
import sys
import tempfile

HERE = Path(__file__).resolve().parent
SOURCES = {
    "compose.hepta": "ee5872e446c2141bd946afc480ef6a1d0e726447760c33cd89dec2098a13ca10",
    "clamp.hepta": "4277d2e498b381d076889df50d8a1c3714e25777119e53c6113391889e92a3bb",
}
UPSTREAM = {
    "run_seed.py": "9d1b676c2179e1842c45dbfec45f602ee4f1c797232f44011e09012b685fe116",
    "programs.py": "887438f8f4bc5b45be3e03df13cecaec0442b975cbcd79000ad1f9161c2fd6f7",
    "standalone.json": "1ee7608cafbeb3043d0786338b8a4d0a2fd7978b3a676c8471ac6e021c83a168",
}
FRAMES = {
    "adapter": "ba385bd1beb49c9067a39ab4bd24c247f387ea743d6658a35c676ff81c6cf747",
    "exec_packer": "7fc8a52b1ad856871306fb393587552fcd6768e1506029426604237995e006b2",
    "closed": "191ceb9d69742b3dcd62b02127738feab18f51a2b426719f982d10ff50be3cec",
    "rebuild": "212922954a5c8bda897366e01648418f205a0533bd54685a3f4bb72121bc99ff",
    "handoff": "b5175a6141355d6fe28f3633ddaa4fe13647b264181b08cccb65247402b377ac",
    "basic": "5b4e0f484a9a197387b8f1f90117474d22eb53c2cd96e5acc0f173099c16cc9b",
    "extended": "d62a9843e56283ca8e9fb4f9df432fd925339694d2fb8204f130f8a7cb3a2450",
}
COMPOSER = "7880c315896a5fdadaa5f617733f96ce9b57211167b71d276e3585546269e609"
BASELINE = "2a83916c0d2b89edd244f7318fbe7eb5a628179dc0f318b790ce271e2e8ec857"
MATRIX = "732e3b5b346d28ce69b166b8fd5ec18128f59f5d2510507c312a2a8d7dcce669"
BYTE = 935


def digest(raw):
    return sha256(raw).hexdigest()


def compact(data):
    return json.dumps(data, sort_keys=True, separators=(",", ":")).encode()


def require(ok, reason):
    if not ok:
        raise ValueError(reason)


def setup(root):
    previous = root / "experiments/hia_worker_public_f0/standalone"
    require({name: digest((previous / name).read_bytes()) for name in UPSTREAM} == UPSTREAM,
            "changed prior experiment")
    sys.path.insert(0, str(previous))
    import run_seed
    require(run_seed.HERE == previous, "wrong previous driver")
    v = run_seed.prior(root)
    record = json.loads((previous / "standalone.json").read_bytes())
    return run_seed, v, record


def materials(root, v):
    base = root / "experiments/hia_worker_public_f0"
    closed = base / "closed_compiler"
    first = base / "standalone"
    files = v.subjects(root)
    return files, {
        "adapter": [files["core_admission_cli_packer"]],
        "exec_packer": [files[v.PACKER]],
        "closed": [(closed / "closed-entry.hepta.inc").read_bytes(), files["sha256"],
                   files["assembly_core_frontend"], (closed / "object-tag.hepta.inc").read_bytes(),
                   (closed / "match.hepta.inc").read_bytes()],
        "rebuild": [(closed / "rebuild-entry.hepta.inc").read_bytes(), files["sha256"],
                    (closed / "match.hepta.inc").read_bytes()],
        "handoff": [(first / "handoff.hepta.inc").read_bytes(), files["sha256"],
                    (closed / "match.hepta.inc").read_bytes()],
        "basic": [(first / "exec-tag.hepta.inc").read_bytes()],
        "extended": [(first / "exec-tag.hepta.inc").read_bytes(), (first / "extend.hepta.inc").read_bytes()],
    }


def call(work, executable, pin, data, *, refusal=False):
    from tools.hia_selfhost_native_observer import execute
    from tools.qualify_hia_selfhost_cli import inspect_executable
    require(digest(executable) == pin, "wrong sealed executable")
    inspect_executable(executable)
    p = execute(executable, data, cwd=work, timeout=10, _sealed_stdin=True)
    require(p.returncode == (2 if refusal else 0) and not p.stderr and (not refusal or not p.stdout),
            "unexpected HIA result for " + digest(data))
    return p.stdout


def assemble_tools(work, tool, roster, expected, *, controls):
    files, inputs = roster
    selected = dict(files)
    records = {}
    for name, parts in inputs.items():
        # Only whole raw input files, with the actual HIA output prepended for the two policy variants.
        raw = (selected["closed"] if name in ("basic", "extended") else b"") + b"".join(parts)
        require(digest(raw) == FRAMES[name], "different input " + name)
        result = call(work, tool, COMPOSER, raw)
        require(digest(result) == expected[name], "different composed source " + name)
        selected[name] = result
        records[name] = [digest(raw), len(raw), digest(result), len(result)]
        if controls:
            bad = bytearray(raw)
            bad[len(raw)//2] ^= 1
            call(work, tool, COMPOSER, bytes(bad), refusal=True)
            call(work, tool, COMPOSER, raw[:-1], refusal=True)
    require({k: digest(raw) for k, raw in selected.items()} == expected, "incomplete prior roster")
    return selected, records


def clamp(work, seed, tool, template, old):
    from hepta.hia_agent_assembly import assemble_program
    from tools.qualify_hia_selfhost_cli import inspect_executable
    base = assemble_program(template)
    products, inventory = [], []
    for value in range(256):
        raw = call(work, tool, COMPOSER, template + bytes([value]))
        checked = assemble_program(raw)
        control = base.as_dict()
        op = control["functions"][0]["blocks"][0]["ops"][-1]
        require(op["op"] == "const" and op["out"] == [{"name": "threshold", "type": "u8"}],
                "unexpected specialization slot")
        op["attrs"]["value"] = value
        require(checked.as_dict() == control, "only the threshold may vary")
        image = call(work, seed, old.SEED, raw)
        require(len(image) == 1722 and image[BYTE-2:BYTE] == b"\x48\xb8" and image[BYTE] == value
                and digest(image[:BYTE] + b"\0" + image[BYTE+1:]) == BASELINE, "non-immediate change")
        inspect_executable(image)
        inventory.append([value, digest(raw), checked.sha256, digest(image)])
        products.append(image)
    require(digest(compact(inventory)) == MATRIX, "unreviewed full variant matrix")
    # No generated variant runs before its complete source, Core and ELF matrix passes.
    values = bytes(range(256))
    aggregate = sha256()
    for i, image in enumerate(products):
        result = call(work, image, inventory[i][-1], values)
        require(result == bytes(min(x, i) for x in values), "wrong clamp behavior")
        aggregate.update(result)
        call(work, image, inventory[i][-1], values[:-1], refusal=True)
    for pos in (0, len(template)//2, len(template)-1):
        changed = bytearray(template)
        changed[pos] ^= 1
        call(work, tool, COMPOSER, bytes(changed) + b"\0", refusal=True)
    return {"inventory_sha256": MATRIX, "output_sha256": aggregate.hexdigest(), "programs": 256,
            "different_source_count": len({r[1] for r in inventory}), "different_elf_count": len(set(products)),
            "immediate_byte": BYTE, "all_pairs": 65536, "wrong_lengths_refused": 256,
            "template_changes_refused": 3, "witness_rows": [inventory[i] for i in (0, 9, 10, 99, 100, 255)]}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, default=HERE.parents[2])
    parser.add_argument("--seed", type=Path, required=True)
    parser.add_argument("--approve-compiler-selftest", action="store_true", required=True)
    args = parser.parse_args()
    os.umask(0o077)
    require(sys.flags.isolated and sys.dont_write_bytecode and not sys.flags.optimize, "use -I -B")
    root = args.root.resolve(strict=True)
    previous, v, reference = setup(root)
    from hepta.hia_program_selfhost import _read
    from hepta.hia_agent_assembly import assemble_program

    sources = {p: (HERE / p).read_bytes() for p in SOURCES}
    require({p: digest(raw) for p, raw in sources.items()} == SOURCES, "different composer or template")
    source_cores = {p: assemble_program(raw).sha256 for p, raw in sources.items()}
    require(args.seed.resolve(strict=True) == args.seed, "retained seed must be a canonical absolute path")
    original = _read(args.seed, 1 << 20)
    previous.validate_seed(original.raw, root)
    incoming = materials(root, v)
    pins = digest(Path(__file__).read_bytes())
    current = original.raw
    matrix, stages = None, []
    for index, policy in enumerate(previous.POLICIES):
        with tempfile.TemporaryDirectory(prefix="hia-native-source-") as work:
            composer = call(work, current, previous.SEED, sources["compose.hepta"])
            require(digest(composer) == COMPOSER, "wrong composer")
            selected, trace = assemble_tools(work, composer, incoming, reference["source_sha256"],
                                             controls=index == 0)
            if not index:
                require({k: assemble_program(raw).sha256 for k, raw in selected.items()}
                        == reference["checked_core_sha256"], "different original checked Core")
                matrix = clamp(work, current, composer, sources["clamp.hepta"], previous)
                original_trace = trace
            require(trace == original_trace, "source composition changed")
            # The old consumer receives native stdout directly. Its Python source builders are never invoked.
            current, records = previous.generation(work, current, policy, selected, v)
            require(records == reference["stages"][index], "different complete toolchain transcript")
            stages.append({"policy": policy, "calls": len(records), "sha256": digest(compact(records))})
    require(incoming == materials(root, v) and sources == {p: (HERE / p).read_bytes() for p in SOURCES}
            and original == _read(args.seed, 1 << 20) and pins == digest(Path(__file__).read_bytes()),
            "bootstrap materials changed")
    previous.validate_seed(current, root)
    result = {"schema": "hia.public-f0.native-source.v1", "status": "PASS",
              "seed_sha256": previous.SEED, "composer_sha256": COMPOSER, "driver_sha256": pins,
              "prior_report_sha256": UPSTREAM["standalone.json"], "inputs": SOURCES,
              "core_sha256": source_cores, "raw_frame_columns": ["input_sha256", "input_bytes",
              "output_sha256", "output_bytes"], "frames": trace, "source_controls_refused": 14,
              "specialization": matrix, "regeneration": stages, "host_orchestration": True,
              "compiler_source_assembly_in_hia": True, "semantic_proof": False,
              "release_qualified": False, "execution_authority": False}
    print(compact(result).decode())


if __name__ == "__main__":
    main()
