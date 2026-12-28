"""Use only the frozen prior experiments in the requested checkout."""
from pathlib import Path
import sys
HERE=Path(__file__).resolve().parent
PLAN=HERE.parent/"hia_decimal_plan"
sys.path.insert(0,str(PLAN))
from paths import env,body,require,digest,OLD,EXPORTED
sys.path.insert(0,str(HERE))
