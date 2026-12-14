#!/usr/bin/env python3
"""One explicitly configured public completion; no CLI or coordinator tools."""
from __future__ import annotations

import argparse
import datetime
import hashlib
import json
import math
import os
from pathlib import Path
import re
import stat
import sys
import time
import uuid

if __package__ in {None, ''}:
    # Direct -I invocation from an unrelated working directory.
    sys.path.insert(0, str(Path(__file__).resolve().parent))
    import openai_chat as protocol
else:
    from . import openai_chat as protocol


PROFILE = 'hepta.public-completion.openai.v1'
CONFIG_SCHEMA = 'hepta.public_completion_config.v1'
PLAN_SCHEMA = 'hepta.public_completion_plan.v1'
RESULT_SCHEMA = 'hepta.public_completion_observation.v1'
MAX_CONFIG_BYTES = 65536
MAX_RESULT_BYTES = 65536
MAX_TOKENS = 8192
MAX_WALL_SECONDS = 60
EXPECTED = {'assembly': 'READY'}
PUBLIC_MESSAGES = (
    ('developer', 'Return only the exact JSON object {"assembly":"READY"}. '
                  'Do not request tools or include any other text.'),
    ('user', 'This is a public, fixed capability observation. Return {"assembly":"READY"}.'),
)
ERRORS = {
    'E_PUBLIC_CONFIG': 'Explicit bounded configuration with one exact dated OpenAI revision is required.',
    'E_PUBLIC_PLAN': 'Execution requires the exact prepared plan SHA256.',
    'E_PUBLIC_KEY': 'An explicit OPENAI_API_KEY environment variable is required.',
    'E_PUBLIC_INPUT_BUDGET': 'The input admission reservation does not fit the explicit budget.',
    'E_PUBLIC_RESPONSE': 'The response is not one complete tool-free public completion.',
    'E_PUBLIC_USAGE': 'Complete, internally consistent server usage is required.',
    'E_PUBLIC_MODEL': 'The response model differs from the explicitly configured revision.',
    'E_PUBLIC_REQUEST_ID': 'A valid server request ID is required.',
    'E_PUBLIC_TOKEN_BUDGET': 'The full reported usage exceeds the explicit token budget.',
    'E_PUBLIC_WALL_BUDGET': 'The fixed wall deadline expired; no successful observation is accepted.',
    'E_PUBLIC_SECRET': 'Credential material was withheld.',
    'E_PUBLIC_INTERNAL': 'The operation stopped after an internal failure.',
    'E_PUBLIC_OUTPUT': 'The complete bounded result could not be written.',
}


class PublicCompletionError(Exception):
    def __init__(self, code):
        self.code = code
        super().__init__(ERRORS[code])


def fail(code):
    raise PublicCompletionError(code)


def digest(data):
    return hashlib.sha256(data).hexdigest()


def _stable_bytes(path, maximum):
    """Read one regular non-symlink file, holding and rechecking the same FD."""
    flags = os.O_RDONLY | getattr(os, 'O_CLOEXEC', 0) | getattr(os, 'O_NOFOLLOW', 0)
    # O_NOFOLLOW is required for this explicitly POSIX entrypoint.
    if not getattr(os, 'O_NOFOLLOW', 0):
        fail('E_PUBLIC_CONFIG')
    fd = os.open(path, flags)
    try:
        before = os.fstat(fd)
        if not stat.S_ISREG(before.st_mode) or not 0 < before.st_size <= maximum:
            fail('E_PUBLIC_CONFIG')
        chunks, total = [], 0
        while True:
            part = os.read(fd, min(65536, maximum + 1 - total))
            if not part:
                break
            chunks.append(part)
            total += len(part)
            if total > maximum:
                fail('E_PUBLIC_CONFIG')
        after = os.fstat(fd)
        named = os.stat(path, follow_symlinks=False)
        fields = ('st_dev', 'st_ino', 'st_mode', 'st_uid', 'st_gid',
                  'st_nlink', 'st_size', 'st_mtime_ns', 'st_ctime_ns')
        identity = lambda value: tuple(getattr(value, field) for field in fields)
        if identity(before) != identity(after) or identity(after) != identity(named):
            fail('E_PUBLIC_CONFIG')
        data = b''.join(chunks)
        if len(data) != before.st_size:
            fail('E_PUBLIC_CONFIG')
        return data
    finally:
        os.close(fd)


