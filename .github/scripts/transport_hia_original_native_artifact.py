#!/usr/bin/env python3
"""Read one existing Core artifact and retain its exact ZIP bytes in fixed parts."""
from __future__ import annotations
import argparse
import hashlib
import json
import os
from pathlib import Path
import re
import shutil
import sys
import time
from urllib.error import HTTPError
from urllib.parse import urlsplit
from urllib.request import HTTPRedirectHandler, Request, build_opener

REPOSITORY = 'TrillionniumFoundation/Hepta'
SOURCE = 'cc5541adf0df073aec3aee7b365f927320466792'
ORIGINAL_RUN = 53267531829
ARTIFACT = 18457861839
ORIGINAL_BYTES = 1768375043
ORIGINAL_SHA256 = '28c4c6fd3d32ad440cbc359c4d4c768e0e953ccabe3c91770c3dc7fad4016c1f'
BRANCH = 'audit/hia-core-s2-native-artifact-5ff1fe7-h72'
PART_BYTES = 64 * 1024 * 1024
PART_COUNT = (ORIGINAL_BYTES + PART_BYTES - 1) // PART_BYTES
API = 'https://api.github.com/repos/' + REPOSITORY
USER_AGENT = 'hia-original-native-artifact-readonly-transport'

def require(value, message):
    if not value:
        raise ValueError(message)

def wire(value):
    return (json.dumps(value, sort_keys=True, indent=2, allow_nan=False) + '\n').encode()

def retain(path, data):
    with path.open('xb') as stream:
        stream.write(data)
        stream.flush()
        os.fsync(stream.fileno())

