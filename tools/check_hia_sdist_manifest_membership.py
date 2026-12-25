"""Read-only explicit and recursive MANIFEST.in membership check for a built source archive.

This complements, and does not replace, the existing closed Agent-resource
and source-contract tests. It never extracts, imports or runs archive code.
"""
from __future__ import annotations

import argparse
from fnmatch import fnmatchcase
from hashlib import sha256
import json
from pathlib import Path, PurePosixPath
import tarfile


def _canonical_relative(name: str) -> str:
    path = PurePosixPath(name)
    if (not name or '\\' in name or path.is_absolute()
            or any(part in ('', '.', '..') for part in name.split('/'))
            or path.as_posix() != name):
        raise ValueError(f"not a canonical relative path: {name!r}")
    return name


def _declared_manifest(root: Path) -> tuple[tuple[str, ...], int, int]:
    literal = []
    recursive = set()
    recursive_count = 0
    for line_number, raw in enumerate((root / 'MANIFEST.in').read_text(encoding='utf-8').splitlines(), 1):
        line = raw.strip()
        if not line or line.startswith('#'):
            continue
        if line.startswith('include '):
            name = _canonical_relative(line.removeprefix('include '))
            if any(ch.isspace() or ch in '*?[]' for ch in name):
                raise ValueError(f"nonliteral include at line {line_number}")
            literal.append(name)
        elif line.startswith('recursive-include '):
            fields = line.split()
            if len(fields) < 3:
                raise ValueError(f"incomplete recursive include at line {line_number}")
            directory = _canonical_relative(fields[1])
            patterns = fields[2:]
            if any('/' in p or '\\' in p or p in ('.', '..') for p in patterns):
                raise ValueError(f"unsupported recursive basename pattern at line {line_number}")
            base = root / directory
            if not base.is_dir() or base.is_symlink() or not base.resolve().is_relative_to(root):
                raise ValueError(f"recursive include directory missing or outside source at line {line_number}")
            matches = [p for p in base.rglob('*') if p.is_file()
                       and any(fnmatchcase(p.name, pattern) for pattern in patterns)]
            if not matches:
                raise ValueError(f"recursive include has no matching source at line {line_number}")
            for path in matches:
                recursive.add(_canonical_relative(path.relative_to(root).as_posix()))
            recursive_count += 1
        else:
            raise ValueError(f"unsupported MANIFEST directive at line {line_number}")
    if not literal or len(set(literal)) != len(literal):
        raise ValueError("literal manifest must be nonempty with unique paths")
    return tuple(sorted(set(literal) | recursive)), len(literal), recursive_count


def _hash_file(path: Path) -> str:
    with path.open('rb') as stream:
        return _hash_stream(stream)


def _hash_stream(stream) -> str:
    digest = sha256()
    for block in iter(lambda: stream.read(65536), b''):
        digest.update(block)
    return digest.hexdigest()


def verify_sdist(root: Path, archive: Path) -> dict:
    root = root.resolve(strict=True)
    expected, literal_count, recursive_count = _declared_manifest(root)
    source = {}
    source_missing = []
    for name in expected:
        path = root / name
        if (not path.is_file() or path.is_symlink()
                or not path.resolve(strict=True).is_relative_to(root)):
            source_missing.append(name)
            continue
        source[name] = _hash_file(path)

    actual = {}
    all_members = set()
    prefixes = set()
    with tarfile.open(archive, mode='r|*') as package:
        for member in package:
            name = member.name
            _canonical_relative(name)
            if name in all_members:
                raise ValueError(f"duplicate archive member: {name!r}")
            all_members.add(name)
            prefix, sep, inner = name.partition('/')
            prefixes.add(prefix)
            if not sep:
                if not member.isdir():
                    raise ValueError("archive has a non-directory top-level entry")
                continue
            _canonical_relative(inner)
            if member.isdir():
                continue
            if not member.isfile():
                raise ValueError(f"nonregular archive member: {name!r}")
            stream = package.extractfile(member)
            if stream is None:
                raise ValueError(f"unreadable archive member: {name!r}")
            with stream:
                actual[inner] = _hash_stream(stream)
    if len(prefixes) != 1:
        raise ValueError("archive must have one top-level directory")
    wanted = set(expected)
    missing = sorted(wanted - actual.keys())
    bad = sorted(name for name in source.keys() & actual.keys()
                 if source[name] != actual[name])
    extras = sorted(actual.keys() - wanted)
    ok = not source_missing and not missing and not bad
    return {
        'schema': 'hepta.hia.declared-sdist-manifest-membership.v1',
        'ok': ok,
        'declared_count': len(expected),
        'literal_include_count': literal_count,
        'recursive_include_directive_count': recursive_count,
        'additional_recursive_members': len(expected) - literal_count,
        'exact_count': sum(source.get(name) == actual.get(name)
                           and name in source for name in expected),
        'archive_regular_member_count': len(actual),
        'missing_source': sorted(source_missing),
        'missing_archive': missing,
        'mismatched': bad,
        'implicit_archive_member_count': len(extras),
        'whole_developer_execution_qualified': False,
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('source', type=Path)
    parser.add_argument('archive', type=Path)
    args = parser.parse_args()
    report = verify_sdist(args.source, args.archive)
    print(json.dumps(report, sort_keys=True))
    return 0 if report['ok'] else 1


if __name__ == '__main__':
    raise SystemExit(main())
