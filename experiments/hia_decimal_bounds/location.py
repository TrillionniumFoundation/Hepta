"""Locate the local direct encoder experiments."""
from pathlib import Path
import sys

HERE=Path(__file__).resolve().parent
WORDS=HERE.parent/"hia_decimal_words"
sys.path.insert(0,str(WORDS))
from shared import PLAN,OLD,env,require,digest,body
sys.path.insert(0,str(HERE))
