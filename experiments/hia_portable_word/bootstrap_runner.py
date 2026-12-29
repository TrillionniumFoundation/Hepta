# Copyright 2026 TrillionniumFoundation
# SPDX-License-Identifier: Apache-2.0
"""Host glue for fixed Linux AArch64 bootstrap and word-tool images under QEMU."""
from hashlib import sha256
import json
from struct import pack_into, unpack_from
import subprocess

from hepta.clang_capture import run_bounded
from hepta.hia_agent_assembly import assemble_program
from hepta.hia_machine_aarch64_direct import A64Code
from hepta.hia_machine_aarch64_elf import write_elf_object
from hepta import hia_v9_aarch64 as api
from hepta.object_symbols import inspect_object_symbols

LIMIT = 1 << 20
BASE = 0x500000
RESERVED = 3 * LIMIT
WRITER_OUT = 590856
TRIPLE = ("reader", "compiler", "writer")


def need(ok, message):
    if not ok:
        raise AssertionError(message)


def digest(raw):
    return sha256(raw).hexdigest()


def startup(writer):
    """A single binary request per process. No dynamic allocation or C caller."""
    c = A64Code()
    imm = c.mov_imm

    def service(number):
        need(number in (63, 64, 93), "startup syscalls")
        imm("x8", number)
        c._word(0xd4000001)

    def compare(reg, value, condition, target):
        imm("x13", value)
        c.cmp(reg, "x13")
        c.jcc(condition, target)

    # Sources and packets are pinned below this exclusive limit. Continue
    # reading short chunks until EOF. No command or filename is read.
    imm("x9", 0)
    c.label("read")
    imm("x0", 0)
    imm("x1", BASE)
    c.add("x1", "x9")
    imm("x2", LIMIT)
    c.sub("x2", "x9")
    service(63)
    c.cmp("x0", "x2")
    c.jcc("a", "bad_read")
    compare("x0", 0, "e", "complete")
    c.add("x9", "x0")
    compare("x9", LIMIT, "ae", "bad_read")
    c.jmp("read")

    c.label("complete")
    imm("x0", BASE)
    c.mov_rr("x1", "x9")
    imm("x2", BASE+LIMIT)
    imm("x3", WRITER_OUT if writer else LIMIT)
    imm("x4", BASE+2*LIMIT)
    imm("x5", 8 if writer else LIMIT)
    c.call("f0")
    compare("x0", 0xfffffffd if writer else 0xffffffff, "e", "denied")
    if writer:
        compare("x0", 0, "ne", "bad_reply")
        imm("x10", BASE+2*LIMIT)
        c.load("x2", "x10")
        compare("x2", 8, "be", "bad_reply")
        compare("x2", WRITER_OUT, "a", "bad_reply")
    else:
        compare("x0", 0, "e", "bad_reply")
        compare("x0", LIMIT, "a", "bad_reply")
        c.mov_rr("x2", "x0")
    imm("x1", BASE+LIMIT)
    c.label("write")
    imm("x0", 1)
    service(64)
    compare("x0", 0, "e", "bad_write")
    c.cmp("x0", "x2")
    c.jcc("a", "bad_write")
    c.add("x1", "x0")
    c.sub("x2", "x0")
    c.jcc("ne", "write")
    for label, value in (("ok", 0), ("denied", 62 if writer else 61),
                         ("bad_read", 43), ("bad_write", 41), ("bad_reply", 44)):
        c.label(label)
        imm("x0", value)
        service(93)
        c.ud2()
    stop = c.offset()
    imm("x0", 134)
    service(93)
    c.ud2()
    text, calls = c.finalize()
    need([r["symbol"] for r in calls] == ["f0"], "bootstrap imports")
    symbols = [{"name": "_start", "offset": 0, "size": stop, "global": True},
               {"name": "abort", "offset": stop, "size": len(text)-stop, "global": True}]
    return write_elf_object(text, symbols, calls), text, calls


def seed(name, original):
    """Use the old three sources and maintained Linux object producers for G0."""
    need(name in TRIPLE, "seed role")
    program = assemble_program(original)
    cfg = dict(target=api.base.TARGET, foreign_buffer_exports=(("f0", LIMIT),))
    if name == "writer":
        direct = api.base.emit_program_aarch64_direct
        image = direct(program, **cfg)
        need(image == direct(program, **cfg) and image.exports == ("f0", "f2", "f3"),
             "old writer seed")
        # The same v8 relocation audit as hia_compiler_android/produce.py.
        emitter = api.base._Emitter(program.as_dict(), program.scalar_entrypoints,
                                    image.foreign_buffer_exports)
        need(emitter.render() == (image.text_bytes, image.object_bytes), "v8 seed replay")
        imports = inspect_object_symbols(image.object_bytes, "ELF64", 183)["undefined"]
        record = dict(symbols=emitter.symbols, calls=emitter.c.finalize()[1], imports=sorted(imports),
                      core_sha256=program.sha256, target=image.target)
    else:
        image = api.emit_v9_object(program, **cfg)
        need(image == api.emit_v9_object(program, **cfg), "old v9 seed")
        record = json.loads(image.manifest)
    need(record["core_sha256"] == program.sha256 and record["target"] == api.base.TARGET and
         set(record["imports"]) <= {"abort"}, "closed hosted seed")
    return image, record


