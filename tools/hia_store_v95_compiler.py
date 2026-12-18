"""Rebuild the explicit v95 compiler from complete HIA source and current cold B3.

This compatibility selection never loads a historical compiler binary. Four
actual native calls produce G0 and three equal successors. The original cold
reader, complete source inventory, full output buffers and receipts remain
mandatory; the selector does not confer default Store or release authority.
"""
from __future__ import annotations

from dataclasses import dataclass
from hashlib import sha1, sha256
import json
from pathlib import Path

from experiments.hia_compiler_modules_v5_workspace import compile_workspace as observer
from experiments.hia_compiler_modules_v5_workspace import owner_selection as selection
from experiments.hia_compiler_owners_modular import cold_chain_inputs
from tools.build_hia_json_preflight import current_sources

ROOT = Path(__file__).resolve().parents[1]
PROFILE = "historical-v95-source"
CURRENT = "matching-current-cold"
SCHEMA = "hepta.hia.store-v95-source-compiler-build.v1"
SOURCE = "examples/hia_bootstrap/agent_store_compiler_v95.hepta"
READER = "tools/hia_store_v95_compiler.py"
ORIGIN_COMMIT = "27549d17f7603646caacb91298291e1c3ff8c7e7"
ORIGIN_PATH = "examples/hia_bootstrap/selfhost.hepta"
SOURCE_BYTES = 474960
SOURCE_SHA256 = "4280fe2c1b14ee1345e92dd55927b5f4dc2cca35f34da02cca85832151a61359"
SOURCE_BLOB = "d798af72bcb3614b871c940291a3ff0407216927"
SUCCESSOR_BYTES = 641344
SUCCESSOR_SHA256 = "acb6478d1a466d17210611c5fcbbd5aeec3109b0813e917f0bb5c8419f3c33a9"
CAPACITY = 1 << 20
STRUCTURE = {"functions": 127, "blocks": 1502, "operations": 8188}
SUFFIXES = (".input.bin", ".output.bin", ".request.json", ".stdout.log",
            ".stderr.log", ".receipt.json", ".image.bin")
LIMITS = {"address_bytes": 256 << 20, "core_dumpable": False, "cpu_seconds": 10,
          "output_capacity": CAPACITY, "stack_bytes": 8 << 20,
          "workspace_bytes": CAPACITY}
require = observer.require


def digest(raw):
    return sha256(raw).hexdigest()


def pin(raw):
    return {"bytes": len(raw), "sha256": digest(raw)}


def canonical(value):
    return (json.dumps(value, sort_keys=True, indent=2, allow_nan=False) + "\n").encode()


def source_identity(raw):
    require(len(raw) == SOURCE_BYTES and digest(raw) == SOURCE_SHA256
            and sha1(b"blob " + str(len(raw)).encode() + b"\0" + raw).hexdigest() == SOURCE_BLOB,
            "complete historical v95 HIA source differs")
    return {"path": SOURCE, **pin(raw), "git_blob": SOURCE_BLOB,
            "origin_commit": ORIGIN_COMMIT, "origin_path": ORIGIN_PATH}


def _domain(folder, include_report):
    expected = {"cold", "cold-inputs.json", "historical-source.hepta"}
    expected.update("G" + str(i) + suffix for i in range(4) for suffix in SUFFIXES)
    if include_report:
        expected.add("build.json")
    require(not folder.is_symlink() and folder.resolve(strict=True) == folder
            and {p.name for p in folder.iterdir()} == expected,
            "closed four-generation compiler build domain required")
    cold = folder / "cold"
    require(not cold.is_symlink() and cold.resolve(strict=True) == cold
            and {p.name for p in cold.iterdir()} == set(cold_chain_inputs.FILES),
            "closed original cold evidence domain required")


