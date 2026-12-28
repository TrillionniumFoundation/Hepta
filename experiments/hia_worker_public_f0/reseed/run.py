"""Operator-only HIA compiler regeneration from one qualified restricted public f0."""
import argparse
import json
import os
from pathlib import Path
import struct
import sys
import tempfile

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from source import combine, digest, json_filter, require

SOURCES = {
    "selfhost": "30381e13a4a993d78d118169f4d5b91e6a6ac1dee4dc3adacc1d59b43a69da35",
    "selfhost_elf": "20aee8ba64e8e0895204b0c206f05693101de5a61177f90fcd857877a39c7e64",
    "selfhost_exec": "e05dea693c85c7e6f5a9ebbb40019bd908893520e28c1cfddbc299ed87ff153e",
    "reseed": "c85a06ba53065c287d885eb2673625832a9dd56827f8c94b804da3289f9db573",
    "core_json_frontend": "10c996531630399d1c635c83bdbcd2fe684c68b23c62d5acd5ab60bb28d1fd65",
    "core_admission_cli_packer": "d8602e278ce1a9224abb4042d3083d73503c1e8123dcb3f69d7aa0467f129f36",
    "assembly_core_frontend": "645052056e0678a871a88e35fe2423c7ab06530bb4a30e95668e7445fd08fc2e",
    "json_decode": "326431ee0a9ab279ff95a4ac811d3e41e274bcfb8a55da85dd6e5afae94c171a",
    "json_canonical": "a04967ccb25f17dc90c65b14acf7a9a5d4af812c15375404fe5fb761c271b092",
    "decoder": "47e716fdff8521c91f9c599718f85873b09203c8c9bc1d379f16f42deb7044d2",
    "canonicalizer": "609132c4e6743b4b8cbade9baa8e287f64d6bfc3c00770cd270796d53651b711",
    "core_admission": "24feca81c641dadd527b09826e89d9f906386cadfdfe24d72ea5d4ccf5b5aab3",
}
IMAGES = {
    "selfhost": "b795b6c7113388d6beb58e0e545164ad1cd03cc30ab07a7786b740efe4b9df96",
    "selfhost_elf": "223fbfbb92e1c1f3eabdef1fb3ba9bef935cd046fe269c6787c90ce60fee3daa",
    "selfhost_exec": "763df38d867534620301c4581108d5c4cda7cda15d07e4475f306c50c6ea8d60",
    "reseed": "fac6fc094e73c1022bf79d3e1abf83b38ca2d05ccf1e28d6b4fd56844ce1906d",
    "core_json_frontend": "d4aadf3c6639cdf9b1d77a314c70b15deb9073b9da3692b2d332157a769792ef",
    "core_admission_cli_packer": "c1433ca5f0a3407a5f204ec38aa504c5a8f20f779cb0209b8455d877d930da39",
    "assembly_core_frontend": "bf493b94b0ff3fe54757dd34632185a5675f8901a5d0b630dda67ac82aead323",
    "json_decode": "8f07d4efaf2c7a7d196916949a8c0a29fe03304dc25a2238fb2e259ec484388c",
    "json_canonical": "0a2c866118d04b41448ecc4558f1f8636c19c0557d9bc9449bc3ece9ef721a7e",
    "decoder": "2f7fa3eaee3f1317dd2531db9c4761857b4bbae80e496d483fd61047926369a4",
    "canonicalizer": "f02d9b6b404b793b93d66ca6a99c1fae26d5719d8d8f03267ed566fddb2ab6f2",
    "core_admission": "f4141e33a2d7016cbe839b712999924b01b4784e8701b716592a5ff0e6a780ea",
}
FILTERS = {
    "assembly_core_frontend": "942d69bff889b80757e725fa80a3653b55e881f62ca08b830bc7b81ba4421e8b",
    "decoder": "bb6b5b4e5d2af253945675d506e1b5edcd30821b9b69cd22ae4341a907c85443",
    "canonicalizer": "5cb337fed9eee7c7ea549fec297959727f7548fe991c1873b94d3f7ceca4eaa4",
    "core_admission": "1c306778d03dac0e21b5027864b55d908126b7c9dcb152e5be2ac37d7062869b",
}
CLIS = {
    "selfhost_elf": "66425974d6e689a5d47ea09760df03566120691117dc2e3f73b9c691bd352245",
    "selfhost_exec": "27dc09dc8d3a1e4fe10141efc8dba1d7d52974647efcf967c3f832732dcdc8b3",
}
ENTRY = {k: IMAGES[k] for k in ("reseed", "core_admission_cli_packer", "selfhost_exec")}
TOOLS = tuple(k for k in SOURCES if not k.startswith("selfhost"))
MODES = {"selfhost_elf": 1, "selfhost_exec": 2}
STEPS = 4


