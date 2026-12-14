"""Author native HIASET01 deployment transports; legacy wire readers stay unchanged.

All collection grammar, SHA bindings, file metadata, names and state transitions
belong to HIA policies. Assembly only performs Linux syscalls requested by those
policies. This Python author is not an installed product dependency.
"""
from __future__ import annotations
import argparse
import ast
from hashlib import sha256
from pathlib import Path
from hepta.hia_agent_assembly import render_assembly
from tools.generate_hia_system_jobctl_request import document
from tools import generate_hia_release_install as legacy
from tools import generate_hia_release_collection as collection

ROOT = Path(__file__).resolve().parents[1]
SET_MAGIC = int.from_bytes(b"HIASET01", "little")
SET_LIMIT = collection.CONSTANTS["SET_LIMIT"]
INSTALL_WORK = 131072

def relocated_collection_admission():
    tree = ast.parse(collection.source_program("admit"))
    names = {node.name for node in tree.body if isinstance(node, ast.FunctionDef)}
    entry = tree.body[0]
    entry.returns = ast.Name(id="u64", ctx=ast.Load())
    entry.args.args = [arg for arg in entry.args.args if arg.arg != "o"]
    # The syscall owner independently hashes the entire captured immutable
    # collection against the operator digest. Keep all volume/member admission,
    # then omit only the separate pure-function receipt writer.
    cut = next(index for index, node in enumerate(entry.body)
               if isinstance(node, ast.If) and "length(o)" in ast.unparse(node.test))
    entry.body = entry.body[:cut] + [ast.Return(ast.Constant(0))]
    class Relocate(ast.NodeTransformer):
        def visit_FunctionDef(self, node):
            node.name = "set_" + node.name
            return self.generic_visit(node)
        def visit_Name(self, node):
            if node.id in names:
                node.id = "set_" + node.id
            return node
        def visit_Call(self, node):
            node = self.generic_visit(node)
            if isinstance(node.func, ast.Name):
                if node.func.id in ("byte", "store", "word_load", "word_store"):
                    if isinstance(node.args[0], ast.Name) and node.args[0].id == "w":
                        node.args[1] = ast.BinOp(ast.Constant(65536), ast.Add(), node.args[1])
                if node.func.id == "length" and isinstance(node.args[0], ast.Name) and node.args[0].id == "w":
                    return ast.BinOp(node, ast.Sub(), ast.Constant(65536))
            return node
    tree = ast.fix_missing_locations(Relocate().visit(tree))
    return ast.unparse(tree) + "\n"

