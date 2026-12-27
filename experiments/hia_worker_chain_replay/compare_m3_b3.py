"""Read-only static comparison of the e34644b Worker ET_REL and B3 flat image.

This is a narrow layout check, with no linker, loader, native calls or image outputs.
"""
from hashlib import sha256
import argparse
import json
from pathlib import Path
from struct import Struct, unpack_from

HEAD = "e34644b877621cb6e549c15f2cfd2f894d1b24ae"
TREE = "8ce93732979a069a2bd9ccf08fa43bd65eb8453b"
WORKER_REPORT = "91c16ae9bbad4d3196dc67918c723c4d5c8387276cd7c04e00de30501b7836f9"
COLD_REPORT = "c9b92ffd9b20286fa973a04aec291ce3f9742c715a4a2a9580a3b01955cd8893"
SOURCE = "30381e13a4a993d78d118169f4d5b91e6a6ac1dee4dc3adacc1d59b43a69da35"
CORE = "9f64aa36469582c5dd8671c5f54d63aee9cd5ce52025a2577914eeeef7b5539e"
OBJECT = "f84ed62f275337a0aad8d69a4216116efb6791147b468d9f04f69d2f11f344f6"
FLAT = "b795b6c7113388d6beb58e0e545164ad1cd03cc30ab07a7786b740efe4b9df96"
EXPORTS = ["f32", "f66", "f67", "f92", "f96", "f97", "f98", "f99"]
HEADER = Struct("<16sHHIQQQIHHHHHH")
SECTION = Struct("<IIQQQQIIQQ")
SYMBOL = Struct("<IBBHQQ")
FLAT_ENTRY = bytes.fromhex(
    "554889e54883ec404889bdc0ffffff4889b5c8ffffff488995d0ffffff48898dd8ffffff"
    "4c8985e0ffffff4c898de8ffffff488dbdc0ffffff488db5f8ffffffe809000000488b85f8ffffffc9c3")
SCALAR_PREFIX = bytes.fromhex(
    "554889e54881ec500000004889f8488985b0ffffff488dbdb0ffffff488db5c0ffffffe8")
SCALAR_SUFFIX = bytes.fromhex("488b85c0ffffffc9c3")


def require(ok, why):
    if not ok:
        raise ValueError(why)


def digest(data):
    return sha256(data).hexdigest()


def read(path, pin=None, limit=4 << 20):
    require(path.is_file() and not path.is_symlink(), "expected regular file " + path.name)
    with path.open("rb") as f:
        data = f.read(limit + 1)
    require(len(data) <= limit and (pin is None or digest(data) == pin), "identity: " + path.name)
    return data


def as_json(data):
    return json.dumps(data, sort_keys=True, separators=(",", ":"), ensure_ascii=False).encode()


def cold_check(cold, pin):
    result = json.loads(read(cold, pin))
    require(result["status"] == "COLD_SELFHOST_REPLAY_PASS" and len(result["checks"]) == 11
            and all(v is True for v in result["checks"].values())
            and result["source_manifest"]["examples/hia_bootstrap/selfhost.hepta"] == SOURCE
            and result["generation_sha256"] == [FLAT] * 3, "unqualified cold record")
    base = cold.with_suffix(".cold")
    evidence = base / "qualification.evidence"
    # Hash the whole nested receipt in bounded space. Its first JSON value is
    # the ABI. Compare the retained B3 receipt to the canonical nested record.
    receipt = json.loads(read(evidence / "B3.receipt.json"))
    token = as_json(receipt)
    require(0 < len(token) < 8192, "unexpected receipt length")
    nested = base / "qualification.json"
    require(nested.is_file() and not nested.is_symlink() and nested.stat().st_size < 64 << 20,
            "unexpected qualification file")
    hasher, tail, matches = sha256(), b"", 0
    with nested.open("rb") as f:
        for chunk in iter(lambda: f.read(1 << 18), b""):
            if not tail:
                require(chunk.startswith(b'{"abi":'), "unexpected ABI layout")
                abi, _ = json.JSONDecoder().raw_decode(chunk[7:8192].decode())
            hasher.update(chunk)
            matches += (tail + chunk).count(token)
            tail = chunk[-(len(token) - 1):]
    require(hasher.hexdigest() == result["nested_report_sha256"] and matches == 1,
            "nested generation binding")
    require(abi["entry"] == "f0" and abi["calling_convention"] == "SysV AMD64"
            and abi["core_types"] == ["readbuf", "mutbuf", "mutbuf"] and abi["core_return"] == "u32"
            and abi["parameters"] == ["source_ptr", "source_len_u64", "output_ptr", "output_len_u64",
                                      "workspace_ptr", "workspace_len_u64"], "unexpected B3 ABI")
    raw = read(evidence / "B3.image.bin", FLAT)
    require(receipt["case"] == "B3" and receipt["status"] == "returned" and receipt["abi_status"] == 0
            and receipt["format"] == "flat-x86-64" and receipt["return_encoding"] == "zero-extended-u32"
            and receipt["source_sha256"] == receipt["input_sha256"] == SOURCE
            and receipt["produced_bytes"] == len(raw) == receipt["core_u32"]
            and receipt["produced_sha256"] == receipt["image_sha256"] == FLAT
            and receipt["source_unchanged"] is True and read(evidence / "B2.image.bin", FLAT) == raw,
            "unexpected B3 evidence")
    require(len(read(evidence / "B3.input.bin", SOURCE)) == receipt["input_bytes"], "input extent")
    return raw


