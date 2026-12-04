"""Independent complete-byte and AST relation review; execute no author or HIA."""
from pathlib import Path
import ast
import hashlib
import json
import re

ROOT = Path(__file__).resolve().parent


def blob(raw):
    return hashlib.sha1(b"blob " + str(len(raw)).encode() + b"\0" + raw).hexdigest()


def apply(base, patch):
    source = base.splitlines(keepends=True)
    rows = patch.splitlines(keepends=True)
    target, at, index = [], 0, 0
    while index < len(rows):
        header = re.fullmatch(r"@@ -(\d+)(?:,(\d+))? \+(\d+)(?:,(\d+))? @@[^\n]*\n?", rows[index])
        assert header, rows[index]
        start = int(header[1]) - 1
        old_count, new_count = int(header[2] or 1), int(header[4] or 1)
        target += source[at:start]
        at, index, old, new = start, index + 1, 0, 0
        while index < len(rows) and not rows[index].startswith("@@"):
            line = rows[index]
            kind, payload = line[0], line[1:]
            if not payload.endswith("\n"):
                payload += "\n"
            if kind in " -":
                assert source[at] == payload, (source[at], payload)
                at += 1
                old += 1
            if kind in " +":
                target.append(payload)
                new += 1
            assert kind in " +-", kind
            index += 1
        assert (old, new) == (old_count, new_count)
    target += source[at:]
    return "".join(target)


def strings(raw):
    return {node.targets[0].id: node.value.value for node in ast.parse(raw).body
            if isinstance(node, ast.Assign) and isinstance(node.targets[0], ast.Name)
            and isinstance(node.value, ast.Constant) and type(node.value.value) is str}


def functions(source):
    # Insertion markers are not executable statements in author templates.
    source = "\n".join(line for line in source.splitlines() if not line.strip().startswith("@"))
    try:
        tree = ast.parse(source)
    except SyntaxError:
        return {}
    return {node.name: ast.dump(node, include_attributes=False) for node in tree.body
            if isinstance(node, ast.FunctionDef)}


def main():
    manifest = json.loads((ROOT / "INPUT.json").read_bytes())
    rows = []
    for entry in manifest["files"]:
        base = (ROOT / "base" / entry["path"]).read_bytes()
        selected = (ROOT / "source" / entry["path"]).read_bytes()
        assert blob(base) == entry["base_blob"]
        assert blob(selected) == entry["sha"] and len(selected) == entry["bytes"]
        assert apply(base.decode(), entry["patch"]).encode() == selected
        reverse = []
        for line in entry["patch"].splitlines(keepends=True):
            if line.startswith("@@"):
                header = re.fullmatch(r"@@ -(\d+(?:,\d+)?) \+(\d+(?:,\d+)?) @@([^\n]*)\n?", line)
                reverse.append("@@ -" + header[2] + " +" + header[1] + " @@" + header[3] + "\n")
            else:
                reverse.append(("+" if line[0] == "-" else "-" if line[0] == "+" else line[0]) + line[1:])
        assert apply(selected.decode(), "".join(reverse)).encode() == base
        row = {key: entry[key] for key in ("path", "sha", "bytes", "base_blob")}
        row.update(sha256=hashlib.sha256(selected).hexdigest(), whole_forward_inverse=True)
        if entry["path"].endswith(".py"):
            row["source_functions"] = {}
            first, second = strings(base), strings(selected)
            for name in sorted(first.keys() & second.keys()):
                old, new = functions(first[name]), functions(second[name])
                if old:
                    row["source_functions"][name] = {
                        "unchanged": sorted(n for n in old.keys() & new.keys() if old[n] == new[n]),
                        "changed": sorted(n for n in old.keys() & new.keys() if old[n] != new[n]),
                        "added": sorted(new.keys() - old.keys()),
                        "removed": sorted(old.keys() - new.keys()),
                    }
        rows.append(row)
    result = {"schema": "hepta.hia.selected-simd-connection-source-review.v1",
              "base": manifest["base"], "candidate": manifest["candidate"],
              "full_byte_relations": rows, "native_calls": 0, "compiler_calls": 0,
              "vm_calls": 0, "source_authors_executed": 0,
              "selected_native_pipeline_qualified": False}
    encoded = json.dumps(result, sort_keys=True, indent=2).encode() + b"\n"
    (ROOT / "PURE-SOURCE-RELATIONS.json").write_bytes(encoded)
    print(encoded.decode(), end="")


if __name__ == "__main__":
    main()
