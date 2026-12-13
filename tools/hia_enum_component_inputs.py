"""Construct explicit current nominal/public component inputs from native roots.

All emitted images, adapter objects, image embeddings and final ELFs come from
actual HIA calls. Source authors and independent byte comparisons are observer
machinery. These constructions grant no cold or installed qualification.
"""
from __future__ import annotations
from hashlib import sha256
from pathlib import Path
import struct
from tools.qualify_hia_borrowed_native import NativeBuild, pin


class PathBuild(NativeBuild):
    def __init__(self, *args, **kwargs):
        self.path_sources = {}
        super().__init__(*args, **kwargs)
        self.custody.read(Path(__file__))

    def source_bytes(self, role):
        if role not in self.path_sources:
            return super().source_bytes(role)
        path = self.path_sources[role]
        raw = self.custody.read(self.source / path)
        value = pin(raw)
        if path in self.record['sources'] and self.record['sources'][path] != value:
            raise ValueError('current nested native source changed')
        self.record['sources'][path] = value
        return raw

    def flat_path(self, path):
        prefix, suffix = 'examples/hia_bootstrap/', '.hepta'
        if not path.startswith(prefix) or not path.endswith(suffix):
            raise ValueError('one complete ordinary HIA source path required')
        role = path[len(prefix):-len(suffix)].replace('/', '__')
        if role in self.path_sources and self.path_sources[role] != path:
            raise ValueError('current nested HIA source alias collides')
        self.path_sources[role] = path
        if path == 'examples/hia_bootstrap/core_cli/source_input.hepta':
            # This existing source retains its named entry. Never rewrite it
            # to f0 just to satisfy the bootstrap helper's default selector.
            profile = self.operational_profile(role)
            key = role, profile
            if key not in self.flats:
                raw = self.source_bytes(role)
                core = self.invoke(role + '-core', self.roots['hia-seed-assembly'], raw, ('--agent-compact',))
                projected = self.invoke(role + '-named-project', self.roots['hia-seed-projector'],
                                        b'[' + core + b',"source_input",1]')
                flat = self.invoke(role + '-flat-' + profile, self.backend(profile), projected)
                self.flats[key] = flat
                self.publish(role + '-' + profile + '.flat', flat, executable=False, inventory=False)
            return self.flats[key]
        return self.flat(role)

    def wide(self, flat, label):
        packer = self.tool('native_controller_filter_packer', 'v1')
        raw = self.invoke(label + '-wide-transport', packer,
                          b'HIAFLT01' + struct.pack('<Q', len(flat)) + flat)
        return self.publish(label + '.tool', raw, True)


