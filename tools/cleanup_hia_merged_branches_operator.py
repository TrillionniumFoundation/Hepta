"""Explicit operator entry for the same six-ref atomic cleanup.

Use only the operator account's normally configured Git credential transport and
anonymous GET requests to this fixed public repository. Never discover a token,
emulate GitHub Actions, broaden the six ref domain, or retry a mutating push.
The original audit, complete PR pagination, leases, atomic push and independent
terminal observations are retained in private function namespaces.
"""
from __future__ import annotations

import ast
from copy import deepcopy
from hashlib import sha256
import os
from pathlib import Path
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[1]
if __package__ in (None, ''):
    sys.path.insert(0, str(ROOT))
from tools import cleanup_hia_merged_branches as original

SELF = 'tools/cleanup_hia_merged_branches_operator.py'
EXECUTED_SOURCE = Path(__file__).read_bytes()
ORIGINAL_PIN = (26182, 'd746dd84b8990de633b845cae119b7d0c9f1f1da65f7338410ad0d771154e0db')
require = original.require


def retained_source(source=ROOT):
    raw = (Path(source) / original.SELF).read_bytes()
    require((len(raw), sha256(raw).hexdigest()) == ORIGINAL_PIN
            and raw == Path(original.__file__).read_bytes(),
            'complete original six-branch cleanup source differs')
    return raw


def replace_statement(tree, before, after):
    before, after = ast.parse(before).body, ast.parse(after).body
    dump = lambda value: ast.dump(value, include_attributes=False)
    hits = []
    for node in ast.walk(tree):
        for _, items in ast.iter_fields(node):
            if type(items) is list:
                for at, item in enumerate(items):
                    if isinstance(item, ast.stmt) and dump(item) == dump(before[0]):
                        require([dump(x) for x in items[at:at + len(before)]] == [dump(x) for x in before],
                                'complete operator selection statement sequence differs')
                        hits.append((items, at))
    require(len(hits) == 1, 'operator selection anchor inventory differs')
    items, at = hits[0]
    items[at:at + len(before)] = deepcopy(after)


def select_function(name, edits, overrides=None, *, owner=None):
    nodes = ast.parse(retained_source()).body
    if owner is not None:
        classes = [node for node in nodes if isinstance(node, ast.ClassDef) and node.name == owner]
        require(len(classes) == 1, 'original cleanup class inventory differs')
        nodes = classes[0].body
    functions = [node for node in nodes if isinstance(node, ast.FunctionDef) and node.name == name]
    require(len(functions) == 1, 'original cleanup function inventory differs')
    before = ast.Module(body=functions, type_ignores=[])
    selected = deepcopy(before)
    for one, two in edits:
        replace_statement(selected, one, two)
    inverse = deepcopy(selected)
    for one, two in reversed(edits):
        replace_statement(inverse, two, one)
    require(ast.dump(inverse, include_attributes=False) == ast.dump(before, include_attributes=False),
            'complete original cleanup function inverse differs')
    scope = dict(vars(original))
    scope.update({} if overrides is None else overrides)
    exec(compile(ast.fix_missing_locations(selected), '<explicit-operator-six-branch-cleanup>', 'exec'), scope)
    return scope[name]


def authorize_operator(args):
    require(args.reviewed_repository == original.REPOSITORY
            and args.reviewed_main == original.REVIEWED_MAIN
            and args.normal_git_auth is True,
            'explicit reviewed repository/main and normal Git authentication choice required')
    require(os.environ.get('GITHUB_ACTIONS') != 'true'
            and not os.environ.get('HIA_CLEANUP_TOKEN'),
            'operator entry cannot emulate an Actions job or import its token')


def checked_public_repository(value):
    original.checked_repository(value)
    require(value.get('private') is False, 'anonymous operator reads require the fixed public repository')


def git_environment():
    env = original.git_environment()
    env['GCM_INTERACTIVE'] = 'Never'
    return env


def git_read(source, *args):
    result = subprocess.run(['/usr/bin/git', '-C', str(source), '-c', 'core.hooksPath=/dev/null', *args],
                            env=git_environment(), capture_output=True, timeout=60)
    require(result.returncode == 0, 'normal read-only Git observation failed')
    return result.stdout


def checked_matching_refs(rows):
    require(type(rows) is list, 'matching-refs response must be a complete JSON array')
    selected, seen = {}, set()
    for row in rows:
        require(type(row) is dict and type(row.get('ref')) is str
                and row['ref'].startswith('refs/heads/'), 'matching-refs returned another ref domain')
        name = row['ref'][len('refs/heads/'):]
        require(name and name not in seen, 'matching-refs returned a duplicate or empty branch')
        seen.add(name)
        sha = original.checked_ref(name, row)
        if name in {original.MAIN, original.FINALIZATION, *original.CANDIDATES}:
            selected[name] = sha
    require(set(selected) == {original.MAIN, original.FINALIZATION, *original.CANDIDATES},
            'complete eight protected/candidate refs were not observed')
    return selected


