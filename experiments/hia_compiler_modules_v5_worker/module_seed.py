"""Bounded admission for one fixed, retained compiler input capsule.

This capsule copies exact bytes from previously verified evidence archives. It
does not restore their original process or storage custody and does not confer
cold qualification. A new installation still executes the HIA compiler/packers
under the unchanged owned-process budgets.
"""
from __future__ import annotations

from hashlib import sha256
import io
import stat
import zipfile

from hepta.hia_program_selfhost import _read

SEED_BYTES = 526233
SEED_SHA256 = '83b7c8b10107db5b642fefed4c9c5acf5b16abec6d0e98aa8a9b16642919ec7a'
SOURCE_ARCHIVE_BYTES = 13235503
SOURCE_ARCHIVE_SHA256 = 'd543527385a6eb7c66ef46402e6826d289157cebd528918933df6a2990337123'
MEMBERS = {
    'compiler_part_0.native.o': (128624, '16a15f665bfc0e114680229ed0cafc2222b3c2071d726bcdd23fd36220652ec9'),
    'compiler_part_1.native.o': (204616, '0644c5282adb0a7b9918f1066a5427a0aff7687a30b7a0b38be331ee2540a023'),
    'compiler_part_2.native.o': (195856, 'd19fc77bc331650e03699e02ddd3161da73939bd80497bc285282f429060031c'),
    'compiler_part_3.native.o': (202888, '0a50c376d2f1bfccc3368e2b6ab2986a6a3ed2a5317424af33489f7c71908254'),
    'f0.native.linked': (680192, 'f6e05357800db48a5cfc50ae5cca686ffaacf5a17c9334f44e1d6d57e0a00a2d'),
    'historical-support-contract.json': (240108, '6e954f57ad27bfcaca1baed1c34149681d6f59abb0b79f41677df7c34e66d45f'),
    'historical-support-contract.py': (155476, 'd2cae0ff55d64711d23817c0cba2bf9dba294c852f3b8dcc639522ce6d5067bd'),
    'module-observation.json': (36683, 'b135dc4fc731167eb51e5e7e157269e3d2b9013c0a09acfcb915faa81c0ab7d4'),
    'reference-classic.image.bin': (627843, '515c38463d19e40c88f136b70386902d5dfc9b6cc7ca8ddd2f18bee7a702aa3a'),
    'seed-origin.json': (1891, '70ceea6513d2fcf2b1df83bf040986a3b44358b21f7ffaebbd7737ba6c67b0d5'),
}


def materialization(capsule: bool):
    if type(capsule) is not bool:
        raise ValueError('explicit typed input materialization required')
    return {
        'kind': 'fixed-minimal-seed-capsule.v1' if capsule else 'retained-full-archive.v1',
        'bytes': SEED_BYTES if capsule else SOURCE_ARCHIVE_BYTES,
        'sha256': SEED_SHA256 if capsule else SOURCE_ARCHIVE_SHA256,
        'full_origin_archive_read_during_this_installation': not capsule,
        'copied_bytes_restore_original_physical_custody': False,
    }


def read_capsule(path):
    snapshot = _read(path, SEED_BYTES)
    raw = snapshot.raw
    if len(raw) != SEED_BYTES or sha256(raw).hexdigest() != SEED_SHA256:
        raise ValueError('fixed compiler seed capsule differs')
    result = {}
    with zipfile.ZipFile(io.BytesIO(raw)) as archive:
        infos = archive.infolist()
        if len(infos) != len(MEMBERS) or {row.filename for row in infos} != set(MEMBERS):
            raise ValueError('compiler seed member set differs')
        if sum(row.file_size for row in infos) != 2474177:
            raise ValueError('compiler seed uncompressed budget differs')
        for row in infos:
            size, expected = MEMBERS[row.filename]
            if (row.file_size != size or row.compress_type != zipfile.ZIP_DEFLATED
                    or not stat.S_ISREG(row.external_attr >> 16) or row.flag_bits & 1):
                raise ValueError('compiler seed member metadata differs')
            value = archive.read(row)
            if len(value) != size or sha256(value).hexdigest() != expected:
                raise ValueError('compiler seed member bytes differ')
            result[row.filename] = value
    if _read(path, SEED_BYTES) != snapshot:
        raise ValueError('compiler seed capsule changed during admission')
    del result['seed-origin.json']
    return result
