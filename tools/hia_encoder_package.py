"""Build and execute the fixed HIA encoder writer and recheck its complete output."""
import json
import struct

from tools import hia_release_native_pack as pack
from tools.hia_encoder_release_build import check_command, digest, read, require, same
from tools.hia_source_envelope import IMAGE
from tools.qualify_hia_selfhost_cli import inspect_executable

SOURCE = "examples/hia_bootstrap/encoder_package.hepta"
WRITER = "606a80a2e5847be89afaa40300311d5fefe7af525336d63ce5859d45067c1d94"
NAMES = ("profile.json", "manifest.json", "machine-encoding.image.bin")
SCHEMA = "hepta.hia.encoder-packages.v1"


def validate_members(members):
    require(tuple(tuple(m) for m in members) == (NAMES[:1], NAMES)
            and all(type(v) is bytes and v for m in members for v in m.values()), "encoder member order")
    for m in members:
        require(24 + sum(24 + len(k) + len(v) for k, v in m.items()) <= pack.LIMIT, "package capacity")


def verify_payload(raw, members):
    """Parse the entire native stream independently, including all modes and lengths."""
    require(type(raw) is bytes and 24 <= len(raw) <= pack.LIMIT
            and struct.unpack_from("<8s2Q", raw) == (b"HIAREL01", len(members), 0), "package header")
    pos = 24
    for name, expected in members.items():
        label = name.encode("ascii")
        require(pos + 24 <= len(raw)
                and struct.unpack_from("<3Q", raw, pos) == (len(label), 0o400, len(expected)), "package metadata")
        pos += 24
        require(raw.startswith(label, pos) and raw.startswith(expected, pos + len(label)), "package payload")
        pos += len(label) + len(expected)
    require(pos == len(raw), "package trailer")


def admitted_source(selection, sources):
    source = read(pack.ROOT / SOURCE)
    require(sources.get(SOURCE) == digest(source) and "source_envelope" in selection
            and digest(selection["source_envelope"]) == IMAGE, "writer cold source or envelope")
    return source


def produce(root, members, selection, sources):
    validate_members(members)
    source = admitted_source(selection, sources)
    runner = pack.ReleasePack("encoder", selection, sources)
    directory = root / "packages"
    directory.mkdir(mode=0o700)
    writer = runner._compile(directory, "cli", {"cli": source})["cli"]
    require(digest(writer) == WRITER, "unexpected encoder package executable")
    inspect_executable(writer)
    packages = []
    for i, fields in enumerate(members):
        parts = []
        for j, data in enumerate(fields.values()):
            part = runner._run(directory, f"field-{i}-{j}", selection["source_envelope"], b"L" + data)
            require(len(part) == len(data) + 8 and int.from_bytes(part[:8], "little") == len(data)
                    and part[8:] == data, "package length record")
            parts.append(part)
        request = (b"R", b"E")[i] + b"".join(parts)
        raw = runner._run(directory, f"package-{i}", writer, request)
        verify_payload(raw, fields)
        packages.append(raw)
    receipt = dict(schema=SCHEMA, writer_source_sha256=digest(source), executable_sha256=WRITER,
                   source_builder_manifest_sha256=digest(selection["manifest"]),
                   source_builder_image_sha256=digest(selection["image"]),
                   source_envelope=runner.envelopes["cli"], commands=runner.commands, host_pack_fallback=False)
    with (directory / "receipt.json").open("x") as stream:
        json.dump(receipt, stream, sort_keys=True, indent=2, allow_nan=False)
        stream.write("\n")
    proof = readback(root, members, selection, sources, packages)
    return tuple(packages), proof


def readback(root, members, selection, sources, packages):
    pack._recheck_native_selection(selection)
    validate_members(members)
    source = admitted_source(selection, sources)
    d = root / "packages"
    base = d / "native-pack"
    raw = read(d / "receipt.json")
    receipt = json.loads(raw)
    inputs = {"cli": source}
    env = receipt["source_envelope"]
    batch = pack._batch(inputs)
    rows = receipt["commands"]
    require(receipt["schema"] == SCHEMA and receipt["host_pack_fallback"] is False
            and receipt["source_builder_image_sha256"] == digest(selection["image"])
            and receipt["source_builder_manifest_sha256"] == digest(selection["manifest"])
            and receipt["writer_source_sha256"] == digest(source) and receipt["executable_sha256"] == WRITER
            and len(packages) == 2 and len(rows) == 7, "package writer receipt")
    framed = struct.pack("<Q", len(source)) + source
    for cmd, data, result in zip(env["commands"], (b"L" + source, b"P" + framed), (framed, batch), strict=True):
        require(same(cmd, dict(kernel_seals=15, wall_limit_seconds=20, returncode=0,
                    input_sha256=digest(data), output_sha256=digest(result), input_bytes=len(data),
                    output_bytes=len(result))), "source envelope command")
    require(env["profile"] == "P" and env["schema"] == "hepta.hia.source-envelope-execution.v1"
            and env["image_sha256"] == IMAGE and env["verified_members"] == ["cli"]
            and env["hosted_wire_fallback"] is False and env["wire_sha256"] == digest(batch),
            "package source envelope")
    steps = iter(rows)
    images = check_command(base, next(steps), "cli", digest(selection["image"]), batch, "build")
    require(digest(pack._images(images, inputs)["cli"]) == WRITER, "writer readback")
    for i, fields in enumerate(members):
        parts = []
        for j, data in enumerate(fields.values()):
            part = check_command(base, next(steps), f"field-{i}-{j}", IMAGE, b"L" + data)
            require(part == struct.pack("<Q", len(data)) + data, "package field")
            parts.append(part)
        payload = (b"R", b"E")[i] + b"".join(parts)
        out = check_command(base, next(steps), f"package-{i}", WRITER, payload)
        require(out == packages[i], "package stream changed")
        verify_payload(out, fields)
    pack._recheck_native_selection(selection)
    return dict(schema=SCHEMA, executable_sha256=WRITER, source_sha256=digest(source),
                source_builder_manifest_sha256=digest(selection["manifest"]),
                receipt_sha256=digest(raw), commands=len(rows), source_envelope_commands=len(env["commands"]),
                packages=[digest(x) for x in packages], host_pack_fallback=False)
