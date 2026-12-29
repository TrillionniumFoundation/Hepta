# Copyright 2026 TrillionniumFoundation
# SPDX-License-Identifier: Apache-2.0
"""Offline optional opcode help, using the real structural diagnostic and catalog."""
import ctypes
from hashlib import sha256
from pathlib import Path
import runpy
import struct
import subprocess
import sys

HERE = Path(__file__).resolve().parent
SOURCE = "fc65e316e124633893eeb940bd42afe6072e7c5b215ff9bfc643830b252b5746"
IMAGE = "8221d2a9ab76c3e9254666eae8ec8591b481702d556c52dd53bbd4b7a5b52626"
BRIDGE = "9a1f25d5aea3a03a706aad5a71545b3ca13cc48999c85903d833b2489070a673"
OPCODES = "89b65445d62f2b2c1476a8b70bb7dddf432aedba9bc021793c66cdcb5e705a75"
ENTRY = HERE / "bridge.py"
if ENTRY.is_symlink() or sha256(ENTRY.read_bytes()).hexdigest() != BRIDGE:
    raise ValueError("changed bridge")
base = runpy.run_path(str(ENTRY))
wire, digest, route = base["wire"], base["digest"], base["route"]
require, pinned = base["require"], base["pinned"]
FIELDS = {"opcode_help": ("source", "source_sha256"),
          "opcode_repair": ("source", "source_sha256", "choice")}
REASONS = (None, "identical", "dotted suffix", "one substitution", "adjacent transposition",
           "missing letter", "extra letter")
MISSING_MODE = base["EXAMPLE"].replace("int.add.wrap", "int.add")
EXAMPLE = MISSING_MODE.replace("effects()", "effects(trap)")


