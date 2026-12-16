"""Author the closed budgeted-CFG ELF link contract, preserving original checks.

The OS entry still traps. A new flag, namespace and descriptor magic separate
this interface from all retained two-pointer profiles. The exact public root
wrapper initializes one fixed budget; internal symbols carry the remainder.
"""
from __future__ import annotations
from pathlib import Path
from hepta.hia_agent_assembly import render_assembly
from tools import generate_hia_borrowed_module_linker as prior
from tools import generate_hia_elf_linker as legacy
from tools import hia_current_budgeted_core_author as profile

SOURCE_PATH = Path(__file__).resolve().parents[1] / "examples/hia_bootstrap/current_budgeted_core_linker.hepta"
PROFILE = "hia.current-budgeted-core-linker.v1-linux-x86_64"


def entry_name_definition():
    prefix = profile.PUBLIC_PREFIX
    lines = ["def borrowed_entry_name(s:readbuf, at:u64, n:u64, argc:u64) -> u64:",
        "    if argc != 3 or n <= " + str(len(prefix) + 3) +
        " or n > " + str(len(prefix) + 67) + ":",
        "        return 0"]
    for at in range(0, len(prefix), 8):
        part = prefix[at:at+8]
        lines += ["    if uint(s, at + " + str(at) + ", " + str(len(part)) +
                  ") != " + str(int.from_bytes(part, "little")) + ":",
                  "        return 0"]
    lines += ["    high = 48 + (argc >> 4)", "    low = argc & 15",
              "    if low < 10:", "        low = low + 48", "    else:",
              "        low = low + 87",
              "    if byte(s, at + " + str(len(prefix)) +
              ") != high or byte(s, at + " + str(len(prefix) + 1) +
              ") != low or byte(s, at + " + str(len(prefix) + 2) + ") != 46:",
              "        return 0", "    i = " + str(len(prefix) + 3),
              "    while i < n:", "        c = byte(s, at + i)",
              "        valid = (c >= 65 and c <= 90) or (c >= 97 and c <= 122) or c == 95",
              "        if i > " + str(len(prefix) + 3) + ":",
              "            valid = valid or (c >= 48 and c <= 57)",
              "        if valid == False:", "            return 0",
              "        i = i + 1", "    return 1"]
    return "\n".join(lines) + "\n"


PATCHES = (
    ("get(w, 104) != 13", "get(w, 104) != 18"),
    ("extent != 13", "extent != 18"),
    ("if uint(s, start, 4) != 3850979413 or byte(s, start + 4) != 232 or uint(s, start + 9, 4) != 3284779057:",
     "if uint(s, start, 4) != 3850979413 or byte(s, start + 4) != 186 or uint(s, start + 5, 4) != CALL_BUDGET or byte(s, start + 9) != 232 or uint(s, start + 14, 4) != 3284779057:"),
)


def source_program():
    source = legacy.SOURCE
    for before, after in prior.PATCHES:
        source = profile.replace_once(source, before, after)
    source += "\n" + prior.BORROWED_METADATA
    for before, after in PATCHES:
        source = profile.replace_once(source, before, after)
    source = profile.replace_once(source, "    if argc == 0 or argc > 16:\n",
                                  "    if argc != 3:\n")
    source = profile.replace_once(source, "            if i == 0:\n                code = 7\n",
                                  "            if i == 0:\n                code = 6\n            if i == 1 or i == 2:\n                code = 7\n")
    source = profile.replace_once(source, "    put(o, at + 80, 1)\n", "    put(o, at + 80, 3)\n")
    source = profile.replace_definition(source, "borrowed_entry_name", entry_name_definition())
    for name, value in (("ABI_MAGIC", profile.ABI_MAGIC), ("ELF_FLAGS", profile.ELF_FLAGS),
                        ("MAGIC", profile.LINK_MAGIC), ("CALL_BUDGET", profile.CALL_BUDGET)):
        source = source.replace(name, str(value))
    return source


def document():
    return profile.document(source_program(), "current_budgeted_core_linker", "link",
                            builder_type=legacy.LinkerBuilder)


def main():
    import sys
    if sys.argv[1:] not in ([], ["--check"]):
        raise SystemExit("usage: python -m tools.generate_hia_current_budgeted_core_linker [--check]")
    raw = render_assembly(document()).encode()
    if sys.argv[1:]:
        if SOURCE_PATH.read_bytes() != raw:
            raise SystemExit("generated current-budgeted CFG linker is stale")
    else:
        SOURCE_PATH.write_bytes(raw)
    print(SOURCE_PATH)


if __name__ == "__main__":
    main()
