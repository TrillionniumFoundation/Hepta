"""Independent standard-library readback of existing CFG compilation originals.

No project import, compiler call, VM, code mapping, target execution or workflow
is performed. All comparisons operate on already produced bytes.
"""
from pathlib import Path
import hashlib
import json
import stat
import struct

HERE = Path(__file__).resolve().parent
BASE = HERE.parent
EMISSION = BASE / "current-budgeted-cfg-emission-001"
FAILED = BASE / "current-budgeted-cfg-build-001"
BUILD = BASE / "current-budgeted-cfg-build-002"
OUT = BUILD / "attempt002"


def pin(raw):
    return {"bytes": len(raw), "sha256": hashlib.sha256(raw).hexdigest(),
            "git_blob": hashlib.sha1(b"blob " + str(len(raw)).encode() + b"\0" + raw).hexdigest()}


def raw(path):
    return path.read_bytes()


def doc(path):
    return json.loads(raw(path))


def fixed(path, expected):
    value = raw(path)
    assert pin(value) == {k: expected[k] for k in ("bytes", "sha256", "git_blob")}, str(path)
    return value


def physical(path):
    s = path.lstat()
    return [s.st_dev, s.st_ino, s.st_mode, s.st_nlink, s.st_uid, s.st_gid,
            s.st_size, s.st_mtime_ns, s.st_ctime_ns]


def complete_record(path, expected):
    fixed(path, expected)
    assert stat.S_IMODE(path.lstat().st_mode) == expected["mode"]
    assert physical(path) == expected["physical"]
    for key, value in expected["parents"].items():
        s = Path(key).lstat()
        assert [s.st_dev, s.st_ino, s.st_mode, s.st_uid, s.st_gid] == value


def source_map(snapshot, root):
    assert snapshot["errors"] == {}
    for name, expected in snapshot["files"].items():
        complete_record(root / name, expected)


def paths_map(snapshot):
    assert snapshot["errors"] == {}
    for path, expected in snapshot["files"].items():
        complete_record(Path(path), expected)


def object_data(data):
    assert data[:7] == b"\x7fELF\x02\x01\x01"
    assert struct.unpack_from("<HHI", data, 16) == (1, 62, 1)
    assert data[48:52] == b"HCC1"
    table = struct.unpack_from("<Q", data, 40)[0]
    assert struct.unpack_from("<3H", data, 58) == (64, 7, 4)
    assert table + 7 * 64 <= len(data)
    sections = [struct.unpack_from("<IIQQQQIIQQ", data, table + i * 64) for i in range(7)]
    for section in sections:
        assert section[4] + section[5] <= len(data)
    text, sym, names, rela = [sections[i] for i in (1, 2, 3, 6)]
    assert text[1:5] == (1, 6, 0, 64)
    assert sym[1] == 2 and sym[6] == 3 and sym[9] == 24 and sym[5] % 24 == 0
    assert names[1] == 3 and rela[1] == 4 and rela[6:8] == (2, 1) and rela[9] == 24 and rela[5] % 24 == 0
    symbols = []
    for offset in range(sym[4], sym[4] + sym[5], 24):
        fields = struct.unpack_from("<IBBHQQ", data, offset)
        name_at = names[4] + fields[0]
        assert fields[0] < names[5]
        end = data.index(b"\0", name_at, names[4] + names[5])
        symbols.append({"name": data[name_at:end].decode("ascii"), "fields": list(fields)})
    relocations = [struct.unpack_from("<QQq", data, offset)
                   for offset in range(rela[4], rela[4] + rela[5], 24)]
    return data[text[4]:text[4] + text[5]], symbols, relocations


