"""Expose the native cold owner through the unchanged public report API.

The native coordinator owns seed construction, all cold phases, the original
180+3 gate and terminal input custody. The adapter publishes the exact original
cold report and a location-only index; it grants no qualification.
"""
from pathlib import Path
import argparse
import json
import sys

ROOT = Path(__file__).resolve().parents[1]
if __package__ in {None, ""}:
    sys.path.insert(0, str(ROOT))


def replay(output, *, construction_scratch=None):
    from tools.build_hia_native_distribution import replay_native_cold
    if construction_scratch is not None:
        return replay_native_cold(output, construction_scratch=construction_scratch)
    return replay_native_cold(output)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--construction-scratch", type=Path,
                        help="Existing empty private 0700 directory for seven-stage temporary publications")
    args = parser.parse_args()
    report = replay(args.output, construction_scratch=args.construction_scratch)
    print(json.dumps({"status": report["status"], "output": str(args.output),
                      "phase_count": len(report["phases"]),
                      "generation_sha256": report["generation_sha256"]}, sort_keys=True))


if __name__ == "__main__":
    main()
