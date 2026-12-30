import ast,sys
from pathlib import Path
p=Path(__file__).resolve().with_name('outer.py')
raw=p.read_bytes()
ast.parse(raw)
sys.argv=[str(p),raw.decode()]
exec(compile(raw,str(p),'exec'),{'__name__':'__main__','__file__':str(p)})