class NoRedirect(HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return None

def api_request(suffix, token):
    require(suffix.startswith('/actions/'), 'fixed Actions GET path required')
    return Request(API + suffix, headers={
        'Authorization': 'Bearer ' + token,
        'Accept': 'application/vnd.github+json',
        'X-GitHub-Api-Version': '2022-11-28',
        'User-Agent': USER_AGENT,
    }, method='GET')

def metadata(suffix, token):
    with build_opener(NoRedirect()).open(api_request(suffix, token), timeout=60) as response:
        require(response.status == 200, 'metadata GET did not return 200')
        data = response.read(2 * 1024 * 1024 + 1)
    require(len(data) <= 2 * 1024 * 1024, 'metadata exceeds fixed bound')
    value = json.loads(data)
    require(type(value) is dict, 'metadata object required')
    return value, data

def check_original(run, artifact):
    require(run.get('id') == ORIGINAL_RUN and run.get('run_attempt') == 1,
            'original run identity or attempt differs')
    require(run.get('head_sha') == SOURCE and run.get('head_branch') == 'main',
            'original run source differs')
    require(run.get('status') == 'completed' and run.get('conclusion') == 'success',
            'original run is not completed successfully')
    require(run.get('path') == '.github/workflows/hia-core.yml',
            'original workflow path differs')
    require(artifact.get('id') == ARTIFACT and artifact.get('expired') is False,
            'original artifact identity or availability differs')
    require(artifact.get('name') == 'hia-core-native-' + SOURCE + '-1',
            'original artifact name differs')
    require(artifact.get('size_in_bytes') == ORIGINAL_BYTES
            and artifact.get('digest') == 'sha256:' + ORIGINAL_SHA256,
            'original artifact byte commitment differs')
    bound = artifact.get('workflow_run', {})
    require(bound.get('id') == ORIGINAL_RUN and bound.get('head_sha') == SOURCE
            and bound.get('head_branch') == 'main', 'artifact is not bound to the original run')

def redirected_request(location):
    require(type(location) is str and len(location) <= 16384, 'invalid artifact redirect')
    parsed = urlsplit(location)
    require(parsed.scheme == 'https' and parsed.hostname and not parsed.username
            and not parsed.password and not parsed.fragment, 'invalid HTTPS artifact redirect')
    host = parsed.hostname.lower()
    allowed = (host.endswith('.blob.core.windows.net')
               or host.endswith('.actions.githubusercontent.com')
               or host.endswith('.githubusercontent.com')
               or re.fullmatch(r'[a-z0-9.-]+\.s3[.-][a-z0-9.-]+\.amazonaws\.com', host))
    require(allowed, 'artifact redirect host is outside the official storage domains')
    # The standard repository token is used only for api.github.com.
    return Request(location, headers={'User-Agent': USER_AGENT}, method='GET')

def artifact_stream(token):
    opener = build_opener(NoRedirect())
    try:
        response = opener.open(api_request('/actions/artifacts/' + str(ARTIFACT) + '/zip', token), timeout=60)
        require(response.status == 200, 'artifact GET did not return 200')
        return response
    except HTTPError as error:
        require(error.code == 302, 'artifact GET did not return a supported redirect')
        location = error.headers.get('Location')
        error.close()
    request = redirected_request(location)
    response = opener.open(request, timeout=60)
    require(response.status == 200, 'storage GET did not return 200')
    return response

def split_stream(source, output, expected_bytes, expected_digest, part_bytes):
    require(type(expected_bytes) is int and expected_bytes > 0
            and type(part_bytes) is int and part_bytes > 0, 'positive fixed lengths required')
    require(re.fullmatch('[0-9a-f]{64}', expected_digest), 'complete SHA-256 required')
    overall = hashlib.sha256()
    offset = 0
    parts = []
    while offset < expected_bytes:
        index = len(parts)
        wanted = min(part_bytes, expected_bytes - offset)
        name = 'part-' + str(index).zfill(3) + '.bin'
        target = output / name
        actual = 0
        digest = hashlib.sha256()
        with target.open('xb') as stream:
            while actual < wanted:
                block = source.read(min(4 * 1024 * 1024, wanted - actual))
                require(type(block) is bytes and block, 'original artifact ended before its fixed length')
                require(len(block) <= wanted - actual, 'source returned more bytes than requested')
                stream.write(block)
                digest.update(block)
                overall.update(block)
                actual += len(block)
            stream.flush()
            os.fsync(stream.fileno())
        parts.append({'index': index, 'path': name, 'offset': offset,
                      'bytes': actual, 'sha256': digest.hexdigest()})
        offset += actual
    require(source.read(1) == b'', 'original artifact exceeds its fixed length')
    require(overall.hexdigest() == expected_digest, 'original complete ZIP SHA-256 differs')
    return parts

def admitted_environment(environment):
    require(environment.get('GITHUB_REPOSITORY') == REPOSITORY, 'repository differs')
    require(environment.get('GITHUB_EVENT_NAME') == 'push', 'only the fixed push event is supported')
    require(environment.get('GITHUB_REF') == 'refs/heads/' + BRANCH, 'transport branch differs')
    require(environment.get('GITHUB_RUN_ATTEMPT') == '1', 'a repeated attempt is not admitted')
    require(re.fullmatch('[0-9a-f]{40}', environment.get('GITHUB_SHA', '')), 'carrier commit is missing')
    require(re.fullmatch('[0-9]+', environment.get('GITHUB_RUN_ID', '')), 'transport run is missing')
    event = json.loads(Path(environment['GITHUB_EVENT_PATH']).read_bytes())
    require(event.get('ref') == 'refs/heads/' + BRANCH and event.get('forced') is False
            and event.get('deleted') is False, 'forced, deleted, or mismatched push')
    require(event.get('after') == environment['GITHUB_SHA'], 'push source differs from the carrier')
    return {k: environment[k] for k in ('GITHUB_REPOSITORY', 'GITHUB_EVENT_NAME', 'GITHUB_REF',
                                       'GITHUB_SHA', 'GITHUB_RUN_ID', 'GITHUB_RUN_ATTEMPT')}

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output', required=True, type=Path)
    args = parser.parse_args()
    context = admitted_environment(os.environ)
    token = os.environ.get('GITHUB_TOKEN')
    require(type(token) is str and bool(token), 'standard repository read token is missing')
    temp = Path(os.environ['RUNNER_TEMP']).resolve(strict=True)
    output = args.output
    require(output.is_absolute() and output.parent == temp
            and output.name == 'hia-core-original-native-' + context['GITHUB_RUN_ID'] + '-1',
            'fresh runner temporary output required')
    require(shutil.disk_usage(temp).free >= ORIGINAL_BYTES + 256 * 1024 * 1024,
            'insufficient temporary space for the original archive parts')
    output.mkdir(mode=0o700)
    parts_dir = output / 'parts'
    parts_dir.mkdir(mode=0o700)
    started = time.monotonic()
    report = {'schema': 'hepta.original-native-artifact-transport.v1',
              'status': 'FAIL', 'source': SOURCE, 'original_run': ORIGINAL_RUN,
              'original_artifact': ARTIFACT, 'original_bytes': ORIGINAL_BYTES,
              'original_sha256': ORIGINAL_SHA256, 'transport': context,
              'product_executions': 0, 'ref_mutations': 0, 'parts': []}
    try:
        run, run_raw = metadata('/actions/runs/' + str(ORIGINAL_RUN), token)
        artifact, artifact_raw = metadata('/actions/artifacts/' + str(ARTIFACT), token)
        retain(output / 'original-run-before.json', run_raw)
        retain(output / 'original-artifact-before.json', artifact_raw)
        check_original(run, artifact)
        with artifact_stream(token) as source:
            report['parts'] = split_stream(source, parts_dir, ORIGINAL_BYTES, ORIGINAL_SHA256, PART_BYTES)
        require(len(report['parts']) == PART_COUNT == 27, 'fixed part count differs')
        run, run_raw = metadata('/actions/runs/' + str(ORIGINAL_RUN), token)
        artifact, artifact_raw = metadata('/actions/artifacts/' + str(ARTIFACT), token)
        retain(output / 'original-run-after.json', run_raw)
        retain(output / 'original-artifact-after.json', artifact_raw)
        check_original(run, artifact)
        report['status'] = 'PASS_ORIGINAL_ZIP_BYTES_RETAINED'
    except BaseException as error:
        # Error messages and redirected URLs may contain private signed queries.
        report['error_type'] = type(error).__name__
        if isinstance(error, HTTPError):
            report['http_status'] = error.code
    finally:
        report['elapsed_seconds'] = time.monotonic() - started
        retain(output / 'MANIFEST.json', wire(report))
        print(json.dumps({k: report[k] for k in ('status','original_artifact','original_bytes',
                                               'original_sha256','elapsed_seconds')}, sort_keys=True))
    return 0 if report['status'] == 'PASS_ORIGINAL_ZIP_BYTES_RETAINED' else 1

if __name__ == '__main__':
    raise SystemExit(main())
