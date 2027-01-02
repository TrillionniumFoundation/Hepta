"""Local diagnostic lookup for direct scalar-call ET_DYN images on Linux x86-64.

The caller retains a sealed descriptor and a reference to an independently
validated library throughout the observation. No library is loaded or invoked
here. The queried PC is a number to compare, never a pointer to dereference.
"""
from __future__ import annotations

import ctypes
from hashlib import sha256

from .hia_agent_assembly import assemble_program
from .hia_program_native import emit_assembly_machine_with_map
from .hia_safe_core_elf import _ELF
from .hia_safe_core_loaded import MAX_INPUT_BYTES, validate_loaded_scalar_call_artifact
from .hia_source_map import MachineSourceMapRejected


def _require(condition, message):
    if not condition:
        raise MachineSourceMapRejected("loaded scalar-call map: " + message)


def locate_loaded_scalar_call_instruction(source, object_bytes, final_bytes, fd, entry, pc, *,
                                           source_name="<memory>", timeout_ms=15000):
    """Look up a current-process PC in one freshly verified assembly emission.

    Only direct, default-plan primitive assembly in the original Safe Core
    scalar-call profile is eligible. Input bytes, the retained library and the
    entry must stay fixed. Never pass a return address as an instruction PC.
    Offsets are half-open and relative to the stated domain. No absolute
    address or persistent execution authority is returned.
    """
    _require(type(pc) is int and 0 < pc < 1 << 64, "an exact nonzero instruction address is required")
    _require(type(source) in (str, bytes) and type(source_name) is str,
             "immutable assembly and a source name are required")
    _require(all(type(data) is bytes and 0 < len(data) <= MAX_INPUT_BYTES
                 for data in (object_bytes, final_bytes)), "bounded immutable ELF inputs are required")

    # Emission recovers operation provenance only. It cannot establish that
    # this object or the code mapped by the loader implements the program.
    image, mapping = emit_assembly_machine_with_map(source, source_name=source_name)
    _require(image.object_bytes == object_bytes, "object differs from the current assembly")
    checked = assemble_program(source, source_name=source_name)
    _require(checked.sha256 == image.core_sha256 == mapping["core_sha256"],
             "original and normalized Core differ")
    observation = validate_loaded_scalar_call_artifact(
        checked, object_bytes, final_bytes, fd, entry, timeout_ms=timeout_ms)
    live = observation["loaded_binding"]
    binding = live["image_binding"]
    subject = observation["subject"]
    _require(subject["core_sha256"] == checked.sha256
             and subject["object_sha256"] == mapping["object_sha256"] == binding["object_sha256"]
             and subject["final_image_sha256"] == binding["final_image_sha256"]
             and live["exact_live_executable_bytes_observed"] is True,
             "object, model and loaded subjects differ")

    # The independent direct binder checks *all* rel32 fixups and requires
    # that the linker preserves the extent and every other byte of .text.
    text = _ELF(final_bytes, 3).section(".text")
    _require(text["size"] == len(image.text_bytes) == mapping["text_section"]["bytes"]
             and text["addr"] == binding["linked_text_vaddr"]
             and text["offset"] == binding["linked_text_file_offset"]
             and sha256(text["data"]).hexdigest() == binding["linked_text_sha256"],
             "linked text does not match the checked layout")
    entry_address = ctypes.cast(entry, ctypes.c_void_p).value
    offset = pc - entry_address + binding["entry_offset"]
    _require(0 <= offset < text["size"], "PC outside this library's checked text")
    matches = [(node, location) for node in mapping["nodes"] for location in node["locations"]
               if location["section_offset_start"] <= offset < location["section_offset_end"]]
    _require(len(matches) == 1, "PC has no unique mapped operation")
    node, location = matches[0]
    start, end = location["section_offset_start"], location["section_offset_end"]
    _require(node["status"] == "mapped" and 0 <= start < end <= text["size"]
             and sha256(image.text_bytes[start:end]).hexdigest() == location["bytes_sha256"],
             "mapped object range differs")
    linked_bytes = text["data"][start:end]
    fixups = [r["offset"] for r in binding["relocations"]
              if r["offset"] < end and r["offset"] + 4 > start]
    _require(all(start < pos and pos + 4 <= end for pos in fixups),
             "operation splits a call relocation")

    return {
        "schema": "hepta.hia.loaded-scalar-call-location.v1",
        "profile": observation["profile"], "subject": subject,
        "source_name": mapping["source_name"], "source_sha256": mapping["source_sha256"],
        "canonical_source_sha256": mapping["canonical_source_sha256"],
        "implementation_sha256": mapping["implementation_sha256"],
        "path": node["path"], "source": node["source"], "canonical": node["canonical"],
        "object_location": location,
        "linked_location": {
            "file_offset_start": text["offset"] + start, "file_offset_end": text["offset"] + end,
            "entry_relative_start": start - binding["entry_offset"],
            "entry_relative_end": end - binding["entry_offset"],
            "pc_offset_in_operation": offset - start,
            "resolved_rel32_text_offsets": fixups,
            "bytes_sha256": sha256(linked_bytes).hexdigest(),
        },
        "loaded_executable_sha256": live["loaded_executable_sha256"],
        "mapping_grants_admission": False, "native_function_invoked": False,
        "all_machine_bytes_mapped": False,
    }
