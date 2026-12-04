"""Bounded-descriptor custody of a completely read ordinary receipt directory.

This module grants byte custody only. It never proves that a command was run,
that a process exited, that descendants closed, or that a study passed. The
campaign may archive a command only after its independent original owner chain
closed. No serialized document can create FrozenDirectoryReadback.
"""
from __future__ import annotations

from copy import deepcopy
import os
from pathlib import Path
import stat
import time

import hia_kernel_package_profile as profile

NAMES = ("INTENT.json", "OWNER.json", "OWNER.json.request.json",
         "OWNER.json.stderr.log", "OWNER.json.stdout.log", "stderr", "stdout")
_TOKEN = object()


class ArchiveError(ValueError):
    pass


def require(ok, message):
    if not ok:
        raise ArchiveError(message)


def _live(physical):
    require(type(physical) is profile._Physical and not physical.failed and not physical.closed,
            "original byte custody is closed or sticky-refused")


def _root(physical, root):
    cursor, original = root, None
    while True:
        key = str(cursor)
        require(key in physical.directories, "original anchored directory descriptor is missing")
        fd, signature = physical.directories[key]
        if original is None:
            original = fd
        require(profile._directory_signature(os.fstat(fd)) == signature,
                "original directory descriptor changed")
        if cursor == Path("/"):
            current = os.stat("/", follow_symlinks=False)
        else:
            parent = physical.directories.get(str(cursor.parent))
            require(parent is not None, "original parent descriptor is missing")
            current = os.stat(cursor.name, dir_fd=parent[0], follow_symlinks=False)
        require(profile._directory_signature(current) == signature, "original directory chain was replaced")
        if cursor == Path("/"):
            return original
        cursor = cursor.parent


def _signature(path, parent):
    return profile._signature(os.stat(path, dir_fd=parent, follow_symlinks=False))


class FrozenDirectoryReadback:
    __slots__ = ("_physical", "_root", "_name", "_directory", "_files", "_operations")
    def __init__(self, token, physical, root, name, directory, files, operations):
        require(token is _TOKEN and type(physical) is profile._Physical, "use actual freeze_directory")
        self._physical, self._root, self._name = physical, root, name
        self._directory, self._files = tuple(directory), deepcopy(files)
        self._operations = deepcopy(operations)

    @property
    def document(self):
        _live(self._physical)
        return {"schema": "hepta.hia.ordinary-directory-readback.v1",
                "root": str(self._root), "name": self._name,
                "directory_physical": list(self._directory), "files": deepcopy(self._files),
                "retained_receipt_file_descriptors": 0,
                "grants_process_terminal_or_descendant_authority": False,
                "grants_study_or_package_admission": False}

    @property
    def costs(self):
        return {"read_only_operations": deepcopy(self._operations),
                "complete_economic_cost": None, "caller_final_serialization_included": False}

    def _read(self, deadline_ns, selected=None):
        _live(self._physical)
        require(selected is None or selected in self._files, "uncaptured original receipt name")
        started = time.monotonic_ns()
        complete, directory_fd = False, None
        output = None
        try:
            profile._deadline(deadline_ns)
            root_fd = _root(self._physical, self._root)
            directory_fd = os.open(self._name, os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW | os.O_CLOEXEC,
                                   dir_fd=root_fd)
            require(profile._signature(os.fstat(directory_fd)) == self._directory ==
                    _signature(self._name, root_fd), "original terminal directory was replaced or changed")
            require(sorted(os.listdir(directory_fd)) == list(NAMES), "original terminal file inventory changed")
            for name in NAMES:
                profile._remaining(deadline_ns)
                row = self._files[name]
                fd = os.open(name, os.O_RDONLY | os.O_NOFOLLOW | os.O_CLOEXEC, dir_fd=directory_fd)
                try:
                    require(profile._signature(os.fstat(fd)) == tuple(row["physical"]) ==
                            _signature(name, directory_fd), "original receipt physical identity changed")
                    raw, digest = profile._Physical._read(fd, row["bytes"], deadline_ns, selected == name)
                    require(digest == row["sha256"] and
                            profile._signature(os.fstat(fd)) == tuple(row["physical"]) ==
                            _signature(name, directory_fd), "original complete receipt bytes changed")
                    if selected == name:
                        output = raw
                finally:
                    os.close(fd)
            require(profile._signature(os.fstat(directory_fd)) == self._directory ==
                    _signature(self._name, root_fd), "terminal directory changed during complete reread")
            require(sorted(os.listdir(directory_fd)) == list(NAMES), "terminal file inventory changed during reread")
            _root(self._physical, self._root)
            profile._remaining(deadline_ns)
            complete = True
            return output
        except BaseException:
            self._physical.failed = True
            raise
        finally:
            if directory_fd is not None:
                os.close(directory_fd)
            self._operations.append({"operation": "original_archived_directory_reread",
                "start_ns": started, "end_ns": time.monotonic_ns(), "complete": complete,
                "selected_original": selected, "new_business_allowance": False})

    def check_files(self, *, deadline_ns):
        self._read(deadline_ns)

    def ref_bytes(self, name, *, deadline_ns):
        return self._read(deadline_ns, name)

    def __reduce__(self):
        raise TypeError("ordinary physical byte custody cannot be serialized")


