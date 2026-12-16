"""Author an independent v9 single-borrowed word object consumer.

Real declarations and bodies are reparsed by HIA. Existing object layout,
signature, finite origin, acyclic graph and relocation checks are retained.
The first current compiler slice is acyclic; its ABI preserves the current
RDX depth/stack state without claiming general recursive module support.
"""
from __future__ import annotations
import ast
from pathlib import Path
from hepta.hia_agent_assembly import render_assembly
from tools import generate_hia_borrowed_module_object as prior
from tools import generate_hia_scalar_module_object as scalar
from tools.hia_scalar_module_support import EXTENDED_SUPPORT
from tools import hia_current_budgeted_word_author as profile

PROFILE = profile.PROFILE
SOURCE_PATH = Path(__file__).resolve().parents[1] / "examples/hia_bootstrap/current_budgeted_word_object.hepta"
WORDS = dict(scalar.WORDS)
WORDS["hepta.hia.program.v9"] = max(WORDS.values()) + 1
WORDS["buffer.load.u64.le"] = max(WORDS.values()) + 1
REUSED = prior.REUSED
PATCHES = (
    ("expect(s, w, @hepta.hia.program.v8@)", "expect(s, w, @hepta.hia.program.v9@)"),
    ("and op != @int.shl.checked@:", "and op != @int.shl.checked@ and op != @buffer.load.u64.le@:"),
    ("                mem(o, w, 141, 6, 5, 0 - frame(w) + 512)\n                emit(o, w, 232)",
     "                mem(o, w, 141, 6, 5, 0 - frame(w) + 512)\n"
     "                # Reload the caller's saved remainder; never refill here.\n"
     "                mem(o, w, 139, 2, 5, 18446744073709551600)\n                emit(o, w, 232)"),
    ("    emit_bytes(o, w, 3850979413, 4)\n    emit(o, w, 232)",
     "    emit_bytes(o, w, 3850979413, 4)\n"
     "    # Only this explicit public root starts the original fixed budget.\n"
     "    emit(o, w, 186)\n    emit4(o, w, CALL_BUDGET)\n    emit(o, w, 232)"),
)

WORD_BRANCH = """
    if op == @buffer.load.u64.le@:
        if a != 0 or at != 7 or bt != 2 or t != 1:
            return fail(w, 29)
        require_effects(w, 10)
        if get(w, 40) != 0:
            return 0
        load_var(o, w, 1, b, 0)
        load_var(o, w, 2, 0, 1)
        # Original current word_memory guards, before pointer addition/read.
        emit_bytes(o, w, 0x0b0f0276d13948, 7)
        emit8(o, w, 0x7308fa8348ca2948)
        emit_bytes(o, w, 0x0b0f02, 3)
        load_var(o, w, 0, 0, 0)
        emit_bytes(o, w, 0xc80148, 3)
        emit_bytes(o, w, 0x008b48, 3)
        return 0
"""


def owner_template():
    source = prior.SOURCE
    for before, after in PATCHES:
        source = profile.replace_once(source, before, after)
    source = profile.replace_once(source, "    if op == @buffer.load@:\n",
                                  WORD_BRANCH + "    if op == @buffer.load@:\n")
    return source


def support_definitions():
    nodes = ast.parse(EXTENDED_SUPPORT).body
    old = {node.name: ast.get_source_segment(EXTENDED_SUPPORT, node) + "\n"
           for node in nodes}
    if len(old) != len(nodes) or not all(isinstance(n, ast.FunctionDef) for n in nodes):
        raise ValueError("retained support inventory changed")
    result = {name: old[name] for name in REUSED}
    result.update(profile.current_budget_definitions())
    # Keep the old slot load/store helpers. This owner has no current compiler
    # constant table, whose address domain would overlap module metadata.
    prefix = "def keyword(s:readbuf, begin:u64, size:u64) -> u64:\n"
    extra = ""
    for token in ("hepta.hia.program.v9", "buffer.load.u64.le"):
        raw = token.encode().ljust(32, b"\0")
        words = ", ".join(str(int.from_bytes(raw[i:i+8], "little")) for i in range(0, 32, 8))
        extra += ("    if match(s, begin, size, " + str(len(token)) + ", " + words + ") == 1:\n"
                  "        return " + str(WORDS[token]) + "\n")
    result["keyword"] = profile.replace_once(result["keyword"], prefix, prefix + extra)
    return result


def source_program():
    retained = support_definitions()
    source = owner_template()
    replacements = {
        "NAMESPACE_PREFIX_SIZE": len(profile.NAMESPACE_PREFIX),
        "PUBLIC_PREFIX_SIZE": len(profile.PUBLIC_PREFIX),
        "PUBLIC_PREFIX_EMIT": scalar._emissions(profile.PUBLIC_PREFIX),
        "NAMESPACE_PREFIX_EMIT": scalar._emissions(profile.NAMESPACE_PREFIX),
        "SECTION_NAMES_EMIT": scalar._emissions(prior.SECTION_NAMES),
        "MBASE": prior.MBASE, "IMPORTS": prior.IMPORTS, "EXPORTS": prior.EXPORTS,
        "MAGIC": profile.MAGIC, "ELF_FLAGS": profile.ELF_FLAGS,
        "CALL_BUDGET": profile.CALL_BUDGET,
    }
    for key, value in replacements.items():
        source = source.replace(key, str(value))
    source += "\n" + "\n".join(retained[name] for name in REUSED)
    for key in ("FBASE", "FSTRIDE", "BBASE", "BSTRIDE", "VBASE", "ARGS", "FIXBASE",
                "CBASE", "CSTATE", "MAX_INSTRUCTIONS", "MAX_CORE_NODES", "MAX_RELOCATIONS"):
        source = source.replace(key, str(scalar.CONSTANTS[key]))
    for key, value in WORDS.items():
        source = source.replace("@" + key + "@", str(value))
    if "@" in source:
        raise ValueError("unexpanded budgeted object source")
    return source


def document():
    return profile.document(source_program(), "current_budgeted_word_object", "compile")


def main():
    import sys
    if sys.argv[1:] not in ([], ["--check"]):
        raise SystemExit("usage: python -m tools.generate_hia_current_budgeted_word_object [--check]")
    raw = render_assembly(document()).encode()
    if sys.argv[1:]:
        if SOURCE_PATH.read_bytes() != raw:
            raise SystemExit("generated current-budgeted word object source is stale")
    else:
        SOURCE_PATH.write_bytes(raw)
    print(SOURCE_PATH)


if __name__ == "__main__":
    main()
