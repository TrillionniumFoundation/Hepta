import sys,os,runpy
from pathlib import Path
installed=Path(sys.argv[1]).resolve();tool=Path(sys.argv[2]).resolve()
assert sys.flags.isolated and sys.flags.no_site and os.environ['PATH']==''
sys.path[:0]=[str(installed),str(tool.parent),str(tool.parent.parent)]
import hepta
assert Path(hepta.__file__).resolve().is_relative_to(installed)
sys.argv=[str(tool),*sys.argv[3:]]
runpy.run_path(str(tool),run_name='__main__')
