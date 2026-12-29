# Copyright 2026 TrillionniumFoundation
# SPDX-License-Identifier: Apache-2.0
"""Private line-delimited JSON authoring tools. No Worker, network or file publication."""
import ctypes
from hashlib import sha256
import json
import os
from pathlib import Path
import re
import struct
import subprocess
import sys

SCHEMA = "hepta.experimental.hia.author.v1"
SOURCE = "47ff7782b87f336fd6da9a4c1d7af07a874aeae618e9f5c74270a705b34095ea"
IMAGE = "ac610159f85fa1574c1fc8265719504e75ae3f147f442f0a7749d8620f29d178"
G3 = "c0741c1214d58e4af2bcb2dbb51027585c329ae61f0689162f8a89982cca20f0"
BASE = "a3b05d17d91020620cb13b0b07c62a414d56752e"
PINS = {
    "hepta/cli.py": "b2535ec22d06199d9f2a5009265d922cede8fdc3b9e131f08fe20e00c60934fb",
    "hepta/hia_program.py": "be01d89f00518a23ebd229a6fa906fec9fac00607f4b451b501a37c8b61ede11",
    "hepta/hia_program_tools.py": "ab6b1916832b3a2e5b3e32f39cb2255a9e9d7616b9ef7880e767975aad0377fd",
    "hepta/hia_source_map.py": "a1cb584ada1ca3c77984318a835cd6e333df495f4a2f32c0cc385de5c4752a93",
    "hepta/hia_diagnostics.py": "41a95831631ea04d0fc1708567a6271a3f5a37f8e52cb98eaa1a76a3b3becdee",
    "hepta/hia_json_preflight_native.py": "d5c3cefcaf95d90369bb77f1b96bf0cfde2579831ee9c1224e0d695768e50dff",
    "hepta/hia_agent_assembly.py": "2c7c2a62ec3a118f7118bc586adc6dd53ce38c9a51f7997548a0f887c9b6f2a7",
    "hepta/hia_edit_query.py": "d9f553f7f4fad0f0e1c39bb66bb33068f29c14e5a4e5fc0f49ed73efcb5f938c",
    "hepta/hia_edit_batch.py": "7aedff21b35289f3bed175db833fb13a5947a0c1491a54ab318af1f89732b949",
    "tools/hia_source_locations.py": "58847a084ef70b034833561c87cfe1c31c32624b31fd42dee22d262d7835c126",
}
V1, V2 = "hia-asm.v1", "hia-asm.v2"
LIMIT = 1 << 20
REQUEST_LIMIT = 16 << 20
EXAMPLE = """hia-asm.v2 hepta.hia.program.v9 learn
fn increment(x:u8) -> (u8) effects() entry(start)
block start(*)
  one:u8 = const 1
  answer:u8 = int.add.wrap(x,one)
  ret(answer)
end
"""
SELECT = dict(function="increment", block="start", output="one", fields=["attrs"])
FIELDS = {
    "describe": (),
    "diagnose": ("source",),
    "read": ("source", "source_sha256", "start_byte", "end_byte"),
    "convert": ("source", "source_sha256", "to"),
    "restore": ("source", "source_sha256", "original_sha256", "inverse"),
    "repair": ("source", "source_sha256", "proposal"),
    "edit_query": ("source", "source_sha256", "selections"),
    "edit_apply": ("source", "source_sha256", "ticket", "response"),
}


def digest(data):
    return sha256(data).hexdigest()


def wire(value):
    return json.dumps(value, sort_keys=True, ensure_ascii=False, separators=(",", ":"),
                      allow_nan=False).encode()


def unique(items):
    obj = dict(items)
    if len(obj) != len(items):
        raise ValueError("duplicate JSON field")
    return obj


def decode(raw):
    if type(raw) is not bytes or len(raw) > REQUEST_LIMIT:
        raise ValueError("request byte limit")
    value = json.loads(raw.decode("utf-8"), object_pairs_hook=unique)
    wire(value)  # Reject unpaired surrogates and nonfinite values.
    return value


def pinned(path, expected):
    if not path.is_file() or path.is_symlink():
        raise ValueError("missing " + path.name)
    body = path.read_bytes()
    if digest(body) != expected:
        raise ValueError("changed " + path.name)
    return body


def require(ok, reason):
    if not ok:
        raise ValueError(reason)


def bounded(text):
    require(type(text) is str, "expected UTF-8 text")
    raw = text.encode()
    require(len(raw) <= LIMIT, "source byte limit")
    return raw


def route(tool, **arguments):
    return dict(schema=SCHEMA, tool=tool, arguments=arguments)