def worker_check(directory, pin):
    report = json.loads(read(directory / "report.json", pin))
    build = json.loads(read(directory / "complete-compiler-build.json"))
    enc = json.loads(read(directory / "complete-compiler-encoding.json"))
    subject = report["complete_compiler"]
    emission = subject["emission"]
    generation = report["generation_installation"]
    origin = generation["generation"]
    require(report["status"] == "ACTUAL_INSTALLED_CURRENT_V9_GENERATION_NATIVE_JSON_CORE_WORKER_TOOL_PATH_PASS"
            and len(report["checks"]) == 19 and all(v is True for v in report["checks"].values())
            and (origin["head"], origin["tree"], origin["generation"]) == (HEAD, TREE, 3)
            and generation["compiler_source_sha256"] == subject["source_sha256"] == SOURCE,
            "wrong Worker source or generation")
    require(report["scope"]["object_only"] is True and report["scope"]["generated_object_invocations"] == 0
            and generation["scope"]["execution_authority"] is False and not generation["scope"]["release_qualified"]
            and subject["compiler_entry_f0_exported"] is False and subject["native_target_executions"] == 0
            and subject["full_compiler_execution_claimed"] is False
            and subject["borrowed_export_refusal"]["error"]["code"] == "E_HIA_TYPE"
            and report["shared_refusal"]["error"]["code"] == "E_HIA_SELFHOST_PROFILE"
            and set(report["execution_refusals"]) == {"hia_adopt", "hia_evaluate", "hia_rollback", "hia_slot_status"}
            and all(v["status"] == "rejected" and v["error"]["code"] == "E_HIA_MODULE_V9_PROFILE"
                    for v in report["execution_refusals"].values()), "profile scope changed")
    producer = build["native_build"]["producer_receipt"]
    require(digest(as_json(build)) == emission["build_receipt"]["sha256"]
            and build["native_artifact"] == emission["native_artifact"] == enc["subject"]["native_artifact"]
            and enc["subject"]["build_receipt"] == emission["build_receipt"] and enc == subject["encoding"]
            and build["candidate"] == emission["candidate"] == subject["candidate"] == enc["candidate"]
            and producer["module_installation"] == generation and build["foreign_buffer_exports"] == []
            and producer["target"] == "x86_64-unknown-linux-gnu" and build["output_kind"] == "object"
            and producer["claims"]["generated_program_executed"] is False
            and producer["status"] == "native_emitted_not_executed", "build scope or binding")
    check, = enc["checks"]
    require(check["claim"] == "encoding_check" and check["status"] == "proved"
            and check["global_safety_proved"] is False and check["execution_authority_granted"] is False,
            "encoding scope")
    require(subject["object_sha256"] == build["object_sha256"] == producer["artifact_sha256"]
            == emission["native_artifact"]["sha256"] == OBJECT
            and subject["candidate"]["sha256"] == subject["canonical_core_sha256"]
            == build["core_sha256"] == producer["core_sha256"] == CORE, "wrong artifact")
    obj = read(directory / "complete-compiler.o", OBJECT)
    artifacts = directory / "agent-state/artifacts"
    require(len(obj) == subject["object_bytes"] == producer["artifact_bytes"]
            and obj == read(artifacts / OBJECT, OBJECT), "retained object differs")
    core = json.loads(read(artifacts / CORE, CORE))
    functions = core["functions"]
    entry = functions[0]
    require(core["schema"] == "hepta.hia.program.v9" and "exports" not in core and entry["name"] == "f0"
            and [p["type"] for p in entry["params"]] == ["readbuf", "mutbuf", "mutbuf"]
            and entry["returns"] == ["u32"] and len(functions) == subject["functions"] == 126
            and sum(len(f["blocks"]) for f in functions) == subject["blocks"] == 1520
            and sum(len(b["ops"]) for f in functions for b in f["blocks"]) == subject["operations"] == 8057,
            "Core extent or f0 signature")
    scalars = [f["name"] for f in functions if [p["type"] for p in f["params"]] == ["u64"]
               and f["returns"] == ["u64"]]
    require(scalars == subject["implicit_scalar_exports"] == producer["exports"] == EXPORTS
            and producer["binary_inventory"] == {"defined": EXPORTS, "undefined": []}
            and build["signatures"] == {name: {"params": ["u64"], "returns": ["u64"]} for name in EXPORTS},
            "scalar ABI")
    return obj


