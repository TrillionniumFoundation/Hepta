import json,platform
from pathlib import Path
rows=Path('/proc/cpuinfo').read_text().splitlines()
flags=next((set(x.split(':',1)[1].split()) for x in rows if x.startswith('flags') and ':' in x),set())
keys=['sse2','ssse3','sse4_1','sse4_2','popcnt','avx','avx2','fma','bmi1','bmi2','avx512f','avx512dq','avx512cd','avx512bw','avx512vl']
print(json.dumps({'kind':'read_only_cpu_feature_snapshot','machine':platform.machine(),'platform':platform.system(),'model':next((x.split(':',1)[1].strip() for x in rows if x.startswith('model name') and ':' in x),None),'selected_features':{k:k in flags for k in keys},'proves_HIA_target_conformance':False},sort_keys=True))