def nominal(builder):
    from tools.build_hia_nominal_constructor import COMPONENTS, CONSTRUCTOR_IMAGES, TRANSPORT_ROLES, TRANSPORT_TEMPLATES
    from tools.build_hia_sqlite_pager import STATIC_OBJECT_RECORD, STATIC_OBJECT_LIMIT, verify_executable
    from tools.generate_hia_elf_embed import EMBED_MAGIC, EMBED_SOURCE
    before = len(builder.record['invocations'])
    images = {role: builder.flat_path(path) for role, path in COMPONENTS.items()}
    adapters = {name: builder.wide(builder.flat_path(path), 'nominal-' + name)
                for name, path in TRANSPORT_TEMPLATES.items()}
    def adapter(role, source, parts):
        source_raw = builder.custody.read(builder.source / source)
        record = b''.join(builder.invoke('nominal-static-' + str(role) + '-' + part,
            adapters[part], struct.pack('<Q', role)) for part in parts)
        if not STATIC_OBJECT_RECORD.size < len(record) <= STATIC_OBJECT_RECORD.size + STATIC_OBJECT_LIMIT:
            raise ValueError('complete native nominal adapter record extent differs')
        source_sha, object_sha, length = STATIC_OBJECT_RECORD.unpack_from(record)
        raw = record[STATIC_OBJECT_RECORD.size:]
        if (source_sha != sha256(source_raw).digest() or object_sha != sha256(raw).digest()
                or length != len(raw) or raw[:7] != b'\x7fELF\x02\x01\x01'):
            raise ValueError('native nominal adapter source/object binding differs')
        return raw
    objects = [adapter(0, TRANSPORT_ROLES[0], ('constructor', 'constructor-tail'))]
    objects.extend(adapter(index, path, ('publication',))
                   for index, path in enumerate(TRANSPORT_ROLES[1:], 1))
    embedder = builder.wide(builder.flat_path(EMBED_SOURCE), 'nominal-embedder')
    for role, label in CONSTRUCTOR_IMAGES.items():
        name = label.encode('ascii')
        flat = images[role]
        packet = struct.pack('<8s3Q', EMBED_MAGIC, len(name), len(flat), 0) + name + flat
        obj = builder.invoke('nominal-embed-' + role, embedder, packet)
        if not 64 < len(obj) <= 1 << 20 or obj[64:64 + len(flat)] != flat:
            raise ValueError('native nominal image embedding differs')
        objects.append(obj)
    linker = builder.wide(images['linker'], 'nominal-linker')
    frame = struct.pack('<8s3Q', b'HIALNK01', len(objects), 6, 0) + b'_start'
    frame += b''.join(struct.pack('<Q', len(obj)) + obj for obj in objects)
    raw = builder.invoke('complete-current-nominal', linker, frame)
    for role in CONSTRUCTOR_IMAGES:
        verify_executable(raw, images[role])
    path = builder.publish('hia-nominal-constructor', raw, True)
    builder.record['nominal_component'] = {'product': pin(raw),
        'images': {name: pin(value) for name, value in images.items()},
        'native_invocations': len(builder.record['invocations']) - before,
        'prior_bd56074_bytes_equal': len(raw) == 6365897 and sha256(raw).hexdigest() ==
            '9b944c56b8ce692931456e94980c2344e3effdda242d1268460ecd400f150251',
        'source_bound_static_adapters_checked': True,
        'whole_cold_qualified': False, 'historical_qualification_transferred': False}
    builder.save()
    return path


def public(builder):
    from tools.generate_hia_public_selfhost_cli import MAGIC, ROLES, template
    before = len(builder.record['invocations'])
    sources = {'admission': 'examples/hia_bootstrap/core_admission.hepta',
               'frontend': 'examples/hia_bootstrap/core_public_json_frontend.hepta',
               'compiler': 'examples/hia_bootstrap/selfhost.hepta'}
    images = {role: builder.flat_path(source) for role, source in sources.items()}
    packer = builder.wide(builder.flat('core_public_json_cli_packer'), 'public-packer')
    windows = []
    for index, members in enumerate((ROLES[:2], ROLES[2:])):
        packet = struct.pack('<8Q', MAGIC, 1, 3, index, *(len(images[role]) for role in ROLES), 0)
        packet += b''.join(images[role] for role in members)
        windows.append(builder.invoke('public-window-' + str(index), packer, packet))
    raw = b''.join(windows)
    prefix, calls = template()
    expected = bytearray(prefix + b''.join(images[role] for role in ROLES))
    struct.pack_into('<2Q', expected, 96, len(expected), len(expected))
    offsets, cursor = {}, len(prefix)
    for role in ROLES:
        offsets[role] = cursor
        cursor += len(images[role])
    for row in calls:
        at = row['offset']
        if prefix[at - 1:at + 4] != b'\xe8' + bytes(4):
            raise ValueError('complete public compiler call hole differs')
        struct.pack_into('<i', expected, at, offsets[row['role']] - at - 4)
    if raw != expected:
        raise ValueError('complete native public compiler differs from independent container bytes')
    path = builder.publish('hia-public-selfhost', raw, True)
    builder.record['public_component'] = {'product': pin(raw),
        'images': {name: pin(value) for name, value in images.items()},
        'native_invocations': len(builder.record['invocations']) - before,
        'complete_independent_elf_equal': True,
        'prior_bd56074_bytes_equal': len(raw) == 1514014 and sha256(raw).hexdigest() ==
            '1f4ce6aec32323f11759a884ca5dd3992b7bc98a1e229d88a40527dfafea557d',
        'whole_cold_qualified': False, 'historical_qualification_transferred': False}
    builder.save()
    return path