def load_config(path):
    try:
        raw = _stable_bytes(path, MAX_CONFIG_BYTES)
        value = protocol.parse_json(raw.decode('utf-8', 'strict'))
    except (OSError, UnicodeError, protocol.AdapterError, ValueError):
        fail('E_PUBLIC_CONFIG')
    return validate_config(value)


def validate_config(value):
    if (not isinstance(value, dict)
            or set(value) != {'schema', 'model', 'budget'}
            or value['schema'] != CONFIG_SCHEMA):
        fail('E_PUBLIC_CONFIG')
    model = value['model']
    if (not isinstance(model, dict) or set(model) != {'provider', 'name', 'revision'}
            or model['provider'] != 'openai'
            or any(not isinstance(model[k], str)
                   or not re.fullmatch(r'[A-Za-z0-9][A-Za-z0-9._-]{0,127}', model[k])
                   for k in ('name', 'revision'))):
        fail('E_PUBLIC_CONFIG')
    # Same exact-revision rule as the old adapter; this is a separate one-model
    # contract, not a relaxation of its two-model crossfile study requirement.
    match = re.fullmatch(r'.+-(\d{4}-\d{2}-\d{2})', model['revision'])
    if not match:
        fail('E_PUBLIC_CONFIG')
    try:
        datetime.date.fromisoformat(match[1])
    except ValueError:
        fail('E_PUBLIC_CONFIG')
    budget = value['budget']
    if (not isinstance(budget, dict)
            or set(budget) != {'input_tokens', 'output_tokens', 'total_tokens', 'wall_seconds'}
            or any(type(budget[k]) is not int or not 1 <= budget[k] <= MAX_TOKENS
                   for k in ('input_tokens', 'output_tokens', 'total_tokens'))
            or budget['input_tokens'] > budget['total_tokens']
            or budget['output_tokens'] > budget['total_tokens']
            or type(budget['wall_seconds']) not in (int, float)
            or not math.isfinite(budget['wall_seconds'])
            or not 0 < budget['wall_seconds'] <= MAX_WALL_SECONDS):
        fail('E_PUBLIC_CONFIG')
    return json.loads(protocol.canonical(value))


def source_identity():
    paths = {
        'public_completion_v1.py': Path(__file__).resolve(),
        'openai_chat.py': Path(protocol.__file__).resolve(),
    }
    return {name: {'bytes': len(raw), 'sha256': digest(raw)}
            for name, path in paths.items()
            for raw in [_stable_bytes(path, MAX_CONFIG_BYTES)]}


def payload_for(config):
    messages = [{'role': role, 'content': content} for role, content in PUBLIC_MESSAGES]
    # Reuses the old byte-reservation convention. It is NOT a tokenizer proof.
    reservation = len(protocol.canonical({'messages': messages})) + 512 + 64 * len(messages)
    budget = config['budget']
    if reservation > budget['input_tokens'] or reservation >= budget['total_tokens']:
        fail('E_PUBLIC_INPUT_BUDGET')
    payload = {
        'model': config['model']['revision'], 'messages': messages,
        'max_completion_tokens': min(budget['output_tokens'], budget['total_tokens'] - reservation),
        'n': 1, 'stream': False, 'store': False,
    }
    # In particular, no tools, tool_choice, functions, files, paths or skills.
    return payload, reservation


