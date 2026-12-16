"""Read the retained component build as data; no project imports or execution."""
from pathlib import Path
import hashlib
import json
import os
import stat
import struct
import traceback

ROOT = Path(__file__).resolve().parent
ATTEMPT = ROOT / "attempt002"
DEST = ROOT / "readback001"
PHASES = ("prepare", "frontend0", "frontend1", "object0", "object1", "link", "inspect")
PIN_KEYS = ("bytes", "sha256", "git_blob")
RESULT_PIN = {"bytes": 67121, "sha256": "3e4e4ea2df33139801c12c3c1e9dac513ed4c906310a37176ba87511e1d0fcbd", "git_blob": "db43cf1393273650d4ab0f8127257978f12630cf"}
INPUTS_PIN = {"bytes": 69689, "sha256": "bc7d1db3fcf5581d915d29f6f36ef584739b4a3720d4970b9c0ec71e8c1f2377", "git_blob": "5f1f6a826dedd990c929bcd54dc089014feecf3b"}


def pin(raw):
    return {"bytes": len(raw), "sha256": hashlib.sha256(raw).hexdigest(),
            "git_blob": hashlib.sha1(b"blob " + str(len(raw)).encode() + b"\0" + raw).hexdigest()}


def require(condition, label):
    if not condition:
        raise ValueError(label)


def fixed(raw, expected, label):
    actual = pin(raw)
    require(all(actual[k] == expected[k] for k in PIN_KEYS if k in expected), label)
    return actual


def load(path):
    return json.loads(path.read_bytes())


def wire(value):
    return json.dumps(value, sort_keys=True, separators=(",", ":"), ensure_ascii=False, allow_nan=False).encode()


def physical(s):
    return [s.st_dev, s.st_ino, s.st_mode, s.st_nlink, s.st_uid, s.st_gid,
            s.st_size, s.st_mtime_ns, s.st_ctime_ns]


def parent_ids(path):
    result = {}
    for parent in reversed(path.parents):
        s = parent.lstat()
        require(stat.S_ISDIR(s.st_mode), "parent is not a directory: " + str(parent))
        result[str(parent)] = [s.st_dev, s.st_ino, s.st_mode, s.st_uid, s.st_gid]
    return result


def observe_file(path):
    before = path.lstat()
    require(stat.S_ISREG(before.st_mode) and before.st_nlink == 1,
            "original is not a regular single-link file: " + str(path))
    parents = parent_ids(path)
    raw = path.read_bytes()
    require(physical(before) == physical(path.lstat()) and parents == parent_ids(path),
            "original changed during data reading: " + str(path))
    return raw, {**pin(raw), "mode": stat.S_IMODE(before.st_mode),
                 "physical": physical(before), "parents": parents}


def check_map(path, base):
    value = load(path)
    require(value["errors"] == {}, "map recorded an error: " + str(path))
    for name, expected in value["files"].items():
        target = Path(name) if Path(name).is_absolute() else base / name
        raw, actual = observe_file(target)
        fixed(raw, expected, "map content: " + str(target))
        for key in ("mode", "physical", "parents"):
            require(actual[key] == expected[key], "map physical field " + key + ": " + str(target))
    return len(value["files"])


def check_bound_rows(value):
    count = 0
    if isinstance(value, dict):
        if all(k in value for k in ("path", "bytes", "sha256", "git_blob")):
            path = Path(value["path"])
            require(path.is_absolute(), "phase input path must be absolute")
            fixed(observe_file(path)[0], value, "phase input content: " + str(path))
            count += 1
        for item in value.values():
            count += check_bound_rows(item)
    elif isinstance(value, list):
        for item in value:
            count += check_bound_rows(item)
    return count