def _inputs(compiler, cold_report):
    compiler, cold_report = map(lambda p: Path(p).resolve(strict=True), (compiler, cold_report))
    selected = selection.capture_file(compiler, CAPACITY)
    files, manifest, captures = cold_chain_inputs.capture(cold_report, observer, selection)
    require(selected.raw == files["compiler.image.bin"], "selected image is not current cold B3")
    sources = current_sources()
    require(SOURCE in sources and READER in sources,
            "v95 compiler source and reader require their own current-source cold qualification")
    retained = [selected, *captures]
    for name, expected in sources.items():
        captured = selection.capture_file(ROOT / name, 64 << 20)
        require(digest(captured.raw) == expected, "current cold source changed: " + name)
        retained.append(captured)
    original = selection.capture_file(ROOT / SOURCE, CAPACITY)
    source_identity(original.raw)
    require(sources[SOURCE] == digest(original.raw), "historical HIA source is outside the cold domain")
    retained.append(original)
    for item in retained:
        item.recheck()
    return sources, files, manifest, original.raw, tuple(retained)


def _stage(folder, generation, predecessor, source, runner_sha256):
    """Reconcile the full original child output and actual successor bytes."""
    label = "G" + str(generation)
    retained = {suffix: selection.capture_file(folder / (label + suffix),
                    CAPACITY if suffix in (".input.bin", ".output.bin", ".image.bin") else 65536)
                for suffix in SUFFIXES}
    raw = {suffix: value.raw for suffix, value in retained.items()}
    request, receipt, child = (json.loads(raw[name]) for name in
                               (".request.json", ".receipt.json", ".stdout.log"))
    image, output = raw[".image.bin"], raw[".output.bin"]
    wanted_request = {"format": "flat-x86-64", "image": str(predecessor.path),
        "image_sha256": digest(predecessor.raw), "source": str(folder / (label + ".input.bin")),
        "source_sha256": digest(source), "capacity": CAPACITY, "workspace_size": CAPACITY,
        "workspace_fill": 0, "output": str(folder / (label + ".output.bin"))}
    require(type(request) is dict and request == wanted_request,
            "compiler stage does not bind its actual predecessor and complete source")
    additions = {"case", "input_sha256", "input_bytes", "artifact_sha256", "format",
                 "runner_sha256", "wall_elapsed_ns", "produced_image", "produced_bytes", "produced_sha256"}
    require(type(child) is dict and type(receipt) is dict
            and set(receipt) == set(child) | additions
            and all(receipt.get(key) == value for key, value in child.items())
            and receipt["case"] == label and receipt["status"] == "returned"
            and type(receipt["abi_status"]) is int and receipt["abi_status"] == 0
            and type(receipt["core_u32"]) is int and receipt["core_u32"] == len(image)
            and 0 < len(image) <= CAPACITY
            and type(receipt["result_u64"]) is int and receipt["result_u64"] == len(image)
            and receipt["return_encoding"] == "zero-extended-u32"
            and receipt["source_unchanged"] is True
            and receipt["forbidden_compiler_modules_loaded"] == []
            and receipt["limits"] == LIMITS
            and receipt["source_sha256"] == receipt["input_sha256"] == digest(source)
            and receipt["input_bytes"] == len(source)
            and receipt["artifact_sha256"] == receipt["image_sha256"] == digest(predecessor.raw)
            and receipt["format"] == "flat-x86-64" and receipt["runner_sha256"] == runner_sha256
            and receipt["produced_image"] == str(folder / (label + ".image.bin"))
            and receipt["produced_bytes"] == len(image) and receipt["produced_sha256"] == digest(image)
            and type(receipt["wall_elapsed_ns"]) is int and receipt["wall_elapsed_ns"] > 0
            and raw[".stderr.log"] == b"" and raw[".input.bin"] == source
            and len(output) == CAPACITY and receipt["output_sha256"] == digest(output)
            and output[:len(image)] == image and output[len(image):] == b"\xa5" * (CAPACITY - len(image)),
            "complete original native compiler receipt or output differs")
    row = {"generation": generation, "predecessor": pin(predecessor.raw), "image": pin(image),
           "members": {label + suffix: pin(value) for suffix, value in raw.items()}}
    for item in retained.values():
        item.recheck()
    return row, retained[".image.bin"], tuple(retained.values())


