"""Check the HIA formatter against unmodified stdout-only normalize and import-assembly actions."""
from __future__ import annotations

import argparse
from contextlib import ExitStack, redirect_stdout
from hashlib import sha1, sha256
import io
import json
import os
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import time_ordered_gemm as ordered
from time_ordered_gemm import prior, ref, CPU, ns, fixed, sealed, digest, wire, need

SCHEMA = "hepta.hia.pretty-cli.qualification.v1"
SOURCE = "05e6ac5657e40a2b6345444df15b8f70968528c1963b1afda1a4ff4d11fe3c76"
PROGRAM = "4f44148b0fa781607fe8a03d7fdbf139a83e34e07105f3ada21fa29c3d18a76f"
PINS = {"bitmap_gate": "6481edc2a6fe425c0e90b2f3f8171ec609060031",
        "probe_header": "cd4fdb3b80066b8b7898b48ec98d9b1e472175a5",
        "source_fusion": "f8132110fb2cac1ed6de96abce815761db499004",
        "pretty_core": "f1edba9a2813d623ae45ee009bdfd3be436863c3"}
CLI = {"cli.py": "c4889b876ed2af21564d4500ec83e11a74d16a10", "hia_program_tools.py": "c623d7f21f10c2f29e5f7baa376c0e6d79bb05cd"}
CAP = 262144
THRESHOLD = 16384
ACTIONS = ("normalize", "import-assembly")
ARMS = ("original", "no_sort", "python_last", "hia", "context")


def oid(raw):
    return sha1(b"blob "+str(len(raw)).encode()+b"\0"+raw).hexdigest()


def source(name):
    raw = (HERE/(name+".hepta")).read_bytes()
    need(oid(raw) == PINS[name], "pinned program "+name)
    return raw


def identity():
    return dict(schema=SCHEMA, driver=digest(Path(__file__).read_bytes()), compiler=ordered.COMPILER,
                source=SOURCE, program=PROGRAM, cli=CLI, inputs={k: digest(source(k)) for k in PINS},
                source_root=ref.MAIN, threshold=THRESHOLD, cap=CAP, actions=list(ACTIONS), arms=list(ARMS),
                scope="For the precise canonical bytes returned by an immediately preceding full "
                      "admission only. No arbitrary JSON validation, file publishing or service changes.")


def load(root):
    for name, pin in CLI.items():
        need(oid((root/"hepta"/name).read_bytes()) == pin, "hosted CLI "+name)
    need(not any(k.startswith("HEPTA_HIA_") and v for k, v in os.environ.items()), "default host")
    ref.load_main(root)
    from hepta import cli
    from hepta.hia_agent_assembly import assemble_program
    from hepta.hia_program_tools import read_bounded
    need(Path(cli.__file__).resolve() == root/"hepta"/"cli.py", "hosted CLI location")
    return cli, read_bounded, assemble_program


def start(path, work, stack, *, qualify=False):
    raw = fixed(HERE/"pretty_core.hepta", SOURCE, 1 << 16)
    compiler = fixed(path.resolve(strict=True), ordered.COMPILER, 2 << 20)
    image = ordered.invoke(compiler, raw, work)
    need(digest(image) == PROGRAM, "pinned formatter ELF")
    if qualify:
        from hepta.hia_agent_assembly import assemble_program, render_assembly
        normalized = render_assembly(assemble_program(raw)).encode()
        need(ordered.invoke(compiler, normalized, work) == image, "same normalized product")
    fd, name = stack.enter_context(sealed(image))

    def invoke(payload):
        result = subprocess.run([name], input=payload, capture_output=True, pass_fds=(fd,),
                                cwd=work, env={"PATH": ""}, timeout=30)
        need(not result.stderr, "unexpected stderr")
        if result.returncode == 2 and not result.stdout:
            return None
        need(result.returncode == 0 and result.stdout.endswith(b"\n"), "formatter failure")
        return result.stdout
    return invoke


def reference(document, *, sort=True):
    return (json.dumps(document, ensure_ascii=False, sort_keys=sort, indent=2)+"\n").encode()


def admit(host, action, path):
    cli, read_bounded, assemble = host
    raw = read_bounded(path)
    return assemble(raw) if action == "import-assembly" else cli._admit_program_input(raw)


def actual_cli(host, action, path):
    out = io.StringIO()
    with redirect_stdout(out):
        code = host[0]._reference_hia_main([action, str(path)])
    need(code == 0, "CLI source acceptance")
    return out.getvalue().encode()


