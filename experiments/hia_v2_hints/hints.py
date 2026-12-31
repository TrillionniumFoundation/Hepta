"""Preview one source edit using the hosted HIA frontend. No write or run mode."""
from __future__ import annotations

import argparse
from hashlib import sha256
import json
import os
from pathlib import Path
import re
import sys

if __package__ in (None, ""):
    sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from hepta import hia_agent_assembly as asm


def digest(data):
    return sha256(data).hexdigest()


def _range(raw, start, end):
    """Dual column conventions for an exact single-line token or insertion."""
    if not 0 <= start <= end <= len(raw) or b"\n" in raw[start:end]:
        raise ValueError("invalid edit span")
    base = raw.rfind(b"\n", 0, start) + 1
    return {"line": raw.count(b"\n", 0, start) + 1,
            "column": len(raw[base:start].decode()) + 1,
            "end_column": len(raw[base:end].decode()) + 1,
            "byte_column": start - base + 1, "end_byte_column": end - base + 1,
            "byte_start": start, "byte_end": end}


def _hint(raw, rule, advice, start, end, change=None):
    return {"rule": rule, "advice": advice, "target": _range(raw, start, end)}, change


def _reference_block(document, function, block):
    if document is not None:
        for fn in document["functions"]:
            if fn["name"] == function:
                return next((b for b in fn["blocks"] if b["id"] == block), None)
    return None


def _syntax(raw, error, v2, reference):
    """Recognize a narrow spelling at the checker's actual refusal line."""
    number = error.get("line")
    lines = raw.split(b"\n")
    if not number or not 1 <= number <= len(lines):
        return None

    def code(row):
        line = row.removesuffix(b"\r").decode().strip(" \t")
        return asm._without_comment(line) if v2 else line

    row = lines[number - 1]
    body = code(row)
    offset = sum(len(x) + 1 for x in lines[:number - 1]) + len(row) - len(row.lstrip(b" \t"))

    def local(rule, advice, begin, finish, change=None):
        return _hint(raw, rule, advice, offset + len(body[:begin].encode()),
                     offset + len(body[:finish].encode()), change)

    def enclosing():
        block = None
        for prev in reversed(lines[:number - 1]):
            text = code(prev)
            if text == "end":
                break
            if block is None and (found := asm._BLOCK.fullmatch(text)):
                block = found[1]
            if fn := asm._FUNCTION.fullmatch(text):
                return fn, block
        return None, None

    if body.endswith(";"):
        return local("separator", "每条指令单独占一行，行末无需分号。",
                     len(body) - 1, len(body), "")
    if re.fullmatch(r"return\([^()]*\)", body):
        return local("return", "返回值放在 ret 的圆括号里。", 0, 6, "ret")

    if m := asm._BLOCK.fullmatch(body):
        if m[2].strip() == "*":
            pos = body.index("*", m.start(2))
            fn, _ = enclosing()
            if fn and fn[5] != m[1]:
                saved = _reference_block(reference, fn[1], m[1])
                if saved:
                    explicit = ",".join(p["name"] + ":" + p["type"] for p in saved["params"])
                    return local("reference_params", "使用参考程序同一函数和块的显式参数列表。",
                                 pos, pos + 1, explicit)
                return local("entry_only", "只有 entry 指定的块能复制形参，其余块需明确写出参数。",
                             pos, pos + 1)
            if fn and not v2 and m[1] == fn[5]:
                return local("v1_entry", "v1 入口块写出完整形参列表，保留现有版本。",
                             pos, pos + 1, fn[2])

    lhs, sep, rhs = body.partition("=")
    if sep:
        right = rhs.lstrip()
        start = len(body) - len(right)
        name = lhs.rstrip()
        if name != "_" and re.fullmatch(asm._NAME, name):
            fn, block = enclosing()
            saved = _reference_block(reference, fn[1], block) if fn else None
            if saved:
                outputs = [p for op in saved["ops"] for p in op["out"] if p["name"] == name]
                if len(outputs) == 1:
                    return local("reference_type", "核对参考程序中同一块同名结果的声明类型。",
                                 len(name), len(name), ":" + outputs[0]["type"])
            return local("explicit_type", "结果需要 name:type 声明。请先确认类型和溢出语义。",
                         0, len(name))
        if v2 and (m := re.fullmatch(r"const\s+([+-]?[0-9]+|True|False|Null)", right)):
            token = m[1]
            if token.isalpha():
                change = token.lower()
            else:
                digits = token.lstrip("+-").lstrip("0") or "0"
                change = ("-" if token.startswith("-") and digits != "0" else "") + digits
            if change != token:
                return local("literal", "使用小写字面量和规范十进制拼法，不改变声明类型。",
                             start + m.start(1), start + m.end(1), change)
        if not v2:
            if m := asm._SHORT_CONST.fullmatch(body):
                return local("v1_const", "v1 的常量值写入属性对象。", start, len(body),
                             'const() {"value":' + m[2] + '}')
            if m := asm._SHORT_CALL.fullmatch(body):
                return local("v1_call", "v1 把被调函数名放在 function 属性。", start, len(body),
                             'call(' + m[3] + ') {"function":"' + m[2] + '"}')

    if number == len(lines) and not raw.endswith(b"\r"):
        last = next((p for line in reversed(lines) if (p := code(line))), "")
        if any(p.fullmatch(last) for p in (asm._RETURN, asm._JUMP, asm._BRANCH, asm._TRAP)):
            previous = raw.rfind(b"\n")
            nl = "\r\n" if previous > 0 and raw[previous - 1] == 13 else "\n"
            addition = "end" + nl if raw.endswith(b"\n") else nl + "end"
            return _hint(raw, "end", "终结指令之后仍需独立的 end 行。",
                         len(raw), len(raw), addition)
    return None


