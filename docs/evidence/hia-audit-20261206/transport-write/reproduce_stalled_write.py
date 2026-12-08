"""Observe the committed transport while a real server stops reading stdin."""
from __future__ import annotations

import importlib.util
import json
from pathlib import Path
import sys
import tempfile
import threading
import time


root = Path(__file__).resolve().parent
spec = importlib.util.spec_from_file_location('audited_transport', root / 'tools/hia_agent_native_transport.py')
transport = importlib.util.module_from_spec(spec)
spec.loader.exec_module(transport)

SERVER = r'''
import json,sys,time
from pathlib import Path
request = json.loads(sys.stdin.buffer.readline())
print(json.dumps({'jsonrpc':'2.0','id':request['id'],'result':{}}),flush=True)
sys.stdin.buffer.readline()
Path(sys.argv[1]).write_text('not-reading')
time.sleep(30)
'''


class ObservedWriter:
    def __init__(self, original):
        self.original = original
        self.writes = []

    def write(self, raw):
        count = self.original.write(raw)
        self.writes.append({'requested': len(raw), 'returned': count})
        return count

    def flush(self):
        return self.original.flush()

    def close(self):
        return self.original.close()

    @property
    def closed(self):
        return self.original.closed


observations = []
with tempfile.TemporaryDirectory(prefix='hia-stalled-write-') as directory:
    for operation in ('rpc', 'notify'):
        parked = Path(directory) / (operation + '-parked')
        client = transport.MCPStdio([sys.executable, '-I', '-B', '-c', SERVER, str(parked)], timeout=2)
        until = time.monotonic() + 2
        while not parked.exists():
            if time.monotonic() >= until:
                raise AssertionError('server did not finish initialization')
            time.sleep(0.001)
        writer = ObservedWriter(client.process.stdin)
        client.process.stdin = writer
        client.timeout = 0.1
        guard = threading.Timer(0.75, client.process.kill)
        guard.start()
        started = time.monotonic()
        try:
            value = getattr(client, operation)('tools/call', {'request_key': 'same-original-key', 'payload': 'x' * (1 << 20)})
            result = {'returned': value}
        except BaseException as error:
            result = {'exception': type(error).__name__, 'message': str(error)}
        finally:
            elapsed = time.monotonic() - started
            guard.cancel()
            if client.process.poll() is None:
                client.process.kill()
            client.close()
        observations.append({'operation': operation, 'caller_timeout_seconds': client.timeout,
                             'external_guard_seconds': 0.75, 'elapsed_seconds': elapsed,
                             'writes': writer.writes, 'result': result,
                             'child_reaped': client.process.poll() is not None})
report = {'base_commit': 'b9c685b9bb8d1f2657dc8fd98def0bff0352455d',
          'scope': 'real_server_stops_reading_after_initialization_external_guard_not_transport_deadline',
          'observations': observations}
(root / 'stalled-write-before.json').write_text(json.dumps(report, indent=2) + '\n')
print(json.dumps(report, indent=2))
