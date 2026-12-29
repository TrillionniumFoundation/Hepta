"""Recheck the actual source batches and both HIA packers before release and after rollback."""
from hashlib import sha256
import json
import struct

from tools import build_hia_machine_encoding as encoder
from tools import build_hia_release_install as install
from tools import build_hia_release_selection as select
from tools import hia_release_native_pack as pack
from tools.build_hia_cli_native import _recheck_native_selection

ROOT = encoder.ROOT


def require(ok, why):
    if not ok:
        raise ValueError("encoder release readback: " + why)


def digest(raw):
    return sha256(raw).hexdigest()


def read(path):
    require(path.resolve(strict=True) == path and path.is_file(), "ordinary file " + path.name)
    return path.read_bytes()


def same(a, b):
    return json.dumps(a, sort_keys=True, allow_nan=False) == json.dumps(b, sort_keys=True, allow_nan=False)


def batch(directory, record, selection, compiler_pin, data):
    """Tie both the received inputs and the actual stdout to the selected source builder."""
    base = directory / "native-source-builder"
    receipt = read(base / "receipt.json")
    item = json.loads(receipt)
    output = read(base / "stdout.hiapack")
    require(read(base / "manifest.json") == selection["manifest"]
            and read(base / "execution.elf") == selection["image"]
            and read(base / "input.hiapack") == data and read(base / "stderr.bin") == b""
            and digest(receipt) == record["source_builder_receipt_sha256"], "source batch files")
    expected = dict(kernel_seals=15, returncode=0, wall_limit_seconds=20, environment={"PATH": ""},
                    argv_operation="build", selected_inputs_unchanged=True, python_child_started=False,
                    no_python_compile_fallback=True, transport="sealed-native-source-cli",
                    compiler_sha256=compiler_pin, selected_manifest_sha256=digest(selection["manifest"]),
                    execution_image_sha256=digest(selection["image"]), input_bytes=len(data),
                    input_sha256=digest(data), stdout=dict(bytes=len(output), sha256=digest(output)),
                    stderr=dict(bytes=0, sha256=digest(b"")))
    require(same({k: item.get(k) for k in expected}, expected), "batch input, output or status")
    if "source_envelope" in selection:
        envelope = item["source_envelope"]
        require(envelope["hosted_wire_fallback"] is False and envelope["wire_sha256"] == digest(data),
                "batch wire")
    return item, output


def check_command(base, row, label, code_pin, data, operation="standalone"):
    """The caller supplies a fixed label. No receipt field chooses a filesystem path."""
    out = read(base / label / "stdout.bin")
    require(0 < len(out) <= (64 << 20 if operation == "build" else 1 << 20)
            and read(base / label / "stderr.bin") == b"", "command output")
    require(same(row, dict(label=label, operation=operation, kernel_seals=15, wall_limit_seconds=20,
                           returncode=0, executable_sha256=code_pin, input_sha256=digest(data),
                           output_sha256=digest(out), output_bytes=len(out))), "command " + label)
    return out


