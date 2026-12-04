set -euo pipefail
python -B -c 'import json,os; from pathlib import Path; p=Path("/sys/fs/cgroup"); print(json.dumps({"cpu_count":os.cpu_count(),"cpu_affinity":sorted(os.sched_getaffinity(0)),"load_average":os.getloadavg(),"cpu_model":next((s.split(":",1)[1].strip() for s in Path("/proc/cpuinfo").read_text().splitlines() if s.startswith("model name")),None),"cgroup":{n:(p/n).read_text() for n in ("cpu.max","cpu.stat","cpu.pressure","memory.max") if (p/n).is_file()}},sort_keys=True))'
python -B tools/replay_hia_native_cold.py --output "$RUNNER_TEMP/hia-cold.json"