def prepare(config):
    config = validate_config(config)
    payload, reservation = payload_for(config)
    plan = {
        'schema': PLAN_SCHEMA, 'profile': PROFILE, 'status': 'PREPARED_ONLY',
        'model': config['model'], 'budget': config['budget'],
        'config_canonical_sha256': digest(protocol.canonical(config)),
        'payload_canonical_sha256': digest(protocol.canonical(payload)),
        'public_messages_sha256': digest(protocol.canonical(payload['messages'])),
        'source_files': source_identity(),
        'endpoint': protocol.ENDPOINT,
        'limits': {
            'request_attempts': 1, 'automatic_retries': 0,
            'http_request_bytes': protocol.MAX_JSON_BYTES,
            'http_response_bytes': protocol.MAX_JSON_BYTES,
            'usage_bytes': protocol.MAX_USAGE_BYTES,
            'result_bytes': MAX_RESULT_BYTES,
        },
        'input_admission_reservation': reservation,
        'reservation_is_tokenizer_bound': False,
        'model_calls_started': 0, 'key_presence_checked': False,
        'tools_in_payload': False, 'coordinator_required': False,
        'original_cli_pilot_status': 'HOLD_UNCHANGED',
    }
    return {**plan, 'plan_sha256': digest(protocol.canonical(plan))}


def _receipt(response, pending, config):
    if response.get('model') != config['model']['revision']:
        fail('E_PUBLIC_MODEL')
    if not protocol.opaque(pending.get('request_id')):
        fail('E_PUBLIC_REQUEST_ID')
    usage = response.get('usage')
    if (not protocol.valid_usage_object(usage)
            or len(protocol.canonical(usage)) > protocol.MAX_USAGE_BYTES
            or any(not protocol.token_integer(usage.get(k))
                   for k in ('prompt_tokens', 'completion_tokens', 'total_tokens'))
            or usage['prompt_tokens'] + usage['completion_tokens'] != usage['total_tokens']
            or usage['total_tokens'] == 0):
        fail('E_PUBLIC_USAGE')
    return {
        'request_id': pending['request_id'], 'model': dict(config['model']),
        'input_tokens': usage['prompt_tokens'],
        'output_tokens': usage['completion_tokens'],
        'total_tokens': usage['total_tokens'],
        'raw_usage': json.loads(protocol.canonical(usage)),
    }


def _answer(response):
    choices = response.get('choices')
    if (response.get('object') != 'chat.completion'
            or not isinstance(choices, list) or len(choices) != 1
            or not isinstance(choices[0], dict)
            or type(choices[0].get('index')) is not int or choices[0]['index'] != 0
            or choices[0].get('finish_reason') != 'stop'
            or not isinstance(choices[0].get('message'), dict)):
        fail('E_PUBLIC_RESPONSE')
    message = choices[0]['message']
    if (message.get('role') != 'assistant' or message.get('refusal') is not None
            or 'tool_calls' in message or 'function_call' in message
            or not isinstance(message.get('content'), str)):
        fail('E_PUBLIC_RESPONSE')
    try:
        value = protocol.parse_json(message['content'])
    except protocol.AdapterError:
        fail('E_PUBLIC_RESPONSE')
    if value != EXPECTED or not isinstance(value, dict):
        fail('E_PUBLIC_RESPONSE')
    return dict(EXPECTED)


