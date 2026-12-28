"""Check five typed requests, both roles and all 144 adapter-header bytes."""
from hashlib import sha256
import json
from pathlib import Path
import struct
import subprocess
import sys


def check(out):
    def b(name):
        return (out / name).read_bytes()

    def q(number):
        return struct.pack("<Q", number)

    objects = []
    for role, suffix in ((2, "start"), (3, "read")):
        record = b(str(role) + ".reply")
        src = b("src/hia_agent_artifact_capture_" + suffix + ".S")
        native = record[72:]
        if record[:72] != sha256(src).digest() + sha256(native).digest() + q(len(native)):
            raise ValueError("adapter record")
        objects.append(native)
    capture = b("agent_artifact_capture.flat")
    objects.append(b("capture.o"))
    if objects[2][64:64 + len(capture)] != capture:
        raise ValueError("embedded policy")
    publication = b("artifact_publication_policy.flat")
    hashing = b("sha256_stream.flat")
    frames = {
        "2": (b"", q(2)),
        "3": (b"", q(3)),
        "E": (capture, b"HIAEMB01" + q(15) + q(len(capture)) + q(0) + b"component_image" + capture),
        "L": (b("2.reply") + b("3.reply") + objects[2],
              b"HIALNK01" + q(3) + q(6) + q(0) + b"_start" + b"".join(q(len(x)) + x for x in objects)),
        "P": (publication + hashing,
              b"HIAPUB01" + q(len(publication)) + q(len(hashing)) + publication + hashing),
    }
    transcript = []
    def trial(label, packet, code=2, output=b""):
        result = subprocess.run([out/"frame"], input=packet, capture_output=True, timeout=20)
        if (result.returncode, result.stdout, result.stderr) != (code, output, b""):
            raise ValueError((label, result.returncode, len(result.stdout)))
        transcript.append([label, sha256(packet).hexdigest(), code, sha256(output).hexdigest()])
    for tag, (body, expected) in frames.items():
        if b(tag + ".wire") != expected:
            raise ValueError(tag)
        packet = tag.encode() + body
        trial(tag, packet, 0, expected)
        trial(tag+"-short", packet[:-1])
        trial(tag+"-long", packet+b"!")
        trial(tag+"-unknown", b"?"+body)
    packet = b"L" + frames["L"][0]
    for start in (1, 1 + len(b("2.reply"))):
        for pos in range(start, start+72):
            bad = bytearray(packet)
            bad[pos] ^= 1
            trial("header-" + str(pos), bad)
    for start in (73, 2601, 3513):
        for pos in range(start, start+8):
            bad = bytearray(packet)
            bad[pos] ^= 1
            trial("elf-" + str(pos), bad)
    trial("wrong order", b"L" + b("3.reply") + b("2.reply") + objects[2])
    trial("at limit", bytes(1 << 20))
    trial("over limit", bytes((1 << 20)+1), 3)
    return dict(valid=len(frames), refused=len(transcript)-len(frames),
                digest=sha256(json.dumps(transcript, separators=(",", ":")).encode()).hexdigest())


if __name__ == "__main__":
    print(json.dumps(check(Path(sys.argv[1]).resolve(strict=True)), sort_keys=True))
