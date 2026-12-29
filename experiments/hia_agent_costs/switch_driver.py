"""Use the original timed batches unchanged. Print a standalone trusted driver."""
from pathlib import Path
import sys
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
from ordered import MIX
from horizon import need,digest
need(digest(HERE/'mix.py')==MIX,'batch identity')
from mix import HARNESS


def script():
    return 'HARNESS='+repr(HARNESS)+'\n'+(HERE/'switch.py').read_text()


if __name__=='__main__':
    sys.stdout.write(script())