class Formatter:
    """The cache contains display bytes only. Admission always precedes render."""

    def __init__(self, arm, invoke):
        self.arm = arm
        self.invoke = invoke
        self.last = None
        self.pretty = None

    def render(self, checked):
        canonical = checked.canonical_bytes
        if self.arm == "original":
            return reference(checked.as_dict()), "original"
        cache = self.arm in ("context", "python_last")
        if cache and canonical == self.last:
            return self.pretty, "equal"
        use = self.arm == "hia" or self.arm == "context" and len(canonical) >= THRESHOLD
        output, route = None, "python"
        if use and len(canonical) <= CAP:
            output = self.invoke(canonical)
            route = "capacity" if output is None else "hia"
        if output is None:
            # The verified canonical wire is already sorted, including nested objects.
            output = reference(json.loads(canonical), sort=False)
        if cache:
            self.last, self.pretty = canonical, output
        return output, route


def styles():
    for text in ("", "[]{}:,", "line\n\v\t", "中文", "👩\u200d💻", "\u2028\\\u2029"):
        for n in range(16):
            key = text+"\\"*n+'"'
            yield {key: [0, None, False, [key, [True, {}]], [], {"value": -1}]}
    for n in range(1, 65):
        value = "nested"
        for _ in range(n):
            value = [value]
        yield value
    yield "x"*(CAP-2)


def synthetic(invoke):
    inputs, outputs = sha256(), sha256()
    count = 0
    for value in styles():
        raw = json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":")).encode()
        expected = reference(value)
        if invoke is not None:
            need(invoke(raw) == expected, "string escapes or indentation")
        inputs.update(len(raw).to_bytes(4, "little")+raw)
        outputs.update(expected)
        count += 1
    # This is a renderer for trusted canonical data, not a parser. Only exercise declared guards.
    oversized = [[0]*9000]
    for _ in range(62):
        oversized = [oversized]
    bad = [b"", b'"'+b"x"*(CAP-1)+b'"', b"["*65+b"0"+b"]"*65, wire(oversized)]
    need(len(reference(oversized)) > 1 << 20, "large display")
    if invoke is not None:
        for packet in bad:
            need(invoke(packet) is None, "capacity or depth refusal")
    return dict(accepted=count, inputs=inputs.hexdigest(), outputs=outputs.hexdigest(), refused=len(bad))


def prepare(host, name, work, *, module=None):
    raw = source(name)
    if module is not None:
        first, body = raw.split(b"\n", 1)
        need(first.endswith(b" selfhost_exec"), "fixture module")
        raw = first.rsplit(b" ", 1)[0]+b" "+module.encode()+b"\n"+body
    checked = host[2](raw)
    compact = checked.canonical_bytes
    expected = reference(checked.as_dict())
    need(compact == json.dumps(checked.as_dict(), ensure_ascii=False, sort_keys=True,
                               separators=(",", ":")).encode() and
         reference(json.loads(compact), sort=False) == expected, "sorted canonical invariant")
    data = {"normalize": compact, "import-assembly": raw}
    files = {}
    for action, payload in data.items():
        path = work/((module or name)+"-"+action)
        path.write_bytes(payload)
        files[action] = path
    info = dict(assembly=digest(raw), compact=digest(compact), output=digest(expected),
                source_bytes=len(raw), compact_bytes=len(compact), display_bytes=len(expected))
    return files, expected, info


def qualify(host, work, invoke):
    reports = {}
    for name in PINS:
        files, expected, info = prepare(host, name, work)
        for action, path in files.items():
            need(actual_cli(host, action, path) == expected, "unmodified CLI output")
            checked = admit(host, action, path)
            need(digest(checked.canonical_bytes) == info["compact"], "same core")
            if invoke is not None:
                for arm in ARMS:
                    fmt = Formatter(arm, invoke)
                    out, route = fmt.render(checked)
                    need(out == expected and (arm != "hia" or route == "hia"), "formatter "+arm)
                    again, reused = fmt.render(admit(host, action, path))
                    need(again == expected and (reused == "equal") == (arm in ("context", "python_last")),
                         "last display")
        reports[name] = info
    return reports


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--source-root", type=Path, required=True)
    action = cli.add_mutually_exclusive_group(required=True)
    action.add_argument("--compiler", type=Path)
    action.add_argument("--replay", type=Path)
    opts = cli.parse_args()
    host = load(opts.source_root.resolve(strict=True))
    record = identity()
    with TemporaryDirectory(prefix="pretty-check-") as directory, ExitStack() as stack:
        work = Path(directory)
        invoke = start(opts.compiler, work, stack, qualify=True) if opts.compiler else None
        record["layout"] = synthetic(invoke)
        record["examples"] = qualify(host, work, invoke)
    result = wire(record)+b"\n"
    if opts.replay:
        need(result == opts.replay.read_bytes(), "CLI and generated expectations")
    sys.stdout.buffer.write(result)


if __name__ == "__main__":
    main()