def elf_object(raw):
    require(raw[:7] == b"\x7fELF\x02\x01\x01", "ELF class/data/version")
    require(struct.unpack_from("<HHI", raw, 16) == (1, 62, 1), "ELF relocatable x86-64 type")
    shoff = struct.unpack_from("<Q", raw, 40)[0]
    shsize, shnum, shstrndx = struct.unpack_from("<HHH", raw, 58)
    require(shsize == 64 and shnum == 7 and shstrndx < shnum and shoff + shsize * shnum == len(raw), "ELF section extent")
    sections = [list(struct.unpack_from("<IIQQQQIIQQ", raw, shoff + i * shsize)) for i in range(shnum)]
    output = {"sections": sections, "symbol_tables": [], "relocation_tables": []}
    for i, row in enumerate(sections):
        require(row[4] + row[5] <= len(raw), "ELF section bounds")
        if row[1] == 2:
            require(row[9] == 24 and row[5] % 24 == 0 and row[6] < shnum, "symbol table bounds")
            st = sections[row[6]]
            strings = raw[st[4]:st[4] + st[5]]
            symbols = []
            for index in range(row[5] // 24):
                fields = list(struct.unpack_from("<IBBHQQ", raw, row[4] + index * 24))
                require(fields[0] < len(strings), "symbol string offset")
                end = strings.find(b"\0", fields[0])
                require(end >= 0, "symbol string termination")
                symbols.append({"index": index, "name": strings[fields[0]:end].decode("ascii"), "fields": fields})
            output["symbol_tables"].append({"section": i, "entries": symbols})
        if row[1] == 4:
            require(row[9] == 24 and row[5] % 24 == 0 and row[6] < shnum and row[7] < shnum, "relocation table bounds")
            entries = []
            for index in range(row[5] // 24):
                offset, info, addend = struct.unpack_from("<QQq", raw, row[4] + index * 24)
                entries.append({"index": index, "offset": offset, "symbol_index": info >> 32,
                                "type": info & 0xffffffff, "addend": addend})
            output["relocation_tables"].append({"section": i, "symbol_table": row[6],
                                                 "target_section": row[7], "entries": entries})
    return output


def main():
    DEST.mkdir(mode=0o700, exist_ok=False)
    report = {"schema": "hepta.current-budgeted-build-data-readback.v1", "success": False,
              "project_imported": False, "product_called": False, "target_executed": False,
              "machine_semantics_proved": False, "source_snapshot_is_whole_repository": False}
    inventory = []
    try:
        for path in sorted(ATTEMPT.rglob("*")):
            if path.is_file():
                raw, row = observe_file(path)
                inventory.append({"path": str(path.relative_to(ROOT)), **row})
        report["original_files"] = len(inventory)
        report["original_bytes"] = sum(x["bytes"] for x in inventory)
        report["unique_original_blobs"] = len({x["git_blob"] for x in inventory})
        config = load(ROOT / "INPUTS.json")
        fixed((ROOT / "INPUTS.json").read_bytes(), INPUTS_PIN, "frozen INPUTS")
        result = load(ATTEMPT / "RESULT.json")
        fixed((ATTEMPT / "RESULT.json").read_bytes(), RESULT_PIN, "fixed original RESULT")
        require(result["success"] is True and result["status"] == "FINITE_COMPONENT_BUILD_OBSERVED", "original outcome")
        require(result["completed_native_component_calls"] == 5 and len(result["phases"]) == 7, "original counts")
        require(result["finally_errors"] == {} and result["complete_output_read_errors"] == {}, "original errors")
        for key in ("target_executed", "installed_entry_executed", "whole_compiler_qualified", "general_recursive_modules_qualified", "cold_qualification_inherited", "executed_python_code_attested"):
            require(result[key] is False, "bounded outcome field " + key)
        for pair in [("SOURCE_INITIAL.json", "SOURCE_FINAL.json"), ("FROZEN_INITIAL.json", "FROZEN_FINAL.json")]:
            require((ATTEMPT / pair[0]).read_bytes() == (ATTEMPT / pair[1]).read_bytes(), "full top map equality")
        report["source_files_checked"] = check_map(ATTEMPT / "SOURCE_INITIAL.json", Path(config["source_root"]))
        report["frozen_files_checked"] = check_map(ATTEMPT / "FROZEN_INITIAL.json", ROOT)
        report["top_output_map_files_checked"] = check_map(ATTEMPT / "OUTPUT_MANIFEST.json", ATTEMPT)
        phases = []
        for number, phase in enumerate(PHASES):
            folder = ATTEMPT / f"{number:02d}-{phase}"
            proc, child, spec = (load(folder / f) for f in ("PROCESS.json", "CHILD_RESULT.json", "SPEC.json"))
            require(result["phases"][number] == proc, "full original PROCESS equality")
            require(proc["phase"] == phase and proc["returncode"] == 0 and not proc["timed_out"], "phase exit")
            for key in ("root_reaped", "echild_after_reap", "group_absent_after_cleanup", "success", "source_unchanged", "frozen_inputs_unchanged", "phase_inputs_unchanged"):
                require(proc[key] is True, "phase predicate " + key)
            require(proc["group_present_after_wait"] is False and proc["finally_errors"] == {} and proc["output_read_errors"] == {}, "phase cleanup/errors")
            expected_calls = int(phase not in ("prepare", "inspect"))
            require(proc["completed_native_component_calls"] == child["native_component_calls"] == expected_calls, "phase native call count")
            require(proc["budget_seconds"] == (30 if expected_calls else 60) and proc["term_seconds"] == proc["kill_seconds"] == 3, "original bounded owner")
            require(child["success"] is True and child["finally_errors"] == {}, "child outcome")
            require(child["no_ambient_selection_before"] and child["no_ambient_selection_after"], "ambient source/native selection")
            for key in ("target_executed", "installed_entry_executed", "executed_python_code_attested", "whole_compiler_qualified"):
                require(child[key] is False, "child boundary " + key)
            for file in ("CHILD_RESULT.json", "SPEC.json", "FROZEN_AFTER.json", "INPUTS_AFTER.json", "SOURCE_AFTER.json", "stdout", "stderr"):
                fixed((folder / file).read_bytes(), proc[file], "full phase output pin " + file)
            for prefix, base in (("SOURCE", Path(config["source_root"])), ("FROZEN", ROOT), ("INPUTS", ROOT)):
                require((folder / (prefix + "_BEFORE.json")).read_bytes() == (folder / (prefix + "_AFTER.json")).read_bytes(), "phase full map equality " + prefix)
                check_map(folder / (prefix + "_AFTER.json"), base)
            check_map(folder / "OUTPUTS.json", folder)
            count = check_bound_rows(spec)
            for row in child["retained_input_readback"].values():
                require(row["before"] == row["after"], "child retained input equality")
                fixed(observe_file(Path(row["path"]))[0], row["before"], "child actual retained bytes")
            phases.append({"phase": phase, "process": pin((folder / "PROCESS.json").read_bytes()),
                           "child_result": pin((folder / "CHILD_RESULT.json").read_bytes()), "bound_file_references": count,
                           "native_calls": expected_calls, "owner_elapsed_ns": proc["elapsed_ns"], "child_elapsed_ns": child["elapsed_ns"]})
        report["phases"] = phases
        prepare = ATTEMPT / "00-prepare"
        requests = load(prepare / "requests.json")
        core_raw = (prepare / "projection/linked-core.json").read_bytes()
        core = json.loads(core_raw)
        projection_raw = (prepare / "projection/projection.json").read_bytes()
        fixed(core_raw, requests["core"], "complete admitted source Core pin")
        fixed(projection_raw, requests["projection"], "actual projection pin")
        require(len(core["functions"]) == 127 and requests["whole_core_admitted"] is True, "actual complete Core admission record")
        for index, function_index in enumerate((15, 37)):
            request = requests["module_requests"][index]
            module = (prepare / f"module{index}.json").read_bytes()
            require(module == wire(request["json_input"]), "full source module JSON")
            require(request["source_function_indices"] == [function_index], "selected actual source function")
            require(request["json_input"]["core"]["functions"] == [core["functions"][function_index]], "complete function body matches admitted Core")
            fixed(module, request["json_input_pin"], "wire JSON pin")
            front = load(ATTEMPT / f"{index+1:02d}-frontend{index}" / "CHILD_RESULT.json")
            obj = load(ATTEMPT / f"{index+3:02d}-object{index}" / "CHILD_RESULT.json")
            fixed(module, front["input_pin"], "actual frontend input")
            packet = (ATTEMPT / f"{index+1:02d}-frontend{index}" / "output.bin").read_bytes()
            fixed(packet, front["output_pin"], "actual complete frontend packet")
            fixed(packet, obj["input_pin"], "complete actual packet is object input")
            require(obj["whole_packet_passed_without_repacking"] is True, "whole packet retained")
        report["complete_core_functions"] = len(core["functions"])
        report["module_function_indices"] = [15, 37]
        report["actual_signatures"] = requests["actual_signatures"]
        report["producer_bindings"] = {}
        for role, selected in config["roles"].items():
            selected_dir = ATTEMPT / "selected-components"
            fixed((selected_dir / (role + ".flat")).read_bytes(), selected["image_pin"], "selected actual image")
            fixed((selected_dir / (role + ".manifest.json")).read_bytes(), selected["manifest_pin"], "selected exact manifest")
            require(load(selected_dir / (role + ".manifest.json")) == selected["manifest"], "five manifest fields")
            fixed(Path(selected["compiler_original"]).read_bytes(), selected["compiler_pin"], "actual compiler image")
            fixed(Path(selected["producer_report"]).read_bytes(), selected["producer_report_pin"], "actual compiler report")
            producer = load(Path(selected["producer_report"]))
            calls = [c for c in producer["calls"] if c["label"] == selected["producer_label"]]
            require(len(calls) == 1, "unique actual component producer")
            call = calls[0]
            require(call["image"] == selected["compiler_origin"]["image_key"] and call["stdout"] == selected["image_pin"], "actual producer image/output binding")
            require(call["returncode"] == 0 and call["root_reaped"] and not call["timed_out"] and not call["group_present_after_cleanup"], "original selected producer exit")
            if selected["compiler_origin"]["kind"] == "declared_report_image":
                require(producer["images"][call["image"]]["pin"] == selected["compiler_pin"], "declared actual compiler")
            else:
                construction = [c for c in producer["calls"] if c["label"] == selected["compiler_origin"]["construction_label"]]
                require(len(construction) == 1 and construction[0]["stdout"] == selected["compiler_pin"], "constructed actual compiler")
                require(construction[0]["returncode"] == 0 and not construction[0]["timed_out"] and construction[0]["root_reaped"] and not construction[0]["group_present_after_cleanup"], "constructed compiler actual exit")
            report["producer_bindings"][role] = {"report_terminal": producer["status"], "selected_call": selected["producer_label"], "image_pin": selected["image_pin"], "compiler_pin": selected["compiler_pin"]}
        objects = [(ATTEMPT / f"{i+3:02d}-object{i}/output.bin").read_bytes() for i in range(2)]
        link = load(ATTEMPT / "05-link/CHILD_RESULT.json")
        require(link["object_pins"] == [pin(o) for o in objects], "actual full objects passed to link")
        entry_raw = link["entry"].encode("ascii")
        frame = struct.pack("<4Q", int.from_bytes(b"HIACBL01", "little"), 2, len(entry_raw), 1) + entry_raw
        frame += b"".join(struct.pack("<Q", len(o)) + o for o in objects)
        require(frame == (ATTEMPT / "05-link/normal-link-frame.bin").read_bytes(), "exact normal frame reconstructed")
        require(link["native_input_intercepted"] is False, "reconstruction is not interception")
        tables = [elf_object(o) for o in objects]
        require(tables == load(ATTEMPT / "06-inspect/OBJECT_TABLES.json"), "full independent actual ELF table decode")
        payload = (ATTEMPT / "05-link/output.bin").read_bytes()
        image = (ATTEMPT / "06-inspect/linked-image.elf").read_bytes()
        descriptor = (ATTEMPT / "06-inspect/descriptor.bin").read_bytes()
        require(payload == image + descriptor and len(image) == 4096 and len(descriptor) == 256, "actual ELF/descriptor split")
        entry = load(ATTEMPT / "06-inspect/ENTRY.json")
        require(entry["entry_symbol"] == link["entry"] and entry["root_initial_budget"] == (6291456 << 9) | 256, "actual entry contract")
        texts = [o[t["sections"][1][4]:t["sections"][1][4] + t["sections"][1][5]] for o, t in zip(objects, tables)]
        bases = [entry["rx_begin"], (entry["rx_begin"] + len(texts[0]) + 15) & -16]
        defined = {}
        for index, table in enumerate(tables):
            for symbol in table["symbol_tables"][0]["entries"]:
                if symbol["name"] and symbol["fields"][3] == 1:
                    require(symbol["name"] not in defined, "duplicate symbol in actual objects")
                    defined[symbol["name"]] = bases[index] + symbol["fields"][4]
        relocations = []
        for index, (text, table) in enumerate(zip(texts, tables)):
            expected = bytearray(text)
            symbols = table["symbol_tables"][0]["entries"]
            for reltable in table["relocation_tables"]:
                for rel in reltable["entries"]:
                    require(rel["type"] == 4 and rel["addend"] == -4, "actual retained call relocation type")
                    symbol = symbols[rel["symbol_index"]]["name"]
                    place = bases[index] + rel["offset"]
                    delta = defined[symbol] + rel["addend"] - place
                    struct.pack_into("<i", expected, rel["offset"], delta)
                    relocations.append({"object_index": index, "offset": rel["offset"], "symbol": symbol,
                                        "place": place, "target": defined[symbol], "rel32": delta})
            require(image[bases[index]:bases[index] + len(expected)] == bytes(expected), "full linked text equals actual object text plus exact relocations")
        off = entry["callable_offset"]
        wrapper = image[off:off + 18]
        require(wrapper[:5] == bytes.fromhex("554889e5ba") and wrapper[9] == 0xe8 and wrapper[14:] == bytes.fromhex("31c0c9c3"), "actual 18-byte public root wrapper")
        require(struct.unpack_from("<I", wrapper, 5)[0] == entry["root_initial_budget"], "actual root initial budget")
        target = off + 14 + struct.unpack_from("<i", wrapper, 10)[0]
        require(target == bases[0] and image[entry["os_entry_offset"]:entry["os_entry_offset"] + 2] == b"\x0f\x0b", "actual public call target and trap OS entry")
        report["linked_data"] = {"object_pins": [pin(o) for o in objects], "payload": pin(payload), "elf": pin(image), "descriptor": pin(descriptor),
                                 "relocations": relocations, "full_text_only_expected_relocations_changed": True,
                                 "text_offsets": bases, "public_wrapper_offset": off, "public_wrapper_target": target,
                                 "root_budget": entry["root_initial_budget"], "target_mapped_or_executed": False}
        old = load(ROOT / "attempt001/RESULT.json")
        require(old["status"] == "FAIL" and old["success"] is False and old["phases"] == [], "first zero-call failure retained")
        report["first_attempt"] = {"result": pin((ROOT / "attempt001/RESULT.json").read_bytes()), "status": old["status"], "completed_phases": 0}
        report["original_result"] = RESULT_PIN
        report["original_wall_ns"] = result["wall_ns"]
        report["status"] = "COMPLETE_ORIGINAL_DATA_READBACK_PASS"
        report["success"] = True
    except BaseException as exc:
        report["status"] = "DATA_READBACK_FAIL"
        report["first_exception"] = {"type": type(exc).__name__, "message": str(exc), "traceback": traceback.format_exc()}
    finally:
        (DEST / "INVENTORY.json").write_bytes(json.dumps(inventory, sort_keys=True, indent=2).encode() + b"\n")
        (DEST / "RESULT.json").write_bytes(json.dumps(report, sort_keys=True, indent=2).encode() + b"\n")
    print(json.dumps({"success": report["success"], "status": report["status"], "original_files": report.get("original_files"), "first_exception": report.get("first_exception")}))
    return 0 if report["success"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