def _arguments(raw, span, saved):
    """Restore one empty argument list for a structurally matching edge."""
    start = span["byte_start"]
    text = raw[start:span["byte_end"]].decode()
    term = saved["term"]
    if term["op"] == "jump" and (m := asm._JUMP.fullmatch(text)):
        edges = [(2, term)]
    elif term["op"] == "branch" and (m := asm._BRANCH.fullmatch(text)):
        edges = [(3, term["then"]), (5, term["else"])]
    else:
        return None
    missing = [(pos, edge) for pos, edge in edges if m[pos] == ""
               and edge["target"] == m[pos - 1] and edge["args"]]
    if len(missing) == 1:
        pos, edge = missing[0]
        at = start + len(text[:m.start(pos)].encode())
        return _hint(raw, "reference_arguments", "恢复参考程序同一条跳转边上的实参。",
                     at, at, ",".join(edge["args"]))
    return None


def _core(raw, error, reference_nodes, reference):
    """A failed Core is not a VerifiedProgram. Use parser nodes only as spelling evidence."""
    span = error.get("span") or {}
    path = span.get("path")
    supported = {"E_HIA_SSA", "E_HIA_TYPE", "E_HIA_CALL", "E_HIA_CFG", "E_HIA_NAME"}
    if not path or error["code"] not in supported:
        return None
    nodes = []
    asm._parse_assembly_document(raw, locations=nodes)
    group = [n for n in nodes if n["path"] == path or n["path"].startswith(path + "/")]

    def token(node, rule, advice, change=None):
        return _hint(raw, rule, advice, node["byte_start"], node["byte_end"], change)

    if reference_nodes is not None:
        if error["code"] == "E_HIA_CFG" and span["kind"] == "terminator":
            saved = _reference_block(reference, span["function"], span["block"])
            if saved and (proposal := _arguments(raw, span, saved)):
                return proposal
        if error["code"] == "E_HIA_TYPE" and span["kind"] == "terminator":
            saved = _reference_block(reference, span["function"], span["block"])
            start = span["byte_start"]
            text = raw[start:span["byte_end"]].decode()
            if saved and saved["term"]["op"] == "ret" and (m := asm._RETURN.fullmatch(text)):
                values = saved["term"]["values"]
                if (m[1] == "" and len(values) == 1) or (not values and re.fullmatch(asm._NAME, m[1])):
                    return _hint(raw, "reference_return", "核对返回值个数，按参考程序恢复返回列表。",
                                 start + len(text[:m.start(1)].encode()),
                                 start + len(text[:m.end(1)].encode()), ",".join(values))
        # Compare paths, never a global search/replace of a repeated name.
        roles = {"E_HIA_SSA": ("value_definition", "value_use"),
                 "E_HIA_CALL": ("function_reference",),
                 "E_HIA_NAME": ("function_reference",),
                 "E_HIA_CFG": ("block_reference", "value_use"),
                 "E_HIA_TYPE": ("value_use",)}[error["code"]]
        changed = []
        for node in group:
            old = reference_nodes.get(node["path"])
            if (old and old["kind"] == node["kind"] and node["kind"] in roles
                    and old.get("value") != node.get("value")
                    and re.fullmatch(asm._NAME, old.get("value", ""))):
                changed.append((node, old["value"]))
        if len(changed) == 1:
            node, name = changed[0]
            return token(node, "reference_" + node["kind"],
                         "参考程序在同一结构路径使用不同名称，核对是否应恢复该名称。", name)
    if error["code"] == "E_HIA_TYPE":
        if len(attrs := [n for n in group if n["kind"] == "expanded_attributes"]) == 1:
            if not any(n["kind"] == "function_reference" for n in group):
                return token(attrs[0], "typed_literal",
                             "核对常量是否符合声明类型及取值范围。保留数值，不做截断。")
    if error["code"] == "E_HIA_CALL":
        calls = [n for n in group if n["kind"] == "function_reference"]
        if len(calls) == 1:
            return token(calls[0], "callee", "核对函数名、签名及效果。此处是调用目标。")
    if error["code"] == "E_HIA_SSA":
        if span.get("kind") == "value_definition":
            return token(span, "definition", "对照关联定义，同一函数的 SSA 定义不能重复。")
        # Include (*) definitions and short calls via the real parser. Do not
        # reuse a same-named binding from a different block, or the output of
        # the failing operation itself.
        if span.get("kind") in ("instruction", "terminator") and "/blocks/" in path:
            block = "/".join(path.split("/")[:5]) + "/"
            defined = {n["value"] for n in nodes if n["path"].startswith(block)
                       and n["kind"] in ("value_definition", "expanded_value_definition")
                       and n["byte_end"] <= span["byte_start"]}
            missing = [n for n in group if n["kind"] == "value_use" and n["value"] not in defined]
            if len(missing) == 1:
                return token(missing[0], "unknown_value", "本块前文没有这个定义，核对拼写和块参数。")
    return None


