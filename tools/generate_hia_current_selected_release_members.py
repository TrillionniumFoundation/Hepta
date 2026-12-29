"""Author the explicit 201-member table from six current owner sources.

The source-view owner retains the two original author reports and their six
outputs. This author checks the actual inputs and changes only the two owner
rows; the canonical module names inside all six HIA sources remain unchanged.
"""
from __future__ import annotations

import argparse
from hashlib import sha256
import json
import os
from pathlib import Path
import stat

from tools import generate_hia_current_release_member_sources as members
from tools.hia_release_source_plan import parse, read_regular, write_author_output

ROOT = Path(__file__).resolve().parents[1]
PARTS = ('owner', 'dag', 'owner_packer')
SCHEMA = 'hepta.hia.current-selected-release-member-source.v1'


def require(value, message):
    if not value:
        raise ValueError(message)


def pin(path, raw):
    return {'path': str(path), 'bytes': len(raw), 'sha256': sha256(raw).hexdigest()}


class Captures:
    def __init__(self):
        self.files = {}
        self.directories = {}

    def read(self, path, limit=64 << 20):
        path = Path(path)
        found = read_regular(path, limit)
        if path in self.files:
            require(found == self.files[path], 'previously captured input changed')
        self.files[path] = found
        return found[0]

    def directory(self, path):
        path = Path(path)
        value = path.lstat()
        identity = tuple(getattr(value, field) for field in
                         ('st_dev', 'st_ino', 'st_mode', 'st_nlink', 'st_uid', 'st_gid',
                          'st_size', 'st_mtime_ns', 'st_ctime_ns'))
        observed = (identity, tuple(sorted(p.name for p in path.iterdir())))
        if path in self.directories:
            require(observed == self.directories[path], 'owner source directory changed')
        self.directories[path] = observed
        return observed[1]

    def close(self):
        for path, original in self.files.items():
            require(read_regular(path, 64 << 20) == original,
                    'complete selected-member input or physical identity changed: ' + str(path))
        for path in tuple(self.directories):
            self.directory(path)


def ordinary_directory(path):
    path = Path(path)
    require(path.is_absolute() and path.resolve(strict=True) == path,
            'canonical absolute directory required')
    value = path.lstat()
    require(stat.S_ISDIR(value.st_mode) and value.st_uid == os.geteuid()
            and value.st_mode & 0o022 == 0, 'owned ordinary directory required')
    return path


def independent(left, right):
    return not (left == right or left in right.parents or right in left.parents)


def selected_table(root, release_output, worker_output, source_plan):
    """Return table bytes only after admitting every complete source input."""
    from hepta.hia_agent_assembly import assemble_program, render_assembly

    root = ordinary_directory(root)
    release_output = ordinary_directory(release_output)
    worker_output = ordinary_directory(worker_output)
    require(independent(root, release_output) and independent(root, worker_output)
            and independent(release_output, worker_output),
            'two independent current owner source directories required')
    capture = Captures()
    try:
        plan_raw = capture.read(source_plan, 16384)
        plan = parse(plan_raw)
        require(plan.member_recipe == members.SELECTED_TABLE,
                'source plan must explicitly select the current member table')
        historical = capture.read(root / members.HISTORICAL_TABLE, 65536)
        current = capture.read(root / members.CURRENT_TABLE, 65536)
        original_rows = members.parse_table(current, 201)
        rows = members.selected_rows(historical, current)
        dynamic = {}
        canonical = {}
        directory_rows = {}
        for stem, canonical_stem, directory in (
                ('current_release', 'release', release_output),
                ('current_worker_install', 'worker_install', worker_output)):
            expected = {stem + '_' + part + '.hepta' for part in PARTS}
            actual = set(capture.directory(directory))
            require(actual == expected, 'exact three current owner source files required')
            directory_rows[str(directory)] = sorted(actual)
            for part in PARTS:
                filename = stem + '_' + part + '.hepta'
                path = directory / filename
                raw = capture.read(path)
                checked = assemble_program(raw, source_name=str(path))
                require(checked.as_dict()['module'] == canonical_stem + '_' + part,
                        'current source changed its canonical owner module')
                require(render_assembly(checked.as_dict()).encode('utf-8') == raw,
                        'complete current source is not canonical assembly')
                logical = members.PROGRAMS + filename
                dynamic[logical] = pin(path, raw)
                canonical[logical] = sha256(checked.canonical_bytes).hexdigest()
        require(set(dynamic) == set(members.DYNAMIC_SOURCES),
                'complete current owner source domain differs')
        paths = set(members.source_paths(rows))
        require(set(dynamic) <= paths, 'selected table omitted a current owner source')
        unchanged = tuple(index for index, (old, new) in enumerate(zip(original_rows, rows, strict=True))
                          if old == new)
        require(len(unchanged) == 199, 'all 199 independent member rows must remain unchanged')
        raw = members.encode_table(rows)
        require(members.parse_table(raw, 201) == rows, 'selected table round trip differs')
        summary = {
            'schema': SCHEMA, 'source_plan': pin(Path(source_plan), plan_raw),
            'historical_members': pin(root / members.HISTORICAL_TABLE, historical),
            'current_members': pin(root / members.CURRENT_TABLE, current),
            'dynamic_sources': dynamic, 'canonical_core_sha256': canonical,
            'member_rows': 201, 'unchanged_rows': len(unchanged),
            'replaced_products': [old[0] for old, new in zip(original_rows, rows, strict=True) if old != new],
            'author_directories': directory_rows,
            'native_product_calls': 0, 'release_qualified': False,
        }
        capture.close()
        for directory, names in directory_rows.items():
            require(sorted(p.name for p in Path(directory).iterdir()) == names,
                    'current owner source directory changed')
        return raw, summary, capture
    except BaseException:
        capture.close()
        raise


def author(root, release_output, worker_output, source_plan, output):
    root, output = Path(root), Path(output)
    require(output.is_absolute() and output.parent.resolve(strict=True) == output.parent,
            'canonical explicit output path required')
    require(output.name == Path(members.SELECTED_TABLE).name
            and not os.path.lexists(output), 'fresh selected-member output required')
    for directory in (root, Path(release_output), Path(worker_output)):
        require(independent(output.parent, directory), 'output must be independent of all source directories')
    raw, summary, capture = selected_table(root, release_output, worker_output, source_plan)
    try:
        write_author_output(output, raw, exclusive=True)
        summary['output'] = pin(output, raw)
        summary['status'] = 'SELECTED_MEMBER_SOURCE_AUTHORED'
    finally:
        capture.close()
    return summary


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--core-root', required=True, type=Path)
    parser.add_argument('--release-output-directory', required=True, type=Path)
    parser.add_argument('--worker-output-directory', required=True, type=Path)
    parser.add_argument('--source-plan', required=True, type=Path)
    parser.add_argument('--output', required=True, type=Path)
    args = parser.parse_args(argv)
    require(args.core_root == ROOT, 'selected-member author must run from its exact source Core')
    result = author(args.core_root, args.release_output_directory,
                    args.worker_output_directory, args.source_plan, args.output)
    print(json.dumps(result, sort_keys=True, allow_nan=False))


if __name__ == '__main__':
    main()
