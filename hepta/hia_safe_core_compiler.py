"""Static validation boundary for eight scalar entries in one complete direct compiler ELF.

Only the original supplied Core, relocatable and linked image are admitted.
Digest checks identify the reviewed inputs. They do not establish semantics.
The SMT obligations run on exact, noncontiguous original linked byte ranges.
No whole-compiler, loader lookup, live mapping or execution claim is made.
"""
from hashlib import sha256
import json
import struct

from .elf_shared_abi import inspect_owned_shared_elf
from .hia_safe_core_elf import _ELF, _functions, require

LAYOUT = "hia.selfhost-compiler.scalar-fragment.elf.v1"
PROFILE = "hia.safe-core.selfhost-compiler-scalar-fragment.supplied-elf.x86_64.v1"
SOURCE_SHA256 = "30381e13a4a993d78d118169f4d5b91e6a6ac1dee4dc3adacc1d59b43a69da35"
CORE_SHA256 = "9f64aa36469582c5dd8671c5f54d63aee9cd5ce52025a2577914eeeef7b5539e"
OBJECT_SHA256 = "6c799788bc541b5495de0f33ab1ecde39747ef7d978813706f8bac38b5d020dc"
IMAGE_SHA256 = "453d7169e99cad0d26fa8d888f8607ba756e0c0b054fc171bdff779823509ea7"
ENTRIES = ("f32", "f66", "f67", "f92", "f96", "f97", "f98", "f99")
EXPORTS = ("f0", *ENTRIES)
FOREIGN = (("f0", 1048576),)
LIMITS = {"selected_source_functions": 2, "selected_blocks": 11, "selected_source_operations": 66,
          "source_call_sites": 1, "machine_text_bytes": 65536, "decoded_instructions": 8192,
          "stack_bytes": 16384, "machine_steps_across_paths": 65536, "machine_paths": 4096,
          "core_paths": 1024, "abi_argument_words": 1, "borrowed_ranges": 0}
OPERATIONS = frozenset({"const", "int.sub.wrap", "int.mul.wrap", "int.shr.checked", "bit.and",
                        "compare.ge", "compare.le", "compare.lt", "compare.eq",
                        "bool.and", "bool.or", "select", "call"})


def _hash(value):
    return sha256(json.dumps(value, sort_keys=True, separators=(",", ":")).encode()).hexdigest()


def _symbol(name):
    return "__hia_native_fn_" + name[1:]


