# Copyright 2026 TrillionniumFoundation
# SPDX-License-Identifier: Apache-2.0
"""Linux AArch64 repeated HIA calls under QEMU with no C caller or C runtime."""
import argparse
from hashlib import sha256
import json
import os
from pathlib import Path
import runpy
from struct import pack_into, unpack_from
import sys
from tempfile import TemporaryDirectory

HERE = Path(__file__).resolve().parent
DRIVER = "c22457ae823a44fc31ba4032a66723b9b6500ba9cf4762eaf640b785d397073b"
FRAME = "9960b4edb8515f167b3d7df49aea7f777738d9b6c1da9735f00cf6dcb1d6362f"
BASE = 0x500000
RESERVED = 0x36000
CHUNK = BASE + 4096
LINE = CHUNK + 4096
REQUEST = LINE + 131072
REPLY = REQUEST + 65536 + 16
WORK = REPLY + 8192 + 32
GUARDS = (REPLY-16, REPLY-8, REPLY+8192, REPLY+8200, WORK-16, WORK-8, WORK+4096, WORK+4104)
MARKER = 0x1551a88a


def digest(data):
    return sha256(data).hexdigest()


def need(ok, message):
    if not ok:
        raise AssertionError(message)


def startup():
    """Use the reviewed A64 encoder for the Linux entry and borrowed-call boundary."""
    from hepta.hia_machine_aarch64_direct import A64Code
    from hepta.hia_machine_aarch64_elf import write_elf_object
    need(max(GUARDS)+8 <= BASE+RESERVED, "static buffer bound")
    c = A64Code()
    imm = c.mov_imm
    step = c.alu_imm

    def service(number):
        need(number in (63,64,93), "stdin, stdout or exit only")
        imm("x8",number)
        c._word(0xd4000001)  # Linux AArch64 SVC, as in emulate.py

    def compare(reg, value, condition, target):
        imm("x13",value)
        c.cmp(reg,"x13")
        c.jcc(condition,target)

    # Keep buffered stdin position, extent and current line length across calls.
    step("sub","sp",32)
    imm("x9",0)
    for offset in (0,8,16):
        c.store("sp",offset,"x9")
    c.label("scan")
    c.load("x9","sp",0)
    c.load("x10","sp",8)
    c.cmp("x9","x10")
    c.jcc("b","byte")
    imm("x0",0)
    imm("x1",CHUNK)
    imm("x2",4096)
    service(63)
    compare("x0",4096,"a","read_error")
    compare("x0",0,"e","eof")
    c.store("sp",8,"x0")
    imm("x9",0)
    c.label("byte")
    imm("x10",CHUNK)
    c.add("x10","x9")
    c.load_u8("x11","x10")
    step("add","x9",1)
    c.store("sp",0,"x9")
    c.load("x12","sp",16)
    compare("x11",10,"e","line")
    compare("x12",131072,"ae","line_error")
    imm("x10",LINE)
    c.add("x10","x12")
    c.store_u8("x10",0,"x11")
    step("add","x12",1)
    c.store("sp",16,"x12")
    c.jmp("scan")

    # HIA decodes a complete line. The Linux runner only locates the delimiter.
    c.label("line")
    imm("x0",LINE)
    c.mov_rr("x1","x12")
    imm("x2",REQUEST)
    imm("x3",65536)
    imm("x4",0)
    imm("x5",0)
    c.call("word_frame")
    compare("x0",65536,"a","frame_error")
    c.mov_rr("x1","x0")
    imm("x9",MARKER)
    for offset in GUARDS:
        imm("x10",offset)
        c.store("x10",0,"x9")
    imm("x0",REQUEST)
    imm("x2",REPLY)
    imm("x3",8192)
    imm("x4",WORK)
    imm("x5",4096)
    c.call("f0")
    c.mov_rr("x5","x0")
    for offset in GUARDS:
        imm("x10",offset)
        c.load("x9","x10")
        compare("x9",MARKER,"ne","guard_error")

    # Pass the complete borrowed ABI status to HIA. A refusal has no body.
    imm("x0",REPLY)
    imm("x1",8192)
    imm("x2",LINE)
    imm("x3",16401)
    imm("x4",1)
    c.call("word_frame")
    compare("x0",17,"b","frame_error")
    compare("x0",16401,"a","frame_error")
    c.mov_rr("x2","x0")
    imm("x1",LINE)
    c.label("write")
    imm("x0",1)
    service(64)
    compare("x0",0,"e","write_error")
    c.cmp("x0","x2")
    c.jcc("a","write_error")
    c.add("x1","x0")
    c.sub("x2","x0")
    c.jcc("ne","write")
    imm("x9",0)
    c.store("sp",16,"x9")
    c.jmp("scan")
    c.label("eof")
    c.load("x9","sp",16)
    compare("x9",0,"ne","line_error")
    for label, status in (("ok",0),("read_error",43),("write_error",41),("guard_error",42),
                          ("line_error",47),("frame_error",45)):
        c.label(label)
        imm("x0",status)
        service(93)
        c.ud2()

    # Closed imports emitted by the v9 borrowed-byte producer.
    stop = c.offset()
    imm("x0",134)
    service(93)
    c.ud2()
    fill = c.offset()
    c.mov_rr("x3","x0")
    compare("x2",0,"e","filled")
    c.label("fill")
    c.store_u8("x3",0,"x1")
    step("add","x3",1)
    step("sub","x2",1)
    c.jcc("ne","fill")
    c.label("filled")
    c.ret()
    text, calls = c.finalize()
    need([row["symbol"] for row in calls] == ["word_frame","f0","word_frame"], "runner calls")
    symbols = [{"name":label, "offset":lo, "size":hi-lo, "global":True}
               for label,lo,hi in (("_start",0,stop),("abort",stop,fill),("memset",fill,len(text)))]
    return write_elf_object(text,symbols,calls), text, calls