def _observe(config, plan, *, transport, environment, clock, offline_test):
    started = clock()
    deadline = started + config['budget']['wall_seconds']
    payload, _ = payload_for(config)
    result = {
        'schema': RESULT_SCHEMA, 'profile': PROFILE, 'status': 'HOLD',
        'evidence_mode': 'OFFLINE_TEST_ONLY' if offline_test else 'LIVE_API',
        'plan_sha256': plan['plan_sha256'], 'model': config['model'],
        'config_canonical_sha256': plan['config_canonical_sha256'],
        'payload_canonical_sha256': plan['payload_canonical_sha256'],
        'source_files': plan['source_files'], 'budget': config['budget'],
        'transport_attempts': 0, 'complete_response_observed': False,
        'provider_usage': None, 'usage_complete': False,
        'cost_status': 'NOT_REQUESTED', 'answer': None,
        'provider_response_accepted': False, 'offline_response_validated': False,
        'monetary_cost': None, 'independent_billing_attestation': False,
        'original_http_wire_bytes_retained': False,
        'original_cli_pilot_status': 'HOLD_UNCHANGED',
    }
    key, pending = None, None
    try:
        key = environment.get('OPENAI_API_KEY')
        if not protocol.opaque(key, 8192):
            fail('E_PUBLIC_KEY')
        if key.encode() in protocol.canonical({'config': config, 'payload': payload}):
            fail('E_PUBLIC_SECRET')
        if clock() >= deadline:
            fail('E_PUBLIC_WALL_BUDGET')
        pending = {'client_request_id': 'hepta-public-' + str(uuid.uuid4()),
                   'request_id': None, 'receipt_verified': False}
        result['transport_attempts'] = 1
        result['cost_status'] = 'UNKNOWN'
        response = transport.request(payload, key, deadline, pending)
        if not isinstance(response, dict):
            fail('E_PUBLIC_RESPONSE')
        if key.encode() in protocol.canonical(response):
            fail('E_PUBLIC_SECRET')
        result['complete_response_observed'] = True
        result['parsed_response_canonical_sha256'] = digest(protocol.canonical(response))
        receipt = _receipt(response, pending, config)
        # Preserve all valid server usage before any budget/content rejection.
        result['provider_usage'] = receipt
        result['usage_complete'] = True
        result['cost_status'] = 'OFFLINE_TEST_USAGE_ONLY' if offline_test else 'SERVER_USAGE_RECORDED'
        pending['receipt_verified'] = True
        if any(receipt[k] > config['budget'][k]
               for k in ('input_tokens', 'output_tokens', 'total_tokens')):
            fail('E_PUBLIC_TOKEN_BUDGET')
        result['answer'] = _answer(response)
        if clock() >= deadline:
            fail('E_PUBLIC_WALL_BUDGET')
        if offline_test:
            result['status'] = 'OFFLINE_TEST_VALIDATED'
            result['offline_response_validated'] = True
        else:
            result['status'] = 'COMPLETE'
            result['provider_response_accepted'] = True
    except (PublicCompletionError, protocol.AdapterError) as error:
        result['error'] = {'code': error.code,
                           'message': (ERRORS if isinstance(error, PublicCompletionError)
                                       else protocol.ERRORS)[error.code]}
    except Exception:
        result['error'] = {'code': 'E_PUBLIC_INTERNAL', 'message': ERRORS['E_PUBLIC_INTERNAL']}
    if pending is not None:
        result['request_observation'] = pending
    elapsed = clock() - started
    result['elapsed_seconds'] = elapsed
    if clock() >= deadline:
        result['status'] = 'HOLD'
        result['provider_response_accepted'] = False
        result['offline_response_validated'] = False
        result['error'] = {'code': 'E_PUBLIC_WALL_BUDGET', 'message': ERRORS['E_PUBLIC_WALL_BUDGET']}
    if key and key.encode() in protocol.canonical(result):
        result = {'schema': RESULT_SCHEMA, 'profile': PROFILE, 'status': 'HOLD',
                  'evidence_mode': 'OFFLINE_TEST_ONLY' if offline_test else 'LIVE_API',
                  'error': {'code': 'E_PUBLIC_SECRET', 'message': ERRORS['E_PUBLIC_SECRET']},
                  'usage_complete': False, 'cost_status': 'UNKNOWN',
                  'transport_attempts': result['transport_attempts']}
    return result, deadline