class Assistant(base["Bridge"]):
    def __init__(self, root, g3):
        pinned(root / "hepta/hia_opcodes.py", OPCODES)
        super().__init__(root, g3)
        from hepta.hia_json_preflight_native import NativeHiaJsonImage
        source = pinned(HERE / "spelling.hepta", SOURCE)
        built = subprocess.run([g3 / "flat", "assemble"], input=source,
                               capture_output=True, check=True, timeout=30, env={})
        require(not built.stderr and digest(built.stdout) == IMAGE, "spelling image differs")
        self.matcher = NativeHiaJsonImage(built.stdout, IMAGE)

    def describe(self):
        profile = super().describe()
        profile["fields"] = dict(profile["fields"], **FIELDS)
        profile["opcode_help"] = dict(
            examples=[route("opcode_help", source=s, source_sha256=digest(s.encode()))
                      for s in (MISSING_MODE, EXAMPLE)],
            usage="Read choices and blocked. Select an exact choice intentionally before opcode_repair.",
            caution="Wrapping and checked arithmetic differ on overflow. No default selection.",
            matcher_sha256=IMAGE)
        return profile

    def match(self, spelling, name):
        lhs, rhs = spelling.encode("ascii"), name.encode("ascii")
        require(1 <= len(lhs) <= 128 and 1 <= len(rhs) <= 128, "opcode length")
        packet = struct.pack("<Q", len(lhs)) + lhs + rhs
        src = ctypes.create_string_buffer(packet)
        out = ctypes.create_string_buffer(32)
        work = ctypes.create_string_buffer(32)
        code = self.matcher._checked_default_entry(src, len(packet), out, 32, work, 32)
        require(src.raw == packet+b"\0" and out.raw == work.raw == bytes(32)
                and 0 <= code < len(REASONS), "invalid spelling image result")
        return code

    def site(self, raw, error):
        # Never infer an edit location from an error message or search for a
        # repeated identifier. A unique instruction in the parser map must
        # also agree with the checker's structural context and original bytes.
        loc, row = error.get("core_location"), error.get("span")
        if (error.get("phase") != "core_verification" or not loc or not row
                or loc.get("kind") != "instruction" or row.get("kind") != "instruction"):
            return None
        rows = []
        parsed = self.asm._parse_assembly_document(raw, locations=rows)
        found = [r for r in rows if r["kind"] == "instruction" and r["path"] == row["path"]]
        require(found == [row], "position is not unique")
        functions = [f for f in parsed["functions"] if f["name"] == loc["function"]]
        require(len(functions) == 1, "function is not unique")
        fn = functions[0]
        blocks = [b for b in fn["blocks"] if b["id"] == loc["block"]]
        require(len(blocks) == 1, "block is not unique")
        block = blocks[0]
        index = loc["operation"]
        ins = block["ops"][index]
        left, right = row["byte_start"], row["byte_end"]
        line = self.span(raw, left, right)["text"]
        token = self.asm._INSTRUCTION.fullmatch(line)
        if token is None:
            return None  # Keep the base shorthand diagnostic and its proposal.
        require(token[2] == ins["op"], "parser opcode mismatch")
        begin = left + len(line[:token.start(2)].encode())
        end = left + len(line[:token.end(2)].encode())
        span = self.span(raw, begin, end)
        require(span["text"] == ins["op"], "opcode readback differs")
        types = {p["name"]: p["type"] for p in block["params"]}
        for operation in block["ops"][:index]:
            types.update((p["name"], p["type"]) for p in operation["out"])
        args = [dict(name=name, type=types.get(name)) for name in ins["args"]]
        return dict(core_schema=parsed["schema"], path=row["path"], function=fn["name"],
                    block=block["id"], operation=index, declared_effects=fn["effects"],
                    inputs=args, outputs=ins["out"], opcode=span)

    def explain(self, raw):
        from hepta.hia_opcodes import OPCODES as known, opcode_catalog
        diagnosis = self.diagnose(raw)
        result = dict(diagnosis=diagnosis, context=None, choices=[], blocked=[],
                      auto_apply=False, equivalence_proved=False)
        if diagnosis["accepted"]:
            return dict(result, status="already_accepted")
        error = diagnosis["diagnostic"]
        site = self.site(raw, error)
        if site is None:
            return dict(result, status="no_explicit_instruction")
        catalog = opcode_catalog(site["core_schema"])
        definitions = {item["name"]: item for item in catalog["instructions"]}
        result.update(context=site, catalog_sha256=catalog["catalog_sha256"],
                      signature_rules=catalog["signature_rules"])
        span = site["opcode"]
        original = span["text"]
        if original in definitions:
            return dict(result, status="known_instruction", definition=definitions[original])
        if original in known:
            return dict(result, status="outside_schema", since=known[original].since)
        if error["code"] != "E_HIA_OPCODE":
            return dict(result, status="other_error")
        matches = []
        for name, spec in sorted(definitions.items()):
            code = self.match(original, name)
            if code == 2 and ("." not in original or name.count(".") != original.count(".")+1):
                continue
            if code > 1:
                matches.append((name, spec, code))
        if not matches or len(matches) > 8:
            return dict(result, status="no_bounded_match", match_count=len(matches))
        for name, spec, code in matches:
            after = self.native(b"P", raw, span["start_byte"], span["end_byte"], name.encode())
            attempt = self.asm.diagnose_assembly(after)
            item = dict(replacement=name, reason=REASONS[code], definition=spec,
                        source_sha256=diagnosis["source_sha256"], revised_sha256=digest(after),
                        span=span, catalog_sha256=catalog["catalog_sha256"])
            if not attempt["accepted"]:
                detail = attempt["diagnostic"]
                result["blocked"].append(dict(item, code=detail["code"], message=detail["message"][:512]))
                continue
            require(attempt["core_schema"] == site["core_schema"], "schema changed")
            result["choices"].append(dict(item, core_sha256=attempt["core_sha256"]))
        return dict(result, status="review_required" if result["choices"] else "no_admissible_candidate")

    def choose(self, raw, choice):
        result = self.explain(raw)
        current = [item for item in result["choices"] if wire(item) == wire(choice)]
        require(len(current) == 1, "absent, altered, blocked or stale choice")
        item = current[0]
        span = item["span"]
        start, end = span["start_byte"], span["end_byte"]
        name = item["replacement"]
        after = self.native(b"P", raw, start, end, name.encode())
        checked = self.asm.assemble_program(after)
        require(digest(after) == item["revised_sha256"] and checked.sha256 == item["core_sha256"],
                "repair failed to reproduce its candidate")
        return dict(source=after.decode(), source_sha256=digest(after), core_sha256=checked.sha256,
                    original_sha256=digest(raw), old=span, new=self.span(after, start, start+len(name)),
                    version=self.asm.declared_assembly_header(after), core_schema=checked.as_dict()["schema"],
                    requires_review=True, equivalence_proved=False, program_executed=False)

    def dispatch(self, request):
        tool = request.get("tool") if type(request) is dict else None
        if type(tool) is not str or tool not in FIELDS:
            return super().dispatch(request)
        require(set(request) == {"tool", "schema", "arguments"} and request["schema"] == base["SCHEMA"],
                "author schema required")
        args = request["arguments"]
        require(type(args) is dict and set(args) == set(FIELDS[tool]), "unexpected argument set")
        raw = base["bounded"](args["source"])
        require(args["source_sha256"] == digest(raw), "stale source")
        return self.explain(raw) if tool == "opcode_help" else self.choose(raw, args["choice"])


def main(argv):
    if len(argv) not in (2, 3) or (len(argv) == 3 and argv[2] != "--describe"):
        raise SystemExit("usage: python3 -IB assist.py HEPTA_ROOT G3_DIR [--describe]")
    app = Assistant(Path(argv[0]).resolve(), Path(argv[1]).resolve())
    if len(argv) == 3:
        sys.stdout.buffer.write(app.respond(wire(route("describe"))) + b"\n")
        return
    size = base["REQUEST_LIMIT"]
    while line := sys.stdin.buffer.readline(size+1):
        sys.stdout.buffer.write(app.respond(line) + b"\n")
        sys.stdout.buffer.flush()
        if len(line) > size:
            return


if __name__ == "__main__":
    main(sys.argv[1:])