def reference(checked, entry, foreign_buffer_exports):
    from .hia_safe_core import require as admit, _expand_scalar_calls
    admit(type(entry) is str and entry in ENTRIES, "an explicit reviewed scalar compiler export is required")
    admit(type(foreign_buffer_exports) is tuple and len(foreign_buffer_exports) == 1
          and type(foreign_buffer_exports[0]) is tuple and len(foreign_buffer_exports[0]) == 2
          and type(foreign_buffer_exports[0][0]) is str and type(foreign_buffer_exports[0][1]) is int
          and foreign_buffer_exports == FOREIGN, "exact compiler build export extent required")
    admit(checked.structured_bytes is None and checked.sha256 == checked.input_sha256 == CORE_SHA256,
          "compiler fragments require the complete pinned primitive Core")
    doc = checked.as_dict()
    functions = doc["functions"]
    admit(doc["schema"] == "hepta.hia.program.v9" and "exports" not in doc
          and [f["name"] for f in functions] == ["f" + str(i) for i in range(126)],
          "compiler function inventory changed")
    closure = ("f96", "f98") if entry == "f98" else (entry,)
    selected = {name: functions[int(name[1:])] for name in closure}
    graph, op_count, block_count = {}, 0, 0
    for name, fn in selected.items():
        # Declarations are preserved. The operation and type checks below
        # independently exclude any use of a buffer, memory or resource.
        admit(fn["params"] == [{"name": "v0", "type": "u64"}] and fn["returns"] == ["u64"]
              and fn["effects"] == ["read", "write", "trap"]
              and fn["entry"] == fn["blocks"][0]["id"] and fn["blocks"][0]["params"] == fn["params"],
              "unexpected compiler scalar signature or declared effects")
        edges = {}
        graph[name] = []
        for block in fn["blocks"]:
            block_count += 1
            term = block["term"]
            admit(term["op"] in ("ret", "branch") and all(p["type"] == "u64" for p in block["params"]),
                  "only acyclic unsigned compiler control flow is admitted")
            edges[block["id"]] = [] if term["op"] == "ret" else [term[k]["target"] for k in ("then", "else")]
            for op in block["ops"]:
                op_count += 1
                admit(op["op"] in OPERATIONS and len(op["out"]) == 1 and op["out"][0]["type"] in ("u64", "bool"),
                      "unreviewed compiler operation")
                if op["op"] == "call":
                    graph[name].append(op["attrs"]["function"])
        admit(graph[name] == (["f96"] if name == "f98" else []), "compiler call closure differs")
        if entry == "f98":
            admit(len(edges) == 1 and term["op"] == "ret", "compiler call expansion requires straight-line functions")
        positions = {k: i for i, k in enumerate(edges)}
        admit(all(positions[src] < positions[dst] for src in edges for dst in edges[src]),
              "compiler block graph is outside the forward branch profile")
    admit(op_count <= LIMITS["selected_source_operations"] and block_count <= LIMITS["selected_blocks"],
          "selected compiler body exceeds reviewed limits")
    info = {"entry": entry, "functions": list(selected), "function_sha256": {k: _hash(v) for k, v in selected.items()},
            "call_graph": graph, "source_operations": op_count, "source_blocks": block_count,
            "preserved_declared_effects": ["read", "write", "trap"]}
    if entry == "f98":
        fn, blocks, expansion = _expand_scalar_calls(selected, [entry], graph, op_count, 1)
        info["source_expansion"] = expansion
        return fn, blocks, info
    return selected[entry], {b["id"]: b for b in selected[entry]["blocks"]}, info


class _CompilerELF(_ELF):
    """The expanded symtab budget is private to this pinned image pair."""

    def symbols(self, name):
        return self._symbols(name, 142 if name == ".symtab" else 12)


def _check_text(obj, final, original, linked, selected):
    """Check all rel32 fields including those outside the proof's semantic closure."""
    table, rela = obj.symbols(".symtab"), obj.section(".rela.text", 4)
    require(rela["entsize"] == 24 and rela["size"] == 1956 * 24
            and rela["link"] == obj.section(".symtab")["index"] and rela["info"] == original["index"],
            "compiler relocation inventory differs")
    plt = final.section(".plt", 1)
    require(plt["size"] == 48 and final.load_binding(plt, 5) == final.load_binding(linked, 5)
            and plt["addr"] + plt["size"] == linked["addr"], "compiler PLT or executable load changed")
    imports = {"abort": plt["addr"] + 16, "memset": plt["addr"] + 32}
    dynamic = final.symbols(".dynsym")
    slots = final.section(".rela.plt", 4)
    require(slots["size"] == 48 and slots["entsize"] == 24, "compiler PLT relocation count changed")
    for index, (name, address) in enumerate(imports.items()):
        offset, info, addend = struct.unpack_from("<QQq", slots["data"], 24 * index)
        start = address - plt["addr"]
        require(info & 0xffffffff == 7 and info >> 32 < len(dynamic)
                and dynamic[info >> 32]["name"] == name and dynamic[info >> 32]["shndx"] == 0
                and addend == 0 and plt["data"][start:start + 2] == b"\xff\x25"
                and address + 6 + struct.unpack_from("<i", plt["data"], start + 2)[0] == offset,
                "compiler PLT target differs")
    src, dst = original["data"], linked["data"]
    observed, calls, records, previous = {k: [] for k in selected}, {}, [], 0
    for offset, info, addend in struct.iter_unpack("<QQq", rela["data"]):
        require(previous < offset <= len(src) - 4 and info & 0xffffffff == 4 and info >> 32 < len(table)
                and addend == -4 and src[offset - 1:offset + 4] == b"\xe8\0\0\0\0"
                and src[previous:offset] == dst[previous:offset], "unexpected object call or unrelocated byte")
        symbol = table[info >> 32]
        target = symbol["name"]
        if target in imports:
            destination = imports[target]
        else:
            require(symbol["shndx"] == original["index"] and symbol["info"] == 2 and symbol["other"] == 2,
                    "call must target a local hidden function")
            destination = linked["addr"] + symbol["value"]
        require(linked["addr"] + offset + 4 + struct.unpack_from("<i", dst, offset)[0] == destination,
                "final compiler call displacement differs")
        previous = offset + 4
        for owner, (start, end) in selected.items():
            if start <= offset - 1 < end:
                require(previous <= end and (target == "abort" or target in selected),
                        "a call leaves the selected compiler closure")
                observed[owner].append(target)
                calls[offset - 1] = "abort" if target == "abort" else destination - linked["addr"]
                records.append({"caller": owner, "offset": offset, "symbol": target, "linked_target": destination})
    require(src[previous:] == dst[previous:], "unbound tail of compiler text")
    for name in selected:
        expected = ([_symbol(name)] if name in ENTRIES else
                    [_symbol("f96"), "abort"] if name == _symbol("f98") else ["abort"])
        require(observed[name] == expected, "selected wrapper, nested call or abort inventory differs")
    return calls, records


