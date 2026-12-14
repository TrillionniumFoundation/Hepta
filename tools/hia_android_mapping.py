"""Finite before/after Android RX mapping records; no lifetime or ISA proof."""
from __future__ import annotations

import re


def validate_rx_records(output, linked):
    """Bind each observed function range and file offset to the actual linked ELF.

    The C observer reads only its own maps, once per phase, and refuses a short
    or oversized snapshot. Historical text/ABI records are returned unchanged
    for their existing validator. Caller-supplied records are not provenance.
    """
    def require(condition, reason):
        if not condition:
            raise ValueError("E_HIA_ANDROID_MAPPING: " + reason)

    require(type(output) is str and type(linked) is list and 1 <= len(linked) <= 11,
            "bounded observation and linked function table")
    lines = output.splitlines()
    count = len(linked)
    require(len(lines) > 2 * count and output.endswith("\n"), "complete mapping envelope")
    phases = (lines[:count], lines[-count:])
    records = []
    for phase, rows in zip(("before", "after"), phases):
        for index, (line, item) in enumerate(zip(rows, linked)):
            require(type(item) is dict and set(item) == {"address", "length", "file_offset"}
                    and all(type(value) is int and 0 <= value < 2**64 for value in item.values())
                    and 1 <= item["length"] <= 65536
                    and item["address"] + item["length"] < 2**64,
                    "exact finite linked function identity")
            row = line.split(" ")
            require(len(row) == 9 and row[:3] == ["map", str(index), phase]
                    and row[8] == "r-xp"
                    and all(re.fullmatch(r"[0-9a-f]{16}", field) for field in row[3:8]),
                    "canonical ordered private read/execute mapping record")
            address, length, start, end, offset = (int(field, 16) for field in row[3:8])
            require(address == item["address"] and length == item["length"]
                    and start <= address < address + length <= end
                    and offset + address - start == item["file_offset"],
                    "whole actual function range and file offset equal linked ELF")
            records.append({"target": index, "phase": phase, "address": address,
                            "length": length, "start": start, "end": end,
                            "file_offset": offset, "permissions": "r-xp"})
    require(all({k: v for k, v in before.items() if k != "phase"}
                == {k: v for k, v in after.items() if k != "phase"}
                for before, after in zip(records[:count], records[count:])),
            "same observed mapping before and after calls")
    middle = lines[count:-count]
    require(all(not line.startswith("map ") for line in middle), "no extra mapping observations")
    return "\n".join(middle) + "\n", {
        "loaded_mapping_permissions_observed": True,
        "mapping_observation_phases": ["before", "after"],
        "mapping_observation_count": 2 * count,
        "mapping_observation_source": "/proc/self/maps, one complete read per phase",
        "whole_function_mapping_file_offsets_match_linked_elf": True,
        "loaded_function_mappings_private_read_execute_not_write": True,
        "same_function_mappings_observed_before_after": True,
        "mapping_permissions_continuously_proved": False,
        "mapping_records": records,
    }