def packed(directory, record, selection, kind, images=None):
    base = directory / "native-pack"
    raw = read(base / "receipt.json")
    receipt = json.loads(raw)
    profile, tag, command_pin, product_pin = pack.PACKERS[kind]
    original = (install.SOURCES[1] if kind == "install" else select.SOURCES[3])
    source = read(ROOT / original)
    builder = digest(selection["image"])
    require(same(receipt, record["pack_receipt"]) and receipt["kind"] == kind
            and receipt["schema"] == "hepta.hia.release-native-pack.v1"
            and receipt["original_packer_sha256"] == digest(source)
            and receipt["source_builder_manifest_sha256"] == digest(selection["manifest"])
            and receipt["source_builder_image_sha256"] == builder
            and receipt["host_pack_child_retained"] is False and record["host_pack_child_retained"] is False
            and same(receipt["python_compiler_children_started"], 0), "native pack receipt")
    rows = receipt["commands"]
    require(len(rows) == (7 if kind == "install" else 9), "pack command count")
    steps = iter(rows)

    def compiled(label, inputs):
        data = pack._batch(inputs)
        if "source_envelope" in selection:
            env = receipt["source_envelopes"][label]
            require(env["hosted_wire_fallback"] is False and env["wire_sha256"] == digest(data), "pack wire")
        return pack._images(check_command(base, next(steps), label, builder, data, "build"), inputs)

    if kind == "selection":
        inputs = dict(zip(pack.ROLES[2], (read(ROOT / p) for p in select.SOURCES[:4]), strict=True))
        images = compiled("selection", inputs)
    require(images and set(images) == set(record["compile_receipts"]) == set(record["image_sha256"]),
            "release roles")
    for name, image in images.items():
        member = record["compile_receipts"][name]
        require(read(directory / (name + ".image.bin")) == image and len(image) == member["produced_bytes"]
                and digest(image) == member["produced_sha256"] == record["image_sha256"][name], "payload")
    tools = compiled("helpers", {"frame": read(ROOT / pack.HELPER), "release": read(ROOT / pack.FRAMING)})
    require(digest(tools["frame"]) == pack.FRAME and digest(tools["release"]) == pack.RELEASE, "pack helpers")
    cli = check_command(base, next(steps), "profile", pack.RELEASE, profile + source)
    require(cli == b"hia-asm.v1 hepta.hia.program.v8 selfhost_exec\n" + source.split(b"\n", 1)[1]
            and digest(compiled("cli", {"cli": cli})["cli"]) == command_pin, "packer CLI")
    roles = ("policy", "sha256") if kind == "install" else ("policy", "sha256", "selection")
    chunks = []
    for i, name in enumerate(roles):
        body = images[name]
        framed = check_command(base, next(steps), "record-" + str(i), pack.FRAME, b"L" + body)
        require(framed == struct.pack("<Q", len(body)) + body, "length record")
        chunks.append(framed)
    wire = check_command(base, next(steps), "frame", pack.RELEASE, tag + b"".join(chunks))
    magic = install.MAGIC if kind == "install" else select.MAGIC
    require(wire == struct.pack("<Q", magic) + b"".join(x[:8] for x in chunks)
            + b"".join(x[8:] for x in chunks), "packer input")
    result = check_command(base, next(steps), "pack", command_pin, wire)
    program = directory / ("hia-release" if kind == "install" else "hia-select")
    require(result == read(program) and digest(result) == product_pin == receipt["executable_sha256"]
            == record["executable_sha256"], "installed tool")
    return dict(receipt_sha256=digest(raw), commands=len(rows), executable_sha256=product_pin)


def verify(root, pins, selection, compiler_pin, manifest_raw):
    _recheck_native_selection(selection)
    builds = {}
    for name in ("encoder", "installer", "selector"):
        data = read(root / name / "build.json")
        row = json.loads(data)
        require(digest(data) == pins[name] and same(row.get("python_compiler_children_started"), 0)
                and row["bootstrap_compile_transport"] == encoder.TRANSPORT
                and row["source_builder_manifest_sha256"] == digest(selection["manifest"])
                and row["source_builder_image_sha256"] == digest(selection["image"]), "member selection")
        builds[name] = row
    source = read(ROOT / encoder.SOURCE)
    item, output = batch(root / "encoder", builds["encoder"], selection, compiler_pin, encoder._bundle(source))
    body = encoder._result(output, source)
    manifest = json.loads(manifest_raw)
    require(same(item, builds["encoder"]["native_compile_receipt"])
            and item["status"] == "COMPILED_ORIGINAL_MACHINE_ENCODING_SOURCE"
            and read(root / "encoder/manifest.json") == manifest_raw
            and same(manifest, builds["encoder"]["manifest"])
            and manifest["compiler_sha256"] == compiler_pin and manifest["source_sha256"] == digest(source)
            and body == read(root / "encoder" / encoder.IMAGE)
            and digest(body) == manifest["image_sha256"] == item["produced_sha256"], "encoder image")
    inputs = dict(zip(("policy", "packer", "sha256"), (read(ROOT / p) for p in install.SOURCES[:3]), strict=True))
    installer = builds["installer"]
    item, output = batch(root / "installer", installer, selection, compiler_pin, install._release_source_bundle(inputs))
    images = install._release_source_result(output, inputs)
    require(item["status"] == "COMPILED_THREE_ORIGINAL_RELEASE_SOURCES"
            and same(item["images"], {k: dict(bytes=len(v), sha256=digest(v)) for k, v in images.items()}),
            "installer batch")
    tools = {"installer": packed(root / "installer", installer, selection, "install", images),
             "selector": packed(root / "selector", builds["selector"], selection, "selection")}
    _recheck_native_selection(selection)
    return dict(schema="hepta.hia.encoder-release-readback.v1", tools=tools,
                source_builder_manifest_sha256=digest(selection["manifest"]),
                source_builder_image_sha256=digest(selection["image"]),
                batches={k: builds[k]["source_builder_receipt_sha256"] for k in ("encoder", "installer")},
                encoder_image_sha256=digest(body))
