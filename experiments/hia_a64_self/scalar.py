"""Feed Android-produced packet, lowering, encoding and object tools to the original observer."""
from struct import pack, unpack_from
import subprocess

from hepta.hia_android_arm64_scalar import emit_android_arm64_scalar_object
from hepta.hia_arm64_scalar_lowering_native import scalar_lowering_packet
from hepta.hia_program import verify_program
from hepta.hia_program_runtime import execute_program

from device import Case
from link import prior
from packet import need, pin

REFUSAL = 0xfffffffd
WORDS = ("arm64_encoding", "arm64_scalar_packet", "arm64_scalar_lowering", "arm64_object_container")


def complete(key, src, cap, data, refused=False):
    if refused:
        return Case(key, src, b"\xa5"*cap+b"\x5a"*8, rc=REFUSAL, cap=cap, area=8, fill=90, full=True)
    return Case(key, src, data+b"\xa5"*(cap-len(data))+pack("<Q", len(data)),
                rc=0, cap=cap, area=8, fill=90, full=True)


def encode(batch, encoder, expected):
    """The third fixture uses all scalar commands. Its actual command
    responses are concatenated on the host and fed into the object owner."""
    commands = []
    position = 0

    def emit(tag, n, d=0, a=0, b=0, imm=0, bits=0):
        nonlocal position
        wire = pack("<8s7Q", b"HIAA6401", tag, d, a, b, imm, bits, 0)
        raw = expected[position:position+n]
        need(len(raw) == n, "command length")
        commands.append(complete(f"fragment-{len(commands)}", wire, 40, pack("<Q", n)+raw))
        position += n

    emit(1, 12, imm=64)
    emit(2, 4, 9, 0)
    emit(4, 8, 9, bits=8)
    emit(6, 8, a=9, imm=8)
    for i, (constant, op) in enumerate(((255, 7), (3, 9), (1, 8))):
        offset = 16+16*i
        emit(3, 4, 9, imm=constant)
        emit(4, 8, 9, bits=8)
        emit(6, 8, a=9, imm=offset)
        emit(5, 8, 9, imm=offset-8)
        emit(5, 8, 10, imm=offset)
        emit(op, 4, 9, 9, 10)
        emit(4, 8, 9, bits=8)
        emit(6, 8, a=9, imm=offset+8)
    emit(5, 8, 0, imm=56)
    emit(4, 8, 0, bits=8)
    emit(10, 12)
    need(position == len(expected), "complete command cover")
    negative = [complete(f"invalid-{i}", pack("<8s7Q", b"HIAA6401", *args), 40, b"", True)
                for i, args in enumerate(((0, 0, 0, 0, 0, 0, 0), (2, 18, 0, 0, 0, 0, 0),
                                          (3, 9, 0, 0, 0, 0, 1), (6, 0, 9, 0, 561, 0, 0)))]
    outputs = batch(encoder, commands+negative)
    fragments = [outputs[c.name] for c in commands]
    text = b"".join(out[8:8+unpack_from("<Q", out)[0]] for out in fragments)
    need(text == expected, "full scalar instruction stream")
    return text


def run(root, tmp, tools, q, batch, images):
    folder = tmp/"scalar"
    folder.mkdir(mode=0o700)
    workload = q.fixtures()
    need(len(workload) == 11 and sum(len(x["cases"]) for x in workload) == 868, "frozen corpus")
    packets, refs = [], {}
    for f in workload:
        name = f["name"]
        wire = q.canonical(f["document"])
        checked = verify_program(wire)
        for case in f["cases"]:
            result = execute_program(checked, name, case["arguments"], max_steps=128)
            need(result["status"] == "returned" and result["values"] == [case["expected"]], "Core reference")
        fun, = checked.as_dict()["functions"]
        record = scalar_lowering_packet(fun, fun["blocks"][0])
        packets.append(Case(name, wire, record))
        refs[name] = emit_android_arm64_scalar_object(checked)
    wire = batch(images["arm64_scalar_packet"], packets+[
        Case("invalid-json", b"{", rc=0xffffffff), Case("invalid-shape", b"{}", rc=0xfffffffb)])
    lower = [complete(k, wire[k], 2480, pack("<QQ", len(im.text_bytes), im.frame_bytes)+im.text_bytes)
             for k, im in refs.items()]
    lower.append(complete("bad-lowering", b"\0"*192, 2480, b"", True))
    generated = batch(images["arm64_scalar_lowering"], lower)
    name = "hia_portable_u8_subtracted"
    chunks = encode(batch, images["arm64_encoding"], refs[name].text_bytes)
    inputs = []
    texts = []
    for key, im in refs.items():
        src = generated[key]
        text = src[16:16+unpack_from("<Q", src)[0]]
        need(text == im.text_bytes, "lowered "+key)
        if key == name:
            need(text == chunks, "two device paths to scalar text")
            text = chunks
        texts.append(text)
        req = pack("<8s7Q", b"HIAA64O1", 1, len(key), len(text), 0, 0, 0, 0)+key.encode()+text
        inputs.append(complete(key, req, 4104, pack("<Q", len(im.object_bytes))+im.object_bytes))
    inputs.append(complete("bad-container", b"\0"*64, 4104, b"", True))
    objects = batch(images["arm64_object_container"], inputs)
    object_files = []
    for key, im in refs.items():
        raw = objects[key]
        data = raw[8:8+unpack_from("<Q", raw)[0]]
        need(data == im.object_bytes and q.elf_function(data, key, len(im.text_bytes)) == im.text_bytes,
             "complete scalar object "+key)
        (folder/(key+".o")).write_bytes(data)
        object_files.append(key+".o")
    (folder/"fixture.inc").write_text(q._fixture_include(workload, texts))
    (folder/"observer.c").write_bytes((root/"tools/android_arm64_scalar_observer.c").read_bytes())
    for dest in prior.COPIES:
        (folder/dest).write_bytes((tmp/dest).read_bytes())
    commands = [["clang", *prior.CFLAGS, "-c", "observer.c", "-o", "observer.o"],
                ["linker", *prior.FLAGS, "observer.o", "../start.o", *object_files, "-o", "native"]]
    for name, *args in commands:
        subprocess.run([tools[name]["invocation_path"], *args], cwd=folder, check=True, timeout=45)
    exe = folder/"native"
    elf = exe.read_bytes()
    for k, im in refs.items():
        need(q.elf_function(elf, k, len(im.text_bytes), executable=True) == im.text_bytes, "linked scalar "+k)
    summary = dict(key="scalar", text_sha256=pin(b"".join(texts)), executable_sha256=pin(elf),
                   files={p.name:pin(p.read_bytes()) for p in folder.iterdir()}, commands=commands)
    batch((exe, b"".join(texts), summary), [],
          scalar_check=lambda data: q.validate_android_observer(data, workload, texts))
    need(all(pin((folder/k).read_bytes()) == v for k, v in summary["files"].items()), "scalar custody")
    return summary
