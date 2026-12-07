"""Recheck all frozen source, Core, object, diagnostic, and C declaration identities."""
from __future__ import annotations

import argparse
from concurrent.futures import ProcessPoolExecutor
from hashlib import sha256
import json
from pathlib import Path
import subprocess
import sys


HERE = Path(__file__).resolve().parent
C11_FLAGS = ["-std=c11", "-pedantic-errors", "-Wall", "-Werror", "-fsyntax-only", "-x", "c", "-"]


def digest(data):
    return sha256(data).hexdigest()


def require(condition, context):
    if not condition:
        raise ValueError(context)


def verify_tool_sources(source, pins):
    allowed = {"tools/hia_source_locations.py", "tools/hia_c_header.py"}
    require(set(pins) == allowed, "unexpected author tool inventory")
    for name, expected in pins.items():
        require(digest((source / name).read_bytes()) == expected, f"{name}: tool source differs")


def verify_corpus_source(corpus, evidence):
    """Bind the frozen inputs independently from the current implementation.

    The compiler and author tools still import from --source. This checkout
    supplies only the original HIA input bytes, never Python implementation.
    """
    upstream = evidence["upstream"]
    actual = subprocess.check_output(
        ["git", "-C", str(corpus), "rev-parse", "HEAD", "HEAD^{tree}"], text=True).splitlines()
    require(actual == [upstream["commit"], upstream["tree"]],
            "frozen corpus checkout identity differs")
    require(not subprocess.check_output(
        ["git", "-C", str(corpus), "status", "--porcelain", "--untracked-files=all"]),
            "frozen corpus checkout is not clean")
    listing = subprocess.check_output(
        ["git", "-C", str(corpus), "ls-tree", "-rz", "HEAD"])
    paths = []
    for entry in listing.split(b"\0"):
        if not entry:
            continue
        metadata, raw_name = entry.split(b"\t", 1)
        name = raw_name.decode("utf-8")
        if not name.endswith(".hepta"):
            continue
        mode, kind, _ = metadata.split()
        require(mode in {b"100644", b"100755"} and kind == b"blob",
                f"{name}: frozen input is not a regular Git file")
        paths.append(name)
    require(paths == [row[0] for row in evidence["records"]],
            "complete frozen corpus path inventory differs")
    for row in evidence["records"]:
        path = corpus / row[0]
        require(not path.is_symlink() and path.is_file(), f"{row[0]}: corpus input is not regular")
        require(digest(path.read_bytes()) == row[1], f"{row[0]}: frozen source identity differs")
    return {"commit": actual[0], "tree": actual[1], "inputs": len(paths)}