def installer_policy_source():
    tree = ast.parse(legacy.policy_source(table_members=collection.CONSTANTS["MEMBER_LIMIT"]))
    entry = tree.body[0]
    entry.body[0].test.comparators[0] = ast.Constant(INSTALL_WORK)
    package = next(node for node in tree.body if isinstance(node, ast.FunctionDef) and node.name == "package")
    branch = ast.parse(f"""
if length(s) >= 8 and uint(s, 0, 8) == {SET_MAGIC}:
    if set_admit(s, w) != 0:
        return 16
    index = 0
    count = uint(s, 24, 8)
    while index < count:
        incoming = 65536 + 4096 + index * 96
        row = 4096 + index * 96
        put(w, row, get(w, incoming))
        put(w, row + 8, get(w, incoming + 8))
        put(w, row + 16, get(w, incoming + 48))
        put(w, row + 24, get(w, incoming + 24))
        put(w, row + 32, get(w, incoming + 16))
        put(w, row + 88, 0)
        index = index + 1
    put(w, 16, length(s))
    put(w, 24, count)
    put(w, 176, uint(s, 16, 8))
    return 0
""").body
    package.body = branch + [ast.parse("put(w, 176, 0)").body[0]] + package.body
    # The source-attestation tail remains bounded independently. Only HIASET01
    # may use the new collection byte domain; legacy magic keeps its old cap.
    phase18 = next(node for node in entry.body if isinstance(node, ast.If) and ast.unparse(node.test) == "phase == 18")
    size_check = next(node for node in phase18.body if isinstance(node, ast.If) and "size > 268435456" in ast.unparse(node.test))
    at = phase18.body.index(size_check)
    phase18.body[at:at+1] = ast.parse(f"""
limit = 268435456
if length(s) >= 64 and uint(s, 0, 8) == {SET_MAGIC}:
    limit = {SET_LIMIT}
if size < 24 or size > limit or size > length(s) - 16:
    return 16
""").body
    # Distinct receipt schema makes collection and unchanged legacy transport
    # evidence impossible to conflate.
    receipt = next(node for node in tree.body if isinstance(node, ast.FunctionDef) and node.name == "receipt")
    first_at = next(index for index, node in enumerate(receipt.body)
                    if isinstance(node, ast.Assign) and isinstance(node.targets[0], ast.Name) and node.targets[0].id == "at")
    prefix = b'{"schema":"hepta.hia.release-set-install.v1","sha256":"'
    writes = [ast.parse(f"write(o,{offset},{int.from_bytes(prefix[offset:offset+8], 'little')},{len(prefix[offset:offset+8])})").body[0]
              for offset in range(0, len(prefix), 8)]
    receipt.body[1:first_at+1] = writes + [ast.parse(f"at = {len(prefix)}").body[0]]
    end = len(receipt.body)-2
    extra = b',"volumes":'
    add = [ast.parse(f"at = append(o,at,{int.from_bytes(extra[offset:offset+8], 'little')},{len(extra[offset:offset+8])})").body[0]
           for offset in range(0, len(extra), 8)]
    receipt.body[end:end] = add + [ast.parse("at = decimal(o,at,get(w,176))").body[0]]
    return ast.unparse(ast.fix_missing_locations(tree)) + "\n" + relocated_collection_admission()

def installer_adapter():
    raw = (legacy.ROOT / "tools/hia_release_install_syscalls.S").read_text()
    replacements = {
        ".equ BUF,81920": ".equ BUF,147456",
        ".equ SHAIN,147456": ".equ SHAIN,212992",
        ".equ SHAOUT,217088": ".equ SHAOUT,282624",
        ".equ SHAWORK,221184": ".equ SHAWORK,286720",
        ".equ MAPSIZE,229376": ".equ MAPSIZE,294912",
        ".equ WIRE,256<<20": f".equ WIRE,{SET_LIMIT}",
        "mov r9d,65536": f"mov r9d,{INSTALL_WORK}",
    }
    for old, new in replacements.items():
        if old not in raw:
            raise ValueError("legacy adapter contract changed: " + old)
        raw = raw.replace(old, new)
    return raw.replace("Linux x86-64 transport for the HIA release installer.",
                       "Linux x86-64 transport for the HIASET01 collection installer.")

def outputs():
    adapter = installer_adapter()
    adapter_path = ROOT / "tools/hia_release_collection_install_syscalls.S"
    if not adapter_path.exists() or adapter_path.read_text() != adapter:
        raise ValueError("collection installer adapter must match author before rendering")
    return {
        "examples/hia_bootstrap/release_collection_install_policy.hepta":
            render_assembly(document(installer_policy_source(), "release_collection_install_policy")),
        "examples/hia_bootstrap/release_collection_install_packer.hepta":
            render_assembly(document(legacy.packer_source(str(adapter_path)), "release_collection_install_packer")),
    }

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true")
    args = parser.parse_args()
    adapter_path = ROOT / "tools/hia_release_collection_install_syscalls.S"
    adapter = installer_adapter()
    if args.check:
        if adapter_path.read_text() != adapter:
            raise SystemExit("collection installer syscall adapter differs")
    else:
        adapter_path.write_text(adapter)
    for relative, raw in outputs().items():
        path = ROOT / relative
        if args.check:
            if path.read_text() != raw:
                raise SystemExit("collection transport source differs: " + relative)
        else:
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(raw)
        print(relative, len(raw.encode()), sha256(raw.encode()).hexdigest(), flush=True)

if __name__ == "__main__":
    main()
