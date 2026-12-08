"""Count the visible diagnostic and source-read payloads from replay.py."""
import argparse
from collections import defaultdict
import json
from pathlib import Path
from statistics import median


def measure(segments, encode):
    by_cohort = defaultdict(lambda: defaultdict(list))
    rows = []
    for case in segments:
        diagnostic = len(encode(case["diagnostic"]))
        source = sum(len(encode(read)) for read in case["source_outputs"])
        # Count messages individually. Two separate reads cannot merge tokens.
        total = diagnostic + source
        by_cohort[case["cohort"]][case["arm"]].append(total)
        rows.append({key: case[key] for key in ("cohort", "task", "arm", "group")} |
                    {"diagnostic": diagnostic, "source": source, "total": total})
    summaries = {
        cohort: {arm: {"median": median(values), "total": sum(values), "n": len(values)}
                 for arm, values in arms.items()}
        for cohort, arms in by_cohort.items()
    }
    return {
        "encoding": "o200k_base",
        "ranks_sha256": "446a9538cb6c348e3516120d7c08b09f57c36495e2acfffe59a5bf8b0cfb1a2d",
        "scope": "Visible diagnostic and original source-read responses only. Each segment encoded separately; excludes prompts, tool-call envelopes, private reasoning and billed usage.",
        "summary": summaries,
        "rows": rows,
    }


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("segments", type=Path, help="segments.jsonl from --export-visible")
    args = parser.parse_args()
    import tiktoken
    encoding = tiktoken.get_encoding("o200k_base")
    cases = (json.loads(line) for line in args.segments.read_text().splitlines())
    print(json.dumps(measure(cases, encoding.encode_ordinary), indent=2))
