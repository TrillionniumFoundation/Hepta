"""Run every original nominal case under the existing ordinary CLI diagnostics."""
import argparse
from pathlib import Path

from tools.hia_nominal_current_runtime_source import current_scope


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('executable', type=Path)
    parser.add_argument('--oracle-images', type=Path, required=True)
    parser.add_argument('--ordinary', type=Path)
    args = parser.parse_args(argv)
    with current_scope() as namespace:
        namespace['check'](args.executable, args.oracle_images, args.ordinary)
    print('Complete nominal current-runtime contract passed; historical silent-output domain is separate.')


if __name__ == '__main__':
    main()
