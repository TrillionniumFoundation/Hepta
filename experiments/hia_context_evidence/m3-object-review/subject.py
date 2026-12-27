"""Bind only the v97 M3 evidence pair and decode the exact public entry and body."""
from base64 import b64decode
import gzip
from hashlib import sha256
from io import BytesIO
import json
from pathlib import Path
import re
import struct
import subprocess
from tempfile import TemporaryDirectory

from elftools.elf.elffile import ELFFile

SUMMARY = "839d068fac0ffe90e1352237bb600bdda321fd09cc2ea2df1bb501bcfea71bbe"
TRANSCRIPT = "036e441ffd1b2a700139d613637ff5cda31bb13747a4bdd5a36e2c574693c4f2"
COMPRESSED = "47ca047c24c33cca1f8759a0bf14c069ca15890761a2dc849eda96af53860bde"
PINS = {
    "original": (34,832,111,776,
                 "a1f09396eaa341cb447c2af980ea9f33f00ecf1079c098c532452c326774b0f4",
                 "2d3ff024424d5a644542cf1a8f8a2a827d1d5316e86a8a4da01bacb22b67e93f"),
    "revised": (39,776,59,712,
                "9762a259b44cc956d823729782824e7b46246ef6c72b833d1cd89214efad75ee",
                "831a01f52b4732a978c1e2fc7093da50d664ab86ee480fab5d2d78a23894affe"),
}


def need(ok, why):
    if not ok:
        raise ValueError(why)


def digest(data):
    return sha256(data).hexdigest()


def canonical(x):
    return json.dumps(x,sort_keys=True,separators=(",",":")).encode()


def inputs(folder):
    summary = (folder/"summary.json").read_bytes()
    compressed = (folder/"transcript.json.gz").read_bytes()
    need(digest(summary) == SUMMARY and digest(compressed) == COMPRESSED, "unreviewed inputs")
    data = gzip.decompress(compressed)
    s = json.loads(summary)
    need(digest(data) == s["transcript_sha256"] == TRANSCRIPT, "wrong transcript")
    calls = json.loads(data)
    need(len(calls) == s["calls"] == 44 and s["admin"]["route"] == "m3"
         and s["decision"] == "review-only" and s["generated_object_invocations"] == 0,
         "unexpected M3 scope")
    def result(index, tool):
        report = calls[index]["report"]
        need(report["tool"] == tool and report["complete"] is True
             and report["response"]["status"] == "completed", "wrong tool or status")
        return report["response"]["result"]
    def read(index, ref, binary=False):
        row = result(index,"hia_read")
        need(row["artifact"] == ref == calls[index]["request"]["arguments"]["artifact"]
             and row["next_cursor"] is None and row["encoding"] == ("base64" if binary else "utf8"),
             "incomplete artifact")
        content = b64decode(row["content"],validate=True) if binary else row["content"].encode()
        need(digest(content) == ref["sha256"], "artifact mismatch")
        return content if binary else json.loads(content)
    objects = {}
    for name, (i,n,entry,_,pin,_) in PINS.items():
        emitted = result(i,"hia_emit")
        build = read(i+1, emitted["build_receipt"])
        obj = read(i+2, emitted["native_artifact"],True)
        verified = result(i+3,"hia_verify")
        check, = verified["checks"]
        evidence = read(i+4,check["evidence_artifact"])
        stats = s["builds"][name]
        core = digest(canonical(s["programs"][name]))
        need(emitted["candidate"] == verified["candidate"] == build["candidate"]
             and emitted["candidate"]["sha256"] == core == build["core_sha256"] == stats["core_sha256"]
             and emitted["native_artifact"] == build["native_artifact"]
             and emitted["codegen_backend"] == "hia-selfhost"
             and emitted["native_execution_observed"] is False
             and build["signatures"] == {"identity":{"params":["u8"],"returns":["u8"]}},
             "Core or signature")
        need(check["status"] == "proved" and check["claim"] == "encoding_check"
             and evidence["bytes_equal"] and evidence["object_identity_equal"]
             and evidence["actual_sha256"] == evidence["rederived_sha256"] == pin
             and len(obj) == stats["object_bytes"] == n and stats["text_bytes"] == entry+61
             and digest(obj) == build["object_sha256"] == stats["object_sha256"] == pin,
             "incorrect read-back")
        for b in (build,evidence):
            p = b["native_build"]["producer_receipt"]
            need(p["object_sha256"] == p["artifact_sha256"] == pin and p["core_sha256"] == core
                 and p["compiler_wire_sha256"] == stats["compiler_wire_sha256"]
                 and p["target"] == "x86_64-unknown-linux-gnu"
                 and p["status"] == "native_emitted_not_executed", "producer mismatch")
        objects[name] = obj
    return s["programs"], objects


