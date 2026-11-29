"""Qualify MCP literal compaction against the unchanged native compiler.

Both sides are compiled from independently retained authored functions. Every
literal is compared with its original scalar stores, including complete buffer
contents after a native bounds trap. This is a component gate, not a release.
"""
from __future__ import annotations
import argparse
import ast
import ctypes
import hashlib
import json
import mmap
import os
from pathlib import Path
import resource
import struct
import subprocess
import time

from hepta.hia_agent_assembly import render_assembly
from hepta.hia_json_preflight_native import NativeHiaJsonImage
from tools.generate_hia_mcp_service import document


def digest(raw):
    return hashlib.sha256(raw).hexdigest()


def literal_cases(bank):
    answer = {}
    for branch in bank.body[:-1]:
        kind = branch.test.comparators[0].value
        raw = bytearray()
        widths = []
        for statement in branch.body[:-1]:
            call = statement.value
            width = 8 if call.func.id == "put" else 1
            assert call.args[1].right.value == len(raw)
            raw.extend(call.args[2].value.to_bytes(width, "little"))
            widths.append(width)
        assert branch.body[-1].value.right.value == len(raw)
        answer[kind] = (bytes(raw), widths)
    return answer


def qualify(original_path, candidate_path, compiler_path, output):
    output.mkdir(mode=0o700, parents=True, exist_ok=False)
    original_raw = original_path.read_bytes()
    candidate_raw = candidate_path.read_bytes()
    compiler = compiler_path.read_bytes()
    pins = [(original_path, original_raw), (candidate_path, candidate_raw),
            (compiler_path, compiler)]
    originals = {f.name: f for f in ast.parse(original_raw).body}
    candidates = {f.name: f for f in ast.parse(candidate_raw).body}
    banks = [name for name in originals if name.startswith("text_bank_")]
    assert banks and banks == [name for name in candidates if name.startswith("text_bank_")]
    cases, compilations = [], []
    started = time.monotonic()
    report = {"schema": "hepta.hia.mcp-native-profile-literals.v1",
              "passed": False, "whole_release_qualified": False,
              "original_source_sha256": digest(original_raw),
              "candidate_source_sha256": digest(candidate_raw),
              "compiler_sha256": digest(compiler),
              "cases": cases, "compilations": compilations}
    images = {}
    active = None

    def compile_bank(name, nodes, version):
        entry = (
            "def check(s:readbuf, o:mutbuf, w:mutbuf) -> u32:\n"
            "    if length(s) != 16:\n"
            "        return 4294967295\n"
            "    if length(o) < 8:\n"
            "        return 4294967294\n"
            f"    value = {name}(w, word_load(s, 0), word_load(s, 8))\n"
            "    word_store(o, 0, value)\n"
            "    return 8\n"
        )
        helpers = ["put"] if version == "original" else ["literal_word", "literal_byte"]
        author = entry + "\n" + "\n\n".join(
            ast.unparse(nodes[n]) for n in [name, *helpers]
        ) + "\n"
        raw = render_assembly(document(author, "literal_" + name + "_" + version)).encode()
        label = name + "-" + version
        (output / (label + ".hepta")).write_bytes(raw)
        result = subprocess.run([str(compiler_path), "compile"], input=raw,
                                capture_output=True, timeout=120,
                                env={"PATH": "", "LANG": "C", "LC_ALL": "C"})
        (output / (label + ".stdout")).write_bytes(result.stdout)
        (output / (label + ".stderr")).write_bytes(result.stderr)
        row = {"name": label, "source_sha256": digest(raw), "source_bytes": len(raw),
               "returncode": result.returncode, "image_bytes": len(result.stdout),
               "image_sha256": digest(result.stdout)}
        compilations.append(row)
        assert result.returncode == 0 and 0 < len(result.stdout) <= 1048576 and not result.stderr, row
        images[label] = NativeHiaJsonImage(result.stdout, digest(result.stdout))
        return images[label]

    def invoke(image, kind, at, before, *, isolated):
        nonlocal active
        request = ctypes.create_string_buffer(struct.pack("<2Q", kind, at))
        size = len(before)
        memory = mmap.mmap(-1, max(1, size) + 24, flags=mmap.MAP_SHARED,
                           prot=mmap.PROT_READ | mmap.PROT_WRITE)
        try:
            memory[:size] = before
            memory[max(1, size):] = b"\xa5" * 24
            state = (ctypes.c_ubyte * max(1, size)).from_buffer(memory, 0)
            reply = (ctypes.c_ubyte * 8).from_buffer(memory, max(1, size))
            result_slot = max(1, size) + 8

            def call():
                value = image._entry(request, 16, reply, 8, state, size)
                struct.pack_into("<Q", memory, result_slot, value)

            if isolated:
                pid = os.fork()
                if pid == 0:
                    resource.setrlimit(resource.RLIMIT_CORE, (0, 0))
                    libc = ctypes.CDLL(None, use_errno=True)
                    if libc.prctl(4, 0, 0, 0, 0) != 0 or libc.prctl(3, 0, 0, 0, 0) != 0:
                        os._exit(98)
                    try:
                        call()
                        os._exit(0)
                    except BaseException:
                        os._exit(97)
                active = pid
                deadline = time.monotonic() + 3
                while True:
                    observed, status = os.waitpid(pid, os.WNOHANG)
                    if observed:
                        active = None
                        break
                    if time.monotonic() >= deadline:
                        os.kill(pid, 9)
                        os.waitpid(pid, 0)
                        active = None
                        raise AssertionError("literal native call timed out")
                    time.sleep(0.001)
                terminal = {"exit": os.waitstatus_to_exitcode(status)}
            else:
                call()
                terminal = {"exit": 0}
            values = {"terminal": terminal, "result": bytes(memory[max(1, size):]),
                      "workspace": bytes(memory[:size])}
            del state, reply
            return values
        finally:
            memory.close()

    try:
        for name in banks:
            old = compile_bank(name, originals, "original")
            new = compile_bank(name, candidates, "candidate")
            entries = literal_cases(originals[name])
            for kind in [*entries, 16, 17, (1 << 64) - 1]:
                text, widths = entries.get(kind, (b"", []))
                controls = [(offset, offset + len(text) + 17, False)
                            for offset in (0, 1, 7, 8, 13, 31, 128)]
                controls.extend((0, cap, True)
                                for cap in sorted({0, 1, 7, 8, max(0, len(text) - 1), len(text)}))
                controls.extend((offset, 32, True)
                                for offset in ((1 << 64) - 8, (1 << 64) - 1))
                for offset, capacity, isolated in controls:
                    before = bytes((i * 37 + 11) & 255 for i in range(capacity))
                    left = invoke(old, kind, offset, before, isolated=isolated)
                    right = invoke(new, kind, offset, before, isolated=isolated)
                    assert left == right, (name, kind, offset, capacity, left["terminal"], right["terminal"])
                    expected = bytearray(before)
                    cursor = offset
                    consumed = 0
                    fault = False
                    for width in widths:
                        if cursor > capacity or width > capacity - cursor:
                            fault = True
                            break
                        expected[cursor:cursor + width] = text[consumed:consumed + width]
                        cursor = (cursor + width) & ((1 << 64) - 1)
                        consumed += width
                    assert left["workspace"] == expected, (name, kind, offset, capacity, "complete writes")
                    if fault:
                        assert left["terminal"]["exit"] < 0, (name, kind, offset, capacity, "missing trap")
                        assert left["result"] == b"\xa5" * 24
                    else:
                        assert left["terminal"]["exit"] == 0
                        assert left["result"] == struct.pack("<2Q", cursor, 8) + b"\xa5" * 8
                    label = f"{name}-{kind}-{offset}-{capacity}"
                    (output / (label + ".workspace")).write_bytes(left["workspace"])
                    (output / (label + ".result")).write_bytes(left["result"])
                    cases.append({"bank": name, "kind": kind, "offset": offset,
                                  "capacity": capacity, "isolated": isolated,
                                  "terminal": left["terminal"],
                                  "workspace_sha256": digest(left["workspace"]),
                                  "result_sha256": digest(left["result"])})
        for path, raw in pins:
            assert path.read_bytes() == raw, str(path)
        report.update(passed=True, banks=len(banks), passed_cases=len(cases),
                      original_scalar_writes_preserved=True,
                      literal_fallbacks_and_wrap_cases_preserved=True,
                      seconds=time.monotonic() - started)
        return report
    finally:
        if active is not None:
            os.kill(active, 9)
            os.waitpid(active, 0)
        (output / "qualification.json").write_text(json.dumps(report, indent=2, sort_keys=True) + "\n")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("original", "candidate", "compiler", "output"):
        parser.add_argument("--" + name, type=Path, required=True)
    args = parser.parse_args()
    report = qualify(args.original.resolve(), args.candidate.resolve(),
                     args.compiler.resolve(), args.output.resolve())
    print(json.dumps({key: report[key] for key in ("passed", "banks", "passed_cases", "seconds")}))


if __name__ == "__main__":
    main()