def preview(source: bytes, *, expected_sha256: str, reference: bytes | None = None,
            source_name="<stdin>", show_source=False) -> dict:
    """Recheck the input and at most one proposed revision, entirely in memory."""
    for buf in (source,) if reference is None else (source, reference):
        if type(buf) is not bytes or len(buf) > asm.MAX_SOURCE_BYTES:
            raise ValueError("expected bounded assembly bytes")
    if not isinstance(expected_sha256, str) or not re.fullmatch("[0-9a-f]{64}", expected_sha256):
        raise ValueError("expected a lowercase SHA-256")
    result = {"schema": "hepta.hia.assembly-hints.experimental.v1", "source_sha256": digest(source),
              "report": None, "hint": None, "preview": None}
    if result["source_sha256"] != expected_sha256:
        return dict(result, status="stale")
    if any(k.startswith("HEPTA_HIA_") for k in os.environ):
        raise ValueError("use a clean hosted frontend without HEPTA_HIA_* overrides")
    report = result["report"] = asm.diagnose_assembly(source, source_name=source_name)
    if report["accepted"]:
        return dict(result, status="accepted")
    header = asm.declared_assembly_header(source)
    if report.get("source_sha256") != expected_sha256 or header is None:
        return dict(result, status="unknown")

    index = document = None
    if reference is not None:
        result["reference_sha256"] = digest(reference)
        try:
            baseline, mapping = asm.assemble_program_with_map(reference, source_name="<reference>")
        except asm.HIAProgramRejected:
            return dict(result, status="invalid_reference")
        result["reference_core_sha256"] = baseline.sha256
        document = baseline.as_dict()
        index = {n["path"]: n for n in mapping["nodes"]}

    error = report["diagnostic"]
    proposal = None
    if error["code"] == "E_HIA_ASSEMBLY" and error["phase"] == "syntax":
        proposal = _syntax(source, error, header == asm.AUTHORING_HEADER, document)
    elif error["phase"] == "core_verification":
        proposal = _core(source, error, index, document)
    if proposal is None:
        return dict(result, status="unknown")
    hint, change = proposal
    if change is None:
        return dict(result, status="hint", hint=hint)
    target = hint["target"]
    lo, hi = target["byte_start"], target["byte_end"]
    candidate = source[:lo] + change.encode() + source[hi:]
    try:
        checked = asm.assemble_program(candidate, source_name=source_name)
    except asm.HIAProgramRejected:
        return dict(result, status="candidate_rejected")
    if reference is not None and checked.canonical_bytes != baseline.canonical_bytes:
        return dict(result, status="different_core")
    patch = {"old": source[lo:hi].decode(), "new": change,
             "source_sha256": digest(candidate), "core_sha256": checked.sha256,
             "reference_core_bytes_equal": True if reference is not None else None}
    if show_source:
        patch["source"] = candidate.decode()
    return dict(result, status="preview", hint=hint, preview=patch)


def _unique(items):
    if len(dict(items)) != len(items):
        raise ValueError("duplicate request key")
    return dict(items)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--expect", help="require a matching source SHA-256")
    parser.add_argument("--show-source", action="store_true", help="include full proposed text")
    parser.add_argument("--pair", action="store_true", help="read a JSON object with source and reference")
    args = parser.parse_args()
    try:
        reference = None
        limit = 6 * 2 * asm.MAX_SOURCE_BYTES + 1024 if args.pair else asm.MAX_SOURCE_BYTES
        data = sys.stdin.buffer.read(limit + 1)
        if len(data) > limit:
            raise ValueError("request exceeds byte limit")
        if args.pair:
            pair = json.loads(data.decode(), object_pairs_hook=_unique)
            if (type(pair) is not dict or set(pair) != {"source", "reference"}
                    or any(type(item) is not str for item in pair.values())):
                raise ValueError("expected source and reference strings")
            data, reference = pair["source"].encode(), pair["reference"].encode()
        result = preview(data, expected_sha256=digest(data) if args.expect is None else args.expect,
                         reference=reference, show_source=args.show_source)
    except (ValueError, RecursionError) as exc:
        parser.exit(2, f"{parser.prog}: {exc}\n")
    print(json.dumps(result, ensure_ascii=False, sort_keys=True))
    return 2 if result["status"] == "stale" else 0


if __name__ == "__main__":
    raise SystemExit(main())
