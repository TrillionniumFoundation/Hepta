"""Original unchanged LLVM QA fixtures, selected from the pinned full file."""
from pathlib import Path as _Path
import ast as _ast,hashlib as _hashlib
_path=_Path(__file__).with_name("qualify_hia_clang_compile.py")
_raw=_path.read_bytes()
assert len(_raw)==15706 and _hashlib.sha256(_raw).hexdigest()=="5c2a63cde6de5ebaf9141ca18354fe5704683848a130ee6b1b3501e819b03ea2"
_tree=_ast.parse(_raw)
_nodes=[_n for _n in _tree.body if isinstance(_n,_ast.FunctionDef) and _n.name in ("small","guarded")]
assert len(_nodes)==2
exec(compile(_ast.Module(body=_nodes,type_ignores=[]),str(_path),"exec"))