def freeze_directory(physical, root, directory, *, deadline_ns):
    """Reread all seven captured files, then release their original descriptors.

    Original descriptor/path equality is checked before closure. Subsequent
    reads reopen through the retained parent, require the complete original
    physical tuples (including inode, link count, nanosecond mtime and ctime),
    and hash every byte again. This is a filesystem identity claim under the
    existing trustworthy-kernel/ordinary-filesystem assumptions; it does not
    infer process closure. The caller must establish its actual owner first.
    """
    _live(physical)
    profile._deadline(deadline_ns)
    root = profile._absolute(root, "archive root")
    directory = profile._absolute(directory, "original terminal directory")
    require(directory.parent == root and directory.name not in ("", ".", ".."),
            "one immediate original receipt directory required")
    require(str(directory) in physical.directories, "original directory was not captured")
    expected = {str(directory / name) for name in NAMES}
    require({key for key in physical.files if Path(key).parent == directory} == expected,
            "exactly the complete captured seven-file inventory required")
    require(not any(Path(key) != directory and directory in Path(key).parents for key in physical.directories),
            "terminal receipt directory unexpectedly has captured descendants")
    started = time.monotonic_ns()
    complete = False
    try:
        root_fd = _root(physical, root)
        directory_fd = physical.directories[str(directory)][0]
        directory_signature = profile._signature(os.fstat(directory_fd))
        require(stat.S_ISDIR(directory_signature[2]) and directory_signature[3] in (0, os.getuid())
                and not directory_signature[2] & 0o022
                and directory_signature == _signature(directory.name, root_fd),
                "ordinary original terminal directory required")
        require(sorted(os.listdir(directory_fd)) == list(NAMES), "complete original terminal names differ")
        files = {}
        for name in NAMES:
            profile._remaining(deadline_ns)
            record = physical.files[str(directory / name)]
            require(profile._signature(os.fstat(record.fd)) == record.physical ==
                    _signature(name, directory_fd), "original captured receipt changed before closure")
            unused, digest = profile._Physical._read(record.fd, record.bytes, deadline_ns, False)
            require(digest == record.sha256 and profile._signature(os.fstat(record.fd)) == record.physical ==
                    _signature(name, directory_fd), "complete original receipt reread differs")
            files[name] = {"bytes": record.bytes, "sha256": record.sha256, "physical": list(record.physical)}
        require(profile._signature(os.fstat(directory_fd)) == directory_signature ==
                _signature(directory.name, root_fd)
                and sorted(os.listdir(directory_fd)) == list(NAMES), "directory changed before descriptor closure")
        _root(physical, root)
        for name in NAMES:
            record = physical.files.pop(str(directory / name))
            os.close(record.fd)
        fd, unused = physical.directories.pop(str(directory))
        os.close(fd)
        profile._remaining(deadline_ns)
        complete = True
        operation = {"operation": "full_original_receipts_before_descriptor_closure",
                     "start_ns": started, "end_ns": time.monotonic_ns(), "complete": True,
                     "new_business_allowance": False}
        return FrozenDirectoryReadback(_TOKEN, physical, root, directory.name, directory_signature, files, [operation])
    except BaseException:
        physical.failed = True
        raise
    finally:
        if not complete:
            physical.operations.append({"operation": "failed_receipt_descriptor_closure",
                "start_ns": started, "end_ns": time.monotonic_ns(), "complete": False,
                "new_business_allowance": False})