def inventory(root):
    from tools.qualify_hia_selfhost import profile_source
    def read(name):
        return (root / "examples/hia_bootstrap" / (name + ".hepta")).read_bytes()

    files = {name: read(name) for name in ("selfhost", "core_json_frontend", "assembly_core_frontend",
                                          "json_decode", "json_canonical", "core_admission")}
    files["core_admission_cli_packer"] = profile_source(read("core_admission_cli_packer"), "selfhost_exec")
    files["reseed"] = (HERE / "reseed.hepta").read_bytes()
    require(combine(root) == files["reseed"], "SHA or header source differs")
    files["decoder"] = json_filter(files["json_decode"])
    files["canonicalizer"] = json_filter(files["json_canonical"])
    for name in MODES:
        files[name] = profile_source(files["selfhost"], name)
    require({k: digest(v) for k, v in files.items()} == SOURCES, "source not pinned")
    return files


def reject_frames(frame):
    # Mutated inputs go only to the fixed validator. Never load any changed object.
    yield "prefix-only", frame[:64]
    yield "short", frame[:-1]
    yield "long", frame + b"\0"
    for name, at in (("tag", 0), ("frontend", 1), ("frontend-last", 225392),
                     ("elf-header", 225393), ("text", 225457), ("text-last", 853564),
                     ("section-tail", len(frame) - 1)):
        yield name, frame[:at] + bytes([frame[at] ^ 4]) + frame[at+1:]


def seed(work, b3, observer, files):
    """Only B3 compiles the initial helper set. Keep the original 1 MiB ABI."""
    from tools.hia_selfhost_native_observer import execute, frame, LIMIT
    from cold_native import OBSERVER_SHA
    require(digest(b3) == IMAGES["selfhost"] and digest(observer) == OBSERVER_SHA, "initial seed")
    compiled = {}
    for name in TOOLS:
        source = files[name]
        require(digest(source) == SOURCES[name], "source identity")
        for fill in (0, 90):
            request = frame(b3, source, LIMIT, LIMIT, fill)
            result = execute(observer, request, cwd=work, _sealed_stdin=True)
            raw = result.stdout
            at = 24 + len(source)
            require(result.returncode == 0 and not result.stderr and raw[:8] == b"HIAOBR02"
                    and len(raw) == at + 2 * LIMIT and raw[24:at] == source, "B3 frame")
            size, = struct.unpack_from("<Q", raw, 8)
            output = raw[at:at+size]
            require(0 < size <= LIMIT and raw[at+size:at+LIMIT] == b"\xa5" * (LIMIT-size)
                    and digest(output) == IMAGES[name] and compiled.setdefault(name, output) == output,
                    "B3 disagreement " + name)
    return compiled


def frame_for(mode, frontend, obj):
    from hepta.hia_public_f0 import recheck_public_f0
    require(recheck_public_f0(obj)["object_sha256"] == IMAGES["selfhost_elf"]
            and digest(frontend) == IMAGES["core_json_frontend"], "unchecked compiler frame")
    return bytes([MODES[mode]]) + frontend + obj