def layout(obj, flat):
    """Narrow parser for this snapshot. Derive both boundaries from the records."""
    ident, kind, machine, ver, entry, ph, sh, flags, hs, ps, pn, ss, count, strings = HEADER.unpack_from(obj)
    require(ident == b"\x7fELF\x02\x01\x01" + bytes(9) and (kind, machine, ver) == (1, 62, 1)
            and (entry, ph, flags, ps, pn) == (0, 0, 0, 0, 0)
            and (hs, ss, count, strings) == (HEADER.size, SECTION.size, 7, 4)
            and sh + count * ss == len(obj), "ELF header")
    sections = [SECTION.unpack_from(obj, sh + i * ss) for i in range(count)]

    def data(i):
        offset, size = sections[i][4:6]
        require(offset + size <= sh, "section extent")
        return obj[offset:offset + size]

    def string(table, offset):
        end = table.find(b"\0", offset)
        require(0 <= offset <= end, "unterminated name")
        return table[offset:end].decode("ascii")

    names = [string(data(strings), row[0]) for row in sections]
    require(names == ["", ".text", ".symtab", ".strtab", ".shstrtab", ".note.GNU-stack", ".rela.text"]
            and [row[1] for row in sections] == [0, 1, 2, 3, 3, 1, 4]
            and [row[2] for row in sections] == [0, 6, 0, 0, 0, 0, 0]
            and sections[1][3:5] == (0, hs) and sections[1][8] == 16
            and sections[2][6:] == (3, 2, 8, SYMBOL.size) and not data(5), "section inventory")
    require(sections[6][5:] == (0, 2, 1, 8, 24), "relocation inventory")
    text, syms, strs = data(1), data(2), data(3)
    require(len(syms) == 10 * SYMBOL.size and not any(syms[:SYMBOL.size])
            and SYMBOL.unpack_from(syms, SYMBOL.size) == (0, 3, 0, 1, 0, 0), "local symbols")
    globals_ = [SYMBOL.unpack_from(syms, i * SYMBOL.size) for i in range(2, 10)]
    require([string(strs, row[0]) for row in globals_] == EXPORTS, "public symbols")
    boundary = globals_[0][4]
    end = boundary
    destinations = set()
    for _, info, visibility, section, start, size in globals_:
        require((info, visibility, section, start, size) == (0x12, 0, 1, end, 49), "wrapper extent")
        wrapper = text[start:start + size]
        require(wrapper[:36] == SCALAR_PREFIX and wrapper[40:] == SCALAR_SUFFIX, "scalar ABI wrapper")
        destination = start + 40 + unpack_from("<i", wrapper, 36)[0]
        require(0 < destination < boundary and destination not in destinations, "scalar call inventory")
        destinations.add(destination)
        end += size
    require(end == len(text), "extra text after wrappers")
    # Verify the B3 adapter and derive its end from the relative CALL in
    # that adapter. No symbol is synthesized for the private ET_REL area.
    require(flat.startswith(FLAT_ENTRY), "flat ABI wrapper")
    begin = 69 + unpack_from("<i", flat, 65)[0]
    require(begin == len(FLAT_ENTRY) and boundary == len(flat) - begin, "body extent")
    before, after = flat[begin:], text[:boundary]
    require(before == after, "body bytes")
    return {
        "identity": {"file_equal": obj == flat, "entire_text_equal": text == flat,
                     "body_equal": True, "body_mismatched_bytes": 0,
                     "body_sha256": digest(after), "body_bytes": boundary,
                     "object_minus_flat_bytes": len(obj) - len(flat)},
        "flat": {"format": "flat-x86-64", "bytes": len(flat), "sha256": digest(flat),
                 "prefix_bytes": begin, "body_half_open": [begin, len(flat)],
                 "entry": "SysV AMD64 f0 (readbuf, mutbuf, mutbuf) -> u32, zero-extended"},
        "worker": {"format": "ELF64 little-endian x86-64 ET_REL", "bytes": len(obj),
                   "sha256": digest(obj), "e_entry": entry, "program_headers": pn,
                   "sections": names[1:], "text_file_offset": hs, "text_bytes": len(text),
                   "text_sha256": digest(text), "non_text_bytes": len(obj) - len(text),
                   "body_in_text_half_open": [0, boundary], "text_relocations": 0,
                   "undefined_named_symbols": [], "global_functions": EXPORTS,
                   "wrapper_abi": "(u64) -> u64", "each_wrapper_bytes": 49,
                   "wrapper_bytes": end - boundary, "f0_exported": False},
    }