def core(program, x):
    """Tiny independent evaluator shared by integer tests and 8-bit symbolic terms."""
    fn, = program["functions"]
    b, = fn["blocks"]
    need(program["schema"] == "hepta.hia.program.v8" and fn["name"] == "identity"
         and not fn["effects"] and fn["params"] == b["params"] == [{"name":"value","type":"u8"}]
         and fn["returns"] == ["u8"] and fn["entry"] == b["id"] == "entry"
         and b["term"]["op"] == "ret", "Core shape")
    state = {"value":x}
    for op in b["ops"]:
        out, = op["out"]
        need(out["type"] == "u8" and out["name"] not in state, "Core result")
        if op["op"] == "const":
            value = op["attrs"]["value"]
            need(not op["args"] and type(value) is int and 0 <= value <= 255, "Core literal")
        else:
            need(op["op"] == "int.add.wrap" and op["attrs"] == {}, "Core operation")
            a, c = op["args"]
            value = (state[a]+state[c]) & 255
        state[out["name"]] = value
    ret, = b["term"]["values"]
    return state[ret]


def inspect(name, obj):
    _,n,entry,_,pin,text_pin = PINS[name]
    need(type(obj) is bytes and len(obj) == n and digest(obj) == pin, "wrong ET_REL")
    e = ELFFile(BytesIO(obj))
    need(e.little_endian and e.elfclass == 64 and e["e_machine"] == "EM_X86_64"
         and e["e_type"] == "ET_REL" and e.num_segments() == 0
         and [(s.name,s["sh_flags"]) for s in e.iter_sections()] ==
         [("",0),(".text",6),(".symtab",0),(".strtab",0),(".shstrtab",0),
          (".note.GNU-stack",0),(".rela.text",0)], "wrong ELF inventory")
    need(e.get_section(6).num_relocations() == 0 and e.get_section(5).data() == b"",
         "relocations or stack metadata")
    _,local,export = e.get_section(2).iter_symbols()
    need(local["st_info"]["type"] == "STT_SECTION" and local["st_shndx"] == 1
         and export.name == "identity" and export["st_info"]["bind"] == "STB_GLOBAL"
         and export["st_info"]["type"] == "STT_FUNC" and export["st_other"]["visibility"] == "STV_DEFAULT"
         and (export["st_shndx"],export["st_value"],export["st_size"]) == (1,entry,61),
         "wrong identity wrapper")
    text = e.get_section(1).data()
    need(len(text) == entry+61 and digest(text) == text_pin, "wrong code")
    return text,entry


def decode(name, obj):
    """GNU objdump is independent of the HIA emitter. Retain every byte and offset."""
    text,entry = inspect(name,obj)
    with TemporaryDirectory() as work:
        (Path(work)/"subject.o").write_bytes(obj)
        out = subprocess.check_output(["objdump","-dw","-Mintel","subject.o"],cwd=work,
                                      env={"PATH":"/usr/bin:/bin","LC_ALL":"C"},timeout=8,text=True)
    decoded, pos = {}, 0
    for line in out.splitlines():
        if not re.match(r"^\s*[0-9a-f]+:",line):
            continue
        address, data, ins = line.strip().split("\t")
        blob = bytes.fromhex(data)
        need(int(address[:-1],16) == pos and blob and blob == text[pos:pos+len(blob)],
             "decoder coverage")
        fields = ins.split()
        op = fields[0]
        if op == "call":
            need(fields[1] == "0" and blob[:1] == b"\xe8" and len(blob) == 5
                 and pos+5+struct.unpack("<i",blob[1:])[0] == 0, "unexpected CALL")
            operands = ("0",)
        elif op in ("leave","ret"):
            need(len(fields) == 1, "implicit operand")
            operands = ()
        else:
            operands = tuple(" ".join(fields[1:]).replace("QWORD PTR ","").split(","))
        decoded[pos] = (len(blob),op,*operands)
        pos += len(blob)
    need(pos == len(text) and entry in decoded, "incomplete listing")
    return text,entry,decoded