def exercise_offline(config, transport, *, environment, clock=time.monotonic):
    """Test seam only: every accepted injected response stays OFFLINE_TEST_ONLY."""
    config = validate_config(config)
    plan = prepare(config)
    return _observe(config, plan, transport=transport, environment=environment,
                    clock=clock, offline_test=True)[0]


def execute(config, expected_plan_sha256, *, clock=time.monotonic):
    """Only the explicit CLI execution branch calls this live transport path."""
    config = validate_config(config)
    plan = prepare(config)
    if (not isinstance(expected_plan_sha256, str)
            or not re.fullmatch('[0-9a-f]{64}', expected_plan_sha256)
            or expected_plan_sha256 != plan['plan_sha256']):
        fail('E_PUBLIC_PLAN')
    return _observe(config, plan, transport=protocol.OpenAITransport(clock=clock),
                    environment=os.environ, clock=clock, offline_test=False)


def _write_result(result, *, deadline=None, clock=time.monotonic, stream=None):
    stream = sys.stdout.buffer if stream is None else stream
    data = protocol.canonical(result) + b'\n'
    if len(data) > MAX_RESULT_BYTES:
        fail('E_PUBLIC_OUTPUT')
    if deadline is not None and clock() >= deadline:
        result = {'schema': RESULT_SCHEMA, 'profile': PROFILE, 'status': 'HOLD',
                  'error': {'code': 'E_PUBLIC_WALL_BUDGET', 'message': ERRORS['E_PUBLIC_WALL_BUDGET']},
                  'prior_observation': result}
        data = protocol.canonical(result) + b'\n'
        if len(data) > MAX_RESULT_BYTES:
            fail('E_PUBLIC_OUTPUT')
    if stream.write(data) != len(data):
        fail('E_PUBLIC_OUTPUT')
    stream.flush()
    if deadline is not None and clock() >= deadline:
        # A late COMPLETE line never licenses acceptance: consumers also require
        # exit zero and complete EOF with no later failure record.
        stream.write(protocol.canonical({
            'schema': RESULT_SCHEMA, 'profile': PROFILE, 'kind': 'late_failure',
            'status': 'HOLD', 'error': {'code': 'E_PUBLIC_WALL_BUDGET',
                                      'message': ERRORS['E_PUBLIC_WALL_BUDGET']},
        }) + b'\n')
        stream.flush()
        return 2
    return 0 if result.get('status') in {'PREPARED_ONLY', 'COMPLETE'} else 2


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--config', required=True, help='Explicit public JSON configuration, never a credential file')
    parser.add_argument('--execute', action='store_true', help='Explicitly authorize one live request under the prepared plan')
    parser.add_argument('--expect-plan-sha256', help='Required only with --execute; exact prepare output identity')
    args = parser.parse_args(argv)
    deadline = None
    try:
        if args.execute != (args.expect_plan_sha256 is not None):
            fail('E_PUBLIC_PLAN')
        config = load_config(args.config)
        if args.execute:
            result, deadline = execute(config, args.expect_plan_sha256)
        else:
            result = prepare(config)
    except (PublicCompletionError, protocol.AdapterError) as error:
        message = (ERRORS if isinstance(error, PublicCompletionError) else protocol.ERRORS)[error.code]
        result = {'schema': RESULT_SCHEMA, 'profile': PROFILE, 'status': 'HOLD',
                  'transport_attempts': 0, 'error': {'code': error.code, 'message': message}}
    except Exception:
        # Do not invent a zero-cost record if an unexpected failure escapes.
        sys.stderr.write('E_PUBLIC_INTERNAL: public completion stopped; details withheld.\n')
        return 2
    try:
        return _write_result(result, deadline=deadline)
    except Exception:
        # Publication failure must not replace a real receipt with zero usage.
        sys.stderr.write('E_PUBLIC_OUTPUT: complete result publication failed.\n')
        return 2



if __name__ == '__main__':
    raise SystemExit(main())