def check_single(raw, table, entry, caller, public):
    _, text, calls = caller
    need(set(table) == public | {"_start", "abort"} and table["_start"][0] == entry,
         "entry and public surface")
    ph = unpack_from("<Q", raw, 32)[0]
    rx, rw = [unpack_from("<II6Q", raw, ph+i*56) for i in (0, 1)]
    need(rx[3]+rx[6] <= BASE and rw[3] == BASE and rw[5] == 4 and rw[6] >= RESERVED,
         "bootstrap data region")
    address, start, length = table["_start"]
    need(table["abort"][:2] == (address+length, start+length), "abort adjacency")
    expected = bytearray(text)
    for row in calls:
        off = row["offset"]
        delta = table[row["symbol"]][0]-address-off
        need(row["type"] == 283 and row["addend"] == 0 and delta % 4 == 0 and
             -(1 << 27) <= delta < (1 << 27) and
             unpack_from("<I", text, off)[0] == 0x94000000, "entry relocation")
        pack_into("<I", expected, off, 0x94000000 | ((delta >> 2) & 0x3ffffff))
    need(raw[start:start+len(text)] == expected, "linked startup")
    return dict(startup_linked_sha256=digest(expected))


def anchored(raw, builder, image, record):
    """Replay every CALL26 through each exported anchor in a hosted seed."""
    def extract(blob, name, size, executable=False):
        need(unpack_from("<H", blob, 16)[0] == (2 if executable else 1), "seed ELF kind")
        _, start, extent = builder["addresses"](blob)[name]
        need(extent == size, "seed export size")
        return blob[start:start+size]

    complete = []
    for row in record["symbols"]:
        if row["global"]:
            symbols = [dict(s, **{"global": s is row}) for s in record["symbols"]]
            complete.append(builder["relocated"](raw, image, dict(record, symbols=symbols), extract))
    need(complete and all(text == complete[0] for text in complete), "linked seed displacements")
    return complete[0]