def controls(obj, flat):
    def flip(data, pos):
        return data[:pos] + bytes([data[pos] ^ 1]) + data[pos+1:]

    sh = HEADER.unpack_from(obj)[6]
    names = SECTION.unpack_from(obj, sh + 3 * SECTION.size)[4]
    text_len = SECTION.unpack_from(obj, sh + SECTION.size)[5]
    rejected = []
    for bad_obj, bad_flat, expected in [
            (flip(obj, 24), flat, "ELF header"),
            (flip(obj, sh + 6 * SECTION.size + 32), flat, "relocation inventory"),
            (flip(obj, names + 2), flat, "public symbols"),
            (flip(obj, 64 + text_len - 1), flat, "scalar ABI wrapper"),
            (obj, flip(flat, 0), "flat ABI wrapper"),
            (obj, flat[:-1], "body extent"),
            (flip(obj, 64), flat, "body bytes"),
            (obj, flip(flat, len(flat) - 1), "body bytes")]:
        try:
            layout(bad_obj, bad_flat)
        except ValueError as error:
            require(str(error) == expected, "unexpected control failure")
            rejected.append(expected)
        else:
            raise ValueError("missed control: " + expected)
    return rejected


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--worker", required=True, type=Path)
    parser.add_argument("--cold", required=True, type=Path)
    parser.add_argument("--worker-sha256", default=WORKER_REPORT)
    parser.add_argument("--cold-sha256", default=COLD_REPORT)
    args = parser.parse_args()
    flat = cold_check(args.cold, args.cold_sha256)
    obj = worker_check(args.worker, args.worker_sha256)
    result = layout(obj, flat)
    result.update(schema="hia.experiment.m3-b3-static-comparison.v1",
                  status="SHARED_BODY_BYTE_EQUAL", head=HEAD, tree=TREE,
                  source_sha256=SOURCE, canonical_core_sha256=CORE,
                  worker_report_sha256=args.worker_sha256, cold_report_sha256=args.cold_sha256,
                  negative_controls=controls(obj, flat),
                  observation="static bytes and retained receipts only",
                  worker_profile="development object only",
                  generated_object_executions=0, execution_authority=False,
                  full_compiler_execution_claimed=False, independent_semantic_proof=False)
    print(json.dumps(result, sort_keys=True, indent=2))
