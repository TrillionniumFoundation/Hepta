"""Admission for the existing native Worker installation DAG extensions.

Capsule-only admission remains in hia_native_worker_recipe. This separate
reader adds only original operation 10 (complete installed-entry ELF relation)
and operation 23 (the six explicitly declared protocol-03 release aliases).
The publication, handle, argument, node and byte limits are unchanged.
"""
from __future__ import annotations
import struct
from tools.hia_native_worker_recipe import (
    MAX_RECIPE_BYTES, MAX_NODES, MAX_HANDLES, MAX_ARGUMENTS, MAX_PUBLICATIONS,
    relative_name, _capture_paths,
)
from tools.hia_worker_installation_declarations import RELEASE_ALIASES, ALL_WORKSPACE_ALIASES
ALIASES = (*RELEASE_ALIASES, *ALL_WORKSPACE_ALIASES)

def decode_installation_recipe(raw):
    """Decode the supported native DAG with live-handle and path checks.

    Structural admission is distinct from checking a particular generated
    capsule plan. admit_recipe below requires both exact current generation
    and complete selected source/product bindings.
    """
    if type(raw) is not bytes or not 24 <= len(raw) <= MAX_RECIPE_BYTES:
        raise ValueError("native recipe byte extent differs")
    magic, count, publications = struct.unpack_from("<8s2Q", raw)
    if (magic != b"HIASTD01" or not 1 <= count <= MAX_NODES
            or not 1 <= publications <= MAX_PUBLICATIONS):
        raise ValueError("native recipe header differs")
    cursor, next_handle = 24, 1
    live, nodes, captures, imports, outputs = set(), [], [], [], []
    imports_by_handle, digest_of = {}, {}
    allowed = {1, 2, 3, 4, 6, 8, 10, 11, 12, 13, 16, 17, 20, 21, 22, 23}
    for _ in range(count):
        if cursor > len(raw) - 32:
            raise ValueError("truncated native DAG node")
        operation, identity, argc, size = struct.unpack_from("<4Q", raw, cursor)
        cursor += 32
        if (operation not in allowed or argc > MAX_ARGUMENTS
                or argc * 8 + size > len(raw) - cursor):
            raise ValueError("native DAG node extent or operation differs")
        args = struct.unpack_from("<" + "Q" * argc, raw, cursor)
        cursor += argc * 8
        payload = raw[cursor:cursor + size]
        cursor += size
        if operation in (8, 10, 20, 21, 22, 23):
            if identity:
                raise ValueError("effect node defines a native handle")
        else:
            if identity != next_handle or identity > MAX_HANDLES:
                raise ValueError("native DAG handles must be ordered and unique")
            next_handle += 1
        references = ()
        if operation == 1:
            if (argc != 1 or args[0] not in {
                    int.from_bytes(tag, "little")
                    for tag in (b"HIANAM01", b"HIARAW01", b"HIAKOBJ1")}):
                raise ValueError("native capture tag differs")
            captures.extend(_capture_paths(payload))
        elif operation in (2, 3, 13, 17):
            if argc != 1 or payload:
                raise ValueError("native unary node differs")
            references = args
            if operation == 13:
                digest_of[identity] = args[0]
        elif operation == 4:
            if argc != 3 or payload or args[2] not in (0, 1) or args[1] >= 12:
                raise ValueError("native pick node differs")
            references = args[:1]
        elif operation == 6:
            if argc != 3 or payload or args[1] not in (0, 1, 2, 3, 4):
                raise ValueError("native run node differs")
            references = (args[0], args[2])
        elif operation == 8:
            if argc != 2 or payload:
                raise ValueError("native equality node differs")
            references = args
        elif operation == 10:
            if argc != 8 or args[:2] != (2, 3) or payload:
                raise ValueError("installed entry full ELF relation differs")
            references = args[2:]
        elif operation == 11:
            if argc:
                raise ValueError("native import has arguments")
            try:
                name = relative_name(payload.decode("ascii"), maximum=127)
            except (UnicodeDecodeError, ValueError) as exc:
                raise ValueError("native import name differs") from exc
            if name in imports:
                raise ValueError("native product imported more than once")
            imports.append(name)
            imports_by_handle[identity] = name
        elif operation == 12:
            if argc:
                raise ValueError("native literal has arguments")
        elif operation == 16:
            if not 1 <= argc <= 128 or payload:
                raise ValueError("native concat node differs")
            references = args
        elif operation in (20, 21):
            if (argc != (3 if operation == 20 else 1)
                    or (operation == 20 and args[1] not in (0o400, 0o500))):
                raise ValueError("native publication mode or arguments differ")
            try:
                name = relative_name(payload.decode("ascii"), maximum=127)
            except (UnicodeDecodeError, ValueError) as exc:
                raise ValueError("native publication path differs") from exc
            if name.startswith("store/") or name in outputs:
                raise ValueError("native publication collides with a reserved or earlier path")
            outputs.append(name)
            references = (args[0],)
            if operation == 20 and args[2]:
                references += (args[2],)
        elif operation == 23:
            if argc != 3 or args[1] not in (0o400, 0o500) or not args[2]:
                raise ValueError("release alias needs its original mode and explicit digest")
            if payload.count(b"\0") != 1:
                raise ValueError("release alias needs exactly one source/destination separator")
            try:
                source, name = (relative_name(p.decode("ascii"), maximum=127)
                                for p in payload.split(b"\0"))
            except (UnicodeError, ValueError) as exc:
                raise ValueError("release alias source or destination differs") from exc
            if ((source, name, args[1]) not in ALIASES
                    or imports_by_handle.get(args[0]) != source
                    or digest_of.get(args[2]) != args[0]
                    or name in outputs):
                raise ValueError("release alias lost its original product, digest, or declaration")
            outputs.append(name)
            references = (args[0], args[2])
        elif operation == 22:
            if not 1 <= argc <= 128 or payload or len(args) != len(set(args)):
                raise ValueError("native release-view set differs")
            references = args
        if any(handle not in live for handle in references):
            raise ValueError("native DAG references an absent, future or released handle")
        if operation == 22:
            live.difference_update(args)
        if identity:
            live.add(identity)
        nodes.append((operation, identity, args, payload))
    if cursor != len(raw) or len(outputs) != publications:
        raise ValueError("native recipe trailing bytes or publication count differs")
    return {
        "nodes": tuple(nodes), "handles": next_handle - 1,
        "captures": tuple(captures), "imports": tuple(imports),
        "outputs": tuple(outputs), "remaining_handles": tuple(sorted(live)),
    }