def main():
    summary = {"schema": "hepta.current-budgeted-cfg-original-independent-readback.v1",
               "status": "FAIL", "project_imported": False, "native_calls_run": 0,
               "target_executed": False, "whole_compiler_qualified": False,
               "physical_disjointness_or_ownership_established": False}
    emission = doc(EMISSION / "RESULT.json")
    assert pin(raw(EMISSION / "RESULT.json"))["git_blob"] == "ef808f94ef5b65850d1461ac6e3e811c2a7d2428"
    assert emission["status"] == "NATIVE_CFG_OWNER_EMISSION_PASS" and len(emission["calls"]) == 9
    assert all(emission[k] is True for k in ("source_unchanged", "frozen_unchanged", "images_unchanged"))
    assert emission["finally_errors"] == {} and emission["generated_target_executed"] is False
    emission_inputs = doc(EMISSION / "INPUTS.json")
    for call in emission["calls"]:
        assert call["returncode"] == 0 and not call["timed_out"] and call["root_reaped"] and not call["group_present_after_cleanup"]
        for suffix, field in (("stdin", "input"), ("stdout", "stdout"), ("stderr", "stderr")):
            fixed(EMISSION / "calls" / (call["label"] + "." + suffix + ".bin"), call[field])
    for role in ("frontend", "object", "linker"):
        core = raw(EMISSION / "calls" / (role + "-core.stdout.bin"))
        assert core == fixed(Path(emission_inputs["canonical_core"][role]["path"]), emission_inputs["canonical_core"][role])
        assert raw(EMISSION / "calls" / (role + "-project.stdin.bin")) == b"[" + core + b',"f0",1]'
        assert raw(EMISSION / "calls" / (role + "-project.stdout.bin")) == raw(EMISSION / "calls" / (role + "-flat.stdin.bin"))
    for name in emission["images"]:
        complete_record(EMISSION / "images" / name, emission["images_before"][name])
        assert emission["images_after"][name] == emission["images_before"][name]
    assert raw(EMISSION / "SOURCE_BEFORE.json") == raw(EMISSION / "SOURCE_AFTER.json")
    assert raw(EMISSION / "FROZEN_BEFORE.json") == raw(EMISSION / "FROZEN_AFTER.json")
    source_map(doc(EMISSION / "SOURCE_BEFORE.json"), Path(emission_inputs["source_root"]))
    paths_map(doc(EMISSION / "FROZEN_BEFORE.json"))
    failed = doc(FAILED / "attempt001/RESULT.json")
    failed_child = doc(FAILED / "attempt001/00-prepare/CHILD_RESULT.json")
    assert failed["status"] == "FAIL" and len(failed["phases"]) == 1
    assert failed_child["native_component_calls"] == 0 and "native_call_started" not in failed_child
    assert failed_child["first_exception"]["message"] == "actual request bytes differ from the source projection"
    result = doc(OUT / "RESULT.json")
    assert pin(raw(OUT / "RESULT.json"))["git_blob"] == "302cea7a4e37b960d123e8594bb40a721fb3df44"
    assert result["success"] is True and result["completed_native_component_calls"] == 7
    assert result["source_unchanged"] and result["frozen_inputs_unchanged"] and not result["finally_errors"]
    assert result["target_executed"] is False and result["installed_entry_executed"] is False
    phases = ["prepare", "frontend0", "frontend1", "frontend2", "object0", "object1", "object2", "link", "inspect"]
    assert [p["phase"] for p in result["phases"]] == phases
    source = Path(doc(BUILD / "INPUTS.json")["source_root"])
    source_initial, frozen_initial = doc(OUT / "SOURCE_INITIAL.json"), doc(OUT / "FROZEN_INITIAL.json")
    assert source_initial == doc(OUT / "SOURCE_FINAL.json")
    assert frozen_initial == doc(OUT / "FROZEN_FINAL.json")
    source_map(source_initial, source)
    paths_map(frozen_initial)
    for index, phase in enumerate(phases):
        path = OUT / (str(index).zfill(2) + "-" + phase)
        process = doc(path / "PROCESS.json")
        assert result["phases"][index] == process
        child = doc(path / "CHILD_RESULT.json")
        assert process["success"] and process["returncode"] == 0 and not process["timed_out"]
        assert process["budget_seconds"] == (60 if phase in ("prepare", "inspect") else 30)
        assert process["term_seconds"] == process["kill_seconds"] == 3
        assert process["root_reaped"] and process["group_absent_after_cleanup"] and process["echild_after_reap"]
        assert not process["group_present_after_wait"] and not process["finally_errors"]
        assert child["success"] and child["native_component_calls"] == (0 if phase in ("prepare", "inspect") else 1)
        assert child["target_executed"] is False and child["installed_entry_executed"] is False
        for filename in ("stdout", "stderr", "SPEC.json", "CHILD_RESULT.json"):
            complete_record(path / filename, process[filename])
        assert doc(path / "SOURCE_BEFORE.json") == doc(path / "SOURCE_AFTER.json") == source_initial
        assert doc(path / "FROZEN_BEFORE.json") == doc(path / "FROZEN_AFTER.json") == frozen_initial
        assert doc(path / "INPUTS_BEFORE.json") == doc(path / "INPUTS_AFTER.json")
        paths_map(doc(path / "INPUTS_AFTER.json"))
        source_map(doc(path / "OUTPUTS.json"), path)
    source_map(doc(OUT / "OUTPUT_MANIFEST.json"), OUT)
    module_paths = [OUT / (f"{4+i:02d}-object{i}") for i in range(3)]
    objects = []
    for i, path in enumerate(module_paths):
        front = OUT / (f"{1+i:02d}-frontend{i}")
        child = doc(path / "CHILD_RESULT.json")
        packet = raw(front / "output.bin")
        assert pin(packet) == child["input_pin"]
        assert fixed(Path(doc(path / "SPEC.json")["input"]["path"]), child["input_pin"]) == packet
        assert packet[:8] == b"HIACBC01"
        objects.append(fixed(path / "output.bin", child["output_pin"]))
    link = OUT / "07-link"
    link_child = doc(link / "CHILD_RESULT.json")
    entry = b".hia_budget_cfg_v1_m77_r1_e0e_p03.f25"
    frame = struct.pack("<4Q", int.from_bytes(b"HIACCL01", "little"), 3, len(entry), 3) + entry
    frame += b"".join(struct.pack("<Q", len(o)) + o for o in objects)
    assert raw(link / "normal-link-frame.bin") == frame
    assert link_child["object_pins"] == [pin(o) for o in objects]
    inspect = OUT / "08-inspect"
    payload, image, descriptor = (raw(p) for p in (link / "output.bin", inspect / "linked-image.elf", inspect / "descriptor.bin"))
    assert payload == image + descriptor and len(descriptor) == 256
    words = struct.unpack("<32Q", descriptor)
    assert words[:2] == (int.from_bytes(b"HIACCA01", "little"), 1)
    assert words[2:12] == (len(image), 232, 1816, 18, 256, 3298, 3, 16, 1, 14)
    assert words[12:28] == (7, 7, 1) + (0,) * 13
    assert words[28:] == (int.from_bytes(b"HCC1", "little"), 0, 256, 3)
    assert image[:7] == b"\x7fELF\x02\x01\x01" and image[48:52] == b"HCC1"
    assert image[232:256] == b"\x0f\x0b" + bytes(22)
    decoded = [object_data(o) for o in objects]
    offsets, cursor = [], 256
    for text, _, _ in decoded:
        cursor = (cursor + 15) & ~15
        offsets.append(cursor)
        cursor += len(text)
    assert cursor == words[7]
    definitions = {}
    for i, (_, symbols, _) in enumerate(decoded):
        for symbol in symbols:
            fields = symbol["fields"]
            if fields[1] == 18 and fields[3] == 1:
                assert symbol["name"] not in definitions
                definitions[symbol["name"]] = offsets[i] + fields[4]
    relocations = []
    for i, (text, symbols, relas) in enumerate(decoded):
        amended = bytearray(text)
        for position, info, addend in relas:
            assert info & 0xffffffff == 4 and addend == -4 and position + 4 <= len(text)
            symbol = symbols[info >> 32]
            assert symbol["fields"][3] == 0
            target = definitions[symbol["name"]]
            field = offsets[i] + position
            value = target - field - 4
            assert -(1 << 31) <= value < 1 << 31
            amended[position:position+4] = struct.pack("<i", value)
            relocations.append({"object": i, "offset": position, "linked_field": field,
                                "target": target, "rel32": value, "symbol": symbol["name"]})
        assert image[offsets[i]:offsets[i]+len(text)] == bytes(amended)
    assert len(relocations) == 2 and [len(x[2]) for x in decoded] == [2, 0, 0]
    wrapper = image[words[4]:words[4]+18]
    assert wrapper[:5] == b"\x55\x48\x89\xe5\xba" and wrapper[9] == 0xe8 and wrapper[14:] == b"\x31\xc0\xc9\xc3"
    assert struct.unpack_from("<I", wrapper, 5)[0] == ((6 << 20) << 9) | 256
    target = words[4] + 14 + struct.unpack_from("<i", wrapper, 10)[0]
    assert target == 256
    summary.update(status="COMPLETE_ORIGINAL_DATA_READBACK_PASS", original_owner_calls=9,
                   original_component_calls=7, original_phases=9, original_prepare_failure_preserved=True,
                   complete_source_files=len(source_initial["files"]), frozen_files=len(frozen_initial["files"]),
                   complete_declared_output_files=len(doc(OUT / "OUTPUT_MANIFEST.json")["files"]),
                   all_current_source_and_frozen_full_physical_records_equal=True,
                   object_pins=[pin(o) for o in objects], object_text_offsets=offsets,
                   complete_object_text_with_only_real_relocations_matches_final_image=True,
                   relocations=relocations, wrapper_offset=words[4], wrapper_target=target,
                   root_initial_budget=struct.unpack_from("<I", wrapper, 5)[0],
                   payload=pin(payload), image=pin(image), descriptor=pin(descriptor),
                   owner_result=pin(raw(EMISSION / "RESULT.json")), component_result=pin(raw(OUT / "RESULT.json")))
    (HERE / "READBACK.json").write_text(json.dumps(summary, sort_keys=True, indent=2) + "\n")
    print(json.dumps(summary, sort_keys=True))


if __name__ == "__main__":
    main()
