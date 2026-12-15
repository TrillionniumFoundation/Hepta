"""Read only literal Python imports; never import a project module."""
from pathlib import Path
import ast
import hashlib
import json

ROOT = Path(__file__).resolve().parent
SOURCE = ROOT / "source"
ORIGINAL_MAP = Path("/tmp/hia-normal-package-49633842651-original-38b4-v1/history-inputs/normal-author-001/AFTER_GENERATE.json")


def main():
    full = json.loads(ORIGINAL_MAP.read_bytes())["files"]
    seeds = ["tools/generate_hia_current_budgeted_word_" + name + ".py"
             for name in ("object", "frontend", "linker")]
    seeds += ["hepta/hia_current_budgeted_word_contract.py"]
    queue, seen, missing, observed = list(seeds), set(), {}, {}
    while queue:
        rel = queue.pop()
        if rel in seen:
            continue
        seen.add(rel)
        path = SOURCE / rel
        if not path.exists():
            if rel in full:
                missing[rel] = {k: full[rel][k] for k in ("bytes", "sha256", "git_blob")}
            continue
        raw = path.read_bytes()
        observed[rel] = {"bytes": len(raw), "sha256": hashlib.sha256(raw).hexdigest(),
            "git_blob": hashlib.sha1(b"blob " + str(len(raw)).encode() + b"\0" + raw).hexdigest()}
        if rel in full:
            assert all(observed[rel][k] == full[rel][k] for k in observed[rel]), rel
        pkg = rel.split("/")[:-1]
        for node in ast.parse(raw).body:
            if isinstance(node, ast.Import):
                names = [n.name for n in node.names]
            elif isinstance(node, ast.ImportFrom):
                module = node.module or ""
                if node.level:
                    module = ".".join(pkg[:len(pkg)-node.level+1] + ([module] if module else []))
                names = [module, *[module + "." + n.name for n in node.names]]
            else:
                continue
            for name in names:
                for child in (name.replace(".", "/") + ".py", name.replace(".", "/") + "/__init__.py"):
                    if child in full or (SOURCE / child).exists():
                        queue.append(child)
    result = {"seeds": seeds, "visited": sorted(seen), "observed": observed, "missing": missing,
              "scope": "Literal module-level imports only; actual fresh process records every loaded project source separately."}
    (ROOT / "AUTHOR_DEPENDENCIES.json").write_text(json.dumps(result, indent=2) + "\n")
    print(json.dumps({"visited": len(seen), "observed": len(observed), "missing": missing}))


if __name__ == "__main__":
    main()