def _record(sources, files, manifest, source, rows):
    require(len(rows) == 4 and [row["generation"] for row in rows] == list(range(4)),
            "all four actual compiler generations are required")
    fixed = {"bytes": SUCCESSOR_BYTES, "sha256": SUCCESSOR_SHA256}
    require(all(row["image"] == fixed for row in rows[1:]),
            "three genuine historical-profile successors must be byte-identical")
    return {"schema": SCHEMA, "profile": PROFILE, "status": "V95_SOURCE_COMPILER_FIXED_POINT",
            "source": source_identity(source), "source_structure": STRUCTURE,
            "current_source_manifest_sha256": digest(canonical(sources)),
            "current_cold_compiler": pin(files["compiler.image.bin"]),
            "cold_input_manifest_sha256": digest(manifest), "generations": rows,
            "compiler_native_calls": 4, "wall_seconds_per_call": 20,
            "CPU_seconds_per_call": 10, "historical_binary_input": False,
            "all_input_equivalence_proved": False, "default_store_replaced": False}


@dataclass(frozen=True)
class CompilerSelection:
    directory: Path
    image: object
    report: object
    captures: tuple
    sources: dict

    def recheck(self):
        _domain(self.directory, True)
        for item in self.captures:
            item.recheck()
        require(current_sources() == self.sources, "complete compiler source changed after selection")


def admit(folder, compiler, cold_report):
    """Independently reread all four producers; never execute a target."""
    folder = Path(folder).resolve(strict=True)
    sources, files, manifest, source, original = _inputs(compiler, cold_report)
    _domain(folder, True)
    retained = list(original)
    captured_manifest = selection.capture_file(folder / "cold-inputs.json", 65536)
    require(captured_manifest.raw == manifest, "compiler lineage differs from original current cold")
    retained.append(captured_manifest)
    copies = {}
    from experiments.hia_compiler_modules_v5_workspace import owner_build
    for name in cold_chain_inputs.FILES:
        item = selection.capture_file(folder / "cold" / name, cold_chain_inputs.bound(name, owner_build))
        require(item.raw == files[name], "copied original cold input differs: " + name)
        copies[name] = item
        retained.append(item)
    historical = selection.capture_file(folder / "historical-source.hepta", CAPACITY)
    require(historical.raw == source, "compiler generation source differs from complete historical HIA")
    retained.append(historical)
    predecessor, rows, images = copies["compiler.image.bin"], [], []
    for generation in range(4):
        row, predecessor, captures = _stage(folder, generation, predecessor, source,
                                            sources["tools/hia_selfhost_child.py"])
        rows.append(row)
        images.append(predecessor.raw)
        retained.extend(captures)
    require(images[1] == images[2] == images[3], "three complete successor byte arrays differ")
    record = _record(sources, files, manifest, source, rows)
    report = selection.capture_file(folder / "build.json", 1 << 20)
    require(report.raw == canonical(record), "compiler build report differs from all actual producers")
    retained.append(report)
    result = CompilerSelection(folder, predecessor, report, tuple(retained), sources)
    result.recheck()
    return result


def build(folder, compiler, cold_report):
    """Build G0 + G1/G2/G3 under the unchanged original native call limits."""
    from hepta.hia_agent_assembly import assemble_program
    from tools.qualify_hia_selfhost import compile_stage

    folder = Path(folder).absolute()
    sources, files, manifest, source, original = _inputs(compiler, cold_report)
    document = assemble_program(source).as_dict()
    structure = {"functions": len(document["functions"]),
                 "blocks": sum(len(f["blocks"]) for f in document["functions"]),
                 "operations": sum(len(b["ops"]) for f in document["functions"] for b in f["blocks"])}
    require(structure == STRUCTURE, "complete historical compiler Core structure differs")
    folder.mkdir(mode=0o700)
    (folder / "cold").mkdir(mode=0o700)
    for name, raw in files.items():
        observer.save(folder / "cold" / name, raw)
    observer.save(folder / "cold-inputs.json", manifest)
    observer.save(folder / "historical-source.hepta", source)
    predecessor = selection.capture_file(folder / "cold" / "compiler.image.bin", CAPACITY)
    retained, rows = [*original, predecessor], []
    for generation in range(4):
        compile_stage(folder, "G" + str(generation), predecessor.path, source)
        row, predecessor, captures = _stage(folder, generation, predecessor, source,
                                            sources["tools/hia_selfhost_child.py"])
        rows.append(row)
        retained.extend(captures)
    _domain(folder, False)
    record = _record(sources, files, manifest, source, rows)
    for item in retained:
        item.recheck()
    require(current_sources() == sources, "compiler source changed before publication")
    observer.save(folder / "build.json", canonical(record))
    return admit(folder, compiler, cold_report)