class Bridge:
    def __init__(self, root, g3):
        require(sys.flags.isolated and sys.dont_write_bytecode, "run Python with -IB")
        require(not any(name.startswith("HEPTA_") for name in os.environ), "clean HEPTA_ environment required")
        for name, pin in PINS.items():
            pinned(root / name, pin)
        sys.path.insert(0, str(root))
        from hepta.hia_json_preflight_native import NativeHiaJsonImage
        from hepta import hia_agent_assembly as assembly
        self.asm = assembly
        pinned(g3 / "flat", G3)
        raw = pinned(Path(__file__).with_name("author.hepta"), SOURCE)
        built = subprocess.run([g3 / "flat", "assemble"], input=raw, capture_output=True,
                               check=True, timeout=30, env={})
        require(not built.stderr and digest(built.stdout) == IMAGE, "author image differs")
        self.image = NativeHiaJsonImage(built.stdout, IMAGE)

    def native(self, mode, data, start=0, end=0, addition=b""):
        require(type(start) is int and type(end) is int and 0 <= start <= end <= len(data) <= LIMIT,
                "invalid byte range")
        for i in (start, end):
            require(i == len(data) or (data[i] & 192) != 128, "range splits a UTF-8 scalar")
        capacity = {b"L": 48+end-start, b"V": len(data),
                    b"P": len(data)-(end-start)+len(addition)}[mode]
        require(0 < capacity <= LIMIT + (48 if mode == b"L" else 0), "output limit")
        packet = mode + struct.pack("<3Q", len(data), start, end) + data + addition
        source = ctypes.create_string_buffer(packet)
        output = ctypes.create_string_buffer(capacity+16)
        scratch = ctypes.create_string_buffer(48)
        n = self.image._checked_default_entry(source, len(packet), output, capacity, scratch, 32)
        require(0 < n <= capacity and source.raw == packet+b"\0" and
                output[capacity:] == bytes(16) and scratch[32:] == bytes(16), "native author result")
        result = output[:n]
        if mode == b"P":
            require(result == data[:start]+addition+data[end:], "splice differs")
        return result

    def span(self, raw, start, end):
        record = self.native(b"L", raw, start, end)
        a, b, c, x, y, z = struct.unpack_from("<6Q", record)
        require(record[48:] == raw[start:end], "readback differs")
        return dict(start_byte=start, end_byte=end, line=a, column=b, byte_column=c,
                    end_line=x, end_column=y, end_byte_column=z, text=record[48:].decode())

    def describe(self):
        from hepta.cli import HIA_AGENT_ACTIONS
        profile = self.asm.assembly_language_profile()
        key = digest(EXAMPLE.encode())
        return dict(fields=FIELDS, default_actions=list(HIA_AGENT_ACTIONS), versions=[V1, V2],
                    core_schemas=profile["core_schemas"], conveniences=profile["v2_conveniences"],
                    syntax_limits=profile["syntax_limits"], selection=SELECT,
                    batch_selections=[SELECT, dict(function="increment", block="start",
                                                   output="answer", fields=["op"])],
                    examples=[route("diagnose", source=EXAMPLE),
                              route("convert", source=EXAMPLE, source_sha256=key, to=V1),
                              route("edit_query", source=EXAMPLE, source_sha256=key, selections=[SELECT])],
                    edit_response=dict(attrs=dict(value=2)),
                    batch_response=dict(edits=[dict(site=0, changes=dict(attrs=dict(value=3))),
                                               dict(site=1, changes=dict(op="int.sub.wrap"))]),
                    offsets="Zero-based half-open UTF-8 bytes. Lines and both column units start at one.",
                    authority="No submitted program execution, proof, publication or deployment",
                    hepta=BASE, image_sha256=IMAGE)

    def suggestion(self, raw, diagnostic, primary):
        # Only a single explicit, re-admitted spelling may be offered.
        options = []
        if raw.startswith(b"hia-asm.v1 "):
            options.append((9, 10, b"2", "Declare v2 before using its shorthand."))
        if primary:
            start = primary["start_byte"]
            line = primary["text"].encode()
            literal = re.fullmatch(rb"[ \t]*[A-Za-z_]\w*:\w+[ \t]*=[ \t]*const[ \t]+(\+)[0-9]+[ \t]*", line)
            block = re.fullmatch(rb"[ \t]*block[ \t]+\w+\((\*)\)[ \t]*", line)
            if literal:
                options.append((start+literal.start(1), start+literal.end(1), b"",
                                "Remove the leading plus from the decimal literal."))
            if block:
                options.append((start+block.start(1), start+block.end(1), b"",
                                "Only the named entry may copy parameters. This block accepts empty parameters."))
        for a, b, replacement, advice in options:
            candidate = self.native(b"P", raw, a, b, replacement)
            if self.asm.diagnose_assembly(candidate)["accepted"]:
                return advice, dict(span=self.span(raw, a, b), replacement=replacement.decode(),
                                    source_sha256=digest(raw), revised_sha256=digest(candidate))
        if diagnostic["code"] == "E_HIA_SSA":
            return "Give each local value a unique definition. Pass nonlocal values as block arguments.", None
        if diagnostic["code"] == "E_HIA_TYPE":
            return "Check declared result types, operand types and the number of returned values.", None
        return "Review the original diagnostic and the explicit assembly grammar before editing.", None

    def diagnose(self, raw):
        from tools.hia_source_locations import locate_assembly
        result = self.asm.diagnose_assembly(raw)
        result["source_sha256"] = digest(raw)
        result["version"] = self.asm.declared_assembly_header(raw)
        if result["accepted"]:
            return result
        diagnostic = result["diagnostic"]
        primary, related, basis = None, [], "unknown"
        # Preserve the original structured diagnostic. Use supplemental v1
        # ranges only when the existing location owner found a unique site.
        if result["version"] == V1:
            extra = locate_assembly(raw, expected_sha256=digest(raw))
            if extra["status"] == "located":
                def read(row):
                    return self.span(raw, row["start_byte"], row["end_byte"])
                primary = read(extra["primary"])
                related = [read(row) for row in extra["related"]]
                basis = "hia_source_locations"
        original = diagnostic.get("span")
        if primary is None and original is not None:
            primary = self.span(raw, original["byte_start"], original["byte_end"])
            related = [self.span(raw, row["byte_start"], row["byte_end"])
                       for row in diagnostic.get("related", [])[:16]]
            basis = original.get("kind", "parser")
        advice, proposal = self.suggestion(raw, diagnostic, primary)
        return dict(result, primary=primary, related=related, location_basis=basis,
                    advice=advice, proposal=proposal)

    def render(self, program, target):
        require(target in (V1, V2), "unknown requested assembly version")
        raw = self.asm.render_assembly(program).encode()
        if target == V2:
            raw = self.native(b"V", raw)
        checked = self.asm.assemble_program(raw)
        require(self.asm.declared_assembly_header(raw) == target
                and checked.canonical_bytes == program.canonical_bytes, "render changed Core")
        return raw

    def convert(self, raw, target):
        program = self.asm.assemble_program(raw)
        migration = self.asm.canonicalize_assembly(raw, include_provenance=True)
        rendered = self.render(program, target)
        require(migration["core_sha256"] == program.sha256, "different provenance subject")
        # Preserve the changed interval only. Shared prefix and suffix must
        # end on UTF-8 boundaries, even for differing multibyte scalars.
        old, new = raw.decode(), rendered.decode()
        first = 0
        while first < min(len(old), len(new)) and old[first] == new[first]:
            first += 1
        last = 0
        while last < min(len(old), len(new))-first and old[-1-last] == new[-1-last]:
            last += 1
        start = len(new[:first].encode())
        end = len(new[:len(new)-last].encode())
        inverse = dict(schema="hepta.experimental.hia.inverse.v1",
                       start_byte=start, end_byte=end, replacement=old[first:len(old)-last],
                       original_sha256=digest(raw), rendered_sha256=digest(rendered),
                       original_version=self.asm.declared_assembly_header(raw), rendered_version=target,
                       core_sha256=program.sha256)
        require(self.native(b"P", rendered, start, end, inverse["replacement"].encode()) == raw,
                "non-reversible rendering")
        return dict(source=rendered.decode(), source_sha256=digest(rendered), version=target,
                    core_sha256=program.sha256, core_schema=program.as_dict()["schema"],
                    provenance_sha256=digest(wire(migration["normalization_provenance"])),
                    inverse=inverse)

    def restore(self, raw, original_sha256, inverse):
        require(type(inverse) is dict and inverse.get("rendered_sha256") == digest(raw)
                and inverse.get("original_sha256") == original_sha256, "stale inverse")
        original = self.native(b"P", raw, inverse["start_byte"], inverse["end_byte"],
                               bounded(inverse["replacement"]))
        require(digest(original) == original_sha256, "wrong recovered source")
        proof = self.convert(original, inverse["rendered_version"])
        require(proof["source"].encode() == raw and wire(inverse) == wire(proof["inverse"]),
                "noncanonical inverse")
        return dict(source=original.decode(), source_sha256=original_sha256,
                    version=inverse["original_version"], core_sha256=proof["core_sha256"])

    def repair(self, raw, proposal):
        fresh = self.diagnose(raw).get("proposal")
        require(fresh is not None and wire(proposal) == wire(fresh), "stale or altered repair")
        span = fresh["span"]
        after = self.native(b"P", raw, span["start_byte"], span["end_byte"],
                            bounded(fresh["replacement"]))
        require(digest(after) == fresh["revised_sha256"], "different repair bytes")
        checked = self.asm.assemble_program(after)
        return dict(source=after.decode(), source_sha256=digest(after),
                    version=self.asm.declared_assembly_header(after), core_sha256=checked.sha256,
                    requires_review=True, equivalence_proved=False)

    def edit(self, raw, args, *, apply):
        from hepta.hia_edit_query import prepare_edit, apply_edit, render_edit_context
        from hepta.hia_edit_batch import prepare_batch, apply_batch, render_batch_context
        from hepta.hia_program_tools import bounded_json_wire
        selections = args["ticket"]["selections"] if apply else args["selections"]
        require(type(selections) is list and 1 <= len(selections) <= 16, "expected 1..16 sites")
        for site in selections:
            require(type(site) is dict and set(site) == {"function", "block", "output", "fields"},
                    "expected function, block, output and fields")
        program = self.asm.assemble_program(raw)
        single = len(selections) == 1
        query = prepare_edit(program, **selections[0]) if single else prepare_batch(program, selections)
        ticket = dict(selections=selections, source_sha256=digest(raw), core_sha256=program.sha256,
                      query_schema=query["schema"], query_sha256=digest(bounded_json_wire(query, LIMIT)))
        if not apply:
            context = render_edit_context(query) if single else render_batch_context(query)
            return dict(ticket=ticket, context=context, response_shape="fields" if single else "edits")
        require(wire(args["ticket"]) == wire(ticket), "stale or altered edit ticket")
        require(type(args["response"]) is dict, "expected JSON response object")
        commit = apply_edit if single else apply_batch
        revised, receipt = commit(program, query, args["response"])
        check = receipt["edit_query" if single else "edit_batch"]
        require(check["entire_module_reverified"] is True and
                check["query_sha256"] == ticket["query_sha256"], "edit recheck failed")
        target = self.asm.declared_assembly_header(raw)
        after = self.render(revised, target)
        return dict(source=after.decode(), source_sha256=digest(after), version=target,
                    core_sha256=revised.sha256, receipt=receipt, formatting_normalized=True,
                    requires_review=True, equivalence_proved=False)

    def dispatch(self, request):
        require(type(request) is dict and set(request) == {"schema", "tool", "arguments"}
                and request["schema"] == SCHEMA, "expected " + SCHEMA)
        tool, args = request["tool"], request["arguments"]
        require(type(tool) is str and tool in FIELDS, "unknown tool")
        require(type(args) is dict and set(args) == set(FIELDS[tool]), "unexpected argument set")
        if tool == "describe":
            return self.describe()
        raw = bounded(args["source"])
        if tool == "diagnose":
            return self.diagnose(raw)
        require(args["source_sha256"] == digest(raw), "stale source")
        if tool == "read":
            return dict(source_sha256=digest(raw), span=self.span(raw, args["start_byte"], args["end_byte"]))
        if tool == "convert":
            return self.convert(raw, args["to"])
        if tool == "restore":
            return self.restore(raw, args["original_sha256"], args["inverse"])
        if tool == "repair":
            return self.repair(raw, args["proposal"])
        if tool in ("edit_query", "edit_apply"):
            return self.edit(raw, args, apply=tool == "edit_apply")
        raise AssertionError("missing tool")

    def respond(self, line):
        try:
            result = self.dispatch(decode(line))
            return wire(dict(schema=SCHEMA, ok=True, result=result))
        except (ValueError, TypeError, KeyError, IndexError, RecursionError, OverflowError) as error:
            return wire(dict(schema=SCHEMA, ok=False, error=dict(
                code=getattr(error, "code", "E_AUTHOR_REQUEST"), message=str(error)[:2048])))


def main(argv):
    if len(argv) not in (2, 3) or (len(argv) == 3 and argv[2] != "--describe"):
        raise SystemExit("usage: python3 -IB bridge.py HEPTA_ROOT G3_DIR [--describe]")
    app = Bridge(Path(argv[0]).resolve(), Path(argv[1]).resolve())
    if len(argv) == 3:
        sys.stdout.buffer.write(app.respond(wire(route("describe"))) + b"\n")
        return
    while line := sys.stdin.buffer.readline(REQUEST_LIMIT + 1):
        sys.stdout.buffer.write(app.respond(line) + b"\n")
        sys.stdout.buffer.flush()
        if len(line) > REQUEST_LIMIT:
            return  # Never interpret the tail of an oversized request as another request.


if __name__ == "__main__":
    main(sys.argv[1:])
