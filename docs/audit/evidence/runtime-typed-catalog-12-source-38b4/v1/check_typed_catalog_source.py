#!/usr/bin/env python3
"""Pure stdlib source comparison; never imports or runs project code."""
import ast, difflib, hashlib, json
from pathlib import Path
ROOT = Path(__file__).resolve().parent
INPUTS = json.loads((ROOT / "TRANSFORM.json").read_text())
TR = INPUTS["transform"]
OUT = ROOT / "review-final"
OUT.mkdir(exist_ok=True)
def pin(raw):
    return {"bytes": len(raw), "sha256": hashlib.sha256(raw).hexdigest(),
            "git_blob": hashlib.sha1(b"blob " + str(len(raw)).encode() + b"\0" + raw).hexdigest()}
def replace_once(text, old, new):
    if text.count(old) != 1:
        raise ValueError("non-unique exact source replacement")
    return text.replace(old, new, 1)
def section(text, node):
    return "".join(text.splitlines(keepends=True)[node.lineno-1:node.end_lineno])
files = {}
diffs = []
for rel in ("tests/hia_native_helper_mcp_integration.py", "tests/test_hia_native_helper_mcp_integration.py"):
    before = (ROOT / "runtime-candidate" / rel).read_bytes()
    after = (ROOT / "typed-catalog-candidate" / rel).read_bytes()
    if pin(after) != INPUTS["expected"][rel]:
        raise ValueError("final source pin mismatch")
    a, b = before.decode(), after.decode()
    ast.parse(a); ast.parse(b)
    restored = b
    if rel.endswith("/hia_native_helper_mcp_integration.py"):
        restored = replace_once(restored, TR["addition"], "")
        restored = replace_once(restored,
            '    validate_typed_workspace_tool_catalog(catalog, pins["catalog_sha256"])\n', TR["oldguard"])
    else:
        for old, new in reversed(INPUTS["fixture_v2_edits"]):
            restored = replace_once(restored, new, old)
        restored = replace_once(restored, TR["newtests"], "")
        restored = replace_once(restored, TR["newcatalog"], TR["oldcatalog"])
        restored = replace_once(restored, TR["newsig"], TR["oldsig"])
    if restored.encode() != before:
        raise ValueError("complete original bytes inverse differs")
    amap = {x.name: x for x in ast.parse(a).body if isinstance(x, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef))}
    bmap = {x.name: x for x in ast.parse(b).body if isinstance(x, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef))}
    changed = [name for name in amap if section(a, amap[name]) != section(b, bmap[name])]
    added = sorted(set(bmap) - set(amap))
    expected_changed = ["typed_workspace_mcp_scene"] if rel.endswith("/hia_native_helper_mcp_integration.py") else ["TypedWorkspaceMcpSourceControls"]
    if changed != expected_changed:
        raise ValueError("unexpected function/class change")
    files[rel] = {"before": pin(before), "after": pin(after), "full_inverse_equal": True,
                  "changed_existing_functions_or_classes": changed, "added_functions_or_classes": added}
    if rel.endswith("/test_hia_native_helper_mcp_integration.py"):
        old_class, new_class = amap["TypedWorkspaceMcpSourceControls"], bmap["TypedWorkspaceMcpSourceControls"]
        old_methods = {x.name: x for x in old_class.body if isinstance(x, ast.FunctionDef) and x.name.startswith("test_")}
        new_methods = {x.name: x for x in new_class.body if isinstance(x, ast.FunctionDef) and x.name.startswith("test_")}
        if len(old_methods) != 9 or len(new_methods) != 12:
            raise ValueError("original/new method domain differs")
        if any(section(a, node) != section(b, new_methods[name]) for name, node in old_methods.items()):
            raise ValueError("original test method changed")
        files[rel]["nine_original_test_methods_full_text_equal"] = True
        files[rel]["added_test_methods"] = sorted(set(new_methods) - set(old_methods))
    diffs.append("".join(difflib.unified_diff(a.splitlines(True), b.splitlines(True),
                  fromfile="before/" + rel, tofile="after/" + rel)))
report = {"status": "STATIC_SOURCE_INVERSE_PASS", "source_base": "618f73e079ac0e3bb44f7c2ab399ad6949688cdc",
          "files": files, "project_imports": False, "product_or_native_executed": False,
          "full_checkout_qualification": False}
(OUT / "SOURCE.diff").write_text("".join(diffs))
(OUT / "STATIC.json").write_text(json.dumps(report, indent=2, sort_keys=True) + "\n")
print(json.dumps(report, sort_keys=True))

