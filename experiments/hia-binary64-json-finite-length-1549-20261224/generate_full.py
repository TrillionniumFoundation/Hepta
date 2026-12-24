#!/usr/bin/env python3
"""Compose exact proven stage-one limbs with standalone finite decimal length suffix."""
import argparse,hashlib
from pathlib import Path
PIN='b49a298d355097f53f5a2255fa8cde99afcd1430f7a4acbb1a5e3eac6b1bba64'
OLD=b'hia-asm.v1 hepta.hia.program.v8 binary64_decimal_limbs\nexports(mul128_hi,mul128_lo,muladd128_hi,mul192_hi,mul192_lo,pow10_hi,pow10_lo)\n'
NEW=b'hia-asm.v1 hepta.hia.program.v8 binary64_json_finite_length\nexports(decimal_sig,decimal_exp,decimal_last,decimal_has_last,json_finite_length)\n'
def build(limbs,suffix):
    raw=limbs.read_bytes();assert hashlib.sha256(raw).hexdigest()==PIN and raw.startswith(OLD);addition=suffix.read_bytes();assert addition.startswith(b'fn to_decimal(') and addition.endswith(b'\n')
    return NEW+raw[len(OLD):]+addition
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--limbs',type=Path,required=True);p.add_argument('--suffix',type=Path,required=True);p.add_argument('--output',type=Path,required=True);a=p.parse_args();assert not a.output.exists();a.output.write_bytes(build(a.limbs,a.suffix))
