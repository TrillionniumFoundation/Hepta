"""Isolated discovery-only onboarding endpoint over the actual HIA domain service.

This adapter is not MCP and does not exercise the deployed Rust process owner.
The experiment agent can read only --registry, tool responses, and its own files.
"""
from datetime import datetime, timezone
from hashlib import sha256
import json
import os
from pathlib import Path
import platform
import subprocess
import sys
import time
import uuid

SOURCE = Path('/tmp/hia-mcp-discovery-cec2f540')
EXPECTED_HEAD = 'b01c3587d94d6d5383b11e138d0761c114bfb9bc'
ROOT = Path('/tmp/hia-discovery-endpoint-cec2f540')
sys.dont_write_bytecode = True


def source_identity():
    head = subprocess.check_output(['git', 'rev-parse', 'HEAD'], cwd=SOURCE, text=True).strip()
    if head != EXPECTED_HEAD:
        raise RuntimeError('source HEAD differs before operation')
    subprocess.run(['git', 'diff', '--quiet', 'HEAD', '--'], cwd=SOURCE, check=True)
    paths = ('hepta/hia_agent_service.py', 'docs/HIA_AGENT_NATIVE_TOOL_CATALOG.json',
             'docs/HIA_SELFHOST_CORE_SUPPORT.json')
    return {'git_head': head, 'sha256': {p: sha256((SOURCE/p).read_bytes()).hexdigest() for p in paths}}


def main():
    before = source_identity()
    if sys.argv[1:] == ['--registry']:
        catalog = json.loads((SOURCE/'docs/HIA_AGENT_NATIVE_TOOL_CATALOG.json').read_bytes())
        print(json.dumps({'scope': 'isolated actual HIAAgentService; not live MCP or selected native owner',
            'entry': 'Send one JSON object {tool, arguments} on stdin to this same script.',
            'source': before, 'tools': [
                {'name': t['name'], 'description': t['description'],
                 'inputSchema': t['inputSchema'] if t['name'] in ('hia_describe', 'hia_read') else 'opaque; discover the complete schema through published resources'}
                for t in catalog['tools']]}, indent=2))
        return 0
    if sys.argv[1:]:
        raise RuntimeError('only --registry or one stdin request is accepted')
    if any(name.startswith('HEPTA_HIA_') for name in os.environ):
        raise RuntimeError('unconfigured HIA selection environment is prohibited for this local experiment')
    raw = sys.stdin.buffer.read(8*1024*1024+1)
    if len(raw) > 8*1024*1024:
        raise RuntimeError('request too large')
    request = json.loads(raw)
    if set(request) != {'tool', 'arguments'}:
        raise RuntimeError('expected exactly tool and arguments')
    if request['tool'] in ('hia_adopt', 'hia_rollback'):
        raise RuntimeError('experiment scope ends at evaluation; no adoption or rollback requested')
    operation = datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%S.%fZ')+'-'+uuid.uuid4().hex
    evidence = ROOT/'logs'/operation
    evidence.mkdir()
    (evidence/'request.json').write_bytes(raw)
    record = {'schema': 'hia-audit.discovery-cold-local-call.v1',
              'scope': 'isolated actual domain service, not MCP transport',
              'operation_id': operation, 'started_at': datetime.now(timezone.utc).isoformat(),
              'python': platform.python_version(), 'source_before': before,
              'request_sha256': sha256(raw).hexdigest(), 'state': 'started'}
    (evidence/'observation.json').write_text(json.dumps(record, indent=2)+'\n')
    sys.path.insert(0, str(SOURCE))
    from hepta.hia_agent_service import HIAAgentService
    started = time.monotonic_ns()
    service = None
    try:
        service = HIAAgentService(ROOT/'state', artifact_roots=(ROOT/'inputs',))
        response = service.call(request['tool'], request['arguments'])
        output = json.dumps(response, ensure_ascii=False, indent=2)+'\n'
        (evidence/'response.json').write_text(output)
        record.update(state='returned', source_after=source_identity(),
                      response_sha256=sha256(output.encode()).hexdigest())
        if record['source_after'] != before:
            raise RuntimeError('source identity changed during operation')
        sys.stdout.write(output)
    except BaseException as exc:
        record.update(state='unknown', exception=type(exc).__name__, message=str(exc))
        raise
    finally:
        if service is not None:
            service.close()
        record.update(elapsed_ns=str(time.monotonic_ns()-started),
                      finished_at=datetime.now(timezone.utc).isoformat())
        (evidence/'observation.json').write_text(json.dumps(record, indent=2)+'\n')
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
