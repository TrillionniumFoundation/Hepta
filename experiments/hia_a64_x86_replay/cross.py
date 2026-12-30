"""Run pinned x86-64 cross compilers on trusted source, never their ARM64 output."""

import json
import struct

from compiler import checked, digest, need, once

EXECUTABLES = {
    "native": "c2ff7e4603c9ba44e18cd186b90a2ef52b748e2429eb55c3955089ba3bf63eda",
    "cold": "c7d6d207ad689465c1d33e811c1cc4cff9efbaef90092ad18d2d5f76bcd6bea5",
    "compiler": "6f42cd0db991b6333a6b2a963d14a29c198f7d47d6f8f58cbbeeb3bd26265a55",
    "reader": "dd5b72c39b854636113492ab419c823a3fcf25c2c036ef810577f8cbd825b4fe",
}
MANIFESTS = {
    "native/generations": "b713e0275d97b50741d537f44cebec020bc3f2ecf9b59d593e3960e2a7838da9",
    "cold/generations": "3c488bf0e10f44d171abdc0c5414c8343416e438c4775fb227d761beaafec530",
    "self/results": "05d736d9e73bfdad3d42c043cac87c2c98700b4091897228ab60e5b10004ab75",
}


def host_emitter(ws, source):
    # Inverse of hia_wide_direct/generate.py entry(). The compiler itself
    # still gets 3 MiB. Programs emitted by this variant get exactly 1 MiB.
    for before, after in (("31ffbe00005000ba", "31ffbe00003000ba"),
                          ("00200041b9000030", "00200041b9000010")):
        old, new = [str(int.from_bytes(bytes.fromhex(x), "little")).encode() for x in (before, after)]
        source = once(source, old, new)
    checked(source, "1e3aacdba91e17eaa81529dc022e55752aef38cf34879af6fe54348af21c2755", "host emitter")
    (ws.out / "host_emitter.hepta").write_bytes(source)
    image = ws.run("edge18", source)
    ws.install("host_emitter", image, "9c6fddbfb29bcf73d72e38f68dd4e5f440fa40127cd742fe1d37b3e53358d7e1")
    return digest(image)


def verify(ws, source, inputs, elf_text, framed):
    def manifest(key):
        path = ws.root / ("experiments/hia_a64_" + key + ".json")
        return json.loads(checked(path.read_bytes(), MANIFESTS[key], key))

    def observe(name, data, size, witness):
        checked(data, witness, name)
        need(len(data) == size, "unexpected size for " + name)
        (ws.out / name).write_bytes(data)
        return {"sha256": digest(data), "bytes": size}

    report = {"schema": "hia.a64.x86.cross.v1", "host_emitter_sha256": host_emitter(ws, source),
              "x86_64_commands_sha256": EXECUTABLES, "reference_files_sha256": MANIFESTS,
              "arm64_execution": False, "observations": {}}
    sources = {}
    reader = "8afe2a560adc21bc5db72d0829c46e93da4f9afa7fffc5350c4020f280cc2ba5"
    for key, witness in {**inputs, "self/reader": reader}.items():
        path = ws.root / ("experiments/hia_a64_" + key + ".hepta")
        name = key.split("/")[-1]
        data = sources[name] = checked(path.read_bytes(), witness, key)
        flat = ws.run("wide3", data) if name == "reader" else (ws.out / (name + ".flat")).read_bytes()
        exe = ws.run("host_emitter", framed(data, b"selfhost_exec"))
        need(exe[542:] == flat, "framed executable body differs from unmodified source")
        ws.install(name, exe, EXECUTABLES[name])
        ws.run(name, b"invalid", refuse=True)

    for name, magic, support in (("native", b"HIA64BN1", 64), ("cold", b"HIA64CF1", 0)):
        raw = sources[name]
        refs = {r["name"]: r for r in manifest(name + "/generations")[0]["rows"]}
        outputs = {}
        for mode, stage in ((1, "packet"), (2, "text"), (3, "object"), (0, "executable")):
            # Native modes 1..3 stop before the support objects are consumed.
            # Their fixed zero placeholders are refused by the real link mode.
            frame = struct.pack("<8s4Q", magic, mode, support, support, len(raw)) + bytes(2 * support) + raw
            if name == "native" and mode == 0:
                ws.run(name, frame, refuse=True)
                report["native_zero_support_link_refused"] = True
                continue
            result = outputs[stage] = ws.run(name, frame)
            row = refs["generation1" + ("." + stage if mode else "")]
            if name == "cold":
                checked(frame, row["input_sha256"], "cold original request")
            label = name + ".arm64." + stage
            report["observations"][label] = observe(label, result, row["output_bytes"], row["output_sha256"])
        need(elf_text(outputs["object"], 183) == outputs["text"], "AArch64 object and text")
        if name == "cold":
            exe = outputs["executable"]
            need(exe[:7] == b"\x7fELF\x02\x01\x01" and struct.unpack_from("<HH", exe, 16) == (2, 183)
                 and outputs["text"] in exe, "cold AArch64 executable")

    reference = manifest("self/results")
    model, image = reference["programs"]["compiler"], reference["images"]["compiler1"]
    packet = ws.run("reader", sources["compiler"])
    report["observations"]["self.arm64.packet"] = observe(
        "self.arm64.packet", packet, model["packet_bytes"], model["packet_sha256"])
    result = ws.run("compiler", packet)
    report["observations"]["self.arm64.text"] = observe(
        "self.arm64.text", result, image["text_bytes"], image["text_sha256"])
    report["invalid_frames_refused"] = sorted(EXECUTABLES)
    return report
