"""Generate the same deterministic scalar suite for four direct object producers.

Object generation and observed execution are deliberately separate. The driver
checks wrapping results against C unsigned arithmetic for all targets.
"""
from __future__ import annotations
import argparse
import hashlib
import json
from pathlib import Path
import sys

if __package__ in (None, ""):
    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from hepta.hia_agent_assembly import assemble_program
from hepta.hia_program_native import emit_program_machine
from hepta.hia_program_aarch64_direct import emit_program_aarch64_direct
from hepta.hia_arm64_scalar import emit_macos_arm64_scalar_object
from hepta.hia_android_arm64_scalar import emit_android_arm64_scalar_object

PRODUCERS = {
    "linux-x86_64": emit_program_machine,
    "linux-aarch64": emit_program_aarch64_direct,
    "darwin-arm64": emit_macos_arm64_scalar_object,
    "android-arm64": emit_android_arm64_scalar_object,
}
CASES = {
    "sum": ([("add", "a", "b")], "a+b"),
    "diff": ([("sub", "a", "b")], "a-b"),
    "product": ([("mul", "a", "b")], "a*b"),
    "mixed": ([("add", "a", "b"), ("mul", "t0", "b"), ("sub", "t1", "a")],
              "a*(b-1)+b*b"),
}


def suite():
    for bits in (8, 32, 64):
        for name, (ops, expr) in CASES.items():
            symbol = f"hia_{name}_{bits}"
            params = f"a:u{bits},b:u{bits}"
            lines = [f"hia-asm.v1 hepta.hia.program.v8 {symbol}_case",
                     f"exports({symbol})", f"fn {symbol}({params}) -> (u{bits}) effects() entry(entry)",
                     f"block entry({params})"]
            for i, (op, left, right) in enumerate(ops):
                lines.append(f"  t{i}:u{bits} = int.{op}.wrap({left},{right})")
            lines += [f"  ret(t{len(ops)-1})", "end", ""]
            yield symbol, bits, "\n".join(lines), expr, "ab"
        # Hit all six argument registers and the common 64-operation ceiling.
        symbol = f"hia_chain_{bits}"
        params = ",".join(f"{arg}:u{bits}" for arg in "abcdef")
        constant = 0xfedcba9876543211 & ((1 << bits) - 1)
        lines = [f"hia-asm.v1 hepta.hia.program.v8 {symbol}_case",
                 f"exports({symbol})", f"fn {symbol}({params}) -> (u{bits}) effects() entry(entry)",
                 f"block entry({params})",
                 f'  t0:u{bits} = const() {{"value":{constant}}}']
        for i in range(63):
            op = ("add", "mul", "sub")[i % 3]
            arg = "abcdef"[i % 6]
            lines.append(f"  t{i+1}:u{bits} = int.{op}.wrap(t{i},{arg})")
        lines += ["  ret(t63)", "end", ""]
        yield symbol, bits, "\n".join(lines), "chain_reference(a,b,c,d,e,f)", "abcdef"


def generate(dest):
    dest.mkdir(parents=True, exist_ok=False)
    for target in PRODUCERS:
        (dest / target).mkdir()
    manifest = {"cases": [], "executed": False}
    decl = ["#include <stdint.h>", "#include <stdio.h>"]
    body = []
    for symbol, bits, source, expr, args in suite():
        core = assemble_program(source)
        (dest / (symbol + ".hepta")).write_text(source)
        row = {"symbol": symbol, "core_sha256": core.sha256, "objects": {},
               "parameters": len(args), "operations": len(core.as_dict()["functions"][0]["blocks"][0]["ops"])}
        for target, emit in PRODUCERS.items():
            data = emit(core).object_bytes
            (dest / target / (symbol + ".o")).write_bytes(data)
            row["objects"][target] = hashlib.sha256(data).hexdigest()
        manifest["cases"].append(row)
        t = f"uint{bits}_t"
        decl.append(f"extern {t} {symbol}({','.join([t] * len(args))});")
        actual = ",".join(f"({t}){arg}" for arg in args)
        body.append(f"if ({symbol}({actual}) != ({t})({expr})) return {len(body)+1};")
    # Exhaust both byte arguments and include full-width boundary/random inputs.
    driver = "\n".join(decl) + """
// Unsigned arithmetic modulo 2^64 commutes with the final narrowing.
static uint64_t chain_reference(uint64_t a, uint64_t b, uint64_t c,
                                uint64_t d, uint64_t e, uint64_t f) {
  uint64_t x=UINT64_C(0xfedcba9876543211);
  for (int j=0; j<10; ++j) {
    x=((x+a)*b-c+d)*e-f;
  }
  return (x+a)*b-c;
}
int main(void){
  const uint64_t edge[] = {0,1,255,256,UINT32_MAX,1ULL<<63,UINT64_MAX};
  uint64_t state = 0x7431881d705ede13ULL;
  for (uint64_t i=0; i<131121; ++i) {
    uint64_t a=i>>8, b=i&255;
    if (i>=65536 && i<65585) { a=edge[(i-65536)/7]; b=edge[(i-65536)%7]; }
    if (i>=65585) {
      state=state*6364136223846793005ULL+1; a=state;
      state=state*6364136223846793005ULL+1; b=state^(a>>19);
    }
    uint64_t c=~a, d=(b<<17)^(a>>5), e=(a+b)|1, f=a*b+17;
""" + "\n".join(body) + """
  }
  puts("HIA_PORTABLE_PASS programs=""" + str(len(body)) + """ pairs=131121 calls=""" + str(131121*len(body)) + """");
  return 0;
}
"""
    manifest["calls_per_target"] = len(body) * 131121
    (dest / "driver.c").write_text(driver)
    manifest["driver_sha256"] = hashlib.sha256(driver.encode()).hexdigest()
    (dest / "matrix.json").write_text(json.dumps(manifest, sort_keys=True, indent=2)+"\n")
    return manifest


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", required=True, type=Path)
    args = parser.parse_args()
    print("generated", len(generate(args.output)["cases"]), "programs")
