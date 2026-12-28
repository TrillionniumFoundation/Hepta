"""Choose lightly loaded physical cores for host qualification only."""
import json
import os
from pathlib import Path
import sys
import time


def sample():
    data = {}
    for line in Path('/proc/stat').read_text().splitlines():
        cols = line.split()
        if not cols[0].startswith('cpu') or not cols[0][3:].isdigit():
            continue
        fields = list(map(int, cols[1:9]))
        data[int(cols[0][3:])] = sum(fields), fields[3]
    return data


allowed = sorted(os.sched_getaffinity(0))
a = sample()
time.sleep(4)
b = sample()
busy = {i: round(1 - (b[i][1] - a[i][1]) / max(1, b[i][0] - a[i][0]), 4) for i in allowed}
groups = {}
for i in allowed:
    cpu = Path('/sys/devices/system/cpu') / ('cpu' + str(i))
    siblings = (cpu / 'topology/thread_siblings_list').read_text().strip()
    groups.setdefault(siblings, []).append(i)
rank = sorted(groups.values(), key=lambda row: (max(busy[i] for i in row), sum(busy[i] for i in row)))
chosen = [min(row, key=busy.get) for row in rank[:int(sys.argv[2]) if len(sys.argv) > 2 else 2]]
Path(sys.argv[1]).write_text(json.dumps({'sample_seconds': 4, 'cpu_busy': busy, 'groups': rank,
                                       'selected_cpus': chosen, 'load_average': os.getloadavg()}, indent=2)+'\n')
print(','.join(map(str, chosen)))
