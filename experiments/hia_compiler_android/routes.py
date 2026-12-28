"""Exercise HIA command selection, Core JSON, assembly v2, codegen and response checks."""
import json
import re
import subprocess

from mobile import Request as R
from pins import AGENT
from produce import PART, PROGRAMS, assemble_program, need, pin

PROFILES = ("flat", "elf", "exec")
COMMANDS = ("verify", "compile", "render-assembly", "assemble", "check-assembly")
REFUSED = 0xffffffff


def frontends(root, q, stage, outputs):
    sample = q.SAMPLE.read_bytes()
    source = (PART / "partition.hepta").read_bytes()
    strict = (root/PROGRAMS["frame"]).read_bytes()
    # A bounded syntax fixture, checked independently before native expansion.
    expanded = source.replace(b"hia-asm.v1", b"hia-asm.v2", 1)
    expanded = re.sub(rb'const\(\) \{"value":([0-9]+)\}', rb'const \1', expanded)
    expanded = b"# HIA graph partitioner\n"+re.sub(rb'block b0\([^\n]*?\)', b'block b0(*)', expanded)
    typed = assemble_program(source).canonical_bytes
    need(expanded != source and assemble_program(expanded).canonical_bytes == typed, "independent v2 Core")
    flat = assemble_program(sample).canonical_bytes
    executable = assemble_program(strict).canonical_bytes

    stage("dispatch", [R("mode-"+cmd, cmd.encode(), route=i) for i, cmd in enumerate(COMMANDS, 1)]
          + [R("capabilities-"+k, b"capabilities", profile=i) for i, k in enumerate(PROFILES)]
          + [R("unknown-command", b"assemble-more", error=REFUSED)])
    stage("json", [R("json-sample", flat), R("json-framer", executable, profile=2),
                   R("json-bad", b"{", error=REFUSED), R("json-schema", b"{}", error=0xfffffffb),
                   R("json-profile", executable, error=0xfffffffb),
                   R("json-partition", typed, profile=2),
                   R("json-capacity", typed, error=0xfffffffd, profile=2, size=128)])
    stage("assembly", [R("expand-v2", expanded, size=128, fill=0xa5),
                       R("preserve-v1", source, size=128, fill=0xa5),
                       R("invalid-utf8", expanded+b"#\xff\n", size=128, error=REFUSED),
                       R("asm-capacity", expanded, size=127, error=0xfffffffd)])
    need(outputs["preserve-v1"] == source, "exact v1 pass-through")
    for name, expected in (("json-sample", flat), ("json-framer", executable),
                           ("json-partition", typed), ("expand-v2", typed)):
        need(assemble_program(outputs[name]).canonical_bytes == expected, "Core-byte equivalence "+name)
    stage("compiler", [R("compile-"+k, outputs[k]) for k in
                       ("json-sample", "json-framer", "json-partition", "expand-v2")])
    for name, expected in (("json-sample", "bytesum"), ("json-framer", "frame"),
                           ("json-partition", "partition"), ("expand-v2", "partition")):
        need(outputs["compile-"+name] == outputs[expected], "native product "+name)
    stage("dispatch", [R("accept-sample", outputs["compile-json-sample"], phase=2, route=1),
                       R("accept-framer", outputs["compile-json-framer"], phase=2, profile=2, route=1),
                       R("accept-partition", outputs["compile-expand-v2"], phase=2, profile=2, route=1),
                       R("refuse-profile", outputs["compile-expand-v2"], phase=2, profile=0, error=REFUSED)])
    stage("dispatch", [R("verified-json", b"verify", phase=1), R("verified-v2", b"check-assembly", phase=1,
                                                                   profile=2)])
    need(outputs["verified-json"] == outputs["verified-v2"] and
         json.loads(outputs["verified-json"])["machine_code_published"] is False, "verified reply")


def compare(work, calls, outputs, env):
    """Use the final generated Agent executable for each accepted CLI operation."""
    sources = {r.key: r.src for _, r in calls}
    listings = []
    for profile in PROFILES:
        path = work/profile
        if not path.exists():
            path.write_bytes(outputs[profile])
        need(pin(path.read_bytes()) == AGENT[profile], "approved profile")
        path.chmod(0o500)

    def check(profile, command, name, expected):
        path = work/profile
        need(pin(path.read_bytes()) == AGENT[profile], "approved Agent input")
        raw = sources[name] if name else b""
        completed = subprocess.run([path, command], input=raw, capture_output=True, env=env, cwd=work, timeout=20)
        diagnostic = (b'{"schema":"hepta.hia.agent-stdio.v1","status":"rejected",'
                      b'"category":"input_or_semantic"}\n')
        need(completed.stderr == (b"" if expected else diagnostic) and
             completed.returncode == (0 if expected else 2) and
             completed.stdout == (outputs[expected] if expected else b"") and
             pin(path.read_bytes()) == AGENT[profile], "native CLI "+profile+" "+command+" "+name)
        listings.append([profile, command, name, expected, completed.returncode, pin(completed.stderr)])

    for name in PROFILES:
        check(name, "capabilities", "", "capabilities-"+name)
    for profile, name in (("flat", "json-sample"), ("exec", "json-framer"), ("exec", "json-partition")):
        check(profile, "render-assembly", name, name)
        check(profile, "compile", name, "compile-"+name)
        check(profile, "verify", name, "verified-json")
    check("exec", "assemble", "expand-v2", "compile-expand-v2")
    check("exec", "check-assembly", "expand-v2", "verified-v2")
    check("exec", "assemble", "preserve-v1", "partition")
    for command, profile, name in (("compile", "flat", "json-bad"), ("compile", "flat", "json-schema"),
                                   ("compile", "flat", "json-profile"), ("assemble", "exec", "invalid-utf8"),
                                   ("assemble", "flat", "expand-v2")):
        check(profile, command, name, "")
    return listings