def check_record(record, source, original_refusal, base_only, compilers, corpus=None):
    from hepta.hia_agent_assembly import assemble_program, diagnose_assembly
    from hepta.hia_program import verify_program
    from hepta.hia_program_native import emit_program_machine

    path, src_sha, kind, explicit, core_sha, obj_sha, size, v1_sha, header_sha = record
    relative = Path(path)
    require(not relative.is_absolute() and ".." not in relative.parts and relative.suffix == ".hepta",
            f"{path}: expected a repository-relative HIA source")
    raw = ((source if corpus is None else corpus) / relative).read_bytes()
    require(digest(raw) == src_sha, f"{path}: source identity differs")
    require(kind in {"assembly", "core"}, f"{path}: unknown source kind")
    checked = assemble_program(raw) if kind == "assembly" else verify_program(raw)
    require(checked.sha256 == core_sha, f"{path}: verified Core differs")
    actual = dict(path=path, input_sha256=src_sha, core_sha256=core_sha)

    if kind == "assembly":
        original = diagnose_assembly(raw)
        actual_v1 = digest(json.dumps(original, sort_keys=True).encode())
        require(original["accepted"] and actual_v1 == v1_sha, f"{path}: original diagnostic differs")
        actual["original_v1_sha256"] = actual_v1
        if not base_only:
            from tools.hia_source_locations import locate_assembly
            location = locate_assembly(raw, expected_sha256=src_sha)
            require(location["status"] == "accepted" and location["diagnostic"] == original["diagnostic"],
                    f"{path}: source location acceptance differs")

    if explicit:
        try:
            emit_program_machine(checked)
        except ValueError as exc:
            require(str(exc) == original_refusal, f"{path}: default scalar refusal differs")
        else:
            raise ValueError(f"{path}: default scalar emission unexpectedly admitted")
        actual["explicit_export"] = explicit
    options = {"foreign_buffer_exports": (tuple(explicit),)} if explicit else {}
    obj = emit_program_machine(checked, **options)
    data = obj.object_bytes
    require(data[:6] == bytes.fromhex("7f454c460201") and data[16:20] == bytes.fromhex("01003e00"),
            f"{path}: expected a little-endian x86-64 ELF64 relocatable object")
    require(digest(data) == obj_sha and len(data) == size, f"{path}: object identity differs")
    actual.update(elf_sha256=obj_sha, elf_bytes=size)

    if not base_only:
        from tools.hia_c_header import describe_abi, generate_header
        descriptor = describe_abi(checked, **options)
        require(descriptor["core_sha256"] == core_sha and descriptor["object_sha256"] == obj_sha,
                f"{path}: ABI descriptor does not bind the expected Core and object")
        header = generate_header(checked, **options).encode()
        require(digest(header) == header_sha, f"{path}: C header differs")
        for compiler in compilers:
            completed = subprocess.run([compiler, *C11_FLAGS], input=header, capture_output=True, timeout=60)
            if completed.returncode:
                detail = completed.stderr.decode(errors="replace").strip()
                raise ValueError(f"{path}: {compiler} failed with {completed.returncode}: {detail}")
    return actual


def configure_path(source):
    sys.path.insert(0, str(source))


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source", type=Path, default=HERE.parents[1],
                        help="repository checkout to verify (defaults to the current checkout)")
    parser.add_argument("--corpus-source", type=Path,
                        help="clean checkout at compatibility.json upstream identity; input bytes only")
    parser.add_argument("--base-only", action="store_true",
                        help="replay immutable Core/ELF/v1 results using the upstream base checkout")
    parser.add_argument("--cc", action="append", default=[], metavar="COMPILER",
                        help="syntax-check each candidate header using this C compiler; repeatable")
    parser.add_argument("--workers", type=int, choices=range(1, 9), default=2, metavar="1..8")
    args = parser.parse_args(argv)
    if args.cc and args.base_only:
        parser.error("--cc requires candidate author tools")
    source = args.source.resolve()
    evidence = json.loads((HERE / "compatibility.json").read_text())
    require(evidence["schema"] == "hepta.hia.author-tool-corpus-replay.v1", "unknown evidence schema")
    records = evidence["records"]
    require(len(records) == len({row[0] for row in records}) == 178, "incorrect input inventory")
    if not args.base_only:
        verify_tool_sources(source, evidence["author_tool_sources_sha256"])
    corpus = source if args.corpus_source is None else args.corpus_source.resolve()
    corpus_identity = None
    if args.corpus_source is not None:
        corpus_identity = verify_corpus_source(corpus, evidence)
    # The checker and native selectors import other modules from the selected checkout.
    with ProcessPoolExecutor(max_workers=args.workers, initializer=configure_path, initargs=(source,)) as pool:
        futures = [pool.submit(check_record, row, source, evidence["default_scalar_refusal"],
                               args.base_only, args.cc, corpus) for row in records]
        actual = [future.result() for future in futures]
    aggregate = digest(json.dumps(actual, sort_keys=True, separators=(",", ":")).encode())
    require(aggregate == evidence["corpus_sha256"], "complete ordered corpus digest differs")
    if corpus_identity is not None:
        require(verify_corpus_source(corpus, evidence) == corpus_identity,
                "frozen corpus changed during replay")
    print(json.dumps({"inputs": len(actual), "mode": "base" if args.base_only else "candidate",
                      "compilers": args.cc, "corpus_sha256": aggregate,
                      "frozen_input_checkout": corpus_identity,
                      "current_source_inventory_qualified": False}, sort_keys=True))


if __name__ == "__main__":
    main()
