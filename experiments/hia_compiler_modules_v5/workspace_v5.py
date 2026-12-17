"""Explicit output custody for the independent compiler-module v5 experiment."""
import os
from pathlib import Path

SOURCE_ROOT = Path(__file__).resolve().parent
REPO = SOURCE_ROOT.parents[1]
value = os.environ.get('HIA_COMPILER_MODULE_V5_OUTPUT')
if not value:
    raise RuntimeError('Set HIA_COMPILER_MODULE_V5_OUTPUT to an explicit experiment output directory')
HERE = Path(value).expanduser().resolve()
if HERE == REPO or REPO in HERE.parents:
    raise ValueError('The experiment output directory must be outside the repository')
HERE.mkdir(parents=True, exist_ok=True)
