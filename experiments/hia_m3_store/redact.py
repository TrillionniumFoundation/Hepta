"""Preserve equality within each acquisition race without exporting lease or process IDs."""
import json
from pathlib import Path
import sys


def project(report):
    ids = set()
    for index, row in enumerate(report["concurrent_acquisition"], 1):
        leases = row["lease_ids"]
        if len(leases) != row["processes"] or len(set(leases)) != 1 or not leases[0] or leases[0] in ids:
            raise ValueError("lease equality or isolation")
        ids.add(leases[0])
        row["lease_ids"] = [f"lease-{index}"] * len(leases)
    events = [r["event"] for r in report["crash_windows"]] + [report["unknown_invocation"]["kill_event"]]
    for event in events:
        if type(event.pop("pid")) is not int:
            raise ValueError("event")
    return report


if __name__ == "__main__":
    data = json.loads(Path(sys.argv[1]).read_bytes())
    print(json.dumps(project(data), sort_keys=True, indent=2))
