from pathlib import Path
import runpy,sys
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
runpy.run_path(str(HERE/'phase.py'),run_name='__main__')