def bind(object_bytes, final_bytes, scope):
    require(sha256(object_bytes).hexdigest() == OBJECT_SHA256 and sha256(final_bytes).hexdigest() == IMAGE_SHA256,
            "compiler fragment requires the original reviewed complete object and shared ELF")
    obj, final = _CompilerELF(object_bytes, 1), _CompilerELF(final_bytes, 3)
    inspect_owned_shared_elf(final_bytes, EXPORTS)
    original, linked = obj.section(".text", 1), final.section(".text", 1)
    require(original["flags"] == linked["flags"] == 6 and original["addr"] == 0
            and original["size"] == linked["size"] == 700654, "compiler text shape changed")
    a, b = _functions(obj, original, ".symtab"), _functions(final, linked, ".symtab")
    public = _functions(final, linked, ".dynsym")
    require(set(a) == set(b) == {*EXPORTS, *(_symbol("f" + str(i)) for i in range(126))}
            and set(public) == set(EXPORTS) and all(public[k] == b[k] for k in EXPORTS),
            "compiler function or dynamic export inventory differs")
    cursor = 0
    regions = {}
    for name in sorted(a, key=lambda k: a[k]["value"]):
        left, right = a[name], b[name]
        require(left["value"] == cursor and right["value"] == linked["addr"] + cursor
                and left["size"] == right["size"]
                and (left["info"], left["other"]) == (right["info"], right["other"])
                == ((18, 0) if name in EXPORTS else (2, 2)), "compiler symbol offset or binding changed")
        regions[name] = (cursor, cursor + left["size"])
        cursor += left["size"]
    require(cursor == len(original["data"]), "compiler symbols do not partition the original text")
    entry = scope["entry"]
    selected = {k: regions[k] for k in [*map(_symbol, scope["functions"]), entry]}
    calls, records = _check_text(obj, final, original, linked, selected)
    ranges = tuple(sorted(selected.values()))
    spans = [{"symbol": name, "offset": start, "bytes": end - start,
              "linked_file_offset": linked["offset"] + start, "linked_vaddr": linked["addr"] + start,
              "linked_sha256": sha256(linked["data"][start:end]).hexdigest()} for name, (start, end) in selected.items()]
    return {"text": linked["data"], "entry": regions[entry][0], "calls": calls, "ranges": ranges,
            "binding": {"object_sha256": OBJECT_SHA256, "final_image_sha256": IMAGE_SHA256,
                        "linked_text_sha256": sha256(linked["data"]).hexdigest(), "entry_symbol": entry,
                        "entry_offset": regions[entry][0], "linked_text_file_offset": linked["offset"],
                        "linked_text_vaddr": linked["addr"], "relocations_checked": 1956,
                        "selected_call_relocations": records, "selected_spans": spans,
                        "loader_symbol_lookup_proved": False, "whole_compiler_semantics_proved": False}}
