"""Package eight already checked AArch64 text sections for an Apple silicon test."""
from hashlib import sha256
from io import BytesIO
import json
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile

from elftools.elf.elffile import ELFFile

ROOT = Path(__file__).resolve().parent
REVISION = "cb9167f7ccb31016b0b93e3b73fe09821dc56a27"
START, ABORT = 0x100000, 0x140000


def digest(data):
    return sha256(data).hexdigest()


def require(ok, why):
    if not ok:
        raise ValueError(why)


def pack(root, linker, output):
    require(sys.flags.isolated and sys.dont_write_bytecode
            and output != root and root not in output.parents, "external build")
    require(subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=root, text=True).strip() == REVISION
            and not subprocess.check_output(["git", "status", "--porcelain"], cwd=root), "pinned source")
    sys.path.insert(0, str(root))
    from hepta.hia_machine_aarch64_macho import write_macho_object
    from hepta.hia_program import verify_program
    from hepta.hia_program_aarch64_direct import emit_program_aarch64_direct
    from tests.test_hia_safe_core_word_memory import word_document
    baseline = json.loads((root / "benchmarks/hia_aarch64_word/observations.json").read_bytes())
    require(digest(linker.read_bytes()) == baseline["linker"], "linked text tool")
    output.mkdir(mode=0o700, exist_ok=False)
    lines = []
    table = []
    records = []
    for i, row in enumerate(baseline["observations"]):
        kind = row["kind"]
        core = verify_program(word_document(kind, row["write"] or row["read"], row["read"] or "le"))
        image = emit_program_aarch64_direct(core, foreign_buffer_exports=(("word_access", 64),))
        require(core.sha256 == row["core"] and image.sha256 == row["object"], "source and object")
        with tempfile.TemporaryDirectory() as tmp:
            (Path(tmp) / "word.o").write_bytes(image.object_bytes)
            subprocess.run([linker, "-flavor", "gnu", "-m", "aarch64elf", "--entry=word_access",
                            "-Ttext=" + hex(START), "--defsym=abort=" + hex(ABORT), "-o", "word", "word.o"],
                           cwd=tmp, timeout=15, check=True)
            elf = ELFFile(BytesIO((Path(tmp) / "word").read_bytes()))
            text = elf.get_section_by_name(".text")
            code = text.data()
            entry = elf["e_entry"] - START
            require(text["sh_addr"] == START and elf["e_machine"] == "EM_AARCH64"
                    and 0 < entry < len(code) < 4096 and digest(code) == row["linked_text"],
                    "verified linked text identity")
        # Keep the original branch distance to the trap observation point.
        # The only new instruction lies there, outside the checked function bytes.
        marker = ABORT - START
        padded = code.ljust(marker, b"\x00") + b"\x00\x00\x00\x94"
        names = [f"hia_body_{i}", f"hia_entry_{i}", f"hia_observer_{i}"]
        symbols = [{"name": n, "offset": offset, "size": size, "global": True}
                   for n, (offset, size) in zip(names, [(0, entry), (entry, marker-entry), (marker, 4)], strict=True)]
        relocation = [{"offset": marker, "symbol": "hia_test_trap", "kind": "branch26", "addend": 0}]
        obj = write_macho_object(padded, symbols, relocation, platform="macos")
        (output / f"word{i}.o").write_bytes(obj)
        body, public, stub = names
        lines += [f"extern const unsigned char {body}[], {stub}[];",
                  f"extern uint64_t {public}(unsigned char *, uint64_t, uint64_t, uint64_t, uint64_t, uint64_t);",
                  f"static const unsigned char text_{i}[] = {{"]
        lines += [", ".join(map(str, code[k:k+20])) + "," for k in range(0, len(code), 20)]
        lines.append("};")
        table.append("    {" + f"{body}, {public}, {stub}, text_{i}, {len(code)}, {entry}, {kind.upper()}, "
                     + f"{int(row['write'] == 'be')}, {int(row['read'] == 'be')}" + "},")
        records.append({"index": i, "core": core.sha256, "object": image.sha256, "text": digest(code),
                        "entry_offset": entry, "text_bytes": len(code), "mach_o": digest(obj),
                        "expected": row["counts"]})
    require(len(records) == 8, "eight variants")
    lines += ["static const struct case_info cases[] = {", *table, "};"]
    (output / "word_data.h").write_text("\n".join(lines) + "\n")
    shutil.copyfile(ROOT / "apple_word_runner.c", output / "apple_word_runner.c")
    shutil.copyfile(ROOT / "run_apple_word.py", output / "run_apple_word.py")
    index = {"hepta": REVISION, "driver_sha256": digest(Path(__file__).read_bytes()),
             "files": {p.name: digest(p.read_bytes()) for p in sorted(output.iterdir())}, "records": records}
    (output / "index.json").write_text(json.dumps(index, indent=2, sort_keys=True) + "\n")
    print(digest((output / "index.json").read_bytes()))


if __name__ == "__main__":
    pack(*(Path(x).resolve() for x in sys.argv[1:]))
