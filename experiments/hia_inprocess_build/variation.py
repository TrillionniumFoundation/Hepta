"""Rebuild a reviewed one-instruction change and then restore the initial image."""
from hashlib import sha256
from pathlib import Path
import argparse
import json
import struct
import subprocess
import sys

SELF = '5bc24e4c9d15015e0d18a2395b8eb04381cc5c096b205a9cee50da2e3166c8fe'
FRAME = 'a1f9a63f5c1337327f9e0714f26edae8f623c3cb1cd378ea41a560dbf664fc15'
BASE = '801f1099dc08ff2b0aa14096f44d7746830742720cd109782bf20c1bd176376e'
PACK = 'd77b403ca45059fddd1c7478f35145d237c37ef50eaf326172256549450e0e82'
LINK = '9de2acc3a30306bc7f359893ef42d880ff569bce70130129b5db1eab640eaff4'
MODULES = 'start prefix normalize shared frontend gate admit version render render-flat records tasks pack link'.split()


def digest(x):
    return sha256(x).hexdigest()


def u64(x):
    return struct.pack('<Q', x)


def blob(x):
    return u64(len(x)) + x


def require(ok, msg):
    if not ok:
        raise ValueError(msg)


def checked(path, h):
    data = path.read_bytes()
    require(digest(data) == h, str(path))
    return data


def run(path, data, status=0):
    cmd = ['prlimit', '--as=134217728', '--cpu=70', '--core=0', '--stack=8388608',
           '--fsize=4194304', str(path)]
    p = subprocess.run(cmd, input=data, capture_output=True, timeout=180, env={'PATH':'/usr/bin:/bin'})
    require(p.returncode == status and not p.stderr, (path.name, len(data), p.returncode, status))
    require(bool(p.stdout) == (status == 0), 'partial output')
    return p.stdout


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    for key in ('assembler','allocator','base','frame','work'):
        cli.add_argument('--'+key, type=Path, required=True)
    a = cli.parse_args()
    a.work.mkdir()
    checked(a.assembler, SELF)
    checked(a.base, BASE)
    data = checked(a.frame, FRAME)
    checked(a.allocator/'check_link.py','c496a036697d98c9a258ac78171a2997eb2edb58a146ed08fd6dfa7d2884f74e')
    sys.path.insert(0, str(a.allocator))
    from check_link import parts, verify

    def trusted(name, raw, pin):
        require(digest(raw) == pin, name)
        tool = (a.work / name).resolve()
        tool.write_bytes(raw)
        tool.chmod(0o500)
        return tool

    modules = []
    pos = 8
    for _ in MODULES[1:]:
        n, = struct.unpack_from('<Q', data, pos)
        modules.append(data[pos+8:pos+8+n])
        pos += 8+n
    require(pos == len(data), 'bundle size')
    raws = [b''] + [run(a.base, m) for m in modules]
    executable = modules[-2].replace(b' rebuild_packer\n', b' selfhost_exec\n', 1)
    pack = trusted('pack', run(a.base, executable), PACK)
    filter_module = (a.frame.parent/'filter.hepta').read_bytes()
    require(digest(filter_module) == '325257b818ed07388b10ce6c8832f3c4df4caa22df8f95778ccab83e4500a3c7', 'filter module')
    wrapper = trusted('wrapper', run(a.base, filter_module),
                      'ac0cc0aa458216801a5f3832f5da18d55352e25c4fb9c74e7ca9a84af07d9518')
    linker = trusted('link', run(wrapper, b'HIAFLT01'+blob(raws[-1])), LINK)

    def package(i, raw):
        return run(pack, b'HIAXKL05'+u64(i)+raw)
    objects = [package(i, raw) for i,raw in enumerate(raws)]
    for i in range(1, len(objects)):
        body, defined, calls = parts(objects[i])
        name = ('emit' if i == 3 else MODULES[i]).replace('-','_')
        require(body == raws[i] and defined == {'hia_'+name:0} and not calls, name)
    def link():
        image = run(linker, b'HIALNK01'+u64(len(objects))+u64(9)+u64(0)+b'hia_probe'+b''.join(map(blob, objects)))
        require(verify(objects, image) == 18, 'relocation count')
        return image
    require(digest(link()) == SELF, 'original image')
    # Split the first comparison through an identical u64 expression.
    old = b'  v6:bool = compare.lt(v4,v5)'
    new = b'  keep:u64 = bit.or(v4,v4)\n  v6:bool = compare.lt(keep,v5)'
    require(modules[0].count(old) == 1, 'prefix entry')
    modules[0] = modules[0].replace(old, new)
    changed = b'HIABLD01'+b''.join(map(blob,modules))
    modified_raw = run(a.base, modules[0])
    require(modified_raw != raws[1], 'no change in prefix')
    objects[1] = package(1, modified_raw)
    witness = link()
    require(digest(witness) != SELF, 'no change in image')
    stage = run(a.assembler, changed)
    require(stage == witness, 'independent link differs')
    revised = trusted('revised', stage, digest(witness))
    require(run(revised, changed) == stage, 'edited source does not reproduce')
    require(run(revised, data) == checked(a.assembler,SELF), 'restored source differs')
    print(json.dumps(dict(seed=SELF, frame=FRAME, changed_frame=digest(changed),
                          source_prefix=digest(modules[0]), raw_prefix=digest(modified_raw),
                          revised_image=digest(stage), revised_bytes=len(stage),
                          symbols=len(objects), calls=18, revised_fixed_point=True,
                          checked_external_link=True, original_restored=True),
                     sort_keys=True, indent=2))


if __name__ == '__main__':
    main()
