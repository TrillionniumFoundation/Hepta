"""Explicit whole-program inline-compiler phase; never execute the produced ELF."""
from pathlib import Path
import argparse
import hashlib
import json
import os
import struct
import sys
import time
import traceback

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from observation_io import capture, error_record, json_bytes, parse_json, pin, require_pin, save_json, save_raw

INPUTS_PIN = {'bytes': 131020, 'sha256': '92c024396f13d40f7156b158215a9f89605d13e863b8cdb79ea4155843f117fa', 'git_blob': '0e0b83b7403f1ea263d578900db45a488aa6ba92'}
PHASES = ('prepare', 'frontend0', 'frontend1', 'object0', 'object1', 'link', 'inspect')


def no_ambient_selection():
    from hepta import hia_native_helpers as helpers
    from hepta import hia_default_native_pin as default_pin
    from hepta.hia_program import _VERIFIED_ADMISSION
    return (default_pin.RELEASE_PIN is None and not helpers.native_helpers_scope_active()
            and _VERIFIED_ADMISSION.get() is None
            and not any(key.startswith("HEPTA_HIA_") for key in os.environ))


def wire(value):
    return json.dumps(value, sort_keys=True, separators=(",", ":"),
                      ensure_ascii=False, allow_nan=False).encode()


def object_tables(raw):
    """Read all retained ELF tables as data; this is not a machine-code proof."""
    if len(raw) < 64 or raw[:7] != b"\x7fELF\x02\x01\x01":
        raise ValueError("not an actual ELF64 object")
    table = struct.unpack_from("<Q", raw, 40)[0]
    entry_size, count, names_index = struct.unpack_from("<3H", raw, 58)
    if entry_size != 64 or count != 7 or table + count * 64 > len(raw):
        raise ValueError("retained object section table differs")
    sections = [struct.unpack_from("<IIQQQQIIQQ", raw, table + i * 64) for i in range(count)]
    result = {"sections": [list(row) for row in sections], "symbol_tables": [], "relocation_tables": []}
    for i, row in enumerate(sections):
        if row[4] > len(raw) or row[5] > len(raw) - row[4]:
            raise ValueError("actual object section is truncated")
        if row[1] == 2:
            if row[9] != 24 or row[5] % 24 or row[6] >= count:
                raise ValueError("actual symbol table extent differs")
            strings = sections[row[6]]
            if strings[1] != 3 or strings[4] + strings[5] > len(raw):
                raise ValueError("actual symbol strings differ")
            entries = []
            for j in range(row[5] // 24):
                fields = struct.unpack_from("<IBBHQQ", raw, row[4] + j * 24)
                name_at = strings[4] + fields[0]
                if fields[0] >= strings[5]:
                    raise ValueError("actual symbol name outside strings")
                end = raw.find(b"\0", name_at, strings[4] + strings[5])
                if end < 0:
                    raise ValueError("actual symbol name lacks its terminator")
                entries.append({"index": j, "name": raw[name_at:end].decode("ascii"),
                                "fields": list(fields)})
            result["symbol_tables"].append({"section": i, "entries": entries})
        if row[1] == 4:
            if row[9] != 24 or row[5] % 24 or row[6] >= count or row[7] >= count:
                raise ValueError("actual relocation table extent differs")
            entries = []
            for j in range(row[5] // 24):
                offset, info, addend = struct.unpack_from("<QQq", raw, row[4] + j * 24)
                entries.append({"index": j, "offset": offset, "symbol_index": info >> 32,
                                "type": info & 0xffffffff, "addend": addend})
            result["relocation_tables"].append({"section": i, "symbol_table": row[6],
                                                "target_section": row[7], "entries": entries})
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("phase", choices=PHASES)
    parser.add_argument("out", type=Path)
    parser.add_argument("spec_sha256")
    args = parser.parse_args()
    out = args.out.absolute()
    record = {"schema": "hepta.audit.generic-budgeted-module-phase.v1", "phase": args.phase,
              "success": False, "native_component_calls": 0, "target_executed": False,
              "installed_entry_executed": False, "whole_compiler_qualified": False,
              "executed_python_code_attested": False}
    retained = {}
    selection = None
    source = None
    started = time.monotonic_ns()

    def read_bound(label, row):
        path = Path(row["path"])
        raw, observed = capture(path)
        require_pin(raw, row)
        retained[label] = {"path": str(path), "before": observed}
        return raw

    try:
        config_raw, config_capture = capture(HERE / "INPUTS.json")
        require_pin(config_raw, INPUTS_PIN)
        config = parse_json(config_raw)
        retained["frozen_config"] = {"path": str(HERE / "INPUTS.json"), "before": config_capture}
        spec_raw, spec_capture = capture(out / "SPEC.json")
        if hashlib.sha256(spec_raw).hexdigest() != args.spec_sha256:
            raise ValueError("phase specification differs from the parent argument")
        spec = parse_json(spec_raw)
        if spec["phase"] != args.phase or spec["inputs_pin"] != INPUTS_PIN:
            raise ValueError("phase binding differs")
        retained["phase_specification"] = {"path": str(out / "SPEC.json"), "before": spec_capture}
        source = Path(config["source_root"])
        sys.path.insert(0, str(source))
        if not no_ambient_selection():
            raise ValueError("ambient native selection is not empty")
        record["no_ambient_selection_before"] = True
        if args.phase == "prepare":
            from hepta.hia_generic_budgeted_core_contract import project_generic_budgeted_core, PROFILE
            from tools.prepare_hia_generic_budgeted_core_requests import main as requests_main
            source_path = source / config["actual_program_source"]
            source_raw = read_bound("whole_program_source",
                {"path": str(source_path), **config["actual_program_source_pin"]})
            partition_path = source / config["actual_partition"]
            partition_raw = read_bound("whole_program_partition",
                {"path": str(partition_path), **config["actual_partition_pin"]})
            if (config["source_profile"] != PROFILE or config["input_kind"] != "hia-source"
                    or config["public_entry"] != "f0"):
                raise ValueError("explicit complete-source representation or public root differs")
            projection = project_generic_budgeted_core(source_raw, partition_raw, config["public_entry"],
                                                       input_kind=config["input_kind"])
            record["source_profile"] = PROFILE
            record["partition_pin"] = pin(partition_raw)
            record["complete_input_pin"] = pin(source_raw)
            record["public_entry"] = config["public_entry"]
            if requests_main(["--input", str(source_path), "--input-kind", config["input_kind"],
                              "--partition", str(partition_path), "--public-entry", config["public_entry"],
                              "--output", str(out / "projection")]) != 0:
                raise ValueError("ordinary whole-source request preparation failed")
            actual_projection, _ = capture(out / "projection" / "projection.json")
            actual_core, _ = capture(out / "projection" / "complete.core.json")
            requests_raw, _ = capture(out / "projection" / "requests.json")
            if actual_projection != projection.projection_bytes or actual_core != projection.canonical_core:
                raise ValueError("ordinary CLI differs from complete independent admission")
            require_pin(actual_projection, config["source_data"]["projection"])
            require_pin(actual_core, config["source_data"]["core"])
            require_pin(requests_raw, config["source_data"]["requests"])
            save_raw(out / "requests.json", requests_raw)
            requests = parse_json(requests_raw)
            projected = parse_json(actual_projection)
            if (requests["schema"] != "hepta.hia.generic-budgeted-core-requests.v1"
                    or requests["whole_core_admitted"] is not True
                    or requests["all_source_functions_projected_once"] is not True
                    or len(requests["core_relations"]) != config["expected_capacity"]["functions"]
                    or len(requests["module_requests"]) != 2
                    or [m["operations"] for m in projected["modules"]] != config["expected_capacity"]["module_operations"]
                    or sum(m["operations"] for m in projected["modules"]) != config["expected_capacity"]["ordinary_operations"]
                    or [row["module_index"] for row in requests["module_requests"]] != [0, 1]
                    or [row["public_roots"] for row in requests["module_requests"]] != [["f0"], []]
                    or [row["output_profile"] for row in requests["module_requests"]] != ["elf", "flat"]):
                raise ValueError("actual whole-program capacity request differs")
            rows = []
            for index, row in enumerate(requests["module_requests"]):
                raw = wire(row["json_input"])
                if pin(raw) != row["json_input_pin"]:
                    raise ValueError("actual request bytes differ from the source projection")
                saved = save_raw(out / ("module" + str(index) + ".json"), raw)
                rows.append({"index": index, "module": row["module"], "input_pin": pin(raw),
                             "output_profile": row["output_profile"],
                             "actual_import_interfaces": row["actual_import_interfaces"],
                             "saved": saved})
            record.update({"normal_entry_points": ["hia_generic_budgeted_core_contract.project_generic_budgeted_core",
                                                    "prepare_hia_generic_budgeted_core_requests.main"],
                           "requests_pin": pin(requests_raw), "modules": rows,
                           "call_contract": requests["call_contract"],
                           "actual_signatures": requests["actual_signatures"]})
        else:
            requests_raw = read_bound("source_requests", spec["source_requests"])
            requests = parse_json(requests_raw)
            if requests["schema"] != "hepta.hia.generic-budgeted-core-requests.v1":
                raise ValueError("unexpected current request schema")
            from hepta.hia_current_budgeted_core_native import (
                CurrentBudgetedCoreImageSelection, packet_assembly,
                public_entry_symbol, unpack_linked, LINK_MAGIC,
            )
            entry = public_entry_symbol("f0", 3)
            if (requests["module_requests"][0]["public_roots"] != ["f0"]
                    or requests["actual_signatures"]["f0"]["params"] != ["readbuf", "mutbuf", "mutbuf"]
                    or requests["actual_signatures"]["f0"]["returns"] != ["u32"]):
                raise ValueError("public root differs from the actual source-bound request")
            if args.phase.startswith("frontend"):
                role, index = "frontend", int(args.phase[-1])
            elif args.phase.startswith("object"):
                role, index = "object", int(args.phase[-1])
            elif args.phase == "link":
                role, index = "linker", None
            else:
                role, index = None, None
            if role is not None:
                selected = config["roles"][role]
                manifest_raw = read_bound("selected_manifest", spec["manifest"])
                require_pin(manifest_raw, selected["manifest_pin"])
                if parse_json(manifest_raw) != selected["manifest"]:
                    raise ValueError("actual five-field component manifest differs")
                image_raw = read_bound("selected_component_image", spec["component_image"])
                require_pin(image_raw, selected["image_pin"])
                selection = CurrentBudgetedCoreImageSelection(
                    selected["role"], spec["manifest"]["path"], selected["manifest_pin"]["sha256"])
                selection.check()
                record["selected_identity"] = dict(selection.identity)
                record["actual_component_producer"] = {
                    key: selected[key] for key in ("source_path", "source_pin", "image_pin",
                                                   "compiler_pin", "producer_report_pin", "producer_label")}
                record["manifest_is_not_compiler_correctness_proof"] = True
            if args.phase.startswith("frontend"):
                raw = read_bound("actual_module_json", spec["input"])
                request = requests["module_requests"][index]
                if wire(request["json_input"]) != raw:
                    raise ValueError("frontend input is not the full actual source-bound request")
                record["normal_method"] = "NativeCurrentBudgetedCoreFrontend.pack_module"
                record["native_call_started"] = True
                output = selection.native.pack_module(
                    raw, max_nodes=1 << 20, max_depth=128, output_profile=request["output_profile"])
                record["native_component_calls"] = 1
                record["native_call_returned"] = True
                save_raw(out / "output.bin", output)
                assembly = packet_assembly(output)
                save_raw(out / "packet-assembly.hepta", assembly)
                record.update({"input_pin": pin(raw), "output_pin": pin(output),
                               "packet_assembly_pin": pin(assembly),
                               "output_profile": request["output_profile"]})
            elif args.phase.startswith("object"):
                packet = read_bound("actual_full_frontend_packet", spec["input"])
                record["normal_method"] = "NativeCurrentBudgetedCoreObject.emit_module"
                record["input_producer"] = spec["input_producer"]
                record["native_call_started"] = True
                output = selection.native.emit_module(packet)
                record["native_component_calls"] = 1
                record["native_call_returned"] = True
                save_raw(out / "output.bin", output)
                record.update({"input_pin": pin(packet), "output_pin": pin(output),
                               "whole_packet_passed_without_repacking": True})
            elif args.phase in ("link", "inspect"):
                objects = tuple(read_bound("actual_object_" + str(i), row)
                                for i, row in enumerate(spec["objects"]))
                if len(objects) != 2:
                    raise ValueError("the complete 8724-operation compiler requires exactly two produced objects")
                if args.phase == "link":
                    # This is a retained reconstruction of the unchanged normal method's
                    # framing, not an interception of ctypes or an alternative entry call.
                    frame = (struct.pack("<4Q", LINK_MAGIC, len(objects), len(entry), 3)
                             + entry + b"".join(struct.pack("<Q", len(obj)) + obj for obj in objects))
                    save_raw(out / "normal-link-frame.bin", frame)
                    record.update({"normal_method": "NativeCurrentBudgetedCoreLinker.link",
                                   "normal_frame_reconstructed_from_exact_arguments": True,
                                   "native_input_intercepted": False, "frame_pin": pin(frame),
                                   "entry": entry.decode("ascii"), "argument_count": 3,
                                   "object_pins": [pin(obj) for obj in objects],
                                   "object_producers": spec["object_producers"]})
                    record["native_call_started"] = True
                    payload = selection.native.link(objects, entry, argument_count=3)
                    record["native_component_calls"] = 1
                    record["native_call_returned"] = True
                    save_raw(out / "output.bin", payload)
                    record["output_pin"] = pin(payload)
                else:
                    payload = read_bound("actual_link_output", spec["payload"])
                    image, descriptor, binding = unpack_linked(payload, objects, entry, 3)
                    save_raw(out / "linked-image.elf", image)
                    save_raw(out / "descriptor.bin", descriptor)
                    save_json(out / "ENTRY.json", binding)
                    tables = [object_tables(obj) for obj in objects]
                    save_json(out / "OBJECT_TABLES.json", tables)
                    record.update({"normal_method": "unpack_linked",
                                   "payload_pin": pin(payload), "image_pin": pin(image),
                                   "descriptor_pin": pin(descriptor), "entry": binding,
                                   "objects": [pin(obj) for obj in objects],
                                   "target_image_mapped": False, "target_executed": False,
                                   "general_recursive_module_abi_established": False,
                                   "pointer_ownership_established": False})
            else:
                raise ValueError("unknown bounded phase")
        if selection is not None:
            selection.check()
        if not no_ambient_selection():
            raise ValueError("ambient source/native selection changed")
        record["success"] = True
    except BaseException as error:
        record["first_exception"] = {**error_record(error), "traceback": traceback.format_exc()}
        traceback.print_exc()
    finally:
        errors = {}
        if selection is not None:
            try:
                selection.check()
                record["selected_files_preserved"] = True
            except BaseException as error:
                record["selected_files_preserved"] = False
                errors["selected_files"] = error_record(error)
        for label, row in retained.items():
            try:
                _, after = capture(Path(row["path"]))
                row["after"] = after
                row["unchanged"] = row["before"] == after
                if not row["unchanged"]:
                    raise ValueError("retained full input or physical identity changed")
            except BaseException as error:
                errors[label] = error_record(error)
        record["retained_input_readback"] = retained
        loaded = []
        if source is not None:
            for name, module in sorted(sys.modules.items()):
                filename = getattr(module, "__file__", None)
                if filename is None:
                    continue
                path = Path(filename)
                if path.is_relative_to(source):
                    try:
                        raw, observed = capture(path)
                        relative = str(path.relative_to(source))
                        require_pin(raw, config["source_files"][relative])
                        loaded.append({"module": name, "path": relative, "file": observed})
                    except BaseException as error:
                        errors["loaded:" + name] = error_record(error)
        record["loaded_source_file_observations"] = loaded
        record["executed_python_code_attested"] = False
        try:
            record["no_ambient_selection_after"] = source is not None and no_ambient_selection()
        except BaseException as error:
            errors["ambient_after"] = error_record(error)
            record["no_ambient_selection_after"] = False
        record["finally_errors"] = errors
        record["success"] = bool(record["success"] and not errors and record["no_ambient_selection_after"])
        record["elapsed_ns"] = time.monotonic_ns() - started
        try:
            save_json(out / "CHILD_RESULT.json", record)
        except BaseException as error:
            record["success"] = False
            print(json.dumps({"unwritten_child_result": record,
                              "write_error": error_record(error)}, sort_keys=True))
    return 0 if record["success"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
