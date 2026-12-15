"""Additional byte-model bounds; no native or full plan rerun."""
from pathlib import Path
import json
import time
import check_plan_data as model
import hia_cold_small_record_coalescing as transform

BASE = Path(__file__).resolve().parent
start = time.monotonic_ns()
original = (BASE / 'FOUR_FUNCTIONS_BEFORE.py').read_text()
changed = transform.coalesce_small_records(original)
out = []
def archive(s, o, w, at, size, after):
    out.append(bytes(w[at:at + size]))
    return after
old = model.function(original, 'journal', {'archive_memory': archive})
new = model.function(changed, 'journal', {'archive_memory': archive})
w = bytearray(model.WORKSPACE)
checked = 0
for size in (*range(1026), 16383, 16384, 16385, 1048576, 1049600):
    argc = max(0, (size - 1048576 + 7) // 8)
    payload = size - argc * 8
    assert 0 <= argc <= 128 and 0 <= payload <= 1048576
    w[2097152:2097152 + size] = bytes((i * 73 + 19) & 255 for i in range(size))
    for result_length in (0, 1, 16777216, 9223372036853726207):
        for at, value in ((1500008, 0), (1500016, 5), (1500024, 1),
                          (1500032, argc), (1500040, payload), (1500080, 0),
                          (144, 3), (152, result_length), (1500064, 1), (1500072, 0)):
            model.put(w, at, value)
        streams = []
        for fn in (old, new):
            out.clear()
            phase = fn(b'', bytearray(128), w, 1000, 0)
            if phase == 1001:
                phase = fn(b'', bytearray(128), w, 1001, 0)
            assert phase == 1002
            streams.append(b''.join(out))
        assert streams[0] == streams[1] and len(streams[0]) == 64 + size
        checked += 1
result = {'status': 'PREFIX_BOUNDARIES_PASS_NATIVE_PENDING', 'native_executed': False,
          'scope': 'Every body length 0..1025, five larger boundary lengths, four recorded result lengths; prefix only.',
          'cases': checked, 'small_body_destination': [62064, 63088], 'sha_input_start': 65537,
          'workspace_bytes': model.WORKSPACE, 'result_bytes_materialized': False,
          'elapsed_ns': time.monotonic_ns() - start, 'script': model.pin(Path(__file__).read_bytes())}
(BASE / 'BOUNDARIES.json').write_text(json.dumps(result, indent=2, sort_keys=True) + '\n')
print(json.dumps(result, sort_keys=True))