def layout(finite):
    # Replace only the data region of the pinned static RX/RW linker script.
    original = finite["LINKER_SCRIPT"]
    previous = ("  . = ALIGN(0x10000);\n"
                "  .data : { *(.data .data.*) } :data\n"
                "  .bss : { *(.bss .bss.*) *(COMMON) } :data\n")
    need(original.count(previous) == 1, "finite linker script changed")
    fixed = (f"  . = {BASE};\n"
             "  .data : { LONG(0) } :data\n"
             f"  .bss (NOLOAD) : {{ . += {RESERVED-4}; }} :data\n")
    return original.replace(previous,fixed)


def check_runtime(raw, text, calls, frame, builder):
    table = unpack_from("<Q", raw, 32)[0]
    rx,rw = [unpack_from("<II6Q", raw, table+56*i) for i in range(2)]
    need(rx[3]+rx[6] <= BASE and rw[3] == BASE and rw[5] == 4 and rw[6] >= RESERVED,
         "linked data bounds")
    symbols = builder["addresses"](raw)
    need(set(symbols) == {"_start","abort","memset","word_frame","f0"}, "five public entries")
    entry, pos, _ = symbols["_start"]
    expected = bytearray(text)
    for row in calls:
        offset = row["offset"]
        delta = symbols[row["symbol"]][0] - entry - offset
        need(row["type"] == 283 and row["addend"] == 0 and delta%4 == 0 and
             -(1 << 27) <= delta < (1 << 27) and
             unpack_from("<I",text,offset)[0] == 0x94000000, "startup relocation")
        pack_into("<I",expected,offset,0x94000000 | ((delta >> 2) & 0x3ffffff))
    need(raw[pos:pos+len(text)] == expected, "linked startup differs")

    def extract(blob, name, size, executable=False):
        need(unpack_from("<H",blob,16)[0] == (2 if executable else 1), "object kind")
        _, start, extent = builder["addresses"](blob)[name]
        need(size == extent, "frame extent")
        return blob[start:start+extent]

    manifest = json.loads(frame.manifest)
    relocated = builder["relocated"](raw,frame,manifest,extract)
    return dict(startup_linked_sha256=digest(expected), frame_linked_sha256=digest(relocated),
                startup_calls=len(calls), frame_calls=len(manifest["calls"]))


