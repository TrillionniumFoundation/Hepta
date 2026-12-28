"""Local experiment dependencies, with no changes to the pinned repository."""
from pathlib import Path
import sys
HERE=Path(__file__).resolve().parent
OLD=HERE.parent/"hia_decimal_arm"
sys.path[:0]=[str(HERE),str(OLD)]
import manifest as env
sys.path.insert(0,str(HERE))
from manifest import EXPORTED,digest,require,LIMIT,body
