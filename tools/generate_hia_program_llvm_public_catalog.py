"""Development serializer for the final native-only public LLVM catalog."""
from pathlib import Path
import json,struct
ROOT=Path(__file__).resolve().parents[1]
MANIFEST='docs/HIA_PROGRAM_LLVM_PUBLIC_NATIVE_SOURCE_FILES.json'
def names():
    values=json.loads((ROOT/MANIFEST).read_text())['production_names']
    assert values==sorted(set(values))
    assert all(Path(n).suffix in ('.hepta','.S','.inc','.json','.hiadat')for n in values)
    assert 'examples/hia_bootstrap/program_llvm_public_log_owner.hepta'in values
    assert 'examples/hia_bootstrap/clang_value_log_owner.hepta'not in values
    return tuple(values)
def catalog():
    values=names();tail=b''.join(struct.pack('<Q',len(n.encode()))+n.encode()for n in values)
    return b'HIACLST1'+struct.pack('<3Q',0,len(values),32+len(tail))+tail
def main():
    destination=ROOT/'resources/hia_program_llvm_public_catalog.hiadat'
    destination.write_bytes(catalog())
if __name__=='__main__':main()
