"""Run from the checkout with python -m thermalwatch."""
import argparse
import subprocess
from pathlib import Path

from .demo import run
from .inventory import discover


def main():
    parser = argparse.ArgumentParser(prog='thermalwatch')
    commands = parser.add_subparsers(dest='command', required=True)
    demo = commands.add_parser('demo', help='Write a synthetic recording to a new folder')
    demo.add_argument('--out', type=Path, default=Path('output/demo'))
    commands.add_parser('inventory', help='List Windows hardware without recording')
    args = parser.parse_args()
    try:
        if args.command == 'demo':
            run(args.out)
        else:
            devices = discover()
            print('Windows inventory only. Temperature support has not been tested.')
            for device in devices:
                print(f"{device['kind']}  {device['model']}")
            if not devices:
                print('Windows returned no devices.')
    except FileExistsError:
        parser.error('Destination already exists. Choose a new folder with --out.')
    except (OSError, ValueError, subprocess.SubprocessError) as error:
        parser.error(str(error))


if __name__ == '__main__':
    main()