def transition(work, number, compiled, obj, files, cores):
    from hepta.hia_json_decode_native import materialize
    from hepta.hia_public_f0 import recheck_public_f0
    from tools.hia_selfhost_native_observer import execute
    from tools.qualify_hia_selfhost_cli import inspect_executable
    from tools.generate_hia_core_admission_cli import MAGIC

    records = []
    def call(role, image, data, label, *, negative=False):
        approved = {**ENTRY, **FILTERS, **{"cli-" + k: v for k, v in CLIS.items()}}
        require(digest(image) == approved[role], "unreviewed executable " + role)
        inspect_executable(image)
        result = execute(image, data, cwd=work, timeout=10, _sealed_stdin=True)
        require(result.returncode == (2 if negative else 0) and result.stderr == b""
                and (not negative or result.stdout == b""), "process mismatch " + label)
        records.append([label, role, digest(data), result.returncode, len(result.stdout), digest(result.stdout)])
        return result.stdout

    require({k: digest(v) for k, v in compiled.items()} == {k: IMAGES[k] for k in TOOLS}, "incoming tool set")
    filters = {}
    for name, pin in FILTERS.items():
        code = compiled[name]
        raw = struct.pack("<QQ", MAGIC, len(code)) + code
        wrapped = call("core_admission_cli_packer", compiled["core_admission_cli_packer"], raw, "pack-" + name)
        require(digest(wrapped) == pin and wrapped[489:] == code, "wrong filter " + name)
        filters[name] = wrapped

    frontend = compiled["core_json_frontend"]
    clis, wires, products = {}, {}, {}
    for mode in MODES:
        frame = frame_for(mode, frontend, obj)
        if number == 1 and mode == "selfhost_elf":
            for case, wrong in reject_frames(frame):
                call("reseed", compiled["reseed"], wrong, "reject-" + case, negative=True)
        cli = call("reseed", compiled["reseed"], frame, "pack-" + mode)
        require(digest(cli) == CLIS[mode] and cli[613:] == frontend + obj[64:64+628108],
                "compiler payload mismatch")
        clis[mode] = cli
        raw = call("assembly_core_frontend", filters["assembly_core_frontend"], files[mode], "parse-" + mode)
        arena = call("decoder", filters["decoder"], raw, "decode-" + mode)
        require(materialize(arena, raw) == cores[mode].as_dict(), "decoded program changed")
        wire = call("canonicalizer", filters["canonicalizer"], raw, "canonical-" + mode)
        require(wire == cores[mode].canonical_bytes, "different checked compiler Core")
        require(call("core_admission", filters["core_admission"], wire, "admit-" + mode) == b"",
                "wrong native admission response")
        wires[mode] = wire
        generated = call("cli-" + mode, cli, wire, "emit-" + mode)
        require(digest(generated) == IMAGES[mode], "wrong compiled product")
        products[mode] = generated

    following, standalone = products["selfhost_elf"], products["selfhost_exec"]
    require(following == obj and recheck_public_f0(following)["ok"] and standalone[542:] == following[64:64+628108],
            "object or standalone mismatch")
    if number == 1:
        for mode in MODES:
            other, = [k for k in MODES if k != mode]
            call("cli-" + mode, clis[mode], wires[other], "reject-profile-" + mode, negative=True)
        for kind, data in (("assembly_core_frontend", b"bad"), ("decoder", b"{"),
                           ("canonicalizer", b"{"), ("core_admission", b"{}")):
            call(kind, filters[kind], b" " * 64 + data, "reject-" + kind, negative=True)

    # Actual stdout bytes of this transition are inputs to the next one.
    generated = {}
    for name in SOURCES:
        image = call("selfhost_exec", standalone, files[name], "rebuild-" + name)
        require(digest(image) == IMAGES[name], "standalone rebuild differs " + name)
        generated[name] = image
    require(generated["selfhost"] == standalone[542:] and all(generated[k] == products[k] for k in MODES)
            and all(generated[k] == compiled[k] for k in TOOLS), "source/direct mismatch")
    return {k: generated[k] for k in TOOLS}, following, records


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, default=HERE.parents[2])
    parser.add_argument("--cold", type=Path, required=True)
    parser.add_argument("--cold-sha256", required=True)
    parser.add_argument("--checkout", type=Path, required=True)
    parser.add_argument("--manifest", type=Path, required=True)
    parser.add_argument("--manifest-sha256", required=True)
    parser.add_argument("--approve-compiler-selftest", action="store_true", required=True)
    args = parser.parse_args()
    root = args.root.resolve(strict=True)
    require(sys.flags.isolated and sys.dont_write_bytecode and not sys.flags.optimize, "use python -I -B")
    os.umask(0o077)
    sys.path[:0] = [str(root), str(root / "experiments/hia_pair_select8")]
    import cold_native as cold
    from hepta.hia_agent_assembly import assemble_program
    from hepta.hia_program_selfhost import _read
    from hepta.hia_public_f0 import emit_public_f0

    drivers = [HERE / name for name in ("run.py", "source.py", "json-limits.hepta.inc", "reseed.hepta")]
    def identities():
        return {path.name: digest(path.read_bytes()) for path in drivers}

    hashes = identities()
    files = inventory(root)
    cores = {name: assemble_program(raw) for name, raw in files.items()}
    support, captured, b3, observer, _ = cold._capture(args.cold, args.cold_sha256)
    obj, producer = emit_public_f0(checkout=args.checkout, manifest=args.manifest,
                                   manifest_sha256=args.manifest_sha256)
    require(obj[64:64+len(b3)] == b3 and not producer["execution_authority"]
            and producer["publication"] is None, "different fresh compiler")
    observations = []
    with tempfile.TemporaryDirectory(prefix="hia-fixed-compiler-") as work:
        helpers = seed(work, b3, observer, files)
        for step in range(1, STEPS + 1):
            helpers, obj, calls = transition(work, step, helpers, obj, files, cores)
            observations.append(calls)
    positive = [[row for row in stage if row[3] == 0] for stage in observations]
    negatives = [row[0] for stage in observations for row in stage if row[3] == 2]
    require(all(stage == positive[0] for stage in positive) and len(positive[0]) == 28
            and len(negatives) == len(set(negatives)) == 16, "missing observations")
    require(identities() == hashes and inventory(root) == files and support == cold.current_sources()
            and all(_read(v.path, len(v.raw)) == v for v in captured), "trusted inputs changed")
    report = {"schema": "hia.public-f0.reseed.v1", "status": "PASS", "cold_sha256": args.cold_sha256,
              "source_pins": SOURCES, "core_pins": {k: v.sha256 for k, v in cores.items()},
              "driver_pins": hashes, "worker": producer, "images": IMAGES, "filters": FILTERS,
              "compiler_clis": CLIS, "b3_seed_count": len(TOOLS), "b3_seed_fills": [0, 90],
              "transitions": STEPS, "positive_calls_per_transition": len(positive[0]),
              "negative_calls": len(negatives), "all_positive_transcripts_equal": True,
              "columns": ["label", "image_role", "stdin_sha256", "status", "stdout_bytes", "stdout_sha256"],
              "calls": observations, "external_linker_used": False, "semantic_proof": False,
              "execution_authority_granted": False, "release_qualified": False,
              "new_m3_installation": False, "host_orchestration_and_comparison": True}
    print(json.dumps(report, sort_keys=True, separators=(",", ":")))


if __name__ == "__main__":
    main()