class Replay:
    def __init__(self, folder, old, frames, finite, reader, builder, codec):
        self.folder = folder
        self.old, self.frames, self.builder = old, frames, builder
        self.read = reader["elf_text_relocations"]
        self.env = {"LANG": "C", "LC_ALL": "C", "HOME": str(folder), "TMPDIR": str(folder)}
        self.tools = {"lld": old["locate"]("ld.lld-21", "ld.lld"),
                      "qemu": old["locate"]("qemu-aarch64", "qemu-aarch64-static")}
        self.ids = {k: digest(p.read_bytes()) for k, p in self.tools.items()}
        self.versions = {k: self.tool(k, "--version").splitlines()[0] for k in self.tools}
        need(self.versions["qemu"].startswith("qemu-aarch64 version 10.2.1"), "QEMU 10.2.1")
        self.materials = {}
        self.executions = []
        self.images = {}
        self.callers = {"binary": startup(False), "writer": startup(True), "framed": frames["startup"]()}
        script = frames["layout"](finite)
        old_extent = str(frames["RESERVED"]-4)
        need(frames["BASE"] == BASE and script.count(old_extent) == 1, "data layout")
        self.save("framed.ld", script.encode("ascii"))
        self.save("binary.ld", script.replace(old_extent, str(RESERVED-4)).encode("ascii"))
        for role, (obj, text, calls) in self.callers.items():
            fresh = frames["startup"]() if role == "framed" else startup(role == "writer")
            need(fresh == (obj, text, calls) and self.read(obj) == (text, calls), "startup identity")
            self.save(role+".o", obj)
        # The frame codec has a different signature from the three-buffer
        # private Core entry. Its existing hosted build stays visible.
        program = assemble_program(codec)
        cfg = dict(target=api.base.TARGET, foreign_buffer_exports=(("word_frame", 131072),))
        self.frame = api.emit_v9_object(program, **cfg)
        symbols = inspect_object_symbols(self.frame.object_bytes, "ELF64", 183)
        need(self.frame == api.emit_v9_object(program, **cfg) and
             symbols["defined"] == {"word_frame"} and symbols["undefined"] <= {"abort"},
             "hosted frame codec")
        self.save("codec.o", self.frame.object_bytes)

    def tool(self, key, *args, data=None, expected=0):
        result = run_bounded([str(self.tools[key]), *args], cwd=self.folder, env=self.env,
                             input_text=data, stdin_limit=2**21, timeout=60,
                             stdout_limit=2**21, stderr_limit=2**17)
        need(result.returncode == expected and not result.stderr and
             result.raw_stdout == result.stdout.encode("ascii"),
             (key, expected, result.returncode, result.stderr[:180]))
        return result.stdout

    def save(self, name, data):
        path = self.folder / name
        need(not path.exists() and name not in self.materials, "no replacement")
        with path.open("xb") as stream:
            stream.write(data)
        self.materials[name] = digest(data)

    def link(self, stage, name, obj, hosted=None):
        mode = ("writer" if name == "writer" else "binary") if name in TRIPLE else "framed"
        key = stage+"-"+name
        need(key not in self.images and (stage == "g0") == bool(hosted), "seed separation")
        direct, fixups = self.read(obj)
        public = {"f0", "f2", "f3"} if hosted and name == "writer" else {"f0"}
        inv = inspect_object_symbols(obj, "ELF64", 183)
        need(inv["defined"] == public, (key, "unexpected exports"))
        if hosted:
            image, record = hosted
            need(image.object_bytes == obj and image.text_bytes == direct and
                 inv["undefined"] == set(record["imports"]) and
                 sorted(fixups, key=lambda x: x["offset"]) ==
                 sorted(record["calls"], key=lambda x: x["offset"]), "seed ELF identity")
        else:
            need(not inv["undefined"] and not fixups, "closed guest ELF")
        self.save(key+".o", obj)
        guest = self.folder / (key+".elf")
        script = "framed.ld" if mode == "framed" else "binary.ld"
        extra = ["codec.o"] if mode == "framed" else []
        self.tool("lld", "-m", "aarch64linux", "-static", "-z", "noexecstack", "-z",
                  "max-page-size=65536", "-T", script, key+".o", mode+".o", *extra, "-o", guest.name)
        raw = guest.read_bytes()
        entry = self.old["static_elf"](raw)
        table = self.builder["addresses"](raw)
        need(table["_start"][0] == entry, "entry identity")
        caller = self.callers[mode]
        if mode == "framed":
            anchors = self.frames["check_runtime"](raw, caller[1], caller[2], self.frame, self.builder)
        else:
            anchors = check_single(raw, table, entry, caller, public)
        if hosted:
            linked = anchored(raw, self.builder, image, record)
        else:
            _, off, size = table["f0"]
            linked = raw[off:off+size]
            need(linked == direct, (key, "linked private text differs"))
        row = dict(object_sha256=digest(obj), text_sha256=digest(direct), text_bytes=len(direct),
                   call26_sites=len(fixups), linked_text_sha256=digest(linked), caller=mode,
                   public=sorted(public), static_elf_sha256=digest(raw), static_elf_bytes=len(raw),
                   **anchors)
        self.images[key] = row
        return key

    def execute(self, key, data, expected=0):
        row = self.images[key]
        path = self.folder / (key+".elf")
        need(digest(path.read_bytes()) == row["static_elf_sha256"], "guest before")
        if row["caller"] == "framed":
            answer = self.tool("qemu", str(path), data=data.decode("ascii"), expected=expected).encode("ascii")
        else:
            # run_bounded accepts text only. Binary guests have a single
            # statically bounded write loop and fixed, preverified inputs.
            need(type(data) is bytes and len(data) < LIMIT, "binary input extent")
            run = subprocess.run([str(self.tools["qemu"]), str(path)], cwd=self.folder, env=self.env,
                                 input=data, capture_output=True, timeout=60)
            need(run.returncode == expected and not run.stderr and len(run.stdout) <= LIMIT,
                 (key, expected, run.returncode, run.stderr[:180]))
            answer = run.stdout
        need(digest(path.read_bytes()) == row["static_elf_sha256"] and
             (not expected or not answer), (key, "unexpected output or guest change"))
        self.executions.append(dict(image=key, request_sha256=digest(data), request_bytes=len(data),
                                    status=expected, reply_sha256=digest(answer), reply_bytes=len(answer)))
        return answer

    def finish(self):
        need(all(digest((self.folder / n).read_bytes()) == h for n, h in self.materials.items()) and
             all(digest(p.read_bytes()) == self.ids[k] for k, p in self.tools.items()) and
             all(digest((self.folder / (k+".elf")).read_bytes()) == row["static_elf_sha256"]
                 for k, row in self.images.items()), "changed link input, guest or host tool")
        return dict(versions=self.versions, tools_sha256=self.ids, materials=self.materials,
                    images=self.images, executions=self.executions)
