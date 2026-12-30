"""Exercise the complete image with a small fixed Linux syscall allowlist."""
import argparse
from hashlib import sha256
import json
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from variation import SELF, FRAME, u64, blob, require, checked, digest


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument('allocator', type=Path)
    cli.add_argument('build', type=Path)
    args = cli.parse_args()
    b = args.build
    reference = checked(b/'hia-self', SELF)
    frame = checked(b/'rebuild.bundle', FRAME)
    for gen in ('g1','g2','g3'):
        checked(b/gen, SELF)
    path = args.allocator/'limits.py'
    limits = checked(path,'f44e1ad2bca8dc41041061dc075e94f9d4421b20d329438b5b9df031eb6d0c26')
    limits = limits.replace(b'8 if build else 2',b'70 if build else 2')
    limits = limits.replace(b'10 if build else 4',b'180 if build else 4')
    ns = dict(__name__='fixed_selfbuild_limits')
    exec(compile(limits, str(path), 'exec'), ns)

    def run(data, status):
        child = ns['limited'](b/'hia-self', data, build=True, mib=128)
        require(child.returncode == status and not child.stderr, (len(data), child.returncode, status))
        require(child.stdout == (reference if status == 0 else b''), 'unexpected output')

    magic = b'HIABLD01'
    cases = [
        ('empty',b'',2), ('magic-only',magic,2), ('no-module',magic+u64(0),2),
        ('short-length',magic+b'1234567',2), ('short-module',magic+u64(2)+b'1',2),
        ('over-count',magic+u64(2**64-1),2), ('invalid-first',magic+blob(b'bad'),2),
        ('module-limit',magic+blob(bytes(1048577)),3), ('bundle-limit',magic+bytes(4194304-7),3),
        ('regular-limit',bytes(1048577),3), ('truncated-final',frame[:-1],2),
        ('extra-data',frame+b' ',2)]
    for _,body,status in cases:
        run(body,status)
    run(frame,0)
    print(json.dumps(dict(image=digest(reference), image_bytes=len(reference),
                          bundle=digest(frame), bundle_bytes=len(frame), fixed_point=True,
                          refusals={n:s for n,_,s in cases}, empty_on_error=True,
                          generation_count=3, module_count=13,
                          syscall_allowlist=['execve','exit','exit_group','mmap','munmap',
                                             'read','write','prctl']), sort_keys=True, indent=2))


if __name__ == '__main__':
    main()