class QuotaOpener:
    def __init__(self, audit, opener):
        self.audit, self.opener = audit, opener

    def open(self, request, *, timeout):
        response = self.opener.open(request, timeout=timeout)
        quota = {}
        for field in ('limit', 'remaining', 'reset'):
            value = response.headers.get('X-RateLimit-' + field)
            if value is not None and value.isascii() and value.isdecimal():
                quota[field] = int(value)
        self.audit.report['public_api_quota'] = quota
        return response


class OperatorAudit(original.Audit):
    def __init__(self, source, output, expected_head, apply):
        require((source / SELF).read_bytes() == EXECUTED_SOURCE,
                'executing operator observer differs from its physical source')
        before = retained_source(source)
        require(before == git_read(source, 'show', expected_head + ':' + original.SELF),
                'original cleanup observer differs from the selected Git source')
        initialize = select_function('__init__', (
            ("self.token = os.environ.get('HIA_CLEANUP_TOKEN')", 'self.token = None'),
            ("require(not apply or bool(self.token), 'reviewed Actions job token is required for application')",
             "require(os.environ.get('GITHUB_ACTIONS') != 'true' and not os.environ.get('HIA_CLEANUP_TOKEN'), "
             "'operator cleanup cannot emulate Actions or use a job token')"),
            ('self.opener = urllib.request.build_opener(NoRedirect())',
             'self.opener = QuotaOpener(self, urllib.request.build_opener(NoRedirect()))'),
        ), {'SELF': SELF, 'QuotaOpener': QuotaOpener}, owner='Audit')
        initialize(self, source, output, expected_head, apply)
        self.report.update(execution_context='operator-existing-git-public-api',
                           github_actions_emulated=False, credential_values_discovered=False,
                           api_token_used=False, retained_observer={'path': original.SELF,
                                                                   **original.digest(before)})
        self.save()

    def refs(self, *, missing_candidates=False):
        require(not missing_candidates, 'terminal missing-ref observations remain independent')
        return checked_matching_refs(self.api(original.API_PREFIX + '/git/matching-refs/heads/'))

    def push(self, *, dry_run):
        snapshot = self.report['preflight' if dry_run else 'immediate_preflight']
        require(snapshot['refs'][original.FINALIZATION] == self.report['expected_source_head'],
                'operator source is not the exact current published finalization head')
        if not dry_run:
            # Preserve each original independent post-read, plus one spare PR page.
            pages = snapshot['open_pr_count'] // 100 + 1
            post_reads = 2 + 3 * len(original.CANDIDATES) + pages + 1
            quota = self.report.get('public_api_quota', {})
            require(type(quota.get('remaining')) is int and quota['remaining'] >= post_reads + 1,
                    'public API remaining quota cannot cover complete terminal observations')
            self.report['terminal_api_reads_budget'] = post_reads
            self.report['public_api_quota_not_reserved'] = True
        selected = select_function('push', ((
            "row = {'argv': ['/usr/bin/git', '-C', str(self.source), *args], 'dry_run': dry_run, "
            "'started_utc': datetime.now(timezone.utc).isoformat(), 'terminal': False, 'uncertain': False}",
            "row = {'argv': ['/usr/bin/git', '-C', str(self.source), '-c', 'core.hooksPath=/dev/null', *args], "
            "'dry_run': dry_run, 'started_utc': datetime.now(timezone.utc).isoformat(), "
            "'terminal': False, 'uncertain': False}"),),
            {'git_environment': git_environment}, owner='Audit')
        return selected(self, dry_run=dry_run)


def main():
    selected = select_function('main', (
        ("parser.add_argument('--apply', action='store_true')",
         "parser.add_argument('--apply', action='store_true')\n"
         "parser.add_argument('--reviewed-repository', required=True)\n"
         "parser.add_argument('--reviewed-main', required=True)\n"
         "parser.add_argument('--normal-git-auth', action='store_true')"),
        ("if args.apply:\n"
         "    require(os.environ.get('GITHUB_ACTIONS') == 'true'\n"
         "        and os.environ.get('GITHUB_REPOSITORY') == REPOSITORY\n"
         "        and os.environ.get('GITHUB_REF') == 'refs/heads/' + FINALIZATION\n"
         "        and os.environ.get('GITHUB_SHA') == args.expected_head\n"
         "        and os.environ.get('GITHUB_EVENT_NAME') in ('push', 'workflow_dispatch'),\n"
         "        'application is restricted to the reviewed finalization Actions job')",
         'authorize_operator(args)'),
    ), {'__doc__': __doc__, '__file__': __file__, 'Audit': OperatorAudit,
        'authorize_operator': authorize_operator, 'checked_repository': checked_public_repository,
        'git_read': git_read})
    return selected()


if __name__ == '__main__':
    main()
