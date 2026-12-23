"""Strict borrowed-buffer transcript consumer; no target execution in this module."""
from __future__ import annotations
import re

from tools.hia_arm64_borrowed_fixtures import (
    BUFFERS, CAPACITY, GUARD, fixtures, initial, expected_buffers,
)
from tools.qualify_hia_macos_arm64_scalar import validate_observer
from tools.qualify_hia_android_arm64_scalar import validate_android_observer


def require(condition, message):
    if not condition:
        raise ValueError("E_HIA_BORROWED_OBSERVATION: " + message)


def _word(raw):
    require(type(raw) is str and re.fullmatch(r"[0-9a-f]{16}", raw) is not None,
            "canonical complete unsigned word")
    return int(raw, 16)


def validate_borrowed_observer(output, workload, texts, target):
    require(target in {"arm64-apple-macos13", "aarch64-linux-android"},
            "explicit physical target protocol")
    require(type(output) is str and output.endswith("\n") and len(output.encode()) <= 1048576,
            "complete bounded original observation stream")
    require(workload == fixtures() and len(texts) == len(workload),
            "exact independent shared borrowed workload")
    lines = [line.split() for line in output.splitlines()]
    rows = [case for item in workload for case in item["cases"]]
    memories = [row for row in lines if row and row[0] == "memory"]
    arguments = [row for row in lines if row and row[0] == "arguments"]
    other = [row for row in lines if row and row[0] not in {"memory", "arguments"}]
    require(len(memories) == 2*len(rows) and len(arguments) == len(rows)
            and len(lines) == len(memories)+len(arguments)+len(other),
            "complete caller memory and argument denominator")
    scalar_output = "\n".join(" ".join(row) for row in other) + "\n"
    observation = (validate_observer(scalar_output, workload, texts, True)
                   if target == "arm64-apple-macos13" else
                   validate_android_observer(scalar_output, workload, texts))
    before_ranges = None
    ordered = other[:2*len(texts)]
    calls = [row for row in other if row[0] == "case"]
    for index, case in enumerate(rows):
        pair = []
        for phase in ("before", "after"):
            matched = [row for row in memories if row[1:3] == [str(index), phase]]
            require(len(matched) == 1 and len(matched[0]) == 3+3*BUFFERS,
                    "one exact complete memory snapshot")
            row = matched[0]
            expected = [initial(i) for i in range(BUFFERS)] if phase == "before" else expected_buffers(case)
            ranges = []
            for buffer in range(BUFFERS):
                address, length, raw = row[3+3*buffer:6+3*buffer]
                address, length = _word(address), _word(length)
                require(address > 0 and address%16 == 0 and length == CAPACITY
                        and address+length < 1<<64, "complete aligned live caller range")
                require(raw == expected[buffer].hex(),
                        "whole caller bytes including immutable regions and both canaries")
                ranges.append((address,length))
            require(ranges[1][0] == ranges[0][0]+CAPACITY,
                    "two ordinary disjoint contiguous caller arrays")
            if before_ranges is None:
                before_ranges = ranges
            require(ranges == before_ranges, "same physical caller arrays through all synchronous calls")
            pair.append(row)
        found = [row for row in arguments if row[:2] == ["arguments", str(index)]]
        require(len(found) == 1 and len(found[0]) == 8, "one complete six-register argument observation")
        actual = [_word(word) for word in found[0][2:]]
        expected = [before_ranges[arg["buffer"]][0]+GUARD+arg["offset"]
                    if type(arg) is dict else arg for arg in case["arguments"]]
        expected += [0]*(6-len(expected))
        require(actual == expected, "actual pointer/extent/scalar words match frozen caller request")
        ordered.extend([pair[0], found[0], calls[index], pair[1]])
    ordered.extend(other[-2*len(texts):])
    require(lines == ordered, "exact mapping, memory, arguments, call and final observation order")
    observation.update(
        profile="hepta.hia.arm64-borrowed-buffer-observation.v1", target=target,
        cases=len(rows), caller_buffers=BUFFERS, caller_payload_bytes=CAPACITY-2*GUARD,
        prefix_suffix_canary_bytes=GUARD, whole_caller_buffers_observed_before_after=True,
        actual_arguments_bound_to_live_arrays=True, readonly_bytes_preserved=True,
        expected_mutable_byte_updates_only=True,
        abi_statuses_observed=sorted({case["expected"]>>32 for case in rows}),
        core_error_is_separate_from_abi_status=True, synchronous_borrow_only=True,
        arbitrary_pointer_liveness_proved=False, resource_escape_qualified=False,
        allocator_or_full_lifecycle_qualified=False, syscall_or_app_lifecycle_qualified=False,
    )
    return observation