# Exact protocol rows from the independent HIA interpreter. The old C caller
# appended a separate allocator-counter line. This runner has no allocator.
PAYLOADS = (
    "84033ba910e6ae336a0b4b68b7271a4485ccb09dafd058e709b722dbc1884142",
    "0c75dd05bf8ab02aa4d196d4dfb3a272e93e25b4e16a65743a0adf389539400e",
    "aaf5e1d7f3a7bcdb39de4ef87143270c39152e9372ab199125e6b82287ab6a1c",
    "33b9fe8f330df983e39eb1c0666b244ebad44a5a330257292025ddfab6b69f31",
    "af090283258d602dcb584bb064821145041b5aa9aba3b6cfde3d9abdaacdc873",
    "97c1a657f0a2921b2c0534d504ed304029c0bbc3504a6eaebc23cb9de7015634",
)


def rows(stream, count):
    lines = stream.split("\n")
    need(len(lines) == count+1 and not lines[-1], "complete responses")
    results = []
    for line in lines[:-1]:
        need(16 <= len(line) <= 16400 and len(line) % 2 == 0, "reply length")
        status, data = int(line[:16],16), bytes.fromhex(line[16:])
        need(line == f"{status:016x}"+data.hex() and
             (0 < len(data) == status <= 8192 or (not data and status in (0xffffffff,1 << 32))),
             "status or payload")
        results.append((status,data))
    return results


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--hepta", required=True, type=Path)
    root = parser.parse_args().hepta.resolve(strict=True)
    path = HERE / "emulate_tools.py"
    need(sys.platform == "linux" and sys.flags.isolated and sys.flags.dont_write_bytecode and
         not sys.flags.optimize and not any(k.startswith("HEPTA_") for k in os.environ) and
         not path.is_symlink() and digest(path.read_bytes()) == DRIVER, "reviewed Linux -IB replay")
    old = runpy.run_path(str(path))
    front, native, arm, coff, finite, reader, builder, sources, programs, baseline = old["inventory"](root)
    from hepta.clang_capture import run_bounded
    from hepta.hia_agent_assembly import assemble_program
    from hepta import hia_v9_aarch64 as api
    from hepta.object_symbols import inspect_object_symbols

    program = assemble_program(old["pin"](HERE / "word_frames.hepta", FRAME))
    parameters = dict(target=api.base.TARGET, foreign_buffer_exports=(("word_frame",131072),))
    frame = api.emit_v9_object(program, **parameters)
    need(frame == api.emit_v9_object(program, **parameters), "HIA frame rebuild")
    frame_symbols = inspect_object_symbols(frame.object_bytes, "ELF64", 183)
    need(frame_symbols["defined"] == {"word_frame"} and frame_symbols["undefined"] <= {"abort"},
         "HIA frame imports")
    obj, text, calls = startup()
    need(startup() == (obj,text,calls) and reader["elf_text_relocations"](obj) == (text,calls),
         "startup identity")
    symbols = inspect_object_symbols(obj, "ELF64", 183)
    need(symbols["defined"] == {"_start","abort","memset"} and
         symbols["undefined"] == {"f0","word_frame"}, "startup inventory")
    tools = {"lld":old["locate"]("ld.lld-21","ld.lld"),
             "qemu":old["locate"]("qemu-aarch64","qemu-aarch64-static")}
    ids = {name:digest(path.read_bytes()) for name,path in tools.items()}
    batches = []
    with TemporaryDirectory(prefix="hia-word-frames-") as temp:
        folder = Path(temp).resolve()
        env = {"LANG":"C", "LC_ALL":"C", "TMPDIR":str(folder), "HOME":str(folder)}

        def invoke(key, *args, data=None, expected=0):
            result = run_bounded([str(tools[key]),*args], cwd=folder, env=env, input_text=data,
                                 stdin_limit=2**21, timeout=60, stdout_limit=2**21, stderr_limit=2**17)
            need(result.returncode == expected and not result.stderr and
                 result.raw_stdout == result.stdout.encode("ascii"),
                 (key,expected,result.returncode,result.stderr[:160]))
            return result.stdout

        versions = {name:invoke(name,"--version").splitlines()[0] for name in tools}
        need(versions["qemu"].startswith("qemu-aarch64 version 10.2.1"), "QEMU 10.2.1 required")
        script = layout(finite).encode("ascii")
        materials = {"caller.o":obj, "frame.o":frame.object_bytes, "link.ld":script}
        for filename,material in materials.items():
            (folder/filename).write_bytes(material)

        def link(key, *args):
            need(key == "lld" and args[-3:-1] == ("caller.o","-o"), "existing link recipe")
            return invoke(key,*args[:-2],"frame.o",*args[-2:])

        images = {}
        for name,source in sources.items():
            guest, report = old["link"](folder,name,source,link,reader,builder)
            report.update(check_runtime(guest.read_bytes(),text,calls,frame,builder))
            images[name] = guest,report

        def run(stage, data, status=0):
            guest, summary = images[stage]
            expected = summary["static_elf_sha256"]
            need(digest(guest.read_bytes()) == expected, "guest before")
            output = invoke("qemu",str(guest),data=data,expected=status)
            need(digest(guest.read_bytes()) == expected, "guest after")
            return output

        def batch(stage, requests):
            data = "".join(item.hex()+"\n" for item in requests)
            answer = run(stage,data)
            parsed = rows(answer,len(requests))
            checksum = digest(answer.encode())
            need(checksum == PAYLOADS[len(batches)], (stage,len(requests),checksum))
            batches.append(dict(stage=stage, requests=len(requests), response_sha256=checksum,
                                request_sha256=digest(data.encode())))
            return parsed

        details = old["replay"](batch,front,native,arm,coff,programs,baseline)
        need(len(batches) == 6, "batch inventory")
        invalid = [("odd","a\n",45), ("uppercase","0A\n",45), ("unknown","gg\n",45),
                   ("unfinished","ff",47), ("overlong","0"*131073+"\n",47)]
        for stage in images:
            for label, data, status in invalid:
                need(not run(stage,data,status), (stage,label,"partial frame leaked"))
            need(rows(run(stage,"00"*65536+"\n"),1) == [(1 << 32,b"")], "max frame ABI")
        need(all((folder/name).read_bytes() == value for name,value in materials.items()) and
             all(digest(path.read_bytes()) == ids[name] for name,path in tools.items()),
             "changed tool or linkage input")
    return dict(schema="hepta.experiment.native-word-a64-frames.v1", versions=versions,
                tools_sha256=ids, driver_sha256=DRIVER, frame_source_sha256=FRAME,
                frame_core_sha256=program.sha256, frame_object_sha256=digest(frame.object_bytes),
                startup_object_sha256=digest(obj), startup_text_bytes=len(text),
                linker_script_sha256=digest(script), framing_refusals=2*len(invalid),
                maximum_request_checks=2, batches=batches,
                applications={name:report for name,(_,report) in images.items()},
                c_compiler_invoked=False, c_runtime_linked=False, hosted_startup_encoder=True,
                hosted_hia_object_build=True, emulated_linux_user=True, guest_leaf_execution=False,
                android_loader_tested=False, device_accessed=False, production_selection=False, **details)


if __name__ == "__main__":
    print(json.dumps(main(), sort_keys=True, separators=(",", ":")))
